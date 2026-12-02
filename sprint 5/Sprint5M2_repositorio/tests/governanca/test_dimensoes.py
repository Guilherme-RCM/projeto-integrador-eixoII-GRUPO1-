"""Anexo C: a inadimplência da quadra exclui o próprio imóvel e só usa vizinhos da mesma data de decisão."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

pytestmark = pytest.mark.sprint5
RAIZ = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location("dimensoes", RAIZ / "scripts" / "analisar_dimensoes_m1_m2.py")
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_inadimplencia_da_quadra_sem_o_proprio_imovel(script):
    c = pd.DataFrame({"t0": ["2025"] * 4 + ["2024"] * 2, "quadra_principal": ["a", "a", "a", "b", "a", "a"],
                      "x": [1.0, 0.0, np.nan, 1.0, 1.0, 1.0]})
    v = script._inadimplencia_da_quadra(c, "x").to_numpy()
    assert v[0] == pytest.approx(0.0)        # vizinhos de 2025 na quadra a: 0 e ausente → 0
    assert v[1] == pytest.approx(1.0)        # vizinhos: 1 e ausente → 1
    assert v[2] == pytest.approx(0.5)        # o próprio é ausente; vizinhos 1 e 0
    assert np.isnan(v[3])                    # sozinho na quadra: sem vizinho, sem valor
    assert v[4] == pytest.approx(1.0) and v[5] == pytest.approx(1.0)   # 2024 não se mistura com 2025


def test_grupos_da_carteira_so_usam_dimensoes_conhecidas(script):
    for colunas in script.GRUPOS.values():
        assert set(colunas) <= set(script.ORIGEM)
    assert not any(ok for c, (_, _, ok) in script.ORIGEM.items() if script.ORIGEM[c][1] == "sim")
