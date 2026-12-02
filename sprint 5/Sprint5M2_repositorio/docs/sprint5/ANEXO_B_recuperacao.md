# Anexo B do RIA — Recuperação da dívida ativa: taxa real, cenário com respaldo e correlações válidas

> **Natureza deste anexo.** Este anexo nasceu como **cenário documentado** (ADR-ML-14), sem mudar a entrega oficial (pacote v2). Na alternativa 3, a regra dele foi adotada, com uma terceira dimensão — a desocupação do imóvel —, como regra de recuperação do pacote v3 (ADR-ML-15), cujos resultados estão no Model Card; os cenários abaixo continuam medidos com a base e o protocolo do v2. Os dados individuais seguem sintéticos; os dados reais usados aqui são agregados oficiais do município, sem nenhum dado pessoal.

## Introdução

Na entrega oficial, o Model Card declara o M2 inapto para decidir, porque a simulação da Sprint 3 dá a toda dívida inscrita a mesma chance de pagamento, 12% ao ano, e nenhum modelo pode distinguir devedores que o simulador tratou como iguais. Este anexo responde a duas perguntas que essa constatação deixou abertas. A primeira é se existe uma regra de recuperação com respaldo acadêmico e com nível ancorado em dado real de Palmas, sob a qual o M2 passaria a ter sinal. A segunda é se existem correlações válidas para prever os dois alvos do projeto — a inadimplência no próximo exercício e a recuperação da dívida em doze meses — na carteira sintética que a coordenação distribuiu. As duas respostas são positivas, mas com limites que o anexo declara antes de qualquer número.

## 1. A taxa real de recuperação de Palmas

A taxa real de recuperação da dívida ativa pode ser medida com duas fontes oficiais, porque uma dá o que foi recebido e a outra dá o estoque de onde o recebido saiu. O recebido de dívida ativa de IPTU, ISS e ITBI, com multas e juros, vem da série de receita da Sprint 3 (API da Prefeitura até 2017 e NUCLEOGOV desde 2019); o estoque de dívida ativa tributária no fim de cada ano vem do balanço patrimonial que o município declara ao Tesouro Nacional (SICONFI, Declaração de Contas Anuais, Anexo I-AB), coletado por `scripts/coletar_estoque_divida_ativa.py`. A taxa de cada ano é o recebido dividido pelo estoque no fim do ano anterior.

| ano | estoque no início (R$ mi) | recebido no ano (R$ mi) | taxa |
|---|---|---|---|
| 2016 | 317,5 | 12,0 | 3,8% |
| 2017 | 627,0 | 28,1 | 4,5% |
| 2019 | 774,2 | 54,5 | 7,0% |
| 2020 | 668,0 | 27,1 | 4,1% |
| 2021 | 755,0 | 35,0 | 4,6% |
| 2022 | 896,3 | 32,5 | 3,6% |
| 2023 | 961,5 | 43,0 | 4,5% |
| 2024 | 1060,1 | 19,7 | 1,9% |
| 2025 | 919,6 | 23,4 | 2,5% |

Palmas recupera, em mediana, 4,06% do estoque por ano (entre 1,9% e 7,0% no período), um terço do que a premissa da Sprint 3 supõe para cada dívida. O pico de 2019 coincide com o maior recebimento da série e é compatível com programa de parcelamento incentivado; o recuo de 2024 e 2025 aparece nas duas fontes. Duas ressalvas limitam a leitura: o estoque reúne todos os tributos, sem separar o IPTU, e as taxas municipais não entram no recebido, o que subestima um pouco a taxa.

## 2. O que o fluxo de recebimentos não consegue dizer

O primeiro caminho tentado foi calibrar a regra só com a série de recebimentos, e ele falhou de modo instrutivo. O modelo de coortes de `scripts/calibrar_recuperacao.py` deriva a dívida inscrita a cada ano da arrecadação real do IPTU e das premissas da Sprint 3 e procura a fração das dívidas que um dia é paga (π) e a velocidade dos pagadores (λ). O ajuste foi para a borda dos limites, e o intervalo de 95% por bootstrap cobriu 0,01 a 1,00 para π e 0,01 a 1,72 por ano para λ: os parâmetros **não são identificáveis**. A razão é econômica, e não numérica: o recebido de dívida ativa ficou quase estável enquanto o IPTU do exercício crescia, e um estoque antigo pagando devagar explica a série tão bem quanto qualquer outra combinação. Sem o estoque, o fluxo não basta; com o estoque da seção 1, a taxa média passa a ser observável.

## 3. Uma regra com respaldo: cura em mistura

