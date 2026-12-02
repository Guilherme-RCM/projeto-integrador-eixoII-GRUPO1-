# Relatório de Impacto Algorítmico (RIA) do sistema de priorização da dívida ativa de Palmas

> **Natureza dos dados e escopo.** Este relatório avalia o pacote de modelos `sprint5-v3` e o lote `20261124T124459-a74fce`, gerados sobre créditos, imóveis e devedores **sintéticos** (Sprint 3) dispostos em setores censitários reais de Palmas. Os números medem o comportamento do sistema num mundo simulado; antes de qualquer uso com dados reais, este relatório precisa ser refeito sobre esses dados.

## Introdução

Um relatório de impacto algorítmico é o documento em que o responsável por um sistema automatizado identifica quem pode ser afetado por ele, mede esse efeito e diz, antes do uso, o que fará a respeito. Metcalf et al. (2021) mostram que os impactos não existem prontos à espera de serem encontrados: eles são construídos pelas perguntas que o relatório decide fazer, e por isso a escolha das perguntas é a primeira decisão ética do documento. Kaminski e Malgieri (2021) acrescentam que esse tipo de avaliação só cumpre a sua função quando produz explicações em camadas, uma para o titular, outra para o gestor e outra para o auditor. Este RIA segue as duas lições: as perguntas vêm do enunciado da Sprint 5 e da LGPD, e as respostas aparecem em linguagem simples no Model Card, em linguagem técnica aqui e em forma verificável nos arquivos de evidência.

O relatório reúne, de propósito, duas peças que a aula sobre GDPR e LGPD apresentou separadas (Brito, 2026, slide 16). A **seção 1** é o esqueleto do Relatório de Impacto à Proteção de Dados Pessoais (RIPD), documento que a LGPD define no art. 5º, XVII, e cujo conteúdo mínimo o art. 38, parágrafo único, descreve: tipos de dados, metodologia de coleta, garantia de segurança e análise das salvaguardas. As **seções 2 a 4** vão além da proteção de dados e avaliam o impacto do algoritmo sobre as pessoas: se ele trata grupos de modo desigual, se as suas decisões podem ser explicadas e contestadas, e que efeitos sociais o uso produziria.

O próprio processo que gerou este relatório foi conduzido sob controles de governança de agentes. A IBM recomenda testar agentes em ambiente simulado, manter a aprovação humana no circuito, monitorar continuamente e prever um mecanismo de contenção (Stryker, IBM Think). Por isso, o plano de trabalho foi aprovado por pessoa humana antes de qualquer alteração; todo o trabalho ocorreu numa branch local, sobre dados sintéticos; cada passo virou commit com mensagem descritiva, formando a trilha de auditoria; e os critérios de análise foram **pré-registrados** (`configs/governanca_sprint5.yaml`) antes de qualquer número do pacote v2 ser lido, para que nenhuma escolha fosse feita depois de ver o resultado; nesta alternativa, os mesmos critérios foram reaplicados, sem mudança, ao pacote v3, cuja regra de recuperação também foi registrada antes do treino (`configs/recuperacao_v3.yaml`).

A conclusão adiantada é a seguinte. O tratamento tem base legal clara e não usa dado sensível; os beneficiários do IPTU Social ficam fora de todo tratamento preditivo, com prova automatizada. O modelo M1, porém, marca e erra mais sobre os setores de menor renda, enquanto a fila de cobrança, ordenada pelo valor esperado, se concentra nos de maior renda — e, no pacote v3, também o M2, que prevê mais pagamento nesses setores. Nenhuma das duas mitigações técnicas testadas passou no critério pré-registrado, e por isso as medidas adotadas são de política de uso: revisão humana obrigatória, ação graduada e auditoria periódica com gatilho de suspensão.

## 1. Mapeamento de dados pessoais e sensíveis (LGPD)

### 1.1 Agentes de tratamento e titulares

O controlador dos dados seria a Prefeitura de Palmas, por meio da Secretaria Municipal de Finanças (Sefin), porque é a Sefin que decide por que e como os créditos tributários são tratados. No protótipo, a equipe acadêmica age como operadora, isto é, trata os dados em nome do controlador e segundo as regras dele; em produção, esse papel caberia à área de tecnologia da Prefeitura ou a uma contratada, com as responsabilidades fixadas em contrato. O encarregado pelo tratamento (LGPD, art. 41) ainda não foi designado no protótipo e aparece como pendência na seção 10 do Model Card; o guia da ANPD sobre a atuação do encarregado descreve-o como o canal entre titular, controlador e autoridade (ANPD, guia do encarregado). Os titulares são as pessoas naturais devedoras de IPTU; as pessoas jurídicas não são titulares de dados pessoais, mas os seus sócios podem ser, e por isso a mesma cautela vale para elas.

### 1.2 Inventário dos dados tratados

O inventário abaixo cumpre o papel do registro das operações de tratamento (LGPD, art. 37) e responde, para cada dado, às perguntas que a ANPD faria: o que é, para que serve, com que base legal, onde fica, por quanto tempo e com que proteção.

| dado | categoria (LGPD) | finalidade | base legal | onde fica | retenção proposta | proteção |
|---|---|---|---|---|---|---|
| pseudônimo do imóvel/devedor | pessoal pseudonimizado | ligar créditos ao devedor sem expor o documento | art. 7º, II, e art. 23 | base analítica e lote (protótipo: `data/pronto`, `reports/sprint5/lote`) | enquanto o crédito puder ser cobrado | HMAC-SHA-256 com chave fora do repositório |
| créditos (valor, vencimento, pagamento, inscrição) | pessoal; sob sigilo fiscal (CTN, art. 198) | constituir, cobrar e priorizar o crédito | art. 7º, II; art. 23 | base da Sefin (protótipo: `data/pronto`, sintético) | prazos de decadência e prescrição (CTN, arts. 173 e 174) e o período de auditoria; depois, anonimização para pesquisa (art. 16, II) ou eliminação | acesso restrito; sem cópia fora da Sefin |
| atributos do modelo (histórico de pagamento, débitos em aberto, valor relativo) | pessoal derivado | estimar o risco de não pagamento | art. 7º, II; art. 23 | fotografias em memória; não persistidas | apagados ao fim de cada rodada | só entram atributos da lista autorizada |
| score e faixa de risco | pessoal inferido (perfil) | apoiar a ordem e a forma do contato | art. 7º, II; art. 23; sujeito ao art. 20 | lote publicado, pasta imutável com hash | lote ativo e o anterior (para reversão); manifestos guardados para auditoria | painel só lê lote conferido; uso com revisão humana |
| setor, região e quintil de renda do setor | agregado público (IBGE) ligado ao imóvel | **só** auditar a equidade | art. 7º, II; art. 6º, IX (não discriminação) | relatórios de equidade | igual à do score | proibidos como atributo; supressão de setor com menos de 10 imóveis no painel |
| condição de beneficiário do IPTU Social | pessoal (decorre da isenção) | retirar o imóvel de todo tratamento preditivo | art. 7º, II; art. 23 | cadastro de isenções da Sefin (protótipo: `data/protegido`, sintético) | vigência da isenção | lido só como pseudônimo e vigência; nunca exibido |
| categoria do beneficiário (idoso, aposentado, pensionista, pessoa com deficiência) | **sensível** no caso da deficiência (art. 5º, II) | conceder a isenção (processo da Sefin, fora do sistema) | art. 11, II, b, na origem | só no cadastro de origem | regra do processo de isenção | **não entra** no sistema de cobrança |

Três dados ficam deliberadamente de fora: renda, idade e condição de saúde da pessoa; cor ou raça e sexo; e documento de identificação em claro. A exclusão não é um detalhe técnico, e sim a aplicação do princípio da necessidade (LGPD, art. 6º, III): se a priorização da cobrança pode ser feita sem esses dados, tratá-los seria excesso.

### 1.3 Bases legais

A base legal principal é o cumprimento de obrigação legal pelo controlador (LGPD, art. 7º, II), porque a lei não deixa ao município a escolha de cobrar ou não: o lançamento é atividade administrativa obrigatória (CTN, art. 142), a efetiva arrecadação dos tributos é requisito da responsabilidade na gestão fiscal (LRF, art. 11) e a dívida ativa é cobrada em juízo pela Lei de Execução Fiscal (Lei nº 6.830/1980, art. 1º). Somam-se a ela as regras do tratamento pelo poder público (art. 23), que exigem que o tratamento atenda à finalidade pública e às competências legais do órgão, tema que o guia da ANPD para o poder público desenvolve (ANPD, 2024). O consentimento (art. 7º, I) não serve de base, porque o contribuinte não pode recusar o tributo, e um consentimento que não pode ser negado não é livre. O único tratamento de dado sensível — a categoria do beneficiário — ocorre no processo de isenção, sob o art. 11, II, b, e não neste sistema.

