"""MVP da Sprint 4 (E4): ranking de recuperabilidade, mapa por setor e projeção de arrecadação.

Execução: streamlit run app/painel_sprint4.py
O painel só lê o lote ativo publicado por `python treinar_sprint4.py` (reports/sprint4/lote), depois
de conferir o manifesto, o hash de cada arquivo e, contra o pacote aprovado (models/sprint4/v1), a
versão e o SHA-256 dos modelos que geraram o lote; não treina modelo nem reajusta transformador
durante a interação. Faixas, horizonte e mínimo de suporte vêm do manifesto do lote. As pastas podem
ser trocadas pelas variáveis PI2_LOTE_SPRINT4 e PI2_MODELOS_SPRINT4 (usadas nos testes).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd
import pydeck as pdk
import streamlit as st

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from app.equidade_fila import alcance_territorial
from app.sobre_v3 import mostrar_v3
from pipeline.ml.painel import (METRICAS_MAPA, ORDENS, ErroLote, Filtro, Lote, Selecao,  # noqa: E402
                                achado_m2, assinatura_lote, carregar_lote, centro, cores, legenda_faixas,
                                mapa_setores, milhoes, por_faixa, projecao, ranking, reais, selecionar)

# Sprint 5, alternativa 3: o padrão é o pacote v3 (IPTU Social protegido; M2 sob a regra de cura em mistura); o v1 continua acessível pelas mesmas variáveis
PASTA_LOTE = Path(os.environ.get("PI2_LOTE_SPRINT4", RAIZ / "reports" / "sprint5" / "lote"))
PASTA_MODELOS = Path(os.environ.get("PI2_MODELOS_SPRINT4", RAIZ / "models" / "sprint5" / "v3"))

st.set_page_config(page_title="Inteligência Tributária — Palmas (Pacote v3)", layout="wide")


@st.cache_data(show_spinner="Conferindo o lote publicado…")
def carregar(pasta: str, pacote: str, assinatura: str) -> Lote:
    """O cache depende do ponteiro do lote e dos hashes do pacote: lote ou pacote novo nunca reaproveita o antigo."""
    caminho_lote = Path(pasta)
    lote_s4 = (RAIZ / "reports" / "sprint4" / "lote").resolve()
    lote_resolvido = (caminho_lote if caminho_lote.is_absolute() else RAIZ / caminho_lote).resolve()
    if lote_resolvido == lote_s4 and os.environ.get("PI2_PERMITIR_LOTE_HISTORICO_S4") != "1":
        raise ErroLote(
            "[Gate A01] O lote histórico reports/sprint4/lote é anterior à proteção do IPTU Social (E3) e está "
            "bloqueado para exibição operacional. Use o lote governado padrão (reports/sprint5/lote)."
        )
    return carregar_lote(caminho_lote, Path(pacote))


def assinatura() -> str:
    """Muda com o lote ou o pacote; protegida contra a troca do ponteiro entre a verificação e o hash (R03)."""
    return assinatura_lote(PASTA_LOTE, PASTA_MODELOS)


def cabecalho(lote: Lote) -> None:
    m = lote.manifesto
    st.title("Inteligência Tributária de Palmas — priorização da dívida ativa")
    st.warning(f"**Dados individuais sintéticos.** Base em {m['data_corte'][8:10]}/{m['data_corte'][5:7]}/"
               f"{m['data_corte'][:4]}. Créditos e imóveis são simulados sobre setores reais do IBGE: os números "
               "demonstram que o pipeline funciona, não a eficácia da cobrança em Palmas.")
    atestado = (m.get("protecao") or {}).get("iptu_social")
    if isinstance(atestado, dict) and atestado.get("aplicada"):
        excl = f"{int(atestado['imoveis_excluidos']):,}".replace(",", ".")
        cred_excl = f"{int(atestado['creditos_excluidos']):,}".replace(",", ".")
        sem_sensivel = "não" if not atestado.get("categoria_lida") else "sim"
        st.success(
            f"**Proteção do IPTU Social ativa e conciliada (LC Palmas nº 285/2013, art. 20, II):** "
            f"**{excl} imóveis protegidos** ({cred_excl} créditos) excluídos antes do treino e da pontuação · "
            f"categoria sensível lida: **{sem_sensivel}** · **0 imóveis protegidos expostos** neste lote."
        )
    st.caption(f"Modelo {m['versao_modelo']} (treino {m['execucao_treino']}) · dados {m['versao_dados']} · "
               f"lote {m['lote']} · fotografia M2 {m['m2']['fotografia']}, horizonte {m['m2']['horizonte_dias']} dias · "
               f"{m['hipotese_devedor']}")


def filtros(lote: Lote) -> tuple[Filtro, str, int]:
    nomes = legenda_faixas(lote.manifesto["politica"])
    st.sidebar.header("Filtros")
    regioes = st.sidebar.multiselect("Região (GeoPalmas)", sorted(lote.devedores["regiao"].dropna().unique()),
                                     placeholder="Todas as regiões")
    faixas = st.sidebar.multiselect("Faixa de recuperabilidade do devedor", list(nomes),
                                    format_func=lambda f: nomes[f], placeholder="Todas as faixas")
    setores = st.sidebar.multiselect("Setor censitário", sorted(lote.devedores["cd_setor"].dropna().unique()),
                                     placeholder="Todos os setores")
    st.sidebar.caption("Os filtros selecionam devedores sintéticos, e a faixa é a do score do devedor; ranking, "
                       "projeção, exportação e o valor esperado do mapa usam os mesmos devedores.")
    ordem = st.sidebar.radio("Ordenar o ranking por", list(ORDENS), format_func=lambda o: ORDENS[o][1])
    k = st.sidebar.slider("Quantos devedores mostrar (top-k)", 10, 500, 50, step=10)
    return Filtro(tuple(regioes), tuple(setores), tuple(faixas)), str(ordem), int(k)


def aviso_m2(lote: Lote) -> None:
    achado = achado_m2(lote)
    if achado:
        st.info("**Achado do M2:** na simulação, a chance anual de pagar uma dívida inscrita é constante (12%), e "
                f"o modelo escolhido ({achado['modelo']}) não supera o preditor "
                f"constante (ROC-AUC no teste {achado['roc_auc']:.3f}). O score quase não varia entre "
                "devedores; a ordenação por valor esperado é a alternativa informativa, e as duas ficam separadas.")


def aba_ranking(lote: Lote, sel: Selecao, ordem: str, k: int) -> None:
    st.subheader(f"Ranking por {ORDENS[ordem][1].lower()}")
    aviso_m2(lote)
    tabela = ranking(sel.devedores, ordem, k)
    st.caption(f"{len(sel.devedores)} devedores sintéticos no filtro; mostrando {len(tabela)}. Score = fração "
               f"esperada do principal recuperada em {lote.manifesto['m2']['horizonte_dias']} dias (média dos créditos "
               "ponderada pelo principal); a faixa do devedor é calculada sobre esse score.")
    st.dataframe(pd.DataFrame({
        "posição": tabela["posicao"], "devedor sintético": tabela["id_imovel"], "setor": tabela["cd_setor"],
        "região": tabela["regiao"], "créditos": tabela["creditos"],
        "principal em aberto": tabela["principal_em_aberto_centavos"].map(reais),
        "score": tabela["score_devedor"].round(4), "faixa": tabela["faixa"],
        "valor esperado": tabela["valor_esperado_centavos"].map(reais)}), hide_index=True, width="stretch")


def aba_mapa(lote: Lote, sel: Selecao, filtro: Filtro) -> None:
    metrica = st.radio("Medida do mapa", list(METRICAS_MAPA), format_func=lambda m: METRICAS_MAPA[m],
                       horizontal=True)
    k_minimo = int(lote.manifesto["politica"]["k_minimo_imoveis"])
    tabela = mapa_setores(sel.risco, sel.creditos, k_minimo)
    valores = dict(zip(tabela["cd_setor"], tabela[metrica]))
    cor = dict(zip(tabela["cd_setor"], cores(tabela[metrica])))
    feicoes = [{**f, "properties": {"cd_setor": f["properties"]["cd_setor"],
                                    "valor": _rotulo(metrica, valores.get(f["properties"]["cd_setor"])),
                                    "cor": cor.get(f["properties"]["cd_setor"], [200, 200, 200, 120])}}
               for f in lote.geojson["features"] if f["properties"]["cd_setor"] in valores]
    camada = pdk.Layer("GeoJsonLayer", {"type": "FeatureCollection", "features": feicoes}, pickable=True,
                       stroked=True, filled=True, get_fill_color="properties.cor", get_line_color=[90, 90, 90],
                       line_width_min_pixels=0.4)
    latitude, longitude = centro(lote.geojson)
    vista = pdk.ViewState(latitude=latitude, longitude=longitude, zoom=10.2)
    st.pydeck_chart(pdk.Deck(layers=[camada], initial_view_state=vista, map_style=None,
                             tooltip={"text": "Setor {cd_setor}\n{valor}"}))  # type: ignore[arg-type]
    m1 = lote.manifesto["m1"]
    st.caption(f"{METRICAS_MAPA[metrica]}. Inadimplência observada e risco previsto referem-se ao exercício "
               f"{m1['exercicio']} (atributos de {m1['t0']}); risco previsto não é dívida inscrita. Cada medida é "
               f"suprimida (cinza) no setor com menos de {k_minimo} na própria população: imóveis do exercício, no M1, "
               f"e devedores sintéticos selecionados, no M2. A cor vai do claro ({_rotulo(metrica, tabela[metrica].min())}) "
               f"ao escuro ({_rotulo(metrica, tabela[metrica].max())}). O setor é unidade de área, não de cobrança.")
    if filtro.faixas:
        st.caption("O filtro de faixa restringe só as medidas do M2; as do M1 usam região e setor.")
    st.markdown("**Os 20 setores com o maior valor da medida escolhida**")
    st.dataframe(_tabela_setores(tabela.sort_values(metrica, ascending=False).head(20)), hide_index=True,
                 width="stretch")


def _tabela_setores(t: pd.DataFrame) -> pd.DataFrame:
    def pct(s: pd.Series) -> pd.Series:
        return s.map(lambda v: "suprimido" if pd.isna(v) else f"{100 * v:.1f}%".replace(".", ","))

    def rs(s: pd.Series) -> pd.Series:
        return s.map(lambda v: "suprimido" if pd.isna(v) else reais(v))
    return pd.DataFrame({"setor": t["cd_setor"], "imóveis (M1)": t["imoveis_m1"],
                         "inadimplência observada": pct(t["taxa_observada"]),
                         "risco previsto (M1)": pct(t["risco_previsto"]), "devedores (M2)": t["devedores_m2"],
                         "créditos na carteira (M2)": t["creditos_m2"],
                         "principal em aberto": rs(t["principal_em_aberto_centavos"]),
                         "valor esperado (M2)": rs(t["valor_esperado_centavos"])})


def _rotulo(metrica: str, valor: float | None) -> str:
    if valor is None or pd.isna(valor):
        return "suprimido ou sem dado"
    return reais(valor) if metrica.endswith("centavos") else f"{100 * valor:.1f}%".replace(".", ",")


def aba_projecao(lote: Lote, sel: Selecao) -> None:
    p = projecao(sel.creditos)
    m2 = lote.manifesto["m2"]
    nomes = legenda_faixas(lote.manifesto["politica"])
    st.subheader(f"Projeção de arrecadação potencial em {m2['horizonte_dias']} dias")
    colunas = st.columns(4)
    colunas[0].metric("Créditos elegíveis", f"{p['creditos']:,}".replace(",", "."))
    colunas[1].metric("Devedores sintéticos", f"{p['devedores']:,}".replace(",", "."))
    colunas[2].metric("Principal em aberto", milhoes(p["principal_em_aberto_centavos"]))
    colunas[3].metric(f"Valor esperado em {m2['horizonte_dias']} dias", milhoes(p["valor_esperado_centavos"]),
                      f"{100 * p['fracao_esperada']:.1f}% do principal".replace(".", ","), delta_color="off")
    st.markdown(f"A projeção soma principal × probabilidade de todos os créditos dos devedores selecionados, inscritos "
                f"e abertos em {m2['fotografia']}; não inclui juros futuros nem parcelamentos e **não é aumento causal "
                "de arrecadação**: o modelo estima a chance de pagamento, não o efeito de uma ação de cobrança. "
                f"No filtro: principal {reais(p['principal_em_aberto_centavos'])} e valor esperado "
                f"{reais(p['valor_esperado_centavos'])}. Totais do lote completo conciliados (soma por devedor = soma "
                f"por crédito): {'sim' if m2['concilia'] else 'NÃO'} ({m2['creditos']} créditos, "
                f"{reais(m2['principal_em_aberto_centavos'])}).")
    faixas = por_faixa(sel.devedores)
    st.dataframe(pd.DataFrame({"faixa do devedor": faixas["faixa"].map(nomes), "devedores": faixas["devedores"],
                               "créditos": faixas["creditos"],
                               "principal em aberto": faixas["principal_em_aberto_centavos"].map(reais),
                               "valor esperado": faixas["valor_esperado_centavos"].map(reais)}),
                 hide_index=True, width="stretch")
    st.caption(alcance_territorial(lote.devedores))
    st.caption("Taxas de erro da fila projetada: não estimáveis até observar os pagamentos.")
    alcance = f"{len(sel.devedores):,} imóveis e {len(sel.creditos):,} créditos".replace(",", ".")
    st.download_button(f"Baixar seleção: {alcance} (CSV)",
                       sel.creditos.to_csv(index=False, sep=";").encode("utf-8-sig"), "creditos_filtrados.csv",
                       "text/csv")


ROTULOS = {"tarefa": "tarefa", "modelo": "modelo", "escolhido": "escolhido", "n": "n", "prevalencia": "prevalência",
           "acuracia": "acurácia", "precisao": "precisão", "recall": "recall", "f1": "F1", "vn": "VN", "fp": "FP",
           "fn": "FN", "vp": "VP", "average_precision": "AP", "roc_auc": "ROC-AUC", "brier": "Brier",
           "ganho_brier_sobre_constante": "ganho de Brier", "validacao": "na validação", "erro_padrao": "erro-padrão",
           "ic95_inf": "IC95% inf.", "ic95_sup": "IC95% sup.", "melhores_parametros": "hiperparâmetros",
           "dentro_de_um_erro_padrao": "a 1 erro-padrão", "metrica": "métrica", "grupo": "grupo", "valor": "valor",
           "imoveis": "imóveis", "suporte_baixo": "suporte baixo", "media_prevista": "média prevista",
           "taxa_prevista_positiva": "previstos positivos", "taxa_falso_positivo": "TFP", "taxa_falso_negativo": "TFN"}


def _rotular(df: pd.DataFrame, colunas: list[str], casas: int) -> pd.DataFrame:
    return df[colunas].round(casas).rename(columns=ROTULOS)


def aba_evidencias(lote: Lote) -> None:
    st.subheader("Evidências do modelo (teste congelado)")
    teste = lote.comparacao.loc[lote.comparacao["conjunto"] == "teste"]
    st.dataframe(_rotular(teste, ["tarefa", "modelo", "escolhido", "n", "prevalencia", "acuracia", "precisao", "recall",
                                  "f1", "vn", "fp", "fn", "vp", "average_precision", "roc_auc", "brier",
                                  "ganho_brier_sobre_constante"], 4), hide_index=True, width="stretch")
    st.markdown("**Seleção na validação** (regra de um erro-padrão; o Dummy é só referência):")
    st.dataframe(_rotular(lote.selecao, ["tarefa", "modelo", "metrica", "validacao", "erro_padrao", "ic95_inf",
                                         "ic95_sup", "dentro_de_um_erro_padrao", "escolhido", "melhores_parametros"], 5),
                 hide_index=True, width="stretch")
    st.markdown("**Métricas por subgrupo no teste** (preparação da Sprint 5; disparidade é sinal para investigar, "
                "não certificado de injustiça):")
    st.dataframe(_rotular(lote.subgrupos, ["tarefa", "grupo", "valor", "n", "suporte_baixo", "prevalencia",
                                           "media_prevista", "taxa_prevista_positiva", "precisao", "recall",
                                           "taxa_falso_positivo", "taxa_falso_negativo", "roc_auc"], 4),
                 hide_index=True, width="stretch")
    st.markdown("- **M1**: crédito sem pagamento até o vencimento, decidido em 1º/01 do exercício.\n"
                f"- **M2**: pagamento integral em até {lote.manifesto['m2']['horizonte_dias']} dias de um crédito "
                "inscrito e aberto na fotografia.\n"
                "- Exclusões da carteira na fotografia: " + ", ".join(
                    f"{k.replace('_', ' ')}: {v}" for k, v in lote.manifesto["m2"]["exclusoes"].items()))


def principal() -> None:
    try:
        lote = carregar(str(PASTA_LOTE), str(PASTA_MODELOS), assinatura())
    except ErroLote as erro:
        st.title("Inteligência Tributária de Palmas — Sprint 4")
        st.error(f"Painel indisponível: {erro}")
        st.stop()
        return
    cabecalho(lote)
    filtro, ordem, k = filtros(lote)
    sel = selecionar(lote, filtro)
    abas = st.tabs(["Ranking", "Mapa por setor", "Projeção", "Evidências", "Entenda a v3"])
    with abas[0]:
        aba_ranking(lote, sel, ordem, k)
    with abas[1]:
        aba_mapa(lote, sel, filtro)
    with abas[2]:
        aba_projecao(lote, sel)
    with abas[3]:
        aba_evidencias(lote)
    with abas[4]:
        mostrar_v3(lote.manifesto, lote.comparacao)


principal()
