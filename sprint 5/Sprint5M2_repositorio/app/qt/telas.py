"""As cinco telas do painel Qt, na ordem do desenho no Figma: Resumo, Ranking, Mapa, Projeção e Sobre o modelo.

Cada tela recebe o serviço, o estado dos filtros e a seleção já calculada, e só apresenta. Os textos explicam
o número ao lado dele, porque o analista precisa saber o que o score significa e o que ele não promete antes
de usá-lo para priorizar a cobrança (LGPD, art. 20: a decisão automatizada precisa de critérios explicáveis).
"""
from __future__ import annotations

from collections.abc import Callable

import pandas as pd
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QHeaderView, QListWidget, QListWidgetItem,
                               QSizePolicy, QTableView, QWidget)

from app.qt.componentes import (Aviso, Botao, Cartao, CartaoIndicador, Segmentado, Selo, coluna, linha, rotulo)
from app.qt.graficos import BarrasHorizontais, Categoria
from app.qt.mapa import LegendaRampa, MapaSetores
from app.qt.modelos_qt import Coluna, ModeloTabela, ordenavel
from app.qt.servico import (MEDIDAS, NOMES_FAIXA, NOMES_MODELO, Estado, Painel, decimal, numero, percentual)
from pipeline.ml.painel import Selecao, milhoes, reais


def tabela(modelo: ModeloTabela, nome: str) -> QTableView:
    """Tabela somente leitura, ordenável pelo cabeçalho, com seleção de linha inteira."""
    t = QTableView()
    t.setModel(ordenavel(modelo))
    t.setSortingEnabled(True)
    t.sortByColumn(-1, Qt.SortOrder.AscendingOrder)       # abre na ordem de origem; o clique no cabeçalho reordena
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    t.setAlternatingRowColors(True)
    t.verticalHeader().setVisible(False)
    # largura pelo conteúdo uma vez a cada troca de dados (não a cada relayout); o analista ainda pode ajustar
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    t.horizontalHeader().setStretchLastSection(True)
    modelo.modelReset.connect(t.resizeColumnsToContents)
    t.setAccessibleName(nome)
    return t


class Tela(QWidget):
    TITULO = ""

    def __init__(self) -> None:
        super().__init__()
        self.corpo = coluna(16)
        self.setLayout(self.corpo)

    def subtitulo(self, servico: Painel, estado: Estado) -> str:
        return ""

    def atualizar(self, servico: Painel, estado: Estado, sel: Selecao) -> None:
        raise NotImplementedError


