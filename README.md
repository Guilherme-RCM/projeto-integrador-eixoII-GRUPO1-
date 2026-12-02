# Sistema de Inteligência Tributária — Priorização da Dívida Ativa de Palmas-TO (Opção D)

**Universidade Federal do Tocantins (UFT — Palmas) · Bacharelado Interdisciplinar em Inteligência Artificial (BIINAR) · Eixo II (2026/2)**  
**Coordenação:** Prof. Dr. David Nadler Prata e docentes dos módulos âncora do Eixo II  
**Versão Canônica da Defesa:** Pacote `sprint5-v3` (Cura em Mistura + Vacância Censitária · Lote Governado `20261124T124459-a74fce`)  
**Equipe Oficial (Grupo 1 — 4 integrantes):**
- **Guilherme Rocha** (`@Guilherme-RCM`) — Governança Algorítmica, LGPD/RIA e Porta Fail-Safe do IPTU Social
- **José Guilherme** (`@josegui04monici-arch`) — Modelagem Anti-Vazamento ($t_0$), Cura em Mistura (`v3`) e SHAP Linear Exato
- **Samuel Jacó** (`@samueljaco591`) — Arquitetura Relacional MySQL 8.4 (3FN), Coleta Ética (RFC 9309) e Anexos Macrofiscais B/C
- **Kaio Douglas Santos** (`@kaiodouglassantos`) — Interface Principal MVP em **Streamlit** (e Contingência Desktop Qt), Acessibilidade WCAG 2.2 e QA

> [!IMPORTANT]
> **Natureza Acadêmica e Declaração de Dados Sintéticos:** As séries fiscais agregadas (SICONFI, Portal da Transparência/NUCLEOGOV, IPCA/BCB) e as malhas territoriais (`733` setores do Censo IBGE 2022 e `284` quadras do GeoPalmas) são oficiais e públicas. Todos os registros individuais de imóveis, créditos e elegibilidade ao IPTU Social são **100% sintéticos** (`origem_dado = 'SINTETICO'`), em respeito ao sigilo fiscal (CTN, art. 198) e à LGPD (Lei nº 13.709/2018).

---

## Vitrine Rápida para a Banca Avaliadora (1 Clique)

- **[Índice Executivo Consolidado da Defesa (`docs/README.md`)](docs/README.md)** · **[Dossiê de Defesa contra Banca Crítica (`DOSSIE_DEFESA_BANCA_CRITICA_04DEZ.md`)](docs/defesa/DOSSIE_DEFESA_BANCA_CRITICA_04DEZ.md)**
- **Ensaio Ponta a Ponta Offline (`< 10 s`):** `python scripts/ensaio_defesa_ponta_a_ponta.py` → [`RELATORIO_PRONTIDAO_BANCA.json`](docs/defesa/RELATORIO_PRONTIDAO_BANCA.json)
- **Componente A — MVP Técnico Executável (`sprint5-v3`, `53.078` devedores cobráveis, `0` protegidos expostos):** [`sprint 5/Sprint5M2_repositorio/`](sprint%205/Sprint5M2_repositorio/README.md) · [Capturas Contingência `v3`](sprint%205/E4_Portfolio/painel)
  - **Painel Principal Web (Streamlit):** `cd "sprint 5/Sprint5M2_repositorio" && streamlit run app/painel_sprint4.py`
  - **Contingência Desktop (Qt):** `cd "sprint 5/Sprint5M2_repositorio" && python -m app.qt`
- **Componente B — Model Card Consolidado (`v3`):** [`MODEL_CARD.md`](sprint%205/Sprint5M2_repositorio/docs/sprint5/MODEL_CARD.md) · [`MODEL_CARD.pdf`](sprint%205/E1_Model_Card/MODEL_CARD.pdf)
- **Componente C — RIA, Anexos B/C e Proteção IPTU Social:** [`RIA.md`](sprint%205/Sprint5M2_repositorio/docs/sprint5/RIA.md) · [`RIA.pdf`](sprint%205/E2_RIA/RIA.pdf) · [`ANEXO_B_recuperacao.pdf`](sprint%205/E2_RIA/anexo_B/ANEXO_B_recuperacao.pdf) · [`ANEXO_C_dimensoes.pdf`](sprint%205/E2_RIA/anexo_C/ANEXO_C_dimensoes.pdf) · [`E3_iptu_social.pdf`](sprint%205/E3_IPTU_Social/E3_iptu_social.pdf)
- **Transição Institucional para Homologação na Sefin:** [`Pedido_Sefin/PEDIDO_DADOS_SEFIN.md`](Pedido_Sefin/PEDIDO_DADOS_SEFIN.md)

---

## Organização do Repositório (5 Entregas Oficiais + Governança)

| Diretório | Papel no Repositório | Equivalência na Rubrica Oficial |
|---|---|---|
| [`Atividade Final Engenharia de software/`](Atividade%20Final%20Engenharia%20de%20software/Documentos/README.md) | Histórias de usuário (QUS), modelagem UML governada, ADR de monólito modular e contrato executável | Módulo 2 (Semanas 1 e 2 + Atividade Final — 22 e 29/08) |
| [`docs/sprint0/`](docs/sprint0/README.md) | Formalização, reconciliação da série IPTU/ISS com IPCA e matriz de variáveis candidatas ($t_0$) | Sprint 0 (18/08/2026) |
| [`sprint 2/`](sprint%202/README.md) | Estruturas com Big-O (`202 passed`), MySQL 8.4 em 3FN (`43` tabelas), migração segura (`A06`) e leitura única SHA-256 (`A13`) | Sprint 1 da Rubrica (30/09/2026) |
| [`sprint 3/`](sprint%203/README.md) | Pipeline ETL/EDA (`134 passed`): coleta RFC 9309 (`A07`), pisos `V01`, estoque SICONFI reconciliado, BI em centavos (`A11`) e painel HTML WCAG 2.2 (`A10`) | Módulo 5 Semanas 1–2 + Sprint 2 da Rubrica (19 a 27/10/2026) |
| [`sprint 4/`](sprint%204/README.md) | Protocolo anti-vazamento em $t_0$ (`sprint4-v1` + `vetorial-v1`), loader verificado (`A08`) e isolamento sintético (`A14`) | Sprint 3 da Rubrica (11/11/2026) |
| [`sprint 5/`](sprint%205/README.md) | **Pacote canônico `sprint5-v3`** (`E1_Model_Card/`, `E2_RIA/`, `E3_IPTU_Social/`, `E4_Portfolio/`, `Regra_v3/` e `Sprint5M2_repositorio/`): cura em mistura (`M2 ROC-AUC = 0,633`), **`0` protegidos expostos (`A01`)**, SHAP exato (`1,11e-15`), `61/61` DOIs e relatório histórico dos controles | Sprint 4 da Rubrica (25/11) + Fase Final (04/12/2026) |
| [`dados/`](dados/INVENTARIO_FONTES_EXTERNAS.md) · `entregas/` · `docs/*.docx` | Enunciados originais da disciplina e insumos públicos agregados higienizados (sem `servidores.csv` nominal — `A04` — e sem CSVs `0-byte` — `A12`) | Material de referência e governança de fontes |

---

## Licenciamento e Integração Contínua

- **Integração contínua.** O workflow `.github/workflows/qualidade.yml` define os testes de entrega. A aprovação é registrada pelo serviço de CI para um commit específico. O ensaio offline verifica apenas a configuração e o resultado local.
- **Direitos e Licenças (`A15`):** Código autoral sob [`MIT License`](LICENSE); mapa completo de ativos e fontes em [`NOTICE.md`](NOTICE.md).
