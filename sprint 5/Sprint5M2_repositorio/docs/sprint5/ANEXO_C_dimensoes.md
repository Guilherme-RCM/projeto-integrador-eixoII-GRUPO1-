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
| IBGE: malha e Censo 2022 | malha dos setores; renda do responsável; demografia e alfabetização; domicílios (básico e partes 1 a 3); parentesco | setor censitário (683 setores com domicílios em Palmas) | 2022, um só retrato | pela localização do imóvel no setor | renda, idade, alfabetização, vacância, tipo de domicílio, saneamento, banheiros |
| IBGE: áreas de ponderação | três planilhas | área de ponderação | 2022 | só pelos microdados da amostra, que não estão no pacote | nenhuma, sem os microdados |

Três consequências decorrem desse inventário. A primeira é que faltam ao pacote todas as dimensões de cadastro e de histórico — valor venal, área, exercícios inadimplentes, dívida, parcelamentos, notificações —, justamente as que carregam o sinal na carteira de exemplo (seção 3). A segunda é que o Censo é um retrato único de 2022: para os exercícios anteriores, é informação posterior à decisão, e para os seguintes envelhece, como a metodologia da Sprint 4 já registrava. A terceira é que o sigilo estatístico do IBGE deixa lacunas: 1.298 células das tabelas de domicílio de Palmas vêm suprimidas, e por isso 35,4% dos créditos de teste ficam sem o indicador de banheiros e 27,5% sem o de esgoto. Há ainda um limite normativo: setor, renda e território são proibidos como atributo pelo protocolo, porque reconstroem a renda e levariam a cobrança a tratar bairros de modo desigual (RIA, seção 2); qualquer uso deles exige a análise de equidade antes.

## 2. Como cada dimensão foi analisada

O método segue o notebook de exemplo passo a passo, mas corrige quatro vícios que inflam ou distorcem o resultado. Primeiro, o notebook reamostra a base inteira com SMOTEN antes de separar treino e teste, de modo que pontos sintéticos do teste nascem de vizinhos do treino; aqui nada é reamostrado, e a AP e o MCC, que não dependem de balanceamento, completam a AUC. Segundo, o notebook usa só os 1.000 primeiros registros; aqui entra a base inteira. Terceiro, o notebook usa `divida_recuperada_12m`, que é outro desfecho, e `iptu_social` como atributos para prever a inadimplência; aqui um alvo não prevê o outro, e os beneficiários do IPTU Social ficam fora da modelagem (E3). Quarto, as métricas de teste do notebook trazem acurácia e recall iguais a zero ao lado de AUC de 0,68, sinal de erro na tradução dos rótulos, e a importância é medida pela acurácia num limiar fixo; aqui a importância é a queda da AUC quando a dimensão é embaralhada.

Para cada dimensão, o anexo mede o desempenho do modelo que só a usa e a queda de desempenho do modelo completo quando ela é embaralhada. O limiar de decisão é o de F1 máximo, como no pacote. Esse critério tem uma armadilha que o Model Card já descreveu (seção 8): quando o modelo não distingue as classes, o F1 máximo está em marcar todos, e o F1 parece razoável; por isso o MCC, que vale zero nesse caso, decide a leitura (Chicco e Jurman, 2020). As dimensões foram testadas em três bancadas:

1. **a carteira de exemplo da coordenação**, sintética e com os dois alvos, em validação cruzada estratificada de cinco dobras, porque a carteira não tem datas — 18.607 contribuintes para a inadimplência e 15.361 devedores para a recuperação;
2. **a base sintética do projeto**, com os setores reais de Palmas e a divisão temporal do protocolo (treino de 2021 a 2023, validação em 2024, teste em 2025), em que cada dimensão do pacote é acrescentada aos atributos do pacote v3;
3. **as séries reais do IPTU** no NUCLEOGOV, de 2019 a 2025.

## 3. Bancada 1: a carteira de exemplo

Na carteira de exemplo, as dimensões que o pacote poderia fornecer quase não preveem, e as que preveem não estão no pacote. As tabelas abaixo trazem, para cada dimensão, onde o dado existe, se está no pacote, se o protocolo permite usá-lo e quanto ela vale sozinha e dentro do modelo completo.