class TelaResumo(Tela):
    TITULO = "Resumo da carteira"

    def __init__(self) -> None:
        super().__init__()
        self.cartoes = {k: CartaoIndicador(t) for k, t in (("devedores", "Devedores na carteira"),
                                                           ("creditos", "Créditos inscritos"),
                                                           ("principal", "Principal em aberto"),
                                                           ("esperado", "Valor esperado em 365 dias"))}
        topo = linha(16)
        for c in self.cartoes.values():
            topo.addWidget(c)
        uso = Cartao("Como usar o painel")
        for i, texto in enumerate(("1. Escolha a região, a faixa ou o setor nos filtros acima.",
                                   "2. Abra o Ranking para ver quais devedores priorizar e por quê.",
                                   "3. Confira na Projeção quanto a seleção pode render em 365 dias.",
                                   "O painel apoia a decisão do analista: ele não decide a cobrança.")):
            uso.corpo.addWidget(rotulo(texto, "destaque" if i == 3 else "", quebrar=True))
        uso.corpo.addStretch(1)
        faixas = Cartao("Devedores por faixa de recuperabilidade")
        self.barras = BarrasHorizontais([("devedores", "primaria")], "Devedores por faixa de recuperabilidade")
        self.nota = rotulo("", "nota", quebrar=True)
        faixas.corpo.addWidget(self.barras)
        faixas.corpo.addWidget(self.nota)
        meio = linha(16)
        meio.addWidget(uso, 1)
        meio.addWidget(faixas, 1)
        self.achado = Aviso("info", "Por que todos estão na faixa baixa?")
        self.corpo.addLayout(topo)
        self.corpo.addLayout(meio)
        self.corpo.addWidget(self.achado)
        self.corpo.addStretch(1)

    def subtitulo(self, servico: Painel, estado: Estado) -> str:
        foto = servico.manifesto()["m2"]["fotografia"]
        return (f"Devedores sintéticos com dívida inscrita e aberta em {foto[8:10]}/{foto[5:7]}/{foto[:4]}, sob os "
                "filtros escolhidos. Todas as telas usam a mesma seleção.")

    def atualizar(self, servico: Painel, estado: Estado, sel: Selecao) -> None:
        p = servico.indicadores(sel)
        self.cartoes["devedores"].definir(numero(p["devedores"]), "imóveis sintéticos com dívida aberta")
        self.cartoes["creditos"].definir(numero(p["creditos"]), "um crédito = imóvel × exercício")
        self.cartoes["principal"].definir(milhoes(p["principal_em_aberto_centavos"]), reais(p["principal_em_aberto_centavos"]))
        self.cartoes["esperado"].definir(milhoes(p["valor_esperado_centavos"]),
                                         f"{percentual(p['fracao_esperada'])} do principal; não é efeito da cobrança")
        f = servico.faixas(sel)
        self.barras.definir([Categoria(str(r.faixa), NOMES_FAIXA[str(r.faixa)], [float(r.devedores)],
                                       [f"{numero(r.devedores)} devedores"]) for r in f.itertuples()])
        self.nota.setText("Cortes: " + "; ".join(servico.nomes_faixa().values()) + ". Faixa vazia também é informação.")
        achado = servico.achado_m2()
        self.achado.setVisible(bool(achado))
        if achado:
            self.achado.definir("Por que todos estão na faixa baixa?",
                                "Na simulação, a chance anual de pagar uma dívida inscrita é a mesma para todos (12%). O "
                                f"modelo de recuperabilidade não distingue devedores (ROC-AUC {decimal(achado['roc_auc'])} no "
                                "teste); por isso, ordene o ranking por valor esperado.")


COLUNAS_RANKING = [
    Coluna("Posição", "posicao", numero, True), Coluna("Devedor sintético", "id_imovel", str),
    Coluna("Setor censitário", "cd_setor", str), Coluna("Região", "regiao", str),
    Coluna("Créditos", "creditos", numero, True),
    Coluna("Principal em aberto", "principal_em_aberto_centavos", reais, True),
    Coluna("Score", "score_devedor", lambda v: decimal(float(v), 3), True,  # type: ignore[arg-type]
           "Fração esperada do principal recuperada em 365 dias"),
    Coluna("Faixa", "faixa", lambda f: Selo.TEXTOS.get(str(f), str(f))),
    Coluna("Valor esperado", "valor_esperado_centavos", reais, True, "Principal em aberto × probabilidade de pagamento")]


