"""E3 da Sprint 5 — os beneficiários do IPTU Social ficam fora de toda ação preditiva de cobrança.

O enunciado pede a exclusão "demonstrada no pipeline/modelo com teste automatizado que a comprove".
Estes testes cobrem o caminho feliz (cada categoria do art. 20, II, da LC nº 285/2013 fora de treino,
predições, lote, ranking e exportação), as tentativas de furar a porta (pseudônimo com espaço ou zeros,
duplicado, vigência), a falha segura (cadastro ausente, vazio, alterado ou malformado), a minimização (a
categoria nunca sai do cadastro) e a arquitetura (ninguém carrega a base sem passar pela porta).
"""
from __future__ import annotations

import ast
import json
import re
from dataclasses import replace
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pipeline.governanca import protecao
from pipeline.ml import config, dados, experimento, lote, painel, publicacao
from pipeline.ml.publicacao import ErroLote
from pipeline.tabelas import escrever_tabela, ler_tabela
from tests.governanca.conftest import CATEGORIAS, MundoProtegido

pytestmark = pytest.mark.sprint5
RAIZ = Path(__file__).resolve().parents[2]


def _ids(tabela: pd.DataFrame) -> set[int]:
    return set(tabela["id_imovel"].astype(int))


def _lote(m: MundoProtegido) -> painel.Lote:
    return painel.carregar_lote(m.lote, m.modelos)


class TestCadaCategoriaFicaFora:
    @pytest.mark.parametrize("categoria", CATEGORIAS)
    def test_fora_do_treino_e_de_todos_os_conjuntos(self, protegido: MundoProtegido, categoria: str):
        alvo = protegido.ids(categoria)
        assert alvo, "o cadastro de teste precisa ter imóveis da categoria"
        assert not alvo & _ids(protegido.ctx.base)
        for d in protegido.divisoes.values():
            for conjunto in d.conjuntos.por_nome().values():
                assert not alvo & _ids(conjunto)

    @pytest.mark.parametrize("categoria", CATEGORIAS)
    def test_fora_das_predicoes_do_lote_do_ranking_e_da_exportacao(self, protegido: MundoProtegido, categoria: str,
                                                                    tmp_path: Path):
        alvo = protegido.ids(categoria)
        for tarefa in ("m1", "m2"):
            preds = ler_tabela(protegido.relatorios / f"predicoes_{tarefa}.csv.gz")
            assert not alvo & _ids(preds)
        l = _lote(protegido)
        for tabela in (l.creditos, l.devedores, l.risco):
            assert not alvo & _ids(tabela)
        selecao = painel.selecionar(l, painel.Filtro())
        assert not alvo & _ids(painel.ranking(selecao.devedores, "valor_esperado"))
        escrever_tabela(tmp_path / "exportacao.csv", selecao.devedores)
        assert not alvo & _ids(ler_tabela(tmp_path / "exportacao.csv"))


class TestSentinelas:
    def test_quem_o_modelo_mais_priorizaria_continua_fora(self, protegido: MundoProtegido):
        l = _lote(protegido)
        topo = painel.ranking(painel.selecionar(l, painel.Filtro()).devedores, "valor_esperado", k=20)
        for nome, imovel in protegido.sentinelas.items():
            assert imovel not in _ids(topo), nome
            assert imovel not in _ids(l.risco), nome
            assert imovel not in _ids(protegido.ctx.base), nome

    def test_sem_a_porta_o_sentinela_estaria_na_base(self, protegido: MundoProtegido):
        """Prova de que o teste anterior não passa por acaso: a base inteira contém os sentinelas."""
        base = dados.carregar_base(protegido.ctx.protocolo.caminho("base", protegido.raiz))
        assert set(protegido.sentinelas.values()) <= _ids(base)


