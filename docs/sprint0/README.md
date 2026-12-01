# Sprint 0 (18/08/2026) — Formalização, Análise Quantitativa IPTU/ISS e Variáveis Candidatas

Este documento consolida no índice do repositório os quatro entregáveis da **Sprint 0 (`PI_Sprint0_Entrega18ago2026.docx`)**, garantindo rastreabilidade direta até as camadas de ETL, modelagem temporal e governança das Sprints subsequentes.

## E1 — Formalização da Equipe e Papéis (Sem Exposição de Dados Pessoais)

O **Grupo 1** atua formalmente com **4 integrantes confirmados** junto à coordenação do Eixo II (dados de contato pessoal restritos ao registro docente, conforme LGPD, art. 6º, III):

| Integrante | Conta GitHub | Papel Principal no Projeto |
|---|---|---|
| Guilherme Rocha | `@Guilherme-RCM` | Product Owner, Governança Algorítmica, LGPD/RIA e Proteção IPTU Social |
| José Guilherme | `@josegui04monici-arch` | Tech Lead de ML, Protocolo Temporal $t_0$, Validação Estatística e SHAP |
| Samuel Jacó | `@samueljaco591` | Engenharia de Dados, Banco MySQL 8.4 (3FN), Coleta RFC 9309 e ETL |
| Kaio Douglas Santos | `@kaiodouglassantos` | Interfaces Gráficas (Qt e Streamlit), Acessibilidade WCAG 2.2 e QA |

## E2 — Protocolo da Série Histórica IPTU/ISS e Reconciliação Contábil

- **Fontes oficiais consultadas:** STN/SICONFI (DCA/RREO anuais e bimestrais) e Portal da Transparência de Palmas / extração local NUCLEOGOV (corte assinado em `21/10/2026`).
- **Unidade e deflação:** Cálculos primários processados em **centavos inteiros (`int64`)** para eliminar erros de representação binária IEEE 754 (Goldberg, 1991, DOI: `10.1145/103162.103163`), deflacionados pelo **IPCA mensal IBGE/BCB (SGS Série 433)**.
- **Regra de não-duplicidade:** É estritamente vedado somar `dados/receita_palmas.csv` (`3.542` linhas consolidadas anuais) com `dados/receita_acessoinformacao.csv` (`176.993` linhas analíticas), pois possuem granularidades distintas. Meses sem linha no extrato analítico são verificados contra o RREO bimestral antes de receber zero contábil.
- **Panorama fiscal verificado de Palmas-TO:**
  - Estoque de dívida ativa tributária: `R$ 1,06 bilhão` (início de 2024), `R$ 919,6 milhões` (início de 2025) e `R$ 1,88 bilhão` registrado no balanço de encerramento de 2025 (salto sob apuração contábil entre inscrição em massa, reclassificação ou ajuste de provisão de perdas).
  - Taxa anual mediana de recuperação (2016–2025): **`4,06%`** (`1,9%` em 2024 e `2,5%` em 2025) frente ao prazo prescricional de 5 anos (CTN, art. 174).
  - Autonomia fiscal local (adaptação municipal inspirada na Meta ODS 17.1: `Receita Tributária Própria / Receita Corrente`): **`24,4%` a `29,1%`** (2019–2025).

## E3 — Matriz de Variáveis Candidatas e Corte Temporal ($t_0$)

Fundamentada na literatura empírica sobre inadimplência imobiliária (Gering, Pinto & Vieira, 2021, DOI: `10.21527/2237-6453.2021.55.10665`; Alm et al., 2014, DOI: `10.1177/152397211401400302`) e nos princípios FAIR (Wilkinson et al., 2016, DOI: `10.1038/sdata.2016.18`):

| Variável / Grupo | Granularidade | Disponível em $t \le t_0$? | Origem / Natureza | Papel Autorizado |
|---|---|---|---|---|
| Histórico de atrasos e exercícios anteriores | Imóvel / Crédito | Sim | Sintética calibrada (CTN art. 198) | Preditora autorizada (M1/M2) |
| `valor_relativo_anterior` | Imóvel / Exercício | Sim | Sintética calibrada | Preditora monitorada por risco de proxy de renda (`AUC = 0,969`) |
| `debitos_abertos_t0` | Imóvel | Sim | Sintética calibrada | Preditora autorizada em $t_0$ |
| Principal corrente pós-calibração e pagamentos pós-$t_0$ | Crédito | **Não** ($t > t_0$) | Derivada / futura | **Bloqueada em `PROIBIDAS`** (prevenção de *data leakage*) |
| Renda, saneamento, informalidade e desocupação (Censo 2022) | Setor (733) / Área Pond. (22) | Sim | **Oficial Real (IBGE)** | **Vedada como preditora individual**; exclusiva para auditoria de equidade (RIA/ODS) |
| Par `parcelamento + rompimento` até $t_0$ e `proprietario_residente` | Crédito / Imóvel | Sim (em cadastro real) | **Pedido formal à Sefin** | Prioridade máxima de enriquecimento em homologação *in loco* |

## E4 — Rastreabilidade ao Diário de Bordo

As decisões iniciais de escopo (Opção D — priorização preventiva e auditável da cobrança da dívida ativa sem automação punitiva) conectam-se diretamente aos diários de bordo consolidados em [`sprint 2/Organização e relatório (E4)/DIARIO_DE_BORDO.md`](../../sprint%202/Organiza%C3%A7%C3%A3o%20e%20relat%C3%B3rio%20(E4)/DIARIO_DE_BORDO.md) e [`sprint 5/E4/docs/DIARIO_DE_BORDO.md`](../../sprint%205/E4/docs/DIARIO_DE_BORDO.md).