A regra proposta separa duas perguntas que a taxa constante mistura: se a dívida um dia será paga e quando. No modelo de cura em mistura, uma parte dos devedores nunca paga, e os demais pagam ao longo do tempo; Dirick, Claeskens e Baesens (2017) mostraram, com dados reais de crédito, que esse modelo está entre os de melhor desempenho para o tempo até o evento, e Stepanova e Thomas (2002) dão a base dos riscos proporcionais. A consequência mais importante dessa forma não precisa ser imposta: como os que pagam saem do estoque primeiro, o estoque envelhecido fica cada vez mais concentrado em quem nunca paga, e a taxa agregada cai com a idade da dívida — o efeito da heterogeneidade descrito por Vaupel, Manton e Stallard (1979).

A chance de um dia pagar varia entre devedores conforme dois fatores com direção apoiada na literatura. O valor relativo do imóvel entra com efeito positivo, porque a inadimplência de IPTU é maior onde o valor venal médio é menor (Gobbo e Raiher, 2021) e o valor tributável e a localização do imóvel influenciam a inadimplência (Gering, Pinto e Vieira, 2021). O histórico de atrasos entra com efeito negativo, pela mesma persistência que a Sprint 3 já usa e que os modelos de crédito capturam com variáveis de comportamento. As magnitudes desses efeitos não estão na literatura acessível para Palmas e são premissas, testadas em dois níveis.

O nível da regra é ancorado na taxa real. Para cada valor de π, o script `scripts/cenario_recuperacao.py` procura o λ que faz o estoque simulado — construído com a história real das inscrições de IPTU de 2011 a 2025 — ter a mesma mediana de recuperação observada, e exige que o pagador típico pague antes da prescrição de cinco anos (CTN, art. 174). A varredura mostra que só uma faixa estreita de π é compatível com as duas condições:

| π (fração que um dia paga) | compatível? | λ (por ano) | mediana até pagar | chance no 1º ano |
|---|---|---|---|---|
| 0,15 | não | 20,000 | 0,0 anos | 15,0% |
| 0,20 | não | 20,000 | 0,0 anos | 20,0% |
| 0,25 | **sim** | 0,438 | 1,6 anos | 8,9% |
| 0,30 | **sim** | 0,226 | 3,1 anos | 6,1% |
| 0,34 | **sim** | 0,170 | 4,1 anos | 5,3% |
| 0,36 | **sim** | 0,152 | 4,5 anos | 5,1% |
| 0,38 | não | 0,139 | 5,0 anos | 4,9% |
| 0,40 | não | 0,139 | 5,0 anos | 5,2% |
| 0,45 | não | 0,139 | 5,0 anos | 5,8% |
| 0,50 | não | 0,139 | 5,0 anos | 6,5% |
| 0,70 | não | 0,139 | 5,0 anos | 9,1% |

Só π entre 0,25 e 0,36 é viável. Abaixo disso, nem pagadores instantâneos produzem a taxa real; acima, o pagador típico precisaria de mais de cinco anos. Sob as premissas da Sprint 3, portanto, **só cerca de um quarto a um terço da dívida inscrita de IPTU é recuperado algum dia**, e uma dívida recém-inscrita tem de 5,1% a 8,9% de chance de ser paga no primeiro ano — números que a lógica do método dos momentos (McFadden, 1989) permite extrair do dado oficial, mas que dependem das premissas declaradas.

## 4. O M2 sob a regra calibrada

O M2 foi treinado de novo em cinco cenários, com o mesmo protocolo da Sprint 5 e os beneficiários do IPTU Social fora; em cada um, só o pagamento das dívidas inscritas da base sintética foi refeito. As variáveis de entrada são as seis do pacote v2 — `idade_divida_dias`, `dias_desde_inscricao`, `valor_relativo_credito`, `creditos_inscritos_abertos_imovel`, `inadimplencias_imovel_t0`, `inadimplente_ultimo_exercicio` —, definidas e quantificadas na seção 2.1 do Model Card; o que muda entre os cenários é só a regra que gerou o desfecho, e não o que o modelo vê.

| cenário | λ | ROC-AUC do M2 | AP | prevalência | supera a referência? | fila Q1 / Q5 |
|---|---|---|---|---|---|---|
| estrutura, sem heterogeneidade (π = 0,30) | 0,226 | 0,555 | 0,056 | 4,8% | sim | 1,9% / 41,3% |
| π = 0,25, heterogeneidade moderada | 0,438 | 0,652 | 0,103 | 5,6% | sim | 1,0% / 51,4% |
| π = 0,30, heterogeneidade moderada | 0,226 | 0,608 | 0,081 | 5,0% | sim | 0,9% / 52,5% |
| π = 0,36, heterogeneidade moderada | 0,152 | 0,602 | 0,067 | 4,6% | sim | 1,1% / 50,1% |
| π = 0,30, heterogeneidade forte | 0,226 | 0,679 | 0,104 | 5,1% | sim | 0,6% / 56,6% |

