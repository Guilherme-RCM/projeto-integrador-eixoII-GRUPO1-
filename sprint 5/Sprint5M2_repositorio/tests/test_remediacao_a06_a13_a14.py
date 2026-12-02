"""Testes das remediações A06, A13, A14, A15 e bloqueio do lote histórico S4 no pacote v3."""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
import pytest

from app.qt import servico as servico_qt
from etl.carregar_receita import ler_snapshot_atomico
from etl.sql_runner import (
    comandos,
    contem_ddl_destrutivo,
    executar_arquivo,
    preparar_banco,
    validar_seguranca_execucao_sql,
)
from pipeline.ml.painel import ErroLote

RAIZ_REPO = Path(__file__).resolve().parent.parent
DIR_LEITOR = RAIZ_REPO / "propostas" / "leitor_identidades"


class _CursorFalso:
    def __init__(self, banco: str) -> None:
        self.banco = banco
        self.executados: list[str] = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, sql: str) -> None:
        self.executados.append(sql)

    def fetchone(self):
        return (self.banco,)


class _ConexaoFalsa:
    def __init__(self, banco: str) -> None:
        self.db = banco
        self.cur = _CursorFalso(banco)
        self.commits = 0

    def cursor(self):
        return self.cur

    def commit(self) -> None:
        self.commits += 1


def test_a06_bloqueia_drop_em_banco_persistente_e_aceita_migracao_v002() -> None:
    con_prod = _ConexaoFalsa("pi2_tributario")
    cmds = comandos("DROP TABLE IF EXISTS orgao;")
    assert contem_ddl_destrutivo(cmds) is True
    with pytest.raises(PermissionError, match="Gate A06"):
        validar_seguranca_execucao_sql(con_prod, cmds, permitir_reset_laboratorio=True)
    with pytest.raises(PermissionError, match="Gate A06"):
        preparar_banco(con_prod, com_seed=False)

    arq_mig = RAIZ_REPO / "sql" / "migrations" / "V002__tabelas_retorno_ml.sql"
    assert executar_arquivo(con_prod, arq_mig, permitir_reset_laboratorio=False) == 4


def test_a13_leitura_atomica_unica_para_hash_e_csv() -> None:
    amostra = RAIZ_REPO / "data" / "amostra" / "receita_amostra_10.csv"
    leituras = 0
    original = Path.read_bytes

    def contar(self: Path) -> bytes:
        nonlocal leituras
        if self == amostra:
            leituras += 1
        return original(self)

    with patch.object(Path, "read_bytes", contar):
        sha, tam, cabecalho, linhas = ler_snapshot_atomico(amostra)

    assert leituras == 1 and len(sha) == 64 and tam > 0 and len(cabecalho) > 0 and len(linhas) == 10


def test_a14_leitor_identidades_minimiza_blob_e_bloqueia_nao_sintetico() -> None:
    sys.path.insert(0, str(DIR_LEITOR))
    try:
        from cpf_app.domain import Actor, RuleError  # type: ignore
        from cpf_app.extraction import LocalTextExtractor  # type: ignore
        from cpf_app.service import Workflow  # type: ignore
        from cpf_app.storage import Store  # type: ignore

        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            store = Store(pasta / "isolado.sqlite")
            try:
                fluxo = Workflow(store, LocalTextExtractor(), exigir_marcador_sintetico=True)
                ator = Actor("Revisor Ficticio", "reviewer", "UNID-DEMO")
                doc_sem_marca = pasta / "comum.txt"
                doc_sem_marca.write_text("Requerimento comum CPF 000.000.001-91", encoding="utf-8")
                with pytest.raises(RuleError, match="Gate A14"):
                    fluxo.ingest(doc_sem_marca, ator)

                doc_ok = pasta / "sintetico.txt"
                doc_ok.write_text("DOCUMENTO ARTIFICIAL FICTICIO CPF 000.000.001-91", encoding="utf-8")
                doc_id = fluxo.ingest(doc_ok, ator)
                raw = store.db.execute("SELECT source FROM document WHERE id=?", (doc_id,)).fetchone()[0]
                assert raw.startswith(b"[MINIMIZADO_LGPD_A14_SHA256:")
            finally:
                store.close()
    finally:
        if str(DIR_LEITOR) in sys.path:
            sys.path.remove(str(DIR_LEITOR))


def test_a01_a15_bloqueia_reativacao_acidental_lote_s4_e_confere_licenca(monkeypatch) -> None:
    assert (RAIZ_REPO / "LICENSE").is_file() and (RAIZ_REPO / "NOTICE.md").is_file()
    monkeypatch.setenv("PI2_LOTE_SPRINT4", str(RAIZ_REPO / "reports" / "sprint4" / "lote"))
    monkeypatch.delenv("PI2_PERMITIR_LOTE_HISTORICO_S4", raising=False)
    with pytest.raises(ErroLote, match="Gate A01"):
        servico_qt.pastas_padrao()


def test_painel_streamlit_principal_exibe_atestado_iptu_social_no_lote_v3(monkeypatch) -> None:
    from streamlit.testing.v1 import AppTest

    monkeypatch.delenv("PI2_LOTE_SPRINT4", raising=False)
    monkeypatch.delenv("PI2_MODELOS_SPRINT4", raising=False)
    at = AppTest.from_file(str(RAIZ_REPO / "app" / "painel_sprint4.py"), default_timeout=120).run()
    assert not at.exception
    assert len(at.tabs) == 4
    assert any("5.473 imóveis protegidos" in s.value and "0 imóveis protegidos expostos" in s.value for s in at.success)
    assert at.metric[0].value == "84.127"
    assert at.metric[1].value == "53.078"