class TelaRanking(Tela):
    TITULO = "Ranking de devedores"
    kMudou = Signal(int)
    exportarPedido = Signal()
    detalharPedido = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.achado = Aviso("info", "O score quase não varia entre devedores")
        self.modelo = ModeloTabela(COLUNAS_RANKING)
        self.tabela = tabela(self.modelo, "Ranking de devedores")
        self.tabela.setMinimumHeight(260)
        self.k = QComboBox()
        for n in (10, 25, 50, 100, 250, 500):
            self.k.addItem(f"{n} devedores", n)
        self.k.setAccessibleName("Quantos devedores mostrar")
        self.contagem = rotulo("", "nota")
        self.exportar = Botao("Exportar CSV", "secundario", "Salva os créditos dos devedores filtrados (Ctrl+E)")
        self.detalhar = Botao("Ver créditos do devedor", "primario", "Mostra os créditos que formam o score do devedor")
        self.detalhar.setEnabled(False)
        rodape = linha(16)
        quantidade = coluna(4)
        quantidade.addWidget(rotulo("Mostrar", "campo"))
        quantidade.addWidget(self.k)
        rodape.addLayout(quantidade)
        rodape.addWidget(self.contagem, 0, Qt.AlignmentFlag.AlignBottom)
        rodape.addStretch(1)
        rodape.addWidget(self.exportar, 0, Qt.AlignmentFlag.AlignBottom)
        rodape.addWidget(self.detalhar, 0, Qt.AlignmentFlag.AlignBottom)
        self.corpo.addWidget(self.achado)
        self.corpo.addWidget(self.tabela, 1)
        self.corpo.addLayout(rodape)
        self.k.currentIndexChanged.connect(lambda _i: self.kMudou.emit(int(self.k.currentData())))
        self.exportar.clicked.connect(self.exportarPedido.emit)
        self.detalhar.clicked.connect(self._detalhar)
        self.tabela.doubleClicked.connect(lambda _i: self._detalhar())
        self.tabela.selectionModel().selectionChanged.connect(
            lambda *_a: self.detalhar.setEnabled(self.devedor_atual() is not None))

    def subtitulo(self, servico: Painel, estado: Estado) -> str:
        if estado.ordem == "valor_esperado":
            return ("Ordenado por valor esperado de recuperação em 365 dias (principal em aberto × probabilidade de "
                    "pagamento). Clique em um cabeçalho para reordenar a lista exibida.")
        return ("Ordenado pelo score de recuperabilidade, a fração esperada do principal recuperada em 365 dias. "
                "Clique em um cabeçalho para reordenar a lista exibida.")

    def atualizar(self, servico: Painel, estado: Estado, sel: Selecao) -> None:
        tabela_ranking = servico.ranking(sel, estado)
        self.modelo.definir(tabela_ranking)
        self.tabela.sortByColumn(-1, Qt.SortOrder.AscendingOrder)   # volta à ordem do critério escolhido
        self.k.blockSignals(True)
        self.k.setCurrentIndex(max(0, self.k.findData(estado.k)))
        self.k.blockSignals(False)
        self.contagem.setText(f"Mostrando {numero(len(tabela_ranking))} de {numero(len(sel.devedores))} "
                              "devedores no filtro")
        self.detalhar.setEnabled(False)
        achado = servico.achado_m2()
        self.achado.setVisible(bool(achado))
        if achado:
            menor, maior = servico.faixa_do_score()
            self.achado.definir("O score quase não varia entre devedores",
                                f"Na carteira, o score de recuperabilidade vai de {decimal(menor)} a {decimal(maior)}; por "
                                "isso, o valor esperado ordena melhor. As duas ordenações ficam disponíveis e separadas.")

    def devedor_atual(self) -> str | None:
        linhas = self.tabela.selectionModel().selectedRows()
        if not linhas:
            return None
        origem = self.tabela.model().mapToSource(linhas[0])  # type: ignore[attr-defined]
        return str(self.modelo.linha(origem.row())["id_imovel"])

    def _detalhar(self) -> None:
        devedor = self.devedor_atual()
        if devedor is not None:
            self.detalharPedido.emit(devedor)


class DialogoCreditos(QDialog):
    """Os créditos de um devedor: mostra de onde vêm o score e a faixa que o ranking exibe."""

    def __init__(self, devedor: str, creditos: pd.DataFrame, pai: QWidget | None = None) -> None:
        super().__init__(pai)
        self.setWindowTitle(f"Créditos do devedor sintético {devedor}")
        corpo = coluna(12, (24, 24, 24, 24))
        corpo.addWidget(rotulo(f"Créditos do devedor sintético {devedor}", "secao"))
        corpo.addWidget(rotulo("O score do devedor é a média do score dos créditos, ponderada pelo principal em aberto; "
                               "a faixa sai desse score. O valor esperado soma principal × probabilidade.", quebrar=True))
        modelo = ModeloTabela([Coluna("Exercício", "exercicio", lambda v: str(int(v)), True),  # type: ignore[arg-type]
                               Coluna("Crédito", "id_credito", str),
                               Coluna("Principal em aberto", "principal_em_aberto_centavos", reais, True),
                               Coluna("Score", "score", lambda v: decimal(float(v), 3), True),  # type: ignore[arg-type]
                               Coluna("Valor esperado", "valor_esperado_centavos", reais, True)])
        modelo.definir(creditos)
        self.tabela = tabela(modelo, f"Créditos do devedor {devedor}")
        corpo.addWidget(self.tabela, 1)
        fechar = Botao("Fechar", "secundario")
        fechar.clicked.connect(self.accept)
        corpo.addWidget(fechar, 0, Qt.AlignmentFlag.AlignRight)
        self.setLayout(corpo)
        self.resize(760, 420)


