# Diário de Bordo Consolidado — Sprints 2, 3 e 4 (Grupo 1 · BIINAR/UFT)

Registro consolidado das atividades do **Grupo 1** (`Guilherme Rocha`, `José Guilherme`, `Samuel Jacó` e `Kaio Douglas Santos`), alinhado às frentes oficiais declaradas em cada entrega e ao histórico Git verificável.

## Sprint 2 (15/09 a 02/10/2026)

| Data | Atividade | Integrante(s) | Evidência |
|---|---|---|---|
| 15/09 a 28/09 | Primeiras versões da Arquitetura de Dados (Parte 1: grafo, heap e hash com Big-O) | Todos os 4 integrantes | `docs/parte1/` e commits de 28/09 |
| 28/09 | Protótipo do grafo contribuinte–imóvel–processo em Python | Samuel Jacó (`@samueljaco591`) | commit `02efe82` |
| 28/09 | Heap da fila algorítmica de prioridade | José Guilherme (`@josegui04monici-arch`) | commit `a69f2d5` |
| 28/09 | Tabela hash com capacidade prima para indexar dívida ativa | Guilherme Rocha (`@Guilherme-RCM`) | commit `4a5d14e` |
| 29/09 | Plano de implementação da sprint e revisão de Requisitos/UML (v2.0) | Guilherme Rocha & José Guilherme | `docs/REQUISITOS_UML.md` |
| 29/09 | Esquema MySQL em 3FN (43 tabelas, 3 views), dados de referência e semente sintética | Guilherme Rocha & Samuel Jacó | `sql/schema.sql`, `sql/dados_referencia.sql`, `sql/seed_sintetico.sql` |
| 29/09 | Extração da amostra real (10 linhas) e carga idempotente com SHA-256 | José Guilherme & Samuel Jacó | `etl/amostra.py`, `etl/carregar_receita.py` |
| 29/09 a 30/09 | Consultas de validação SQL, integração segura HTTPS/TLS (E3) e relatório | Kaio Douglas Santos (`@kaiodouglassantos`) | `sql/validacao.sql`, `docs/validacao.md`, `docs/E3_integracao_segura.md` |
| 30/09 a 01/10 | Quality gates, testes Gherkin, cobertura, mutação e revisão de consonância | Guilherme Rocha & Kaio Douglas Santos | `scripts/quality_gate.py`, `docs/qualidade.md`, `docs/mutacao.md` |

## Sprint 3 e Módulo 5 (13/10 a 27/10/2026)

| Data | Atividade | Integrante(s) | Evidência |
|---|---|---|---|
| 13/10 a 19/10 | Mapa de fontes, política HTTP (`robots.txt` RFC 9309, ritmo >= 1s, TLS >= 1.2) e bruto assinado | Samuel Jacó (`@samueljaco591`) | `pipeline/coleta/`, `docs/sprint3/E1_coleta.md`, commit `d73bdcf` |
| 20/10 a 21/10 | Limpeza com 21 decisões, enriquecimento Censo 2022/GeoPalmas e atributos | José Guilherme (`@josegui04monici-arch`) | `pipeline/limpeza/`, `pipeline/enriquecimento/`, commits `f1f9564`, `aa8d8f9` |
| 21/10 | Simulação sintética calibrada, validações impeditivas e orquestrador `etl_sefin.py` | Guilherme Rocha & José Guilherme | `pipeline/simulacao/`, `pipeline/qualidade/`, `etl_sefin.py`, commit `42a3ad7` |
| 21/10 a 26/10 | Carga relacional, gates G11–G14, reprodutibilidade em clone limpo e painel interativo | Kaio Douglas Santos & Samuel Jacó | `pipeline/carga/`, `painel_interativo_sefin.html`, commits `0097593`, `5614a89` |
| 21/10 a 26/10 | EDA executiva, reconciliação SICONFI/NUCLEOGOV, guia Power BI e conferência de 75 DOIs | Guilherme Rocha & Kaio Douglas Santos | `docs/sprint3/EDA.md`, `docs/sprint3/power_bi.md`, `docs/sprint3/REFERENCIAS.md` |

## Sprint 4 (28/10 a 11/11/2026) — Síntese de Continuidade

| Data | Atividade | Integrante(s) | Evidência |
|---|---|---|---|
| 28/10 a 08/11 | Protocolo anti-vazamento em $t_0$ (`PROIBIDAS` + teste sentinela), seleção M1/M2 e base vetorial | José Guilherme & Guilherme Rocha | `sprint 4/pipeline/ml/`, `sprint 4/docs/sprint4/E1_metodologia.md`, `E2_modelos.md` |
| 08/11 a 11/11 | Publicação atômica de lote SHA-256 e interfaces MVP (Desktop Qt e Reserva Streamlit) | Kaio Douglas Santos & Samuel Jacó | `sprint 4/app/qt/`, `sprint 4/app/painel_sprint4.py`, `E4_mvp.md` |
