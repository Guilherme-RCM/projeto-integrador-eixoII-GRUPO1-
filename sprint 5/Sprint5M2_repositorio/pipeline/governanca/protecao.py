"""Proteção do IPTU Social (Sprint 5, E3): porta única, mínima e com falha segura.

Quem decide quem é protegido. O pipeline de cobrança não decide quem é beneficiário do IPTU Social
(idosos, aposentados, pensionistas e pessoas com deficiência de baixa renda): ele lê o cadastro de
isenções mantido pela Sefin (no projeto, um cadastro SINTÉTICO) e apenas honra o que esse cadastro diz.

O que é lido. Só o pseudônimo do imóvel e a vigência da isenção. A categoria do beneficiário existe no
cadastro de origem, porque é ela que fundamenta a isenção, mas não entra na cobrança: deficiência é dado
referente à saúde, isto é, dado pessoal sensível (LGPD, art. 5º, II), e a cobrança não precisa saber o
motivo da proteção para respeitá-la (art. 6º, III, princípio da necessidade).

Onde age. Logo depois de `dados.carregar_base`, tanto no treino (`experimento.preparar`) quanto no lote
(`lote.gerar`): os créditos dos imóveis protegidos saem da base antes de qualquer fotografia, histórico ou
score. Calcular o score e depois escondê-lo ainda seria tratamento de dado pessoal (art. 5º, X); por isso
a exclusão acontece antes, e o modelo é treinado sobre a mesma população que ele vai pontuar.

Como falha. Cadastro ausente, vazio, ilegível, com hash diferente do autorizado no protocolo, com
pseudônimo ou data inválidos: ErroProtecao, e nem o treino nem o lote prosseguem (falha segura).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import cast

import pandas as pd

from pipeline.camadas import sha256_arquivo
from pipeline.ml.config import Protocolo
from pipeline.ml.inferencia import ErroContrato
from pipeline.tabelas import ler_tabela

COLUNAS_LIDAS = ("id_imovel", "vigente_desde", "vigente_ate")
REGRA = "beneficiarios_fora_do_treino_e_da_pontuacao"
_ID = re.compile(r"[0-9]+")


class ErroProtecao(ErroContrato):
    """Cadastro do IPTU Social ausente, adulterado ou inválido: treino e lote param (falha segura)."""


@dataclass(frozen=True)
class Cadastro:
    """Imóveis protegidos na data de referência, sem categoria nem qualquer outro atributo da pessoa."""
    imoveis: frozenset[int]
    sha256: str
    linhas: int
    data_referencia: date


def normalizar_id(valor: object) -> int:
    """Pseudônimo numérico do imóvel: espaços e zeros à esquerda não podem esconder um beneficiário."""
    texto = str(valor).strip()
    if not _ID.fullmatch(texto):
        raise ErroProtecao(f"cadastro do IPTU Social com pseudônimo de imóvel inválido: {texto!r}")
    return int(texto)


def _coluna(tabela: pd.DataFrame, nome: str) -> pd.Series:
    return cast(pd.Series, tabela[nome])


def _datas(tabela: pd.DataFrame, nome: str, obrigatoria: bool) -> pd.Series:
    texto = _coluna(tabela, nome).fillna("").astype(str).str.strip()
    if obrigatoria and bool(texto.eq("").any()):
        raise ErroProtecao(f"cadastro do IPTU Social sem {nome} em alguma linha")
    datas = pd.to_datetime(texto.where(texto.ne("")), format="%Y-%m-%d", errors="coerce")
    if bool((datas.isna() & texto.ne("")).any()):
        raise ErroProtecao(f"cadastro do IPTU Social com {nome} fora do formato AAAA-MM-DD")
    return datas


def _ler(caminho: Path) -> pd.DataFrame:
    try:
        return ler_tabela(caminho, usecols=list(COLUNAS_LIDAS), dtype=str, keep_default_na=False)
    except (OSError, ValueError, UnicodeDecodeError) as erro:
        raise ErroProtecao(f"cadastro do IPTU Social ilegível ou sem as colunas {list(COLUNAS_LIDAS)}: {erro}") from erro


def carregar_cadastro(caminho: Path, sha_esperado: str, referencia: date) -> Cadastro:
    """Lê só pseudônimo e vigência do cadastro autorizado e devolve os imóveis protegidos na referência."""
    if not caminho.is_file():
        raise ErroProtecao(f"cadastro do IPTU Social ausente ({caminho.name}); sem ele, nada é treinado nem publicado")
    sha = sha256_arquivo(caminho)
    if sha != sha_esperado:
        raise ErroProtecao(f"cadastro do IPTU Social diferente do autorizado no protocolo (SHA-256 {sha[:12]}…)")
    tabela = _ler(caminho)
    if tabela.empty:
        raise ErroProtecao("cadastro do IPTU Social vazio: uma lista vazia não pode ser confundida com proteção")
    ids = [normalizar_id(v) for v in _coluna(tabela, "id_imovel")]
    desde, ate = _datas(tabela, "vigente_desde", True), _datas(tabela, "vigente_ate", False)
    dia = pd.Timestamp(referencia)
    vigente = ((desde <= dia) & (ate.isna() | (ate >= dia))).to_numpy()
    return Cadastro(frozenset(i for i, v in zip(ids, vigente) if v), sha, int(len(tabela)), referencia)


def separar(base: pd.DataFrame, cadastro: Cadastro) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Base cobrável e créditos protegidos; recusa chave de outro tipo, que faria a exclusão falhar calada."""
    if not pd.api.types.is_integer_dtype(base["id_imovel"]):
        raise ErroProtecao("a base precisa trazer id_imovel inteiro para casar com o cadastro do IPTU Social")
    protegidos_ids = sorted(cadastro.imoveis)
    protegido = _coluna(base, "id_imovel").isin(protegidos_ids).to_numpy()
    cobravel = base.loc[~protegido].reset_index(drop=True)
    if bool(_coluna(cobravel, "id_imovel").isin(protegidos_ids).any()):   # pós-condição: nada escapa da porta
        raise ErroProtecao("a exclusão do IPTU Social não removeu todos os imóveis protegidos")
    return cobravel, base.loc[protegido].reset_index(drop=True)