Três resultados se destacam. Primeiro, a estrutura sozinha, sem nenhuma heterogeneidade entre devedores, já dá sinal ao M2 (ROC-AUC de 0,555), porque o modelo aprende o efeito da idade da dívida que a cura em mistura produz. Segundo, com heterogeneidade moderada o M2 chega a 0,608 e, com a forte, a 0,679, contra 0,507 na regra oficial. Terceiro, a fila de cobrança continua concentrada nos setores de maior renda, porque o valor da dívida segue dominando a ordem; um M2 com sinal reduz, mas não elimina, a dependência do valor. A ressalva é a mesma de todo o projeto: o M2 aprende o que o cenário impõe, e só os pagamentos reais da Sefin dirão quanto dessa estrutura existe em Palmas.

## 5. Correlações válidas na carteira da coordenação

A coordenação distribuiu uma carteira sintética de 20.000 contribuintes, gerada pelo `src/sintetico.py` da prova de conceito do PI2 e calibrada por agregados oficiais da Sefin, que traz os dois alvos do projeto. A pasta recebida (`DADOS SPRINT 3`) foi conferida antes do uso, e a avaliação de aptidão tem duas partes.

**A carteira está apta como dado da entrega, com condições.** O conteúdo é idêntico, valor a valor, à cópia do repositório da prova de conceito (a diferença de bytes é só o fim de linha); não há nulos nem linhas duplicadas, e as seis regras de consistência que o gerador implica têm 0 violações. Não há dado pessoal real. As condições de uso são: citar a procedência (`data/externo/carteira_contribuintes_coordenacao.procedencia.json`); declarar que os dados são sintéticos; retirar os 1.393 beneficiários do IPTU Social das populações de modelagem (E3); não usar renda, setor ou distância ao centro como atributo; e declarar que a base é um retrato sem datas, o que impede validar no tempo. O pseudônimo dos contribuintes é o SHA-256 de um índice, sem segredo, e por isso reversível por quem conhece a regra: aceitável só porque os dados são sintéticos.

**O notebook `EDA_INADIMPLENTES.ipynb` não está apto como está.** Ele lê o arquivo por um caminho do Colab (`/content`), analisa só os primeiros 1.000 dos 20.000 registros, mantém os beneficiários do IPTU Social e os atributos proibidos sem discussão, converte categorias nominais em números e os plota como se fossem ordenados, traz comentários copiados de um tutorial sobre cancelamento de clientes ("Churn") e não registra nenhuma conclusão. A análise reprodutível que o substitui é `scripts/analisar_carteira_coordenacao.py`.

Uma correlação foi chamada de válida só se passasse em cinco filtros: significância depois da correção de Benjamini e Hochberg (1995); o mesmo sinal e significância em cada uma de cinco partes disjuntas da base; ausência de informação do futuro; uso permitido; e coerência com a literatura.

**Inadimplência no próximo exercício** (18.607 contribuintes, sem os beneficiários):

| atributo | força | AUC univariada | p ajustado (BH) | estável nas 5 partes | uso | válida |
|---|---|---|---|---|---|---|
| `exercicios_inadimplentes_5a` | ρ = 0,337 | 0,688 | 0,0e+00 | sim | permitido | **sim** |
| `tempo_inadimplencia_dias` | ρ = 0,202 | 0,616 | 3,5e-170 | sim | permitido | **sim** |
| `valor_divida_consolidada` | ρ = 0,190 | 0,610 | 6,6e-151 | sim | permitido | **sim** |
| `qtd_notificacoes` | ρ = 0,184 | 0,604 | 1,8e-140 | sim | permitido | **sim** |
| `faixa_renda_setor` | V de Cramér = 0,173 | — | 7,3e-121 | sim | renda do setor (atributo proibido) | não |
| `setor_urbano` | V de Cramér = 0,174 | — | 6,3e-117 | sim | território (atributo proibido) | não |
| `distancia_centro_km` | ρ = 0,149 | 0,586 | 2,2e-92 | sim | território: intermediário da renda (atributo proibido) | não |
| `valor_venal` | ρ = −0,133 | 0,423 | 3,5e-74 | sim | permitido | **sim** |
| `parcelamento_rompido` | ρ = 0,123 | 0,543 | 5,4e-63 | sim | permitido | **sim** |
| `valor_iptu_anual` | ρ = −0,119 | 0,431 | 2,3e-59 | sim | permitido | **sim** |
| `qtd_parcelamentos_anteriores` | ρ = 0,119 | 0,558 | 2,3e-59 | sim | permitido | **sim** |
| `area_construida_m2` | ρ = −0,073 | 0,458 | 1,1e-23 | sim | permitido | **sim** |
| `tipo_imovel` | V de Cramér = 0,048 | — | 3,3e-09 | não | permitido | não |

