# Model Card do sistema de priorização da dívida ativa de Palmas (pacote v3 — alternativa 3)

> **Natureza dos dados.** Os créditos, os imóveis e os devedores deste sistema são **sintéticos**, gerados sobre setores censitários reais de Palmas (Sprint 3). Nenhum número deste cartão descreve contribuinte real; os números mostram como o sistema se comporta, não como a cobrança se comportaria em Palmas.

> **Versão canônica adotada para a Defesa Final (`sprint5-v3`).** Este cartão documenta o pacote `v3`, em que o pagamento da dívida ativa segue uma regra de cura em mistura calibrada na taxa real de recuperação de Palmas e registrada antes do treino (ADR-ML-15; `configs/recuperacao_v3.yaml`). O M2 do `v3` aprende essa regra (ainda pendente de validação com pagamentos reais), enquanto o pacote `v2` permanece preservado em `models/sprint5/v2/` e `reports/sprint5/referencia_v2/` para comparação direta.

Este cartão documenta o pacote de modelos `{{versao}}` no formato proposto por Mitchell et al. (2019), para quem um modelo só pode ser usado com responsabilidade se vier acompanhado de quem o fez, para que serve, para que não serve, como foi avaliado e onde erra mais. O cartão tem duas camadas, porque tem dois públicos: a primeira, em linguagem simples, é para o contribuinte, o gestor e a banca; a segunda, técnica, é para quem vai auditar, manter ou contestar o modelo. As duas dizem a mesma coisa em níveis diferentes de detalhe, e nenhuma esconde o que a outra mostra.

## 1. Em linguagem simples

**O que o sistema faz.** O sistema estima, para cada crédito de IPTU, a chance de ele não ser pago até o vencimento (modelo M1) e ordena a carteira da dívida ativa para que o analista da Secretaria Municipal de Finanças saiba por onde começar o contato (lista de ação). Ele não cobra ninguém, não protesta título, não ajuíza execução e não decide nada sozinho: o painel apoia o analista, e a decisão continua humana.

**O que o sistema usa.** Para estimar a chance de não pagamento, o modelo M1 olha só para cinco informações do histórico fiscal do imóvel: se o IPTU do ano anterior foi pago até o vencimento, quantos IPTUs anteriores ficaram sem pagamento, quantos anos de IPTU o imóvel já tem, quantos débitos anteriores estavam em aberto em 1º de janeiro e quanto valia o IPTU anterior em comparação com o valor típico daquele ano. Para ordenar a dívida ativa, o modelo M2 olha há quanto tempo a dívida venceu, há quanto tempo foi inscrita, quanto ela vale em comparação com o valor típico do mesmo ano, quantas dívidas do imóvel estão inscritas e em aberto, quantos IPTUs do imóvel ficaram sem pagamento no vencimento, se o último IPTU vencido foi pago e se o imóvel está sem morador permanente (vago ou de uso ocasional). A seção 2 define cada uma dessas informações, mostra quanto ela pesa no resultado e lista o que o modelo não vê.

**O que o sistema não faz.** O sistema não sabe a renda, a idade, a cor, o sexo nem a condição de saúde de ninguém, porque esses dados não entram no modelo. Ele também não acerta sempre: no teste de 2025, {{acc_m1}} dos créditos foram classificados corretamente, o que significa que quase três em cada dez classificações estavam erradas. Por isso o resultado é um ponto de partida para o analista, nunca uma conclusão sobre a pessoa.

**Quem está protegido.** Os beneficiários da isenção de IPTU prevista no art. 20, II, do Código Tributário de Palmas — idosos com mais de 65 anos, aposentados, pensionistas e deficientes físicos incapacitados para o trabalho, com único imóvel e renda de até dois salários mínimos — ficam fora do sistema. Os dados deles não treinam o modelo, não recebem pontuação e não aparecem na lista; o painel só recebe a contagem dos excluídos ({{benef}} imóveis no cadastro sintético), nunca a lista de nomes ou de imóveis.

**Onde o sistema erra mais.** O modelo M1 marca como provável inadimplente {{vezes_sel_m1}} vezes mais créditos nos setores de menor renda do que nos de maior renda, e, entre os contribuintes que de fato pagaram, marca por engano {{vezes_fpr_m1}} vezes mais nos setores mais pobres. A fila de cobrança faz o contrário, porque é ordenada pelo valor esperado — o valor da dívida vezes a chance de pagamento prevista pelo M2, que é maior nos setores de maior renda —: esses setores aparecem {{vezes_lista}} vezes mais no topo. A seção 8 explica de onde vêm essas diferenças, e o Relatório de Impacto Algorítmico (RIA) discute o que fazer com elas.