**Inadimplência no próximo exercício (análogo ao M1).**

| dimensão | onde o dado existe | no zip? | uso permitido? | AUC sozinha | MCC sozinha | queda de AUC ao permutar |
|---|---|---|---|---|---|---|
| `setor_urbano` | GeoPalmas e malha do IBGE | sim | não | 0,589 | 0,000 | — |
| `faixa_renda_setor` | Censo 2022, renda do responsável | sim | não | 0,588 | 0,000 | — |
| `distancia_centro_km` | geometria do GeoPalmas e do IBGE | sim | não | 0,585 | 0,014 | — |
| `tipo_imovel` | cadastro imobiliário (o zip só tem o uso da quadra) | parcial | sim | 0,509 | 0,000 | −0,000 |
| `area_construida_m2` | cadastro imobiliário | não | sim | 0,542 | 0,018 | 0,002 |
| `valor_venal` | cadastro imobiliário (planta de valores) | não | sim | 0,577 | 0,040 | 0,006 |
| `valor_iptu_anual` | lançamento do IPTU | não | sim | 0,568 | 0,037 | 0,001 |
| `aliquota_efetiva` | derivada: IPTU anual ÷ valor venal | não | sim | 0,522 | −0,007 | 0,002 |
| `exercicios_inadimplentes_5a` | histórico de pagamento (Sefin) | não | sim | 0,687 | 0,233 | 0,167 |
| `tempo_inadimplencia_dias` | dívida ativa (Sefin) | não | sim | 0,616 | 0,233 | 0,000 |
| `valor_divida_consolidada` | dívida ativa (Sefin) | não | sim | 0,609 | 0,234 | 0,000 |
| `qtd_parcelamentos_anteriores` | parcelamentos (Sefin) | não | sim | 0,555 | 0,000 | −0,000 |
| `parcelamento_rompido` | parcelamentos (Sefin) | não | sim | 0,541 | 0,000 | 0,010 |
| `qtd_notificacoes` | cobrança administrativa (Sefin) | não | sim | 0,602 | 0,000 | −0,000 |

**Recuperação da dívida em doze meses (análogo ao M2).**

| dimensão | onde o dado existe | no zip? | uso permitido? | AUC sozinha | MCC sozinha | queda de AUC ao permutar |
|---|---|---|---|---|---|---|
| `setor_urbano` | GeoPalmas e malha do IBGE | sim | não | 0,513 | 0,000 | — |
| `faixa_renda_setor` | Censo 2022, renda do responsável | sim | não | 0,509 | 0,000 | — |
| `distancia_centro_km` | geometria do GeoPalmas e do IBGE | sim | não | 0,515 | 0,000 | — |
| `tipo_imovel` | cadastro imobiliário (o zip só tem o uso da quadra) | parcial | sim | 0,504 | 0,000 | 0,001 |
| `area_construida_m2` | cadastro imobiliário | não | sim | 0,505 | 0,000 | 0,001 |
| `valor_venal` | cadastro imobiliário (planta de valores) | não | sim | 0,510 | −0,003 | 0,018 |
| `valor_iptu_anual` | lançamento do IPTU | não | sim | 0,513 | 0,011 | 0,016 |
| `aliquota_efetiva` | derivada: IPTU anual ÷ valor venal | não | sim | 0,507 | −0,008 | 0,002 |
| `exercicios_inadimplentes_5a` | histórico de pagamento (Sefin) | não | sim | 0,568 | 0,026 | 0,001 |
| `tempo_inadimplencia_dias` | dívida ativa (Sefin) | não | sim | 0,660 | 0,219 | 0,139 |
| `valor_divida_consolidada` | dívida ativa (Sefin) | não | sim | 0,554 | 0,003 | 0,008 |
| `qtd_parcelamentos_anteriores` | parcelamentos (Sefin) | não | sim | 0,530 | 0,000 | 0,020 |
| `parcelamento_rompido` | parcelamentos (Sefin) | não | sim | 0,519 | 0,000 | 0,019 |
| `qtd_notificacoes` | cobrança administrativa (Sefin) | não | sim | 0,511 | −0,004 | −0,000 |