def rotulo_medida(medida: str) -> Callable[[object], str]:
    def formatar(valor: object) -> str:
        if valor is None or pd.isna(valor):  # type: ignore[arg-type]
            return "suprimido ou sem dado"
        return reais(float(valor)) if medida.endswith("centavos") else percentual(float(valor))  # type: ignore[arg-type]
    return formatar


class TelaMapa(Tela):
    TITULO = "Mapa por setor censitário"
    verRankingSetor = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.medida = Segmentado("Medida do mapa", MEDIDAS.items(), "taxa_observada")
        self.mapa = MapaSetores()
        self.mapa.setMinimumHeight(260)
        self.mapa.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.legenda = LegendaRampa()
        esquerda = coluna(8)
        esquerda.addWidget(self.mapa, 1)
        esquerda.addWidget(self.legenda)
        esquerda.addWidget(rotulo("Role o mouse para aproximar, arraste para mover e dê um clique duplo para voltar à "
                                  "cidade inteira.", "nota"))
        self.cartao_setor = Cartao("Setor selecionado", 6)
        self.setor = rotulo("Clique em um setor do mapa.", "destaque", quebrar=True)
        self.detalhes = rotulo("", quebrar=True)
        self.ver = Botao("Ver ranking do setor", "primario", "Filtra o ranking pelos devedores deste setor")
        self.ver.setEnabled(False)
        for w in (self.setor, self.detalhes, self.ver):
            self.cartao_setor.corpo.addWidget(w)
        self.cartao_topo = Cartao("", 6)
        self.titulo_topo = rotulo("", "secao", quebrar=True)
        self.topo = QListWidget()
        self.topo.setAccessibleName("Setores com maior valor da medida")
        self.topo.setMaximumHeight(128)
        self.cartao_topo.corpo.addWidget(self.titulo_topo)
        self.cartao_topo.corpo.addWidget(self.topo)
        lado = coluna(16)
        lado.addWidget(self.cartao_setor)
        lado.addWidget(self.cartao_topo, 1)
        lado_w = QWidget()
        lado_w.setLayout(lado)
        lado_w.setFixedWidth(330)
        conteudo = linha(16)
        conteudo.addLayout(esquerda, 1)
        conteudo.addWidget(lado_w)
        self.corpo.addWidget(self.medida)
        self.corpo.addLayout(conteudo, 1)
        self.tabela_mapa = pd.DataFrame()
        self._servico: Painel | None = None
        self.medida.mudou.connect(lambda _m: self._desenhar())
        self.mapa.setorSelecionado.connect(self.mostrar_setor)
        self.topo.itemClicked.connect(lambda item: self.selecionar_setor(str(item.data(Qt.ItemDataRole.UserRole))))
        self.ver.clicked.connect(lambda: self.verRankingSetor.emit(self.mapa.selecionado or ""))

    def subtitulo(self, servico: Painel, estado: Estado) -> str:
        k = servico.manifesto()["politica"]["k_minimo_imoveis"]
        return (f"Cada setor é uma área do IBGE, não uma unidade de cobrança. Setores com menos de {k} imóveis (ou "
                "devedores, no valor esperado) ficam em cinza hachurado, sem valor, para proteger a privacidade.")

    def atualizar(self, servico: Painel, estado: Estado, sel: Selecao) -> None:
        self._servico = servico
        self.tabela_mapa = servico.mapa(sel)
        self._desenhar()

    def _desenhar(self) -> None:
        if self._servico is None or self.tabela_mapa.empty:
            return
        medida, t = self.medida.valor(), self.tabela_mapa
        formatar = rotulo_medida(medida)
        self.mapa.desenhar(self._servico.exigir().geojson, t, medida, formatar)
        k = int(self._servico.manifesto()["politica"]["k_minimo_imoveis"])
        self.legenda.definir(formatar(t[medida].min()), formatar(t[medida].max()), k)
        self.titulo_topo.setText(f"Os 5 setores com maior {MEDIDAS[medida].split(' (')[0].lower()}")
        self.topo.clear()
        for r in t.dropna(subset=[medida]).sort_values(medida, ascending=False).head(5).itertuples():
            item = QListWidgetItem(f"{r.cd_setor} · {formatar(getattr(r, medida))}")
            item.setData(Qt.ItemDataRole.UserRole, str(r.cd_setor))
            self.topo.addItem(item)
        if self.mapa.selecionado:
            self.mostrar_setor(self.mapa.selecionado)

    def selecionar_setor(self, setor: str) -> None:
        self.mapa.realcar(setor)
        self.mostrar_setor(setor)

    def mostrar_setor(self, setor: str) -> None:
        linha_setor = self.tabela_mapa.loc[self.tabela_mapa["cd_setor"].astype(str) == setor]
        if linha_setor.empty:
            return
        r = linha_setor.iloc[0]
        self.setor.setText(f"Setor {setor}")
        partes = [f"{nome}: {rotulo_medida(m)(r[m])}" for m, nome in MEDIDAS.items()]
        partes += [f"Imóveis no exercício do M1: {numero(r['imoveis_m1'])}",
                   f"Devedores na carteira do M2: {numero(r['devedores_m2'])}"]
        self.detalhes.setText("\n".join(partes))
        self.ver.setEnabled(True)


