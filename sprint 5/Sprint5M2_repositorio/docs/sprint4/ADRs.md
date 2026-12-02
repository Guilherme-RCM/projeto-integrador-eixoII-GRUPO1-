# Decisões de arquitetura da Sprint 4 (ADR-ML-01 a ADR-ML-10)

Cada registro segue o formato contexto, decisão, alternativa considerada, consequência e evidência de aceite, porque uma decisão sem o motivo e sem a forma de conferi-la não pode ser revista com segurança quando o contexto mudar. As referências entre colchetes estão em [REFERENCIAS.md](REFERENCIAS.md), com os DOIs conferidos no Crossref.

## ADR-ML-01 — Monólito modular e inferência em lote

**Contexto.** O sistema das Sprints 2 e 3 é um monólito modular em Python, com MySQL, pipes e filtros e contratos de dependência verificados pelo import-linter. A Sprint 4 acrescenta treino, avaliação, inferência e um painel, e o prazo é de quatro dias.

**Decisão.** A camada de aprendizado de máquina entra como o pacote `pipeline/ml`, no mesmo monólito, e a inferência é feita em lote: `treinar_sprint4.py` treina, avalia, empacota e publica um lote de scores, e o painel Streamlit apenas lê esse lote. Dois contratos novos do import-linter tornam a separação verificável: a camada de ML não acessa rede, banco nem coleta, e `inferencia`, `lote` e `painel` não importam `modelos`, `experimento`, `pacote` nem `documentos`.

**Alternativa considerada.** Um serviço de predição separado, com API, foi descartado porque não há consumidor externo que o justifique e porque acrescentaria implantação, autenticação e versionamento de API sem ganho para os entregáveis; Valente [valente_esm] (cap. 7) lembra que a arquitetura deve responder a uma necessidade demonstrada, e o monólito modular preserva a fronteira entre módulos sem o custo da distribuição.

**Consequência.** O painel nunca treina nem reajusta transformador durante a interação, e um modelo novo só chega ao painel por um lote novo, com manifesto e hashes. Por outro lado, o score não é calculado sob demanda para um crédito novo; isso exige rodar o lote de novo.

**Evidência de aceite.** `lint-imports`: 11 contratos mantidos, entre eles os dois novos; o teste `test_predicao_nao_reajusta_transformador` confere que o objeto do modelo não muda depois de `predict_proba`.

## ADR-ML-02 — Dois alvos, duas populações e dois horizontes

**Contexto.** O enunciado pede um classificador de inadimplência e um score de recuperabilidade da dívida ativa. As duas perguntas se aplicam a créditos diferentes, em momentos diferentes.

**Decisão.** O **M1** prevê, em t0 = 1º de janeiro do exercício, se o crédito ficará sem pagamento até o vencimento; o **M2** prevê, numa fotografia da carteira, se um crédito inscrito e aberto em t0 será pago em (t0, t0 + 365 dias]. Cada tarefa tem população, atributos, rótulo e modelo próprios.

**Alternativa considerada.** Usar 1 − P(inadimplência) como recuperabilidade foi descartado, porque o M1 se aplica a todos os créditos antes do vencimento e o M2 só aos já inscritos; misturar as perguntas produziria um score sem população definida.

**Consequência.** O painel mostra o M1 no mapa de risco do exercício de teste (2025) e o M2 no ranking da carteira de 31/07/2026, sempre com a data e o horizonte de cada um.

**Evidência de aceite.** Contratos C-ML-01 e C-ML-02 em [E1_metodologia.md](E1_metodologia.md); `tests/ml/test_dados_tempo.py` calcula à mão a população e o rótulo de cada tarefa.

## ADR-ML-03 — Divisões por data, disponibilidade dos atributos e rótulo imaturo

**Contexto.** A base da Sprint 3 traz colunas que olham para a data de corte (atraso até o pagamento ou até 31/07/2026, saldo e situação no corte), e o valor lançado de cada exercício foi calibrado com a arrecadação real do próprio ano.

**Decisão.** As fotografias são reconstruídas a partir dos eventos em cada t0; uma lista de colunas proibidas recusa qualquer atributo que olhe para depois de t0, que tenha sido calibrado com dado posterior ou que identifique renda ou território; as divisões seguem datas (M1: 2021–2023 / 2024 / 2025; M2: 29/06/2022 e 30/06/2023 / 01/07/2024 / 31/07/2025), e rótulo cuja janela não terminou fica ausente, nunca vira classe 0 [kaufman2012; kapoor2023; roberts2017].