class TestMinimizacao:
    def test_a_categoria_nunca_sai_do_cadastro(self, protegido: MundoProtegido):
        """Nenhum valor de categoria (dado sensível no caso da deficiência) nem coluna `categoria` nas saídas."""
        padrao = re.compile(r"\b(" + "|".join(CATEGORIAS) + r")\b")
        for pasta in (protegido.modelos, protegido.relatorios):
            for arquivo in pasta.rglob("*"):
                if arquivo.is_file() and arquivo.suffix in {".json", ".md", ".csv", ".geojson"}:
                    assert not padrao.search(arquivo.read_text(encoding="utf-8-sig")), arquivo.name
                if arquivo.is_file() and arquivo.name.endswith((".csv", ".csv.gz")):
                    assert "categoria" not in ler_tabela(arquivo, nrows=1).columns, arquivo.name
        pasta = protegido.lote / str(publicacao.ativo(protegido.lote))
        for nome in ("creditos_m2.csv.gz", "devedores_m2.csv.gz", "risco_m1.csv.gz"):
            assert not padrao.search(ler_tabela(pasta / nome).to_csv())

    def test_o_atestado_tem_so_contagens_e_hash(self, protegido: MundoProtegido):
        atestado = protegido.manifesto["protecao"]["iptu_social"]
        assert atestado["aplicada"] is True and atestado["categoria_lida"] is False
        assert all(isinstance(v, (bool, int, str)) for v in atestado.values())   # nenhuma lista de imóveis
        meta = json.loads((protegido.modelos / "metadata.json").read_text(encoding="utf-8"))
        assert all(isinstance(v, (bool, int, str)) for v in meta["protecao_iptu_social"].values())

    def test_coluna_de_protecao_nunca_vira_atributo(self):
        foto = pd.DataFrame({"beneficiario_iptu_social": [1, 0], "categoria": ["A", "B"]})
        for coluna in ("beneficiario_iptu_social", "categoria"):
            with pytest.raises(ValueError, match="proibido"):
                dados.matriz(foto, (coluna,))


class TestConciliacao:
    def test_contagens_do_atestado_fecham_com_a_base(self, protegido: MundoProtegido):
        base = dados.carregar_base(protegido.ctx.protocolo.caminho("base", protegido.raiz))
        protegidos = base["id_imovel"].isin(sorted(protegido.ids())).to_numpy()
        atestado = protegido.manifesto["protecao"]["iptu_social"]
        assert atestado["creditos_excluidos"] == int(protegidos.sum())
        assert atestado["creditos_cobraveis"] == int((~protegidos).sum())
        assert atestado["imoveis_excluidos"] == len(protegido.ids())
        assert atestado["concilia"] is True
        m2 = protegido.manifesto["m2"]
        assert m2["exclusoes"]["elegiveis_inscritos_e_abertos"] == m2["creditos"] == atestado["m2_carteira_cobravel"]

    def test_treino_registra_o_mesmo_atestado_e_a_regra_na_definicao(self, protegido: MundoProtegido):
        meta = json.loads((protegido.modelos / "metadata.json").read_text(encoding="utf-8"))
        assert protegido.ctx.protecao is not None
        assert meta["protecao_iptu_social"]["creditos_excluidos"] == protegido.ctx.protecao["creditos_excluidos"]
        assert meta["definicao_protocolo"]["protecao.iptu_social"] == protecao.REGRA
        assert meta["versao_modelo"] == "teste-v2"