A proteção de dados é, além de regra legal, direito fundamental desde a Emenda Constitucional nº 115/2022 (CF, art. 5º, LXXIX), e Sarlet (2020) lembra que esse direito impõe ao Estado um dever de proteção, e não só de abstenção. A consequência prática para este sistema é que a Prefeitura não pode tratar o fato de ter base legal como licença ampla: a base legal autoriza cobrar, mas os princípios da finalidade, da necessidade e da não discriminação limitam como cobrar.

### 1.4 Armazenamento, segurança e transferência

O protótipo guarda os dados em arquivos locais versionados, e cada artefato que sustenta uma decisão — base, cadastro, modelos, lote — tem SHA-256 registrado, de modo que qualquer alteração é detectada antes do uso. A segurança adotada responde ao art. 46 da LGPD: pseudônimos por HMAC-SHA-256 com chave fora do repositório; supressão de células com menos de 10 imóveis no mapa, inspirada na lógica do anonimato *k* (Sweeney, 2002); nenhum segredo no Git; painel que só exibe lote cujo manifesto e cujos arquivos conferem; e, desde a Sprint 5, recusa de qualquer lote que não traga o atestado da exclusão do IPTU Social. Nenhum dado sai do Brasil, e por isso não há transferência internacional (art. 33); se a Prefeitura usar nuvem no exterior, a transferência dependerá de um dos mecanismos do art. 33, como as cláusulas-padrão que a aula sobre transferências apresentou (Brito, 2026, slides 14 e 15).

### 1.5 Direitos do titular e retenção

O sistema foi desenhado para que os direitos do art. 18 possam ser atendidos sem esforço extraordinário: o pseudônimo permite confirmar a existência do tratamento e dar acesso aos dados; a origem de cada atributo é rastreável até o crédito, o que permite corrigir dado errado; e a carta de explicação (seção 3) atende ao art. 20, § 1º. O prazo de resposta proposto é de 15 dias, por analogia ao art. 19, II. Quanto à retenção, o tratamento termina quando a finalidade se esgota (art. 15), mas os dados podem ser conservados para cumprir obrigação legal (art. 16, I) e para estudo por órgão de pesquisa, com anonimização sempre que possível (art. 16, II), hipótese que cobre o uso acadêmico deste protótipo.

## 2. Análise de fairness

### 2.1 O que se mede e por quê

A análise de equidade pergunta se o sistema distribui os seus acertos e os seus erros de modo desigual entre grupos de contribuintes. Como o sistema não conhece a renda das pessoas, os grupos são territoriais: o quintil de renda do setor censitário (Q1 reúne o quinto de setores com menor renda média; Q5, o de maior renda), a região do GeoPalmas e o próprio setor. Para cada grupo, três taxas são medidas. A **paridade demográfica** compara a parcela de créditos marcados em cada grupo, isto é, quem recebe a atenção da cobrança. A **igualdade de oportunidade** compara o *recall*, a parcela dos que de fato não pagaram que o sistema encontrou (Hardt et al., 2016). A **igualdade de falsos positivos** compara a parcela dos que pagaram e mesmo assim foram marcados, porque numa cobrança é esse o erro que fere o cidadão (Chouldechova, 2017; Zafar et al., 2017).

Cada teste é resumido por duas medidas. A **diferença** é a distância entre o grupo de maior e o de menor taxa, em pontos percentuais; a **razão** é a menor taxa dividida pela maior, e a razão abaixo de 0,8 — a chamada regra dos quatro quintos — serve como sinal de alerta (Feldman et al., 2015), nunca como veredito, porque com amostras grandes ela dispara por diferenças pequenas e com amostras pequenas falha por acaso (Roth et al., 2006). Cada taxa vem com intervalo de Wilson de 95% (Brown et al., 2001), e cada diferença e razão vem com intervalo por bootstrap de imóveis em 1.000 reamostras (Efron, 1979), porque os créditos de um mesmo imóvel não são independentes. Grupos com menos de 30 créditos não entram nas comparações.

O sistema tem três objetos que podem ser injustos de modos diferentes, e a análise mede os três. O **M1** no seu limiar marca créditos como prováveis inadimplentes; o **M2** no seu limiar marca créditos como prováveis pagadores; e a **fila de cobrança** — os 10% de devedores com maior valor esperado — é o que de fato chega ao cidadão. Medir só o modelo seria um erro de formulação, porque a injustiça percebida pelo contribuinte nasce da decisão, e a decisão depende de como o problema foi formulado (Passi e Barocas, 2019).

### 2.2 O M1 marca e erra mais sobre os setores de menor renda

O M1 marca como provável inadimplente 4,0 vezes mais créditos no Q1 do que no Q5, e a desigualdade é monotônica: cada quintil de renda mais alta é marcado menos que o anterior. A tabela traz as três taxas por quintil no teste de 2025.

| quintil | créditos | prevalência | marcados (IC 95%) | recall (IC 95%) | falsos positivos (IC 95%) |
|---|---|---|---|---|---|
| 1 | 22.893 | 52,8% | 61,6% (61,0–62,3) | 76,1% (75,3–76,9) | 45,4% (44,5–46,4) |
| 2 | 23.681 | 45,2% | 50,6% (50,0–51,3) | 68,1% (67,2–68,9) | 36,3% (35,5–37,1) |
| 3 | 20.689 | 35,5% | 39,0% (38,3–39,6) | 61,4% (60,3–62,5) | 26,6% (25,9–27,4) |
| 4 | 19.444 | 26,8% | 27,4% (26,8–28,1) | 52,5% (51,2–53,9) | 18,2% (17,6–18,9) |
| 5 | 19.072 | 16,1% | 15,3% (14,8–15,8) | 38,4% (36,7–40,2) | 10,9% (10,4–11,4) |

![Taxas do M1 por quintil de renda do setor, com intervalo de Wilson de 95%.](../../reports/sprint5/governanca/figuras/equidade_m1_quintis.png)

Os três testes acendem o alerta, e cada um conta uma parte da história. A paridade demográfica falha com razão de 0,248 (IC 95% 0,240–0,257), muito abaixo de 0,8. A igualdade de falsos positivos falha com razão de 0,239: entre os contribuintes que pagaram em dia, 45,4% dos que têm imóvel em setores do Q1 foram marcados por engano, contra 10,9% no Q5, uma distância de 34,6 pontos percentuais. A igualdade de oportunidade falha no sentido oposto ao que se esperaria de um viés contra os pobres: o modelo encontra 76,1% dos inadimplentes do Q1 e só 38,4% dos do Q5. Em resumo, o M1 olha demais para os setores pobres e de menos para os ricos, e erra nos dois sentidos.

| objeto | teste | diferença máx − mín (IC 95%) | razão mín/máx (IC 95%) | maior / menor | abaixo de 0,8? |
|---|---|---|---|---|---|
| M1 (limiar do pacote) | paridade demográfica | 46,3 p.p. (45,5–47,2) | 0,248 (0,240–0,257) | Q1 / Q5 | sim |
| M1 (limiar do pacote) | igualdade de oportunidade | 37,7 p.p. (36,0–39,5) | 0,505 (0,482–0,527) | Q1 / Q5 | sim |
| M1 (limiar do pacote) | falsos positivos | 34,6 p.p. (33,5–35,6) | 0,239 (0,228–0,251) | Q1 / Q5 | sim |
| Fila de cobrança (teste) | paridade demográfica | 51,3 p.p. (49,7–52,9) | 0,026 (0,022–0,031) | Q5 / Q1 | sim |
| Fila de cobrança (teste) | igualdade de oportunidade | 64,8 p.p. (60,5–69,1) | 0,035 (0,019–0,051) | Q5 / Q1 | sim |
| Fila de cobrança (teste) | falsos positivos | 49,8 p.p. (48,2–51,6) | 0,026 (0,022–0,031) | Q5 / Q1 | sim |
| M2 (limiar do pacote) | paridade demográfica | 50,2 p.p. (48,5–51,9) | 0,206 (0,197–0,215) | Q5 / Q1 | sim |
| M2 (limiar do pacote) | igualdade de oportunidade | 57,3 p.p. (52,5–61,7) | 0,259 (0,224–0,297) | Q5 / Q1 | sim |
| M2 (limiar do pacote) | falsos positivos | 49,0 p.p. (47,3–50,8) | 0,206 (0,197–0,216) | Q5 / Q1 | sim |

