"""Proteção do IPTU Social no pipeline (Sprint 5, E3/E4).

Exclui os imóveis protegidos (idosos, aposentados, pensionistas e PcD de baixa
renda) das ações preditivas de triagem/cobrança. Duas travas, ambas FORA do modelo
(o modelo só aceita as colunas do feature_contract), respeitando minimização de
dados sensíveis (LGPD, art. 5º, II e art. 6º, III):

  1. carregar_protegidos():     lê APENAS id_imovel e protegido_iptu_social
                                (categoria_sensivel_lida = False) e valida SHA-256 opcional.
  2. excluir_protegidos():      trava de ENTRADA, antes da ordenação/publicação.
  3. validar_lista_cobranca():  trava de SAÍDA, sobre a lista final e exportações.

Limite declarado: a tabela de protegidos usada nos testes é SINTÉTICA.
O mecanismo é o que se demonstra, não a identificação de beneficiários reais.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import pandas as pd

COLUNA_ID = "id_imovel"
COLUNA_PROTEGIDO = "protegido_iptu_social"


class ProtegidoNaListaError(Exception):
    """Algum imóvel protegido apareceu onde não podia."""


def sha256_bytes_arquivo(caminho: str | Path) -> str:
    """Calcula o digest SHA-256 exato dos bytes do cadastro de proteção."""
    return hashlib.sha256(Path(caminho).read_bytes()).hexdigest()


def carregar_protegidos(caminho: str | Path, sha256_esperado: str | None = None) -> set[int]:
    """Lê o CSV lendo exclusivamente id_imovel e flag binária (sem categorias sensíveis)."""
    arq = Path(caminho)
    if not arq.exists() or arq.stat().st_size == 0:
        raise FileNotFoundError(f"Cadastro de proteção ausente ou vazio (fail-closed): {arq}")
    if sha256_esperado is not None:
        digest_real = sha256_bytes_arquivo(arq)
        if digest_real != sha256_esperado:
            raise ValueError(
                f"Divergência de integridade SHA-256 no cadastro de proteção: "
                f"esperado={sha256_esperado}, obtido={digest_real}"
            )
    cabecalho = pd.read_csv(arq, nrows=0).columns
    faltando = {COLUNA_ID, COLUNA_PROTEGIDO} - set(cabecalho)
    if faltando:
        raise ValueError(f"Colunas ausentes na tabela de protegidos: {sorted(faltando)}")
    tabela = pd.read_csv(arq, usecols=[COLUNA_ID, COLUNA_PROTEGIDO])
    marcados = tabela.loc[tabela[COLUNA_PROTEGIDO] == 1, COLUNA_ID]
    protegidos = set(marcados.astype(int))
    if not protegidos:
        raise ValueError("Cadastro de protegidos resultou em conjunto vazio (fail-closed).")
    return protegidos


def excluir_protegidos(creditos: pd.DataFrame, protegidos: set[int]) -> pd.DataFrame:
    """Trava de ENTRADA: devolve só os créditos de imóveis NÃO protegidos."""
    if not protegidos:
        raise ValueError("Conjunto de protegidos vazio na trava de entrada (fail-closed).")
    return creditos.loc[~creditos[COLUNA_ID].astype(int).isin(protegidos)].copy()


def validar_lista_cobranca(lista: pd.DataFrame, protegidos: set[int]) -> pd.DataFrame:
    """Trava de SAÍDA: levanta erro se algum protegido estiver na lista final."""
    if not protegidos:
        raise ValueError("Conjunto de protegidos vazio na trava de saída (fail-closed).")
    intrusos = sorted(set(lista[COLUNA_ID].astype(int)) & set(protegidos))
    if intrusos:
        raise ProtegidoNaListaError(
            f"{len(intrusos)} imóvel(is) protegido(s) na lista de cobrança: {intrusos[:10]}"
        )
    return lista


if __name__ == "__main__":
    protegidos_demo = carregar_protegidos("protegidos_iptu_social.csv")
    creditos_demo = pd.DataFrame({COLUNA_ID: range(1, 11)})
    sobrou = excluir_protegidos(creditos_demo, protegidos_demo)
    validar_lista_cobranca(sobrou, protegidos_demo)
    print("créditos antes:", len(creditos_demo), "| depois da trava de entrada:", len(sobrou))
    print("ids que sobraram:", sobrou[COLUNA_ID].tolist())
