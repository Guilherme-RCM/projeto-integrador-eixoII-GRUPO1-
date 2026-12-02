# Anexo B do RIA — Recuperação da dívida ativa: taxa real, cenário com respaldo e correlações válidas

> **Natureza deste anexo.** Este anexo nasceu como **cenário documentado** (ADR-ML-14), sem mudar a entrega oficial (pacote v2). Na alternativa 3, a regra dele foi adotada, com uma terceira dimensão — a desocupação do imóvel —, como regra de recuperação do pacote v3 (ADR-ML-15), cujos resultados estão no Model Card; os cenários abaixo continuam medidos com a base e o protocolo do v2. Os dados individuais seguem sintéticos; os dados reais usados aqui são agregados oficiais do município, sem nenhum dado pessoal.

## Introdução

Na entrega oficial, o Model Card declara o M2 inapto para decidir, porque a simulação da Sprint 3 dá a toda dívida inscrita a mesma chance de pagamento, 12% ao ano, e nenhum modelo pode distinguir devedores que o simulador tratou como iguais. Este anexo responde a duas perguntas que essa constatação deixou abertas. A primeira é se existe uma regra de recuperação com respaldo acadêmico e com nível ancorado em dado real de Palmas, sob a qual o M2 passaria a ter sinal. A segunda é se existem correlações válidas para prever os dois alvos do projeto — a inadimplência no próximo exercício e a recuperação da dívida em doze meses — na carteira sintética que a coordenação distribuiu. As duas respostas são positivas, mas com limites que o anexo declara antes de qualquer número.

## 1. A taxa real de recuperação de Palmas

A taxa real de recuperação da dívida ativa pode ser medida com duas fontes oficiais, porque uma dá o que foi recebido e a outra dá o estoque de onde o recebido saiu. O recebido de dívida ativa de IPTU, ISS e ITBI, com multas e juros, vem da série de receita da Sprint 3 (API da Prefeitura até 2017 e NUCLEOGOV desde 2019); o estoque de dívida ativa tributária no fim de cada ano vem do balanço patrimonial que o município declara ao Tesouro Nacional (SICONFI, Declaração de Contas Anuais, Anexo I-AB), coletado por `scripts/coletar_estoque_divida_ativa.py`. A taxa de cada ano é o recebido dividido pelo estoque no fim do ano anterior.

{{tab_indicador}}

Palmas recupera, em mediana, {{taxa_mediana}} do estoque por ano (entre {{taxa_min}} e {{taxa_max}} no período), um terço do que a premissa da Sprint 3 supõe para cada dívida. O pico de 2019 coincide com o maior recebimento da série e é compatível com programa de parcelamento incentivado; o recuo de 2024 e 2025 aparece nas duas fontes. Duas ressalvas limitam a leitura: o estoque reúne todos os tributos, sem separar o IPTU, e as taxas municipais não entram no recebido, o que subestima um pouco a taxa.

## 2. O que o fluxo de recebimentos não consegue dizer

O primeiro caminho tentado foi calibrar a regra só com a série de recebimentos, e ele falhou de modo instrutivo. O modelo de coortes de `scripts/calibrar_recuperacao.py` deriva a dívida inscrita a cada ano da arrecadação real do IPTU e das premissas da Sprint 3 e procura a fração das dívidas que um dia é paga (π) e a velocidade dos pagadores (λ). O ajuste foi para a borda dos limites, e o intervalo de 95% por bootstrap cobriu {{calib_pi_ic}} para π e {{calib_lam_ic}} para λ: os parâmetros **não são identificáveis**. A razão é econômica, e não numérica: o recebido de dívida ativa ficou quase estável enquanto o IPTU do exercício crescia, e um estoque antigo pagando devagar explica a série tão bem quanto qualquer outra combinação. Sem o estoque, o fluxo não basta; com o estoque da seção 1, a taxa média passa a ser observável.

## 3. Uma regra com respaldo: cura em mistura

