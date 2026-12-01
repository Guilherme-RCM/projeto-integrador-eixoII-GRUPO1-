"""Testes de remediação dos Achados A06 (bloqueio de reset SQL) e A13 (leitura atômica SHA-256)."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch
import pytest

from etl.carregar_receita import ler_snapshot_atomico
from etl.sql_runner import (
    comandos,
    contem_ddl_destrutivo,
    executar_arquivo,
    preparar_banco,
    validar_seguranca_execucao_sql,
)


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


def test_a06_bloqueia_drop_table_em_banco_persistente() -> None:
    con_prod = _ConexaoFalsa("pi2_tributario")
    cmds = comandos("DROP TABLE IF EXISTS orgao; CREATE TABLE orgao (id INT);")
    assert contem_ddl_destrutivo(cmds) is True

    with pytest.raises(PermissionError, match="Gate A06"):
        validar_seguranca_execucao_sql(con_prod, cmds, permitir_reset_laboratorio=True)

    with pytest.raises(PermissionError, match="Gate A06"):
        preparar_banco(con_prod, com_seed=False)


def test_a06_bloqueia_drop_mesmo_em_banco_teste_sem_flag_explicita() -> None:
    con_teste = _ConexaoFalsa("pi2_tributario_teste")
    cmds = comandos("DROP TABLE IF EXISTS orgao;")
    with pytest.raises(PermissionError, match="Gate A06"):
        validar_seguranca_execucao_sql(con_teste, cmds, permitir_reset_laboratorio=False)


def test_a06_permite_migracao_preservadora_em_banco_persistente() -> None:
    con_prod = _ConexaoFalsa("pi2_tributario")
    arq_mig = Path(__file__).resolve().parent.parent / "sql" / "migrations" / "V002__tabelas_retorno_ml.sql"
    n = executar_arquivo(con_prod, arq_mig, permitir_reset_laboratorio=False)
    assert n == 4
    assert con_prod.commits == 1


def test_a13_leitura_unica_atomica_para_hash_e_parsing() -> None:
    amostra = Path(__file__).resolve().parent.parent / "data" / "amostra" / "receita_amostra_10.csv"
    leituras_fisicas = 0
    leitura_original = Path.read_bytes

    def contar_read_bytes(self: Path) -> bytes:
        nonlocal leituras_fisicas
        if self == amostra:
            leituras_fisicas += 1
        return leitura_original(self)

    with patch.object(Path, "read_bytes", contar_read_bytes):
        sha, tam, cabecalho, linhas = ler_snapshot_atomico(amostra)

    assert leituras_fisicas == 1
    assert len(sha) == 64
    assert tam > 0
    assert len(cabecalho) > 0
    assert len(linhas) == 10
