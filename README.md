# Sistema de Inteligência Tributária — Priorização da Dívida Ativa de Palmas-TO (Opção D)

**Universidade Federal do Tocantins (UFT — Palmas) · Bacharelado Interdisciplinar em Inteligência Artificial (BIINAR) · Eixo II (2026/2)**  
**Coordenação:** Prof. Dr. David Nadler Prata e docentes dos módulos âncora do Eixo II  
**Equipe Oficial (Grupo 1 — 4 integrantes):**
- **Guilherme Rocha** (`@Guilherme-RCM`) — Governança Algorítmica, LGPD/RIA e Porta Fail-Safe do IPTU Social
- **José Guilherme** (`@josegui04monici-arch`) — Modelagem Anti-Vazamento Temporal ($t_0$), Seleção Estatística e SHAP
- **Samuel Jacó** (`@samueljaco591`) — Arquitetura Relacional MySQL 8.4 (3FN), Coleta Ética (RFC 9309) e Pipeline ETL
- **Kaio Douglas Santos** (`@kaiodouglassantos`) — Interfaces MVP (Qt Desktop e Streamlit Web), Acessibilidade WCAG 2.2 e QA

> [!IMPORTANT]
> **Natureza Acadêmica e Declaração de Dados Sintéticos:** As séries fiscais agregadas (SICONFI, Portal da Transparência/NUCLEOGOV, IPCA/BCB) e as malhas territoriais (733 setores do Censo IBGE 2022 e quadras do GeoPalmas) são oficiais e públicas. Todos os registros individuais de imóveis, créditos e elegibilidade ao IPTU Social são **100% sintéticos** (`origem_dado = 'SINTETICO'`), em respeito ao sigilo fiscal (CTN, art. 198) e à LGPD (Lei nº 13.709/2018). Contatos pessoais dos alunos são mantidos apenas junto à coordenação (LGPD, art. 6º, III).

---

## Vitrine Rápida para a Banca Avaliadora (1 Clique)

- **[Índice Executivo Consolidado da Defesa (`docs/README.md`)](docs/README.md)** · **[Dossiê de Defesa contra Banca Crítica (`DOSSIE_DEFESA_BANCA_CRITICA_04DEZ.md`)](docs/defesa/DOSSIE_DEFESA_BANCA_CRITICA_04DEZ.md)**
- **Ensaio Ponta a Ponta Offline (`< 10 s`):** `python scripts/ensaio_defesa_ponta_a_ponta.py` → [`RELATORIO_PRONTIDAO_BANCA.json`](docs/defesa/RELATORIO_PRONTIDAO_BANCA.json)
- **Componente A — MVP Técnico Executável (Interseção Zero A01 + Autossuficiente A02):** [`sprint 5/E4/mvp/`](sprint%205/E4/mvp/README.md)
  - Desktop Qt: `cd "sprint 5/E4/mvp" && python -m app.qt`
  - Reserva Web Streamlit: `cd "sprint 5/E4/mvp" && streamlit run app/painel_sprint4.py`
- **Componente B — Model Card Consolidado:** [`MODEL_CARD.md`](sprint%205/E4/docs/MODEL_CARD.md) · [`PDF`](sprint%205/E4/docs/MODEL_CARD_CONSOLIDADO_E4.pdf)
- **Componente C — Relatório de Impacto Algorítmico (RIA) + Proteção IPTU Social:** [`RELATORIO_IMPACTO_ALGORITMICO.md`](sprint%205/E4/docs/RELATORIO_IMPACTO_ALGORITMICO.md) · [`PDF`](sprint%205/E4/docs/RELATORIO_IMPACTO_ALGORITMICO.pdf) · [`PROTECAO_IPTU_SOCIAL_E3.md`](sprint%205/E4/docs/PROTECAO_IPTU_SOCIAL_E3.md)
- **Transição Institucional para Homologação na Sefin:** [`Pedido_Sefin/PEDIDO_DADOS_SEFIN.md`](Pedido_Sefin/PEDIDO_DADOS_SEFIN.md)

---

## Organização do Repositório: Onde Terminam os Enunciados e Começa o Código Autoral

| Diretório | Papel no Repositório | Equivalência na Rubrica Oficial |
|---|---|---|
| [`Atividade Final engenharia de software/`](Atividade%20Final%20engenharia%20de%20software/Documentos/README.md) | Histórias de usuário (QUS), modelagem UML governada, ADR de monólito modular e refatoração Radon | Módulo 2 (Semanas 1 e 2 + Atividade Final — 22 e 29/08) |
| [`docs/sprint0/`](docs/sprint0/README.md) | Formalização, reconciliação da série IPTU/ISS com IPCA e matriz de variáveis candidatas ($t_0$) | Sprint 0 (18/08/2026) |
| [`sprint 2/`](sprint%202/README.md) | Árvore canônica testada (`200+` casos): Grafo, Max-Heap, Hash, MySQL 8.4 em 3FN (43 tabelas), migração segura (`A06`) e leitura única SHA-256 (`A13`) | Sprint 1 da Rubrica (30/09/2026) |
| [`sprint 3/`](sprint%203/README.md) | Árvore canônica ETL/EDA (`130+` casos): coleta RFC 9309 (`A07`), pisos `V01`, estoque SICONFI reconciliado, BI em centavos (`A11`) e painel HTML WCAG 2.2 (`A10`) | Módulo 5 Semanas 1–2 + Sprint 2 da Rubrica (19 a 27/10/2026) |
| [`sprint 4/`](sprint%204/README.md) | Árvore canônica ML (`70+` casos + 13 contratos `import-linter`): protocolo anti-vazamento $t_0$, avaliação M1/M2, loader verificado (`A08`) e isolamento sintético (`A14`) | Sprint 3 da Rubrica (11/11/2026) |
| [`sprint 5/`](sprint%205/E4/README.md) | Portfólio consolidado `E1–E4` (`15/15` controles): lote governado com **0 protegidos expostos (`A01`)**, MVP autônomo (`A02`), atestado fiel (`A03`) e SHAP dinâmico (`A09`) | Sprint 4 da Rubrica (25/11) + Fase Final (04/12/2026) |
| [`dados/`](dados/INVENTARIO_FONTES_EXTERNAS.md) · `entregas/` · `docs/*.docx` | Enunciados originais da disciplina e insumos públicos agregados higienizados (sem `servidores.csv` nominal — `A04` — e sem CSVs `0-byte` — `A12`) | Material de referência e governança de fontes |

---

## Licenciamento e Integração Contínua

- **Integração Contínua Ativa (`A05`):** [`.github/workflows/qualidade.yml`](.github/workflows/qualidade.yml) executa automaticamente os testes das 5 entregas e os 15 controles de governança em cada `push` e `pull_request`.
- **Direitos e Licenças (`A15`):** Código autoral sob [`MIT License`](LICENSE); mapa completo de ativos e fontes em [`NOTICE.md`](NOTICE.md).
