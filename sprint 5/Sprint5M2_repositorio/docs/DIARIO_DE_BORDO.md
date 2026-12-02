# Diário de bordo — Histórico Integrado (Sprints 2 e 3)

Registro consolidado das atividades do **Grupo 1** (`Guilherme Rocha`, `José Guilherme`, `Samuel Jacó` e `Kaio Douglas Santos`), com assistência declarada de agente de IA sob revisão humana e validação por *quality gates*.

## Sprint 2 (15/09 a 02/10/2026)

| Data | Atividade | Integrante(s) | Evidência |
|---|---|---|---|
| 15/09 a 28/09 | Reuniões de escopo, Documento de Arquitetura de Dados da Parte 1 e protótipos iniciais de grafo, heap e tabela hash | Todos (Grupo 1) | `docs/arquitetura_dados.md` |
| 29/09 | Modelagem ER em 3FN e revisão do documento de requisitos e UML (v2.0) | Samuel Jacó (`@samueljaco591`) | `docs/modelagem_er.md`, `docs/REQUISITOS_UML.md` |
| 29/09 | Esquema MySQL em 3FN (43 tabelas, 3 views), dados de referência e semente sintética | Guilherme Rocha (`@Guilherme-RCM`) | `sql/schema.sql`, `sql/dados_referencia.sql`, `sql/seed_sintetico.sql` |
| 29/09 | Extração da amostra real (10 linhas) e carga idempotente com SHA-256 | José Guilherme (`@josegui04monici-arch`) | `etl/amostra.py`, `etl/carregar_receita.py` |
| 29/09 a 30/09 | Implementação final de grafo, tabela hash (capacidade prima) e heap versionada com testes de propriedade | Samuel Jacó, José Guilherme e Guilherme Rocha | `src/estruturas/`, `tests/test_{grafo,heap,indice_hash}.py` |
| 30/09 | 18 consultas de validação, verificação HTTPS/TLS dos portais (E3) e protocolos de auditoria (Kurose & Ross) | Kaio Douglas Santos (`@kaiodouglassantos`) | `sql/validacao.sql`, `docs/validacao.md`, `docs/E3_integracao_segura.md`, `docs/PROTOCOLOS_SEGURANCA_AUDITORIA.md` |
| 30/09 a 01/10 | Quality gates (G1–G10), testes Gherkin, mutação, relatório do fluxo sistêmico e publicação inicial no GitHub Actions | Guilherme Rocha (`@Guilherme-RCM`) e Todos | `scripts/quality_gate.py`, `docs/COMO_O_SISTEMA_FUNCIONA.md`, `docs/qualidade.md` |
| 02/10 | Consolidação e entrega oficial da Sprint 2 no repositório da equipe | Todos (Grupo 1) | `SPRINT2.md` |

## Sprint 3 (13/10 a 27/10/2026)

| Data | Atividade | Integrante(s) | Evidência |
|---|---|---|---|
| 13/10 a 19/10 | Mapa de fontes públicas, regras de conduta de coleta (`robots.txt`, atraso, TLS) e protótipo de API | Todos (Grupo 1) | `docs/sprint3/E1_coleta.md` |
| 20/10 | Arquitetura *pipes and filters*, cliente HTTP seguro com manifesto SHA-256 encadeado e adaptadores das 7 fontes | Samuel Jacó (`@samueljaco591`) | `pipeline/coleta/`, `docs/sprint3/ADRs.md` |
| 20/10 a 21/10 | Limpeza com 21 decisões documentadas, enriquecimento com Censo 2022 e simulação da dívida de IPTU | José Guilherme (`@josegui04monici-arch`) | `pipeline/limpeza/`, `pipeline/enriquecimento/`, `pipeline/simulacao/` |
| 21/10 | Isolamento da proposta do leitor de identidades (HU-04) em `propostas/` | Guilherme Rocha (`@Guilherme-RCM`) | `propostas/leitor_identidades/` |
| 21/10 | 33 validações impeditivas, transformação em centavos inteiros, carga MySQL, `etl_sefin.py` e geração da EDA | Samuel Jacó e Guilherme Rocha | `pipeline/qualidade/`, `pipeline/carga/`, `pipeline/eda/`, `etl_sefin.py` |
| 21/10 | Correções de segurança (CSV injection e bomba de descompressão), gates G11–G14 e mutação dos filtros | Guilherme Rocha (`@Guilherme-RCM`) | `docs/qualidade.md`, `docs/mutacao.md` |
| 21/10 a 26/10 | Documentação completa da Sprint 3, guia DAX/Power BI, alternativa `--nucleogov-api` e conferência de `75/75` DOIs | Kaio Douglas Santos (`@kaiodouglassantos`) e Todos | `docs/sprint3/`, `SPRINT3.md`, `README.md` |
| 27/10 | Fechamento e publicação da entrega da Sprint 3 | Todos (Grupo 1) | `SPRINT3.md` |