**Como contestar.** Quem se sentir prejudicado pode pedir à Prefeitura a explicação dos critérios usados e a revisão da decisão (LGPD, art. 20) pelo canal indicado na seção 10. A revisão é feita por servidor, que pode corrigir dado errado — por exemplo, um pagamento que não foi registrado — e desfazer a priorização.

## 2. Detalhes do modelo

O pacote `{{versao}}` reúne dois modelos treinados pelo mesmo protocolo pré-especificado (`configs/sprint5_v3.yaml`, SHA-256 `{{protocolo_sha}}`…). Ele difere do pacote v1 da Sprint 4 em duas decisões, ambas registradas antes do treino. A primeira, herdada do v2 oficial, retira os imóveis dos beneficiários do IPTU Social da base **antes** do treino e da pontuação (documento E3). A segunda, própria desta alternativa, muda a regra que gerou o desfecho do M2: o pagamento da dívida inscrita passa a seguir a cura em mistura do anexo B, calibrada na taxa real de Palmas, com três dimensões na chance de um dia pagar — o valor do imóvel, o histórico de atrasos e a desocupação do imóvel —, e o M2 ganha o atributo que registra essa desocupação (ADR-ML-15). O M1, as janelas, as grades e a semente continuam os do v2.

| item | M1 — inadimplência no vencimento | M2 — recuperação em 365 dias |
|---|---|---|
| pergunta | o IPTU do exercício ficará sem pagamento até o vencimento? | o crédito inscrito será pago integralmente em até 365 dias? |
| família escolhida | regressão logística (C = {{c_m1}}), a mais simples entre as empatadas na validação | regressão logística (C = {{c_m2}}); melhora o Brier do teste em {{m2_ganho_brier}} sobre prever a média |
| limiar de decisão | {{limiar_m1}} (F1 máximo na validação) | {{limiar_m2}} |
| treino / teste | {{n_treino_m1}} / {{n_teste_m1}} créditos | {{n_treino_m2}} / {{n_teste_m2}} créditos |
| SHA-256 do modelo | `{{sha_m1}}…` | `{{sha_m2}}…` |

O treino foi executado na rodada `{{execucao}}`, com o código do commit `{{commit}}` e a árvore sem alterações pendentes, e os dois modelos são carregados só por uma função que confere o hash e a versão do scikit-learn antes de abrir o arquivo. A equipe é o Grupo 1 do Projeto Integrador 2 (UFT/BIINAR, Eixo II); o modelo é um protótipo acadêmico, sem licença de uso em produção, e o controlador hipotético dos dados é a Prefeitura de Palmas, por meio da Secretaria Municipal de Finanças (Sefin).

### 2.1 Variáveis usadas para treinar: o que o modelo vê

Os dois modelos veem pouco, e de propósito: só variáveis do histórico fiscal do imóvel — e, no M2 do v3, a desocupação registrada no cadastro —, recalculadas na data da decisão (t0) a partir de eventos já ocorridos, porque um modelo que usasse informação posterior à decisão acertaria no teste e erraria no uso (Sprint 4, E1). O alvo do M1 é 1 quando o IPTU do exercício fica sem pagamento até o vencimento de 10/03; o do M2 é 1 quando a dívida inscrita e aberta em t0 é paga integralmente nos 365 dias seguintes. Nos dois casos, a população de treino exclui os imóveis dos beneficiários do IPTU Social.

As tabelas desta seção e da seguinte são geradas do próprio pacote treinado, e não escritas à mão, para que não possam listar uma variável que o modelo não usa nem omitir uma que ele usa. O script `scripts/dicionario_variaveis_sprint5.py` lê no pacote a lista e a ordem das variáveis, os valores de imputação, a padronização e os pesos, refaz os conjuntos de treino e de teste pelo protocolo e grava o resultado em `reports/sprint5/variaveis/`; o gerador deste documento recusa-se a publicá-lo se a lista divergir do contrato do pacote. Para cada modelo, a primeira tabela diz o que cada variável mede e como é calculada em t0, e a segunda mostra os valores que ela assumiu no treino e no teste.

