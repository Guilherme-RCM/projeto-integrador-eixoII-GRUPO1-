# Sprint 5 — Governança e Ética: índice para a banca

A Sprint 5 fecha o projeto pelo lado ético e regulatório: documenta o modelo com transparência (Model Card), audita a sua justiça algorítmica (fairness), demonstra a conformidade com a LGPD no Relatório de Impacto Algorítmico (RIA) e protege, no código, os beneficiários do IPTU Social. Este índice leva a cada entregável em um clique e mostra como reproduzir cada prova sem ajuda, porque um resultado que não pode ser conferido não conta como prova. Toda a camada individual dos dados é **sintética**.

> **Versão Canônica da Defesa Final (`sprint5-v3`).** O Grupo 1 adotou oficialmente para a defesa o pacote `v3`, que aplica a regra pré-registrada de recuperação por cura em mistura do anexo B com a desocupação do imóvel como terceira dimensão (ADR-ML-15). O M2 passa a ter sinal modesto (`ROC-AUC = 0,633`), e o M1 mantém a ordem dos créditos (`AP = 0,602`, Model Card, seção 8), preservando o pacote `v2` em `models/sprint5/v2/` e `reports/sprint5/referencia_v2/` para comparação auditável.

## Onde está cada entregável

| entregável | documento | código e evidência |
|---|---|---|
| **E1 — Model Card** (Mitchell et al., 2019), em linguagem simples e técnica | [MODEL_CARD.md](MODEL_CARD.md) · [PDF](MODEL_CARD.pdf) | `models/sprint5/v3/` (pacote, `model_card.md` gerado no treino, `checksums.sha256`; o v2 oficial fica em `models/sprint5/v2/`); `reports/sprint5/variaveis/` (dicionário das variáveis de entrada e parâmetros do modelo, gerados do pacote); `reports/sprint5/desempenho/` (matriz de confusão, MCC, F1, AUC e intervalos no teste) |
| **E2 — Relatório de Impacto Algorítmico**, com as quatro seções e o parecer simulado sob a ótica da ANPD | [RIA.md](RIA.md) · [PDF](RIA.pdf) | `pipeline/governanca/` (equidade, mitigação, explicação, figuras), `scripts/analisar_governanca_sprint5.py`, `reports/sprint5/governanca/` (pacote v3) e `reports/sprint5/referencia_v2/` (saídas do v2 oficial, para comparar) |
| **Alternativa 3 — regra de recuperação v3 e pacote v3** (ADR-ML-15) | [ADRs.md](ADRs.md) (ADR-ML-15) · [Model Card, seção 9](MODEL_CARD.md) | `configs/recuperacao_v3.yaml` (regra registrada antes do treino), `configs/sprint5_v3.yaml` (protocolo), `pipeline/simulacao/recuperacao.py`, `scripts/construir_base_v3.py`, `data/pronto/base_analitica_creditos_v3.procedencia.json`, `scripts/sensibilidade_v3.py`, `reports/sprint5/sensibilidade_v3/` |
| **Anexo B do RIA — recuperação da dívida ativa e correlações válidas** (cenário documentado, ADR-ML-14; nesta alternativa, a regra gera o desfecho do v3) | [ANEXO_B_recuperacao.md](ANEXO_B_recuperacao.md) · [PDF](ANEXO_B_recuperacao.pdf) | `pipeline/simulacao/recuperacao.py`, `scripts/cenario_recuperacao.py`, `scripts/analisar_carteira_coordenacao.py`, `reports/sprint5/recuperacao/`, `reports/sprint5/carteira_coordenacao/` |
| **Anexo C — dimensões de treino para o M1 e o M2** (estudo exploratório do pacote de dados brutos) | [ANEXO_C_dimensoes.md](ANEXO_C_dimensoes.md) · [PDF](ANEXO_C_dimensoes.pdf) | `scripts/extrair_censo_domicilios_palmas.py`, `scripts/analisar_dimensoes_m1_m2.py`, `reports/sprint5/dimensoes/`, `data/limpo/censo2022_domicilios_setores_palmas.csv` |
| **E3 — Proteção do IPTU Social no código**, com teste automatizado | [E3_iptu_social.md](E3_iptu_social.md) · [PDF](E3_iptu_social.pdf) | `pipeline/governanca/protecao.py`, `tests/governanca/test_iptu_social.py`, `data/protegido/` (cadastro sintético) |
| **E4 — Portfólio revisado** | este índice, [SPRINT5.md](../../SPRINT5.md), [ADRs.md](ADRs.md), [DIARIO_DE_BORDO.md](DIARIO_DE_BORDO.md), [REFERENCIAS.md](REFERENCIAS.md) | `scripts/verificar_sprint5.py` e o resultado em `reports/sprint5/verificacoes.json` |
| **MVP** (Sprint 4, agora sobre o pacote v3, lote `20261124T124459-a74fce`) | [E4_mvp.md da Sprint 4](../sprint4/E4_mvp.md) | `python -m app.qt`; capturas em [evidencias/painel](evidencias/painel) |

