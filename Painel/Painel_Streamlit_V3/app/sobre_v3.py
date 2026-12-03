"""Explicação da v3 junto ao lote verificado, sem treino ou consulta externa."""
from __future__ import annotations

import pandas as pd
import streamlit as st


def _modelos(comparacao: pd.DataFrame) -> None:
    st.markdown("### Duas perguntas diferentes")
    colunas = st.columns(2)
    descricoes = {
        "M1": "Estima se o crédito ficará sem pagamento até o vencimento, com o histórico disponível no início do exercício.",
        "M2": "Estima se uma dívida já inscrita e aberta será paga integralmente nos próximos 365 dias.",
    }
    for coluna, (tarefa, descricao) in zip(colunas, descricoes.items()):
        with coluna:
            st.markdown(f"**{tarefa} — {'Inadimplência' if tarefa == 'M1' else 'Recuperabilidade'}**")
            st.write(descricao)
            linhas = comparacao.loc[(comparacao["conjunto"] == "teste")
                                    & (comparacao["tarefa"] == tarefa)
                                    & (comparacao["escolhido"] == True)]  # noqa: E712
            if len(linhas) == 1 and pd.notna(linhas.iloc[0]["roc_auc"]):
                st.metric(f"{tarefa}: ROC-AUC no teste sintético",
                          f"{float(linhas.iloc[0]['roc_auc']):.3f}".replace(".", ","))
            else:
                st.caption("Métrica do modelo escolhido indisponível neste lote.")
    st.caption("Métricas do lote carregado, independentes dos filtros laterais. ROC-AUC mede ordenação; "
               "não é percentual de acertos nem garantia de pagamento. M2 não é simplesmente 1 menos M1.")


def _evolucao() -> None:
    st.markdown("### Por que a regra mudou?")
    st.markdown(
        "**Experimento original (v1/v2).** O simulador atribuía a cada dívida inscrita a mesma chance "
        "anual de pagamento: 12%. Como os atributos não mudavam essa chance, o M2 quase não distinguia os casos. "
        "A equipe manteve a regra e publicou o resultado negativo para preservar o experimento depois de conhecer "
        "o resultado. A base também permitiu desenvolver o dashboard, mas essa não foi a justificativa para manter os 12%.\n\n"
        "**Nova hipótese (v3).** A regra de recuperação foi registrada antes do treino da v3, após o aprendizado "
        "com as versões anteriores. O modelo de *cura em mistura* separa duas questões: se a dívida será paga "
        "algum dia e quanto tempo os pagadores levam para pagar. A chance varia com valor relativo do imóvel, "
        "histórico de atrasos e desocupação simulada.\n\n"
        "Os pagamentos simulados mudaram entre as versões. Portanto, a diferença de desempenho não representa "
        "uma melhoria isolada do algoritmo sobre o mesmo teste, nem aumento comprovado de arrecadação real."
    )
    with st.expander("Entenda os percentuais: 12%, 4,06% e 30%"):
        st.markdown(
            "- **12%:** probabilidade anual por dívida inscrita na regra sintética original. "
            "Não é alíquota de IPTU ou juros.\n"
            "- **4,06%:** mediana histórica documentada no Anexo B da razão monetária entre recebimentos "
            "anuais de dívida ativa e estoque tributário no fim do ano anterior, na série disponível. "
            "Não mede a chance individual de pagar.\n"
            "- **30%:** premissa média da fração que pode pagar algum dia na mistura da v3. "
            "Não significa recuperação de 30% em um ano.\n\n"
            "Os três percentuais têm denominadores e horizontes diferentes. O nível agregado ajuda a "
            "calibrar o cenário; não valida os pagamentos individuais simulados."
        )


def _governanca(manifesto: dict) -> None:
    st.markdown("### Proteção social e responsabilidade humana")
    atestado = (manifesto.get("protecao") or {}).get("iptu_social") or {}
    if atestado.get("aplicada"):
        quantidade = f"{int(atestado['imoveis_excluidos']):,}".replace(",", ".")
        st.info(f"O lote carregado atesta a exclusão de {quantidade} imóveis protegidos. "
                "A exclusão das saídas de apoio não cancela a dívida nem concede um benefício tributário.")
    else:
        st.warning("Atestado de proteção social indisponível para esta explicação.")
    st.markdown(
        "A regra da demonstração considera a vigência do benefício: benefício ativo exclui os créditos do "
        "imóvel; benefício encerrado protege os exercícios abrangidos. A regra temporal depende de homologação "
        "institucional.\n\n"
        "Proteção social não elimina todos os riscos de discriminação. Atributos podem funcionar como proxies "
        "de renda, e médias territoriais não descrevem cada cidadão. É necessário acompanhar erros e seleção "
        "por grupo, permitir retificação e contestação e registrar a decisão humana.\n\n"
        "**Uso demonstrado:** estudo e demonstração acadêmica com registros individuais sintéticos. "
        "O sistema não autoriza cobrança ou sanção automática. O uso municipal depende de dados autorizados, "
        "validação com pagamentos reais e aprovação dos processos de atendimento e governança."
    )


def mostrar_v3(manifesto: dict, comparacao: pd.DataFrame) -> None:
    st.subheader("Entenda a v3")
    versao = manifesto.get("versao_modelo", "não informada")
    st.caption(f"Versão carregada: {versao} · lote {manifesto.get('lote', 'não informado')}")
    if versao != "sprint5-v3":
        st.info("O lote carregado não é o pacote sprint5-v3. Consulte a aba Evidências para interpretar "
                "essa versão; a explicação específica da v3 fica disponível ao carregar seu lote governado.")
        return
    st.write("A v3 combina previsões, proteção do IPTU Social e evidências para revisão humana. "
             "Os dados fiscais e territoriais agregados dão contexto; os créditos, imóveis e pagamentos "
             "individuais são sintéticos.")
    _modelos(comparacao)
    _evolucao()
    _governanca(manifesto)
    with st.expander("Como interpretar o painel e conferir as fontes"):
        st.markdown(
            "**Ranking:** score é uma estimativa; valor esperado combina principal e probabilidade. "
            "Uma fila por valor esperado pode se concentrar nas maiores dívidas.\n\n"
            "**Projeção:** soma expectativas da seleção e não mede o efeito causal de uma ação de cobrança.\n\n"
            "**Evidências:** apresenta teste, comparação dos modelos e métricas por subgrupo. "
            "Os filtros do painel não retreinam o modelo.\n\n"
            "**Fontes do pacote:** Model Card (seções 8 e 9), Anexo B do RIA, decisões ADR-ML-14 e "
            "ADR-ML-15 e protocolo `configs/recuperacao_v3.yaml`. A preservação dos 12% consta "
            "do ADR-ML-04 da etapa anterior."
        )