**Alternativa considerada.** `TimeSeriesSplit` sobre a posição das linhas foi descartado, porque a ordem das linhas não garante que o rótulo de uma linha anterior esteja disponível na data de decisão da seguinte; a documentação do scikit-learn trata a divisão de séries como princípio, e as janelas daqui foram definidas por data e por maturidade do rótulo [sklearn_doc].

**Consequência.** O desempenho medido inclui a mudança de distribuição entre os exercícios (a prevalência do M1 sobe de 30,7% no treino para 36,7% no teste), em vez de escondê-la. O experimento é uma validação temporal em dados sintéticos retrospectivos, e não um backtest realista de Palmas.

**Evidência de aceite.** Nove invariantes por tarefa em `reports/sprint4/splits.json`; caso sentinela (pagamento futuro não muda atributo) no notebook e na suíte.

## ADR-ML-04 — Uso sintético e limites do simulador

**Contexto.** A camada individual é sintética (ADR-003 da Sprint 3). No gerador, a espera até o pagamento depois da inscrição é exponencial, com a mesma probabilidade anual de recuperação, 12%, para todas as dívidas (convertida numa taxa diária constante por −ln(1 − 0,12)/365) e sem relação com nenhum atributo.

**Decisão.** O simulador não é alterado. O M2 é treinado e avaliado como especificado, e o resultado — nenhum modelo supera o preditor constante — é publicado como achado, com a explicação do mecanismo [morris2019].

**Alternativa considerada.** Redefinir o M2 para incluir créditos vencidos ainda não inscritos, cuja chance de pagamento cai com o tempo de atraso na simulação, daria um modelo com sinal; a alternativa foi descartada para esta entrega porque mudaria a pergunta pedida (recuperabilidade da dívida ativa) depois de conhecido o resultado, e fica registrada como trabalho futuro, a decidir antes de qualquer novo teste.

**Consequência.** O ranking por score do M2 quase não diferencia devedores; o painel avisa isso e oferece a ordenação por valor esperado como opção distinta.

**Evidência de aceite.** `metadata.json` (`supera_referencia: false` no M2) e a seção 8 do notebook (ROC-AUC 0,508 e ganho de Brier de 0,005% no teste).

## ADR-ML-05 — Pacote de liberação e versionamento

**Contexto.** O E3 exige o modelo serializado e versionado em `/models`; a desserialização de joblib/pickle executa código, e o scikit-learn não oferece suporte a carregar um modelo treinado com outra versão da biblioteca [sklearn_doc].

**Decisão.** `models/sprint4/v1` guarda os dois pipelines completos (imputação, escala, estimador e limiar fixo), `metadata.json` (dados, código, protocolo, ambiente, semente), `feature_contract.json`, `metrics.json`, a ficha do modelo [mitchell2019] e `checksums.sha256`. A carga só acontece por `artefatos.carregar_modelo`, que confere o SHA-256 e a versão do scikit-learn antes do `joblib.load`. Os arquivos do pacote e do lote ficam como `-text` no `.gitattributes`, para que o fim de linha não mude num clone e o hash continue conferindo.

**Alternativa considerada.** O formato `skops.io`, que não executa código ao carregar, foi considerado; o joblib foi mantido porque o enunciado pede `.pkl`/`.joblib` e porque o pacote é gerado e lido só pelo próprio sistema, com hash conferido.

**Consequência.** Um modelo de outra versão do scikit-learn é recusado com mensagem clara, e o ambiente exato fica em `requirements.lock`.

**Evidência de aceite.** O notebook treina de novo e obtém os mesmos SHA-256 dos dois pipelines versionados; os testes de adulteração (`test_arquivo_adulterado_ou_versao_diferente_bloqueiam_a_carga`) passam.

## ADR-ML-06 — Ordenação, agregação por devedor e projeção

**Contexto.** O E4 pede ranking de devedores por score de recuperabilidade, mapa por setor e projeção de arrecadação. A base não tem vínculo entre contribuinte e imóvel.