A desigualdade não se limita aos quintis. Por região, a razão de paridade também fica abaixo de 0,8 (tabela abaixo). Por setor, entre os 591 setores com suporte, a taxa de marcados vai de 13,1% (10º percentil) a 65,8% (90º percentil); 106 setores ficam, com intervalo inteiro, acima da taxa global dividida por 0,8, e 168 ficam abaixo de 0,8 vez a taxa global. A auditoria em subgrupos finos é necessária porque um sistema pode parecer justo entre grupos largos e ser injusto dentro deles (Kearns et al., 2017). O relatório publica a dispersão e guarda a tabela por setor nos arquivos de evidência, sem listar setores no texto, porque uma lista de "setores mais cobrados" poderia ela mesma estigmatizar bairros.

| região | créditos | prevalência | marcados (IC 95%) | recall (IC 95%) | falsos positivos (IC 95%) |
|---|---|---|---|---|---|
| NORDESTE | 10.446 | 25,7% | 28,2% (27,4–29,1) | 58,1% (56,2–59,9) | 17,9% (17,1–18,8) |
| NOROESTE | 12.859 | 39,1% | 42,9% (42,1–43,8) | 64,6% (63,2–65,9) | 29,1% (28,1–30,1) |
| NORTE | 1.029 | 38,1% | 41,9% (38,9–44,9) | 66,3% (61,5–70,8) | 26,8% (23,5–30,4) |
| SEM_QUADRA | 4.419 | 50,5% | 57,5% (56,1–59,0) | 76,3% (74,5–78,0) | 38,4% (36,4–40,4) |
| SUDESTE | 26.166 | 29,5% | 31,0% (30,5–31,6) | 56,7% (55,5–57,8) | 20,3% (19,7–20,8) |
| SUDOESTE | 14.486 | 22,6% | 22,3% (21,7–23,0) | 48,7% (47,0–50,4) | 14,7% (14,0–15,3) |
| SUL | 36.374 | 46,9% | 53,9% (53,4–54,4) | 71,2% (70,5–71,9) | 38,6% (37,9–39,3) |

### 2.3 A fila de cobrança inverte o sentido: segue o valor da dívida e a chance de pagar

A fila de cobrança — os 10% de devedores com maior valor esperado de recuperação — põe no topo 38,4 vezes mais créditos do Q5 do que do Q1. A inversão não é contradição, e sim o efeito de outra regra de decisão: a fila multiplica o principal em aberto pela probabilidade de pagamento do M2. No v2 oficial, o M2 dava quase a mesma probabilidade a todos, e a ordem da fila era a do valor da dívida, com correlação de Spearman de 0,9991 e o Q5 18,1 vezes mais presente que o Q1 no topo. No v3, a probabilidade varia entre 1,9% e 9,7% para 90% dos devedores e responde por 21,08% da variância do logaritmo do valor esperado; a correlação com a ordem do valor da dívida cai para 0,8817, mas, como o M2 prevê mais pagamento nos setores de maior renda, a concentração aumenta.

| quintil | créditos | prevalência | marcados (IC 95%) | recall (IC 95%) | falsos positivos (IC 95%) |
|---|---|---|---|---|---|
| 1 | 21.420 | 3,8% | 1,4% (1,2–1,5) | 2,4% (1,5–3,6) | 1,3% (1,2–1,5) |
| 2 | 18.348 | 4,2% | 3,4% (3,1–3,6) | 6,6% (5,1–8,6) | 3,2% (3,0–3,5) |
| 3 | 12.628 | 5,3% | 8,2% (7,8–8,7) | 13,3% (11,0–16,1) | 7,9% (7,5–8,4) |
| 4 | 8.916 | 6,0% | 24,2% (23,3–25,1) | 33,8% (29,9–37,9) | 23,6% (22,7–24,5) |
| 5 | 5.199 | 9,3% | 52,6% (51,3–54,0) | 67,2% (62,8–71,2) | 51,2% (49,7–52,6) |

![Taxas da fila de cobrança por quintil de renda do setor, com intervalo de Wilson de 95%.](../../reports/sprint5/governanca/figuras/equidade_lista_teste_quintis.png)

No lote publicado para o painel (projeção de 31/07/2026, ainda sem desfecho), o mesmo efeito aparece: a parcela de devedores do Q5 no topo da fila é 35,9 vezes a do Q1.

| quintil | créditos | prevalência | marcados (IC 95%) |
|---|---|---|---|
| 1 | 15.642 | 0,0% | 1,3% (1,1–1,5) |
| 2 | 14.237 | 0,0% | 3,0% (2,8–3,3) |
| 3 | 10.430 | 0,0% | 7,1% (6,6–7,6) |
| 4 | 7.814 | 0,0% | 20,6% (19,7–21,5) |
| 5 | 4.955 | 0,0% | 46,8% (45,4–48,2) |

### 2.4 Com sinal, o M2 deixa de ser "igual para todos"

No v2 oficial, o M2 tinha razão de paridade acima de 0,8 porque não distinguia ninguém, e o Model Card o declarava inapto. No v3, ele distingue (ROC-AUC de 0,633), e a distinção acompanha a renda do setor: marca como prováveis pagadores 25,5% dos créditos, mas 63,2% no Q5 e 13,0% no Q1, uma razão de 0,206, muito abaixo de 0,8. A disparidade não vem de um atributo proibido — o M2 não vê renda, setor nem região —, e sim da regra que gerou o desfecho, em que o imóvel de maior valor e ocupado paga mais, e dos atributos que a carregam: o valor relativo da dívida e a desocupação, cuja frequência varia de setor para setor. É o dilema que a literatura descreve: quando as taxas-base diferem entre grupos, um modelo calibrado não consegue ter paridade (Kleinberg et al., 2017). Para a cobrança, a consequência é dupla. A Sefin concentraria o contato em quem paga, o que é eficiente para a arrecadação, mas deixaria de tratar igualmente dívidas iguais; e as dívidas dos setores pobres, menos contatadas, tenderiam a prescrever (CTN, art. 174). Por isso, se o M2 orientar a fila, este relatório recomenda cobertura mínima por setor e o uso do M2 para escolher a forma e o momento do contato, e não para decidir quem deixa de ser cobrado.

### 2.5 De onde vêm as diferenças: discussão honesta

A primeira origem das diferenças é o próprio simulador. A inadimplência sintética da Sprint 3 foi gerada com um gradiente de renda deliberado, para que a simulação tivesse estrutura; o modelo, ao aprender esse gradiente, reproduz uma desigualdade que foi posta nos dados por construção. Essa circularidade não invalida a análise, porque o objetivo da sprint é mostrar que o sistema detecta, mede e discute a desigualdade, mas impede de dizer que os números descrevem Palmas. A taxonomia de Suresh e Guttag (2021) chama esse caso de viés histórico e de medição: o dano já está nos dados antes do modelo.

A segunda origem é matemática. Quando a prevalência de inadimplência difere entre grupos — e no teste ela vai de 52,8% no Q1 a 16,1% no Q5 —, nenhum classificador útil consegue ser, ao mesmo tempo, calibrado em cada grupo e igual nas taxas de erro (Kleinberg et al., 2017; Chouldechova, 2017; Pleiss et al., 2017). A escolha entre esses critérios não é técnica, e sim de valores, porque cada um protege um interesse diferente (Friedler et al., 2021; Mitchell et al., 2021). A base vetorial da Sprint 4 já tinha mostrado isso na prática: o Random Forest com dimensões de setor melhorou a calibração por quintil, mas elevou a taxa de falsos positivos do Q1, e por isso não foi adotado (docs/sprint4/E5_base_vetorial.md).

A terceira origem é um atributo autorizado que carrega o atributo proibido. O protocolo proíbe a renda e o território como atributos, mas o valor do IPTU anterior dividido pela mediana do ano — permitido, porque é dado tributário legítimo — separa o Q1 do Q5 com AUC de 0,969. Esse é o caso clássico de codificação redundante: retirar o atributo sensível não impede o modelo de reconstruí-lo a partir de outros (Barocas e Selbst, 2016; Dwork et al., 2012). A tabela de importância da seção 3 mostra que esse atributo é o segundo mais importante do modelo.

A quarta origem é a unidade de análise. A renda é do setor, não da pessoa; um contribuinte de baixa renda num setor rico entra no Q5, e o contrário também ocorre, e conclusões individuais tiradas de médias de área incorrem na falácia ecológica (Robinson, 1950). O mesmo cuidado vale para o cadastro sintético do IPTU Social, sorteado pela renda e pela idade do setor (documento E3).

