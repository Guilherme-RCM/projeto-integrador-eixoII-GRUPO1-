# Decisões de arquitetura da Sprint 5 (ADR-ML-11 a ADR-ML-13)

Os registros de decisão continuam a numeração da Sprint 4 (`docs/sprint4/ADRs.md`, ADR-ML-01 a ADR-ML-10). Cada registro diz o contexto que obrigou a decidir, a decisão, as alternativas descartadas e as consequências, porque uma decisão sem o seu porquê não pode ser revista com critério.

## ADR-ML-11 — Proteção do IPTU Social por porta única, mínima e com falha segura

**Contexto.** O enunciado da Sprint 5 exige que os beneficiários do IPTU Social (Código Tributário de Palmas, LC nº 285/2013, art. 20, II) fiquem fora das ações preditivas de cobrança, com teste que o comprove. Os dados sintéticos não identificam beneficiários, e o sistema tem dois caminhos que leem a base de créditos: o treino e o lote do painel.

**Decisão.** A exclusão é feita por uma única função, `pipeline/governanca/protecao.aplicar`, chamada logo depois de `dados.carregar_base` no treino e no lote, antes de qualquer fotografia ou score. A função lê do cadastro só o pseudônimo do imóvel e a vigência; recusa cadastro ausente, vazio, ilegível, malformado ou com SHA-256 diferente do autorizado no protocolo; e devolve um atestado só com contagens e hash. A regra entra na definição do modelo (`config.definicao_modelos`), e o painel recusa lote sem atestado quando o pacote foi treinado sob a regra. O usuário decidiu, em 23/11/2026, que a exclusão vale para o treino e para a pontuação, com novo pacote (v2).

**Alternativas descartadas.** Filtrar só a lista exibida no painel foi descartado, porque o score dos protegidos continuaria calculado e guardado, o que já é tratamento de dado pessoal (LGPD, art. 5º, X). Excluir só na pontuação, mantendo o pacote v1, foi descartado pelo usuário, porque o modelo continuaria aprendendo sobre uma população que não vai pontuar e com dados de quem a política pública protege. Levar a categoria do beneficiário até a cobrança foi descartado por minimização: a deficiência é dado sensível (art. 5º, II), e a cobrança não precisa dela.

**Consequências.** O pacote v1 fica intacto e reproduzível sob `configs/sprint4.yaml`; o v2 é o padrão do painel. Um cadastro desatualizado deixaria um beneficiário sem proteção, e por isso a sincronização do cadastro a cada lote vira requisito de operação. Os testes de `tests/governanca/test_iptu_social.py` e a varredura do lote ativo pelo verificador são a prova contínua da decisão.

## ADR-ML-12 — Decisão de equidade: nenhuma mitigação técnica adotada; resposta na política de uso

**Contexto.** A análise pré-registrada (`configs/governanca_sprint5.yaml`) mostrou que o M1 marca e erra mais sobre os setores de menor renda e que a fila de cobrança, ordenada pelo valor esperado, concentra-se nos de maior renda (RIA, seção 2). Duas mitigações foram medidas contra um critério fixado antes: distância de falsos positivos entre quintis reduzida pelo menos à metade, sem perder mais de 5 pontos de recall nem de precisão.

**Decisão.** Nenhuma técnica é adotada no modelo, porque nenhuma passou no critério: os limiares por quintil cortaram a distância de falsos positivos em cerca de 88%, mas perderam quase 9 pontos de recall; a reponderação cortou cerca de um terço e baixou a *average precision*. A resposta adotada fica na política de uso: revisão humana obrigatória antes de qualquer medida, ação graduada (contato e parcelamento antes de medida restritiva nos setores de risco alto e baixa renda), auditoria trimestral com gatilho de suspensão e declaração explícita de que o M2 não decide. Os limiares por quintil ficam documentados como opção disponível para decisão do gestor, com o custo medido.

**Alternativas descartadas.** Adotar os limiares por quintil mesmo fora do critério foi descartado, porque mudar o critério depois de ver o resultado anularia o pré-registro, e porque usar a renda do setor na decisão cria tratamento diferenciado que precisa de decisão política e jurídica, não técnica (Lipton et al., 2017). Trocar o modelo pelo Random Forest vetorial da Sprint 4 foi descartado pelo mesmo motivo registrado no ADR-ML-10: melhora a calibração por quintil e piora os falsos positivos do Q1.

**Consequências.** O Model Card e o RIA publicam a disparidade em vez de escondê-la; a auditoria trimestral reavalia a decisão com dados novos; e a escolha entre igualar erros e preservar recall fica registrada para quem tem legitimidade para fazê-la.

## ADR-ML-13 — Explicação do art. 20 por SHAP linear exato, sem biblioteca externa

**Contexto.** O enunciado pede explicação com SHAP, LIME ou importância de atributos e um exemplo real avaliado. O M1 é uma regressão logística sobre atributos imputados e padronizados pela média do treino; as bibliotecas `shap` e `lime` não estão no ambiente (Python 3.14).

**Decisão.** A explicação usa a forma fechada dos valores SHAP para modelo linear (Lundberg e Lee, 2017): a contribuição de cada atributo é o coeficiente vezes o valor padronizado, e o valor de base é o intercepto, porque a padronização zera a média de cada coluna no treino. O indicador de ausência soma-se ao próprio atributo. A importância global vem de `permutation_importance` do scikit-learn. O exemplo é escolhido por regra fixa (maior risco no teste e contraste do Q5), e a explicação é avaliada por fidelidade (teste automatizado), estabilidade entre vizinhos e acionabilidade (contrafactual).

