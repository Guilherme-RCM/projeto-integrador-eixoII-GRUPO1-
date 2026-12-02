# Sprint 4 — Modelo de IA e MVP (29/10 a 11/11/2026)

## O que foi feito

A Sprint 4 treinou e avaliou os modelos de inadimplência (M1) e de recuperabilidade da dívida ativa (M2) com divisão temporal e controles contra vazamento, e expôs os resultados num painel Qt, a interface principal, desenhado no Figma com o Padrão Digital de Governo, e num painel Streamlit mantido como reserva, os dois ligados ao mesmo pipeline. Um único comando, `python treinar_sprint4.py`, reconstrói as fotografias em cada data de decisão, verifica as invariantes temporais, compara referências e candidatos, avalia uma única vez o teste congelado, empacota os dois pipelines com hashes e publica o lote que o painel lê; na execução de referência, o percurso inteiro levou cerca de seis minutos. Além disso, o notebook refaz a trilha com as mesmas funções e chega aos mesmos bytes do pacote versionado, o que torna cada número reproduzível por qualquer integrante. Toda a camada individual dos dados é sintética, e por isso as métricas demonstram que o pipeline funciona, não que o modelo funciona no mundo real.

- **E1 — metodologia de treino** ([E1_metodologia.md](docs/sprint4/E1_metodologia.md)): atributos recalculados em t0 a partir dos eventos, lista de colunas proibidas (futuro, calibração posterior, renda e território), divisão por data (M1: exercícios 2021–2023 / 2024 / 2025; M2: fotografias de 2022–2023 / 01/07/2024 / 31/07/2025), nove invariantes por tarefa verificadas antes do treino, caso sentinela de vazamento, e os baselines de Regressão Logística e Árvore de Decisão treinados ao lado do Dummy.
- **E2 — modelos finais avaliados** ([E2_modelos.md](docs/sprint4/E2_modelos.md)): busca com dobras temporais, seleção pela regra de um erro-padrão na validação e avaliação única no teste. No M1, a regressão logística (C = 10) obteve, no teste de 2025, acurácia de 71,1%, precisão de 59,9%, recall de 64,2%, F1 de 0,620 e Average Precision de 0,606, contra 0,367 do preditor constante, empatando com o Random Forest e superando a árvore. No M2, nenhum modelo supera o preditor constante (ROC-AUC 0,508 no teste), porque a simulação aplica a mesma probabilidade anual de recuperação, 12%, a toda dívida inscrita; o achado é publicado como tal, e as faixas alta, média e baixa ficam com toda a carteira na faixa baixa. O XGBoost, citado no enunciado, foi avaliado como análise extra depois do protocolo congelado (ADR-ML-08) e não superou a regressão logística: no M1, Average Precision de 0,598 contra 0,601 na validação, com ganho pareado negativo; no M2, nenhum ganho sobre a média. O documento foi reescrito como dissertação, segundo as etapas da AULA01 e o enquadramento supervisionado da AULA05.
- **E3 — notebook e modelos versionados** ([E3_notebook_artefatos.md](docs/sprint4/E3_notebook_artefatos.md)): `notebooks/04_modelos_sprint4.ipynb`, montado e executado do início ao fim por `scripts/gerar_notebook_sprint4.py`; `models/sprint4/v1` com os dois pipelines `.joblib`, metadados de linhagem, contrato de atributos, métricas, ficha do modelo e `checksums.sha256`; carga só com hash e versão conferidos.
- **E4 — MVP** ([E4_mvp.md](docs/sprint4/E4_mvp.md)): a interface principal é o painel Qt, `python -m app.qt`, desenhado no Figma por uma persona de governança digital, com cinco telas (Resumo, Ranking, Mapa por setor com os polígonos reais, Projeção e Sobre o modelo), atalhos de teclado, contraste conferido pela WCAG 2.2 e avaliação heurística de Nielsen (ADR-ML-09). A reserva é o painel Streamlit, `streamlit run app/painel_sprint4.py`, com ranking de devedores sintéticos por score de recuperabilidade (e, como opção distinta, por valor esperado), mapa por setor com inadimplência observada, risco previsto e valor esperado, projeção de arrecadação potencial em 365 dias conciliada com o lote, e aba de evidências com métricas, seleção e subgrupos. O painel só exibe o lote ativo depois de conferir o manifesto, o hash de cada arquivo e o pacote de modelos aprovado, e cada lote é publicado numa pasta imutável, ativada pela troca de um ponteiro.
- **Relatório das etapas do projeto** ([Relatorio_Etapas_Projeto_ML_Sprint4.pdf](docs/sprint4/Relatorio_Etapas_Projeto_ML_Sprint4.pdf)): a sprint contada nas quatro etapas do roteiro "Etapas de um Projeto" — modelagem, treinamento, avaliação e publicação —, com a situação de cada um dos 41 itens do roteiro (10 usados, entre eles o XGBoost da análise extra; 2 só calculados no relatório; 11 não aplicáveis; 18 sem teste ou sem uso), a curva ROC, o perfil dos atributos e a extrapolação dos atributos acumulados fora da faixa do treino; gerado por `scripts/gerar_relatorio_etapas_sprint4.py`.

