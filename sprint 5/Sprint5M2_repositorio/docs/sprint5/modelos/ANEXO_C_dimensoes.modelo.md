# Anexo C — Dimensões de treino para o M1 e o M2 no pacote de dados brutos

> **Natureza deste anexo.** Este anexo é um estudo exploratório, como o anexo B: não muda o pacote v3 desta alternativa, o lote nem os números do Model Card e do RIA. Os dados individuais seguem sintéticos. Os dados reais usados aqui — Censo 2022 por setor, quadras do GeoPalmas e receita do município — são agregados públicos, sem nenhum dado pessoal, e as variáveis de cor ou raça do Censo não foram lidas, por serem dado sensível (LGPD, art. 5º, II).

## Introdução

Este anexo responde a uma pergunta direta: o pacote `dados_brutos_prefeitura_ibge_2010-2026.zip` contém dimensões suficientes para treinar um M1 e um M2 eficientes? Cada dimensão foi analisada com os passos do notebook de exemplo da coordenação (`Previsao_Inadimplentes.ipynb`) — estrutura e ausentes, distribuição por classe, desempenho com AUC, F1, MCC e matriz de confusão, e importância por permutação —, com as correções de método descritas na seção 2. A resposta é negativa, e o anexo mostra por quê. O pacote só traz dados agregados, por município, por quadra ou por setor censitário, enquanto o que torna esses modelos eficientes é o histórico individual de pagamento, que só a Secretaria Municipal de Finanças (Sefin) tem. O pacote contribui de outro modo: com a geografia que permite medir a inadimplência da vizinhança e com as séries que mostram o nível e a deriva da arrecadação.

## 1. O que o pacote contém

O pacote reúne quatro famílias de dados, e nenhuma delas tem o contribuinte, o imóvel ou o crédito como unidade. A tabela resume cada família pela unidade, pelo período, pela forma de ligação ao imóvel e pelo que ela pode oferecer como dimensão de treino; as contagens de registros da receita vêm do `LEIAME.md` do próprio pacote.

| família | arquivos | unidade | período | como se liga ao imóvel | o que pode oferecer |
|---|---|---|---|---|---|
| receita do município | API de arrecadação (3.542 registros) e extrato do NUCLEOGOV (176.993 registros) | município × receita × mês | 2010 a julho de 2026 | não se liga: é o total da cidade | arrecadado e orçado do IPTU, multas e juros, dívida ativa recebida |
| GeoPalmas | regiões e quadras | quadra | situação em 2026 | pela quadra do endereço no cadastro | uso do solo da quadra, região, área, centroide |
| IBGE: malha e Censo 2022 | malha dos setores; renda do responsável; demografia e alfabetização; domicílios (básico e partes 1 a 3); parentesco | setor censitário ({{dim_setores}} setores com domicílios em Palmas) | 2022, um só retrato | pela localização do imóvel no setor | renda, idade, alfabetização, vacância, tipo de domicílio, saneamento, banheiros |
| IBGE: áreas de ponderação | três planilhas | área de ponderação | 2022 | só pelos microdados da amostra, que não estão no pacote | nenhuma, sem os microdados |

Três consequências decorrem desse inventário. A primeira é que faltam ao pacote todas as dimensões de cadastro e de histórico — valor venal, área, exercícios inadimplentes, dívida, parcelamentos, notificações —, justamente as que carregam o sinal na carteira de exemplo (seção 3). A segunda é que o Censo é um retrato único de 2022: para os exercícios anteriores, é informação posterior à decisão, e para os seguintes envelhece, como a metodologia da Sprint 4 já registrava. A terceira é que o sigilo estatístico do IBGE deixa lacunas: {{dim_sigilosas}} células das tabelas de domicílio de Palmas vêm suprimidas, e por isso {{dim_sem_banheiros}} dos créditos de teste ficam sem o indicador de banheiros e {{dim_sem_esgoto}} sem o de esgoto. Há ainda um limite normativo: setor, renda e território são proibidos como atributo pelo protocolo, porque reconstroem a renda e levariam a cobrança a tratar bairros de modo desigual (RIA, seção 2); qualquer uso deles exige a análise de equidade antes.

## 2. Como cada dimensão foi analisada

O método segue o notebook de exemplo passo a passo, mas corrige quatro vícios que inflam ou distorcem o resultado. Primeiro, o notebook reamostra a base inteira com SMOTEN antes de separar treino e teste, de modo que pontos sintéticos do teste nascem de vizinhos do treino; aqui nada é reamostrado, e a AP e o MCC, que não dependem de balanceamento, completam a AUC. Segundo, o notebook usa só os 1.000 primeiros registros; aqui entra a base inteira. Terceiro, o notebook usa `divida_recuperada_12m`, que é outro desfecho, e `iptu_social` como atributos para prever a inadimplência; aqui um alvo não prevê o outro, e os beneficiários do IPTU Social ficam fora da modelagem (E3). Quarto, as métricas de teste do notebook trazem acurácia e recall iguais a zero ao lado de AUC de 0,68, sinal de erro na tradução dos rótulos, e a importância é medida pela acurácia num limiar fixo; aqui a importância é a queda da AUC quando a dimensão é embaralhada.

