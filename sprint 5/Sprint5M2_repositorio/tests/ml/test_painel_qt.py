"""E4 — painel Qt, a interface principal: os números do pipeline, sem exceção crua e acessível.

A interface só apresenta, e por isso os testes comparam o que ela mostra com o que pipeline.ml.painel calcula
para o mesmo lote e o mesmo filtro: ranking, projeção, faixas, mapa e exportação. Os testes também conferem
que um lote recusado vira mensagem em linguagem simples sem nenhum número, que todo controle interativo tem
nome acessível e lugar na ordem de tabulação e que os pares de cores do tema passam no contraste da WCAG.
Rodam sem tela (QT_QPA_PLATFORM=offscreen) e são pulados se o PySide6 ou o pytest-qt não estiverem instalados.
"""
# pyright: reportMissingImports=false, reportAttributeAccessIssue=false
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pandas as pd  # noqa: E402
import pytest  # noqa: E402

pytest.importorskip("PySide6")
pytest.importorskip("pytestqt")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QShortcut  # noqa: E402
from PySide6.QtWidgets import (QAbstractButton, QApplication, QComboBox, QFileDialog, QGraphicsView,  # noqa: E402
                               QLineEdit, QListWidget, QTableView)

from app.qt import janela as modulo_janela  # noqa: E402
from app.qt import tema  # noqa: E402
from app.qt.__main__ import main  # noqa: E402
from app.qt.janela import JanelaPrincipal  # noqa: E402
from app.qt.servico import Estado, Painel, numero  # noqa: E402
from pipeline.ml import painel, publicacao  # noqa: E402
from tests.ml import adulterar  # noqa: E402
from tests.ml import test_publicacao as publicacoes  # noqa: E402  (o módulo, para não coletar a classe de novo)

pytestmark = pytest.mark.sprint4


def abrir(qtbot, lote, pacote) -> JanelaPrincipal:
    tema.aplicar(QApplication.instance())
    j = JanelaPrincipal(Painel(lote, pacote))
    qtbot.addWidget(j)
    j.show()
    return j


@pytest.fixture
def janela(qtbot, mundo) -> JanelaPrincipal:
    return abrir(qtbot, mundo.lote, mundo.modelos)


@pytest.fixture
def lote(mundo) -> painel.Lote:
    return painel.carregar_lote(mundo.lote, mundo.modelos)


def exibidos(tabela: QTableView, coluna: int) -> list[str]:
    modelo = tabela.model()
    return [modelo.index(i, coluna).data() for i in range(modelo.rowCount())]


def test_abre_com_lote_conferido_e_aviso_de_dados_sinteticos_sempre_visivel(janela, mundo):
    assert janela.paginas.currentIndex() == 0 and "conferido" in janela.estado_lote.text()
    avisos = [w for w in janela.findChildren(type(janela.aviso_erro)) if w.property("aviso") == "sintetico"]
    assert len(avisos) == 1 and avisos[0].isVisible() and "sintéticos" in avisos[0].titulo.text()
    for i in range(5):
        janela.ir(i)
        assert avisos[0].isVisible()


def test_ranking_tem_a_ordem_e_os_valores_do_pipeline(janela, lote):
    janela.ir(1)
    esperado = painel.ranking(lote.devedores, "valor_esperado", 50)
    tabela = janela.telas[1].tabela
    assert exibidos(tabela, 1) == esperado["id_imovel"].astype(str).tolist()
    assert exibidos(tabela, 8)[0] == painel.reais(esperado["valor_esperado_centavos"].iloc[0])
    janela.ordem.botoes["score"].click()
    por_score = painel.ranking(lote.devedores, "score", 50)
    assert exibidos(tabela, 1) == por_score["id_imovel"].astype(str).tolist()


def test_filtro_de_regiao_vale_para_ranking_projecao_e_mapa(janela, lote):
    regiao = str(lote.devedores["regiao"].mode().iloc[0])
    janela.f_regiao.definir((regiao,))
    sel = painel.selecionar(lote, painel.Filtro(regioes=(regiao,)))
    janela.ir(1)
    assert set(exibidos(janela.telas[1].tabela, 3)) == {regiao}
    janela.ir(3)
    cartoes = janela.telas[3].cartoes
    p = painel.projecao(sel.creditos)
    assert cartoes["creditos"].valor.text() == numero(p["creditos"])
    assert cartoes["devedores"].valor.text() == numero(p["devedores"])
    assert cartoes["esperado"].detalhe.text().startswith(painel.reais(p["valor_esperado_centavos"]))
    janela.ir(2)
    tabela = painel.mapa_setores(sel.risco, sel.creditos, int(lote.manifesto["politica"]["k_minimo_imoveis"]))
    setores = {str(f["properties"]["cd_setor"]) for f in lote.geojson["features"]}
    assert set(janela.telas[2].mapa.itens) == set(tabela["cd_setor"].astype(str)) & setores