**M1 — inadimplência no vencimento** ({{n_treino_m1}} créditos de treino, dos exercícios de 2021 a 2023, e {{n_teste_m1}} de teste, do exercício de 2025; t0 = 1º de janeiro do exercício).

{{tab_var_def_m1}}

{{tab_var_val_m1}}

**M2 — recuperação em 365 dias** ({{n_treino_m2}} créditos de treino, inscritos e abertos nas fotografias de {{fotos_treino_m2}}, e {{n_teste_m2}} de teste, da fotografia de {{foto_teste_m2}}; t0 = data da fotografia).

{{tab_var_def_m2}}

{{tab_var_val_m2}}

### 2.2 Como as variáveis entram no modelo

Cada variável passa pelo mesmo caminho, gravado dentro do pacote, e por isso a probabilidade prevista para qualquer crédito pode ser refeita com as tabelas desta seção. Primeiro, o dado ausente recebe a mediana do treino, e a variável que teve ausência no treino ganha um indicador de ausência, que vale 1 quando o dado falta. Depois, cada coluna é padronizada com a média e o desvio do treino. Em seguida, a regressão logística com penalização L2 (C = {{c_m1}} no M1 e {{c_m2}} no M2) soma ao intercepto as colunas padronizadas, cada uma multiplicada pelo seu peso: logito(p) = intercepto + Σ peso × (x − média) ÷ desvio. Por fim, o limiar fixo, escolhido pelo F1 máximo na validação ({{limiar_m1}} no M1 e {{limiar_m2}} no M2), separa marcados de não marcados. Nada é reajustado na pontuação: o lote só chama a previsão do pacote conferido por hash.

Os pesos e as contribuições das tabelas abaixo estão em log-chance, a escala em que a regressão logística soma os efeitos. Um peso de +0,5 por desvio-padrão, por exemplo, multiplica a chance do desfecho (a inadimplência no M1, o pagamento no M2) por cerca de 1,65 a cada desvio a mais. A contribuição de uma coluna num crédito é o peso vezes a distância, em desvios, entre o valor do crédito e a média do treino; é a mesma decomposição exata que a explicação do RIA usa (seção 3.2), e por isso, quando o peso é positivo, a contribuição é negativa abaixo da média e positiva acima dela. A coluna "contribuição no teste" mostra o intervalo dessas contribuições nos créditos de teste, isto é, quanto cada coluna de fato moveu a probabilidade prevista. Na coluna "efeito", "quase nulo" quer dizer peso abaixo de 0,05 de log-chance por desvio-padrão, de modo que um desvio a mais muda a chance do desfecho em cerca de 5% ou menos; mesmo assim, uma coluna de peso quase nulo pode mover a probabilidade nos valores extremos, e a contribuição no teste mostra quanto.

**M1 — parâmetros.**

{{tab_var_par_m1}}

O intercepto do M1 é {{b0_m1}} de log-chance, o que corresponde a {{b0_m1_p}} de probabilidade de inadimplência para um crédito com todas as colunas na média do treino.

**M2 — parâmetros.**

{{tab_var_par_m2}}

O intercepto do M2 é {{b0_m2}} de log-chance, o que corresponde a {{b0_m2_p}} de probabilidade de pagamento em 365 dias para um crédito com todas as colunas na média do treino.

A ausência de dado só ocorre no M1, e só no primeiro ano da base. Um terço das linhas de treino ({{var_ausente_m1}}, o exercício de 2021) não tem exercício anterior; nelas, `inadimplente_exercicio_anterior` recebe {{aus_ant}}, `valor_relativo_anterior` recebe {{aus_val}}, e os dois indicadores registram a falta, com peso quase nulo. No teste, nenhum crédito tem dado ausente, porque todo imóvel já tem exercício anterior; os indicadores valem 0 para todos e deslocam o risco de todos os créditos em {{c_ind}} de log-chance cada um.

### 2.3 O que as tabelas revelam: quatro avisos

As tabelas revelam quatro propriedades do modelo que quem o usa precisa conhecer, porque nenhuma delas aparece nas métricas de desempenho.