class TestFalhaSegura:
    @staticmethod
    def _protocolo_com_cadastro(m: MundoProtegido, tmp_path: Path, conteudo: bytes | None) -> config.Protocolo:
        """Mesmo protocolo e mesma raiz, mas com o cadastro trocado (ou ausente) numa cópia da pasta data."""
        p = config.carregar(m.protocolo)
        destino = tmp_path / "cadastro.csv"
        if conteudo is not None:
            destino.write_bytes(conteudo)
        return replace(p, dados={**p.dados, "cadastro_iptu_social": str(destino)})

    @pytest.mark.parametrize("caso, conteudo, mensagem", [
        ("ausente", None, "ausente"),
        ("alterado", "id_imovel;categoria;vigente_desde;vigente_ate;fonte\n3;APOSENTADO;2021-01-01;;S\n".encode(),
         "diferente do autorizado"),
    ])
    def test_lote_recusado_e_ponteiro_intacto(self, protegido: MundoProtegido, tmp_path: Path, caso: str,
                                              conteudo: bytes | None, mensagem: str):
        p = self._protocolo_com_cadastro(protegido, tmp_path, conteudo)
        antes = publicacao.ativo(protegido.lote)
        with pytest.raises(protecao.ErroProtecao, match=mensagem):
            lote.gerar(protegido.raiz, p, protegido.modelos, protegido.relatorios, protegido.lote)
        assert publicacao.ativo(protegido.lote) == antes, caso

    def test_treino_recusado_sem_cadastro(self, protegido: MundoProtegido, tmp_path: Path):
        texto = protegido.protocolo.read_text(encoding="utf-8").replace(
            "data/protegido/cadastro_iptu_social.csv", "data/protegido/nao_existe.csv")
        outro = tmp_path / "sprint5.yaml"
        outro.write_text(texto, encoding="utf-8")
        with pytest.raises(protecao.ErroProtecao, match="ausente"):
            experimento.preparar(protegido.raiz, outro)

    @pytest.mark.parametrize("corpo, mensagem", [
        ("", "vazio"),
        ("x;APOSENTADO;2021-01-01;;S\n", "pseudônimo"),
        ("12;APOSENTADO;01/01/2021;;S\n", "AAAA-MM-DD"),
        ("12;APOSENTADO;;;S\n", "sem vigente_desde"),
    ])
    def test_cadastro_malformado_para_tudo(self, tmp_path: Path, corpo: str, mensagem: str):
        caminho = tmp_path / "cadastro.csv"
        caminho.write_text("id_imovel;categoria;vigente_desde;vigente_ate;fonte\n" + corpo, encoding="utf-8")
        sha = protecao.sha256_arquivo(caminho)
        with pytest.raises(protecao.ErroProtecao, match=mensagem):
            protecao.carregar_cadastro(caminho, sha, date(2026, 7, 31))

    def test_cadastro_sem_as_colunas_minimas_para_tudo(self, tmp_path: Path):
        caminho = tmp_path / "cadastro.csv"
        caminho.write_text("imovel;categoria\n12;APOSENTADO\n", encoding="utf-8")
        with pytest.raises(protecao.ErroProtecao, match="colunas"):
            protecao.carregar_cadastro(caminho, protecao.sha256_arquivo(caminho), date(2026, 7, 31))

    def test_base_com_chave_de_outro_tipo_nao_passa_calada(self):
        cadastro = protecao.Cadastro(frozenset({12}), "0" * 64, 1, date(2026, 7, 31))
        with pytest.raises(protecao.ErroProtecao, match="inteiro"):
            protecao.separar(pd.DataFrame({"id_imovel": ["12", "13"]}), cadastro)


class TestAdversario:
    def _cadastro(self, tmp_path: Path, linhas: list[str]) -> protecao.Cadastro:
        caminho = tmp_path / "cadastro.csv"
        caminho.write_text("id_imovel;categoria;vigente_desde;vigente_ate;fonte\n" + "\n".join(linhas) + "\n",
                           encoding="utf-8")
        return protecao.carregar_cadastro(caminho, protecao.sha256_arquivo(caminho), date(2026, 7, 31))

    def test_espaco_zeros_a_esquerda_e_duplicado_nao_escondem_o_beneficiario(self, tmp_path: Path):
        c = self._cadastro(tmp_path, [" 12 ;APOSENTADO;2021-01-01;;S", "0013;PENSIONISTA;2021-01-01;;S",
                                      "12;IDOSO_65_MAIS;2021-01-01;;S"])
        base = pd.DataFrame({"id_imovel": np.array([11, 12, 13, 14], dtype=np.int64), "exercicio": 2025})
        cobravel, protegidos = protecao.separar(base, c)
        assert _ids(cobravel) == {11, 14} and _ids(protegidos) == {12, 13}

    def test_vigencia_na_data_de_referencia(self, tmp_path: Path):
        c = self._cadastro(tmp_path, ["1;APOSENTADO;2021-01-01;2024-12-31;S",    # isenção encerrada
                                      "2;APOSENTADO;2027-01-01;;S",              # ainda não começou
                                      "3;APOSENTADO;2021-01-01;2026-07-31;S",    # termina no dia: vale
                                      "4;APOSENTADO;2021-01-01;;S"])             # sem fim
        assert c.imoveis == frozenset({3, 4})