def test_resumo_e_faixas_iguais_ao_pipeline(janela, lote):
    janela.ir(0)
    p, faixas = painel.projecao(lote.creditos), painel.por_faixa(lote.devedores)
    cartoes = janela.telas[0].cartoes
    assert cartoes["devedores"].valor.text() == numero(p["devedores"])
    assert cartoes["principal"].detalhe.text() == painel.reais(p["principal_em_aberto_centavos"])
    barras = janela.telas[0].barras.categorias
    assert [c.chave for c in barras] == ["ALTA", "MEDIA", "BAIXA"]          # as três faixas, mesmo vazias
    assert [c.valores[0] for c in barras] == faixas["devedores"].astype(float).tolist()
    achado = painel.achado_m2(lote)
    assert janela.telas[0].achado.isHidden() == (achado is None)


def test_mapa_desenha_um_poligono_por_setor_e_suprime_sem_mostrar_valor(janela, lote):
    janela.ir(2)
    tela = janela.telas[2]
    for medida in ("taxa_observada", "risco_previsto", "valor_esperado_centavos"):
        tela.medida.botoes[medida].click()
        tabela = tela.tabela_mapa.set_index(tela.tabela_mapa["cd_setor"].astype(str))
        for setor, item in tela.mapa.itens.items():
            suprimido = pd.isna(tabela.loc[setor, medida])
            assert (item.brush().style() == Qt.BrushStyle.BDiagPattern) == suprimido
            assert ("suprimido" in item.toolTip()) == suprimido


def test_ver_ranking_do_setor_filtra_e_leva_ao_ranking(janela, lote):
    janela.ir(2)
    tela = janela.telas[2]
    setor = str(lote.devedores["cd_setor"].mode().iloc[0])
    tela.selecionar_setor(setor)
    assert tela.ver.isEnabled() and setor in tela.setor.text()
    tela.ver.click()
    assert janela.pilha.currentIndex() == 1 and janela.estado.setores == (setor,)
    assert set(exibidos(janela.telas[1].tabela, 2)) == {setor}


def test_exportar_grava_os_creditos_da_selecao(janela, lote, tmp_path, monkeypatch):
    regiao = str(lote.devedores["regiao"].mode().iloc[0])
    janela.f_regiao.definir((regiao,))
    destino = tmp_path / "creditos.csv"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a, **_k: (str(destino), ""))
    janela.exportar()
    gravado = pd.read_csv(destino, sep=";", encoding="utf-8-sig")
    sel = painel.selecionar(lote, painel.Filtro(regioes=(regiao,)))
    assert sorted(gravado["id_credito"].astype(str)) == sorted(sel.creditos["id_credito"].astype(str))


def test_detalhar_mostra_os_creditos_do_devedor(janela, lote, monkeypatch):
    abertos = []
    monkeypatch.setattr(modulo_janela.DialogoCreditos, "exec", lambda self: abertos.append(self) or 0)
    janela.ir(1)
    tela = janela.telas[1]
    tela.tabela.selectRow(0)
    assert tela.detalhar.isEnabled()
    tela.detalhar.click()
    devedor = exibidos(tela.tabela, 1)[0]
    assert len(abertos) == 1
    assert abertos[0].tabela.model().rowCount() == int((lote.creditos["id_imovel"].astype(str) == devedor).sum())


@pytest.mark.parametrize("cenario", adulterar.CENARIOS_DA_REVISAO)
def test_lote_recusado_mostra_mensagem_clara_e_nenhum_numero(qtbot, mundo, tmp_path, cenario):
    j = abrir(qtbot, *adulterar.cenario(mundo, tmp_path, cenario))
    assert j.paginas.currentIndex() == 1 and "Painel indisponível" in j.aviso_erro.titulo.text()
    assert j.aviso_erro.mensagem.text() and j.estado_lote.text() == ""
    assert j.paginas.widget(0).isHidden() or not j.paginas.widget(0).isVisible()


def test_tentar_novamente_abre_o_lote_quando_ele_aparece(qtbot, mundo, tmp_path):
    vazio = tmp_path / "lote"
    j = abrir(qtbot, vazio, mundo.modelos)
    assert j.paginas.currentIndex() == 1 and "nenhum lote" in j.aviso_erro.mensagem.text()
    adulterar.copiar(mundo.lote, vazio)
    j.tentar.click()
    assert j.paginas.currentIndex() == 0 and "conferido" in j.estado_lote.text()


def test_atualizar_dados_le_o_lote_novo_publicado(qtbot, mundo, tmp_path):
    raiz = adulterar.copiar(mundo.lote, tmp_path / "lote")
    j = abrir(qtbot, raiz, mundo.modelos)
    novo = "20261231T235959-abcdef"
    publicacao.publicar(raiz, publicacoes.TestPublicacao.gravacoes(mundo),
                        publicacoes.TestPublicacao.manifesto(mundo, novo))
    assert j.servico.ha_lote_novo()
    j.atualizar_dados.click()
    assert novo.split("-")[0] in j.estado_lote.text() and not j.servico.ha_lote_novo()


