# Ficha do modelo — sprint5-v3

> Gerada por `pipeline/ml/documentos.py` na execução `20261124T123927-6c55fd` (código `82b133175e3067b0110b810bb4ef9cc81c444c81`, protocolo 3.0.0). Dados individuais **sintéticos**: as métricas demonstram que o pipeline funciona, não que o modelo funciona no mundo real.

## Detalhes e uso pretendido

O pacote contém dois classificadores independentes, porque inadimplência e recuperabilidade diferem em população, momento de decisão e horizonte, e usar 1 − P(inadimplência) como recuperabilidade misturaria perguntas diferentes. Os dois são pipelines do scikit-learn 1.9.1 (imputação pela mediana do treino com indicador de ausência, escala só na logística e estimador), treinados com semente 20261107 em Python 3.14.7. O uso pretendido é apoio ao analista da Sefin em demonstração acadêmica: o M1 alimenta o mapa de risco e o M2 ordena a carteira de dívida ativa; nenhum dos dois decide cobrança, e nenhum deve ser usado com dados reais sem homologação, base legal e revisão humana.

## Fatores, dados e limites

Os dados de treino e de teste são créditos de IPTU simulados sobre os setores censitários reais de Palmas (base da Sprint 3, `2d5e889ce14b`, simulação `e66099c7d0c8`), e essa origem limita o que as métricas significam. A simulação usa probabilidade anual constante de recuperação depois da inscrição e calibra o valor lançado com a arrecadação real do próprio ano; por isso, o valor do lançamento corrente, a renda do Censo 2022 e os identificadores territoriais ficaram fora dos atributos, e a renda e a região foram guardadas só para a auditoria por subgrupo da Sprint 5. O valor relativo do imóvel continua como atributo e é um substituto (proxy) da renda do setor, de modo que retirar a renda direta não demonstra equidade.

## M1 — o crédito do exercício ficará sem pagamento até o vencimento?

O M1 usa a família `regressao_logistica` com os hiperparâmetros `{'modelo__C': 10.0}`, escolhida na validação pela regra de um erro-padrão, e responde a uma pergunta delimitada: o crédito do exercício ficará sem pagamento até o vencimento? A população é formada por créditos de IPTU lançados, vistos antes do vencimento, o momento da decisão é 1º de janeiro do exercício (premissa: a base não traz a data real do lançamento) e a classe positiva é 1 = sem pagamento até o vencimento (10/03). O modelo escolhido supera o preditor constante (Dummy) na validação por mais de um erro-padrão, e por isso o ganho medido não se explica só pela variação amostral.

No teste congelado, com limiar 0,299 fixado na validação, o modelo obteve acurácia 70,7%, precisão 58,7%, recall 64,8% e F1 0,616, sobre n = 105779 créditos com prevalência 36,3%; a matriz de confusão é [[VN, FP], [FN, VP]] = [[49861, 17506], [13509, 24903]]. As probabilidades tiveram Average Precision 0,602, ROC-AUC 0,740, Brier 0,1902 e ganho de Brier sobre o preditor constante de 19,0%, o que mede quanto o modelo melhora a probabilidade que a simples prevalência do treino daria.

| Modelo | AP | ROC-AUC | Brier | F1 | Escolhido |
|---|---|---|---|---|---|
| dummy | 0,363 | 0,500 | 0,2348 | 0,533 |  |
| regressao_logistica | 0,602 | 0,740 | 0,1902 | 0,616 | sim |
| arvore_decisao | 0,583 | 0,733 | 0,1918 | 0,616 |  |
| random_forest | 0,599 | 0,740 | 0,1904 | 0,618 |  |

## M2 — o crédito inscrito e aberto em t0 será pago integralmente nos 365 dias seguintes?

O M2 usa a família `regressao_logistica` com os hiperparâmetros `{'modelo__C': 0.1}`, escolhida na validação pela regra de um erro-padrão, e responde a uma pergunta delimitada: o crédito inscrito e aberto em t0 será pago integralmente nos 365 dias seguintes? A população é formada por créditos inscritos em dívida ativa até t0 e sem pagamento conhecido em t0, o momento da decisão é data da fotografia da carteira e a classe positiva é 1 = pagamento em (t0, t0 + 365 dias]. O modelo escolhido supera o preditor constante (Dummy) na validação por mais de um erro-padrão, e por isso o ganho medido não se explica só pela variação amostral.

No teste congelado, com limiar 0,062 fixado na validação, o modelo obteve acurácia 73,7%, precisão 8,0%, recall 41,4% e F1 0,133, sobre n = 66511 créditos com prevalência 4,9%; a matriz de confusão é [[VN, FP], [FN, VP]] = [[47640, 15613], [1909, 1349]]. As probabilidades tiveram Average Precision 0,084, ROC-AUC 0,633, Brier 0,0461 e ganho de Brier sobre o preditor constante de 1,9%, o que mede quanto o modelo melhora a probabilidade que a simples prevalência do treino daria.

| Modelo | AP | ROC-AUC | Brier | F1 | Escolhido |
|---|---|---|---|---|---|
| dummy | 0,049 | 0,500 | 0,0469 | 0,093 |  |
| regressao_logistica | 0,084 | 0,633 | 0,0461 | 0,133 | sim |
| arvore_decisao | 0,071 | 0,625 | 0,0464 | 0,133 |  |
| random_forest | 0,081 | 0,645 | 0,0461 | 0,135 |  |

## Considerações éticas e recomendações

Um score de risco aplicado a contribuintes pode concentrar a cobrança em grupos de menor renda, mesmo sem a renda entre os atributos, porque o histórico de pagamento e o valor do imóvel carregam essa informação. Por esse motivo, as predições do teste ficam guardadas com a faixa de renda e a região (`reports/sprint4/predicoes_*.csv.gz` e `metricas_subgrupos.csv`), e a análise da Sprint 5 deve tratar uma disparidade como sinal para investigação, não como certificado de injustiça ou de conformidade (NIST AI RMF 1.0, DOI 10.6028/NIST.AI.100-1). Antes de qualquer uso real, o modelo precisa de dados autorizados, avaliação prospectiva em período posterior e separado do desenvolvimento, e de um responsável pela aprovação, revisão e suspensão do modelo.
