"""Alternativa 3 (ADR-ML-15): a desocupação entra na regra sem mudar o anexo B quando não é informada."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from pipeline.simulacao import recuperacao as rec

pytestmark = pytest.mark.sprint5


def _base(n: int = 400) -> tuple[pd.DataFrame, pd.Series]:
    rng = np.random.default_rng(3)
    linhas = []
    for imovel in range(1, n + 1):
        for k, ano in enumerate((2021, 2022, 2023)):
            inad = int(rng.random() < 0.4)
            linhas.append({"id_credito": len(linhas) + 1, "id_imovel": imovel, "exercicio": ano, "inadimplente": inad,
                           "data_inscricao": f"{ano}-06-01" if inad else None,
                           "data_pagamento": None if inad else f"{ano}-03-01"})
    valor = pd.Series(np.exp(rng.normal(0, 0.5, n)), index=np.arange(1, n + 1))
    return pd.DataFrame(linhas), valor


def test_sem_desocupacao_a_regra_e_a_do_anexo_b():
    base, valor = _base()
    r = rec.Recuperacao(pi=0.3, lam=0.4, g_valor=0.5, g_hist=-0.5)
    antes = rec.reamostrar_pagamentos(base, valor, r, np.datetime64("2026-07-31"))
    com_zero = rec.reamostrar_pagamentos(base, valor, rec.Recuperacao(pi=0.3, lam=0.4, g_valor=0.5, g_hist=-0.5,
                                                                       g_desocupado=0.0), np.datetime64("2026-07-31"),
                                         pd.Series(1, index=valor.index))
    pd.testing.assert_series_equal(antes["data_pagamento"], com_zero["data_pagamento"])


def test_desocupado_tem_menos_chance_de_um_dia_pagar_e_a_media_se_mantem():
    rng = np.random.default_rng(5)
    valor, atrasos = np.exp(rng.normal(0, 0.5, 2000)), rng.integers(0, 3, 2000)
    desocupado = (rng.random(2000) < 0.2).astype(float)
    pi = rec.probabilidade_pagar(valor, atrasos, rec.Recuperacao(pi=0.3, lam=0.2, g_desocupado=-0.5), desocupado)
    assert pi.mean() == pytest.approx(0.3, abs=1e-6)
    assert pi[desocupado == 1].mean() < pi[desocupado == 0].mean()


def test_desocupacao_sorteada_pela_taxa_do_setor_e_media_para_setor_sem_taxa():
    setores = pd.Series(["A"] * 20000 + ["B"] * 20000 + ["C"] * 20000)
    taxas = pd.Series({"A": 0.1, "B": 0.5, "C": np.nan})
    d = rec.sortear_desocupacao(setores, taxas, 7)
    assert set(d.unique()) <= {0, 1}
    assert d[setores == "A"].mean() == pytest.approx(0.1, abs=0.01)
    assert d[setores == "B"].mean() == pytest.approx(0.5, abs=0.01)
    assert d[setores == "C"].mean() == pytest.approx(0.3, abs=0.01)   # média das taxas conhecidas
    pd.testing.assert_series_equal(d, rec.sortear_desocupacao(setores, taxas, 7))