**Grupos de dimensões — inadimplência.**

| grupo de dimensões | dimensões | AUC | AP | F1 | MCC | VP | FP | FN | VN |
|---|---|---|---|---|---|---|---|---|---|
| o que o zip fornece (setor, renda, distância) | 3 | 0,593 | 0,578 | 0,673 | 0,006 | 9.427 | 9.163 | 7 | 10 |
| cadastro imobiliário | 5 | 0,585 | 0,572 | 0,672 | 0,054 | 9.254 | 8.835 | 180 | 338 |
| histórico de pagamento e dívida | 6 | 0,698 | 0,698 | 0,696 | 0,254 | 8.291 | 6.109 | 1.143 | 3.064 |
| cadastro + histórico (todas as permitidas) | 11 | 0,707 | 0,707 | 0,697 | 0,264 | 8.215 | 5.914 | 1.219 | 3.259 |
| todas, com as proibidas | 14 | 0,709 | 0,709 | 0,697 | 0,255 | 8.338 | 6.168 | 1.096 | 3.005 |

**Grupos de dimensões — recuperação.**

| grupo de dimensões | dimensões | AUC | AP | F1 | MCC | VP | FP | FN | VN |
|---|---|---|---|---|---|---|---|---|---|
| o que o zip fornece (setor, renda, distância) | 3 | 0,518 | 0,535 | 0,680 | −0,006 | 7.911 | 7.437 | 8 | 5 |
| cadastro imobiliário | 5 | 0,513 | 0,523 | 0,680 | 0,001 | 7.917 | 7.440 | 2 | 2 |
| histórico de pagamento e dívida | 6 | 0,676 | 0,658 | 0,705 | 0,243 | 7.338 | 5.571 | 581 | 1.871 |
| cadastro + histórico (todas as permitidas) | 11 | 0,676 | 0,656 | 0,704 | 0,241 | 7.339 | 5.588 | 580 | 1.854 |
| todas, com as proibidas | 14 | 0,677 | 0,658 | 0,704 | 0,242 | 7.312 | 5.536 | 607 | 1.906 |

A leitura das tabelas leva a três constatações. Primeiro, o que o pacote pode fornecer — setor, renda e distância ao centro — chega a AUC de 0,593 na inadimplência e de 0,518 na recuperação, e no limiar de F1 máximo o modelo marca quase todos: só 10 contribuintes ficam sem marca na inadimplência, e o MCC é 0,006. Segundo, o histórico de pagamento e dívida, que só a Sefin tem, chega a 0,698 e 0,676, com MCC de 0,254 e 0,243; somar o cadastro leva a 0,707 e 0,676, e somar os atributos proibidos quase nada acrescenta. Terceiro, uma dimensão domina cada alvo: os exercícios inadimplentes nos últimos cinco anos na inadimplência (AUC de 0,687 sozinha; queda de 0,167 ao embaralhar) e o tempo de inadimplência na recuperação (0,660; queda de 0,139). É o que a literatura de inadimplência tributária encontra com dados reais: o histórico de pagamento do próprio contribuinte é o núcleo da previsão (Höglund, 2017). A alíquota efetiva, derivada do IPTU anual dividido pelo valor venal, ilustra o ganho que transformações de variáveis podem trazer (Abedin et al., 2021), mas pesa pouco nesta carteira (AUC de 0,522 sozinha). A ressalva é a mesma do anexo B: o gerador da carteira tem os pesos de cada dimensão escritos no código, e esses números mostram o que o mundo do exemplo recompensa, e não o que Palmas recompensaria.

## 4. Bancada 2: as dimensões do pacote na base do projeto

Na base sintética do projeto, as dimensões do Censo e das quadras melhoram pouco o M1, nada o M2, e o pouco que melhoram é a renda que o próprio simulador usou. A tabela acrescenta cada dimensão, uma de cada vez, aos atributos do pacote v3 e mede o desempenho no teste de 2025; as duas últimas linhas são controles, e não dimensões reais. O desenho não prejudica o Censo: se algo o favorece, é o treino, que usa o retrato de 2022 em exercícios anteriores à sua publicação.