**Decisão.** Adota-se a hipótese declarada "1 imóvel = 1 devedor sintético", que não representa pessoa real. O score do devedor é a média dos scores dos créditos ponderada pelo principal em aberto, o que equivale à fração esperada do principal recuperada; a ordenação inicial é pelo score, e a ordenação por valor esperado (principal × probabilidade) é uma opção separada. A projeção soma principal × probabilidade dos créditos elegíveis, em centavos inteiros, e o manifesto concilia a soma por crédito com a soma por devedor. As faixas (baixa < 0,33 ≤ média < 0,66 ≤ alta) são cortes de apresentação, não política pública, e ficam registradas no manifesto de cada lote, de onde o painel tira a legenda. Os filtros do painel selecionam devedores, e o mesmo conjunto sustenta ranking, mapa, projeção e exportação.

**Alternativa considerada.** Faixas por quantis do score foram descartadas, porque dariam nome de "alta" a scores de cerca de 13% e esconderiam que o M2 não discrimina.

**Consequência.** Com a simulação atual, toda a carteira cai na faixa baixa, e o painel mostra as três faixas com o zero explícito. A projeção não é aumento causal de arrecadação: ela estima a chance de pagamento, não o efeito de uma ação de cobrança.

**Evidência de aceite.** O manifesto do lote ativo (`concilia: true`, 78.122 créditos, 52.510 devedores) e os testes de ranking, projeção, conciliação e filtro de faixa em `tests/ml/test_painel.py`.

## ADR-ML-07 — Publicação do lote: versões imutáveis, ponteiro e compatibilidade com o pacote

**Contexto.** A revisão crítica de 07/11/2026 mostrou três falhas na ligação entre o pacote, o lote e o painel: o lote aceitava um protocolo com outro horizonte ou outras faixas (F02), o painel aceitava manifesto sem hashes e lote de outra versão de modelo (F03), e a publicação renomeava a pasta em dois passos, de modo que uma falha entre eles deixava o painel sem lote (F04).

**Decisão.** O pacote registra a definição dos modelos — janelas, atributos, horizonte, grades, seleção e semente —, e o lote recusa pontuar se o protocolo atual a mudar; faixas, mínimo de supressão e fotografia são política de apresentação, registrada no manifesto. Cada lote é gravado numa pasta imutável, conferido e só então ativado pela troca de um ponteiro (`ativo.json`) com `os.replace`, sob uma trava de publicação; a versão anterior fica preservada para reversão. O painel resolve o ponteiro uma vez por carga, valida o esquema do manifesto e a lista exata dos arquivos e confere a versão e o SHA-256 dos modelos contra o pacote aprovado [sklearn_doc].

**Alternativa considerada.** Restaurar a pasta antiga quando a segunda renomeação falhasse corrigiria só parte do problema, porque o caminho do lote continuaria vazio entre as duas renomeações; um link simbólico como ponteiro foi descartado porque, no Windows, criá-lo exige privilégio de administrador ou modo de desenvolvedor.

**Consequência.** Uma publicação interrompida deixa o painel com um lote inteiro, o anterior ou o novo, e `python treinar_sprint4.py --reverter-lote` volta ao anterior. O SHA-256 detecta divergência em relação ao manifesto, mas não autentica quem gravou os dois; a origem continua garantida pelas permissões da pasta local e pelo pacote versionado no Git. Como só o lote ativo é versionado, a versão anterior de uma publicação local fica apenas no disco.

**Evidência de aceite.** `tests/ml/test_publicacao.py` simula falha na gravação, na renomeação, na troca do ponteiro e na limpeza e confere que o leitor sempre encontra um lote inteiro; `TestCompatibilidade` recusa horizonte, atributos e períodos diferentes e aceita faixas novas com valores, legenda e manifesto coerentes; os testes do aplicativo recusam, pela mesma chamada da interface, manifesto vazio, hashes incompletos, versão incompatível e conteúdo alterado.

## ADR-ML-08 — XGBoost como análise extra, depois do protocolo congelado

**Contexto.** O enunciado do E2 cita "Random Forest/XGBoost" como exemplo de classificador, e o protocolo v1 testou só o Random Forest. Quando a ausência do boosting foi notada, em 09/11/2026, o teste já tinha sido aberto, e incluir uma família nova na seleção depois de ver o teste faria dele mais uma etapa de escolha [varma2006].

**Decisão.** O XGBoost [chen2016] entra como análise posterior ao protocolo, com protocolo complementar declarado antes da execução (`configs/analise_extra_xgboost.yaml`, 16 combinações, SHA-256 registrado). A análise usa as mesmas fotografias, os mesmos atributos, as mesmas dobras temporais, o pré-processamento das árvores e a métrica de cada tarefa. Na validação, compara o XGBoost ao modelo escolhido na v1 e ao Dummy por bootstrap pareado de imóveis; no teste, só descreve. O script confere os seis SHA-256 do pacote v1 antes e depois e não grava nada se algum mudar. O `import` do XGBoost fica dentro da função, para que o restante do pipeline não dependa dele (`requirements-analise.txt`).

