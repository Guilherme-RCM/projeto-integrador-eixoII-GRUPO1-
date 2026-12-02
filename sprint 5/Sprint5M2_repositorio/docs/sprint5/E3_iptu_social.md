# E3 — Proteção dos beneficiários do IPTU Social no código

> **Natureza dos dados.** O cadastro de beneficiários usado aqui é **sintético**: nenhum imóvel ou pessoa real foi identificado. Em produção, a fonte seria o cadastro de isenções da Secretaria Municipal de Finanças (Sefin).

## Introdução

O E3 pede a exclusão formal dos grupos protegidos — idosos, aposentados, pensionistas e pessoas com deficiência de baixa renda — das ações preditivas de cobrança, demonstrada no pipeline com teste automatizado. Este documento mostra quem é protegido e por quê, como a exclusão foi construída para não poder ser esquecida, como os testes a provam e quais limites ficam declarados. A tese é simples: uma proteção legal só vale no código se não depender da memória de quem escreve o próximo filtro, e por isso ela foi construída como porta única, mínima e com falha segura.

## 1. Quem é protegido e por quê

A proteção tem base no Código Tributário do Município de Palmas. O art. 20, II, da Lei Complementar nº 285/2013 isenta do IPTU os imóveis cujos contribuintes sejam idosos com idade superior a 65 anos, aposentados, pensionistas ou deficientes físicos incapacitados para o trabalho, e o § 1º condiciona a isenção, cumulativamente, a um único imóvel edificado, renda mensal de até dois salários mínimos, uso exclusivamente residencial e imposto inferior a 150 UFIP (texto consolidado consultado no portal legislativo de Palmas em 23/11/2026). A expressão "IPTU Social" aparece na comunicação da Prefeitura tanto para essa isenção, que depende de requerimento anual, quanto para a isenção automática do inciso III, voltada aos imóveis residenciais de imposto abaixo de 50 UFIP (Conexão Tocantins, 2025; 2026); o E3 protege o grupo do inciso II, que é o que o enunciado nomeia.

A exclusão vai além da isenção do imposto, e a razão é de proteção de dados. Os dados de quem é isento por política social não servem à finalidade de priorizar a cobrança (LGPD, art. 6º, I), e tratá-los para estimar risco seria tratar mais do que o necessário (art. 6º, III). Há também uma razão estatística: com os beneficiários fora do treino, o modelo aprende sobre a mesma população que vai pontuar. Por isso, a escolha desta sprint foi retirar os beneficiários **do treino e da pontuação**, e não apenas esconder o score deles depois de calculado — calcular e guardar um score já seria tratamento de dado pessoal (art. 5º, X).

## 2. Como a exclusão foi construída

### 2.1 Porta única

A exclusão acontece num só ponto do código, `pipeline/governanca/protecao.py`, chamado logo depois do carregamento da base de créditos em dois lugares: no treino (`experimento.preparar`) e na geração do lote do painel (`lote.gerar`). Um filtro espalhado por várias telas e relatórios poderia ser esquecido no próximo caminho novo; uma porta única, conferida por um teste de arquitetura, não pode. O teste lê a árvore sintática dos dois módulos e reprova o código se alguma carga da base deixar de passar pela porta, e outro teste garante que nenhum outro módulo da camada de modelos carrega a base.

### 2.2 Minimização: a cobrança não sabe por que alguém é protegido

O cadastro de origem tem a categoria do beneficiário, porque é ela que fundamenta a isenção; a porta, porém, lê apenas o pseudônimo do imóvel e a vigência. A deficiência é dado referente à saúde, isto é, dado pessoal sensível (LGPD, art. 5º, II), e a cobrança não precisa saber o motivo da proteção para respeitá-la. Um teste confere que nenhum valor de categoria aparece em nenhuma saída — modelos, relatórios, lote, ranking ou exportação.

### 2.3 Falha segura e atestado

A porta falha de forma segura: cadastro ausente, vazio, ilegível, com pseudônimo ou data inválidos, ou com SHA-256 diferente do autorizado no protocolo (`configs/sprint5.yaml`) interrompe o treino e o lote, e o painel continua no lote anterior. A falha segura é o "desligamento de emergência" que a governança de agentes recomenda (Stryker, IBM Think): na dúvida, o sistema para, em vez de publicar sem proteção. Quando a porta age, o manifesto do lote recebe um **atestado** só com contagens e o hash do cadastro, e o painel recusa qualquer lote de um pacote treinado sob a regra que não traga esse atestado. Assim a exclusão pode ser auditada depois sem que a lista de beneficiários saia do cadastro.

### 2.4 A regra entra na definição do modelo

A regra da proteção faz parte da definição do modelo registrada no pacote. Por isso, o pacote v1 da Sprint 4, treinado com os beneficiários, não pode pontuar sob os protocolos da Sprint 5, e os pacotes v2 e v3 não podem pontuar sob o protocolo antigo; qualquer tentativa é recusada antes de produzir um número.

## 3. O cadastro sintético

Como a base do projeto não tem idade, renda, aposentadoria nem deficiência de ninguém, o script `scripts/gerar_cadastro_iptu_social.py` cria um cadastro que imita o que a Sefin manteria. Cada imóvel sintético recebe uma probabilidade de ser beneficiário que cresce com a renda baixa do setor e com a proporção de pessoas de 60 anos ou mais no setor (Censo 2022); o intercepto é ajustado para que a média seja a taxa-alvo de 5%, e a semente é fixa (20261123), de modo que o arquivo é sempre o mesmo. O resultado são 5.473 beneficiários entre 111.252 imóveis (4,9%): 2.156 idosos, 1.602 aposentados, 903 pensionistas e 812 pessoas com deficiência, em proporções arbitrárias que servem só ao teste por categoria.