**Alternativas descartadas.** Instalar a biblioteca `shap` foi descartado, porque traria dependências compiladas sem ganho de exatidão para um modelo linear. O LIME foi descartado, porque as suas explicações por amostragem local podem variar entre execuções (Alvarez-Melis e Jaakkola, 2018).

**Consequências.** A explicação é exata e reproduzível, mas vale só enquanto o modelo for linear; se a família mudar, `explicacao.desembrulhar` recusa o modelo e a técnica precisa ser revista. A avaliação revelou que o modelo depende quase só do histórico, que o contribuinte não pode mudar, e esse achado foi levado ao RIA (seção 3.4) e às regras de uso.

## ADR-ML-14 — Regra de recuperação com respaldo como cenário documentado, sem trocar a simulação oficial

**Contexto.** O M2 não tem sinal porque a simulação da Sprint 3 dá a toda dívida inscrita a mesma probabilidade anual de pagamento (12%). Em 23/11/2026, o usuário pediu uma taxa com respaldo acadêmico e com dados reais, e escolheu tratá-la como cenário documentado, sem alterar a entrega.

**Decisão.** A regra alternativa fica em `pipeline/simulacao/recuperacao.py` (cura em mistura, com efeitos do valor do imóvel e do histórico de atrasos) e é avaliada por `scripts/cenario_recuperacao.py`, numa pasta temporária, sem tocar a base, o pacote v2, o lote nem o painel. O nível é ancorado na taxa real de recuperação do estoque de dívida ativa de Palmas (SICONFI + NUCLEOGOV) e na prescrição de cinco anos. Os resultados vão para o anexo B do RIA, com a análise das correlações válidas na carteira sintética da coordenação.

**Alternativas descartadas.** Calibrar só pela série de recebimentos foi descartado porque não identifica os parâmetros (`scripts/calibrar_recuperacao.py`, `"identificado": false`). Trocar a simulação oficial foi descartado pelo usuário, por causa do prazo e porque o ADR-ML-04 decidiu não mudar o simulador depois de ver o resultado do M2; mudar a regra sem dados reais por dívida apenas trocaria uma premissa por outra.

**Consequências.** O ADR-ML-04 continua valendo para a entrega. O cenário mostra que o M2 ganha sinal sob uma regra com respaldo e que só cerca de um quarto a um terço da dívida inscrita seria recuperado algum dia, sob as premissas da Sprint 3. A adoção depende de dados reais de pagamento por inscrição, a pedir à Sefin com base legal e termo de tratamento.

## ADR-ML-15 — Alternativa 3: o pacote v3 adota a cura em mistura, com a desocupação do imóvel como terceira dimensão

**Contexto.** Em 24/11/2026, o usuário pediu para implementar, numa pasta separada (`Sprints 5 M2`), a alternativa 3: trocar a regra de recuperação da simulação e retreinar. Pediu também respaldo acadêmico para a premissa de que parte dos devedores nunca paga e uma dimensão ainda não ponderada que explicasse esse fato. A entrega oficial (ramo `sprint-5`, pacote v2) não muda; esta decisão vale só para o ramo `sprint-5-m2`.

**Decisão.** A base v3 (`scripts/construir_base_v3.py`) refaz o pagamento das dívidas inscritas pela cura em mistura do ADR-ML-14, com a regra registrada antes do treino em `configs/recuperacao_v3.yaml`: π médio 0,30 (centro da faixa viável do anexo B), λ calibrado na taxa real de Palmas e conferido contra o anexo B, e três dimensões com 0,5 desvio-padrão cada no logito da chance de um dia pagar — valor relativo do imóvel (+), atrasos anteriores (−) e, nova, imóvel sem morador permanente (−). A estrutura de cura em mistura segue Farewell (1982), Amico e Van Keilegom (2018) e Tong, Mues e Thomas (2012); a dimensão nova segue Alm, Hodge, Sands e Skidmore (2014), que encontraram mais inadimplência de imposto predial em imóveis não ocupados pelo dono, e O'Flaherty (1990). A desocupação de cada imóvel é sorteada com a proporção de domicílios vagos e de uso ocasional do seu setor no Censo 2022. O protocolo v3 (`configs/sprint5_v3.yaml`) acrescenta `imovel_desocupado` aos atributos do M2; o M1, as janelas, as grades e a semente continuam os do v2.

**Alternativas descartadas.** Escolher o cenário de maior AUC do anexo B foi descartado, por ser escolha feita depois de ver o resultado. Usar o ajuste para perdas do balanço de Palmas (SICONFI) como âncora da fração que nunca paga foi descartado, porque oscila entre 4,5% e 26% do estoque sem tendência e é incompatível com o recebimento real de cerca de 4% ao ano. Deixar a desocupação fora dos atributos do M2 ficou como análise de sensibilidade (`scripts/sensibilidade_v3.py`), e não como pacote.

**Consequências.** O M2 passa a ter sinal modesto. O M1 mantém a ordem dos créditos do v2 (AP de 0,602 nos dois pacotes), mas o limiar de F1 máximo desce de 0,305 para 0,299, e ele marca 1.258 créditos a mais no teste; por isso, as suas medidas no limiar e de equidade não se misturam com as do v2 (Model Card, seção 8). Com sinal, o M2 prevê mais pagamento nos setores de maior renda, e a fila de cobrança se concentra ainda mais neles; o RIA (seção 2.4) recomenda cobertura mínima por setor se a fila orientar o contato. O M2 continua sem validação com pagamentos reais e não decide nada sobre cidadãos.