Por fim, a leitura das duas disparidades em conjunto exige o conceito de equidade vertical, segundo o qual quem tem mais capacidade contributiva deve receber pelo menos o mesmo rigor de fiscalização. Black et al. (2022) mostraram, com modelos de seleção para auditoria do fisco dos Estados Unidos, que a forma de formular o problema muda a distribuição da fiscalização entre faixas de renda. O sistema deste projeto exibe o mesmo fenômeno e os dois riscos que dele decorrem: o M1 subestima os inadimplentes ricos e superestima os pobres, enquanto a fila, ao seguir o valor da dívida e a chance de pagar, aproxima-se da equidade vertical, mas por acaso de formulação, e não por desenho. Uma decisão consciente sobre qual objeto orienta a ação é, por isso, a primeira recomendação deste relatório.

### 2.6 Mitigação: duas técnicas medidas contra um critério fixado antes

As duas técnicas de mitigação foram escolhidas antes de ver os resultados e avaliadas no teste uma única vez. A primeira, de **limiares por quintil**, ajusta na validação um corte diferente para cada quintil, de modo que a taxa de falsos positivos de cada um fique na taxa global da validação (22,7%) (Hardt et al., 2016; Corbett-Davies et al., 2017). A segunda, de **reponderação**, dá a cada crédito do treino o peso P(grupo)·P(rótulo)/P(grupo, rótulo), que torna grupo e rótulo independentes na amostra ponderada, e treina de novo a mesma regressão logística (Kamiran e Calders, 2012); os pesos ficaram entre 0,69 e 2,14. O critério pré-registrado exige, ao mesmo tempo, que a distância de falsos positivos entre quintis caia pelo menos à metade e que precisão e recall globais não percam mais de 5 pontos percentuais.

| regra de decisão | precisão | recall | F1 | falsos positivos | distância FP (máx − mín) | razão FP | distância de recall | critério pré-registrado |
|---|---|---|---|---|---|---|---|---|
| limiares por quintil | 57,0% | 56,0% | 0,565 | 24,0% | 4,1 p.p. | 0,841 | 13,1 p.p. | não adotada |
| reponderação (Kamiran e Calders) | 62,2% | 61,4% | 0,618 | 21,3% | 21,3 p.p. | 0,353 | 30,0 p.p. | não adotada |
| v3 (limiar único do pacote) | 58,7% | 64,8% | 0,616 | 26,0% | 34,6 p.p. | 0,239 | 37,7 p.p. | referência |

![Taxa de falsos positivos por quintil em cada regra de decisão.](../../reports/sprint5/governanca/figuras/mitigacao_fpr.png)

Nenhuma técnica passou no critério, e o relatório registra o motivo de cada uma. Os limiares por quintil reduziram a distância de falsos positivos em 88,2% e custaram 8,8 pontos de recall, acima do limite de 5; para conseguir isso, o corte do Q1 subiu para 0,640 e o do Q5 desceu para 0,224, o que significa usar a renda do setor na decisão para corrigir um efeito da renda — exatamente o dilema de tratamento diferenciado que Lipton et al. (2017) discutem. A reponderação reduziu a distância em só 38,5%, abaixo da meta de 50%, e baixou a AP de 0,602 para 0,574.

A decisão de não adotar nenhuma das duas não é uma decisão de não fazer nada. Ela significa que o modelo continua o mesmo e que a resposta à desigualdade fica na política de uso, que não depende de trocar eficiência por equidade dentro do modelo (ADR-ML-12). Rodolfa et al. (2021) observaram, em aplicações de política pública, que ajustar limiares por grupo custou pouca eficiência; neste projeto o custo foi maior (8,8 pontos de recall), e essa diferença é um resultado a reavaliar com dados reais, não uma refutação. As medidas adotadas são quatro: (a) **revisão humana obrigatória** antes de qualquer medida contra o contribuinte; (b) **ação graduada** — risco alto num setor de baixa renda leva primeiro a contato, lembrete e oferta de parcelamento, e só depois a medidas restritivas; (c) **auditoria trimestral** com os mesmos testes e gatilho de suspensão (seção 4); e (d) **decisão explícita do gestor** sobre os limiares por quintil, registrada como opção disponível com o seu custo medido, e não adotada às escondidas.

## 3. Direito à explicação (LGPD, art. 20)

### 3.1 O que a lei exige

O art. 20 da LGPD dá ao titular o direito de pedir a revisão de decisões tomadas unicamente com base em tratamento automatizado que afetem os seus interesses, inclusive as que definem o seu perfil, e o § 1º obriga o controlador a fornecer "informações claras e adequadas a respeito dos critérios e dos procedimentos utilizados para a decisão automatizada". O § 2º permite à ANPD auditar o tratamento para verificar aspectos discriminatórios quando a explicação for negada por segredo comercial e industrial; o anexo A simula essa auditoria. O texto atual do *caput* é da Lei nº 13.853/2019, e o § 3º, que exigiria revisão por pessoa natural, foi vetado; a LGPD, portanto, não obriga a revisão humana, diferentemente do GDPR europeu, cujo art. 22 dá direito à intervenção humana (Goodman e Flaxman, 2017; Wachter et al., 2017). Silva e Silva (2023) mostram que os tribunais brasileiros ainda constroem o alcance desse direito. Este projeto adota a revisão humana mesmo assim, como regra de uso, porque a explicação só tem valor se alguém com poder de mudar a decisão a ler.

### 3.2 A técnica: contribuições exatas (SHAP linear)

A explicação usa os valores SHAP, que dividem a diferença entre o risco de um crédito e o risco de um crédito típico em contribuições de cada fator, de modo que a soma das contribuições reconstrói a previsão (Lundberg e Lee, 2017). Para a maioria dos modelos, esses valores são estimados por amostragem; para a regressão logística do M1, eles têm forma fechada: a contribuição de cada fator é o seu coeficiente multiplicado pelo valor padronizado do fator, e o valor de base é o intercepto. A explicação é, por isso, **exata**: somadas, as contribuições reproduzem o logaritmo da chance publicada com erro máximo de 1,1e-15 em todos os 105.779 créditos do teste. O LIME (Ribeiro et al., 2016) foi considerado e descartado, porque as suas explicações por amostragem local podem mudar entre execuções para o mesmo caso (Alvarez-Melis e Jaakkola, 2018), e uma explicação que muda sem que nada mude no caso não serve para fundamentar uma revisão.

### 3.3 Um exemplo real gerado pelo sistema

O exemplo foi escolhido por regra fixada no pré-registro, para evitar a escolha de um caso conveniente: é o crédito de maior risco previsto no teste de 2025, o crédito sintético 535945 (imóvel 107189, setor do quintil 1). O M1 estimou em 73,9% a chance de não pagamento até o vencimento, acima do limiar de 29,9%; o crédito de fato não foi pago, de modo que a previsão acertou. Um crédito típico do treino teria chance de 28,8%.

![Contribuição de cada fator para o risco do crédito do exemplo.](../../reports/sprint5/governanca/figuras/explicacao_exemplo.png)

A carta abaixo é o texto que o sistema produz para o contribuinte, montado a partir das contribuições exatas; a lista de conferência de Miller (2019) orientou a sua forma: a explicação é **contrastiva** (diz por que o risco é alto e não baixo, mostrando quanto ele cairia sem cada fator), **seletiva** (traz os três fatores de maior peso, e não todos) e **social** (usa os termos do leitor, não os do modelo).

> **Carta de explicação (exemplo).** O sistema de apoio da Secretaria de Finanças estimou em 73,9% a chance de o IPTU de 2025 deste imóvel ficar sem pagamento até o vencimento. Essa estimativa ficou acima do corte de 29,9% que o sistema usa para sugerir atenção prioritária ao analista. Três fatores pesaram mais: primeiro, o IPTU do ano anterior ficou sem pagamento até o vencimento (sem esse fator, a chance estimada cairia para 45,1%); segundo, 4 IPTUs anteriores do imóvel ficaram sem pagamento no vencimento (sem esse fator, 62,5%); terceiro, o IPTU anterior valia 5,8% do valor típico do ano, e imóveis de valor mais baixo atrasaram mais no histórico (sem esse fator, 68,2%). O sistema não conhece a sua renda, idade, cor, sexo ou saúde. Esta estimativa não é uma decisão: um servidor examina o caso antes de qualquer medida. Se algum dado estiver errado, por exemplo um pagamento não registrado, você pode pedir a correção e a revisão pelo canal indicado pela Prefeitura.

O contraste com o Q5 mostra que o mecanismo é o mesmo em qualquer área: o crédito de maior risco entre os imóveis de setores do Q5 (crédito 125690) teve chance estimada de 72,2%, pelos mesmos três fatores, com o valor relativo de 0,474. O que difere entre os quintis não é a regra, e sim a frequência com que os fatores aparecem em cada um.

### 3.4 A explicação foi avaliada