**Recuperação da dívida em doze meses** (15.361 devedores, sem os beneficiários):

| atributo | força | AUC univariada | p ajustado (BH) | estável nas 5 partes | uso | válida |
|---|---|---|---|---|---|---|
| `tempo_inadimplencia_dias` | ρ = −0,277 | 0,340 | 6,7e-267 | sim | permitido | **sim** |
| `exercicios_inadimplentes_5a` | ρ = −0,128 | 0,430 | 1,9e-56 | sim | permitido | **sim** |
| `valor_divida_consolidada` | ρ = −0,094 | 0,446 | 1,1e-30 | sim | permitido | **sim** |
| `qtd_parcelamentos_anteriores` | ρ = 0,063 | 0,532 | 1,5e-14 | sim | permitido | **sim** |
| `parcelamento_rompido` | ρ = −0,057 | 0,478 | 3,8e-12 | sim | permitido | **sim** |
| `setor_urbano` | V de Cramér = 0,046 | — | 6,2e-05 | não | território (atributo proibido) | não |
| `distancia_centro_km` | ρ = −0,028 | 0,484 | 1,2e-03 | não | território: intermediário da renda (atributo proibido) | não |
| `faixa_renda_setor` | V de Cramér = 0,030 | — | 1,7e-03 | não | renda do setor (atributo proibido) | não |
| `qtd_notificacoes` | ρ = −0,024 | 0,487 | 5,0e-03 | não | permitido | não |
| `valor_iptu_anual` | ρ = −0,022 | 0,487 | 6,9e-03 | não | permitido | não |
| `valor_venal` | ρ = −0,018 | 0,489 | 2,7e-02 | não | permitido | não |
| `tipo_imovel` | V de Cramér = 0,019 | — | 1,4e-01 | não | permitido | não |
| `area_construida_m2` | ρ = 0,010 | 0,506 | 2,0e-01 | não | permitido | não |

Os modelos da carteira são regressões logísticas com padronização, treinadas com estas variáveis de entrada:

| modelo | variáveis de entrada |
|---|---|
| só atributos permitidos (os dois alvos) | `area_construida_m2`, `valor_venal`, `valor_iptu_anual`, `exercicios_inadimplentes_5a`, `tempo_inadimplencia_dias`, `valor_divida_consolidada`, `qtd_parcelamentos_anteriores`, `parcelamento_rompido`, `qtd_notificacoes`, `tipo_imovel` (tipo do imóvel em variáveis indicadoras) |
| com os proibidos (só para comparação) | as anteriores + `distancia_centro_km`, `setor_urbano`, `faixa_renda_setor` |

As correlações válidas sustentam modelos com sinal real fora da amostra: com só os atributos permitidos, a regressão logística chega a ROC-AUC de 0,707 na inadimplência e de 0,676 na recuperação, em validação cruzada estratificada de cinco dobras; incluir renda, setor e distância quase não muda o resultado (0,709 e 0,677). Na recuperação, a correlação mais forte é a idade da inadimplência, com sinal negativo, exatamente o efeito que a cura em mistura prevê (seção 3). Já as notificações não passam no filtro de estabilidade para a recuperação, embora a literatura mostre que a sanção comunicada aumenta o pagamento (Chirico, Inman e Loeffler, 2019): na carteira, a notificação cresce com o atraso e não age sobre o pagamento, e a correlação mede o histórico, e não o efeito da carta — um lembrete de que correlação válida para prever não é efeito causal. A OCDE recomenda justamente diferenciar devedores para escolher como garantir o pagamento (OECD, 2014), e é isso que um M2 com sinal permitiria.

## Conclusão

Este anexo mostrou que o M2 sem sinal da entrega oficial é consequência de uma premissa, e não do método. Com o estoque oficial do SICONFI, a taxa real de recuperação de Palmas ficou observável, perto de 4% ao ano; com a cura em mistura, a regra ganhou forma apoiada na literatura; e, com a taxa real e a prescrição, a fração da dívida inscrita que um dia é paga ficou restrita a cerca de um quarto a um terço. Sob essa regra, o M2 passa a ter sinal, e a carteira da coordenação confirma, por outro caminho, que a idade e o histórico da dívida são as correlações válidas mais fortes. A síntese é que a próxima melhoria do projeto não depende de outro algoritmo, e sim de dados reais de pagamento por inscrição, que só a Sefin tem e que precisam vir com base legal e termo de tratamento. Na alternativa 3, essa regra, acrescida da desocupação do imóvel, passou a gerar o desfecho do pacote v3, e o M2 chegou a ROC-AUC de 0,633 (Model Card, seção 9).

As referências citadas, com DOI conferido na agência de registro, estão em [REFERENCIAS.md](REFERENCIAS.md); a decisão está no ADR-ML-14 ([ADRs.md](ADRs.md)).