Para cada dimensão, o anexo mede o desempenho do modelo que só a usa e a queda de desempenho do modelo completo quando ela é embaralhada. O limiar de decisão é o de F1 máximo, como no pacote. Esse critério tem uma armadilha que o Model Card já descreveu (seção 8): quando o modelo não distingue as classes, o F1 máximo está em marcar todos, e o F1 parece razoável; por isso o MCC, que vale zero nesse caso, decide a leitura (Chicco e Jurman, 2020). As dimensões foram testadas em três bancadas:

1. **a carteira de exemplo da coordenação**, sintética e com os dois alvos, em validação cruzada estratificada de cinco dobras, porque a carteira não tem datas — {{dim_n_m1}} contribuintes para a inadimplência e {{dim_n_m2}} devedores para a recuperação;
2. **a base sintética do projeto**, com os setores reais de Palmas e a divisão temporal do protocolo (treino de 2021 a 2023, validação em 2024, teste em 2025), em que cada dimensão do pacote é acrescentada aos atributos do pacote v3;
3. **as séries reais do IPTU** no NUCLEOGOV, de 2019 a 2025.

## 3. Bancada 1: a carteira de exemplo

Na carteira de exemplo, as dimensões que o pacote poderia fornecer quase não preveem, e as que preveem não estão no pacote. As tabelas abaixo trazem, para cada dimensão, onde o dado existe, se está no pacote, se o protocolo permite usá-lo e quanto ela vale sozinha e dentro do modelo completo.

**Inadimplência no próximo exercício (análogo ao M1).**

{{tab_dim_c_m1}}

**Recuperação da dívida em doze meses (análogo ao M2).**

{{tab_dim_c_m2}}

**Grupos de dimensões — inadimplência.**

{{tab_dim_g_m1}}

**Grupos de dimensões — recuperação.**

{{tab_dim_g_m2}}

A leitura das tabelas leva a três constatações. Primeiro, o que o pacote pode fornecer — setor, renda e distância ao centro — chega a AUC de {{dim_auc_zip_m1}} na inadimplência e de {{dim_auc_zip_m2}} na recuperação, e no limiar de F1 máximo o modelo marca quase todos: só {{dim_vn_zip_m1}} contribuintes ficam sem marca na inadimplência, e o MCC é {{dim_mcc_zip_m1}}. Segundo, o histórico de pagamento e dívida, que só a Sefin tem, chega a {{dim_auc_hist_m1}} e {{dim_auc_hist_m2}}, com MCC de {{dim_mcc_hist_m1}} e {{dim_mcc_hist_m2}}; somar o cadastro leva a {{dim_auc_perm_m1}} e {{dim_auc_perm_m2}}, e somar os atributos proibidos quase nada acrescenta. Terceiro, uma dimensão domina cada alvo: os exercícios inadimplentes nos últimos cinco anos na inadimplência (AUC de {{dim_auc_exerc}} sozinha; queda de {{dim_queda_exerc}} ao embaralhar) e o tempo de inadimplência na recuperação ({{dim_auc_tempo}}; queda de {{dim_queda_tempo}}). É o que a literatura de inadimplência tributária encontra com dados reais: o histórico de pagamento do próprio contribuinte é o núcleo da previsão (Höglund, 2017). A alíquota efetiva, derivada do IPTU anual dividido pelo valor venal, ilustra o ganho que transformações de variáveis podem trazer (Abedin et al., 2021), mas pesa pouco nesta carteira (AUC de {{dim_auc_aliquota}} sozinha). A ressalva é a mesma do anexo B: o gerador da carteira tem os pesos de cada dimensão escritos no código, e esses números mostram o que o mundo do exemplo recompensa, e não o que Palmas recompensaria.

## 4. Bancada 2: as dimensões do pacote na base do projeto

Na base sintética do projeto, as dimensões do Censo e das quadras melhoram pouco o M1, nada o M2, e o pouco que melhoram é a renda que o próprio simulador usou. A tabela acrescenta cada dimensão, uma de cada vez, aos atributos do pacote v3 e mede o desempenho no teste de 2025; as duas últimas linhas são controles, e não dimensões reais. O desenho não prejudica o Censo: se algo o favorece, é o treino, que usa o retrato de 2022 em exercícios anteriores à sua publicação.

{{tab_dim_projeto}}

A tabela sustenta três conclusões. A primeira é que nenhuma dimensão do Censo muda o M1 de patamar: a referência tem AUC de {{dim_ref_m1}}, a melhor dimensão do Censo, {{dim_melhor_censo}}, chega a {{dim_auc_melhor}}, a renda do responsável a {{dim_auc_renda}} e todas as dimensões do Censo e da quadra juntas a {{dim_auc_todas}}, enquanto o MCC fica perto do da referência ({{dim_mcc_ref}}). A segunda é que esse ganho é circular: a renda que o simulador da Sprint 3 usou para gerar a inadimplência, sozinha, chega a {{dim_auc_z}}, e somar a ela todas as dimensões do Censo e da quadra leva de {{dim_auc_z4}} a {{dim_auc_zc}}, isto é, nada. As dimensões do Censo apenas reconstroem a variável que gerou o rótulo; numa base sintética, por construção, não há como medir o que elas valeriam em Palmas. A terceira é que nenhuma dimensão do pacote acrescenta sinal ao M2: sob a regra v3, a AUC fica entre {{dim_m2_min}} e {{dim_m2_max}} em todos os testes, porque a desocupação de cada imóvel, que a regra pondera, já está entre os atributos do M2, e as taxas de vacância do setor, de onde ela foi sorteada, nada acrescentam a ela.