| dimensão acrescentada | fonte | teste sem o dado | M1: AUC (variação) | M1: AP | M1: MCC | M2: AUC |
|---|---|---|---|---|---|---|
| atributos do pacote (referência) | histórico do imóvel (base sintética) | 0,0% | 0,7403 | 0,6024 | 0,381 | 0,6327 |
| `idade_mediana_setor` | Censo 2022: demografia e alfabetização | 0,0% | 0,7470 (+0,0067) | 0,6097 | 0,383 | 0,6327 |
| `proporcao_0_14_setor` | Censo 2022: demografia e alfabetização | 0,0% | 0,7446 (+0,0044) | 0,6117 | 0,381 | 0,6337 |
| `proporcao_60_mais_setor` | Censo 2022: demografia e alfabetização | 0,0% | 0,7406 (+0,0004) | 0,6023 | 0,386 | 0,6332 |
| `taxa_alfabetizacao_setor` | Censo 2022: demografia e alfabetização | 0,0% | 0,7497 (+0,0094) | 0,6138 | 0,382 | 0,6336 |
| `taxa_vacancia` | Censo 2022: características do domicílio | 0,0% | 0,7403 (+0,0000) | 0,6021 | 0,382 | 0,6324 |
| `taxa_uso_ocasional` | Censo 2022: características do domicílio | 0,0% | 0,7407 (+0,0004) | 0,6019 | 0,375 | 0,6326 |
| `media_moradores` | Censo 2022: características do domicílio | 0,0% | 0,7422 (+0,0019) | 0,6050 | 0,386 | 0,6326 |
| `prop_apartamento` | Censo 2022: características do domicílio | 8,4% | 0,7412 (+0,0009) | 0,6022 | 0,390 | 0,6326 |
| `prop_casa_condominio` | Censo 2022: características do domicílio | 12,6% | 0,7403 (+0,0000) | 0,6023 | 0,382 | 0,6330 |
| `prop_um_morador` | Censo 2022: características do domicílio | 0,3% | 0,7407 (+0,0004) | 0,6030 | 0,389 | 0,6324 |
| `prop_agua_rede` | Censo 2022: características do domicílio | 0,3% | 0,7403 (+0,0000) | 0,6024 | 0,381 | 0,6321 |
| `prop_esgoto_rede` | Censo 2022: características do domicílio | 27,5% | 0,7406 (+0,0003) | 0,6004 | 0,381 | 0,6325 |
| `prop_fossa_rudimentar` | Censo 2022: características do domicílio | 15,0% | 0,7408 (+0,0006) | 0,5999 | 0,403 | 0,6327 |
| `prop_lixo_coletado` | Censo 2022: características do domicílio | 23,3% | 0,7408 (+0,0005) | 0,6035 | 0,387 | 0,6323 |
| `prop_tres_banheiros` | Censo 2022: características do domicílio | 35,4% | 0,7462 (+0,0059) | 0,6075 | 0,382 | 0,6331 |
| `prop_sem_banheiro` | Censo 2022: características do domicílio | 2,6% | 0,7406 (+0,0003) | 0,6021 | 0,378 | 0,6327 |
| `renda_media` | Censo 2022: renda do responsável (proibida como atributo) | 0,0% | 0,7544 (+0,0141) | 0,6190 | 0,370 | 0,6332 |
| uso da quadra (GeoPalmas) | GeoPalmas: uso do solo da quadra | 0,0% | 0,7459 (+0,0056) | 0,6095 | 0,382 | 0,6326 |
| inadimplência da quadra no ano anterior | quadra do GeoPalmas + histórico dos vizinhos | 4,2% | 0,7551 (+0,0148) | 0,6187 | 0,404 | 0,6334 |
| todas as dimensões do Censo e da quadra | Censo 2022 e GeoPalmas | 74,7% | 0,7532 (+0,0129) | 0,6187 | 0,379 | 0,6317 |
| controle: renda usada pelo simulador (z_renda) | simulador da Sprint 3 (não é dado real) | 0,0% | 0,7560 (+0,0157) | 0,6224 | 0,377 | 0,6352 |
| controle: z_renda + todas as dimensões do Censo e da quadra | simulador + Censo e GeoPalmas | 74,7% | 0,7563 (+0,0160) | 0,6236 | 0,385 | 0,6318 |

