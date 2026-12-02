"""Base sintética v3 (alternativa 3, ADR-ML-15): a recuperação da dívida ativa segue a cura em mistura.

Passos, todos com a regra registrada em configs/recuperacao_v3.yaml antes do treino:
1. calibra λ com os dados oficiais (taxa real de recuperação do estoque, SICONFI + NUCLEOGOV) e confere que é o
   mesmo do anexo B;
2. sorteia a desocupação de cada imóvel (vago ou de uso ocasional) com a taxa do seu setor no Censo 2022;
3. refaz o pagamento das dívidas inscritas pela regra (pipeline/simulacao/recuperacao.py) — o vencimento, a
   inadimplência no vencimento e a inscrição não mudam, e por isso o rótulo do M1 também não;
4. recompõe situação, valor pago, saldo e tempo de atraso com as mesmas regras do gerador e da base analítica,
   depois de conferir que essa recomposição reproduz exatamente a base v2;
5. grava data/pronto/base_analitica_creditos_v3.csv.gz e a procedência (.procedencia.json).

Uso: python scripts/construir_base_v3.py   (≈ 1 min)
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))

import calibrar_recuperacao as historia  # noqa: E402
import cenario_recuperacao as cenario  # noqa: E402
from pipeline.atributos.base_analitica import ACIMA_DO_ULTIMO_TEMPO, FAIXAS_TEMPO, _dias_atraso, _faixas  # noqa: E402
from pipeline.simulacao import recuperacao as rec  # noqa: E402
from pipeline.simulacao.gerador import _com_juros, _dias, _situacao  # noqa: E402
from pipeline.tabelas import escrever_tabela, ler_tabela  # noqa: E402

REGRA = RAIZ / "configs" / "recuperacao_v3.yaml"
DERIVADAS = ("situacao_corte", "valor_pago_centavos", "saldo_corte_centavos", "tempo_inadimplencia_dias",
             "meses_inadimplencia", "faixa_tempo_inadimplencia")
DATAS = ("data_vencimento", "data_pagamento", "data_inscricao")


def _sha256(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def recompor(base: pd.DataFrame, corte: str, juros_mes: float) -> pd.DataFrame:
    """Colunas que dependem da data de pagamento, com as regras do gerador (Sprint 3) e da base analítica."""
    venc, pag, insc = (pd.to_datetime(base[c]).to_numpy(dtype="datetime64[D]") for c in DATAS)
    principal = base["valor_principal_centavos"].to_numpy(dtype=np.int64)
    inad = base["inadimplente"].to_numpy(dtype=bool)
    pago, inscrito = ~np.isnat(pag), ~np.isnat(insc)
    fim = np.full(len(base), np.datetime64(corte, "D"))
    tempo = np.where(inad, _dias_atraso(venc.astype("datetime64[ns]"), pag.astype("datetime64[ns]"),
                                        pd.Timestamp(corte).date()), 0)
    return pd.DataFrame({
        "situacao_corte": _situacao(inad, pago, inscrito),
        "valor_pago_centavos": np.where(pago, _com_juros(principal, _dias(pag, venc), juros_mes), 0),
        "saldo_corte_centavos": np.where(pago, 0, _com_juros(principal, _dias(fim, venc), juros_mes)),
        "tempo_inadimplencia_dias": tempo, "meses_inadimplencia": tempo // 30,
        "faixa_tempo_inadimplencia": _faixas(tempo, FAIXAS_TEMPO, ACIMA_DO_ULTIMO_TEMPO)}, index=base.index)


def conferir_recomposicao(base: pd.DataFrame, corte: str, juros_mes: float) -> None:
    """A recomposição tem de devolver, na base v2, exatamente as colunas que o gerador gravou."""
    refeita = recompor(base, corte, juros_mes)
    divergentes = [c for c in DERIVADAS if not np.array_equal(refeita[c].to_numpy().astype(str),
                                                             base[c].to_numpy().astype(str))]
    if divergentes:
        raise SystemExit(f"a recomposição não reproduz a base v2 nas colunas {divergentes}")


def calibrar_lambda(pi: float, conferencia: Path) -> dict:
    taxas = cenario.indicador_real()
    alvo = float(taxas["taxa"].median())
    principal, _ = historia.series()
    c = rec.calibrar_lambda(historia.inscricoes(principal), pi, alvo, [int(a) for a in taxas["ano"]])
    anexo_b = json.loads(conferencia.read_text(encoding="utf-8"))["calibracao_lambda"][str(pi)]["lam"]
    if abs(c["lam"] - anexo_b) > 1e-9:
        raise SystemExit(f"λ recalculado ({c['lam']}) difere do anexo B ({anexo_b})")
    return {**c, "alvo_taxa_real": alvo}


def desocupacao(cfg: dict) -> tuple[pd.Series, dict]:
    censo = ler_tabela(RAIZ / cfg["fonte"], dtype={"cd_setor": str}).set_index("cd_setor")
    taxa = censo[cfg["taxas"]].sum(axis=1, min_count=len(cfg["taxas"]))
    imoveis = ler_tabela(RAIZ / "data/pronto/simulacao_imoveis.csv.gz", dtype={"cd_setor": str}).set_index("id_imovel")
    d = rec.sortear_desocupacao(imoveis["cd_setor"], taxa, int(cfg["semente"]))
    resumo = {"imoveis": int(len(d)), "desocupados": int(d.sum()), "fracao": float(d.mean()),
              "setores_com_taxa": int(taxa.notna().sum()), "taxa_media_dos_setores": float(taxa.mean())}
    return d, resumo


def main() -> int:
    cfg = yaml.safe_load(REGRA.read_text(encoding="utf-8"))
    origem = RAIZ / cfg["base_origem"]
    base = ler_tabela(origem, dtype={"cd_setor": str})
    conferir_recomposicao(base, cfg["data_corte"], float(cfg["juros_mes"]))
    calib = calibrar_lambda(float(cfg["pi_medio"]), RAIZ / cfg["conferencia_lambda"])
    efeitos = cfg["efeitos_por_desvio"]
    regra = rec.Recuperacao(pi=float(cfg["pi_medio"]), lam=float(calib["lam"]),
                            g_valor=float(efeitos["valor_relativo_imovel"]), g_hist=float(efeitos["atrasos_anteriores"]),
                            semente=int(cfg["semente_pagamentos"]), g_desocupado=float(efeitos["imovel_desocupado"]))
    desocupado, resumo_desocupacao = desocupacao(cfg["desocupacao"])
    imoveis = ler_tabela(RAIZ / "data/pronto/simulacao_imoveis.csv.gz")
    valor = pd.Series(imoveis["valor_relativo"].to_numpy(dtype=float), index=imoveis["id_imovel"].to_numpy())
    nova = rec.reamostrar_pagamentos(base, valor, regra, np.datetime64(cfg["data_corte"]), desocupado)
    nova[list(DERIVADAS)] = recompor(nova, cfg["data_corte"], float(cfg["juros_mes"]))
    nova["imovel_desocupado"] = desocupado.reindex(nova["id_imovel"].to_numpy()).to_numpy(dtype=int)
    for coluna in DATAS:
        nova[coluna] = pd.to_datetime(nova[coluna]).dt.strftime("%Y-%m-%d")
    saida = RAIZ / cfg["saida"]
    escrever_tabela(saida, nova)
    inscritos = base["data_inscricao"].notna()
    situacoes = {"v2": base["situacao_corte"].value_counts().to_dict(), "v3": nova["situacao_corte"].value_counts().to_dict()}
    procedencia = {"regra": cfg, "regra_sha256": _sha256(REGRA), "base_origem_sha256": _sha256(origem),
                   "lambda": calib["lam"], "alvo_taxa_real": calib["alvo_taxa_real"],
                   "mediana_pagamento_anos": calib["mediana_pagamento_anos"], "desocupacao": resumo_desocupacao,
                   "dividas_inscritas": int(inscritos.sum()),
                   "pagas_depois_da_inscricao": {"v2": int((inscritos & base["data_pagamento"].notna()).sum()),
                                                 "v3": int((inscritos & nova["data_pagamento"].notna()).sum())},
                   "situacoes": {k: {str(a): int(b) for a, b in v.items()} for k, v in situacoes.items()},
                   "rotulo_m1_inalterado": bool((base["inadimplente"].to_numpy() == nova["inadimplente"].to_numpy()).all()),
                   "sha256": _sha256(saida)}
    saida.with_name(saida.name.replace(".csv.gz", ".procedencia.json")).write_text(
        json.dumps(procedencia, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: procedencia[k] for k in ("lambda", "desocupacao", "dividas_inscritas",
                                                  "pagas_depois_da_inscricao", "rotulo_m1_inalterado", "sha256")},
                     ensure_ascii=True, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
