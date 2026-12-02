"""Desempenho do M1 e do M2 (pacote v2) no conjunto de teste: matriz de confusão, MCC, F1, AUC e outras medidas.

Lê as previsões de teste gravadas no treino (reports/sprint5/predicoes_m*.csv.gz) e o limiar fixo do pacote,
calcula a matriz de confusão e as medidas no limiar, as medidas de probabilidade, as referências sem modelo e
os intervalos de 95% por bootstrap de imóveis (semente e número de reamostras do protocolo). Antes de gravar,
confere que a matriz é a mesma do metrics.json do pacote e que o intervalo da métrica principal reproduz o do
treino; se não reproduzir, para sem gravar.

Grava reports/sprint5/desempenho/desempenho.json e desempenho.csv.
Uso: python scripts/desempenho_sprint5.py   (≈ 1 min)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from pipeline.governanca import desempenho  # noqa: E402
from pipeline.ml import artefatos, avaliacao, config  # noqa: E402
from pipeline.tabelas import escrever_tabela  # noqa: E402

PROTOCOLO = RAIZ / "configs" / "sprint5_v3.yaml"
SAIDA = RAIZ / "reports" / "sprint5" / "desempenho"
PRINCIPAL = {"average_precision": "average_precision", "neg_brier_score": "brier"}
TOLERANCIA = 1e-9


def _teste(tarefa: str) -> pd.DataFrame:
    df = pd.read_csv(RAIZ / "reports" / "sprint5" / f"predicoes_{tarefa.lower()}.csv.gz", sep=None, engine="python",
                     encoding="utf-8-sig")
    return df.loc[df["split"] == "teste"].reset_index(drop=True)


def _conferir(tarefa: str, r: dict, pacote: dict) -> dict:
    """A matriz tem de ser a do pacote, e o intervalo da métrica principal, o mesmo do treino."""
    c, b = pacote["classificacao"], pacote["bootstrap_metrica_principal"]
    principal = r["ic95"][PRINCIPAL[pacote["metrica_principal"]]]
    conferencia = {"matriz_igual_a_do_pacote": all(r["no_limiar"][k] == c[k] for k in ("vp", "fp", "fn", "vn")),
                   "ic_da_metrica_principal_igual_ao_do_treino":
                       all(abs(a - x) < TOLERANCIA for a, x in zip(principal["ic95"], b["ic95"]))}
    if not all(conferencia.values()):
        raise SystemExit(f"{tarefa}: o desempenho recalculado não reproduz o do pacote: {conferencia}")
    return conferencia


def _tarefa(tarefa: str, m: dict, pacote: dict, p: config.Protocolo) -> dict:
    df = _teste(tarefa)
    y, prob = df["y_real"].to_numpy(dtype=int), df["y_prob"].to_numpy(dtype=float)
    limiar = float(m["limiar"])
    r = {"conjunto": "teste", "n": int(len(df)), "imoveis": int(len(np.unique(df["id_imovel"].to_numpy()))), "limiar": limiar,
         "no_limiar": desempenho.no_limiar(y, prob, limiar),
         "probabilidade": avaliacao.probabilidade(y, prob, float(m["prevalencia_treino"])),
         "sem_modelo": {**desempenho.referencias_triviais(y), "constante": pacote["referencia_no_teste"]},
         "ic95": desempenho.bootstrap(y, prob, df["id_imovel"].to_numpy(), desempenho.medidas_com_peso(limiar),
                                      p.reamostras_bootstrap, p.semente),
         "topo_10": next(t for t in pacote["topo"] if abs(t["fracao"] - 0.10) < 1e-12)}
    r["conferencia"] = _conferir(tarefa, r, pacote)
    return r


def _tabela(resultado: dict) -> pd.DataFrame:
    linhas = []
    for tarefa in ("M1", "M2"):
        r = resultado[tarefa]
        medidas = {**r["no_limiar"], **{k: v for k, v in r["probabilidade"].items() if isinstance(v, float)}}
        for nome, valor in medidas.items():
            ic = r["ic95"].get(nome, {}).get("ic95", [np.nan, np.nan])
            linhas.append({"tarefa": tarefa, "medida": nome, "valor": valor, "ic95_inferior": ic[0],
                           "ic95_superior": ic[1]})
    return pd.DataFrame(linhas)


def main() -> int:
    p = config.carregar(PROTOCOLO)
    meta = artefatos.ler_metadados(RAIZ / p.pasta_modelos)
    metricas = json.loads((RAIZ / p.pasta_modelos / "metrics.json").read_text(encoding="utf-8"))
    resultado = {"versao_modelo": meta["versao_modelo"], "semente": p.semente,
                 "reamostras_bootstrap": p.reamostras_bootstrap}
    for tarefa in ("M1", "M2"):
        resultado[tarefa] = _tarefa(tarefa, meta["modelos"][tarefa], metricas[tarefa], p)
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / "desempenho.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n",
                                           encoding="utf-8", newline="\n")
    tabela = _tabela(resultado)
    escrever_tabela(SAIDA / "desempenho.csv", tabela)
    with pd.option_context("display.width", 200, "display.max_rows", 80):
        print(tabela.pivot(index="medida", columns="tarefa", values="valor"))
    for tarefa in ("M1", "M2"):
        print(tarefa, {k: [round(x, 4) for x in v["ic95"]] for k, v in resultado[tarefa]["ic95"].items()},
              resultado[tarefa]["conferencia"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