## Decisões de arquitetura

As decisões que moldam a sprint estão registradas com as alternativas descartadas em [ADRs.md](docs/sprint4/ADRs.md). A camada de ML entrou no monólito modular, com inferência em lote e o painel apenas como leitor (ADR-ML-01); inadimplência e recuperabilidade são tarefas separadas, com população, t0 e horizonte próprios (ADR-ML-02); a divisão segue datas e a maturidade do rótulo (ADR-ML-03); o simulador não foi alterado depois de conhecido o resultado do M2 (ADR-ML-04); o pacote versionado só é carregado com hash e versão conferidos (ADR-ML-05); e o ranking agrega por devedor sintético, com o score como ordem padrão e o valor esperado como alternativa (ADR-ML-06); o lote só é gerado com um protocolo compatível com o pacote e é publicado em versões imutáveis, ativadas por um ponteiro (ADR-ML-07); o XGBoost entrou como análise extra, sem reabrir a seleção (ADR-ML-08); e o painel Qt é a interface principal, sobre a mesma lógica do Streamlit, que fica como reserva (ADR-ML-09); e a base vetorial entra como protocolo próprio, com dimensões de setor, sem tocar o pacote v1 nem o painel (ADR-ML-10). Dois contratos novos do import-linter tornam verificável que a inferência e o painel não dependem do código de treino, e um terceiro impede a base vetorial de acessar rede, banco relacional e coleta.

## Correções da revisão crítica (08/11/2026)

Uma revisão crítica independente, assistida por IA, examinou a branch em 07/11/2026 e apontou oito defeitos, três de prioridade alta; todos foram corrigidos em 08/11/2026, e cada correção tem um teste que reproduz o cenário de falha da revisão. As correções não mudaram os modelos: a rodada oficial refeita depois delas produziu os mesmos dois pipelines, byte a byte, e os mesmos valores de métricas.

| Id | Defeito apontado | Correção | Teste |
|---|---|---|---|
| F01 (alta) | o verificador saía com código 0 com testes reprovados | contrato único de estado; aprovado só com os dez controles aprovados; não executado deixa a liberação pendente (código 2) | `test_verificacao.py` |
| F02 (alta) | o lote aceitava protocolo com outro horizonte ou outras faixas | o pacote registra a definição dos modelos e o lote recusa outra; faixas e supressão são política registrada no manifesto | `TestCompatibilidade` |
| F03 (alta) | o painel aceitava manifesto sem hashes e lote de outra versão | esquema obrigatório, lista exata de arquivos e conferência do pacote aprovado na carga do aplicativo | `test_publicacao.py`; `AppTest` com quatro cenários |
| F04 | a publicação deixava o caminho do lote vazio entre duas renomeações | versões imutáveis, ponteiro trocado por `os.replace`, trava e versão anterior para `--reverter-lote` | falha simulada em cada passo |
| F05 | o filtro de faixa contava devedores no ranking e créditos na projeção | os filtros selecionam devedores, e o mesmo conjunto sustenta ranking, mapa, projeção e exportação | `test_painel.py` |
| F06 | a supressão do valor do M2 usava o número de imóveis do M1 | cada medida é suprimida pelo suporte da própria população, com o mínimo vindo do protocolo | `test_painel.py` |
| F07 | a proximidade entre validação e teste era a prova de ausência de vazamento; viés da seleção no sentido errado | texto qualificado no E2, no E1, no notebook e nos relatórios; calibração por quintil de renda medida | revisão do texto |
| F08 | no M1, o principal inadimplente do topo se chamava principal recuperado | o campo leva o nome do alvo de cada tarefa | `test_avaliacao.py` |

