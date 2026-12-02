"""Model Card, seção 8: matriz de confusão, MCC, referências sem modelo e intervalos por bootstrap de imóveis."""
from __future__ import annotations

import math

import numpy as np
import pytest
from sklearn.metrics import average_precision_score, f1_score, matthews_corrcoef

from pipeline.governanca import desempenho
from pipeline.ml import avaliacao

pytestmark = pytest.mark.sprint5


def test_matriz_e_medidas_num_exemplo_feito_a_mao():
    y = np.array([1, 1, 1, 0, 0, 0, 0, 1])
    p = np.array([0.9, 0.8, 0.2, 0.7, 0.1, 0.3, 0.2, 0.6])
    r = desempenho.no_limiar(y, p, 0.5)
    assert (r["vp"], r["fp"], r["fn"], r["vn"]) == (3, 1, 1, 3)
    for chave in ("precisao", "recall", "especificidade", "valor_preditivo_negativo", "acuracia_balanceada"):
        assert r[chave] == pytest.approx(0.75), chave
    assert r["f1"] == pytest.approx(f1_score(y, p >= 0.5))
    assert r["mcc"] == pytest.approx((3 * 3 - 1 * 1) / math.sqrt(4 * 4 * 4 * 4))
    assert r["mcc"] == pytest.approx(matthews_corrcoef(y, p >= 0.5))
    assert r["taxa_falsos_positivos"] == pytest.approx(1 - r["especificidade"])


def test_referencias_sem_modelo():
    y = np.array([1] * 30 + [0] * 70)
    t = desempenho.referencias_triviais(y)
    assert t["marcar_todos"]["f1"] == pytest.approx(2 * 0.3 / 1.3)
    assert t["marcar_todos"]["recall"] == 1.0 and t["marcar_todos"]["mcc"] == 0.0
    assert t["marcar_ninguem"]["acuracia"] == pytest.approx(0.7) and t["marcar_ninguem"]["mcc"] == 0.0
    assert math.isnan(t["marcar_ninguem"]["precisao"])        # sem marcados, a precisão é indefinida, não zero


def _amostra(n: int = 300, grupos: int = 80) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(7)
    y = (rng.random(n) < 0.35).astype(int)
    p = np.clip(0.35 + 0.25 * (y - 0.35) + rng.normal(0, 0.2, n), 0, 1)
    return y, p, rng.integers(0, grupos, n)


def test_bootstrap_com_pesos_reproduz_o_bootstrap_do_treino():
    y, p, grupos = _amostra()
    ref = avaliacao.bootstrap(y, p, grupos, lambda a, b: float(average_precision_score(a, b)), 40, 123)
    medida = {"ap": lambda a, b, w: float(average_precision_score(a, b, sample_weight=w))}
    novo = desempenho.bootstrap(y, p, grupos, medida, 40, 123)["ap"]
    assert novo["estimativa"] == pytest.approx(ref["estimativa"])
    assert novo["ic95"] == pytest.approx(ref["ic95"], abs=1e-12)
    assert novo["erro_padrao"] == pytest.approx(ref["erro_padrao"], abs=1e-12)
    assert novo["reamostras_validas"] == ref["reamostras_validas"]


def test_medidas_com_peso_unitario_sao_as_medidas_comuns():
    y, p, _ = _amostra()
    uns, r = np.ones(len(y)), desempenho.no_limiar(y, p, 0.4)
    medidas = desempenho.medidas_com_peso(0.4)
    for chave in ("f1", "mcc", "acuracia_balanceada"):
        assert medidas[chave](y, p, uns) == pytest.approx(r[chave]), chave