def test_controles_interativos_tem_nome_acessivel(janela):
    tipos = (QAbstractButton, QComboBox, QLineEdit, QListWidget, QTableView, QGraphicsView)
    controles = [w for t in tipos for w in janela.findChildren(t)
                 if w.metaObject().className() != "QTableCornerButton"]
    assert len(controles) > 20
    sem_nome = [f"{w.metaObject().className()}:{getattr(w, 'text', lambda: '')()}" for w in controles
                if not w.accessibleName().strip()]
    assert sem_nome == []


def test_ordem_de_tabulacao_alcanca_os_controles_principais(janela):
    """Grupos exclusivos (navegação, ordenação) seguem o padrão de abas: o Tab chega ao item marcado e as
    setas percorrem os demais; todo outro controle principal entra na ordem do Tab."""
    cadeia, w = [], janela.nextInFocusChain()
    while w is not janela and len(cadeia) < 2000:
        cadeia.append(w)
        w = w.nextInFocusChain()
    marcado_nav = janela.botoes_nav[janela.pilha.currentIndex()]
    marcado_ordem = janela.ordem.botoes[janela.ordem.valor()]
    principais = [janela.atualizar_dados, marcado_nav, janela.f_regiao.botao, janela.f_faixa.botao,
                  janela.f_setor.botao, marcado_ordem, janela.limpar, janela.telas[1].tabela, janela.telas[1].k,
                  janela.telas[1].exportar, janela.telas[2].mapa]
    for controle in principais:
        assert controle in cadeia and controle.focusPolicy() & Qt.FocusPolicy.TabFocus, controle.accessibleName()


def test_setas_percorrem_a_navegacao_como_abas(qtbot, janela):
    with qtbot.waitActive(janela):
        janela.activateWindow()
    janela.botoes_nav[0].setFocus()
    qtbot.waitUntil(lambda: janela.botoes_nav[0].hasFocus())
    qtbot.keyClick(janela.botoes_nav[0], Qt.Key.Key_Down)
    assert janela.pilha.currentIndex() == 1 and janela.botoes_nav[1].hasFocus()


def test_atalhos_de_teclado_trocam_de_tela(janela):
    atalhos = {a.key().toString(): a for a in janela.findChildren(QShortcut)}
    assert {"Ctrl+1", "Ctrl+2", "Ctrl+3", "Ctrl+4", "Ctrl+5", "F5", "Ctrl+E"} <= set(atalhos)
    atalhos["Ctrl+3"].activated.emit()
    assert janela.pilha.currentIndex() == 2 and janela.botoes_nav[2].isChecked()
    atalhos["Ctrl+5"].activated.emit()
    assert janela.pilha.currentIndex() == 4 and not janela.barra_filtros.isVisible()   # Sobre não usa filtros


def test_contraste_das_cores_do_tema():
    assert tema.contraste("#000000", "#FFFFFF") == pytest.approx(21.0)
    assert tema.contraste("#777777", "#FFFFFF") == pytest.approx(4.48, abs=0.01)
    texto = {par: tema.contraste(tema.CORES[par[0]], tema.CORES[par[1]]) for par in tema.PARES_DE_TEXTO}
    graficos = {par: tema.contraste(tema.CORES[par[0]], tema.CORES[par[1]]) for par in tema.PARES_GRAFICOS}
    assert [p for p, c in texto.items() if c < 4.5] == [] and [p for p, c in graficos.items() if c < 3.0] == []


def test_fonte_raleway_embutida_e_registrada(qtbot):
    assert tema.carregar_fontes() == "Raleway"
    assert (tema.PASTA_FONTES / "OFL.txt").read_text(encoding="utf-8").startswith("Copyright 2010 The Raleway")


def test_servico_e_estado_sem_interface(mundo, lote):
    s = Painel(mundo.lote, mundo.modelos)
    s.carregar()
    estado = Estado().com(faixas=("BAIXA",), k=10)
    sel = s.selecionar(estado)
    assert len(s.ranking(sel, estado)) <= 10 and set(sel.devedores["faixa"]) <= {"BAIXA"}
    assert s.opcoes()["faixas"] == ["ALTA", "MEDIA", "BAIXA"] and not s.ha_lote_novo()
    assert s.precisao_no_topo() == pytest.approx(painel.precisao_no_topo(lote.risco))


def test_capturas_das_cinco_telas_pela_linha_de_comando(qtbot, mundo, tmp_path, monkeypatch):
    monkeypatch.setenv("PI2_LOTE_SPRINT4", str(mundo.lote))
    monkeypatch.setenv("PI2_MODELOS_SPRINT4", str(mundo.modelos))
    assert main(["--capturas", str(tmp_path)]) == 0
    assert sorted(p.name for p in tmp_path.glob("*.png")) == [
        "01_resumo.png", "02_ranking_de_devedores.png", "03_mapa_por_setor.png", "04_projecao_de_arrecadacao.png",
        "05_sobre_o_modelo.png"]
