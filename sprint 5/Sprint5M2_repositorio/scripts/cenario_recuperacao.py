"""Cenário documentado da Sprint 5 (ADR-ML-14): o M2 sob uma regra de recuperação com respaldo.

1. Indicador real: taxa anual de recuperação do estoque de dívida ativa tributária de Palmas = recebido de dívida
   ativa (NUCLEOGOV e API, `data/pronto/receita_tributaria.csv`) ÷ estoque no fim do ano anterior (SICONFI,
   `data/limpo/estoque_divida_ativa_siconfi.csv`).
2. Regra: cura em mistura (`pipeline/simulacao/recuperacao.py`); para cada fração π de dívidas que um dia são
   pagas, λ é escolhido para que o estoque simulado com a história real das inscrições de IPTU (2011–2025)
   tenha a mediana da taxa real.
3. Cenários: π de 0,3, 0,5 e 0,7 com heterogeneidade moderada, mais dois controles (estrutura sem
   heterogeneidade; heterogeneidade forte). Em cada um, o pagamento das dívidas inscritas da base sintética é
   refeito, e o M2 é treinado e avaliado com o protocolo da Sprint 5 (IPTU Social fora), numa pasta temporária.

O pacote v2, o lote e o painel NÃO mudam: o cenário é evidência, não substitui a simulação oficial (ADR-ML-04).
Uso: python scripts/cenario_recuperacao.py   (≈ 6 min; grava reports/sprint5/recuperacao/)
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))

import calibrar_recuperacao as historia  # noqa: E402  (série real e inscrições pelas premissas da Sprint 3)
from pipeline.governanca import equidade  # noqa: E402
from pipeline.ml import experimento  # noqa: E402
from pipeline.simulacao import recuperacao as rec  # noqa: E402
from pipeline.tabelas import escrever_tabela, ler_tabela  # noqa: E402

SAIDA = RAIZ / "reports" / "sprint5" / "recuperacao"
TEMPORARIA = RAIZ / "saida" / "cenario_recuperacao"
CORTE = np.datetime64("2026-07-31")
CONTAS_ESTOQUE = ("1.1.2.5.0.00.00", "1.2.1.1.1.04.00")        # dívida ativa tributária, curto e longo prazo
COPIAR = ["data/pronto/setores_socioeconomia.csv", "data/pronto/quadras_socioeconomia.csv",
          "data/pronto/qualidade_dados.json", "data/limpo/setores_ibge.csv",
          "data/protegido/cadastro_iptu_social.csv", "configs/sprint5.yaml"]
# π só é compatível com a taxa real e com a prescrição (pagador típico paga em até 5 anos) entre ≈ 0,25 e 0,37
# (varredura em `faixa_viavel`); por isso os cenários ficam dentro dessa faixa.
CENARIOS = [("estrutura, sem heterogeneidade (π = 0,30)", 0.30, 0.0, 0.0),
            ("π = 0,25, heterogeneidade moderada", 0.25, 0.5, -0.5),
            ("π = 0,30, heterogeneidade moderada", 0.30, 0.5, -0.5),
            ("π = 0,36, heterogeneidade moderada", 0.36, 0.5, -0.5),
            ("π = 0,30, heterogeneidade forte", 0.30, 1.0, -1.0)]
VARREDURA_PI = (0.15, 0.20, 0.25, 0.30, 0.34, 0.36, 0.38, 0.40, 0.45, 0.50, 0.70)


def faixa_viavel(insc: dict[int, float], alvo: float, anos: list[int]) -> list[dict]:
    """Para cada π, se existe λ que reproduz a taxa real com o pagador típico pagando antes da prescrição."""
    linhas = []
    for pi in VARREDURA_PI:
        c = rec.calibrar_lambda(insc, pi, alvo, anos)
        linhas.append({"pi": pi, "viavel": bool(c["exata"]), "lambda": c["lam"],
                       "mediana_pagamento_anos": float(c["mediana_pagamento_anos"]),
                       "primeiro_ano": pi * (1 - float(np.exp(-c["lam"])))})
    return linhas


def indicador_real() -> pd.DataFrame:
    e = ler_tabela(RAIZ / "data" / "limpo" / "estoque_divida_ativa_siconfi.csv", dtype={"conta": str})
    estoque = (e.loc[e["conta"].isin(CONTAS_ESTOQUE)].groupby("ano")["valor_centavos"].sum() / 1e8).to_dict()
    r = ler_tabela(RAIZ / "data" / "pronto" / "receita_tributaria.csv", dtype={"ano": int})
    r = r.loc[r["componente"].isin(["DIVIDA_ATIVA", "DIVIDA_ATIVA_MULTAS_JUROS"]) & (r["ano"] <= 2025)]
    recebido = (r.groupby("ano")["valor_nominal_centavos"].sum() / 1e8).to_dict()
    return rec.taxa_observada({int(k): float(v) for k, v in estoque.items()},
                              {int(k): float(v) for k, v in recebido.items()})


def montar(destino: Path, base: pd.DataFrame) -> Path:
    if destino.exists():
        shutil.rmtree(destino)
    for rel in COPIAR:
        (destino / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(RAIZ / rel, destino / rel)
    escrever_tabela(destino / "data/pronto/base_analitica_creditos.csv.gz", base)
    return destino / "configs/sprint5.yaml"


def fila(predicoes: pd.DataFrame) -> dict:
    t = predicoes.loc[predicoes["split"] == "teste"].assign(
        valor_esperado_centavos=lambda d: np.round(d["principal_centavos"] * d["y_prob"]))
    dev = t.groupby("id_imovel", as_index=False).agg(valor_esperado_centavos=("valor_esperado_centavos", "sum"),
                                                    principal=("principal_centavos", "sum"),
                                                    quintil=("quintil_renda", "first"))
    topo = set(equidade.lista_de_acao(dev, 0.10, "valor_esperado_centavos").tolist())
    q = dev.assign(sel=dev["id_imovel"].isin(topo)).groupby("quintil")["sel"].mean()
    return {"fila_q1": float(q.loc[1]), "fila_q5": float(q.loc[5]),
            "spearman_fila_principal": float(spearmanr(dev["valor_esperado_centavos"], dev["principal"]).statistic)}


def rodar(nome: str, base: pd.DataFrame, valor: pd.Series, r: rec.Recuperacao, pasta: Path) -> dict:
    protocolo = montar(pasta, rec.reamostrar_pagamentos(base, valor, r, CORTE))
    ctx = experimento.preparar(pasta, protocolo)
    d = experimento.conjuntos(ctx, "M2")
    t = experimento.treinar(ctx, "M2", d)
    a = experimento.avaliar(ctx, "M2", d, t, "cenario-recuperacao")
    p = a.metricas["probabilidade"]
    return {"cenario": nome, "pi": r.pi, "lambda": r.lam, "g_valor": r.g_valor, "g_hist": r.g_hist,
            "familia": t.selecao.escolhido, "supera_referencia": bool(t.selecao.supera_referencia),
            "roc_auc": p["roc_auc"], "average_precision": p["average_precision"], "prevalencia": p["media_observada"],
            "ganho_brier_sobre_constante": p["ganho_brier_sobre_constante"], **fila(a.predicoes)}


def main() -> int:
    taxas = indicador_real()
    alvo = float(taxas["taxa"].median())
    principal, _ = historia.series()
    insc = historia.inscricoes(principal)
    anos = [int(a) for a in taxas["ano"]]
    base = ler_tabela(RAIZ / "data/pronto/base_analitica_creditos.csv.gz", dtype={"cd_setor": str})
    imoveis = ler_tabela(RAIZ / "data/pronto/simulacao_imoveis.csv.gz")
    valor = pd.Series(imoveis["valor_relativo"].to_numpy(dtype=float), index=imoveis["id_imovel"].to_numpy())
    calibracoes, resultados = {}, []
    for k, (nome, pi, gv, gh) in enumerate(CENARIOS):
        if pi not in calibracoes:
            calibracoes[pi] = rec.calibrar_lambda(insc, pi, alvo, anos)
        r = rec.Recuperacao(pi=pi, lam=calibracoes[pi]["lam"], g_valor=gv, g_hist=gh)
        resultados.append(rodar(nome, base, valor, r, TEMPORARIA / f"c{k}"))
        print(json.dumps(resultados[-1]), flush=True)   # ASCII: o console do Windows não imprime π
    SAIDA.mkdir(parents=True, exist_ok=True)
    escrever_tabela(SAIDA / "indicador_real.csv", taxas)
    escrever_tabela(SAIDA / "cenarios.csv", pd.DataFrame(resultados))
    sensibilidade_alvo = {f"{q:.2f}": rec.calibrar_lambda(insc, 0.30, float(taxas["taxa"].quantile(q)), anos)["lam"]
                          for q in (0.25, 0.75)}
    resumo = {"alvo_mediana_taxa_real": alvo, "taxa_real_min": float(taxas["taxa"].min()),
              "taxa_real_max": float(taxas["taxa"].max()), "anos": anos,
              "faixa_viavel_pi": faixa_viavel(insc, alvo, anos), "lambda_pi_030_nos_quartis_da_taxa": sensibilidade_alvo,
              "calibracao_lambda": {str(p): c for p, c in calibracoes.items()},
              "primeiro_ano_por_pi": {str(p): p * (1 - np.exp(-c["lam"])) for p, c in calibracoes.items()},
              "cenarios": resultados, "oficial_v2": {"roc_auc_m2": 0.5072, "nota": "regra de 12% ao ano, constante"}}
    (SAIDA / "cenarios.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
                                        newline="\n")
    shutil.rmtree(TEMPORARIA, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