A revisão registrou também duas observações para a próxima versão. A primeira foi atendida: quando a regra recalibra o M2, a comparação passa a avaliar o modelo calibrado publicado, e um teste exercita essa ramificação. A segunda continua pendente: a CI executa `scripts/quality_gate.py`, mas não `scripts/verificar_sprint4.py`, porque o controle de reprodutibilidade exige a base de `data/pronto`, que não é versionada, e o notebook executado; integrá-lo pede decidir se a CI reconstrói a base ou se esse controle fica formalmente como não executado.

## Revisão técnica do E3 e do E4 (09/11/2026)

Uma segunda revisão externa, feita em 09/11/2026, teve as afirmações conferidas uma a uma no repositório; os defeitos confirmados foram corrigidos com o teste que os reproduz escrito antes da correção ([Revisao_Tecnica_E3_E4.md](docs/sprint4/Revisao_Tecnica_E3_E4.md)). Nenhuma correção alterou modelo, dado, protocolo ou métrica: os seis SHA-256 do pacote e o manifesto do lote ativo continuam iguais.

| Id | Defeito | Correção | Teste |
|---|---|---|---|
| R06 (alta) | o controle de reprodutibilidade comparava só os valores dos checksums e aprovava um `.joblib` adulterado | cada pacote prova a integridade com o SHA-256 real antes da comparação dos modelos | nove casos em `test_verificacao.py` |
| R03 | duas publicações durante uma leitura podavam a versão resolvida, e um `FileNotFoundError` cru chegava à interface | carga coordenada com até três tentativas quando o ponteiro muda; assinatura protegida | seis casos determinísticos em `test_publicacao.py` e `test_painel.py` |
| R07 | tempo da busca do Random Forest (197 s) e "taxa anual constante de 0,12" | 154,16 s, da execução de referência; probabilidade anual de 12%, convertida em taxa diária | revisão do texto, dos geradores e do notebook |
| R05 | 33 links quebrados na cópia de entrega organizada por pasta | links refeitos para a estrutura da cópia | verificação local de links |

## Base vetorial (10 e 11/11/2026)

A base vetorial estende a sprint sem alterar o que já estava entregue: guarda cada crédito como vetor normalizado de múltiplas dimensões, permite a busca por similaridade cosseno e serve de entrada ao treino sob um protocolo próprio (`configs/base_vetorial.yaml`). O pedido da equipe tinha quatro partes, e cada uma tem resposta verificável:

- **Banco vetorial** (`pipeline/vetorial`, `banco_vetorial/`, `base_vetorial.py`): 764.004 vetores em arquivos NumPy de 32 bits, com metadados, manifesto e SHA-256; busca exata por produto interno com o FAISS e, sem ele, em NumPy; `python base_vetorial.py consultar` mostra os créditos passados mais parecidos com um crédito.
- **Dimensões:** 13 no M1 e 14 no M2, em quatro grupos: histórico do imóvel; idade e alfabetização do setor, do Censo 2022, coletadas em 10/11/2026; renda, tamanho do domicílio e densidade do setor; e histórico fiscal agregado do setor. A escolaridade entra como alfabetização, a única medida de instrução que o Censo divulga por setor.
- **Proporção:** 80/20 exato no M1, com 2021 a 2024 no desenvolvimento e 2025 no teste, e 69,2/30,8 no M2, com fotografias trimestrais no treino. A ordem temporal do E1 foi mantida, e o código recusa fração de teste fora do intervalo de 19% a 31%.
- **LGPD:** só agregados públicos de setor, supressão abaixo de dez imóveis, chaves pseudonimizadas por HMAC-SHA-256, setor fora dos metadados e exclusão de cor ou raça e de sexo. O banco não é anônimo, e a documentação o declara.

Os resultados confirmam o ganho de especificidade no M1 e a ausência de sinal no M2. No M1, a regra de um erro-padrão escolheu o Random Forest no espaço de 12 dimensões, e a Average Precision no teste de 2025 passou de 0,606 para 0,641, com ganho pareado de 0,035 (IC 95% de 0,032 a 0,038); o maior desvio de calibração por quintil de renda caiu de 6,1 para 0,7 ponto percentual. No M2, nenhum dos doze candidatos superou o preditor constante (ROC-AUC de 0,504 no teste). Em contrapartida, a taxa de falsos positivos no quintil mais pobre subiu de 44,3% para 63,3%. Por isso o painel continua ligado ao pacote v1, e o pacote `models/sprint4/vetorial-v1` é publicado como evidência (ADR-ML-10). O relato completo, em forma de dissertação, está em [E5_base_vetorial.md](docs/sprint4/E5_base_vetorial.md), com versão em [PDF](docs/sprint4/E5_base_vetorial.pdf).

