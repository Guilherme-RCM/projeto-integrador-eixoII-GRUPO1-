"""Executa arquivos .sql no MySQL com proteção contra reset destrutivo (Gate A06).

Separa migração preservadora (padrão seguro, sem DROP/TRUNCATE) do reset de laboratório,
que exige banco terminado em _teste/_test/_lab/_ci e permissão explícita.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

from etl.config import RAIZ, conectar

ESQUEMA = ["schema.sql", "sprint3.sql", "dados_referencia.sql", "dados_referencia_sprint3.sql"]
PADRAO_DDL_DESTRUTIVO = re.compile(
    r"\b(DROP\s+TABLE|DROP\s+VIEW|DROP\s+DATABASE|DROP\s+SCHEMA|TRUNCATE\s+TABLE)\b",
    re.IGNORECASE,
)
SUFIXOS_BANCO_DESCARTAVEL = ("_teste", "_test", "_lab", "_ci")


def comandos(texto: str) -> list[str]:
    linhas = []
    for linha in texto.splitlines():
        pos = linha.find("--")
        linhas.append(linha if pos < 0 else linha[:pos])
    return [c.strip() for c in "\n".join(linhas).split(";") if c.strip()]


def contem_ddl_destrutivo(lista_comandos: list[str]) -> bool:
    return any(PADRAO_DDL_DESTRUTIVO.search(cmd) for cmd in lista_comandos)


def _nome_banco_ativo(conexao: Any) -> str:
    db_attr = getattr(conexao, "db", None)
    if isinstance(db_attr, (bytes, bytearray)):
        return db_attr.decode("utf-8", errors="ignore")
    if isinstance(db_attr, str) and db_attr:
        return db_attr
    with conexao.cursor() as cur:
        cur.execute("SELECT DATABASE()")
        linha = cur.fetchone()
        return str(linha[0] or "") if linha else ""


def eh_banco_descartavel(conexao: Any) -> bool:
    return _nome_banco_ativo(conexao).strip().lower().endswith(SUFIXOS_BANCO_DESCARTAVEL)


def validar_seguranca_execucao_sql(
    conexao: Any,
    lista_comandos: list[str],
    *,
    permitir_reset_laboratorio: bool = False,
) -> None:
    if not contem_ddl_destrutivo(lista_comandos):
        return
    banco = _nome_banco_ativo(conexao).strip().lower()
    if not permitir_reset_laboratorio or not banco.endswith(SUFIXOS_BANCO_DESCARTAVEL):
        raise PermissionError(
            f"[Gate A06] Execução bloqueada: comandos destrutivos (DROP/TRUNCATE) são proibidos "
            f"no banco '{banco or '<indefinido>'}' (permitir_reset_laboratorio={permitir_reset_laboratorio})."
        )


def executar_arquivo(
    conexao: Any,
    caminho: Path,
    *,
    permitir_reset_laboratorio: bool = False,
) -> int:
    lista = comandos(caminho.read_text(encoding="utf-8"))
    validar_seguranca_execucao_sql(conexao, lista, permitir_reset_laboratorio=permitir_reset_laboratorio)
    total = 0
    with conexao.cursor() as cur:
        for cmd in lista:
            cur.execute(cmd)
            total += 1
    conexao.commit()
    return total


def preparar_banco(conexao: Any, com_seed: bool = True) -> None:
    """Recria o esquema (Sprints 2 e 3) apenas em banco descartável de teste (*_teste / *_lab)."""
    arquivos = ESQUEMA + (["seed_sintetico.sql"] if com_seed else [])
    for nome in arquivos:
        executar_arquivo(conexao, RAIZ / "sql" / nome, permitir_reset_laboratorio=True)


def aplicar_migracoes_preservadoras(conexao: Any) -> int:
    pasta_mig = RAIZ / "sql" / "migrations"
    if not pasta_mig.exists():
        return 0
    return sum(executar_arquivo(conexao, arq) for arq in sorted(pasta_mig.glob("V*.sql")))


def _cli() -> None:
    args = [a for a in sys.argv[1:] if a != "--reset-laboratorio-descartavel"]
    flag_reset = "--reset-laboratorio-descartavel" in sys.argv[1:]
    con = conectar()
    try:
        if not args and not flag_reset:
            print(f"Migrações preservadoras: {aplicar_migracoes_preservadoras(con)} comandos.")
            return
        for arg in args or [*ESQUEMA, "seed_sintetico.sql"]:
            caminho = Path(arg) if Path(arg).exists() else RAIZ / "sql" / arg
            n = executar_arquivo(con, caminho, permitir_reset_laboratorio=flag_reset)
            print(f"{caminho.name}: {n} comandos")
    finally:
        con.close()


if __name__ == "__main__":
    _cli()