class TelaProjecao(Tela):
    TITULO = "Projeção de arrecadação potencial em 365 dias"
    exportarPedido = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.cartoes = {k: CartaoIndicador(t) for k, t in (("creditos", "Créditos elegíveis"),
                                                           ("devedores", "Devedores sintéticos"),
                                                           ("principal", "Principal em aberto"),
                                                           ("esperado", "Valor esperado em 365 dias"))}
        topo = linha(16)
        for c in self.cartoes.values():
            topo.addWidget(c)
        grafico = Cartao("Principal e valor esperado por faixa do devedor", 12)
        self.barras = BarrasHorizontais([("principal em aberto", "grafico_principal"),
                                         ("valor esperado em 365 dias", "primaria")],
                                        "Principal e valor esperado por faixa do devedor")
        grafico.corpo.addWidget(self.barras)
        grafico.corpo.addStretch(1)
        ressalvas = Cartao("O que a projeção não é", 8)
        ressalvas.setFixedWidth(340)
        for texto in ("Não inclui juros futuros nem parcelamentos.",
                      "Não é aumento causal de arrecadação: o modelo estima a chance de pagamento, não o efeito de uma "
                      "ação de cobrança."):
            ressalvas.corpo.addWidget(rotulo(texto, quebrar=True))
        self.conciliacao = rotulo("", quebrar=True)
        ressalvas.corpo.addWidget(self.conciliacao)
        self.exportar = Botao("Exportar créditos filtrados (CSV)", "primario",
                              "Salva os créditos dos devedores filtrados (Ctrl+E)")
        ressalvas.corpo.addWidget(self.exportar)
        ressalvas.corpo.addStretch(1)
        meio = linha(16)
        meio.addWidget(grafico, 1)
        meio.addWidget(ressalvas)
        self.corpo.addLayout(topo)
        self.corpo.addLayout(meio, 1)
        self.exportar.clicked.connect(self.exportarPedido.emit)

    def subtitulo(self, servico: Painel, estado: Estado) -> str:
        foto = servico.manifesto()["m2"]["fotografia"]
        return ("Soma de principal em aberto × probabilidade de pagamento dos créditos selecionados, inscritos e "
                f"abertos em {foto[8:10]}/{foto[5:7]}/{foto[:4]}.")

    def atualizar(self, servico: Painel, estado: Estado, sel: Selecao) -> None:
        p = servico.indicadores(sel)
        sem_duplicar = "sem créditos duplicados" if p["duplicados"] == 0 else f"{numero(p['duplicados'])} duplicados"
        self.cartoes["creditos"].definir(numero(p["creditos"]), sem_duplicar)
        self.cartoes["devedores"].definir(numero(p["devedores"]), "1 imóvel = 1 devedor sintético")
        self.cartoes["principal"].definir(milhoes(p["principal_em_aberto_centavos"]), reais(p["principal_em_aberto_centavos"]))
        self.cartoes["esperado"].definir(milhoes(p["valor_esperado_centavos"]),
                                         f"{reais(p['valor_esperado_centavos'])} · {percentual(p['fracao_esperada'])} do principal")

        def curto(centavos: float) -> str:
            return milhoes(centavos) if centavos else "R$ 0"
        f = servico.faixas(sel)
        self.barras.definir([Categoria(str(r.faixa), NOMES_FAIXA[str(r.faixa)],
                                       [float(r.principal_em_aberto_centavos), float(r.valor_esperado_centavos)],
                                       [curto(r.principal_em_aberto_centavos), curto(r.valor_esperado_centavos)])
                             for r in f.itertuples()])
        m2 = servico.manifesto()["m2"]
        self.conciliacao.setText(f"Totais do lote conciliados (soma por devedor = soma por crédito): "
                                 f"{'sim' if m2['concilia'] else 'NÃO'} ({numero(m2['creditos'])} créditos, "
                                 f"{reais(m2['principal_em_aberto_centavos'])}).")


