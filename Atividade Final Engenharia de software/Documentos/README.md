# Atividade Final de Engenharia de Software (Módulo 2 — Semanas 1 e 2)

**Grupo 1 · BIINAR/UFT Palmas (2026/2)**  
**Integrantes:** Guilherme Rocha (`@Guilherme-RCM`), José Guilherme (`@josegui04monici-arch`), Samuel Jacó (`@samueljaco591`) e Kaio Douglas Santos (`@kaiodouglassantos`).

---

## 1. Índice Navegável dos Artefatos Normalizados

- **[ATIVIDADE_CONSOLIDADA.md](ATIVIDADE_CONSOLIDADA.md)** — Documento completo da atividade de Engenharia de Software (Scrum, papéis, backlog, MoSCoW e requisitos), normalizado com extensão `.md`.
- **[MODELAGEM_UML.md](MODELAGEM_UML.md)** — Especificação completa de Casos de Uso, Classes e Sequência, alinhada ao fluxo real `Analista → Lote Governado (Interseção Zero A01) → Qt/Streamlit → CSV` e isolando o protótipo `leitor_identidades` (`A14`).
- **[`../src/main.py`](../src/main.py)** e **[`../tests/test_engenharia_software.py`](../tests/test_engenharia_software.py)** — Contrato executável demonstrando a invariante de proteção do IPTU Social e revisão humana obrigatória.
- **[`../../.github/workflows/qualidade.yml`](../../.github/workflows/qualidade.yml)** — Pipeline real de Integração Contínua ativa na raiz do repositório (`A05`).

---

## 2. Decisão Arquitetural Fundacional (ADR-001: Monólito Modular Orientado a Lotes)

Para uma equipe de **4 integrantes** e operação analítica municipal sem dependência de nuvem contínua, adotou-se **monólito modular em Python com publicação atômica de lotes imutáveis SHA-256** (Parnas, 1972, DOI: `10.1145/361598.361623`; Zimmermann et al., 2015, DOI: `10.1109/WICSA.2015.29`), verificado por **13 contratos `import-linter`** na `sprint 4/`.

---

## 3. Rastreabilidade das 10 Histórias de Usuário Mínimas (Framework QUS)

| ID | História Sintetizada | Status no Portfólio | Evidência Executável |
|---|---|---|---|
| HU-01 | Coletar séries fiscais públicas respeitando `robots.txt` e ritmo >= 1s | **IMPLEMENTADO** | `sprint 3/pipeline/coleta/` + `test_coleta_politica.py` |
| HU-02 | Validar contrato, conciliar contas-pai e carregar receita em transação única | **IMPLEMENTADO** | `sprint 2/etl/carregar_receita.py` (`A13`) |
| HU-03 | Indexar e consultar malha/fila em estruturas eficientes (Grafo, Heap, Hash) | **IMPLEMENTADO** | `sprint 2/src/estruturas/` (`202` testes) |
| HU-04 | Auxiliar conferência documental de CPF com revisão humana obrigatória | **PROPOSTA ISOLADA** | `sprint 4/propostas/leitor_identidades/` (`A14` sintético) |
| HU-05 | Construir fotografias estritas em $t_0$ sem vazamento temporal | **IMPLEMENTADO** | `sprint 4/pipeline/ml/dados.py` + `test_dados_tempo.py` |
| HU-06 | Avaliar modelos com corte temporal e descartar candidatos que agravem viés | **IMPLEMENTADO** | `sprint 4/docs/sprint4/E2_modelos.md` (`ADR-ML-10`) |
| HU-07 | Excluir 100% dos imóveis protegidos pelo IPTU Social antes do lote e CSV | **IMPLEMENTADO (A01)** | `sprint 5/E4/codigo/publicar_lote_governado_e4.py` |
| HU-08 | Consultar ranking elegível e mapa com supressão territorial ($k < 10$) | **IMPLEMENTADO (A02)** | `sprint 5/E4/mvp/app/qt/` e `painel_sprint4.py` |
| HU-09 | Gerar explicação em linguagem cidadã dos fatores do modelo (LGPD art. 20) | **IMPLEMENTADO (A03/A09)** | `sprint 5/E4/codigo/pipeline_governado_e4.py` |
| HU-10 | Submeter protocolo de homologação assistida à Sefin sob o art. 198 do CTN | **MINUTA ENTREGUE** | `Pedido_Sefin/PEDIDO_DADOS_SEFIN.md` |

---

## 4. Evidência de Refatoração Estrutural (McCabe, 1976 — DOI: `10.1109/TSE.1976.233837`)

A função monolítica `executar_verificacao()` (`sprint 5/E4/codigo/verificar_portfolio_e4.py`), que apresentava complexidade ciclomática **`CC = 44` (classificação `F` no Radon)**, foi refatorada em funções coesas independentes (`_c01` a `_c15`), reduzindo `executar_verificacao` para **`CC = 5` (`A`)** e a média global do módulo para **`3,89` (`A`)**, protegida por suíte automatizada de testes.

## 5. Como Reproduzir sem Instrução Oral

```bash
pytest "Atividade Final engenharia de software/tests" -v
```