| Verificação de 11/11/2026 | Resultado |
|---|---|
| Testes sem MySQL | 1.008 aprovados, 57 de integração com o MySQL não selecionados; 78 são novos, em `tests/vetorial` |
| Cobertura sem MySQL | 95,3% no total; 100% em cada módulo de `pipeline/vetorial` |
| Contratos e tipos | 12/12 contratos do import-linter mantidos; 0 erro do Pyright no código de produção |
| Estrutura de `pipeline/vetorial` | complexidade máxima 10, maior função com 30 linhas, maior módulo com 220 linhas de código |
| Banco vetorial | `python base_vetorial.py conferir`: todos os SHA-256 conferem com o manifesto |
| Reprodutibilidade da base vetorial | duas execuções completas em 10/11/2026 gravaram o banco com os mesmos SHA-256 e geraram os dois modelos com os mesmos bytes |
| Pacote v1 nesta cópia | em 11/11/2026, `python treinar_sprint4.py`, executado numa cópia desta pasta, refez os dois modelos com os mesmos SHA-256 do pacote versionado (`5533b49c…` e `c139f6ca…`) e publicou o lote conciliado, com 78.122 créditos |
| Referências | 48/48 DOIs da Sprint 4 conferidos no Crossref em 10/11/2026; 75/75 da Sprint 3 continuam no cache |

Os 57 testes que exigem o MySQL e os gates G10 (mutação) e G11 (desempenho das consultas no banco) não foram executados nesta verificação, e o `scripts/verificar_sprint4.py` não foi refeito nesta cópia; a tabela da seção seguinte continua a descrever a verificação de 09/11/2026.

## Verificações executadas em 09/11/2026

As verificações abaixo foram executadas nesta sprint, num ambiente Python 3.14.7 com scikit-learn 1.9.1, e não repetem números de entregas anteriores. As linhas marcadas com † vêm de `python scripts/verificar_sprint4.py` (código d14a33b, com as correções da revisão técnica de 09/11/2026; estado final **aprovado**: os dez controles obrigatórios presentes e aprovados), que grava o resultado completo em [`reports/sprint4/verificacoes.json`](reports/sprint4/verificacoes.json).

| Verificação | Resultado |
|---|---|
| Base de partida | `data/pronto` reconstruída do bruto de 21/10/2026 com `python etl_sefin.py --offline --sem-banco`: 33/33 validações impeditivas e SHA-256 idêntico ao da entrega da Sprint 3 |
| Invariantes temporais | 9/9 por tarefa (`reports/sprint4/splits.json`) |
| Testes sem MySQL † | 930 aprovados, 57 de integração com o MySQL não selecionados; os 205 da Sprint 4 (`tests/ml`) aprovados em 41 s, entre eles 22 do painel Qt e 11 da análise extra |
| Cobertura sem MySQL † | 94,7% no total; `pipeline/ml/analise_extra.py` com 100% e `pipeline/ml/painel.py` com 97,1% |
| Contratos e tipos † | 11/11 contratos do import-linter mantidos; 0 erro do Pyright no código de produção |
| Estrutura de `pipeline/ml` † | complexidade máxima 10, maior função com 34 linhas, maior módulo com 187 linhas de código, manutenibilidade mínima 42,7 (limites dos gates G5 a G7) |
| Notebook † | 16/16 células de código executadas, 0 erro, 0 saída com caminho local |
| Reprodutibilidade † | cada pacote confere os bytes reais contra o próprio `checksums.sha256` (R06), e os pipelines treinados pelo notebook têm o mesmo SHA-256 do pacote versionado; os seis hashes do pacote ficaram iguais antes e depois da revisão de 09/11/2026; a rodada oficial refeita em 08/11/2026, depois das correções, também os reproduziu byte a byte |
| Lote do painel † | lido pelo mesmo caminho do painel, com manifesto, hashes e pacote aprovado conferidos; 78.122 créditos, totais conciliados, protocolo compatível com o pacote |
| Painéis | painel Qt aberto com o lote real e as cinco telas capturadas (`docs/sprint4/capturas_qt`); Streamlit testado com `AppTest` e capturado em 07/11/2026 |
| Referências † | 26/26 DOIs da Sprint 4 conferidos no Crossref em 09/11/2026; 75/75 da Sprint 3 continuam conferidos |