**O risco do M1 depende sobretudo de duas variáveis, e uma delas carrega a renda.** A variável de maior peso é `inadimplente_exercicio_anterior`, cuja contribuição é de {{c_ant_max}} de log-chance quando o IPTU do ano anterior ficou sem pagamento e de {{c_ant_min}} quando foi pago. A segunda é `valor_relativo_anterior`, com sinal negativo: quanto menor o IPTU anterior em relação à mediana do ano, maior o risco. A forma linear dá a essa variável o maior alcance do modelo; em 90% dos créditos de teste, a contribuição dela fica entre {{c_val_p05}} e {{c_val_p95}}, mas, nos imóveis de valor extremo, chega a {{c_val_min}}, o que leva a probabilidade para perto de zero. É por essa variável que a renda, proibida como atributo, volta ao modelo: o valor relativo separa os créditos do Q1 dos do Q5 com AUC de {{auc_proxy}} (RIA, seção 2.5).

**`exercicios_anteriores` mede o ano, e não o histórico do imóvel.** Na base sintética, todo imóvel tem IPTU desde 2021; por isso, a variável assume um único valor em cada exercício de treino — 0 em 2021, 1 em 2022 e 2 em 2023 — e vale 4 em todos os créditos do teste. O peso que ela recebeu capta, portanto, a diferença de inadimplência entre os anos de treino, e não entre imóveis. No teste, a contribuição é a mesma para todos os créditos ({{c_exe}} de log-chance): ela desloca o nível do risco, e com ele o número de créditos que passam do limiar, mas não muda a ordem da fila. Numa base real, em que os imóveis entram no cadastro em anos diferentes, a variável voltaria a distinguir imóveis, e o próximo treino precisaria reavaliá-la.

**O teste traz históricos mais longos do que os vistos no treino.** Como o treino termina em 2023, nenhum crédito de treino tinha mais de duas inadimplências anteriores; no teste de 2025, `inadimplencias_anteriores` passa de 2 em {{fora_inad}} dos créditos e chega a {{max_inad_teste}}. Nessa faixa, o modelo estende em linha reta, na escala da log-chance, uma relação que só aprendeu até 2, e a contribuição da variável chega a {{c_inad_max}}; `debitos_abertos_t0` também sai da faixa do treino ({{fora_deb}} dos créditos), mas com peso quase nulo. As métricas da seção 8 já incluem esse efeito, porque o teste é o próprio exercício de 2025; a extrapolação foi, portanto, medida, e não apenas suposta.

**O M2 aprende sobretudo a desocupação, e quase nada da idade da dívida.** O maior peso do M2 é o de `imovel_desocupado` ({{c_desoc}} de log-chance por desvio-padrão), com o sinal da regra que gerou o desfecho: o imóvel sem morador permanente tem menos chance de um dia pagar. A idade da dívida, porém, quase não pesa ({{c_idade}}), embora a regra faça a chance de pagar cair com o tempo, porque os pagadores saem do estoque primeiro. A razão está no desenho do treino: as fotografias de treino só têm dívidas de {{idade_min}} a {{idade_max}} dias, e o efeito da idade aparece nas dívidas mais velhas, que só o teste traz — até {{idade_teste_max}} dias, com {{fora_idade}} dos créditos fora da faixa do treino. Em 90% dos créditos de teste, a probabilidade prevista fica entre {{m2_p05}} e {{m2_p95}}; a seção 9 discute o que esse sinal permite e o que não permite.

### 2.4 O que o modelo não vê

O modelo só recebe as colunas da lista autorizada do protocolo, e duas travas no código garantem isso. A função `dados.matriz` (`pipeline/ml/dados.py`), que monta a entrada do modelo no treino e na pontuação, interrompe a execução se uma coluna da lista `PROIBIDAS` entrar na lista autorizada; além disso, `inferencia.validar` bloqueia o lote se a fotografia trouxer qualquer coluna fora do contrato do pacote. A lista proibida reúne cinco grupos, cada um com um motivo:

{{lista_nao_vistas}}

O setor, a região e o quintil de renda ficam guardados ao lado das previsões só para medir a equidade (seção 8 e RIA), e nunca entram no cálculo do risco.

## 3. Uso pretendido e usos proibidos

**Uso pretendido.** O uso pretendido é apoiar o analista da Sefin a decidir a ordem e a forma do contato com os devedores da dívida ativa, sempre com revisão humana, porque a lei obriga a constituir e a arrecadar o crédito tributário (CTN, art. 142; LRF, art. 11), mas não autoriza tratar o contribuinte de modo discriminatório (LGPD, art. 6º, IX). O modelo M1 serve ao planejamento (mapa de risco por setor e preparo de campanhas antes do vencimento), e a lista de ação serve à rotina de contato; os dois aparecem no painel Qt, que mostra os critérios de cada posição.

