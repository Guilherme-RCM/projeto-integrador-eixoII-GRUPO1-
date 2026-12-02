"""ML-04 e ML-05 — ranking, projeção, mapa e o aplicativo Streamlit (AppTest, sem navegador).

Inclui os cenários da revisão crítica: o filtro de faixa seleciona os mesmos devedores no ranking e
na projeção (F05), cada medida do mapa é suprimida pelo suporte da própria população (F06) e o
aplicativo recusa, pela mesma chamada da interface, lote vazio, incompleto, alterado ou de outro
pacote (F03).
"""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from pipeline.ml import inferencia, painel, publicacao
from tests.ml import adulterar

pytestmark = pytest.mark.sprint4
APP = str(Path(__file__).resolve().parents[2] / "app" / "painel_sprint4.py")


@pytest.fixture
def creditos() -> pd.DataFrame:
    prob = np.array([0.10, 0.50, 0.70, 0.20, 0.20])
    foto = pd.DataFrame({"id_credito": [1, 2, 3, 4, 5], "id_imovel": [10, 10, 20, 30, 40], "exercicio": 2022,
                         "t0": pd.Timestamp("2026-07-31"), "cd_setor": ["A", "A", "B", "B", "C"],
                         "regiao": ["NORTE", "NORTE", "SUL", "SUL", "NORTE"], "quintil_renda": [1, 1, 2, 2, 3],
                         "principal_centavos": [1000, 3000, 2000, 500, 500]})
    return inferencia.creditos_m2(foto, prob, 0.33, 0.66, {"versao_modelo": "v"})


def test_creditos_com_faixa_e_valor_esperado(creditos):
    assert creditos["faixa"].tolist() == ["BAIXA", "MEDIA", "ALTA", "BAIXA", "BAIXA"]
    assert creditos["valor_esperado_centavos"].tolist() == [100, 1500, 1400, 100, 100]
    assert creditos["elegivel"].all() and (creditos["versao_modelo"] == "v").all()


def test_score_do_devedor_ponderado_pelo_principal(creditos):
    d = inferencia.devedores(creditos, 0.33, 0.66).set_index("id_imovel")
    assert d.loc[10, "score_devedor"] == pytest.approx((1000 * 0.1 + 3000 * 0.5) / 4000)
    assert d.loc[10, "creditos"] == 2 and d.loc[10, "principal_em_aberto_centavos"] == 4000
    assert d.loc[10, "faixa"] == "MEDIA" and d.loc[20, "faixa"] == "ALTA"


def test_ranking_por_score_e_por_valor_esperado_com_desempate_estavel(creditos):
    d = inferencia.devedores(creditos, 0.33, 0.66)
    assert painel.ranking(d, "score")["id_imovel"].tolist() == [20, 10, 30, 40]     # 30 e 40 empatam em 0,2
    assert painel.ranking(d, "valor_esperado", k=2)["id_imovel"].tolist() == [10, 20]
    assert painel.ranking(d, "score")["posicao"].tolist() == [1, 2, 3, 4]


def lote_de(creditos: pd.DataFrame, risco: pd.DataFrame | None = None) -> painel.Lote:
    devedores = inferencia.devedores(creditos, 0.33, 0.66)
    if risco is None:
        risco = pd.DataFrame({"cd_setor": creditos["cd_setor"], "regiao": creditos["regiao"]})
    return painel.Lote({}, creditos, devedores, risco, {}, pd.DataFrame(), pd.DataFrame(), pd.DataFrame())


def test_filtro_e_projecao_sem_duplicar(creditos):
    norte = painel.selecionar(lote_de(creditos), painel.Filtro(regioes=("NORTE",)))
    p = painel.projecao(norte.creditos)
    assert p["creditos"] == 3 and p["devedores"] == 2 and p["principal_em_aberto_centavos"] == 4500
    assert p["valor_esperado_centavos"] == 1700 and p["duplicados"] == 0
    assert len(painel.selecionar(lote_de(creditos), painel.Filtro()).creditos) == 5
    assert painel.Filtro(faixas=("ALTA",), setores=("B",)).aplicar(creditos)["id_credito"].tolist() == [3]