Os testes de integração com o MySQL e os gates que dependem do banco (G2, G11 e G12) não foram executados nesta sprint, porque a Sprint 4 não altera o esquema nem a carga e o painel lê o lote em arquivo.

## Lista de verificação da rubrica

| Entregável (peso) | Critério do enunciado | Evidência |
|---|---|---|
| E1 (25%) | split temporal correto, sem vazamento; baselines como referência | E1_metodologia.md; notebook, seções 4 a 7; `splits.json`; `tests/ml/test_dados_tempo.py` |
| E2 (30%) | escolhas justificadas; métricas completas e interpretadas | E2_modelos.md; `metrics.json`; `comparacao_modelos.csv`; `selecao_validacao.csv`; análise extra do XGBoost em `reports/sprint4/analise_extra` |
| E3 (15%) | trilha reprodutível; modelo serializado e versionado | notebook executado; `models/sprint4/v1` com `checksums.sha256`; hashes iguais entre notebook e pacote, conferidos pelos bytes reais |
| E4 (30%) | painel funcional e demonstrável, conectado ao pipeline real | `app/qt` (interface principal) e `app/painel_sprint4.py` (reserva); `reports/sprint4/lote` com manifesto; `tests/ml/test_painel_qt.py` e `tests/ml/test_painel.py`; capturas em `docs/sprint4/capturas_qt`; roteiro de demonstração no E4_mvp.md |
| Sprint 5 | métricas por subgrupo (renda e região) guardadas | `metricas_subgrupos.csv`; `predicoes_m1.csv.gz` e `predicoes_m2.csv.gz` com quintil de renda e região |

## Divisão de trabalho

O enunciado pede equipes de cinco integrantes, e o Grupo 1 tem quatro nas Sprints 2 e 3; a composição precisa ser confirmada pela equipe com a coordenação. A divisão por entregável e o registro de quem fez cada parte ficam a cargo da equipe, no README e no [diário de bordo](docs/DIARIO_DE_BORDO.md). Como nas sprints anteriores, os commits desta sprint foram feitos a partir de uma única conta, com assistência de um agente de IA (Claude Code), declarada no rodapé de cada commit; a autoria individual precisa ser registrada pela equipe.

## Pendências para a entrega

1. **Revisão da equipe e integração:** os commits da branch `sprint-4` estão apenas no repositório local; nada foi enviado ao GitHub. A equipe revisa, integra conforme o próprio processo e envia o link à coordenação até 11/11/2026, às 23h59.
2. **Diário de bordo e composição da equipe:** cada integrante registra as próprias atividades, e a equipe confirma o quinto integrante ou a orientação da coordenação.
3. **Ensaio da demonstração ao vivo:** seguir o roteiro de cinco minutos do E4 com o painel Qt (`python -m app.qt`), no computador da apresentação, depois de `pip install -c requirements.lock -r requirements-interface.txt`; manter o Streamlit pronto como reserva.
4. **Envio desta cópia:** a pasta `Sprint 4 teste` reproduz a branch `sprint-4` e acrescenta a base vetorial, mas não é um repositório Git; o envio ao GitHub é manual e cabe à equipe. A base vetorial e sua documentação não têm commit: foram criadas diretamente nesta cópia em 10 e 11/11/2026, e a equipe decide se as integra ao repositório de origem.

## Limitações e próximos passos

As limitações seguem do desenho dos dados e precisam acompanhar qualquer apresentação dos resultados. A camada individual é sintética; o valor lançado foi calibrado com a arrecadação real do próprio exercício, e a renda vem do Censo 2022, de modo que o experimento é uma validação temporal em dados sintéticos retrospectivos, e não um backtest de Palmas. O M2 não tem sinal na simulação atual; um estudo de sensibilidade com cenários de recuperação declarados antes do teste, ou a redefinição da população para incluir créditos vencidos ainda não inscritos, fica como decisão da equipe para uma próxima versão. As tabelas aditivas no MySQL para scores e métricas (`ml_execucao`, `ml_modelo`, `ml_score_credito`, `ml_metrica_grupo`), propostas no plano, não foram implementadas, porque o painel lê o lote verificado em arquivo; ficam como próximo passo para integrar os scores ao banco da Sprint 2. Antes de qualquer uso real, o modelo precisa de dados autorizados, base legal (LGPD), avaliação prospectiva e revisão humana das decisões de cobrança.
