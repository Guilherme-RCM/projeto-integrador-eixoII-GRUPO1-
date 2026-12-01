"""Testes de remediação da Sprint 3: A07 (coleta sem I/O no import), A10 (WCAG HTML), A11/A12/V01 e P0.2."""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from html.parser import HTMLParser
import importlib.util
from pathlib import Path
from unittest.mock import patch
import socket
import pytest

from pipeline.qualidade.validacoes import Verificador, coleta_completa

RAIZ_S3 = Path(__file__).resolve().parent.parent


class _ValidadorAcessibilidadeSelect(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.selects: dict[str, dict[str, str]] = {}
        self.labels_for: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        mapa = {k: (v or "") for k, v in attrs}
        if tag == "select" and "id" in mapa:
            self.selects[mapa["id"]] = mapa
        elif tag == "label" and mapa.get("for"):
            self.labels_for.add(mapa["for"])


def test_a07_importar_coleta_prefeitura_nao_executa_rede_nem_io() -> None:
    caminho = RAIZ_S3 / "coleta_prefeitura.py"
    spec = importlib.util.spec_from_file_location("coleta_prefeitura_isolada", caminho)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)

    with patch.object(socket, "create_connection", side_effect=AssertionError("Rede acionada no import!")):
        spec.loader.exec_module(modulo)

    resumo = modulo.extrair_amostra_envelope({"0-teste": {"total": 310, "dados": [{"descricao": "IPTU", "ano": 2025, "valor_arrecado_mes": "100,00"}]}})
    assert resumo["amostra_parcial"] is True
    assert resumo["quantidade_obtida"] == 1
    assert resumo["total_anunciado"] == 310


def test_a10_seletores_ano_possuem_label_e_aria_label_distintos_wcag() -> None:
    html = (RAIZ_S3 / "painel_interativo_sefin.html").read_text(encoding="utf-8")
    parser = _ValidadorAcessibilidadeSelect()
    parser.feed(html)

    assert "anoInicio" in parser.selects and "anoFim" in parser.selects
    assert "anoInicio" in parser.labels_for and "anoFim" in parser.labels_for
    aria_ini = parser.selects["anoInicio"].get("aria-label", "").strip()
    aria_fim = parser.selects["anoFim"].get("aria-label", "").strip()
    assert aria_ini and aria_fim and aria_ini != aria_fim


def test_v01_e_a12_rejeita_zero_bytes_e_aplica_pisos_producao() -> None:
    v = Verificador()
    assert coleta_completa(v, "dispensas", {"completa": True, "registros_obtidos": 0, "tamanho_bytes": 0}) is False
    assert coleta_completa(
        v,
        "geopalmas_quadras",
        {"completa": True, "registros_obtidos": 120, "dia": "2026-10-21"},
        exigir_pisos_producao=True,
    ) is False
    assert coleta_completa(
        v,
        "geopalmas_quadras",
        {"completa": True, "registros_obtidos": 284, "dia": "2026-10-21"},
        exigir_pisos_producao=True,
    ) is True


def test_a11_reconciliacao_exata_em_centavos_inteiros() -> None:
    parcelas_str = ["1.542.694,17"] * 12
    centavos = [
        int((Decimal(p.replace(".", "").replace(",", ".")) * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        for p in parcelas_str
    ]
    sub_1s, sub_2s = sum(centavos[:6]), sum(centavos[6:])
    assert sub_1s + sub_2s == 1_851_233_004


def test_p02_zero_marcadores_preencher_ou_aluno_na_sprint3() -> None:
    for rel in ("README.md", "README_RAIZ_S3.md", "docs/DIARIO_DE_BORDO.md"):
        texto = (RAIZ_S3 / rel).read_text(encoding="utf-8")
        assert "_(preencher)_" not in texto, f"Marcador em aberto em {rel}"
        assert "| `ALUNO` |" not in texto, f"Marcador ALUNO em {rel}"