def test_filtro_de_faixa_seleciona_os_mesmos_devedores_no_ranking_e_na_projecao():
    """F05: créditos de 0,8 e 0,2 com o mesmo valor fazem um devedor MEDIA, que não pode entrar no filtro ALTA."""
    foto = pd.DataFrame({"id_credito": [1, 2, 3], "id_imovel": [10, 10, 20], "exercicio": 2022,
                         "t0": pd.Timestamp("2026-07-31"), "cd_setor": ["A", "A", "B"], "regiao": ["NORTE", "NORTE", "SUL"],
                         "quintil_renda": [1, 1, 2], "principal_centavos": [1000, 1000, 500]})
    creditos = inferencia.creditos_m2(foto, np.array([0.8, 0.2, 0.9]), 0.33, 0.66, {"versao_modelo": "v"})
    lote = lote_de(creditos)
    alta = painel.selecionar(lote, painel.Filtro(faixas=("ALTA",)))
    assert alta.devedores["id_imovel"].tolist() == [20] and alta.creditos["id_credito"].tolist() == [3]
    media = painel.selecionar(lote, painel.Filtro(faixas=("MEDIA",)))
    assert media.creditos["id_credito"].tolist() == [1, 2]       # o crédito de 0,8 vai junto com o devedor
    assert set(media.creditos["faixa"]) == {"ALTA", "BAIXA"} and set(media.creditos["faixa_devedor"]) == {"MEDIA"}
    for sel in (alta, media):
        p, faixas = painel.projecao(sel.creditos), painel.por_faixa(sel.devedores)
        assert p["devedores"] == len(sel.devedores) == faixas["devedores"].sum()
        assert p["creditos"] == faixas["creditos"].sum() == len(sel.creditos)
        assert p["principal_em_aberto_centavos"] == sel.devedores["principal_em_aberto_centavos"].sum()
        assert p["valor_esperado_centavos"] == sel.devedores["valor_esperado_centavos"].sum()


def test_supressao_usa_o_suporte_de_cada_populacao():
    """F06: 20 imóveis no M1 e 1 devedor no M2 mostram o M1 e suprimem o M2; setor só do M2 tem suporte próprio."""
    risco = pd.DataFrame({"cd_setor": ["A"] * 20 + ["B"] * 3, "id_imovel": range(23), "id_credito": range(23),
                          "inadimplente_observado": [1, 0] * 11 + [1], "risco_previsto": 0.4})
    creditos = pd.DataFrame({"cd_setor": ["A"] + ["C"] * 12 + ["B"] * 15,
                             "id_imovel": [100, *range(200, 212), *range(300, 315)], "id_credito": range(28),
                             "principal_em_aberto_centavos": 100, "valor_esperado_centavos": 10})
    t = painel.mapa_setores(risco, creditos, k_minimo=10).set_index("cd_setor")
    assert not t.loc["A", "suprimido_m1"] and t.loc["A", "taxa_observada"] == pytest.approx(0.5)
    assert t.loc["A", "devedores_m2"] == 1 and t.loc["A", "suprimido_m2"] and pd.isna(t.loc["A", "valor_esperado_centavos"])
    assert t.loc["B", "suprimido_m1"] and pd.isna(t.loc["B", "taxa_observada"]) and not t.loc["B", "suprimido_m2"]
    assert t.loc["C", "imoveis_m1"] == 0 and t.loc["C", "suprimido_m1"] and t.loc["C", "valor_esperado_centavos"] == 120
    filtrado = painel.mapa_setores(risco, creditos.loc[creditos["id_imovel"] < 205], k_minimo=10).set_index("cd_setor")
    assert filtrado.loc["C", "devedores_m2"] == 5 and pd.isna(filtrado.loc["C", "valor_esperado_centavos"])
    assert filtrado.loc["B", "devedores_m2"] == 0 and filtrado.loc["B", "suprimido_m2"]


