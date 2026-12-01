# E2 — Relatório de Impacto Algorítmico (RIA)

**Projeto Integrador II — BIINAR/UFT — 2026/2 — Grupo 1**

## 1. Objetivo

Esta entrega apresenta o Relatório de Impacto Algorítmico dos modelos M1 e M2 desenvolvidos no projeto de análise de créditos de IPTU.

O documento avalia aspectos de:

- Privacidade e proteção de dados conforme a LGPD;
- Equidade e possíveis vieses algorítmicos;
- Explicabilidade das previsões por meio de SHAP;
- Impactos sociais potenciais;
- Governança e recomendações para uso responsável.

## 2. Escopo da avaliação

A análise utiliza dados sintéticos de créditos e imóveis, associados a agregados públicos de setores censitários de Palmas/TO.

Os resultados possuem finalidade exclusivamente acadêmica e não autorizam a utilização dos modelos em decisões reais de cobrança tributária.

## 3. Estrutura da entrega

```text
E2/
├── README.md
├── codigo/
│   └── analise_shap_m1.py
├── documentacao/
│   ├── README.md
│   └── RELATORIO_IMPACTO_ALGORITMICO.md
└── resultados/
    ├── shap_summary_m1.png
    └── shap_waterfall_m1.png
```

## 4. Análise de explicabilidade

Foi utilizada a técnica SHAP para interpretar o comportamento do modelo M1.

Os resultados identificaram os atributos com maior contribuição média absoluta:

1. Inadimplência no exercício anterior;
2. Valor relativo anterior;
3. Quantidade de inadimplências anteriores.

Os gráficos gerados estão disponíveis na pasta `resultados/`.

## 5. Como reproduzir

Execute o projeto no ambiente Python/Google Colab, a partir da raiz do repositório.

```bash
python "sprint 5/E2/codigo/analise_shap_m1.py"
```

O script verifica previamente o digest SHA-256 contra `checksums.sha256` antes de carregar `inadimplencia.joblib` (Achado `A08`) e gera os gráficos SHAP na pasta `sprint 5/E2/resultados/`.

Consulte o relatório completo para conhecer as dependências, metodologia, métricas e limitações da análise.

## 6. Documentação principal

- Versão da etapa E2: [`documentacao/RELATORIO_IMPACTO_ALGORITMICO.md`](documentacao/RELATORIO_IMPACTO_ALGORITMICO.md)
- Versão consolidada final (com IC 95% de Wilson, Regra dos 4/5, Chouldechova, integração E3 e lote governado `20261201T083000-a01f5e`): [`../E4/docs/RELATORIO_IMPACTO_ALGORITMICO.md`](../E4/docs/RELATORIO_IMPACTO_ALGORITMICO.md)

## 7. Limitação de uso

Todos os dados individuais empregados neste experimento são **sintéticos** (`origem_dado = 'SINTETICO'`). Os modelos e escores avaliados não podem ser utilizados para cobrança automática, inscrição em dívida ativa, protesto ou execução fiscal contra cidadãos reais sem base legal específica, RIPD aprovado, acoplamento ao cadastro oficial de isenções (LC Municipal nº 285/2013) e supervisão humana efetiva.