Uma dimensão se destaca por outro motivo. A inadimplência da quadra no ano anterior — a parcela dos vizinhos de quadra que não pagou o IPTU anterior, sem contar o próprio imóvel — chega a AUC de {{dim_auc_quadra}} e ao maior MCC da tabela ({{dim_mcc_quadra}}) sem usar renda: ela mede comportamento, e não condição social. A literatura registra esse efeito de vizinhança com dados reais, em que a inadimplência de um imóvel aumenta a dos imóveis próximos (Alm et al., 2016). O pacote, porém, só fornece a quadra; o comportamento dos vizinhos vem do histórico individual da Sefin. Como pode carregar a renda do bairro, essa dimensão precisaria passar pelos mesmos testes de equidade do RIA antes de qualquer uso.

## 5. Bancada 3: as séries reais do IPTU

As séries reais do município não distinguem contribuintes, mas mostram o nível e a deriva que qualquer modelo precisa respeitar. A tabela traz o IPTU de 2019 a 2025 no NUCLEOGOV.

{{tab_series}}

Um valor anual é o mesmo para todos os créditos de um exercício, e por isso só desloca o nível do risco, como o Model Card mostrou para `exercicios_anteriores` (seção 2.3); com três anos de treino, nenhum modelo aprende o seu efeito. As séries servem a outros fins. Elas ancoram o nível da arrecadação — o IPTU arrecadado ficou entre {{dim_real_min}} e {{dim_real_max}} do orçado — e revelam a deriva que um M2 precisa vigiar: a parcela da dívida ativa no IPTU recebido caiu de {{dim_da_2019}} em 2019 para {{dim_da_2025}} em 2025, a mesma queda que a taxa real de recuperação mostrou no anexo B. Um M2 treinado antes de 2024 superestimaria a recuperação de hoje.

## 6. O que tornaria o M1 e o M2 eficientes

A eficiência dos dois modelos depende de dimensões individuais que só a Sefin tem, e o pedido desses dados precisa vir com base legal e minimização. Em ordem de prioridade, pelo que as três bancadas e a literatura mostram:

1. **histórico de pagamento por exercício** — vencimento e data de pagamento de cada crédito —, que alimenta os exercícios inadimplentes e a persistência do M1 (Höglund, 2017);
2. **dívida ativa por inscrição** — data, valor, pagamentos, parcelamentos concedidos e rompidos, notificações —, que dá ao M2 o tempo de inadimplência e a forma de cura em mistura do anexo B (Dirick et al., 2017);
3. **cadastro imobiliário** — valor venal, área, uso e padrão construtivo —, com transformações como a alíquota efetiva (Abedin et al., 2021) e a direção já observada no IPTU brasileiro (Gobbo e Raiher, 2021; Gering et al., 2021);
4. **inadimplência da quadra no exercício anterior**, calculada com o histórico do item 1 e as quadras do GeoPalmas (Alm et al., 2016), sujeita aos testes de equidade;
5. **do pacote de dados brutos**, o setor e a quadra para a auditoria de equidade e para o item 4, e as séries de receita para calibrar o nível e vigiar a deriva — não as dimensões do Censo como atributo.

O pedido à Sefin tem amparo na execução de política pública e no cumprimento de obrigação legal (LGPD, arts. 7º, II e III, e 23), mas exige termo de cooperação, pseudonimização na origem, nenhum nome ou CPF fora da Sefin e relatório de impacto antes do primeiro treino com dados reais.

## Conclusão

Este anexo mostrou que o pacote de dados brutos não contém dimensões suficientes para um M1 ou um M2 eficientes. As dimensões que ele oferece são agregadas: na carteira de exemplo, as que ele poderia fornecer quase não preveem, e, na base do projeto, as do Censo só repetem a renda que o simulador usou, sem nenhum efeito no M2. O que torna os modelos eficientes é o histórico individual de pagamento e de dívida ativa, que só a Sefin tem; o pacote contribui com a geografia para medir a inadimplência da vizinhança e com as séries que ancoram o nível e revelam a deriva da arrecadação. A próxima melhoria do projeto, portanto, não depende de outra fonte pública, e sim de um acordo de dados com a Sefin.

A análise é reproduzida por `scripts/extrair_censo_domicilios_palmas.py` e `scripts/analisar_dimensoes_m1_m2.py`, com os resultados em `reports/sprint5/dimensoes/`. As referências citadas, com DOI conferido na agência de registro, estão em [REFERENCIAS.md](REFERENCIAS.md).