def test_legenda_das_faixas_vem_dos_cortes_registrados():
    assert painel.legenda_faixas({"faixa_media": 0.33, "faixa_alta": 0.66}) == {
        "ALTA": "alta (p ≥ 0,66)", "MEDIA": "média (0,33 ≤ p < 0,66)", "BAIXA": "baixa (p < 0,33)"}
    assert painel.legenda_faixas({"faixa_media": 0.05, "faixa_alta": 0.1})["MEDIA"] == "média (0,05 ≤ p < 0,1)"


def test_cores_e_formato_em_reais():
    cores = painel.cores(pd.Series([0.0, 1.0, np.nan]))
    assert cores[0][:3] == [239, 243, 255] and cores[1][:3] == [8, 48, 107] and cores[2] == [200, 200, 200, 160]
    assert painel.cores(pd.Series([0.5, 0.5]))[0][:3] == [239, 243, 255]
    assert painel.reais(123456789) == "R$ 1.234.567,89" and painel.reais(5) == "R$ 0,05"


def test_contrato_de_entrada_da_inferencia():
    atributos = ("a",)
    base = {c: [1] for c in inferencia.colunas_esperadas(atributos)}
    inferencia.validar(pd.DataFrame(base), atributos)
    with pytest.raises(inferencia.ErroContrato, match="extras"):
        inferencia.validar(pd.DataFrame({**base, "saldo_corte_centavos": [0]}), atributos)
    with pytest.raises(inferencia.ErroContrato, match="não numéricos"):
        inferencia.validar(pd.DataFrame({**base, "a": ["x"]}), atributos)
    with pytest.raises(inferencia.ErroContrato, match="repetida"):
        inferencia.validar(pd.concat([pd.DataFrame(base)] * 2, ignore_index=True), atributos)


class Fixo:
    def __init__(self, valor: float) -> None:
        self.valor = valor

    def predict_proba(self, X):
        return np.column_stack([1 - np.full(len(X), self.valor), np.full(len(X), self.valor)])


def test_probabilidade_fora_do_intervalo_bloqueia_o_lote():
    atributos = ("a",)
    foto = pd.DataFrame({c: [1] for c in inferencia.colunas_esperadas(atributos)})
    assert inferencia.pontuar(Fixo(0.2), foto, atributos).tolist() == [0.2]
    with pytest.raises(inferencia.ErroContrato, match="fora de"):
        inferencia.pontuar(Fixo(1.5), foto, atributos)


