"""Testes da Atividade Final de Engenharia de Software (Módulo 2 — Semanas 1 e 2)."""
from __future__ import annotations

from pathlib import Path
import sys
import pytest

RAIZ_ES = Path(__file__).resolve().parent.parent
if str(RAIZ_ES) not in sys.path:
    sys.path.insert(0, str(RAIZ_ES))

from src.main import CreditoTributarioSintetico, gerar_lista_apoio_governada  # noqa: E402


def test_exclui_protegidos_e_ordena_elegiveis() -> None:
    amostra = [
        CreditoTributarioSintetico(1, 10, 100_00, 0.45),
        CreditoTributarioSintetico(2, 20, 200_00, 0.90),
        CreditoTributarioSintetico(3, 30, 150_00, 0.65),
    ]
    res = gerar_lista_apoio_governada(amostra, imoveis_protegidos={20})
    assert [r["id_imovel"] for r in res] == [30, 10]
    assert all(r["revisao_humana_obrigatoria"] is True for r in res)


def test_falha_fechada_cadastro_protegidos_vazio() -> None:
    with pytest.raises(ValueError, match="Falha fechada"):
        gerar_lista_apoio_governada([], set())


def test_documentos_normalizados_com_extensao_markdown() -> None:
    docs = RAIZ_ES / "Documentos"
    assert (docs / "README.md").is_file()
    assert (docs / "ATIVIDADE_CONSOLIDADA.md").is_file()
    assert (docs / "MODELAGEM_UML.md").is_file()