A tabela sustenta três conclusões. A primeira é que nenhuma dimensão do Censo muda o M1 de patamar: a referência tem AUC de 0,740, a melhor dimensão do Censo, `taxa_alfabetizacao_setor`, chega a 0,750, a renda do responsável a 0,754 e todas as dimensões do Censo e da quadra juntas a 0,753, enquanto o MCC fica perto do da referência (0,381). A segunda é que esse ganho é circular: a renda que o simulador da Sprint 3 usou para gerar a inadimplência, sozinha, chega a 0,756, e somar a ela todas as dimensões do Censo e da quadra leva de 0,7560 a 0,7563, isto é, nada. As dimensões do Censo apenas reconstroem a variável que gerou o rótulo; numa base sintética, por construção, não há como medir o que elas valeriam em Palmas. A terceira é que nenhuma dimensão do pacote acrescenta sinal ao M2: sob a regra v3, a AUC fica entre 0,632 e 0,635 em todos os testes, porque a desocupação de cada imóvel, que a regra pondera, já está entre os atributos do M2, e as taxas de vacância do setor, de onde ela foi sorteada, nada acrescentam a ela.

Uma dimensão se destaca por outro motivo. A inadimplência da quadra no ano anterior — a parcela dos vizinhos de quadra que não pagou o IPTU anterior, sem contar o próprio imóvel — chega a AUC de 0,755 e ao maior MCC da tabela (0,404) sem usar renda: ela mede comportamento, e não condição social. A literatura registra esse efeito de vizinhança com dados reais, em que a inadimplência de um imóvel aumenta a dos imóveis próximos (Alm et al., 2016). O pacote, porém, só fornece a quadra; o comportamento dos vizinhos vem do histórico individual da Sefin. Como pode carregar a renda do bairro, essa dimensão precisaria passar pelos mesmos testes de equidade do RIA antes de qualquer uso.

## 5. Bancada 3: as séries reais do IPTU

As séries reais do município não distinguem contribuintes, mas mostram o nível e a deriva que qualquer modelo precisa respeitar. A tabela traz o IPTU de 2019 a 2025 no NUCLEOGOV.

| ano | IPTU arrecadado (R$ milhões) | orçado (R$ milhões) | arrecadado ÷ orçado | arrecadado até março | parcela da dívida ativa |
|---|---|---|---|---|---|
| 2019 | 95,0 | 67,3 | 141,2% | 32,2% | 47,9% |
| 2020 | 69,0 | 68,0 | 101,4% | 45,2% | 27,4% |
| 2021 | 78,9 | 72,0 | 109,6% | 36,9% | 32,2% |
| 2022 | 84,8 | 76,6 | 110,8% | 46,9% | 29,2% |
| 2023 | 103,3 | 86,1 | 119,9% | 44,9% | 34,3% |
| 2024 | 104,3 | 96,6 | 108,0% | 47,9% | 15,7% |
| 2025 | 111,3 | 112,2 | 99,1% | 44,7% | 15,8% |

Um valor anual é o mesmo para todos os créditos de um exercício, e por isso só desloca o nível do risco, como o Model Card mostrou para `exercicios_anteriores` (seção 2.3); com três anos de treino, nenhum modelo aprende o seu efeito. As séries servem a outros fins. Elas ancoram o nível da arrecadação — o IPTU arrecadado ficou entre 99,1% e 141,2% do orçado — e revelam a deriva que um M2 precisa vigiar: a parcela da dívida ativa no IPTU recebido caiu de 47,9% em 2019 para 15,8% em 2025, a mesma queda que a taxa real de recuperação mostrou no anexo B. Um M2 treinado antes de 2024 superestimaria a recuperação de hoje.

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
