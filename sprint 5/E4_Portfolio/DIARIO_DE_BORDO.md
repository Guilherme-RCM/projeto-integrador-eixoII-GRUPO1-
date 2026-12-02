# Diário de bordo — Sprint 5 (Governança, Ética e Pacote `v3`)

O diário registra o que foi feito, por quem, com que evidência e com que dificuldade, atendendo à rastreabilidade individual exigida pelo edital para os 4 integrantes confirmados do **Grupo 1** (`Guilherme Rocha`, `José Guilherme`, `Samuel Jacó` e `Kaio Douglas Santos`). Parte das rotinas de código e auditoria contou com apoio de agente de programação sob os seis controles descritos em [README.md](README.md).

## Atraso registrado

O cronograma do PI previa, para 16 a 20/11, a análise de fairness concluída e os grupos do IPTU Social formalmente excluídos. O marco intermediário não foi cumprido naquela janela: os dois resultados ficaram prontos em 23/11. O registro é mantido aqui por honestidade intelectual, e porque o atraso não alterou o método — o pré-registro da análise foi commitado antes de qualquer número do pacote `v2` ser lido, e a regra de recuperação `v3` (`configs/recuperacao_v3.yaml`), antes do treino do pacote `v3`.

## Registro

| data | integrante | atividade | evidência (commit ou arquivo) |
|---|---|---|---|
| 23/11/2026 | Todos (Grupo 1) | plano de entrega aprovado; decisões de escopo: base vetorial integrada e exclusão do IPTU Social no treino e na pontuação | ADR-ML-11 |
| 23/11/2026 | José Guilherme (`@josegui04monici-arch`) | etapa 0: integração da base vetorial à branch `sprint-5`; verificador da Sprint 4 aprovado | `pipeline/vetorial/`, `reports/sprint4/base_vetorial/` |
| 23/11/2026 | Guilherme Rocha (`@Guilherme-RCM`) | E3: porta única do IPTU Social (`categoria_lida = False`), cadastro sintético (`5.473` imóveis), testes de exclusão | `pipeline/governanca/protecao.py`, `tests/governanca/test_iptu_social.py` |
| 23/11/2026 | Guilherme Rocha (`@Guilherme-RCM`) e Samuel Jacó (`@samueljaco591`) | pré-registro da análise de equidade, mitigação e explicação | `configs/governanca_sprint5.yaml`, ADR-ML-12, ADR-ML-13 |
| 23/11/2026 | José Guilherme (`@josegui04monici-arch`) | retreino do pacote `v2` sem beneficiários protegidos e análise de governança | `models/sprint5/v2/`, `reports/sprint5/referencia_v2/` |
| 23/11/2026 | Kaio Douglas Santos (`@kaiodouglassantos`) | painel Qt e Streamlit exibindo o atestado do IPTU Social e verificando acessibilidade WCAG 2.2 | `app/qt/`, `app/painel_sprint4.py` |
| 23/11/2026 | Todos (Grupo 1) | referências conferidas, Model Card, RIA, E3, ADRs e verificador automatizado | `docs/sprint5/REFERENCIAS.md`, `scripts/verificar_sprint5.py` |
| 23/11/2026 | Samuel Jacó (`@samueljaco591`) e José Guilherme (`@josegui04monici-arch`) | anexo B: taxa real de recuperação (`4,06%` SICONFI + NUCLEOGOV), cenário de cura em mistura e correlações válidas na carteira da coordenação | `docs/sprint5/ANEXO_B_recuperacao.md`, `scripts/analisar_carteira_coordenacao.py` |
| 23/11/2026 | José Guilherme (`@josegui04monici-arch`) | E1: especificação das variáveis de entrada do M1 e do M2 gerada do próprio pacote; achado sobre `exercicios_anteriores` | `scripts/dicionario_variaveis_sprint5.py`, `reports/sprint5/variaveis/` |
| 23/11/2026 | Kaio Douglas Santos (`@kaiodouglassantos`) | E1: matriz de confusão, MCC, acurácia balanceada, especificidade e intervalos por bootstrap de imóveis no teste | `scripts/desempenho_sprint5.py`, `reports/sprint5/desempenho/` |
| 24/11/2026 | Samuel Jacó (`@samueljaco591`) | anexo C: dimensões de treino do pacote de dados brutos analisadas em três bancadas (corrigindo vícios do notebook de exemplo) | `docs/sprint5/ANEXO_C_dimensoes.md`, `scripts/analisar_dimensoes_m1_m2.py` |
| 24/11/2026 | José Guilherme (`@josegui04monici-arch`) e Guilherme Rocha (`@Guilherme-RCM`) | alternativa 3 (`sprint5-v3`): regra de cura em mistura com desocupação do imóvel (Alm et al., 2014), base `v3`, pacote `v3` (`M2 ROC-AUC = 0,633`), sensibilidade (`0,605` sem desocupação) e capturas do painel | `configs/recuperacao_v3.yaml`, `models/sprint5/v3/`, `reports/sprint5/lote/` |
| 25/11/2026 | Kaio Douglas Santos (`@kaiodouglassantos`) e Samuel Jacó (`@samueljaco591`) | revisão cruzada do Model Card, do RIA e do parecer simulado da ANPD | `docs/sprint5/MODEL_CARD.md`, `docs/sprint5/RIA.md` |
| 01/12/2026 | Todos (Grupo 1) | adoção oficial do pacote `v3` para a Defesa Final, remediação de segurança (`A06`, `A13`, `A14`, `A15`), regeneração dos PDFs e aprovação integral dos controles e do ensaio ponta a ponta | `reports/sprint5/verificacoes.json`, `tests/test_remediacao_a06_a13_a14.py` |

## Dificuldades e como foram resolvidas

- **Beneficiários inexistentes na base sintética.** A base não traz idade, renda nem deficiência; a solução foi um cadastro sintético sorteado pela renda e pela idade do setor (`5.473` imóveis), com a taxa-alvo declarada como hipótese e a sensibilidade medida (E3, seção 3).
- **DOIs fora do Crossref.** Nove referências centrais têm DOI registrado no DataCite (arXiv, LIPIcs, California Law Review); o verificador passou a conferir esses DOIs na API do DataCite, a agência que os registrou (`61/61` conferidos).
- **Texto oficial do CTN.** O portal do Planalto recusou a conexão direta a partir do ambiente de trabalho; os artigos foram conferidos por leitura automatizada da página oficial, e a referência registra esse limite.
- **Resultado de equidade em dois sentidos.** O M1 e a fila de cobrança têm disparidades opostas (`45,4%` de FP no `Q1` vs. `38,4×` mais `Q5` no topo da fila); em vez de escolher a que contava a história mais simples, o RIA mede e discute as duas.