**Usos proibidos.** São proibidos, por desenho e por regra, os usos que transformariam um apoio à decisão em decisão sobre a pessoa ou que desviariam os dados da finalidade tributária (LGPD, art. 6º, I):

- decidir automaticamente, sem revisão de servidor, qualquer medida contra o contribuinte (protesto, inscrição em cadastro de inadimplentes, ajuizamento, bloqueio);
- usar o score para negar ou condicionar serviço público, benefício social, crédito, emprego ou qualquer finalidade alheia à cobrança tributária;
- reidentificar devedores a partir dos pseudônimos ou cruzar o score com outras bases sem nova avaliação de impacto;
- pontuar beneficiários do IPTU Social, ou usar a renda do setor, a região ou o setor como atributo do modelo;
- usar o M2 para decidir quem deixa de ser cobrado: ele aprendeu uma regra imposta, não validada com pagamentos reais, e prevê mais pagamento nos setores de maior renda (seção 9);
- usar o sistema com dados reais antes de refazer a avaliação de equidade, a calibração e este cartão sobre esses dados.

## 4. Fatores relevantes

Os fatores que mais importam para a avaliação são os grupos sobre os quais o erro do modelo pode cair de forma desigual, porque o dano de uma cobrança indevida não é igual para todos. Como a base não tem renda, idade, cor ou sexo das pessoas — e não deve ter —, os grupos avaliados são territoriais: o **quintil de renda do setor censitário** (Q1 é o quinto de setores com menor renda média no Censo 2022; Q5, o de maior renda), a **região** do GeoPalmas e o próprio **setor censitário**. Essa escolha tem um limite que o cartão declara desde já: a renda do setor não é a renda da pessoa, e conclusões sobre indivíduos a partir de médias de área cometem a falácia ecológica (Robinson, 1950).

Outro fator relevante é a origem dos dados. A inadimplência sintética foi gerada na Sprint 3 com um gradiente de renda deliberado (quanto menor a renda do setor, maior a chance simulada de atraso), e por isso parte das diferenças entre quintis mede o próprio simulador, e não apenas o modelo (seção 8).

## 5. Métricas

As métricas foram escolhidas pelo que a decisão precisa, e não pelo que parece melhor. Para o M1, a métrica principal é a *average precision* (AP), que resume a precisão ao longo de toda a lista ordenada por risco e por isso combina com uma fila de trabalho; ela vem com intervalo de 95% por bootstrap de imóveis. O Brier mede a qualidade da probabilidade (quanto menor, melhor), e a precisão e o recall no limiar dizem quantos dos marcados de fato não pagaram e quantos dos que não pagaram foram marcados. Para os grupos, o cartão usa os dois testes que o enunciado exige — **paridade demográfica** (taxa de marcados por grupo) e **igualdade de oportunidade** (recall por grupo; Hardt et al., 2016) — e acrescenta a **taxa de falsos positivos**, porque numa cobrança o dano recai sobre quem pagaria e foi marcado (Chouldechova, 2017). Como a acurácia e o F1 podem parecer bons sem nenhum poder de distinção quando as classes são desbalanceadas, o cartão publica também a matriz de confusão completa e o coeficiente de correlação de Matthews (MCC), que usa as quatro células da matriz, vai de −1 a +1 e vale 0 para qualquer regra que não distingue as classes (Matthews, 1975; Chicco e Jurman, 2020); os números estão na seção 8.

## 6. Dados de avaliação

A avaliação usa o exercício de 2025 como teste, separado no tempo do treino (2021 a 2023) e da validação (2024), porque um modelo de cobrança é usado sobre o futuro, e avaliá-lo com dados do mesmo período do treino superestimaria o acerto. O teste do M1 tem {{n_teste_m1}} créditos, já sem os beneficiários protegidos; o do M2 tem {{n_teste_m2}} créditos da fotografia de 31/07/2025. O teste foi usado uma única vez, depois de todas as escolhas.

## 7. Dados de treino e sub-representações