## Como reproduzir

Os comandos abaixo, na ordem, refazem a sprint inteira a partir da base sintética versionada; o segundo leva cerca de seis minutos, e os demais, poucos minutos cada.

```
python scripts/gerar_cadastro_iptu_social.py            # cadastro sintético (mesmo SHA-256 a cada execução)
python scripts/construir_base_v3.py                     # alternativa 3: base v3 (regra em configs/recuperacao_v3.yaml)
python treinar_sprint4.py --config configs/sprint5_v3.yaml # pacote v3 e lote, sem os beneficiários
python scripts/sensibilidade_v3.py                      # M2 com e sem o atributo de desocupação
python scripts/analisar_governanca_sprint5.py           # equidade, mitigação e explicação (pré-registradas)
python scripts/dicionario_variaveis_sprint5.py          # variáveis de entrada e parâmetros, lidos do pacote
python scripts/desempenho_sprint5.py                    # matriz de confusão, MCC e intervalos no teste
python scripts/analisar_dimensoes_m1_m2.py               # anexo C: dimensões do pacote de dados brutos
python scripts/gerar_documentos_sprint5.py --pdf        # Model Card, RIA e E3, com números dos relatórios
python scripts/verificar_sprint5.py                     # os doze controles da entrega
python -m app.qt                                        # o painel, já no lote v3
```

O pacote v1 da Sprint 4 continua reproduzível por `python treinar_sprint4.py` (protocolo `configs/sprint4.yaml`), e o verificador da Sprint 4 continua aprovando os seus controles.

## Como o trabalho foi conduzido: um agente de programação sob governança

A sprint foi executada com apoio de um agente de programação, e por isso o próprio processo seguiu controles de governança de agentes. A IBM recomenda testar agentes em ambientes simulados, manter a aprovação humana no circuito, monitorar continuamente, usar agentes de governança que avaliam outros agentes e prever desligamento de emergência (Stryker, IBM Think); a página não traz um ciclo fechado, e a equipe organizou esses controles num laço de seis passos, aplicado a cada frente.

1. **Planejar.** O plano de entrega foi escrito e aprovado por pessoa humana antes de qualquer alteração, e as duas decisões que mudavam o escopo — integrar a base vetorial e excluir os beneficiários também do treino — foram tomadas pelo usuário, não pelo agente.
2. **Agir em ambiente simulado.** Todo o trabalho ocorreu em branches locais (`sprint-5` e, nesta alternativa, `sprint-5-m2`) e sobre dados sintéticos, de modo que nenhuma decisão atingiu contribuinte real e nada foi enviado ao GitHub sem pedido expresso.
3. **Verificar.** Testes automatizados e o verificador da sprint cumprem o papel de agente de governança: auditam o que foi produzido e reprovam a entrega se um controle falhar.
4. **Revisar.** Cada frente termina com as perguntas que um fiscal da ANPD faria (seção 6 do E3; anexo A do RIA).
5. **Registrar.** Cada passo virou um commit com mensagem descritiva, e o conjunto forma a trilha de auditoria que o princípio da responsabilização exige (LGPD, art. 6º, X). O pré-registro da análise foi commitado antes de qualquer número do pacote v2 ser lido, e a regra de recuperação v3, antes do treino do pacote v3 (`configs/recuperacao_v3.yaml`).
6. **Monitorar e conter.** A porta do IPTU Social falha de forma segura; `python treinar_sprint4.py --config configs/sprint5_v3.yaml --reverter-lote` devolve o painel ao lote anterior (o do v2); e o RIA fixa a auditoria trimestral com gatilho de suspensão.

As referências citadas, com DOI conferido na agência de registro, estão em [REFERENCIAS.md](REFERENCIAS.md).
