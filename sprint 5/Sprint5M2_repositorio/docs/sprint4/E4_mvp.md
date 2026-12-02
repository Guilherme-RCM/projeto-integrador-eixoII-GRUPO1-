# E4 — MVP: painel de priorização da dívida ativa

## Introdução

O E4 pede um painel funcional, demonstrável ao vivo e ligado ao pipeline real, com três conteúdos:

- o ranking de devedores por score de recuperabilidade;
- o mapa de inadimplência por setor;
- a projeção de arrecadação potencial.

O enunciado aceita "Streamlit ou equivalente". Em 09/11/2026, o grupo decidiu oferecer ao analista da Sefin uma aplicação de mesa em Qt, simples e obrigatoriamente intuitiva, concebida por uma persona especialista em governança digital e desenhada antes no Figma. O painel Streamlit, já testado, ficou como reserva para a demonstração (ADR-ML-09).

Este documento mostra como o painel Qt cumpre cada parte do pedido, por que as duas interfaces dão sempre os mesmos números e como a usabilidade e a acessibilidade foram conferidas. A tese é que um painel de apoio à cobrança só é útil se o analista entende o que cada número significa e o que ele não promete. Por isso, a interface explica o número ao lado dele, mantém o aviso de dados sintéticos sempre visível e nunca mostra número de um lote que não passou na conferência.

## Desenvolvimento

### 1. A persona e os princípios do desenho

A persona é uma especialista em governança digital que avalia se a ferramenta pode apoiar uma decisão pública sem induzir erro. Dela decorrem cinco princípios, cada um com uma consequência visível na tela:

| Princípio | Consequência no painel |
|---|---|
| Linguagem simples | Rótulos como "principal em aberto" e "valor esperado em 365 dias", datas em dd/mm/aaaa, valores em reais e uma frase "em linguagem simples" para cada modelo |
| Transparência | Aviso fixo de dados sintéticos; texto que explica o score ao lado do ranking; quadro "o que a projeção não é"; tela "Sobre o modelo" com o que cada modelo sabe e não sabe |
| Decisão humana | Frase "o painel apoia a decisão do analista: ele não decide a cobrança"; créditos do devedor abertos a um clique, para que o critério de pontuação possa ser explicado (LGPD, art. 20) |
| Acessibilidade | Contraste de pelo menos 4,5:1 no texto e 3:1 nos controles, foco visível tracejado, nome acessível em todo controle, operação completa pelo teclado [wcag22] |
| Poucos cliques | Filtros comuns a todas as telas, ordenação de um clique e atalhos de teclado (seção 5) |

### 2. Do Figma ao Qt: a base visual

