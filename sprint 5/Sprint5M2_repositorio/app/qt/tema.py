"""Tema do painel Qt: tokens do Padrão Digital de Governo (gov.br DS 3.7.0), fonte e folha de estilo.

Os valores foram conferidos no pacote oficial @govbr-ds/core 3.7.0 (dist/core-tokens.css) em 09/11/2026 e são
os mesmos das variáveis do arquivo de desenho no Figma ("Tokens gov.br DS 3.7.0"). A fonte é a Raleway, a
alternativa à Rawline prevista no próprio padrão (font-family-base), embutida em app/qt/fontes sob a licença
SIL Open Font License 1.1. A cor do principal no gráfico da projeção (#C72487, cor de apoio 07 do padrão) foi
escolhida porque o par com a primária passa nas verificações de croma, separação para daltonismo e contraste.
"""
from __future__ import annotations

from pathlib import Path

CORES = {
    "primaria": "#1351B4", "primaria_escura": "#0C326F", "selecao_fundo": "#EDF5FF", "info_fundo": "#D4E5FF",
    "info": "#155BCB", "texto": "#333333", "texto_secundario": "#555555", "texto_invertido": "#FFFFFF",
    "fundo": "#FFFFFF", "fundo_alternativo": "#F8F8F8", "fundo_cinza": "#F0F0F0", "borda": "#CCCCCC",
    "divisor": "#E6E6E6", "foco": "#C2850C", "sucesso": "#168821", "sucesso_fundo": "#E3F5E1", "aviso": "#FFCD07",
    # contornos de controles: --border-color-alternative (gray-40), porque o --border-color padrão (gray-20,
    # #CCCCCC) tem 1,6:1 contra o branco, abaixo dos 3:1 da WCAG 2.2 (1.4.11) para limites de componentes
    "borda_campo": "#888888",
    # texto verde sobre o fundo verde do selo: green-cool-vivid-60, porque o #168821 ali fica em 4,0:1
    "sucesso_escuro": "#216E1F",
    "aviso_fundo": "#FFF5C2", "erro": "#E52207", "erro_fundo": "#FDE0DB", "mapa_claro": "#EFF3FF",
    "mapa_escuro": "#08306B", "mapa_suprimido": "#ADADAD", "grafico_principal": "#C72487",
}
FAMILIA = "Raleway"
FAMILIAS = (FAMILIA, "Segoe UI", "Arial")
PASTA_FONTES = Path(__file__).resolve().parent / "fontes"
# (cor do texto, cor do fundo) de cada combinação usada na interface; o teste exige contraste de pelo menos 4,5:1
PARES_DE_TEXTO = (("texto", "fundo"), ("texto_secundario", "fundo"), ("texto", "fundo_alternativo"),
                  ("texto_secundario", "fundo_alternativo"), ("texto", "aviso_fundo"), ("texto", "info_fundo"),
                  ("texto", "erro_fundo"), ("primaria", "fundo"), ("primaria", "selecao_fundo"),
                  ("texto_invertido", "primaria"), ("texto_invertido", "primaria_escura"), ("sucesso", "fundo"),
                  ("sucesso_escuro", "sucesso_fundo"), ("texto_secundario", "fundo_cinza"), ("texto", "fundo_cinza"))
# marcas gráficas (barras, contornos de controles, foco) precisam de 3:1 contra o fundo (WCAG 2.2, critério 1.4.11)
PARES_GRAFICOS = (("primaria", "fundo"), ("grafico_principal", "fundo"), ("foco", "fundo"), ("borda_campo", "fundo"))


def _canal(c: int) -> float:
    s = c / 255
    return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4