A regra proposta separa duas perguntas que a taxa constante mistura: se a dívida um dia será paga e quando. No modelo de cura em mistura, uma parte dos devedores nunca paga, e os demais pagam ao longo do tempo; Dirick, Claeskens e Baesens (2017) mostraram, com dados reais de crédito, que esse modelo está entre os de melhor desempenho para o tempo até o evento, e Stepanova e Thomas (2002) dão a base dos riscos proporcionais. A consequência mais importante dessa forma não precisa ser imposta: como os que pagam saem do estoque primeiro, o estoque envelhecido fica cada vez mais concentrado em quem nunca paga, e a taxa agregada cai com a idade da dívida — o efeito da heterogeneidade descrito por Vaupel, Manton e Stallard (1979).

A chance de um dia pagar varia entre devedores conforme dois fatores com direção apoiada na literatura. O valor relativo do imóvel entra com efeito positivo, porque a inadimplência de IPTU é maior onde o valor venal médio é menor (Gobbo e Raiher, 2021) e o valor tributável e a localização do imóvel influenciam a inadimplência (Gering, Pinto e Vieira, 2021). O histórico de atrasos entra com efeito negativo, pela mesma persistência que a Sprint 3 já usa e que os modelos de crédito capturam com variáveis de comportamento. As magnitudes desses efeitos não estão na literatura acessível para Palmas e são premissas, testadas em dois níveis.

O nível da regra é ancorado na taxa real. Para cada valor de π, o script `scripts/cenario_recuperacao.py` procura o λ que faz o estoque simulado — construído com a história real das inscrições de IPTU de 2011 a 2025 — ter a mesma mediana de recuperação observada, e exige que o pagador típico pague antes da prescrição de cinco anos (CTN, art. 174). A varredura mostra que só uma faixa estreita de π é compatível com as duas condições:

{{tab_viavel}}

Só π entre {{faixa_pi}} é viável. Abaixo disso, nem pagadores instantâneos produzem a taxa real; acima, o pagador típico precisaria de mais de cinco anos. Sob as premissas da Sprint 3, portanto, **só cerca de um quarto a um terço da dívida inscrita de IPTU é recuperado algum dia**, e uma dívida recém-inscrita tem de {{primeiro_ano_min}} a {{primeiro_ano_max}} de chance de ser paga no primeiro ano — números que a lógica do método dos momentos (McFadden, 1989) permite extrair do dado oficial, mas que dependem das premissas declaradas.

## 4. O M2 sob a regra calibrada

O M2 foi treinado de novo em cinco cenários, com o mesmo protocolo da Sprint 5 e os beneficiários do IPTU Social fora; em cada um, só o pagamento das dívidas inscritas da base sintética foi refeito. As variáveis de entrada são as seis do pacote v2 — {{var_m2_lista_v2}} —, definidas e quantificadas na seção 2.1 do Model Card; o que muda entre os cenários é só a regra que gerou o desfecho, e não o que o modelo vê.

{{tab_cenarios}}

Três resultados se destacam. Primeiro, a estrutura sozinha, sem nenhuma heterogeneidade entre devedores, já dá sinal ao M2 (ROC-AUC de {{roc_estrutura}}), porque o modelo aprende o efeito da idade da dívida que a cura em mistura produz. Segundo, com heterogeneidade moderada o M2 chega a {{roc_moderado}} e, com a forte, a {{roc_forte}}, contra {{roc_oficial}} na regra oficial. Terceiro, a fila de cobrança continua concentrada nos setores de maior renda, porque o valor da dívida segue dominando a ordem; um M2 com sinal reduz, mas não elimina, a dependência do valor. A ressalva é a mesma de todo o projeto: o M2 aprende o que o cenário impõe, e só os pagamentos reais da Sefin dirão quanto dessa estrutura existe em Palmas.

## 5. Correlações válidas na carteira da coordenação

A coordenação distribuiu uma carteira sintética de {{cart_linhas}} contribuintes, gerada pelo `src/sintetico.py` da prova de conceito do PI2 e calibrada por agregados oficiais da Sefin, que traz os dois alvos do projeto. A pasta recebida (`DADOS SPRINT 3`) foi conferida antes do uso, e a avaliação de aptidão tem duas partes.