O desenho foi feito antes da implementação, para que as decisões de forma fossem tomadas uma vez e copiadas, e não improvisadas a cada tela. O arquivo "PI2 Sprint 4 — Painel Qt (Inteligência Tributária)" (<https://www.figma.com/design/w8EQCcPnrPW6b7JCq2KfNl>) tem duas páginas:

- **Componentes:** as variáveis de cor, espaçamento e raio e oito componentes com variantes (botão, item de navegação, cartão de indicador, aviso, campo de filtro, segmento, selo de faixa e linha do ranking).
- **Telas:** as cinco telas em 1366 × 768 px, montadas com instâncias desses componentes.

A base visual é o Padrão Digital de Governo (gov.br DS). Os valores foram conferidos no pacote oficial `@govbr-ds/core` 3.7.0 em 09/11/2026 [govbr_ds]:

- primária #1351B4, texto #333333 e foco #C2850C;
- sucesso #168821, aviso #FFCD07 e erro #E52207;
- espaçamentos de 4, 8, 16, 24 e 32 px.

A verificação de contraste mostrou que dois tokens padrão ficam abaixo da WCAG 2.2 [wcag22]:

- **Borda dos campos:** a cor padrão (#CCCCCC) tem 1,6:1 contra o branco, e os controles passaram a usar a alternativa do próprio padrão (#888888, 3,5:1).
- **Selo "alta":** o texto verde sobre fundo verde ficava em 4,0:1 e passou a #216E1F (5,5:1).

As duas correções foram aplicadas no Figma e no Qt, que continuam iguais.

A cor do principal no gráfico da projeção (#C72487, cor de apoio do padrão) foi escolhida por um validador de paleta. O par com a primária passou nas verificações de croma, de separação para os três tipos de daltonismo e de contraste. A fonte é a Raleway, a alternativa à Rawline prevista no padrão, embutida na aplicação sob a licença SIL Open Font License 1.1. A interface não usa brasão nem logotipo oficial e se identifica como "protótipo acadêmico UFT/BIINAR".

### 3. Ligação com o pipeline, sem treino na interação

O painel Qt só apresenta, e essa separação garante que ele e o Streamlit mostrem os mesmos números. Toda a regra de negócio está em `pipeline/ml/painel.py`, que as duas interfaces chamam:

- a leitura verificada do lote;
- os filtros, o ranking, o mapa e a projeção;
- o aviso do achado do M2.

A camada `app/qt/servico.py` apenas encadeia essas funções e não importa o Qt, de modo que é testada sem janela.

O painel não treina nem reajusta modelo, porque um modelo ajustado durante a interação não teria versão, avaliação nem rastro (ADR-ML-01). Ao abrir, `carregar_lote` confere, nesta ordem:

1. o ponteiro `ativo.json`;
2. o esquema do manifesto;
3. o SHA-256 dos sete arquivos;
4. a versão e o SHA-256 dos modelos, contra o pacote aprovado.

Lote ausente, incompleto, adulterado ou de outro pacote troca o painel inteiro por uma mensagem em linguagem simples, com o botão "Tentar novamente", e nenhum número aparece. Desde a revisão técnica de 09/11/2026, a carga também resiste a publicações concorrentes: se o ponteiro mudar durante a leitura, a carga recomeça do zero, até três vezes, e nunca mistura arquivos de versões diferentes ([Revisão técnica do E3 e do E4](Revisao_Tecnica_E3_E4.md)).

### 4. As cinco telas

As telas seguem a ordem de uso de um analista: entender a carteira, priorizar, localizar no território, estimar o retorno e conferir os limites do modelo. Os filtros de região, faixa e setor ficam acima das quatro primeiras telas e valem para todas, de modo que ranking, mapa, projeção e exportação sempre usam os mesmos devedores.

| Tela | Conteúdo | Captura |
|---|---|---|
| Resumo | quatro indicadores (devedores, créditos, principal, valor esperado), como usar o painel, devedores por faixa com o zero explícito e o aviso do achado do M2 | [01_resumo.png](capturas_qt/01_resumo.png) |
| Ranking de devedores | tabela ordenável pelo cabeçalho, ordenação por valor esperado ou por score, top-k de 10 a 500, exportação e créditos do devedor | [02_ranking_de_devedores.png](capturas_qt/02_ranking_de_devedores.png) |
| Mapa por setor | polígonos reais dos 635 setores, três medidas, setor suprimido em cinza hachurado, legenda da rampa, setor selecionado e os cinco maiores valores | [03_mapa_por_setor.png](capturas_qt/03_mapa_por_setor.png) |
| Projeção de arrecadação | quatro indicadores, barras de principal e de valor esperado por faixa e o quadro "o que a projeção não é", com a conciliação | [04_projecao_de_arrecadacao.png](capturas_qt/04_projecao_de_arrecadacao.png) |
| Sobre o modelo | M1 e M2 em linguagem simples, limites e direitos, e as métricas de todos os modelos no teste congelado | [05_sobre_o_modelo.png](capturas_qt/05_sobre_o_modelo.png) |

No lote atual, a carteira de 31/07/2026 tem:

- 78.122 créditos elegíveis, de 52.510 devedores sintéticos;
- principal em aberto de R$ 60.118.722,19;
- valor esperado de recuperação em 365 dias de R$ 6.948.081,53 (11,6%).

Todos os devedores estão na faixa baixa, porque a simulação aplica a mesma probabilidade anual de 12% a toda dívida inscrita ([E2](E2_modelos.md), seção 3.3). O painel diz isso com o zero explícito nas faixas alta e média, em vez de renomear quantis como "alta recuperabilidade".

### 5. Avaliação de usabilidade pela persona

A avaliação heurística confrontou o painel com as dez heurísticas de usabilidade de Nielsen, na forma revista em 1994 [nielsen1994]. Uma heurística é um princípio geral que serve de lista de conferência para encontrar problemas sem usuários na sala.

| Heurística | Como o painel atende | Evidência |
|---|---|---|
| 1. Visibilidade do estado do sistema | Cabeçalho com "Lote … conferido", mensagens na barra de estado e página de erro quando o lote é recusado | testes de lote recusado e de atualização |
| 2. Correspondência com o mundo real | Vocabulário do analista, reais no padrão brasileiro, datas por extenso e frases "em linguagem simples" | telas Resumo e Sobre |
| 3. Controle e liberdade do usuário | "Limpar filtros", "Mostrar todas" em cada filtro, clique duplo para reenquadrar o mapa e nenhuma ação destrutiva | componentes de filtro e mapa |
| 4. Consistência e padrões | Tokens do gov.br DS e os mesmos componentes no Figma e no Qt; filtros iguais em todas as telas | arquivo do Figma e `app/qt/tema.py` |
| 5. Prevenção de erros | Painel somente leitura; score e valor esperado nunca misturados na mesma ordenação; exportação pede o nome do arquivo | tela Ranking |
| 6. Reconhecer em vez de lembrar | Resumo da escolha em cada filtro, tela atual destacada, título e subtítulo que explicam cada tela e dicas de ferramenta | todas as telas |
| 7. Flexibilidade e eficiência | Ctrl+1 a Ctrl+5, F5, Ctrl+E, setas na navegação e ordenação pelo cabeçalho | teste dos atalhos e das setas |
| 8. Estética e minimalismo | Um aviso fixo, cinco telas e cartões com o valor abreviado e o exato abaixo | capturas |
| 9. Reconhecer, diagnosticar e recuperar-se de erros | Mensagem com a causa ("nenhum lote publicado", "lote adulterado…") e o botão "Tentar novamente", nunca um traceback | testes de lote recusado |
| 10. Ajuda e documentação | Quadro "Como usar o painel", dica de atalhos, "o que a projeção não é" e este documento | tela Resumo |

O percurso de cinco tarefas típicas mediu o caminho mínimo de cada uma a partir da tela inicial:

| Tarefa do analista | Caminho | Cliques |
|---|---|---|
| Ver os 10 devedores de maior valor esperado da região Norte | Região → Norte → fechar → Ranking → Mostrar → 10 | 6 |
| Saber quanto um setor pode render em 365 dias | Mapa → setor → "Ver ranking do setor" → Projeção | 4 |
| Explicar a posição de um devedor no ranking | Ranking → linha do devedor → "Ver créditos do devedor" | 3 |
| Exportar os créditos da faixa baixa da região Sul | Faixa → Baixa → fechar → Região → Sul → fechar → Exportar → salvar | 8 |
| Saber se o modelo de recuperabilidade é confiável | Sobre o modelo | 1 |

As duas avaliações foram feitas pelo próprio grupo, com a persona, e não substituem um teste com analistas reais. Por isso, a aplicação do questionário SUS com servidores da Sefin fica registrada como pendência, para quando houver dados reais e autorização.

### 6. Como executar

O painel Qt depende de duas bibliotecas que ficam fora do `requirements.lock` do pacote de modelos: o PySide6 e, para os testes, o pytest-qt. A instalação com a restrição do lock impede que o pip troque as versões fixadas do scikit-learn, do NumPy, do pandas, do SciPy e do joblib.

```bash
python -m pip install -c requirements.lock -r requirements-interface.txt
python -m app.qt                                   # interface principal (lote de reports/sprint4/lote)
python -m app.qt --capturas docs/sprint4/capturas_qt   # grava uma imagem de cada tela e sai
streamlit run app/painel_sprint4.py                # reserva: abre http://localhost:8501
python treinar_sprint4.py --so-lote                # opcional: publica um lote novo com o pacote v1
python treinar_sprint4.py --reverter-lote          # opcional: volta ao lote anterior
```

As pastas do lote e do pacote podem ser trocadas pelas variáveis `PI2_LOTE_SPRINT4` e `PI2_MODELOS_SPRINT4`, nas duas interfaces. O comando `--so-lote` precisa da base da Sprint 3 em `data/pronto`, que é reconstruída com `python etl_sefin.py --offline --sem-banco`.

### 7. Verificação

Os 22 testes de `tests/ml/test_painel_qt.py` abrem o painel Qt em modo offscreen sobre um lote sintético gerado pelo experimento completo. Eles conferem:

- que ranking, filtros, projeção, faixas, mapa e exportação mostram os mesmos números de `pipeline.ml.painel`;
- que os quatro cenários de lote inválido da revisão crítica viram mensagem sem números;
- que "Tentar novamente" e "Atualizar dados" leem o lote quando ele aparece ou muda;
- que todo controle interativo tem nome acessível;
- que a ordem de tabulação alcança os controles principais e que as setas percorrem a navegação;
- que os pares de cores passam no contraste da WCAG.

Os testes do Streamlit continuam em `tests/ml/test_painel.py`, com o `AppTest` [streamlit_apptest].

## Conclusão

O painel Qt cumpre os três conteúdos do E4 com os números do pipeline real. Ele os apresenta de modo que o analista entenda o que cada número significa: o aviso de dados sintéticos nunca sai da tela, o score vem acompanhado da explicação e do limite do M2, e um lote que não passa na conferência não mostra número algum. O desenho no Figma fixou as decisões de forma antes do código, e o gov.br DS deu a elas uma base pública e conhecida. As duas correções de contraste mostram que seguir o padrão não dispensa medir.

O resultado esperado da demonstração cabe em cinco minutos:

1. **Um minuto:** o aviso e as duas perguntas na tela Resumo.
2. **Um minuto:** o achado do M2 na tela Sobre o modelo.
3. **Dois minutos:** filtrar uma região, ordenar, abrir os créditos de um devedor e ver o mapa e a projeção mudarem juntos.
4. **Um minuto:** a rastreabilidade, com o lote conferido no cabeçalho, o manifesto e o arquivo do Figma.

Ficam como trabalho futuro o teste com analistas reais e a revisão do desenho com dados da Sefin, porque só eles dirão se a simplicidade medida pela persona se confirma no uso.

## Referências

Entradas completas em [REFERENCIAS.md](REFERENCIAS.md): `govbr_ds`, `nielsen1994`, `streamlit_apptest`, `wcag22`.