class TestPainelEPacote:
    def test_painel_recusa_lote_sem_atestado_quando_o_pacote_exige(self, protegido: MundoProtegido):
        l = _lote(protegido)
        meta = json.loads((protegido.modelos / "metadata.json").read_text(encoding="utf-8"))
        sem = {k: v for k, v in l.manifesto.items() if k != "protecao"}
        with pytest.raises(ErroLote, match="IPTU Social"):
            painel._conferir_protecao(sem, meta)
        nao_concilia = {**l.manifesto, "protecao": {"iptu_social": {**l.manifesto["protecao"]["iptu_social"],
                                                                   "concilia": False}}}
        with pytest.raises(ErroLote, match="IPTU Social"):
            painel._conferir_protecao(nao_concilia, meta)

    def test_pacote_sem_a_regra_continua_aceitando_lote_sem_atestado(self):
        """O v1 (Sprint 4) não exige atestado: a mudança não quebra o pacote anterior."""
        painel._conferir_protecao({"lote": "x"}, {"definicao_protocolo": {"semente": 1}})

    def test_pacote_treinado_sem_a_regra_nao_pontua_sob_ela(self, protegido: MundoProtegido):
        p = config.carregar(protegido.protocolo)
        antigo = {"versao_modelo": "sprint4-v1", "definicao_protocolo": config.definicao_modelos(
            replace(p, iptu_social=None))}
        with pytest.raises(lote.ErroCompatibilidade, match="protecao.iptu_social"):
            lote.exigir_compatibilidade(p, antigo)


class TestPortaUnica:
    @pytest.mark.parametrize("modulo", ["pipeline/ml/experimento.py", "pipeline/ml/lote.py"])
    def test_toda_carga_da_base_passa_pela_porta(self, modulo: str):
        """Análise da árvore sintática: cada dados.carregar_base é argumento direto de protecao.aplicar."""
        arvore = ast.parse((RAIZ / modulo).read_text(encoding="utf-8"))
        cargas, protegidas = 0, 0
        for no in ast.walk(arvore):
            if isinstance(no, ast.Call) and isinstance(no.func, ast.Attribute) and no.func.attr == "carregar_base":
                cargas += 1
            if (isinstance(no, ast.Call) and isinstance(no.func, ast.Attribute) and no.func.attr == "aplicar"
                    and isinstance(no.func.value, ast.Name) and no.func.value.id == "protecao"):
                protegidas += sum(isinstance(a, ast.Call) and isinstance(a.func, ast.Attribute)
                                  and a.func.attr == "carregar_base" for a in no.args)
        assert cargas >= 1 and cargas == protegidas

    def test_nenhum_outro_modulo_de_cobranca_carrega_a_base(self):
        """Só o treino e o lote leem a base de créditos; um caminho novo teria de passar pelo teste acima."""
        usos = {str(caminho.relative_to(RAIZ).as_posix()) for caminho in (RAIZ / "pipeline" / "ml").glob("*.py")
                if "carregar_base(" in caminho.read_text(encoding="utf-8")}
        assert usos == {"pipeline/ml/dados.py", "pipeline/ml/experimento.py", "pipeline/ml/lote.py"}