Uma explicação precisa ser avaliada antes de ser oferecida, e Doshi-Velez e Kim (2017) distinguem a avaliação funcional, feita sem pessoas, da avaliação com pessoas. A avaliação funcional deste projeto tem quatro partes. A **fidelidade** é exata, como mostrado na seção 3.2, e é conferida por teste automatizado. A **estabilidade** foi medida comparando a explicação do exemplo com a dos 20 créditos mais parecidos: a similaridade de cosseno mínima foi 0,9999, e em 100% dos vizinhos o fator principal foi o mesmo. A **seleção** dos fatores segue o peso medido, e a **importância global** confirma que os fatores da carta são os que mais pesam no modelo como um todo:

| fator | queda da AP ao embaralhar (validação) | |φ| médio no teste (log-chance) | AUC para separar Q1 de Q5 |
|---|---|---|---|
| IPTU do ano anterior sem pagamento | 0,1378 | 0,622 | 0,682 |
| valor do IPTU anterior / mediana | 0,0345 | 0,218 | 0,969 |
| nº de IPTUs anteriores sem pagamento | 0,0156 | 0,171 | 0,774 |
| nº de débitos em aberto em 1º/jan | 0,0000 | 0,001 | 0,710 |
| nº de anos de histórico | 0,0000 | 0,100 | 0,500 |

A quarta parte, a **acionabilidade**, trouxe um achado que o relatório não pode esconder. A explicação contrafactual pergunta o que precisaria mudar para o resultado mudar (Wachter et al., 2017), e o único fator que o contribuinte pode mudar por conta própria é o número de débitos em aberto. Esse fator, porém, pesa quase nada e, no pacote v3, tem até o sinal invertido: cada débito quitado aumenta a log-chance em 0,0016, de modo que nenhuma quitação leva o crédito para baixo do limiar. O modelo decide, portanto, quase só pelo histórico, que o contribuinte não pode apagar. Essa dependência do passado tem duas consequências: a contestação deve concentrar-se na exatidão dos dados do histórico e na proporcionalidade da ação, e não na promessa de que pagar agora muda a estimativa; e a política de uso deve impedir que um passado de atraso marque a pessoa indefinidamente, o que reforça a revisão humana e a ação graduada.

A avaliação com pessoas ficou incompleta e é declarada como limite: a carta não foi testada com contribuintes, e um teste de leitura com os integrantes da equipe seria uma amostra pequena e não representativa. A recomendação é testar a carta com usuários reais do Resolve Palmas antes do uso.

## 4. Impactos sociais e recomendações de uso responsável e auditoria

### 4.1 Quem ganha, quem pode perder e o que reduz o dano

O impacto de um sistema de cobrança não se distribui igualmente, e a matriz abaixo traduz os números das seções anteriores em consequências para pessoas.

| grupo afetado | benefício possível | dano possível | medida |
|---|---|---|---|
| contribuintes de setores de baixa renda | contato precoce, lembrete e parcelamento antes do agravamento da dívida | cobrança indevida (45,4% de falsos positivos no Q1) e estigma territorial pelo mapa de risco | revisão humana; ação graduada; supressão de setores com menos de 10 imóveis; auditoria trimestral |
| contribuintes de setores de alta renda | — | maior presença na fila, pelo valor da dívida e pela chance de pagar prevista | equidade vertical declarada; a fila mostra o critério (valor da dívida × chance de pagar) |
| beneficiários do IPTU Social | ficam fora de todo tratamento preditivo | cadastro desatualizado deixaria um beneficiário sem proteção | porta única com falha segura; atualização do cadastro a cada lote; contestação |
| pessoas com pouca familiaridade digital | — | dificuldade de contestar | canal presencial (unidades do Resolve Palmas, já usadas para a isenção; Conexão Tocantins, 2025) |
| analistas da Sefin | priorização com critério explícito | confiança excessiva no score | treinamento; exibição dos erros e dos limites no painel |
| Município | arrecadação com transparência | dano à confiança pública e sanções administrativas (Brito, 2026, slide 13) | este RIA, o Model Card e a auditoria publicados |

### 4.2 Regras de uso responsável

O uso responsável do sistema depende de regras que a técnica sozinha não garante, e por isso elas valem como condição de uso: o score nunca é a única base de uma medida contra o contribuinte; o M2 não decide nada até haver dado real de recuperação; os beneficiários do IPTU Social não são pontuados; o modelo é refeito e este relatório é revisto antes de qualquer uso com dados reais; e qualquer finalidade nova — crédito, benefício social, fiscalização de outra natureza — exige nova avaliação de impacto. Selbst et al. (2019) mostram que um sistema justo no laboratório pode ser injusto no uso, porque a equidade é propriedade do sistema sociotécnico inteiro, e não do modelo.

### 4.3 Auditoria periódica e gatilho de suspensão

A governança de dados não é um projeto com fim, e sim um processo contínuo (Brito, 2026, slide 18), e a auditoria proposta tem calendário, medidas e consequências. A cada trimestre e a cada novo lote ou modelo, uma comissão formada pela Sefin, pelo encarregado e pelo controle interno refaz os três testes por quintil, região e setor, a calibração por quintil, a composição da fila, a deriva dos atributos e a contagem de excluídos do IPTU Social, com os mesmos scripts deste relatório (`scripts/analisar_governanca_sprint5.py`). O gatilho de suspensão do uso do M1 dispara quando a razão de falsos positivos entre quintis fica abaixo de 0,8 com intervalo inteiro abaixo desse valor por dois trimestres seguidos, ou quando a AP cai abaixo do intervalo registrado no Model Card; a ausência do atestado do IPTU Social já bloqueia o lote automaticamente. O roteiro segue a auditoria interna de ponta a ponta de Raji et al. (2020) e as funções de mapear, medir, gerenciar e governar do NIST AI RMF (NIST, 2023), e o relatório de cada auditoria é publicado, em atenção ao princípio da transparência (LGPD, art. 6º, VI).

## Conclusão

Este relatório mostrou que o sistema pode ser usado de forma lícita e transparente, desde que dentro de limites que a técnica, sozinha, não garante. Do ponto de vista da proteção de dados, o tratamento tem base legal na obrigação de arrecadar, dispensa o dado sensível e retira os beneficiários do IPTU Social de todo tratamento preditivo, com prova automatizada. Do ponto de vista da equidade, o modelo M1 concentra atenção e erro nos setores de menor renda, a fila de cobrança se concentra nos de maior renda, e nenhuma das mitigações técnicas medidas passou no critério fixado antes; a resposta adotada está na política de uso — revisão humana, ação graduada e auditoria com gatilho —, e a escolha entre equidade de erros e recall fica documentada para o gestor. Do ponto de vista da explicação, o sistema produz uma explicação exata e compreensível, que revelou um limite do próprio modelo: ele decide pelo passado do contribuinte. A síntese dessas três análises é que o MVP não está pronto para decidir sobre cidadãos, mas está pronto para ser avaliado por uma prefeitura, porque mostra com honestidade o que faz, onde erra e o que precisa mudar.

## Anexo A — Parecer simulado sob a ótica de um agente de fiscalização da ANPD

> **Exercício acadêmico.** Este anexo imita, para fins didáticos, a análise que um agente de fiscalização da Autoridade Nacional de Proteção de Dados faria ao exercer a auditoria prevista no art. 20, § 2º, da LGPD. Não é documento da ANPD nem expressa a posição da autoridade.

**A.1 Relatório.** A Secretaria Municipal de Finanças de Palmas, na condição hipotética de controladora, apresenta um sistema que estima o risco de não pagamento de créditos de IPTU (M1) e ordena a carteira da dívida ativa para o contato dos analistas. O sistema trata pseudônimos de devedores, créditos tributários, atributos derivados do histórico de pagamento, scores e, para auditoria, agregados territoriais do IBGE; exclui os beneficiários da isenção do art. 20, II, do Código Tributário Municipal. Os dados do protótipo são sintéticos.

**A.2 Fundamentação.** A análise considera os princípios da finalidade, da necessidade, da transparência, da não discriminação e da responsabilização (LGPD, art. 6º, I, III, VI, IX e X); a base legal do cumprimento de obrigação legal e o regime do poder público (arts. 7º, II, e 23); o regime do dado sensível (art. 11); o direito de revisão e de explicação (art. 20); o registro das operações, o relatório de impacto e o encarregado (arts. 37, 38 e 41); e o dever de segurança (art. 46), à luz do direito fundamental à proteção de dados (CF, art. 5º, LXXIX).

