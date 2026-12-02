"""Mitigação (RIA, seção 2): limiares por grupo e reponderação, cada uma com o próprio custo.

- Limiares por grupo (pós-processamento): na VALIDAÇÃO, cada quintil recebe o limiar que leva a sua taxa
  de falsos positivos à taxa global da validação; o limiar é aplicado uma única vez no teste (Hardt et al.,
  2016; Corbett-Davies et al., 2017, mostram que a regra ótima sob igualdade de erros usa limiares por grupo).
  O preço é usar a renda do setor na decisão, que o modelo proíbe como atributo (Lipton et al., 2017).
- Reponderação (pré-processamento): peso P(g)P(y)/P(g,y) em cada crédito do treino, para que grupo e rótulo
  fiquem independentes na amostra ponderada (Kamiran e Calders, 2012); a renda entra só no peso do treino.

O critério de adoção está pré-registrado em configs/governanca_sprint5.yaml.
"""
from __future__ import annotations

import math
from typing import cast

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.pipeline import Pipeline

from pipeline.governanca import equidade, explicacao


def limiares_por_grupo(prob: np.ndarray, y: np.ndarray, grupo: np.ndarray, alvo_fpr: float) -> dict[str, float]:
    """Limiar de cada grupo: o menor corte cuja taxa de falsos positivos na validação não passa do alvo."""
    limiares = {}
    for g in np.unique(grupo.astype(str)):
        negativos = np.sort(prob[(grupo.astype(str) == g) & (y == 0)])
        if len(negativos) == 0:
            continue
        k = int(math.floor(alvo_fpr * len(negativos)))           # quantos negativos podem ficar acima do corte
        limiares[str(g)] = float(np.nextafter(negativos[-k - 1], np.inf)) if k < len(negativos) else 0.0
    return limiares


def aplicar_limiares(prob: np.ndarray, grupo: np.ndarray, limiares: dict[str, float], padrao: float) -> np.ndarray:
    corte = np.array([limiares.get(str(g), padrao) for g in grupo], dtype=float)
    return (prob >= corte).astype(int)


def pesos_reponderacao(y: np.ndarray, grupo: np.ndarray) -> np.ndarray:
    """w(g, y) = P(g) P(y) / P(g, y): a amostra ponderada tem grupo e rótulo independentes."""
    tabela = pd.DataFrame({"g": grupo.astype(str), "y": y.astype(int)})
    n = len(tabela)
    pg = tabela["g"].map(tabela["g"].value_counts() / n).to_numpy(dtype=float)
    py = tabela["y"].map(tabela["y"].value_counts() / n).to_numpy(dtype=float)
    conjunta = tabela.groupby(["g", "y"])["y"].transform("size").to_numpy(dtype=float) / n
    return pg * py / conjunta


def reajustar_com_pesos(modelo_final: object, X: pd.DataFrame, y: np.ndarray, pesos: np.ndarray) -> object:
    """Mesma família e mesmos hiperparâmetros do pacote, reajustada no treino com os pesos."""
    novo = cast(Pipeline, clone(explicacao.desembrulhar(modelo_final)))
    return novo.fit(X, y, modelo__sample_weight=pesos)


def globais(y: np.ndarray, sel: np.ndarray) -> dict[str, float]:
    vp = float(np.sum((sel == 1) & (y == 1)))
    fp = float(np.sum((sel == 1) & (y == 0)))
    fn = float(np.sum((sel == 0) & (y == 1)))
    precisao = vp / (vp + fp) if vp + fp else math.nan
    recall = vp / (vp + fn) if vp + fn else math.nan
    f1 = 2 * precisao * recall / (precisao + recall) if precisao + recall else math.nan
    negativos = float(np.sum(y == 0))
    return {"precisao": precisao, "recall": recall, "f1": f1, "taxa_selecao": float(np.mean(sel)),
            "fpr": fp / negativos if negativos else math.nan}


def avaliar(nome: str, df: pd.DataFrame, sel: np.ndarray, grupo: str, suporte_minimo: int) -> dict:
    """Taxas por grupo, resumo dos três testes e métricas globais de uma regra de decisão."""
    dados = df.assign(sel=sel)
    tabela = equidade.por_grupo(dados, grupo, suporte_minimo)
    return {"tecnica": nome, "tabela": tabela, "resumo": equidade.resumo(tabela),
            "globais": globais(df["y"].to_numpy(dtype=int), sel)}


def decidir(referencia: dict, tecnica: dict, criterio: dict) -> dict:
    """Aplica o critério pré-registrado: menos disparidade de falsos positivos sem perder recall nem precisão."""
    base_fp, nova_fp = referencia["resumo"]["fpr"]["diferenca"], tecnica["resumo"]["fpr"]["diferenca"]
    reducao = 1 - nova_fp / base_fp if base_fp else math.nan
    perda_recall = referencia["globais"]["recall"] - tecnica["globais"]["recall"]
    perda_precisao = referencia["globais"]["precisao"] - tecnica["globais"]["precisao"]
    condicoes = {"reducao_diferenca_fp": reducao >= criterio["reducao_minima_diferenca_fp"],
                 "perda_recall": perda_recall <= criterio["perda_maxima_recall_global"],
                 "perda_precisao": perda_precisao <= criterio["perda_maxima_precisao_global"]}
    return {"tecnica": tecnica["tecnica"], "reducao_diferenca_fp": reducao, "perda_recall": perda_recall,
            "perda_precisao": perda_precisao, "condicoes": condicoes, "adotada": all(condicoes.values())}