O M1 foi treinado com {{n_treino_m1}} créditos de 2021 a 2023, isto é, os créditos do v1 menos os dos {{benef}} imóveis protegidos. A exclusão não pesa igualmente sobre os grupos, e o cartão registra isso como sub-representação: no cadastro sintético, {{cad_q1}} dos imóveis do Q1 são de beneficiários, contra {{cad_q5}} no Q5, de modo que o modelo aprende sobre um Q1 sem os seus contribuintes mais vulneráveis — o que é correto, porque esse é exatamente o Q1 que ele vai pontuar. Além disso, {{setores_sem_suporte}} setores têm menos de 30 créditos no teste e ficam fora das comparações por setor, por falta de suporte estatístico.

A base de treino não contém dado pessoal real. Os imóveis e devedores são sintéticos ("1 imóvel = 1 devedor sintético"), os setores e suas rendas vêm do Censo 2022, e a documentação da origem e dos limites da base segue a lógica das *datasheets* (Gebru et al., 2021).

## 8. Análises quantitativas

O M1 do v3 ordena os créditos como o do v2 oficial e quase como o do v1, o que mostra que retirar os beneficiários protegidos não custou acurácia ao sistema: a AP passou de {{ap_v1}} no v1 para {{ap_m1}} (IC 95% {{ap_m1_ic}}), igual à do v2 ({{s8_ap_v2}}) até a terceira casa, e o ROC-AUC, de {{roc_v1}} para {{roc_m1}}. Entre os 10% de créditos de maior risco previsto, {{prec_topo10}} de fato não foram pagos no vencimento, contra uma prevalência de {{prev_m1}} no teste. As medidas no limiar, porém, mudaram um pouco em relação ao v2, e o parágrafo depois da tabela explica por quê.

{{tabela_metricas}}

**Por que as medidas no limiar mudaram.** Entre o v2 e o v3 mudou o corte, e não a ordem. O rótulo do M1 é o mesmo nas duas bases, crédito a crédito, porque a regra v3 só altera quais dívidas inscritas são pagas depois da inscrição; das cinco entradas do M1, só `debitos_abertos_t0` depende disso, e o seu peso, que já era quase nulo no v2, ficou negativo no v3 ({{s8_coef_debitos}} de log-chance por desvio; RIA, seção 3.4). O retreino deslocou, portanto, os escores muito pouco. Como o limiar é o de F1 máximo na validação, e a curva de F1 é quase plana perto do máximo — na validação do v3, o F1 vale {{s8_f1_val_v3}} no corte escolhido e {{s8_f1_val_v2}} no corte do v2 —, esse deslocamento mínimo bastou para baixar o corte de {{s8_limiar_v2}} para {{limiar_m1}}. Com o corte mais baixo, o M1 marca {{s8_marcados_dif}} créditos a mais no teste ({{s8_marcados_v3}} contra {{s8_marcados_v2}}): o recall sobe de {{s8_rec_v2}} para {{rec_m1}}, a precisão cai de {{s8_prec_v2}} para {{prec_m1}}, e o MCC passa de {{s8_mcc_v2}} para {{s8_mcc_v3}}. O deslocamento também pesa na equidade, porque os falsos positivos do Q1 sobem de {{s8_fpr_q1_v2}} para {{s8_fpr_q1_v3}}, e o Q1 passa a ser marcado {{s8_vezes_v3}} vezes mais que o Q5, contra {{s8_vezes_v2}} vezes no v2 (RIA, seção 2.2). Os números do M1 desta alternativa, por isso, não devem ser misturados com os do v2 oficial, embora o modelo seja, na prática, o mesmo.

**Matriz de confusão e medidas no limiar (teste).** A matriz de confusão mostra, em números absolutos, os acertos e os dois tipos de erro de cada modelo no limiar fixo do pacote, e as medidas da tabela seguinte derivam dela ou da ordem dos escores. Ao lado de cada medida está o valor que se obtém sem modelo — por acaso, prevendo a média do treino, marcando todos ou não marcando ninguém —, porque uma medida só diz algo quando comparada com essa referência. Os intervalos de 95% vêm do mesmo bootstrap de imóveis da métrica principal, com a semente e as {{desemp_reamostras}} reamostras do protocolo.

{{tab_confusao_m1}}

{{tab_confusao_m2}}

{{tab_desempenho}}

