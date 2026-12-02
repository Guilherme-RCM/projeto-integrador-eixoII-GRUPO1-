"""Fixtures da Sprint 5: o experimento inteiro no mundo sintético pequeno, agora com o IPTU Social protegido.

O cadastro sintético de teste reúne as quatro categorias do art. 20, II, da LC nº 285/2013 e dois
"sentinelas": o imóvel com mais inadimplências no histórico (o que o M1 mais priorizaria) e o de maior
principal em aberto (o topo da fila por valor esperado). Se a porta falhar, são eles que aparecem.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pipeline.ml import experimento, lote, pacote
from pipeline.ml.config import carregar
from pipeline.tabelas import escrever_tabela, ler_tabela
from tests.ml import sintetico

CATEGORIAS = ("IDOSO_65_MAIS", "APOSENTADO", "PENSIONISTA", "PESSOA_COM_DEFICIENCIA")
BLOCO_SPRINT5 = """
pacote:
  versao_modelo: teste-v2
  pasta_modelos: models/sprint5/v2
  pasta_relatorios: reports/sprint5
iptu_social:
  cadastro: cadastro_iptu_social
  sha256: {sha}
  exigir: true
"""


@dataclass
class MundoProtegido:
    raiz: Path
    protocolo: Path
    cadastro: pd.DataFrame
    sentinelas: dict[str, int]
    ctx: experimento.Contexto
    divisoes: dict
    treinos: dict
    avaliacoes: dict
    modelos: Path
    relatorios: Path
    lote: Path
    manifesto: dict

    def ids(self, categoria: str | None = None) -> set[int]:
        c = self.cadastro if categoria is None else self.cadastro.loc[self.cadastro["categoria"] == categoria]
        return set(c["id_imovel"].astype(int))


def sentinelas(base: pd.DataFrame) -> dict[str, int]:
    """Quem a cobrança mais priorizaria sem a porta: mais inadimplências e maior principal."""
    unicos, inverso = np.unique(base["id_imovel"].to_numpy(), return_inverse=True)
    inad = np.bincount(inverso, weights=base["inadimplente"].to_numpy(dtype=float))
    principal = np.bincount(inverso, weights=base["valor_principal_centavos"].to_numpy(dtype=float))
    return {"mais_inadimplencias": int(unicos[np.argmax(inad)]), "maior_principal": int(unicos[np.argmax(principal)])}


def cadastro_de_teste(base: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """10% dos imóveis, em ciclo pelas quatro categorias, mais os dois sentinelas."""
    alvo = sentinelas(base)
    ids = sorted({i for i in base["id_imovel"].unique() if i % 10 == 3} | set(alvo.values()))
    tabela = pd.DataFrame({"id_imovel": ids, "categoria": [CATEGORIAS[k % 4] for k in range(len(ids))],
                           "vigente_desde": "2021-01-01", "vigente_ate": "", "fonte": "SINTETICO"})
    return tabela, alvo


def montar_protegido(raiz: Path) -> tuple[Path, pd.DataFrame, dict[str, int]]:
    """Mundo da Sprint 4 + cadastro do IPTU Social + protocolo com os blocos da Sprint 5."""
    sintetico.montar(raiz)
    base = ler_tabela(raiz / "data" / "pronto" / "base_analitica_creditos.csv.gz")
    cadastro, alvo = cadastro_de_teste(base)
    caminho = raiz / "data" / "protegido" / "cadastro_iptu_social.csv"
    escrever_tabela(caminho, cadastro)
    sha = hashlib.sha256(caminho.read_bytes()).hexdigest()
    texto = sintetico.PROTOCOLO.replace(
        "  qualidade: data/pronto/qualidade_dados.json\n",
        "  qualidade: data/pronto/qualidade_dados.json\n  cadastro_iptu_social: data/protegido/cadastro_iptu_social.csv\n")
    protocolo = raiz / "configs" / "sprint5.yaml"
    protocolo.write_text(texto + BLOCO_SPRINT5.format(sha=sha), encoding="utf-8")
    return protocolo, cadastro, alvo


@pytest.fixture(scope="session")
def protegido(tmp_path_factory: pytest.TempPathFactory) -> MundoProtegido:
    """Fotografias, treino, teste, pacote v2 e lote, como em `treinar_sprint4.py --config configs/sprint5.yaml`."""
    raiz = tmp_path_factory.mktemp("sprint5")
    protocolo, cadastro, alvo = montar_protegido(raiz)
    ctx = experimento.preparar(raiz, protocolo)
    divisoes, treinos, avaliacoes = {}, {}, {}
    for tarefa in ("M1", "M2"):
        divisoes[tarefa] = experimento.conjuntos(ctx, tarefa)
        treinos[tarefa] = experimento.treinar(ctx, tarefa, divisoes[tarefa])
        avaliacoes[tarefa] = experimento.avaliar(ctx, tarefa, divisoes[tarefa], treinos[tarefa], "teste-v2")
    p = carregar(protocolo)
    modelos, relatorios = raiz / p.pasta_modelos, raiz / p.pasta_relatorios
    pacote.gravar_relatorios(relatorios, divisoes, treinos, avaliacoes)
    pacote.empacotar(ctx, modelos, treinos, avaliacoes)
    manifesto = lote.gerar(raiz, p, modelos, relatorios, relatorios / "lote")
    return MundoProtegido(raiz, protocolo, cadastro, alvo, ctx, divisoes, treinos, avaliacoes, modelos, relatorios,
                          relatorios / "lote", manifesto)