def test_assinatura_do_lote_muda_com_o_ponteiro_e_nao_quebra_na_corrida(mundo, tmp_path, monkeypatch):
    """R03: a assinatura que invalida o cache dos painéis não pode lançar erro entre exists() e o hash."""
    raiz = adulterar.copiar(mundo.lote, tmp_path / "lote")
    antes = painel.assinatura_lote(raiz, mundo.modelos)
    assert antes == painel.assinatura_lote(raiz, mundo.modelos) and "ausente" not in antes
    ponteiro = raiz / publicacao.PONTEIRO
    ponteiro.write_text(ponteiro.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert painel.assinatura_lote(raiz, mundo.modelos) != antes
    assert painel.assinatura_lote(tmp_path / "nada", mundo.modelos).startswith("ausente|")

    def sumiu(_caminho: Path) -> str:
        raise FileNotFoundError("o ponteiro foi trocado durante a leitura")
    monkeypatch.setattr(painel, "sha256_arquivo", sumiu)
    assert painel.assinatura_lote(raiz, mundo.modelos).startswith("indisponível")


def apontar(monkeypatch, lote: Path, pacote: Path) -> None:
    monkeypatch.setenv("PI2_LOTE_SPRINT4", str(lote))
    monkeypatch.setenv("PI2_MODELOS_SPRINT4", str(pacote))


class TestAplicativo:
    def test_abre_com_aviso_de_dados_sinteticos_e_quatro_abas(self, mundo, monkeypatch):
        apontar(monkeypatch, mundo.lote, mundo.modelos)
        at = AppTest.from_file(APP, default_timeout=120).run()
        assert not at.exception
        assert "Inteligência Tributária" in at.title[0].value
        assert any("Dados individuais sintéticos" in w.value for w in at.warning)
        assert len(at.tabs) == 4 and len(at.dataframe) >= 4

    def test_filtro_de_regiao_e_ordem_por_valor_esperado(self, mundo, monkeypatch):
        apontar(monkeypatch, mundo.lote, mundo.modelos)
        at = AppTest.from_file(APP, default_timeout=120).run()
        at.sidebar.multiselect[0].select("NORTE").run()
        ranking = at.dataframe[0].value
        assert set(ranking["região"]) == {"NORTE"}
        at.sidebar.radio[0].set_value("valor_esperado").run()
        lote = painel.carregar_lote(mundo.lote, mundo.modelos)
        esperado = painel.ranking(painel.Filtro(regioes=("NORTE",)).aplicar(lote.devedores), "valor_esperado", 50)
        assert at.dataframe[0].value["devedor sintético"].tolist() == esperado["id_imovel"].tolist()

    def test_filtro_de_faixa_usa_os_mesmos_devedores_no_ranking_e_na_projecao(self, mundo, monkeypatch):
        """F05 pela interface: os cartões da projeção contam os mesmos devedores e créditos do ranking."""
        apontar(monkeypatch, mundo.lote, mundo.modelos)
        lote = painel.carregar_lote(mundo.lote, mundo.modelos)
        faixa = str(lote.devedores["faixa"].mode().iloc[0])
        at = AppTest.from_file(APP, default_timeout=120).run()
        at.sidebar.multiselect[1].select(faixa).run()
        sel = painel.selecionar(lote, painel.Filtro(faixas=(faixa,)))
        assert set(at.dataframe[0].value["faixa"]) == {faixa}
        assert at.metric[0].value == f"{len(sel.creditos):,}".replace(",", ".")
        assert at.metric[1].value == f"{len(sel.devedores):,}".replace(",", ".")

    def test_sem_lote_mostra_erro_claro_e_nenhum_numero(self, mundo, tmp_path, monkeypatch):
        apontar(monkeypatch, tmp_path / "sem_lote", mundo.modelos)
        at = AppTest.from_file(APP, default_timeout=120).run()
        assert at.error and "Painel indisponível" in at.error[0].value and not at.dataframe

    @pytest.mark.parametrize("cenario", adulterar.CENARIOS_DA_REVISAO)
    def test_recusa_lote_invalido_pela_mesma_chamada_da_interface(self, mundo, tmp_path, monkeypatch, cenario):
        """F03 pela interface: manifesto vazio, hashes incompletos, versão incompatível e conteúdo alterado."""
        apontar(monkeypatch, *adulterar.cenario(mundo, tmp_path, cenario))
        at = AppTest.from_file(APP, default_timeout=120).run()
        assert not at.exception and at.error and "Painel indisponível" in at.error[0].value
        assert not at.dataframe and not at.metric


def test_faixas_sempre_presentes_valor_abreviado_e_centro_do_mapa(creditos):
    devedores = inferencia.devedores(creditos, 0.33, 0.66)      # 10 é MEDIA, 20 é ALTA, 30 e 40 são BAIXA
    tabela = painel.por_faixa(devedores.loc[devedores["faixa"] == "BAIXA"])
    assert tabela["faixa"].tolist() == ["ALTA", "MEDIA", "BAIXA"] and tabela["devedores"].tolist() == [0, 0, 2]
    assert tabela["creditos"].tolist() == [0, 0, 2] and tabela.loc[2, "principal_em_aberto_centavos"] == 1000
    assert tabela.loc[2, "valor_esperado_centavos"] == 200
    assert painel.milhoes(6_011_872_219) == "R$ 60,1 mi"
    quadrado = {"features": [{"geometry": {"type": "Polygon",
                                           "coordinates": [[[-48.4, -10.3], [-48.2, -10.3], [-48.2, -10.1]]]}}]}
    assert painel.centro(quadrado) == pytest.approx((-10.3, -48.2))   # mediana dos três vértices
    assert painel.centro({"features": []}) == (-10.24, -48.33)