A tabela confirma, por outro caminho, o que as seções anteriores mostraram. O M1 acerta {{desemp_acc_m1}} dos créditos, mas esse número engana se lido sozinho, porque não marcar ninguém já acertaria {{desemp_ninguem_m1}}; o MCC de {{desemp_mcc_m1}} (IC 95% {{desemp_mcc_m1_ic}}) e a acurácia balanceada de {{desemp_bal_m1}} medem o ganho real, bem acima do acaso e longe do acerto perfeito. Os dois erros do M1 têm custos diferentes: {{desemp_fp_m1}} contribuintes que pagaram foram marcados ({{desemp_fpr_m1}} dos que pagaram), e {{desemp_fn_m1}} inadimplentes passaram sem marca ({{desemp_fnr_m1}} dos inadimplentes). O M2, por sua vez, marca {{desemp_marcados_m2}} da carteira como provável pagadora e acerta mais do que o acaso: a precisão de {{desemp_prec_m2}} supera a prevalência de {{desemp_prev_m2}}, o F1 de {{desemp_f1_m2}} supera o de marcar todos ({{desemp_f1_todos_m2}}), e o MCC é {{desemp_mcc_m2}} (IC 95% {{desemp_mcc_m2_ic}}) — pequeno, mas com intervalo inteiro acima de zero —, com acurácia balanceada de {{desemp_bal_m2}}. O ganho é modesto, e a acurácia de {{desemp_acc_m2}} fica abaixo dos {{desemp_ninguem_m2}} de não marcar ninguém, porque quem paga é raro; por isso a seção 9 limita o uso do M2 à ordem do contato, sempre com revisão humana.

**Por quintil de renda do setor (M1, teste de 2025).** A tabela mostra o que o modelo faz com cada grupo; os intervalos de 95% são de Wilson (Brown et al., 2001).

{{tabela_m1_quintis}}

A leitura da tabela leva a três constatações. Primeiro, a paridade demográfica não se sustenta: o Q1 tem {{m1_sel_q1}} de créditos marcados, e o Q5, {{m1_sel_q5}}, uma razão de {{razao_sel_m1}} (IC 95% {{razao_sel_m1_ic}}), muito abaixo do sinal de alerta de 0,8. Segundo, a igualdade de oportunidade também falha, mas no sentido oposto ao que se esperaria de um viés contra os pobres: o modelo encontra {{m1_tpr_q1}} dos inadimplentes do Q1 e só {{m1_tpr_q5}} dos inadimplentes do Q5, ou seja, deixa escapar a maior parte dos devedores de setores ricos. Terceiro, o erro que mais pesa sobre o cidadão — ser marcado e mesmo assim pagar — atinge {{m1_fpr_q1}} dos bons pagadores do Q1 e {{m1_fpr_q5}} dos do Q5.

**Na fila de cobrança.** A lista de ação real (os 10% de devedores com maior valor esperado) inverte o sentido da disparidade, e mais do que no v2: o Q5 aparece {{vezes_lista}} vezes mais que o Q1 ({{lista_sel_q5}} contra {{lista_sel_q1}}), contra {{vezes_lista_v2}} vezes no v2. A razão foi medida: a ordem da fila ainda acompanha sobretudo o valor da dívida (correlação de Spearman de {{lista_spearman}}, contra {{lista_spearman_v2}} no v2), mas agora o M2 também pesa, e ele prevê mais pagamento nos setores de maior renda, porque a regra que gerou o desfecho faz o imóvel de maior valor e ocupado pagar mais.

**Por que as diferenças existem.** As diferenças do M1 têm três origens que o RIA discute com dados: o gradiente de renda posto no simulador da Sprint 3; a diferença real de prevalência entre os grupos, que torna impossível igualar ao mesmo tempo a calibração e as taxas de erro (Kleinberg et al., 2017); e um atributo autorizado — o valor do IPTU anterior em relação à mediana — que separa o Q1 do Q5 com AUC de {{auc_valor_rel}}, isto é, carrega quase toda a renda que o protocolo proibiu como atributo (Barocas e Selbst, 2016).

## 9. O M2 sob a regra de cura em mistura: sinal modesto, uso restrito