def relatorio(cadastro: Cadastro, cobravel: pd.DataFrame, protegidos: pd.DataFrame) -> dict:
    """Só contagens e o hash do cadastro: o atestado prova a exclusão sem revelar quem é beneficiário."""
    excluidos = len(set(_coluna(protegidos, "id_imovel").tolist()))
    return {"aplicada": True, "regra": REGRA, "cadastro_sha256": cadastro.sha256,
            "data_referencia": str(cadastro.data_referencia), "categoria_lida": False,
            "linhas_no_cadastro": cadastro.linhas, "imoveis_protegidos_vigentes": len(cadastro.imoveis),
            "imoveis_excluidos": excluidos, "imoveis_do_cadastro_sem_credito": len(cadastro.imoveis) - excluidos,
            "creditos_excluidos": int(len(protegidos)), "creditos_cobraveis": int(len(cobravel))}


def aplicar(p: Protocolo, raiz: Path, base: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict | None]:
    """Porta única: protocolo sem o bloco iptu_social (Sprint 4) passa a base intacta e sem atestado."""
    regra = p.iptu_social
    if regra is None:
        return base, base.iloc[0:0], None
    caminho = p.caminho(regra.cadastro, raiz)
    if not regra.exigir and not caminho.is_file():
        return base, base.iloc[0:0], {"aplicada": False, "regra": REGRA, "motivo": "cadastro ausente e exigir: false"}
    cadastro = carregar_cadastro(caminho, regra.sha256, p.data_corte)
    cobravel, protegidos = separar(base, cadastro)
    return cobravel, protegidos, relatorio(cadastro, cobravel, protegidos)
