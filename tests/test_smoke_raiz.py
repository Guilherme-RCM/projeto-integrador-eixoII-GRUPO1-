"""Testes de fumaça da raiz do repositório (Entrega 01 — Engenharia de Software e Governança)."""
from __future__ import annotations

from pathlib import Path
import sys
import pytest

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.main import PASTAS_ENTREGAS, RegistroReceitaSintetico, executar_autodiagnostico  # noqa: E402


def test_autodiagnostico_confirma_5_pastas_e_calculo_centavos() -> None:
    res = executar_autodiagnostico(RAIZ)
    assert res["status"] == "OK"
    assert res["entregas_encontradas"] == len(PASTAS_ENTREGAS) == 5
    assert res["taxa_realizacao_teste"] == 0.37


def test_rejeita_valores_negativos_ou_exercicio_invalido() -> None:
    with pytest.raises(ValueError, match="negativos"):
        RegistroReceitaSintetico(2025, "IPTU", 100, -5).validar()
    with pytest.raises(ValueError, match="Exercicio"):
        RegistroReceitaSintetico(1990, "IPTU", 100, 50).validar()


def test_governanca_raiz_ci_licenca_e_minimizacao_a04_a05_a15() -> None:
    assert (RAIZ / ".github" / "workflows" / "qualidade.yml").is_file()
    assert (RAIZ / "LICENSE").is_file()
    assert (RAIZ / "NOTICE.md").is_file()
    assert (RAIZ / "dados" / "INVENTARIO_FONTES_EXTERNAS.md").is_file()
    assert not (RAIZ / "dados" / "servidores.csv").exists()
    assert not (RAIZ / "dados" / "dispensas.csv").exists()
    assert not (RAIZ / "dados" / "estagiarios.csv").exists()


def test_ensaio_defesa_ponta_a_ponta_cinco_etapas_aprovadas() -> None:
    from scripts.ensaio_defesa_ponta_a_ponta import executar_ensaio_ponta_a_ponta

    rel = executar_ensaio_ponta_a_ponta(salvar_json=False)
    assert rel["pronto_para_defesa_banca"] is True
    assert rel["etapas_aprovadas"] == rel["total_etapas"] == 5