O M2 do pacote v3 distingue devedores, mas pouco: o ROC-AUC no teste é {{roc_m2}} (IC 95% {{roc_m2_ic}}), contra {{roc_m2_v2}} no v2 oficial, e o Brier melhora {{m2_ganho_brier}} sobre prever a média. O sinal vem da regra registrada antes do treino (`configs/recuperacao_v3.yaml`): só uma parte das dívidas inscritas é paga algum dia (π médio de {{v3_pi}}), metade dos que pagam leva mais de {{v3_mediana_anos}} anos para pagar, e a chance de um dia pagar depende do valor do imóvel, do histórico de atrasos e da desocupação. A ideia de que parte dos devedores nunca paga não é suposição de ocasião: é a estrutura dos modelos de cura em mistura (Farewell, 1982; Amico e Van Keilegom, 2018), que a literatura de crédito usa para separar se e quando o evento ocorre (Tong, Mues e Thomas, 2012). A desocupação, dimensão nova, apoia-se no estudo de Alm, Hodge, Sands e Skidmore (2014), que encontrou mais inadimplência de imposto predial em imóveis não ocupados pelo dono, e na teoria de O'Flaherty (1990), para quem multa baixa e cobrança lenta tornam racional esperar e levam ao abandono. No M2, ela vale por si — sem o atributo, o ROC-AUC cai para {{roc_sem_desoc}} —, o que mostra o valor de o cadastro registrar a ocupação do imóvel, como a literatura sobre cobrança observa para a informação produzida sobre o devedor (Kriebel e Yam, 2020).

Dois limites permanecem. O primeiro é de validade: o M2 aprende o que a regra impõe, e as magnitudes dos efeitos são premissas; só os pagamentos reais da Sefin dirão quanto dessa estrutura existe em Palmas, e por isso o M2 não decide nada sobre cidadãos reais. O segundo é de equidade: com sinal, o M2 prevê mais pagamento nos setores ricos — marca como prováveis pagadores {{m2_sel_q5}} dos créditos do Q5 e {{m2_sel_q1}} dos do Q1, uma razão de paridade de {{m2_razao}} —, e a fila se concentra ainda mais neles. Se a fila orientar o contato, a Sefin precisa garantir cobertura mínima em todos os setores, para que as dívidas dos setores pobres não prescrevam sem contato (RIA, seção 2.4).

## 10. Considerações éticas, recomendações e contato

**IPTU Social.** A exclusão dos beneficiários é implementada numa porta única, que falha de forma segura (sem cadastro válido, nada é treinado nem publicado), e é comprovada por testes automatizados (documento E3). O sistema de cobrança não recebe o motivo da isenção, porque a deficiência é dado sensível (LGPD, art. 5º, II) e a cobrança não precisa dele (art. 6º, III).

**Recomendações.** O cartão recomenda: (a) usar o M1 só com revisão humana e com ação graduada — risco alto em setor de baixa renda leva primeiro a contato e oferta de parcelamento, não a medida restritiva; (b) não usar o M2 para decidir até que haja dado real de recuperação e, se ele orientar a ordem do contato, garantir cobertura mínima da fila em todos os setores; (c) refazer este cartão e o RIA antes de qualquer uso com dados reais; (d) auditar a equidade a cada trimestre, com os mesmos testes e o gatilho de suspensão definido no RIA; (e) tratar o valor relativo do imóvel como possível intermediário da renda e reavaliar a sua permanência no modelo.

**Contato para contestação.** O titular pode pedir confirmação do tratamento, acesso aos dados, correção (LGPD, art. 18) e a revisão da decisão automatizada, com a explicação dos critérios (art. 20, *caput* e § 1º).

- **Canal proposto para homologação municipal:** Ouvidoria Geral do Município e Encarregado pelo Tratamento de Dados Pessoais (DPO) da Sefin Palmas, com atendimento presencial gratuito nas unidades do Resolve Palmas (neste protótipo acadêmico, apontamentos e auditorias são registrados nas *Issues* do repositório oficial do Grupo 1 no GitHub). O encarregado é o elo entre o titular, o controlador e a ANPD (LGPD, art. 41).
- **Fluxo proposto:** o pedido gera protocolo; o analista anexa a carta de explicação gerada pelo sistema (RIA, seção 3); um servidor diferente do que fez o contato revisa os dados e a decisão; a resposta vai ao titular em até 15 dias (prazo usado por analogia ao art. 19, II, da LGPD); enquanto houver revisão pendente, nenhuma medida restritiva é tomada com base no score.
- **Equipe responsável pelo protótipo:** Grupo 1 do PI2 (UFT/BIINAR, 4 integrantes) — Guilherme Rocha (`@Guilherme-RCM`), José Guilherme (`@josegui04monici-arch`), Samuel Jacó (`@samueljaco591`) e Kaio Douglas Santos (`@kaiodouglassantos`).

As referências citadas, todas com DOI conferido na agência de registro, estão em [REFERENCIAS.md](REFERENCIAS.md).