**A carteira está apta como dado da entrega, com condições.** O conteúdo é idêntico, valor a valor, à cópia do repositório da prova de conceito (a diferença de bytes é só o fim de linha); não há nulos nem linhas duplicadas, e as seis regras de consistência que o gerador implica têm {{cart_violacoes}} violações. Não há dado pessoal real. As condições de uso são: citar a procedência (`data/externo/carteira_contribuintes_coordenacao.procedencia.json`); declarar que os dados são sintéticos; retirar os {{cart_social}} beneficiários do IPTU Social das populações de modelagem (E3); não usar renda, setor ou distância ao centro como atributo; e declarar que a base é um retrato sem datas, o que impede validar no tempo. O pseudônimo dos contribuintes é o SHA-256 de um índice, sem segredo, e por isso reversível por quem conhece a regra: aceitável só porque os dados são sintéticos.

**O notebook `EDA_INADIMPLENTES.ipynb` não está apto como está.** Ele lê o arquivo por um caminho do Colab (`/content`), analisa só os primeiros 1.000 dos 20.000 registros, mantém os beneficiários do IPTU Social e os atributos proibidos sem discussão, converte categorias nominais em números e os plota como se fossem ordenados, traz comentários copiados de um tutorial sobre cancelamento de clientes ("Churn") e não registra nenhuma conclusão. A análise reprodutível que o substitui é `scripts/analisar_carteira_coordenacao.py`.

Uma correlação foi chamada de válida só se passasse em cinco filtros: significância depois da correção de Benjamini e Hochberg (1995); o mesmo sinal e significância em cada uma de cinco partes disjuntas da base; ausência de informação do futuro; uso permitido; e coerência com a literatura.

**Inadimplência no próximo exercício** ({{cart_pop_inad}} contribuintes, sem os beneficiários):

{{tab_corr_inad}}

**Recuperação da dívida em doze meses** ({{cart_pop_rec}} devedores, sem os beneficiários):

{{tab_corr_rec}}

Os modelos da carteira são regressões logísticas com padronização, treinadas com estas variáveis de entrada:

{{cart_variaveis}}

As correlações válidas sustentam modelos com sinal real fora da amostra: com só os atributos permitidos, a regressão logística chega a ROC-AUC de {{cart_roc_inad}} na inadimplência e de {{cart_roc_rec}} na recuperação, em validação cruzada estratificada de cinco dobras; incluir renda, setor e distância quase não muda o resultado ({{cart_roc_inad_proib}} e {{cart_roc_rec_proib}}). Na recuperação, a correlação mais forte é a idade da inadimplência, com sinal negativo, exatamente o efeito que a cura em mistura prevê (seção 3). Já as notificações não passam no filtro de estabilidade para a recuperação, embora a literatura mostre que a sanção comunicada aumenta o pagamento (Chirico, Inman e Loeffler, 2019): na carteira, a notificação cresce com o atraso e não age sobre o pagamento, e a correlação mede o histórico, e não o efeito da carta — um lembrete de que correlação válida para prever não é efeito causal. A OCDE recomenda justamente diferenciar devedores para escolher como garantir o pagamento (OECD, 2014), e é isso que um M2 com sinal permitiria.

## Conclusão

Este anexo mostrou que o M2 sem sinal da entrega oficial é consequência de uma premissa, e não do método. Com o estoque oficial do SICONFI, a taxa real de recuperação de Palmas ficou observável, perto de 4% ao ano; com a cura em mistura, a regra ganhou forma apoiada na literatura; e, com a taxa real e a prescrição, a fração da dívida inscrita que um dia é paga ficou restrita a cerca de um quarto a um terço. Sob essa regra, o M2 passa a ter sinal, e a carteira da coordenação confirma, por outro caminho, que a idade e o histórico da dívida são as correlações válidas mais fortes. A síntese é que a próxima melhoria do projeto não depende de outro algoritmo, e sim de dados reais de pagamento por inscrição, que só a Sefin tem e que precisam vir com base legal e termo de tratamento. Na alternativa 3, essa regra, acrescida da desocupação do imóvel, passou a gerar o desfecho do pacote v3, e o M2 chegou a ROC-AUC de {{roc_m2}} (Model Card, seção 9).

As referências citadas, com DOI conferido na agência de registro, estão em [REFERENCIAS.md](REFERENCIAS.md); a decisão está no ADR-ML-14 ([ADRs.md](ADRs.md)).