def texto_protecao(manifesto: dict) -> str:
    """Atestado do IPTU Social em linguagem simples; o painel nunca recebe a lista de beneficiários."""
    atestado = (manifesto.get("protecao") or {}).get("iptu_social")
    if not atestado or not atestado.get("aplicada"):
        return ("• IPTU Social: este lote é de um pacote anterior à proteção (Sprint 4); o lote do pacote v2 retira "
                "os beneficiários do treino e da pontuação.")
    return (f"• IPTU Social (LC nº 285/2013, art. 20, II): {numero(atestado['imoveis_excluidos'])} imóveis de "
            f"beneficiários ficaram fora do treino e desta pontuação, e nenhum aparece no ranking. O painel recebe "
            f"só o atestado (cadastro conferido, SHA-256 {str(atestado['cadastro_sha256'])[:12]}…), não a lista.")


class TelaSobre(Tela):
    TITULO = "Sobre os modelos: o que eles sabem e o que não sabem"

    def __init__(self) -> None:
        super().__init__()
        self.blocos: dict[str, list] = {}
        modelos = linha(16)
        for tarefa, titulo in (("M1", "Inadimplência no vencimento (M1)"), ("M2", "Recuperabilidade em 365 dias (M2)")):
            cartao = Cartao("", 8)
            rotulos = [rotulo(titulo, "secao"), rotulo("", quebrar=True), rotulo("", quebrar=True),
                       rotulo("", quebrar=True), rotulo("", "nota", quebrar=True)]
            rotulos[0].setStyleSheet("color: #1351B4;")
            rotulos[3].setStyleSheet("font-weight: 600;")
            for r in rotulos:
                cartao.corpo.addWidget(r)
            cartao.corpo.addStretch(1)
            self.blocos[tarefa] = rotulos
            modelos.addWidget(cartao, 1)
        limites = Cartao("Limites, decisão humana e equidade", 6)
        for texto in ("• Dados sintéticos: os números demonstram o pipeline, não o comportamento dos contribuintes de "
                      "Palmas.",
                      "• Decisão humana: o score apoia o analista. A LGPD garante a revisão de decisões automatizadas "
                      "(art. 20), e por isso o painel mostra os critérios de pontuação.",
                      "• Equidade (Sprint 5): o M1 marca mais os setores de menor renda, e a fila por valor esperado "
                      "segue o valor da dívida; o Relatório de Impacto Algorítmico (docs/sprint5) mede os dois efeitos, "
                      "discute a origem e registra a mitigação.",
                      "• Análise extra: o XGBoost foi avaliado depois do protocolo e não superou a regressão logística; "
                      "o modelo escolhido continua o mesmo (documento E2)."):
            limites.corpo.addWidget(rotulo(texto, quebrar=True))
        self.protecao = rotulo("", quebrar=True)   # Sprint 5 (E3): atestado do IPTU Social lido do manifesto
        limites.corpo.addWidget(self.protecao)
        self.modelo = ModeloTabela([
            Coluna("Tarefa", "tarefa", str), Coluna("Modelo", "modelo", lambda m: NOMES_MODELO.get(str(m), str(m))),
            Coluna("Escolhido", "escolhido", lambda e: "sim" if bool(e) else "não"),
            Coluna("Acurácia", "acuracia", percentual, True), Coluna("Precisão", "precisao", percentual, True),  # type: ignore[arg-type]
            Coluna("Recall", "recall", percentual, True), Coluna("F1", "f1", decimal, True),  # type: ignore[arg-type]
            Coluna("ROC-AUC", "roc_auc", decimal, True), Coluna("Brier", "brier", lambda v: decimal(float(v), 4), True)])  # type: ignore[arg-type]
        self.metricas = tabela(self.modelo, "Métricas de todos os modelos no teste congelado")
        self.metricas.setMinimumHeight(220)
        self.corpo.addLayout(modelos)
        self.corpo.addWidget(limites)
        self.corpo.addWidget(rotulo("Métricas de todos os modelos no teste congelado", "secao"))
        self.corpo.addWidget(self.metricas, 1)

    def subtitulo(self, servico: Painel, estado: Estado) -> str:
        return ("Resultados no teste congelado, medido uma única vez, depois de todas as escolhas. A camada individual "
                "dos dados é sintética.")

    def atualizar(self, servico: Painel, estado: Estado, sel: Selecao) -> None:
        m = servico.manifesto()
        m1, m2, achado = servico.modelo_no_teste("M1"), servico.modelo_no_teste("M2"), servico.achado_m2()
        if m1:
            topo = servico.precisao_no_topo()
            self._preencher("M1", f"Pergunta: o IPTU do exercício {m['m1']['exercicio']} ficará sem pagamento até o vencimento?",
                            f"Modelo escolhido: {NOMES_MODELO.get(str(m1['modelo']), m1['modelo']).lower()}, a mais simples "
                            "entre as técnicas empatadas na validação.",
                            f"Em linguagem simples: de cada 100 créditos, o modelo acerta {round(100 * m1['acuracia'])}; "
                            f"entre os 10% de maior risco, {round(100 * topo)} de cada 100 de fato não pagaram.",
                            f"Acurácia {percentual(m1['acuracia'])} · Precisão {percentual(m1['precisao'])} · Recall "
                            f"{percentual(m1['recall'])} · F1 {decimal(m1['f1'])} · ROC-AUC {decimal(m1['roc_auc'])}")
        if m2:
            simples = ("Em linguagem simples: o modelo acerta a média (cerca de "
                       f"{percentual(m2['prevalencia'], 0)} recuperados), mas não sabe dizer quais dívidas serão pagas, "
                       "porque a simulação dá a mesma chance a todas.") if achado else \
                f"Em linguagem simples: o modelo ordena as dívidas pela chance de pagamento (ROC-AUC {decimal(m2['roc_auc'])})."
            self._preencher("M2", f"Pergunta: a dívida inscrita será paga integralmente em até {m['m2']['horizonte_dias']} dias?",
                            f"Modelo escolhido: {NOMES_MODELO.get(str(m2['modelo']), m2['modelo']).lower()}"
                            + ("; nenhuma técnica superou a média da carteira." if achado else "."),
                            simples, f"ROC-AUC {decimal(m2['roc_auc'])} (acaso = 0,500) · Brier {decimal(m2['brier'], 5)}")
        self.protecao.setText(texto_protecao(m))
        self.modelo.definir(servico.comparacao_no_teste())

    def _preencher(self, tarefa: str, *textos: str) -> None:
        for r, t in zip(self.blocos[tarefa][1:], textos):
            r.setText(t)
