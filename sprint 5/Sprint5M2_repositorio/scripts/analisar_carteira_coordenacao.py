"""Correlações válidas para os dois alvos da carteira sintética da coordenação (PoC do PI2).

A carteira (`carteira_contribuintes.csv`, 20.000 contribuintes) foi gerada pelo `src/sintetico.py` da prova de
conceito da coordenação, calibrado por agregados oficiais da Sefin; nenhum registro é de pessoa real. Este
script responde a duas perguntas: a base está apta para uso na entrega? E quais correlações são VÁLIDAS para
prever `inadimplente_proximo_exercicio` e `divida_recuperada_12m`?

Uma correlação é chamada de válida só se passar em cinco filtros:
1. significância: p < 0,05 depois da correção de Benjamini e Hochberg (1995) para testes múltiplos;
2. estabilidade: o mesmo sinal e significância (p < 0,05) em cada uma de 5 partes disjuntas da base;
3. sem vazamento: o atributo descreve a situação antes do período do alvo (a base é um retrato sem datas,
   e por isso esse filtro é conceitual e declarado);
4. uso permitido: renda e território do setor, distância ao centro e a condição de IPTU Social não podem ser
   atributo do modelo (mesma regra de `pipeline/ml/dados.py`, PROIBIDAS, e do E3);
5. coerência com a literatura, registrada na tabela de saída.

Populações: os beneficiários do IPTU Social saem das duas (E3); a recuperação só é medida entre quem tem dívida.

Uso: python scripts/analisar_carteira_coordenacao.py [caminho do CSV]
     (padrão: data/externo/carteira_contribuintes_coordenacao.csv; saídas em reports/sprint5/carteira_coordenacao)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, spearmanr
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from pipeline.camadas import sha256_arquivo  # noqa: E402

PADRAO = RAIZ / "data" / "externo" / "carteira_contribuintes_coordenacao.csv"
SAIDA = RAIZ / "reports" / "sprint5" / "carteira_coordenacao"
SEMENTE, PARTES = 20261124, 5
NUMERICOS = ["area_construida_m2", "valor_venal", "valor_iptu_anual", "distancia_centro_km",
             "exercicios_inadimplentes_5a", "tempo_inadimplencia_dias", "valor_divida_consolidada",
             "qtd_parcelamentos_anteriores", "parcelamento_rompido", "qtd_notificacoes"]
CATEGORICOS = ["setor_urbano", "faixa_renda_setor", "tipo_imovel"]
PROIBIDOS = {"faixa_renda_setor": "renda do setor (atributo proibido)", "setor_urbano": "território (atributo proibido)",
             "distancia_centro_km": "território: intermediário da renda (atributo proibido)",
             "iptu_social": "grupo protegido: sai da população (E3)"}
LITERATURA = {
    ("inadimplente_proximo_exercicio", "exercicios_inadimplentes_5a"): "persistência do atraso (premissa da Sprint 3; "
    "variáveis de comportamento em modelos de crédito, Stepanova e Thomas, 2002)",
    ("inadimplente_proximo_exercicio", "valor_venal"): "inadimplência maior onde o valor venal é menor "
    "(Gobbo e Raiher, 2021); valor tributável influencia a inadimplência (Gering, Pinto e Vieira, 2021)",
    ("divida_recuperada_12m", "tempo_inadimplencia_dias"): "dívida mais antiga é mais difícil de recuperar "
    "(heterogeneidade, Vaupel, Manton e Stallard, 1979; cura em mistura, Dirick, Claeskens e Baesens, 2017)",
    ("divida_recuperada_12m", "qtd_notificacoes"): "sanção comunicada eleva o pagamento (Chirico, Inman e "
    "Loeffler, 2019); aqui a correlação também reflete o histórico, porque notificação cresce com o atraso",
}


def qualidade(df: pd.DataFrame) -> dict:
    """Regras de consistência que o próprio processo gerador implica; cada violação é contada."""
    tem = df["exercicios_inadimplentes_5a"] > 0
    regras = {
        "divida_so_com_exercicio_inadimplente": int(((df["valor_divida_consolidada"] > 0) != tem).sum()),
        "recuperada_so_com_divida": int(((df["divida_recuperada_12m"] == 1) & ~tem).sum()),
        "rompido_so_com_parcelamento": int(((df["parcelamento_rompido"] == 1) & (df["qtd_parcelamentos_anteriores"] == 0)).sum()),
        "notificacao_so_com_divida": int(((df["qtd_notificacoes"] > 0) & ~tem).sum()),
        "terreno_sem_area": int(((df["tipo_imovel"] == "terreno") & (df["area_construida_m2"] > 0)).sum()),
        "valores_negativos": int((df[NUMERICOS] < 0).sum().sum()),
    }
    return {"linhas": int(len(df)), "colunas": int(df.shape[1]), "nulos": int(df.isna().sum().sum()),
            "linhas_duplicadas": int(df.duplicated().sum()), "ids_unicos": bool(df["id_contribuinte"].is_unique),
            "violacoes_de_consistencia": regras, "iptu_social": int(df["iptu_social"].sum()),
            "taxas": {"inadimplente_proximo_exercicio": float(df["inadimplente_proximo_exercicio"].mean()),
                      "divida_recuperada_12m_entre_devedores": float(df.loc[tem, "divida_recuperada_12m"].mean())}}


def _bh(p: np.ndarray) -> np.ndarray:
    """Valores-p ajustados de Benjamini e Hochberg (1995)."""
    n, ordem = len(p), np.argsort(p)
    ajustado = np.empty(n)
    acumulado = 1.0
    for posicao in range(n - 1, -1, -1):
        i = ordem[posicao]
        acumulado = min(acumulado, p[i] * n / (posicao + 1))
        ajustado[i] = acumulado
    return ajustado


def correlacoes(df: pd.DataFrame, alvo: str) -> pd.DataFrame:
    """Spearman e AUC univariada de cada atributo numérico, com correção e estabilidade em 5 partes."""
    y = df[alvo].to_numpy()
    partes = np.random.default_rng(SEMENTE).integers(0, PARTES, len(df))
    linhas = []
    for c in NUMERICOS:
        x = df[c].to_numpy(dtype=float)
        rho, p = spearmanr(x, y)
        estavel = all(np.sign(spearmanr(x[partes == k], y[partes == k])[0]) == np.sign(rho)
                      and spearmanr(x[partes == k], y[partes == k])[1] < 0.05 for k in range(PARTES))
        auc = roc_auc_score(y, x) if np.std(x) > 0 else 0.5
        linhas.append({"alvo": alvo, "atributo": c, "spearman": float(rho), "p": float(p), "auc_univariada": float(auc),
                       "estavel_5_partes": bool(estavel)})
    for c in CATEGORICOS:
        tabela = pd.crosstab(df[c], df[alvo])
        chi2, p, _, _ = chi2_contingency(tabela)
        v = float(np.sqrt(chi2 / (len(df) * (min(tabela.shape) - 1))))
        estavel = all(chi2_contingency(pd.crosstab(df.loc[partes == k, c], df.loc[partes == k, alvo]))[1] < 0.05
                      for k in range(PARTES))
        linhas.append({"alvo": alvo, "atributo": c, "spearman": np.nan, "cramer_v": v, "p": float(p),
                       "auc_univariada": np.nan, "estavel_5_partes": bool(estavel)})
    t = pd.DataFrame(linhas)
    t["p_ajustado_bh"] = _bh(t["p"].to_numpy())
    t["uso"] = t["atributo"].map(lambda a: PROIBIDOS.get(a, "permitido"))
    t["literatura"] = [LITERATURA.get((alvo, a), "") for a in t["atributo"]]
    t["valida"] = (t["p_ajustado_bh"] < 0.05) & t["estavel_5_partes"] & t["uso"].eq("permitido")
    return t.sort_values("p", kind="stable", ignore_index=True)


def capacidade(df: pd.DataFrame, alvo: str, atributos: list[str]) -> dict:
    """Regressão logística com validação cruzada estratificada (5 dobras): AUC e AP fora da amostra."""
    X = pd.get_dummies(df[atributos], drop_first=True, dtype=float)
    y = df[alvo].to_numpy()
    dobras = StratifiedKFold(5, shuffle=True, random_state=SEMENTE)
    prob = cross_val_predict(make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)), X, y, cv=dobras,
                             method="predict_proba")[:, 1]
    return {"atributos": atributos, "n": int(len(y)), "prevalencia": float(y.mean()),
            "roc_auc": float(roc_auc_score(y, prob)), "average_precision": float(average_precision_score(y, prob))}


def main(argv: list[str]) -> int:
    caminho = Path(argv[0]) if argv else PADRAO
    df = pd.read_csv(caminho, sep=";", encoding="utf-8-sig")
    base = df.loc[df["iptu_social"] == 0].reset_index(drop=True)                  # E3: protegidos fora
    devedores = base.loc[base["exercicios_inadimplentes_5a"] > 0].reset_index(drop=True)
    permitidos = [c for c in NUMERICOS if c not in PROIBIDOS] + ["tipo_imovel"]
    todos = NUMERICOS + CATEGORICOS
    t_inad = correlacoes(base, "inadimplente_proximo_exercicio")
    t_rec = correlacoes(devedores, "divida_recuperada_12m")
    resultado = {
        "arquivo_sha256": sha256_arquivo(caminho), "qualidade": qualidade(df),
        "populacoes": {"inadimplencia": int(len(base)), "recuperacao_devedores": int(len(devedores))},
        "modelos": {"inadimplencia_permitidos": capacidade(base, "inadimplente_proximo_exercicio", permitidos),
                    "inadimplencia_com_proibidos": capacidade(base, "inadimplente_proximo_exercicio", todos),
                    "recuperacao_permitidos": capacidade(devedores, "divida_recuperada_12m", permitidos),
                    "recuperacao_com_proibidos": capacidade(devedores, "divida_recuperada_12m", todos)},
        "validas": {"inadimplente_proximo_exercicio": t_inad.loc[t_inad["valida"], "atributo"].tolist(),
                    "divida_recuperada_12m": t_rec.loc[t_rec["valida"], "atributo"].tolist()}}
    SAIDA.mkdir(parents=True, exist_ok=True)
    pd.concat([t_inad, t_rec]).to_csv(SAIDA / "correlacoes.csv", sep=";", index=False, encoding="utf-8-sig")
    (SAIDA / "resumo.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
                                       newline="\n")
    print(json.dumps(resultado, ensure_ascii=False, indent=1))
    with pd.option_context("display.width", 220, "display.max_columns", 20):
        print(pd.concat([t_inad, t_rec])[["alvo", "atributo", "spearman", "auc_univariada", "p_ajustado_bh",
                                          "estavel_5_partes", "uso", "valida"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