**A.3 Análise.** Seis pontos estão **conformes**: a base legal é adequada e o consentimento foi corretamente afastado; a minimização é efetiva, pois a categoria do beneficiário — dado sensível no caso da deficiência — não entra no sistema; a exclusão dos beneficiários é verificável por teste automatizado e por atestado sem lista nominal; a segurança detecta adulteração e falha de forma segura; a explicação é exata e acompanhada de canal de revisão; e o processo deixou trilha de auditoria. Sete pontos são **pendências ou não conformidades**: (1) o encarregado e o canal de atendimento não foram designados (art. 41); (2) o M1 apresenta disparidade de falsos positivos entre quintis de renda sem mitigação técnica adotada, o que exige vigilância à luz do art. 6º, IX, ainda que haja salvaguardas de uso; (3) um atributo autorizado carrega a renda proibida, o que torna a proibição do atributo insuficiente como garantia; (4) no pacote v3, a fila usa a chance de pagamento prevista por um M2 treinado numa regra imposta, que concentra o contato nos setores de maior renda e pode deixar as dívidas dos setores pobres prescreverem sem contato; o uso exige cobertura mínima por setor e a ressalva de que o M2 não foi validado com dados reais; (5) a carta de explicação não foi testada com titulares; (6) a política de retenção é proposta, não aprovada; (7) não há RIPD formal emitido pelo controlador, apenas este esqueleto, e todos os números se referem a dados sintéticos.

**A.4 Conclusão.** O tratamento está **conforme com ressalvas para uso experimental** e **não apto para uso em produção** enquanto as pendências 1, 2, 5, 6 e 7 não forem resolvidas. A conduta da equipe — medir, publicar e discutir os vieses em vez de escondê-los — atende ao princípio da responsabilização e seria considerada circunstância favorável em eventual processo.

**A.5 Medidas prioritárias.** As cinco medidas recomendadas são: designar o encarregado e publicar o canal de contestação, com atendimento presencial; formalizar o protocolo de revisão humana e de ação graduada antes de qualquer medida restritiva; instituir a auditoria trimestral com gatilho de suspensão e publicação dos resultados; reavaliar o atributo de valor relativo do imóvel como intermediário da renda; e refazer este relatório, o Model Card e o RIPD sobre dados reais, com teste da carta de explicação junto aos titulares.

## Referências

