"""Executa arquivos .sql no MySQL com proteção contra reset destrutivo (Fecha Achado A06).

Separa explicitamente:
  1. Migração preservadora (padrão seguro para bancos persistentes): recusa qualquer
     instrução `DROP TABLE`, `DROP VIEW`, `DROP DATABASE` ou `TRUNCATE`.
  2. Reset de laboratório descartável: exige simultaneamente banco com sufixo
     `_teste`, `_test`, `_lab` ou `_ci` E permissão explícita (`permitir_reset_laboratorio=True`
     ou flag CLI `--reset-laboratorio-descartavel`).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from etl.config import RAIZ, conectar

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


def _nome_banco_ativo(conexao) -> str:
    db_attr = getattr(conexao, "db", None)
    if isinstance(db_attr, (bytes, bytearray)):
        return db_attr.decode("utf-8", errors="ignore")
    if isinstance(db_attr, str) and db_attr:
        return db_attr
    with conexao.cursor() as cur:
        cur.execute("SELECT DATABASE()")
        linha = cur.fetchone()
        return str(linha[0] or "") if linha else ""


def validar_seguranca_execucao_sql(
    conexao,
    lista_comandos: list[str],
    *,
    permitir_reset_laboratorio: bool = False,
) -> None:
    """Gate A06: impede execução de DDL destrutivo fora de banco descartável de teste."""
    if not contem_ddl_destrutivo(lista_comandos):
        return
    banco = _nome_banco_ativo(conexao).strip().lower()
    eh_descartavel = banco.endswith(SUFIXOS_BANCO_DESCARTAVEL)
    if not permitir_reset_laboratorio or not eh_descartavel:
        raise PermissionError(
            f"[Gate A06] Execução bloqueada: comandos destrutivos (DROP/TRUNCATE) são proibidos "
            f"no banco '{banco or '<indefinido>'}' (permitir_reset_laboratorio={permitir_reset_laboratorio}). "
            f"O reset só é aceito em bancos descartáveis terminados em {SUFIXOS_BANCO_DESCARTAVEL}."
        )


def executar_arquivo(
    conexao,
    caminho: Path,
    *,
    permitir_reset_laboratorio: bool = False,
) -> int:
    lista = comandos(caminho.read_text(encoding="utf-8"))
    validar_seguranca_execucao_sql(
        conexao,
        lista,
        permitir_reset_laboratorio=permitir_reset_laboratorio,
    )
    total = 0
    with conexao.cursor() as cur:
        for cmd in lista:
            cur.execute(cmd)
            total += 1
    conexao.commit()
    return total


def preparar_banco(conexao, com_seed: bool = True) -> None:
    """Recria o esquema APENAS em banco descartável de teste (*_teste / *_lab)."""
    arquivos = ["schema.sql", "dados_referencia.sql"] + (["seed_sintetico.sql"] if com_seed else [])
    for nome in arquivos:
        executar_arquivo(
            conexao,
            RAIZ / "sql" / nome,
            permitir_reset_laboratorio=True,
        )


def aplicar_migracoes_preservadoras(conexao) -> int:
    """Aplica migrações não-destrutivas de sql/migrations/ sem remover dados existentes."""
    pasta_mig = RAIZ / "sql" / "migrations"
    if not pasta_mig.exists():
        return 0
    total = 0
    for arq in sorted(pasta_mig.glob("V*.sql")):
        total += executar_arquivo(conexao, arq, permitir_reset_laboratorio=False)
    return total


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--reset-laboratorio-descartavel"]
    flag_reset = "--reset-laboratorio-descartavel" in sys.argv[1:]
    con = conectar()
    try:
        if not args and not flag_reset:
            n_cmd = aplicar_migracoes_preservadoras(con)
            print(f"Migrações preservadoras aplicadas com segurança: {n_cmd} comandos (0 DROP executado).")
        else:
            alvos = args or ["schema.sql", "dados_referencia.sql", "seed_sintetico.sql"]
            for arg in alvos:
                caminho = Path(arg) if Path(arg).exists() else RAIZ / "sql" / arg
                n_cmd = executar_arquivo(con, caminho, permitir_reset_laboratorio=flag_reset)
                print(f"{caminho.name}: {n_cmd} comandos")
    finally:
        con.close()