**Alternativa considerada.** Refazer busca, seleção, teste, pacote, lote e notebook com o XGBoost como candidato oficial respeitaria a letra do enunciado, mas violaria o congelamento do protocolo e trocaria todos os hashes a dois dias do prazo. Na Matriz de Esforço × Impacto da AULA01 [rocha_aula01], essa alternativa cai no quadrante a evitar: esforço alto e impacto negativo sobre a validade da avaliação.

**Consequência.** O resultado não pode trocar o modelo escolhido. Ele serve como evidência de que a escolha da v1 não dependeu da ausência de uma família e como entrada do protocolo v2. Na execução de 09/11/2026, o XGBoost não superou a regressão logística em nenhuma tarefa: no M1, o ganho pareado foi de −0,0032 de Average Precision, com IC95% abaixo de zero; no M2, nenhum modelo supera a média.

**Evidência de aceite.** `tests/ml/test_analise_extra.py` confere que o protocolo complementar recusa grade vazia e semente própria, que a busca usa só o treino com as dobras e os atributos da v1, que o limiar vem da validação, que o modelo escolhido na v1 mantém os números publicados, que as três faixas aparecem no M2 e que uma alteração no pacote durante a análise interrompe a execução sem gravar nada. Duas execuções sobre a base real produziram tabelas idênticas.

## ADR-ML-09 — Painel Qt como interface principal, desenhado no Figma, e Streamlit como reserva

**Contexto.** O E4 pede um painel "Streamlit (ou equivalente)" que um analista da Sefin consiga usar. Em 09/11/2026, o grupo decidiu adotar uma aplicação Qt de interface simples e obrigatoriamente intuitiva, concebida por uma persona especialista em governança digital, com a modelagem visual feita antes no Figma. O painel Streamlit já funcionava e estava testado.

**Decisão.** O painel Qt (PySide6) passa a ser a interface principal, e o Streamlit continua no repositório como reserva para a demonstração. As duas interfaces só apresentam: a leitura verificada do lote, os filtros, o ranking, o mapa e a projeção ficam em `pipeline.ml.painel`, e por isso os números das duas são sempre os mesmos. O desenho usa os tokens do Padrão Digital de Governo [govbr_ds], com duas correções de contraste exigidas pela WCAG 2.2 [wcag22]: borda de controles em #888888 (`--border-color-alternative`) e texto do selo "alta" em #216E1F. A fonte é a Raleway, a alternativa à Rawline prevista no padrão, embutida sob a licença OFL 1.1. A interface não usa brasão nem logotipo oficial e se identifica como protótipo acadêmico com dados sintéticos.

**Alternativa considerada.** Substituir o Streamlit pelo Qt reduziria o código a manter, mas deixaria a demonstração sem reserva se o Qt falhasse no computador da apresentação. Usar o Qt apenas como protótipo não atenderia à decisão do grupo de oferecer ao analista uma aplicação de mesa.

**Consequência.** O MVP passa a ter duas interfaces sobre a mesma lógica, e uma correção de regra de negócio vale para as duas. O PySide6 e o pytest-qt ficam em `requirements-interface.txt`, fora do `requirements.lock` do pacote v1. Sem eles, os testes da interface Qt são pulados, e a integração contínua continua rodando o restante.

**Evidência de aceite.** `tests/ml/test_painel_qt.py` (22 testes, em modo offscreen) confere que a interface mostra os mesmos números de `pipeline.ml.painel` para ranking, filtros, projeção, faixas, mapa e exportação. Também confere:

- que um lote recusado vira mensagem clara, sem nenhum número;
- que todo controle interativo tem nome acessível e lugar na ordem de tabulação;
- que as setas percorrem a navegação como abas;
- que os pares de cores passam no contraste da WCAG.

O arquivo de desenho está no Figma, e as capturas das cinco telas estão em `docs/sprint4/capturas_qt`.

## ADR-ML-10 — Base vetorial em arquivos, dimensões de setor e protocolo próprio