def luminancia(cor: str) -> float:
    """Luminância relativa da WCAG 2.x para uma cor #RRGGBB."""
    r, g, b = (int(cor[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * _canal(r) + 0.7152 * _canal(g) + 0.0722 * _canal(b)


def contraste(texto: str, fundo: str) -> float:
    """Razão de contraste da WCAG 2.x entre duas cores, de 1 a 21."""
    claro, escuro = sorted((luminancia(texto), luminancia(fundo)), reverse=True)
    return (claro + 0.05) / (escuro + 0.05)


_EM_USO: list[str] = []   # família registrada nesta execução (listar as fontes do sistema custaria segundos)


def carregar_fontes() -> str:
    """Registra a Raleway embutida (uma vez) e devolve a família em uso, ou a alternativa do sistema se falhar."""
    if not _EM_USO:
        from PySide6.QtGui import QFontDatabase
        registradas = [QFontDatabase.addApplicationFont(str(f)) for f in sorted(PASTA_FONTES.glob("*.ttf"))]
        _EM_USO.append(FAMILIA if any(i >= 0 for i in registradas) else FAMILIAS[1])
    return _EM_USO[0]


def folha_de_estilo(familia: str = FAMILIA) -> str:
    """Folha de estilo Qt com os tokens; os widgets escolhem a regra pela propriedade dinâmica (papel, tipo...)."""
    c = CORES
    return f"""
QMainWindow, QWidget#Raiz, QWidget#Area, QStackedWidget, QScrollArea, QScrollArea > QWidget > QWidget {{
    background: {c['fundo']}; }}
QWidget {{ font-family: "{familia}", "Segoe UI", Arial; font-size: 14px; color: {c['texto']}; }}
QToolTip {{ background: {c['primaria_escura']}; color: {c['texto_invertido']}; border: none; padding: 6px; }}
QFrame#Cabecalho {{ background: {c['fundo']}; border-bottom: 1px solid {c['divisor']}; }}
QFrame#Navegacao {{ background: {c['fundo_alternativo']}; border-right: 1px solid {c['divisor']}; }}
QLabel[papel="marca"] {{ font-size: 20px; font-weight: 700; color: {c['primaria']}; }}
QLabel[papel="titulo"] {{ font-size: 24px; font-weight: 700; }}
QLabel[papel="subtitulo"], QLabel[papel="detalhe"], QLabel[papel="nota"] {{ color: {c['texto_secundario']}; }}
QLabel[papel="subtitulo"] {{ font-size: 14px; }}
QLabel[papel="detalhe"], QLabel[papel="nota"] {{ font-size: 12px; }}
QLabel[papel="secao"] {{ font-size: 16px; font-weight: 700; }}
QLabel[papel="destaque"] {{ font-weight: 600; color: {c['primaria']}; }}
QLabel[papel="campo"], QLabel[papel="rotulo-cartao"] {{ font-size: 12px; font-weight: 600; }}
QLabel[papel="rotulo-cartao"] {{ color: {c['texto_secundario']}; }}
QLabel[papel="valor-cartao"] {{ font-size: 24px; font-weight: 700; }}
QLabel[papel="estado-ok"] {{ font-size: 12px; font-weight: 600; color: {c['sucesso']}; }}
QFrame[cartao="true"] {{ background: {c['fundo']}; border: 1px solid {c['divisor']}; border-radius: 8px; }}
QFrame[aviso="sintetico"] {{ background: {c['aviso_fundo']}; border: none; border-left: 4px solid {c['aviso']}; }}
QFrame[aviso="info"] {{ background: {c['info_fundo']}; border: none; border-left: 4px solid {c['info']}; }}
QFrame[aviso="erro"] {{ background: {c['erro_fundo']}; border: none; border-left: 4px solid {c['erro']}; }}
QFrame[aviso] QLabel {{ background: transparent; }}
QPushButton[tipo="primario"], QPushButton[tipo="secundario"] {{
    border-radius: 17px; padding: 7px 22px; font-weight: 600; min-height: 20px; }}
QPushButton[tipo="primario"] {{ background: {c['primaria']}; color: {c['texto_invertido']}; border: 2px solid {c['primaria']}; }}
QPushButton[tipo="primario"]:hover {{ background: {c['primaria_escura']}; border-color: {c['primaria_escura']}; }}
QPushButton[tipo="primario"]:disabled {{ background: {c['borda']}; border-color: {c['borda']}; color: {c['texto']}; }}
QPushButton[tipo="secundario"] {{ background: {c['fundo']}; color: {c['primaria']}; border: 1px solid {c['primaria']}; }}
QPushButton[tipo="secundario"]:hover {{ background: {c['selecao_fundo']}; }}
QPushButton[nav="true"] {{ text-align: left; padding: 12px 16px; border: none; border-left: 4px solid transparent;
    background: transparent; font-weight: 500; }}
QPushButton[nav="true"]:hover {{ background: {c['fundo_cinza']}; }}
QPushButton[nav="true"]:checked {{ background: {c['selecao_fundo']}; border-left: 4px solid {c['primaria']};
    color: {c['primaria']}; font-weight: 600; }}
QPushButton[segmento="true"] {{ border: 1px solid {c['borda_campo']}; background: {c['fundo']}; padding: 7px 16px;
    font-weight: 600; border-radius: 0px; }}
QPushButton[segmento="true"]:checked {{ background: {c['primaria']}; color: {c['texto_invertido']}; border-color: {c['primaria']}; }}
QToolButton[campo="true"], QComboBox {{ border: 1px solid {c['borda_campo']}; border-radius: 4px; padding: 7px 8px;
    background: {c['fundo']}; min-width: 150px; text-align: left; }}
QToolButton[campo="true"]::menu-indicator {{ subcontrol-position: right center; right: 8px; }}
QPushButton:focus, QToolButton:focus, QComboBox:focus, QLineEdit:focus, QListWidget:focus, QTableView:focus,
QGraphicsView:focus {{ border: 2px dashed {c['foco']}; }}
QLineEdit {{ border: 1px solid {c['borda_campo']}; border-radius: 4px; padding: 6px 8px; background: {c['fundo']}; }}
QListWidget {{ border: 1px solid {c['divisor']}; background: {c['fundo']}; }}
QTableView {{ border: 1px solid {c['divisor']}; border-radius: 8px; gridline-color: {c['divisor']};
    selection-background-color: {c['selecao_fundo']}; selection-color: {c['texto']}; background: {c['fundo']};
    alternate-background-color: {c['fundo_alternativo']}; }}
QHeaderView::section {{ background: {c['fundo_cinza']}; color: {c['texto_secundario']}; font-size: 12px;
    font-weight: 600; border: none; border-bottom: 1px solid {c['divisor']}; padding: 8px; }}
QLabel[selo="ALTA"], QLabel[selo="MEDIA"], QLabel[selo="BAIXA"] {{ border-radius: 10px; padding: 2px 10px;
    font-size: 12px; font-weight: 700; }}
QLabel[selo="ALTA"] {{ background: {c['sucesso_fundo']}; color: {c['sucesso_escuro']}; }}
QLabel[selo="MEDIA"] {{ background: {c['aviso_fundo']}; color: {c['texto']}; }}
QLabel[selo="BAIXA"] {{ background: {c['fundo_cinza']}; color: {c['texto_secundario']}; }}
QGraphicsView {{ border: 1px solid {c['divisor']}; border-radius: 8px; background: {c['fundo_alternativo']}; }}
"""


def aplicar(app: object) -> str:
    """Registra a fonte e aplica a folha de estilo à aplicação; devolve a família em uso."""
    from PySide6.QtGui import QFont
    from PySide6.QtWidgets import QApplication
    familia = carregar_fontes()
    if isinstance(app, QApplication):
        folha = folha_de_estilo(familia)
        if app.styleSheet() != folha:          # trocar a folha repole todas as janelas: só quando muda
            app.setFont(QFont(familia, 10))
            app.setStyleSheet(folha)
    return familia
