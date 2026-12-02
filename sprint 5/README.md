# Sprint 5 — Governança, Ética Digital e Pacote Canônico `v3` (Cura em Mistura)

Esta pasta reúne a entrega consolidada da **Sprint 5** adotada oficialmente pelo **Grupo 1** (`Guilherme Rocha`, `José Guilherme`, `Samuel Jacó` e `Kaio Douglas Santos`) para a Defesa Pública: o **pacote `sprint5-v3`** (regra pré-registrada de cura em mistura ancorada no SICONFI/NUCLEOGOV + vacância censitária, com os `5.473` imóveis do IPTU Social excluídos antes do treino e da pontuação e `0` protegidos expostos no lote ativo `20261124T124459-a74fce`), preservando integralmente o pacote `v2` em `Sprint5M2_repositorio/models/sprint5/v2/` para comparação direta. Toda a camada individual dos dados permanece **100% sintética**.

## O que mudou em relação ao v2

A simulação da Sprint 3 dava a toda dívida inscrita a mesma chance anual de pagamento, e por isso nenhum modelo conseguia distinguir quem paga (ROC-AUC de 0,507 no v2). Na alternativa 3, o pagamento da dívida inscrita segue uma regra de **cura em mistura**, registrada antes do treino em `configs/recuperacao_v3.yaml` (ADR-ML-15):

- só uma parte das dívidas é paga algum dia (π médio de 0,30, centro da faixa compatível com a taxa real de Palmas e com a prescrição de cinco anos); quem paga, paga ao longo do tempo, com λ calibrado na taxa real de recuperação do estoque (SICONFI + NUCLEOGOV);
- a chance de um dia pagar depende de três dimensões, com o mesmo peso: o valor do imóvel (+), o histórico de atrasos (−) e, **nova**, o imóvel sem morador permanente (−);
- a premissa de que parte dos devedores nunca paga segue a literatura de modelos de cura (Farewell, 1982; Amico e Van Keilegom, 2018; Tong, Mues e Thomas, 2012); a dimensão nova segue Alm, Hodge, Sands e Skidmore (2014), que encontraram mais inadimplência de imposto predial em imóveis não ocupados pelo dono, e O'Flaherty (1990);
- a desocupação de cada imóvel foi sorteada com a proporção de domicílios vagos e de uso ocasional do seu setor no Censo 2022, e o M2 ganhou o atributo `imovel_desocupado`.

## O que os números mostram

| | v2 oficial | v3 (alternativa 3) |
|---|---|---|
| M1: AP / ROC-AUC (teste 2025) | 0,602 / 0,740 | 0,602 / 0,740 |
| M1: limiar de F1 máximo / MCC | 0,305 / 0,387 | 0,299 / 0,381 |
| M1: falsos positivos no Q1 / no Q5 | 42,7% / 10,7% | 45,4% / 10,9% |
| M2: ROC-AUC (IC 95%) | 0,507 | 0,633 (0,623–0,642) |
| M2: MCC | −0,002 | 0,083 |
| M2 sem o atributo de desocupação | — | 0,605 |
| M2: razão de paridade (menor ÷ maior taxa de marcados) | 0,955 | 0,206 |
| fila: Q5 no topo em relação ao Q1 | 18,1 vezes | 38,4 vezes |

O M1 ordena os créditos como no v2, mas não é idêntico: a única entrada dele que depende da recuperação, `debitos_abertos_t0`, mudou de peso no retreino, e o limiar de F1 máximo, numa curva quase plana, desceu de 0,305 para 0,299. Com isso, o M1 marca 1.258 créditos a mais no teste, e as suas medidas no limiar e de equidade não se misturam com as do v2 (Model Card, seção 8).

O M2 passa a distinguir devedores, mas pouco, e aprende sobretudo a desocupação; a idade da dívida quase não pesa, porque o treino só tem dívidas de 476 a 842 dias. O ganho tem um custo de equidade que os documentos declaram: o M2 prevê mais pagamento nos setores de maior renda, e a fila se concentra ainda mais neles. O RIA (seção 2.4) recomenda, se a fila orientar o contato, cobertura mínima em todos os setores, para que as dívidas dos setores pobres não prescrevam sem contato. O M2 continua sem validação com pagamentos reais e não decide nada sobre cidadãos.

## O que há em cada subpasta

| subpasta | conteúdo |
|---|---|
| `Sprint5M2_repositorio/` | cópia exata do ramo local `sprint-5-m2` (commit `a162eaa`, 546 arquivos), com código, base v3, pacote v3, lote, relatórios e documentos; dentro dela, o verificador da Sprint 5 aprovou os 12 controles (358 testes no controle de testes) e a suíte completa passou (1.083 testes, 57 pulados) |
| `Regra_v3/` | a regra pré-registrada, o protocolo v3, o código da regra e da base, a procedência da base v3 e a sensibilidade do M2 |
| `E1_Model_Card/` | Model Card do pacote v3, cartão gravado no treino, dicionário de variáveis, parâmetros e desempenho com matriz de confusão |
| `E2_RIA/` | RIA refeito para o v3, pré-registro, resultados de equidade, mitigação e explicação, figuras e referências; anexos B e C |
| `E3_IPTU_Social/` | documento E3, a porta de proteção e os testes (a proteção é a mesma do v2) |
| `E4_Portfolio/` | `SPRINT5.md`, ADRs (com o ADR-ML-15), diário, resultado do verificador e capturas do painel no pacote v3 |

## Como reproduzir

```
python scripts/construir_base_v3.py                         # base v3 pela regra registrada
python treinar_sprint4.py --config configs/sprint5_v3.yaml  # pacote v3 e lote
python scripts/sensibilidade_v3.py                          # M2 com e sem a desocupação
python scripts/analisar_governanca_sprint5.py               # equidade, mitigação e explicação
python scripts/gerar_documentos_sprint5.py --pdf            # documentos, com as conferências
python scripts/verificar_sprint5.py                         # os 12 controles
```

Nada foi enviado ao GitHub: os commits `82b1331`, `24ab586` e `a162eaa` estão só no ramo local `sprint-5-m2` do repositório `Sprint3_teste`. O último commit só corrige textos (índices no v3, seção 8 do Model Card e rodapé do seu PDF); o pacote v3, a base v3, o lote e os relatórios de análise são idênticos aos do `24ab586`.