**Contexto.** O pacote v1 descreve cada crédito por cinco ou seis atributos de histórico, e no treino do M1 menos da metade dos créditos tem um vetor de histórico que não se repete em outro crédito. Em 10/11/2026, a equipe pediu um banco vetorial com busca por similaridade cosseno para treinar os modelos, com dimensões de idade e escolaridade, ou outras respaldadas pela literatura, divisão 80/20 ou 70/30 e cuidado com a LGPD. O protocolo 1.0.0 estava congelado, o teste já tinha sido aberto, e a lista de colunas proibidas do E1 excluía renda e território dos atributos.

**Decisão.** A base vetorial entra como protocolo próprio (`configs/base_vetorial.yaml`, versão `vetorial-1.0.0`), no pacote `pipeline/vetorial`, sem alterar `pipeline/ml`, o pacote v1 nem o painel. Cinco escolhas a definem:

- **Banco em arquivos:** vetores NumPy em 32 bits, metadados e manifesto com SHA-256; busca exata por produto interno com o FAISS [johnson2021] e, sem ele, em NumPy.
- **Dimensões em grupos:** quatro grupos e quatro espaços aninhados (histórico, sociodemográfico, socioeconômico e territorial), com idade e alfabetização do Censo 2022 [ibge_censo2022_setores], escolhidas pelo respaldo de [hofmann2017] e [richardson2006].
- **Normalização do treino:** taxas, logaritmo, mediana e padronização, com os parâmetros gravados no manifesto.
- **Divisão por blocos temporais inteiros:** 80/20 no M1 e 69/31 no M2, este com fotografias trimestrais no treino; a proporção segue [joseph2022] e a ordem temporal, [roberts2017].
- **Proteção de dados no banco:** só agregados públicos de setor, supressão abaixo de dez imóveis [sweeney2002], pseudônimos por HMAC-SHA-256, setor fora dos metadados e exclusão de cor ou raça, sexo e recortes de povos tradicionais [lgpd2018].

**Alternativa considerada.** Três alternativas foram descartadas. Um serviço de banco vetorial com índice aproximado [malkov2020] acrescentaria operação e enviaria os vetores a outro processo sem acrescentar capacidade, porque a base tem menos de um milhão de vetores de até 14 dimensões e comporta busca exata. Incluir as dimensões novas no protocolo 1.0.0 e substituir o pacote v1 violaria o congelamento, trocaria todos os hashes na véspera do prazo e levaria atributos territoriais ao painel antes da decisão sobre equidade. A divisão aleatória em 80/20 daria a proporção pedida, mas misturaria períodos e violaria o E1.

**Consequência.** O repositório passa a ter dois pacotes de modelos: `models/sprint4/v1`, que alimenta o painel, e `models/sprint4/vetorial-v1`, publicado como evidência. Na execução de referência, o M1 escolheu o espaço socioeconômico, de 12 dimensões, com Random Forest, e a Average Precision no teste passou de 0,606 para 0,641; no M2, nenhum candidato superou o preditor constante. As dimensões de setor reintroduzem, por agregados, a renda e o território que o E1 havia excluído: a calibração por quintil de renda melhora, e a taxa de falsos positivos no quintil mais pobre sobe, como prevê [chouldechova2017]. Por isso a adoção do pacote vetorial na cobrança fica condicionada à análise de equidade da Sprint 5 e à decisão da gestão. As dimensões do Censo descrevem 2022 e têm data de publicação posterior ao t0 do treino e da validação. O FAISS fica em `requirements-vetorial.txt`, fora do `requirements.lock`, e a execução completa leva cerca de 30 minutos.

**Evidência de aceite.** `tests/vetorial` (78 testes) confere a leitura do Censo com sigilo, a normalização ajustada só no treino, a concordância entre os motores FAISS e NumPy, a recusa de banco adulterado ou incompatível com as fotografias, a ausência de identificadores diretos e de setor nos metadados, a regra de um erro-padrão e a execução de ponta a ponta; a cobertura é de 100% em cada módulo de `pipeline/vetorial`. O `import-linter` mantém os doze contratos, e o Pyright não acusa erro no código de produção. Duas execuções completas sobre a base real gravaram o banco com os mesmos SHA-256 e geraram os dois modelos com os mesmos bytes. `python base_vetorial.py conferir` recalcula os hashes do banco, e a dissertação [E5_base_vetorial.md](E5_base_vetorial.md) é gerada dos relatórios versionados, com interrupção se o texto deixar de corresponder aos resultados.