A taxa-alvo é uma hipótese, e o documento a trata como tal. A Prefeitura divulgou 30.304 imóveis isentos em 2026, mas esse número soma a isenção automática do inciso III à do inciso II, e não há número público só do inciso II (Conexão Tocantins, 2026). Por isso, o script mede a sensibilidade da composição dos protegidos a três taxas:

| taxa-alvo | imóveis protegidos | Q1 protegido | Q2 | Q3 | Q4 | Q5 | parcela dos protegidos no Q1 |
|---|---|---|---|---|---|---|---|
| 2,5% | 2.696 | 3,9% | 3,5% | 2,2% | 1,2% | 0,6% | 36,2% |
| 5,0% | 5.473 | 7,9% | 7,0% | 4,5% | 2,5% | 1,3% | 36,0% |
| 10,0% | 11.119 | 15,7% | 14,1% | 9,4% | 5,3% | 2,9% | 35,2% |

Em qualquer das três taxas, cerca de um terço dos protegidos está no Q1, e a fração protegida do Q1 é cerca de seis vezes a do Q5. O sorteio usa médias de setor para atribuir uma condição individual, o que é uma hipótese ecológica (Robinson, 1950); além disso, o Censo mede a proporção de pessoas com 60 anos ou mais, idade do Estatuto da Pessoa Idosa (Lei nº 10.741/2003, art. 1º), enquanto a lei municipal protege os idosos com mais de 65 — uma aproximação declarada.

## 4. O que a exclusão produziu

A porta retirou da base todos os créditos dos 5.473 imóveis protegidos — 27.365 dos 556.260 créditos —, e o treino do pacote v3 usou só os 528.895 restantes. No lote `20261124T124459-a74fce`, a carteira pontuada tem 84.127 créditos de 53.078 devedores, e o atestado registra 5.352 créditos da carteira protegida que não foram pontuados; somados, os dois números reproduzem exatamente os 89.479 créditos em dívida ativa da base v3 na data de corte, o que confirma que a porta não perdeu nem duplicou nada. No exercício de 2025, 5.473 créditos de imóveis protegidos deixaram de receber o risco do M1. A exclusão pesa mais sobre os setores pobres — 7,9% dos imóveis do Q1 e 1,25% dos do Q5 são protegidos —, e o Model Card registra essa sub-representação.

## 5. Como os testes provam a exclusão

Os testes estão em `tests/governanca/test_iptu_social.py` e rodam sobre um mundo sintético pequeno, treinado do início ao fim com a regra da Sprint 5, em que o cadastro reúne as quatro categorias e dois "sentinelas": o imóvel com mais inadimplências no histórico e o de maior principal, isto é, quem a cobrança mais priorizaria sem a porta. Os testes cobrem oito situações:

1. **cada categoria** (teste parametrizado com idoso, aposentado, pensionista e pessoa com deficiência) fica fora da base de treino, de todos os conjuntos, das predições, do lote, do ranking e da exportação;
2. **os sentinelas** ficam fora do topo do ranking, do risco do M1 e da base, e um teste de controle confirma que eles estariam na base sem a porta;
3. **a categoria nunca sai do cadastro**: nenhum valor de categoria aparece em modelos, relatórios ou lote, e nenhuma tabela ganha a coluna;
4. **o atestado tem só contagens e hash**, no lote e nos metadados do pacote;
5. **a conciliação fecha**: créditos excluídos mais cobráveis somam a base, e a carteira do lote bate com o manifesto;
6. **a falha é segura**: cadastro ausente ou alterado impede o lote e mantém o ponteiro do painel; cadastro ausente impede o treino; cadastro vazio, sem colunas, com pseudônimo inválido ou data fora do formato é recusado;
7. **tentativas de furar a porta** falham: pseudônimo com espaço, com zeros à esquerda ou duplicado continua excluído; a vigência é respeitada na data de referência; base com chave de outro tipo é recusada em vez de passar calada;
8. **a arquitetura não permite atalho**: toda carga da base passa pela porta, o painel recusa lote sem atestado e o pacote treinado sem a regra não pontua sob ela.

Além dos testes, o verificador da Sprint 5 (`scripts/verificar_sprint5.py`) confere o **lote publicado de verdade**: nenhum pseudônimo do cadastro aparece nos arquivos do lote ativo. Para reproduzir: `python -m pytest tests/governanca -q` e `python scripts/verificar_sprint5.py`.

## 6. Revisão pela ótica da ANPD e limites

A revisão final usa as perguntas que um agente de fiscalização da ANPD faria. O grupo protegido fica fora de todo tratamento preditivo, e isso é verificável por teste e por atestado. Nenhum dado sensível entra no sistema de cobrança. Na falha, o sistema protege, porque para em vez de publicar. A exclusão pode ser auditada sem revelar quem é beneficiário. Os limites que permanecem são quatro: o cadastro é sintético e a taxa-alvo é hipótese; o sorteio é ecológico e usa 60 anos onde a lei diz 65; a renovação anual da isenção não foi simulada (a vigência começa em 2021 e não termina); e, em produção, a proteção depende de o cadastro da Sefin estar atualizado a cada lote, o que exige um procedimento de sincronização e um canal para o contribuinte avisar que foi pontuado indevidamente.

As referências citadas estão, com o DOI conferido, em [REFERENCIAS.md](REFERENCIAS.md); a decisão de arquitetura está no ADR-ML-11 ([ADRs.md](ADRs.md)).