ABEDIN; CHI; UDDIN et al. Tax Default Prediction Using Feature Transformation-Based Machine Learning. *IEEE Access*, v. 9, p. 19864-19881, 2021. DOI: [10.1109/ACCESS.2020.3048018](https://doi.org/10.1109/ACCESS.2020.3048018).

ALM; HAWLEY; LEE et al. Property tax delinquency and its spillover effects on nearby properties. *Regional Science and Urban Economics*, v. 58, p. 71-77, 2016. DOI: [10.1016/j.regsciurbeco.2016.02.006](https://doi.org/10.1016/j.regsciurbeco.2016.02.006).

ALM; HODGE; SANDS et al. Detroit Property Tax Delinquency: Social Contract in Crisis. *Public Finance and Management*, v. 14, n. 3, p. 280-305, 2014. DOI: [10.1177/152397211401400302](https://doi.org/10.1177/152397211401400302).

ALVAREZ-MELIS; JAAKKOLA. On the Robustness of Interpretability Methods. *arXiv*, 2018. DOI: [10.48550/arXiv.1806.08049](https://doi.org/10.48550/arXiv.1806.08049).

AMICO; VAN KEILEGOM. Cure Models in Survival Analysis. *Annual Review of Statistics and Its Application*, v. 5, n. 1, p. 311-342, 2018. DOI: [10.1146/annurev-statistics-031017-100101](https://doi.org/10.1146/annurev-statistics-031017-100101).

AUTORIDADE NACIONAL DE PROTEÇÃO DE DADOS (ANPD). *Guia Orientativo: Atuação do Encarregado pelo Tratamento de Dados Pessoais*. Brasília: ANPD. Disponível em: https://www.gov.br/anpd/pt-br/centrais-de-conteudo/materiais-educativos-e-publicacoes/guia_da_atuacao_do_encarregado_anpd.pdf (consultado em 23/11/2026). Sem DOI.

AUTORIDADE NACIONAL DE PROTEÇÃO DE DADOS (ANPD). *Guia orientativo: Tratamento de dados pessoais pelo Poder Público*. Brasília: ANPD. Publicado em 22/11/2024, modificado em 23/01/2025. Disponível em: https://www.gov.br/anpd/pt-br/centrais-de-conteudo/materiais-educativos-e-publicacoes/guia_orientativo_tratamento_de_dados_pessoais_pelo_poder_publico (consultado em 23/11/2026), 2024. Sem DOI.

BAROCAS, SOLON; SELBST, ANDREW D. Big Data�s Disparate Impact. *clr*, 2016. DOI: [10.15779/Z38BG31](https://doi.org/10.15779/Z38BG31).

BENJAMINI; HOCHBERG. Controlling the False Discovery Rate: A Practical and Powerful Approach to Multiple Testing. *Journal of the Royal Statistical Society Series B: Statistical Methodology*, v. 57, n. 1, p. 289-300, 1995. DOI: [10.1111/j.2517-6161.1995.tb02031.x](https://doi.org/10.1111/j.2517-6161.1995.tb02031.x).

BLACK; ELZAYN; CHOULDECHOVA et al. Algorithmic Fairness and Vertical Equity: Income Fairness with IRS Tax Audit Models. *2022 ACM Conference on Fairness Accountability and Transparency*, p. 1479-1503, 2022. DOI: [10.1145/3531146.3533204](https://doi.org/10.1145/3531146.3533204).

BRASIL. *Constituição da República Federativa do Brasil de 1988, art. 5º, LXXIX (incluído pela Emenda Constitucional nº 115, de 2022)*. Disponível em: https://www.planalto.gov.br/ccivil_03/constituicao/constituicao.htm (consultado em 23/11/2026), 2022. Sem DOI.

BRASIL. *Lei Complementar nº 101, de 4 de maio de 2000 — Lei de Responsabilidade Fiscal*. Disponível em: https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp101.htm (consultado em 23/11/2026; art. 11), 2000. Sem DOI.

BRASIL. *Lei nº 10.741, de 1º de outubro de 2003 — Estatuto da Pessoa Idosa*. Disponível em: https://www.planalto.gov.br/ccivil_03/leis/2003/l10.741.htm (consultado em 23/11/2026; art. 1º, redação da Lei nº 14.423/2022: 60 anos ou mais), 2003. Sem DOI.

BRASIL. *Lei nº 13.146, de 6 de julho de 2015 — Lei Brasileira de Inclusão da Pessoa com Deficiência*. Disponível em: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2015/lei/l13146.htm (consultado em 23/11/2026; arts. 2º e 4º), 2015. Sem DOI.

BRASIL. *Lei nº 13.709, de 14 de agosto de 2018 — Lei Geral de Proteção de Dados Pessoais (LGPD), texto compilado*. Disponível em: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm (consultado em 23/11/2026; arts. 5º, 6º, 7º, 11, 16, 18, 19, 20, 23, 33, 37, 38, 41 e 46 conferidos; art. 20 com redação da Lei nº 13.853/2019 e § 3º vetado), 2018. Sem DOI.

BRASIL. *Lei nº 5.172, de 25 de outubro de 1966 — Código Tributário Nacional, texto compilado*. Disponível em: https://www.planalto.gov.br/ccivil_03/leis/l5172compilado.htm (consultado em 23/11/2026 por leitura automatizada da página oficial, que este ambiente não conseguiu baixar por inteiro; arts. 142, 173, 174, 198, 201 e 204), 1966. Sem DOI.

BRASIL. *Lei nº 6.830, de 22 de setembro de 1980 — Lei de Execução Fiscal*. Disponível em: https://www.planalto.gov.br/ccivil_03/leis/l6830.htm (consultado em 23/11/2026; art. 1º), 1980. Sem DOI.

BRASIL. Tesouro Nacional (SICONFI). *Declaração de Contas Anuais (DCA), Anexo I-AB — balanço patrimonial do Município de Palmas (TO), exercícios de 2015 a 2025*. API de dados do SICONFI: https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca (coletado em 23/11/2026 por scripts/coletar_estoque_divida_ativa.py). Sem DOI.

BRITO, George R. *GDPR e Governança de Dados: análise comparativa de requisitos legais GDPR × LGPD (Aula 04)*. Material didático do Módulo 7 (Ética em Dados, Impactos Sociais e LGPD), BIINAR/UFT, 2026; slides 5, 9, 14, 16 e 18, 2026. Sem DOI.

BROWN; CAI; DASGUPTA. Interval Estimation for a Binomial Proportion. *Statistical Science*, v. 16, n. 2, p. 101-133, 2001. DOI: [10.1214/ss/1009213286](https://doi.org/10.1214/ss/1009213286).

CHICCO; JURMAN. The advantages of the Matthews correlation coefficient (MCC) over F1 score and accuracy in binary classification evaluation. *BMC Genomics*, v. 21, n. 1, 2020. DOI: [10.1186/s12864-019-6413-7](https://doi.org/10.1186/s12864-019-6413-7).

CHIRICO; INMAN; LOEFFLER et al. DETERRING PROPERTY TAX DELINQUENCY IN PHILADELPHIA: AN EXPERIMENTAL EVALUATION OF NUDGE STRATEGIES. *National Tax Journal*, v. 72, n. 3, p. 479-506, 2019. DOI: [10.17310/ntj.2019.3.01](https://doi.org/10.17310/ntj.2019.3.01).

CHOULDECHOVA. Fair Prediction with Disparate Impact: A Study of Bias in Recidivism Prediction Instruments. *Big Data*, v. 5, n. 2, p. 153-163, 2017. DOI: [10.1089/big.2016.0047](https://doi.org/10.1089/big.2016.0047).

CONEXÃO TOCANTINS. *Prefeitura de Palmas isenta mais de 30 mil imóveis do IPTU 2026*. Notícia de 14/02/2026. Disponível em: https://conexaoto.com.br/2026/02/14/prefeitura-de-palmas-isenta-mais-de-30-mil-imoveis-do-iptu-2026 (consultado em 23/11/2026), 2026. Sem DOI.

CONEXÃO TOCANTINS. *Prefeitura de Palmas isenta mais de 31 mil contribuintes do IPTU 2025*. Notícia de 19/02/2025. Disponível em: https://www.conexaoto.com.br/2025/02/19/prefeitura-de-palmas-isenta-mais-de-31-mil-contribuintes-do-iptu-2025 (consultado em 23/11/2026), 2025. Sem DOI.

CORBETT-DAVIES; PIERSON; FELLER et al. Algorithmic Decision Making and the Cost of Fairness. *Proceedings of the 23rd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining*, p. 797-806, 2017. DOI: [10.1145/3097983.3098095](https://doi.org/10.1145/3097983.3098095).

DIRICK; CLAESKENS; BAESENS. Time to default in credit scoring using survival analysis: a benchmark study. *Journal of the Operational Research Society*, v. 68, n. 6, p. 652-665, 2017. DOI: [10.1057/s41274-016-0128-9](https://doi.org/10.1057/s41274-016-0128-9).

DOSHI-VELEZ; KIM. Towards A Rigorous Science of Interpretable Machine Learning. *arXiv*, 2017. DOI: [10.48550/arXiv.1702.08608](https://doi.org/10.48550/arXiv.1702.08608).

DWORK; HARDT; PITASSI et al. Fairness through awareness. *Proceedings of the 3rd Innovations in Theoretical Computer Science Conference*, p. 214-226, 2012. DOI: [10.1145/2090236.2090255](https://doi.org/10.1145/2090236.2090255).

EFRON. Bootstrap Methods: Another Look at the Jackknife. *The Annals of Statistics*, v. 7, n. 1, p. 1-26, 1979. DOI: [10.1214/aos/1176344552](https://doi.org/10.1214/aos/1176344552).

FAREWELL. The Use of Mixture Models for the Analysis of Survival Data with Long-Term Survivors. *Biometrics*, v. 38, n. 4, p. 1041, 1982. DOI: [10.2307/2529885](https://doi.org/10.2307/2529885).

FELDMAN; FRIEDLER; MOELLER et al. Certifying and Removing Disparate Impact. *Proceedings of the 21th ACM SIGKDD International Conference on Knowledge Discovery and Data Mining*, p. 259-268, 2015. DOI: [10.1145/2783258.2783311](https://doi.org/10.1145/2783258.2783311).

FRIEDLER; SCHEIDEGGER; VENKATASUBRAMANIAN. The (Im)possibility of fairness: different value systems require different mechanisms for fair decision making. *Communications of the ACM*, v. 64, n. 4, p. 136-143, 2021. DOI: [10.1145/3433949](https://doi.org/10.1145/3433949).

GEBRU; MORGENSTERN; VECCHIONE et al. Datasheets for datasets. *Communications of the ACM*, v. 64, n. 12, p. 86-92, 2021. DOI: [10.1145/3458723](https://doi.org/10.1145/3458723).

GERING; PINTO; VIEIRA. Determinantes da Inadimplência do IPTU no Município de Santa Maria/RS. *Desenvolvimento em Questão*, v. 19, n. 55, p. 115-131, 2021. DOI: [10.21527/2237-6453.2021.55.10665](https://doi.org/10.21527/2237-6453.2021.55.10665).

GOBBO; RAIHER. IPTU NO MUNICÍPIO DE PONTA GROSSA: INADIMPLÊNCIA E SUA CORRELAÇÃO COM A SEGREGAÇÃO RESIDENCIAL. *RDE – Revista de Desenvolvimento Econômico*, v. 3, n. 50, p. 148-172, 2021. DOI: [10.36810/rde.v3i50.7171](https://doi.org/10.36810/rde.v3i50.7171).

GOODMAN; FLAXMAN. European Union Regulations on Algorithmic Decision Making and a “Right to Explanation”. *AI Magazine*, v. 38, n. 3, p. 50-57, 2017. DOI: [10.1609/aimag.v38i3.2741](https://doi.org/10.1609/aimag.v38i3.2741).

HARDT; PRICE; SREBRO. Equality of Opportunity in Supervised Learning. *arXiv*, 2016. DOI: [10.48550/arXiv.1610.02413](https://doi.org/10.48550/arXiv.1610.02413).

HÖGLUND. Tax payment default prediction using genetic algorithm-based variable selection. *Expert Systems with Applications*, v. 88, p. 368-375, 2017. DOI: [10.1016/j.eswa.2017.07.027](https://doi.org/10.1016/j.eswa.2017.07.027).

KAMINSKI; MALGIERI. Algorithmic impact assessments under the GDPR: producing multi-layered explanations. *International Data Privacy Law*, v. 11, n. 2, p. 125-144, 2021. DOI: [10.1093/idpl/ipaa020](https://doi.org/10.1093/idpl/ipaa020).

KAMIRAN; CALDERS. Data preprocessing techniques for classification without discrimination. *Knowledge and Information Systems*, v. 33, n. 1, p. 1-33, 2012. DOI: [10.1007/s10115-011-0463-8](https://doi.org/10.1007/s10115-011-0463-8).

KEARNS; NEEL; ROTH et al. Preventing Fairness Gerrymandering: Auditing and Learning for Subgroup Fairness. *arXiv*, 2017. DOI: [10.48550/arXiv.1711.05144](https://doi.org/10.48550/arXiv.1711.05144).

KLEINBERG; MULLAINATHAN; RAGHAVAN. Inherent Trade-Offs in the Fair Determination of Risk Scores. *LIPIcs, Volume 67, ITCS 2017*, 2017. DOI: [10.4230/LIPIcs.ITCS.2017.43](https://doi.org/10.4230/LIPIcs.ITCS.2017.43).

KRIEBEL; YAM. Forecasting recoveries in debt collection: Debt collectors and information production. *European Financial Management*, v. 26, n. 3, p. 537-559, 2020. DOI: [10.1111/eufm.12242](https://doi.org/10.1111/eufm.12242).

LIPTON; CHOULDECHOVA; MCAULEY. Does mitigating ML's impact disparity require treatment disparity?. *arXiv*, 2017. DOI: [10.48550/arXiv.1711.07076](https://doi.org/10.48550/arXiv.1711.07076).

LUNDBERG; LEE. A Unified Approach to Interpreting Model Predictions. *arXiv*, 2017. DOI: [10.48550/arXiv.1705.07874](https://doi.org/10.48550/arXiv.1705.07874).

MATTHEWS. Comparison of the predicted and observed secondary structure of T4 phage lysozyme. *Biochimica et Biophysica Acta (BBA) - Protein Structure*, v. 405, n. 2, p. 442-451, 1975. DOI: [10.1016/0005-2795(75)90109-9](https://doi.org/10.1016/0005-2795(75)90109-9).

MCFADDEN. A Method of Simulated Moments for Estimation of Discrete Response Models Without Numerical Integration. *Econometrica*, v. 57, n. 5, p. 995, 1989. DOI: [10.2307/1913621](https://doi.org/10.2307/1913621).

METCALF; MOSS; WATKINS et al. Algorithmic Impact Assessments and Accountability: The Co-construction of Impacts. *Proceedings of the 2021 ACM Conference on Fairness, Accountability, and Transparency*, p. 735-746, 2021. DOI: [10.1145/3442188.3445935](https://doi.org/10.1145/3442188.3445935).

MILLER. Explanation in artificial intelligence: Insights from the social sciences. *Artificial Intelligence*, v. 267, p. 1-38, 2019. DOI: [10.1016/j.artint.2018.07.007](https://doi.org/10.1016/j.artint.2018.07.007).

MITCHELL; POTASH; BAROCAS et al. Algorithmic Fairness: Choices, Assumptions, and Definitions. *Annual Review of Statistics and Its Application*, v. 8, n. 1, p. 141-163, 2021. DOI: [10.1146/annurev-statistics-042720-125902](https://doi.org/10.1146/annurev-statistics-042720-125902).

MITCHELL; WU; ZALDIVAR et al. Model Cards for Model Reporting. *Proceedings of the Conference on Fairness, Accountability, and Transparency*, p. 220-229, 2019. DOI: [10.1145/3287560.3287596](https://doi.org/10.1145/3287560.3287596).

O'FLAHERTY. The option value of tax delinquency: Theory. *Journal of Urban Economics*, v. 28, n. 3, p. 287-317, 1990. DOI: [10.1016/0094-1190(90)90030-Q](https://doi.org/10.1016/0094-1190(90)90030-Q).

OECD. Working Smarter in Tax Debt Management. *OECD*, 2014. DOI: [10.1787/9789264223257-en](https://doi.org/10.1787/9789264223257-en).

PALMAS (TO). *Lei Complementar nº 285, de 31 de outubro de 2013 — Código Tributário do Município de Palmas, texto consolidado (versão de 21/02/2024)*. Disponível em: https://legislativo.palmas.to.gov.br/media/leis/lei-complementar-285-2013-10-31-21-2-2024-17-23-49.pdf (consultado em 23/11/2026; art. 20, II, a–d, e § 1º; art. 20, III), 2013. Sem DOI.

PASSI; BAROCAS. Problem Formulation and Fairness. *Proceedings of the Conference on Fairness, Accountability, and Transparency*, p. 39-48, 2019. DOI: [10.1145/3287560.3287567](https://doi.org/10.1145/3287560.3287567).

PLEISS; RAGHAVAN; WU et al. On Fairness and Calibration. *arXiv*, 2017. DOI: [10.48550/arXiv.1709.02012](https://doi.org/10.48550/arXiv.1709.02012).

PRATA, David Nadler (coord.). *Prova de conceito — Inteligência Tributária de Palmas-TO: carteira sintética de contribuintes (src/sintetico.py)*. Material da coordenação do PI2, UFT/BIINAR, Eixo II, 2026/2; carteira recebida como DADOS SPRINT 3/carteira_contribuintes.csv, 2026. Sem DOI.

PRATA, David Nadler (coord.). *Tarefa do Projeto Integrador — Sprint 5: Governança e Ética (Model Card, fairness e Relatório de Impacto Algorítmico)*. UFT/BIINAR, Eixo II, 2026/2, 2026. Sem DOI.

RAJI; SMART; WHITE et al. Closing the AI accountability gap: defining an end-to-end framework for internal algorithmic auditing. *Proceedings of the 2020 Conference on Fairness, Accountability, and Transparency*, p. 33-44, 2020. DOI: [10.1145/3351095.3372873](https://doi.org/10.1145/3351095.3372873).

RIBEIRO; SINGH; GUESTRIN. "Why Should I Trust You?": Explaining the Predictions of Any Classifier. *Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining*, p. 1135-1144, 2016. DOI: [10.1145/2939672.2939778](https://doi.org/10.1145/2939672.2939778).

ROBINSON. Ecological Correlations and the Behavior of Individuals. *American Sociological Review*, v. 15, n. 3, p. 351, 1950. DOI: [10.2307/2087176](https://doi.org/10.2307/2087176).

RODOLFA; LAMBA; GHANI. Empirical observation of negligible fairness–accuracy trade-offs in machine learning for public policy. *Nature Machine Intelligence*, v. 3, n. 10, p. 896-904, 2021. DOI: [10.1038/s42256-021-00396-x](https://doi.org/10.1038/s42256-021-00396-x).

ROTH; BOBKO; SWITZER. Modeling the behavior of the 4/5ths rule for determining adverse impact: Reasons for caution.. *Journal of Applied Psychology*, v. 91, n. 3, p. 507-522, 2006. DOI: [10.1037/0021-9010.91.3.507](https://doi.org/10.1037/0021-9010.91.3.507).

SARLET. PROTEÇÃO DE DADOS PESSOAIS COMO DIREITO FUNDAMENTAL NA CONSTITUIÇÃO FEDERAL BRASILEIRA DE 1988. *Revista Brasileira de Direitos Fundamentais &amp; Justiça*, v. 14, n. 42, p. 179-218, 2020. DOI: [10.30899/dfj.v14i42.875](https://doi.org/10.30899/dfj.v14i42.875).

SELBST; BOYD; FRIEDLER et al. Fairness and Abstraction in Sociotechnical Systems. *Proceedings of the Conference on Fairness, Accountability, and Transparency*, p. 59-68, 2019. DOI: [10.1145/3287560.3287598](https://doi.org/10.1145/3287560.3287598).

SELBST; POWLES. Meaningful information and the right to explanation. *International Data Privacy Law*, v. 7, n. 4, p. 233-242, 2017. DOI: [10.1093/idpl/ipx022](https://doi.org/10.1093/idpl/ipx022).

SILVA; SILVA. A VISÃO DOS TRIBUNAIS SOBRE A REVISÃO DAS DECISÕES AUTOMATIZADAS À LUZ DO ART. 20 DA LGPD. *Revista Vertentes do Direito*, v. 10, n. 2, p. 584-612, 2023. DOI: [10.20873/uft.2359-0106.2023.v10n2.p584-612](https://doi.org/10.20873/uft.2359-0106.2023.v10n2.p584-612).

STEPANOVA; THOMAS. Survival Analysis Methods for Personal Loan Data. *Operations Research*, v. 50, n. 2, p. 277-289, 2002. DOI: [10.1287/opre.50.2.277.426](https://doi.org/10.1287/opre.50.2.277.426).

STRYKER, Cole. *Governança de agentes de IA: grandes desafios, grandes oportunidades*. IBM Think (sem data na página). Disponível em: https://www.ibm.com/br-pt/think/insights/ai-agent-governance (consultado em 23/11/2026). Sem DOI.

SURESH; GUTTAG. A Framework for Understanding Sources of Harm throughout the Machine Learning Life Cycle. *Equity and Access in Algorithms, Mechanisms, and Optimization*, p. 1-9, 2021. DOI: [10.1145/3465416.3483305](https://doi.org/10.1145/3465416.3483305).

SWEENEY. k-ANONYMITY: A MODEL FOR PROTECTING PRIVACY. *International Journal of Uncertainty, Fuzziness and Knowledge-Based Systems*, v. 10, n. 05, p. 557-570, 2002. DOI: [10.1142/S0218488502001648](https://doi.org/10.1142/S0218488502001648).

TABASSI. Artificial Intelligence Risk Management Framework (AI RMF 1.0). *National Institute of Standards and Technology (U.S.)*, 2023. DOI: [10.6028/NIST.AI.100-1](https://doi.org/10.6028/NIST.AI.100-1).

TONG; MUES; THOMAS. Mixture cure models in credit scoring: If and when borrowers default. *European Journal of Operational Research*, v. 218, n. 1, p. 132-139, 2012. DOI: [10.1016/j.ejor.2011.10.007](https://doi.org/10.1016/j.ejor.2011.10.007).

VAUPEL; MANTON; STALLARD. The impact of heterogeneity in individual frailty on the dynamics of mortality. *Demography*, v. 16, n. 3, p. 439-454, 1979. DOI: [10.2307/2061224](https://doi.org/10.2307/2061224).

VERMA; RUBIN. Fairness definitions explained. *Proceedings of the International Workshop on Software Fairness*, p. 1-7, 2018. DOI: [10.1145/3194770.3194776](https://doi.org/10.1145/3194770.3194776).

WACHTER; MITTELSTADT; RUSSELL. Counterfactual Explanations Without Opening the Black Box: Automated Decisions and the GDPR. *SSRN Electronic Journal*, 2017. DOI: [10.2139/ssrn.3063289](https://doi.org/10.2139/ssrn.3063289).

ZAFAR; VALERA; GOMEZ RODRIGUEZ et al. Fairness Beyond Disparate Treatment &amp; Disparate Impact: Learning Classification without Disparate Mistreatment. *Proceedings of the 26th International Conference on World Wide Web*, p. 1171-1180, 2017. DOI: [10.1145/3038912.3052660](https://doi.org/10.1145/3038912.3052660).
