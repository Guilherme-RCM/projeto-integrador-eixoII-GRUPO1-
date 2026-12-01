# Sprint 5 — Governança, Ética Digital, LGPD e Portfólio Consolidado

**Universidade Federal do Tocantins (UFT) — BIINAR — Eixo II — Projeto Integrador (2026/2)**  
**Projeto:** Sistema de Inteligência Tributária — Priorização da Cobrança da Dívida Ativa de Palmas-TO (Opção D)  
**Equipe (Grupo 1 — 4 integrantes):** Guilherme Rocha (`@Guilherme-RCM`), José Guilherme (`@josegui04monici-arch`), Samuel Jacó (`@samueljaco591`) e Kaio Douglas Santos (`@kaiodouglassantos`).

---

## Mapa dos Entregáveis da Sprint 5

| Pasta | Entregável Oficial | Artefatos Principais | Papel na Arquitetura |
|---|---|---|---|
| [`E1/`](E1/README.md) | **Model Card Preliminar (30%)** | [`E1/Model_Card.md`](E1/Model_Card.md) (ficha original da etapa E1) | Documentação inicial de `sprint4-v1` (M1 e M2) segundo Mitchell et al. (2019), posteriormente consolidada em [`E4/docs/MODEL_CARD.md`](E4/docs/MODEL_CARD.md). |
| [`E2/`](E2/README.md) | **Relatório de Impacto Algorítmico — RIA (55%)** | [`E2/documentacao/RELATORIO_IMPACTO_ALGORITMICO.md`](E2/documentacao/RELATORIO_IMPACTO_ALGORITMICO.md) e [`E2/codigo/analise_shap_m1.py`](E2/codigo/analise_shap_m1.py) | Auditoria de LGPD, *fairness* por quintil/região e interpretabilidade SHAP (Art. 20), verificando SHA-256 antes de desserializar modelos (`A08`). |
| [`E3/`](E3/README.md) | **Proteção do IPTU Social no Código (15%)** | [`E3/gerar_protegidos_iptu_social.py`](E3/gerar_protegidos_iptu_social.py), [`E3/protecao_iptu_social.py`](E3/protecao_iptu_social.py) e [`E3/test_protecao_iptu_social.py`](E3/test_protecao_iptu_social.py) | Simulação apartada (`SEMENTE = 20261125`, `31.089` imóveis protegidos) e dupla trava determinística de entrada e saída. |
| [`E4/`](E4/README.md) | **Portfólio Revisado, Governança Ética e MVP Governado** | [`E4/docs/`](E4/docs/README.md) (Markdown + PDFs A4), [`E4/mvp/`](E4/mvp/README.md) (lote `20261201T083000-a01f5e`), [`E4/codigo/`](E4/codigo/) e [`E4/tests/`](E4/tests/) | Consolidação final com **0 imóveis protegidos expostos** no lote publicado (`A01`), painéis autossuficientes (`A02`), protocolo de 15 dias separado de homologação municipal (`A03`), `15/15` testes `pytest` e `15/15` controles automatizados aprovados. |

## Verificação Rápida

```powershell
python -m pytest "sprint 5/E4/tests" -q
python "sprint 5/E4/codigo/verificar_portfolio_e4.py"
```
