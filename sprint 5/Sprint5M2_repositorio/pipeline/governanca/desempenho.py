"""Desempenho de um modelo binário: matriz de confusão, medidas no limiar, referências triviais e intervalos.

Complementa `pipeline.ml.avaliacao` com o que o Model Card (seção 8) precisa e o pacote não grava: especificidade,
valor preditivo negativo, acurácia balanceada e o coeficiente de correlação de Matthews (MCC), que resume as
quatro células da matriz e vale 0 no acaso (Matthews, 1975; Chicco e Jurman, 2020). As referências triviais —
marcar todos e não marcar ninguém — mostram quando um F1 ou uma acurácia altos não dizem nada.

O bootstrap reamostra imóveis com reposição exatamente como `avaliacao.bootstrap` (mesma semente, mesmos
sorteios), mas calcula cada medida com pesos — o número de vezes que cada imóvel foi sorteado —, o que dá o mesmo
resultado sem copiar as linhas a cada reamostra e permite várias medidas sobre os mesmos sorteios.
"""
from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np
from sklearn.metrics import (average_precision_score, balanced_accuracy_score, brier_score_loss, confusion_matrix,
                             f1_score, matthews_corrcoef, roc_auc_score)

Medida = Callable[[np.ndarray, np.ndarray, np.ndarray], float]


def _razao(a: float, b: float) -> float:
    return float(a / b) if b else math.nan


def no_limiar(y: np.ndarray, p: np.ndarray, limiar: float) -> dict:
    """Matriz de confusão (classe positiva = 1) e as medidas que dela derivam, no limiar fixo."""
    previsto = (np.asarray(p) >= limiar).astype(int)
    vn, fp, fn, vp = (int(x) for x in confusion_matrix(y, previsto, labels=[0, 1]).ravel())
    n = vn + fp + fn + vp
    recall, especificidade = _razao(vp, vp + fn), _razao(vn, vn + fp)
    return {"n": n, "limiar": float(limiar), "prevalencia": _razao(vp + fn, n), "vp": vp, "fp": fp, "fn": fn,
            "vn": vn, "taxa_prevista_positiva": _razao(vp + fp, n), "acuracia": _razao(vp + vn, n),
            "acuracia_balanceada": (recall + especificidade) / 2, "precisao": _razao(vp, vp + fp),
            "valor_preditivo_negativo": _razao(vn, vn + fn), "recall": recall, "especificidade": especificidade,
            "taxa_falsos_positivos": _razao(fp, fp + vn), "taxa_falsos_negativos": _razao(fn, fn + vp),
            "f1": _razao(2 * vp, 2 * vp + fp + fn), "mcc": float(matthews_corrcoef(y, previsto))}


def referencias_triviais(y: np.ndarray) -> dict:
    """O que se obtém sem modelo: marcar todos (F1 = 2π/(1+π)) e não marcar ninguém (acurácia = 1 − π)."""
    y = np.asarray(y)
    return {"marcar_todos": no_limiar(y, np.ones(len(y)), 1.0), "marcar_ninguem": no_limiar(y, np.zeros(len(y)), 1.0)}


def medidas_com_peso(limiar: float) -> dict[str, Medida]:
    """Medidas calculadas com peso por linha, para o bootstrap; as de limiar usam o limiar fixo do pacote."""
    def marcado(p: np.ndarray) -> np.ndarray:
        return (p >= limiar).astype(int)
    return {
        "roc_auc": lambda y, p, w: float(roc_auc_score(y, p, sample_weight=w)),
        "average_precision": lambda y, p, w: float(average_precision_score(y, p, sample_weight=w)),
        "brier": lambda y, p, w: float(brier_score_loss(y, p, sample_weight=w)),
        "f1": lambda y, p, w: float(f1_score(y, marcado(p), sample_weight=w)),
        "mcc": lambda y, p, w: float(matthews_corrcoef(y, marcado(p), sample_weight=w)),
        "acuracia_balanceada": lambda y, p, w: float(balanced_accuracy_score(y, marcado(p), sample_weight=w)),
    }


def bootstrap(y: np.ndarray, p: np.ndarray, grupos: np.ndarray, medidas: dict[str, Medida], reamostras: int,
              semente: int) -> dict[str, dict]:
    """Erro-padrão e intervalo percentil de 95% de cada medida, reamostrando grupos (imóveis) com reposição."""
    y, p = np.asarray(y), np.asarray(p, dtype=float)
    rng = np.random.default_rng(semente)
    unicos, posicao = np.unique(grupos, return_inverse=True)
    valores: dict[str, list[float]] = {nome: [] for nome in medidas}
    for _ in range(reamostras):
        sorteados = rng.integers(0, len(unicos), len(unicos))
        peso = np.bincount(sorteados, minlength=len(unicos))[posicao]
        usados = peso > 0
        if len(np.unique(y[usados])) < 2:
            continue
        for nome, medida in medidas.items():
            valores[nome].append(medida(y[usados], p[usados], peso[usados].astype(float)))
    uns = np.ones(len(y))
    return {nome: {"estimativa": medida(y, p, uns), "erro_padrao": float(np.std(valores[nome], ddof=1)),
                   "ic95": [float(np.percentile(valores[nome], 2.5)), float(np.percentile(valores[nome], 97.5))],
                   "reamostras_validas": len(valores[nome])} for nome, medida in medidas.items()}
