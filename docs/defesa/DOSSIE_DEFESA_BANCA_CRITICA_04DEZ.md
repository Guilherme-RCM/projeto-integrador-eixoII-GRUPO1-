# Dossiê de Defesa Pública contra Banca Crítica Especializada — Fase Final (03 e 04/12/2026)

**Universidade Federal do Tocantins (UFT) — Bacharelado Interdisciplinar em Inteligência Artificial (BIINAR) — Eixo II (2026/2)**  
**Projeto:** Sistema de Inteligência Tributária — Priorização da Cobrança da Dívida Ativa de Palmas-TO (Opção D)  
**Versão Canônica da Defesa:** Pacote `sprint5-v3` (Cura em Mistura + Vacância Censitária · Lote Governado `20261124T124459-a74fce`)  
**Coordenação:** Prof. Dr. David Nadler Prata e Colegiado Docente do Eixo II  
**Equipe Oficial (Grupo 1 — 4 Integrantes):**
- **Samuel Jacó (`@samueljaco591`)** — Bloco 1 (`00:00–04:00`): Problema Fiscal Real de Palmas (SICONFI/NUCLEOGOV), Estruturas de Dados, MySQL 8.4 em 3FN e Pipeline ETL Ético
- **José Guilherme (`@josegui04monici-arch`)** — Bloco 2 (`04:00–08:00`): Corte Anti-Vazamento em $t_0$, Seleção Estatística de M1 e Evolução de M2 sob Cura em Mistura (`v2 → v3`) + Anexos B e C
- **Kaio Douglas Santos (`@kaiodouglassantos`)** — Bloco 3 (`08:00–12:00`): Demonstração ao Vivo do MVP em **Streamlit** (`app/painel_sprint4.py` + Contingência Desktop `app.qt` no lote `v3`), Prova *Antes → Depois* do Gate `A01` e Acessibilidade WCAG 2.2
- **Guilherme Rocha (`@Guilherme-RCM`)** — Bloco 4 (`12:00–16:00`): Governança Algorítmica, *Fairness* Oposto (`M1` vs. Fila `38,4×`), SHAP Exato/LGPD Art. 20, Transição Sefin (CTN Art. 198) e Régua da Banca

---

## 1. Alinhamento Estratégico com a Rubrica Oficial (`PI_FaseFinal_Defesa04dez2026.pdf`)

A Fase Final corresponde a **30% da nota semestral do Eixo II**, dividida em **quatro critérios de 25%**. Todas as referências a código, métricas e arquivos neste dossiê foram conferidas linha a linha contra o repositório:

| Critério da Rubrica (25% cada) | O que a Banca Crítica Inspeciona | Evidência Executável e Documental Verificada no Repositório |
|---|---|---|
| **1. Engenharia de Dados e Software (25%)** | Modelagem relacional, estruturas com complexidade provada, pipeline reprodutível, coleta ética, cobertura, tipos e CI. | `43` tabelas MySQL 8.4 em 3FN + migração aditiva `V002__tabelas_retorno_ml.sql`; trava `validar_seguranca_execucao_sql()` em `etl/sql_runner.py` (`PermissionError` "Gate A06"); leitura única `ler_snapshot_atomico()` em `etl/carregar_receita.py` (`A13`); coleta RFC 9309 sem I/O em *import* (`sprint 3/coleta_prefeitura.py`, `A07`); `14` contratos `import-linter`, `0` erros Pyright, `1.000+` testes automatizados na árvore `v3` e CI ativa na raiz (`.github/workflows/qualidade.yml`, `A05`). |
| **2. Qualidade do Modelo de IA (25%)** | Ausência de vazamento temporal, validação cronológica, comparação honesta com *baselines*, evolução fundamentada do M2 e integridade SHA-256. | Corte estrito em $t_0$ + lista `PROIBIDAS` (`pipeline/ml/dados.py`) + teste sentinela (`tests/ml/test_dados_tempo.py`); `M1` Regressão Logística (`ROC-AUC = 0,740`, `AP = 0,602`, `MCC = 0,381`, vencendo XGBoost `-0,0032` AP na validação); `M2` sob cura em mistura pré-registrada (`configs/recuperacao_v3.yaml`, `ADR-ML-15`): `ROC-AUC` salta de `0,507` (`v2`) para **`0,633`** (`0,605` sem `imovel_desocupado`); carga exclusiva via `artefatos.conferir()` pré-`joblib.load` (`A08`); Anexos B e C provando onde reside o sinal preditivo. |
| **3. Rigor Ético e Governança (25%)** | LGPD, sigilo fiscal, proteção do IPTU Social antes do treino e na pontuação, análise de *fairness*, SHAP exato (Art. 20) e parecer simulado da ANPD. | **Gate Crítico `A01` encerrado por desenho:** porta única `pipeline/governanca/protecao.py` (`categoria_lida: False`, LGPD art. 5º, II) exclui os **`5.473` imóveis protegidos** (LC Palmas nº 285/2013, art. 20, II) do treino e do lote ativo `20261124T124459-a74fce` (**`0` protegidos expostos** em `creditos_m2`, `devedores_m2` e `risco_m1`, conferido por `_conferir_protecao()` em `painel.py`); SHAP linear exato (`erro máx. = 1,11e-15`); `61/61` DOIs conferidos (Crossref + DataCite); higiene `A04`/`A12`/`A14`/`A15`. |
| **4. Apresentação e Defesa Oral (25%)** | Domínio equilibrado dos 4 integrantes, tempo entre **15 e 20 minutos**, MVP ao vivo com Plano B e precisão na sabatina. | Roteiro cronometrado de **16:00 minutos exatos** (`4 × 04:00`), painel principal **Streamlit** (`streamlit run app/painel_sprint4.py`) e contingência Desktop Qt (`python -m app.qt`) abrindo diretamente no lote `v3` (`53.078` devedores / `84.127` créditos cobráveis), protocolo Plano B `< 10s` e verificador `scripts/ensaio_defesa_ponta_a_ponta.py`. |

---

## 2. Roteiro Cronometrado da Defesa Oral (16:00 Minutos — Janela Oficial 15–20 min)

### Bloco 1 (`00:00 – 04:00`) — Samuel Jacó (`@samueljaco591`)
**Tema:** *Problema Fiscal Real de Palmas, Arquitetura Relacional e Pipeline ETL Ético*

- **`00:00 – 01:15` | Relevância Pública e Taxa Real de Recuperação de Palmas (Slides 1–2):**
  - Contextualizar a Opção D perante a autonomia fiscal de Palmas (`24,4%–29,1%` das receitas correntes, ODS 17.1) e o prazo prescricional de **5 anos (CTN, art. 174)**.
  - Apresentar o cruzamento inédito do **Anexo B** (`scripts/coletar_estoque_divida_ativa.py`): cruzando o estoque patrimonial declarado por Palmas no **SICONFI** (`R$ 1,06 bi` no início de 2024; `R$ 919,6 mi` no início de 2025; salto contábil para `R$ 1,88 bi` no fim de 2025 documentado com cautela em `EDA.md` §12.1) com o fluxo recebido no **NUCLEOGOV**, provamos que Palmas recupera em mediana apenas **`4,06%` do estoque ao ano** (`1,9%` a `7,0%` entre 2016 e 2025) — um terço dos `12%` que a simulação inicial supunha.
- **`01:15 – 02:35` | Estruturas de Dados Fundamentadas e MySQL 8.4 em 3FN (Slide 3):**
  - Apresentar o trio implementado do zero: Tabela Hash com capacidade prima ($\mathcal{O}(1)$ médio), Heap binária de ações com fila versionada ($\mathcal{O}(\log n)$) e Grafo de adjacência ($\mathcal{O}(V+E)$).
  - Mostrar o esquema **MySQL 8.4 em 3FN (`43` tabelas, `3` views)** separando receita observada real do domínio operacional sintético, a migração aditiva `V002__tabelas_retorno_ml.sql`, a trava `validar_seguranca_execucao_sql()` em `etl/sql_runner.py` (`Gate A06`) e a leitura única `ler_snapshot_atomico()` em `etl/carregar_receita.py` (`Gate A13`).
- **`02:35 – 04:00` | Coleta Ética RFC 9309, Camadas ETL e Estudo de Dimensões Brutas (Slide 4):**
  - Explicar o pipeline *pipes and filters* (`bruto → limpo → pronto`): `robots.txt` (RFC 9309), ritmo `>= 1 s`, TLS `>= 1.2`, centavos inteiros deflacionados pelo IPCA (SGS 433) e `33` validações impeditivas.
  - Antecipar o achado do **Anexo C**: as variáveis agregadas do pacote público (`.zip` IBGE/GeoPalmas) sozinhas entregam `MCC = 0,006` na inadimplência e `MCC = -0,006` na recuperação, provando matematicamente que o sinal real depende do histórico individual de pagamento sob guarda da Sefin (CTN, art. 198).
  - *Transição:* *"Com os dados públicos conciliados e o estoque real medido em 4,06% ao ano, passo ao José Guilherme para mostrar o protocolo anti-vazamento e a modelagem do pacote v3."*

### Bloco 2 (`04:00 – 08:00`) — José Guilherme (`@josegui04monici-arch`)
**Tema:** *Corte Anti-Vazamento em $t_0$, Seleção do M1 e Cura em Mistura no M2 (`v2 → v3`)*

- **`04:00 – 05:15` | Controle Triplo contra Vazamento Temporal em $t_0$ e Exclusão Pré-Treino (Slide 5):**
  - Explicar por que `M1` e `M2` respondem a perguntas distintas em instantes distintos ($t_0 = \text{01/01}$ no `M1`; data da fotografia da dívida aberta no `M2`) e excluem **antes do treino e da pontuação** os `5.473` imóveis do IPTU Social (`ADR-ML-11`).
  - Mostrar as três barreiras em `pipeline/ml/dados.py` e `tests/ml/test_dados_tempo.py`: reconstrução de eventos anteriores a $t_0$, lista `PROIBIDAS` (bloqueando valor lançado corrente, renda e território) e **teste sentinela** que insere pagamento futuro em `2025-06-01` provando invariância exata da matriz $X_{t_0}$ (KAUFMAN et al., 2012).
- **`05:15 – 06:35` | Desempenho do M1 (`sprint5-v3`) e Escolha Parcimoniosa (Slide 6):**
  - Divisão temporal: treino `2021–2023` (`317.337` créditos), validação `2024`, teste único `2025` (`n = 105.779`, prevalência `36,3%`).
  - Pela regra de **1 erro-padrão**, a **Regressão Logística (`C = 10,0`, limiar `0,299`)** obteve **`ROC-AUC = 0,740`** `[0,737–0,743]`, **`AP = 0,602`** `[0,598–0,608]` (praticamente idêntica ao `0,606` do `v1`: proteger o IPTU Social não custou acurácia!), **`Brier = 0,1902`** (`-19,0%` sobre constante), **`MCC = 0,381`** e **`69,3%` de precisão no topo 10%**.
  - Justificar o descarte de modelos mais complexos com dados medidos: *XGBoost* perdeu na validação (`-0,0032` em AP, `comparacao_xgboost.csv`), e a Base Vetorial (`AP = 0,641`, `E5_base_vetorial.md`) foi mantida apenas como estudo porque dimensões censitárias agravam os falsos positivos nos setores pobres (`ADR-ML-10`).
- **`06:35 – 08:00` | Do `v2` (`0,507`) ao `v3` (`0,633`): Regra de Cura em Mistura no M2 (Slide 7):**
  - No `v2`, a recuperação uniforme de `12%` da Sprint 3 deixava o `M2` em `ROC-AUC = 0,507` (`MCC = -0,002`).
  - No `v3`, pré-registramos em `configs/recuperacao_v3.yaml` (`ADR-ML-15`) um modelo de **cura em mistura** (FAREWELL, 1982; TONG; MUES; THOMAS, 2012): combinando a taxa real de `4,06%` de Palmas com a prescrição de 5 anos, provamos que apenas $\pi \in [0,25; 0,36]$ das dívidas é paga algum dia ($\pi_{\text{médio}} = 0,30$, $\lambda = 0,226$/ano) e incluímos `imovel_desocupado` sorteado da vacância real do Censo 2022 (ALM et al., 2014).
  - No teste congelado de `31/07/2025` (`n = 66.511`, prevalência `4,9%`), o `M2` atinge **`ROC-AUC = 0,633`** `[0,623–0,642]`, `MCC = 0,083` `[0,074–0,091]` (`0,605` sem desocupação) e captura **`45,5%` de todo o principal recuperado abordando apenas o topo 10%** — mantendo ressalva explícita de que a regra ainda depende de validação em pagamentos reais da Sefin.
  - *Transição:* *"Passo agora ao Kaio Douglas para demonstrar o painel Streamlit ao vivo sobre o lote governado v3."*

### Bloco 3 (`08:00 – 12:00`) — Kaio Douglas Santos (`@kaiodouglassantos`)
**Tema:** *Demonstração ao Vivo do Painel Principal Streamlit (`v3`), Prova do Gate `A01` e Acessibilidade*

- **`08:00 – 09:25` | Abertura ao Vivo do Painel Streamlit (`http://localhost:8501`) e Atestado do Gate `A01` (Slide 8 + Navegador Vivo):**
  - Exibir o painel web principal **Streamlit** (`streamlit run app/painel_sprint4.py` em `sprint 5/Sprint5M2_repositorio/`, com a janela Desktop Qt `python -m app.qt` já aberta em segundo plano como Plano B.1) carregando o **lote ativo `20261124T124459-a74fce` (`sprint5-v3`)** após conferir todos os hashes SHA-256 e a versão do `scikit-learn` (`artefatos.conferir`).
  - Apontar no topo fixo da página os dois avisos institucionais: o alerta amarelo permanente de **Dados Individuais Sintéticos** e o banner verde de **Proteção do IPTU Social ativa e conciliada (LC Palmas nº 285/2013, art. 20, II)** — contrastando o lote histórico da Sprint 4 (`2.972` devedores / `4.614` créditos protegidos, hoje bloqueado em `painel_sprint4.py` contra reativação acidental) com o lote `v3` ativo: **`5.473` imóveis protegidos (`27.365` créditos) excluídos antes do treino e da pontuação**, `categoria sensível lida: não` e **`0` imóveis protegidos expostos**!
- **`09:25 – 10:50` | Percurso pelas 4 Abas do Streamlit (`Ranking`, `Mapa por setor`, `Projeção` e `Evidências`):**
  - **Aba 1 (`Ranking`) + Barra Lateral:** filtrar por região (ex.: `NORTE` ou `SUL`), alternar entre ordenação por *valor esperado* e por *score* e ajustar o *top-k* (`10` a `500`), destacando que os filtros selecionam exatamente o mesmo universo em todas as abas sem reajustar modelo em tempo de interação.
  - **Aba 2 (`Mapa por setor`):** exibir o mapa interativo `PyDeck` sobre a malha censitária real de Palmas nas três métricas (`Inadimplência observada`, `Risco previsto M1` e `Valor esperado M2`), apontando a **supressão automática em cinza onde há menos de `10` imóveis/devedores** (proteção contra singularização territorial) e a tabela complementar dos 20 maiores setores.
  - **Aba 3 (`Projeção`) e Aba 4 (`Evidências`):** mostrar os 4 cartões conciliados ao centavo da carteira completa (**`84.127` créditos elegíveis**, **`53.078` devedores sintéticos**, **`R$ 62,2 mi`** de principal em aberto — `R$ 62.217.957,08` — e **`R$ 4,1 mi`** de valor esperado em 365 dias — `R$ 4.128.140,81`, **`6,6%` do principal**), o aviso explícito *"não é aumento causal de arrecadação"*, o botão `Baixar seleção (CSV)` (também livre de protegidos) e, na aba **Evidências**, as tabelas auditáveis do teste congelado, da seleção por 1 erro-padrão e dos subgrupos.
- **`10:50 – 12:00` | Paridade com Contingência Qt, Acessibilidade WCAG 2.2 AA e Prova no Terminal (Slide 9 + Terminal):**
  - Destacar que a contingência Desktop Qt (`app.qt`) consome exatamente a mesma camada `pipeline/ml/painel.py`, com contraste WCAG 2.2 auditado (`test_painel_qt.py`), somada à validação `AppTest` do Streamlit (`test_painel.py`) e aos rótulos `<label for>` no HTML da Sprint 3 (`test_remediacao_s3_a07_a10_v01.py`, `A10`).
  - Mostrar no terminal a execução limpa de `python scripts/ensaio_defesa_ponta_a_ponta.py` (`5/5` etapas `[OK]`).
  - *Transição:* *"Com o MVP demonstrado ao vivo e zero protegidos expostos, passo ao Guilherme Rocha para a auditoria ética, jurídica e a resposta à Régua da Banca."*

### Bloco 4 (`12:00 – 16:00`) — Guilherme Rocha (`@Guilherme-RCM`)
**Tema:** *Disparidades Opostas (`M1` vs. Fila), SHAP Exato (Art. 20), Parecer ANPD e Régua da Banca*

- **`12:00 – 13:00` | Disparidades em Sentidos Opostos e Rejeição Fundamentada de Limiares por Grupo (Slides 10–11):**
  - Expor os dois achados empíricos pré-registrados em `configs/governanca_sprint5.yaml`:
    1. **No `M1`:** marca `4,0×` mais créditos em `Q1` (`61,6%`) do que em `Q5` (`15,3%`, razão `0,248 < 0,80`) e impõe **`45,4%` de falsos positivos aos bons pagadores de `Q1`** contra **`10,9%` em `Q5`**, porque a prevalência difere (`52,8%` vs. `16,1%` — teorema de Chouldechova/Kleinberg) e porque `valor_relativo_anterior` atua como *proxy* de renda com **`AUC = 0,969`**.
    2. **Na fila de cobrança (topo 10% por valor esperado):** ocorre o **oposto** — `Q5` aparece **`38,4×` mais que `Q1`** (`52,6%` vs. `1,4%`, contra `18,1×` no `v2`), pois o `M2` prevê maior pagamento em setores ricos (`63,2%` vs. `13,0%`, razão `0,206`).
  - Mostrar que medimos duas mitigações algorítmicas (`mitigacao.json`): *reponderação* falhou em reduzir a diferença de FP, e *limiares por quintil* derrubaram o recall além do teto pré-registrado (além de tratarem contribuintes pela renda média do bairro — falácia ecológica, Robinson, 1950). Por isso adotamos **mitigação sociotécnica (`ADR-ML-12`)**: ação graduada não punitiva para `M1`, cobertura mínima por setor na fila do `M2` (evitando prescrição no `Q1`) e gatilho trimestral de suspensão.
- **`13:00 – 13:55` | Explicabilidade SHAP Linear Exata, Falta de Acionabilidade e Art. 20 da LGPD (Slide 12):**
  - Mostrar que nossa decomposição SHAP em forma fechada reproduz o log-chance dos `105.779` créditos de teste com **erro máximo de `1,11e-15`** (`explicacao.json`, sem instabilidade de amostragem do LIME), gerando carta contrastiva em linguagem cidadã (MILLER, 2019).
  - Destacar o achado crítico da seção 3.4 do RIA: `debitos_abertos_t0` tem peso quase nulo e sinal invertido no `v3`, logo **quitar débitos hoje não baixa o score** — o modelo decide pelo passado. Por isso a revisão humana (adotada por governança mesmo após o veto ao § 3º do art. 20 na Lei 13.853/2019) foca em **retificação cadastral (art. 18, III)** e atendimento presencial proposto nas unidades do Resolve Palmas (`A03`).
- **`13:55 – 14:40` | Parecer Simulado da ANPD e Pedido Formal à Sefin sob o Art. 198 do CTN (Slide 13):**
  - Sintetizar o **Anexo A do RIA** (`6` conformidades e `7` pendências transparentes antes de produção) e a minuta formal em `Pedido_Sefin/PEDIDO_DADOS_SEFIN.md` (convênio sob sigilo fiscal do art. 198 do CTN, pseudonimização HMAC-SHA-256 na Sefin, cadastro vigente da LC Palmas nº 285/2013 e histórico individual de parcelamentos/rompimentos validado no Anexo B/C).
- **`14:40 – 16:00` | Encerramento: Resposta em Dois Níveis à Régua da Banca (Slide 14):**
  - Responder diretamente à pergunta central do edital (*"Este sistema poderia ser entregue à Sefin amanhã?"*) com a formulação abaixo.

---

## 3. A Régua da Banca: Resposta Oficial em Dois Níveis (ML-TRL & NIST AI RMF 1.0)

> **"Este sistema poderia ser entregue à Sefin amanhã?"**
>
> **Nível 1 — Para avaliação e homologação técnica assistida *in loco* pela Sefin amanhã: SIM.**  
> Entregamos um sistema sociotécnico completo, autossuficiente e auditável ponta a ponta: pipeline ETL respeitando `robots.txt` e TLS, banco MySQL 8.4 em 3FN protegido contra DDL destrutivo (`Gate A06`), protocolo anti-vazamento em $t_0$, porta *fail-safe* do IPTU Social excluindo os beneficiários antes do treino e da pontuação com **interseção zero provada no lote `v3` (`0` expostos em `53.078` devedores)**, explicação SHAP exata (`erro 1,11e-15`), `12/12` controles automatizados da Sprint 5 aprovados, mais de `1.000` testes passando e minuta técnico-jurídica pronta sob o art. 198 do CTN.
>
> **Nível 2 — Para operação decisória sobre cidadãos reais amanhã, sem etapa de homologação: NÃO — e o próprio parecer simulado da ANPD no nosso RIA classifica o sistema como *conforme para uso experimental e não apto para produção imediata*.**  
> Cinco atos institucionais indelegáveis da Prefeitura precisam ocorrer antes de qualquer uso real:
> 1. **Designação do Encarregado (DPO), canal presencial oficial e aprovação do RIPD (LGPD, arts. 23, 38 e 41);**
> 2. **Substituição da base sintética e da regra imposta do `v3` por lançamentos, pagamentos e parcelamentos reais pseudonimizados sob o art. 198 do CTN**, reavaliando a permanência de `valor_relativo_anterior` (`AUC = 0,969` para renda);
> 3. **Conexão da porta `protecao.py` ao cadastro administrativo vigente do art. 20, II e III, da LC Palmas nº 285/2013** a cada lote;
> 4. **Regra operacional de cobertura mínima por setor na fila**, impedindo que a concentração `38,4×` no `Q5` deixe prescrever créditos em outros setores, e **ação graduada sob revisão humana** para conter os `45,4%` de falsos positivos do `M1` no `Q1`;
> 5. **Teste de compreensão da carta de explicação do Art. 20 junto a contribuintes reais** no atendimento do Resolve Palmas.

---

## 4. Blueprint Slide-a-Slide Cronometrado (14 Slides — `16:00` Exatos)

| Slide | Tempo | Acumulado | Orador | Título do Slide | Elementos Visuais e Números Verificados |
|---:|---:|---:|---|---|---|
| **01** | `00:30` | `00:30` | Samuel | **Inteligência Tributária Governada — Palmas/TO (`sprint5-v3`)** | Grupo 1 (4 integrantes), UFT/BIINAR, selo `CAMADA INDIVIDUAL 100% SINTÉTICA (CTN 198 / LGPD)`. |
| **02** | `00:45` | `01:15` | Samuel | **Taxa Real de Recuperação de Palmas (SICONFI × NUCLEOGOV)** | Série `2016–2025` do Anexo B: mediana real **`4,06%/ano`** (`1,9%`–`7,0%`), autonomia ODS 17.1 (`24,4%–29,1%`), nota sobre estoque `R$ 1,88 bi` fim/2025 e prescrição de 5 anos (CTN 174). |
| **03** | `01:20` | `02:35` | Samuel | **Estruturas de Dados e MySQL 8.4 em 3FN (`43` Tabelas)** | Hash primo + Heap versionada + Grafo; separação receita real × operacional sintético; `V002__tabelas_retorno_ml.sql`, `Gate A06` (`sql_runner.py`) e `Gate A13` (`ler_snapshot_atomico`). |
| **04** | `01:25` | `04:00` | Samuel | **Pipeline ETL Ético e Achado do Anexo C (Dados Brutos)** | `7` fontes públicas, `robots.txt`, TLS, `33` regras; tabela do Anexo C mostrando que `.zip` agregado sozinho dá `MCC = 0,006` / `-0,006` vs. histórico Sefin (`AUC 0,707` / `0,676`). |
| **05** | `01:15` | `05:15` | José | **Protocolo Anti-Vazamento em $t_0$ e Exclusão Pré-Treino** | Linha do tempo `2021–2023` / `2024` / `2025`; lista `PROIBIDAS` + teste sentinela (`2025-06-01`); exclusão dos `5.473` imóveis do IPTU Social antes do treino (`ADR-ML-11`). |
| **06** | `01:20` | `06:35` | José | **Desempenho do M1 (`v3`) e Comparação entre Algoritmos** | `n = 105.779`: `ROC-AUC = 0,740`, `AP = 0,602` (`= v2`, sem perda por proteger isentos), `MCC = 0,381`, topo 10% = `69,3%`; derrota do XGBoost (`-0,0032` AP) e trade-off da Base Vetorial (`ADR-ML-10`). |
| **07** | `01:25` | `08:00` | José | **M2 sob Cura em Mistura (`v2: 0,507` → `v3: 0,633`)** | Faixa viável $\pi \in [0,25; 0,36]$ ($\pi = 0,30$, $\lambda = 0,226$) + vacância Censo 2022 (`0,605` sem desocupação); topo 10% captura **`45,5%` do valor recuperado** (`n = 66.511`). |
| **08** | `01:25` | `09:25` | Kaio | **Gate Crítico `A01`: Lote `v3` Ativo com Interseção Zero** | Comparação `20261108T042152-6f13fb` (`S4`, bloqueado na UI) → **`20261124T124459-a74fce` (`v3`)**: `53.078` devedores, `84.127` créditos (`R$ 62,2 mi` em aberto / `R$ 4,1 mi` esperados), `5.473` excluídos, **`0` expostos**. |
| **09** | `02:35` | `12:00` | Kaio | **Demo ao Vivo: Painel Principal Streamlit + Terminal** | Navegação viva nas 4 abas do Streamlit (`Ranking`, `Mapa por setor` com supressão `< 10`, `Projeção` + CSV e `Evidências`) + execução de `ensaio_defesa_ponta_a_ponta.py` (`5/5 [OK]`). |
| **10** | `00:45` | `12:45` | Guilherme | **Equidade em Dois Sentidos: `M1` (`Q1`) vs. Fila (`38,4× Q5`)** | Figuras `equidade_m1_quintis.png` e `equidade_lista_teste_quintis.png`: FP `45,4%` (`Q1`) vs. `10,9%` (`Q5`), *proxy* `valor_relativo_anterior` (`AUC = 0,969`) e concentração `38,4×` no topo da fila. |
| **11** | `00:55` | `13:40` | Guilherme | **Por que a Mitigação é Sociotécnica (`ADR-ML-12`)** | Figura `mitigacao_fpr.png`: limiares por quintil violam teto de perda de recall e reponderação não reduz FP → ação graduada, cobertura mínima por setor e gatilho trimestral. |
| **12** | `00:55` | `14:35` | Guilherme | **SHAP Linear Exato (`1,11e-15`), Carta Art. 20 e Acionabilidade** | Figura `explicacao_exemplo.png`: carta contrastiva (Miller, 2019), descoberta do sinal invertido em `debitos_abertos_t0` → foco em retificação cadastral (art. 18) e Resolve Palmas proposto. |
| **13** | `00:40` | `15:15` | Guilherme | **Parecer Simulado da ANPD e Pedido Formal à Sefin (CTN 198)** | Quadro `6 conformidades × 7 pendências` (Anexo A do RIA) + protocolo `Pedido_Sefin/PEDIDO_DADOS_SEFIN.md` (pseudonimização na origem + histórico de parcelamentos). |
| **14** | `00:45` | `16:00` | Guilherme | **A Régua da Banca: Entregar à Sefin Amanhã?** | Síntese final em dois níveis: **SIM para homologação assistida *in loco*** vs. **NÃO para decisão autônoma sem os 5 atos estatais indelegáveis**. |

---

## 5. Protocolo de Contingência Operacional — Plano B (`< 10 Segundos` de Troca)

Antes do início da sessão, Kaio Douglas deixa abertas localmente (a partir de `sprint 5/Sprint5M2_repositorio/`, usando o `.venv` homologado) três camadas independentes de internet:

1. **Camada Primária (Painel Web Principal em Streamlit):** `streamlit run app/painel_sprint4.py` aberto no navegador em `http://localhost:8501` sobre o lote governado `20261124T124459-a74fce` (com o banner verde de `5.473` imóveis do IPTU Social excluídos e as 4 abas prontas).
2. **Plano B.1 — Troca Instantânea (`Alt+Tab`, `< 3 s`):** Aplicação Desktop nativa `python -m app.qt` já aberta em segundo plano lendo exatamente o mesmo lote `v3` e a mesma camada `pipeline/ml/painel.py` (caso o navegador ou a porta local sofra qualquer bloqueio).
3. **Plano B.2 — Contingência Gráfica Estática (`< 10 s`):** Capturas oficiais em alta resolução sobre o pacote `v3` em [`sprint 5/E4_Portfolio/painel/`](../../sprint%205/E4_Portfolio/painel) (`01_resumo.png` a `05_sobre_o_modelo.png`) + saída auditável de `python scripts/ensaio_defesa_ponta_a_ponta.py`.

---

## 6. Caderno de Sabatina Crítica: 18 Perguntas Difíceis e Respostas Blindadas

### Eixo I — Dados, Engenharia de Software e Banco Relacional

1. **P01 — *"Se os dados individuais são sintéticos, o que exatamente vocês provaram sobre Palmas?"***
   - **Resposta:** Provamos três coisas sobre dados **100% reais e oficiais de Palmas**: (1) medimos pela primeira vez no projeto a **taxa histórica real de recuperação da dívida ativa (`4,06%` ao ano em mediana, 2016–2025)** cruzando o balanço patrimonial do SICONFI com a receita do NUCLEOGOV (`Anexo B`); (2) provamos em três bancadas (`Anexo C`) que agregados censitários e geográficos públicos (`733` setores do Censo 2022 e `284` quadras do GeoPalmas) não substituem o histórico individual protegido pelo sigilo fiscal (**CTN, art. 198**); e (3) entregamos toda a engenharia de dados, validação temporal e travas éticas testadas para rodar *on-premise* na Sefin assim que formalizado o convênio em `Pedido_Sefin/PEDIDO_DADOS_SEFIN.md` (MORRIS; WHITE; CROWTHER, 2019, DOI `10.1002/sim.8086`).

2. **P02 — *"Como o sistema garante que nenhum beneficiário do IPTU Social seja cobrado ou sequer treine o modelo?"***
   - **Resposta:** Por uma porta única com falha fechada em `pipeline/governanca/protecao.py` (`ADR-ML-11`), fundamentada no **art. 20, II, da LC Palmas nº 285/2013**. Os `5.473` imóveis protegidos do cadastro sintético são retirados **antes do treino e antes da pontuação**, sem ler a coluna `categoria` (`categoria_lida: False`, protegendo o dado sensível de deficiência — LGPD, arts. 5º, II, e 6º, III). Na abertura do painel, `_conferir_protecao()` em `pipeline/ml/painel.py` exige o atestado conciliado no manifesto, `verificar_sprint5.py` (`lote_v2`) varre fisicamente `creditos_m2`, `devedores_m2` e `risco_m1` comprovando **`0` protegidos expostos**, e `servico.py` bloqueia a reativação acidental do lote histórico da Sprint 4 (`Gate A01`).

3. **P03 — *"Por que há dois cadastros/números na história do projeto (30 mil isentos na prefeitura vs. 5.473 no cadastro sintético do v3)?"***
   - **Resposta:** Documentamos essa distinção com precisão jurídica em `E3_iptu_social.md` e `REFERENCIAS.md` (`conexaoto2026`, `palmas_ctm`): os ~30.304 imóveis divulgados pela Prefeitura de Palmas somam o **inciso III** (isenção automática por padrão construtivo/valor venal baixo) e o **inciso II** (requerimento anual de idosos > 65 anos, aposentados, pensionistas e PcD com renda até 2 salários mínimos). Nosso cadastro sintético (`data/protegido/cadastro_iptu_social.csv`) modela especificamente os quatro grupos vulneráveis do **art. 20, II** (`5.473` imóveis ~ `5%` da base) e ainda mede a análise de sensibilidade em múltiplas taxas-alvo (`iptu_social_sensibilidade.csv`).

4. **P04 — *"Por que o painel lê arquivos `.csv.gz` selados por SHA-256 em vez de consultar o MySQL 8.4 diretamente?"***
   - **Resposta:** Para separar o plano transacional (**OLTP**, `43` tabelas em 3FN + `V002__tabelas_retorno_ml.sql`) do plano de **auditoria algorítmica reproduzível** (`COMO_O_SISTEMA_FUNCIONA.md`, Etapa 9). Um lote imutável assinado por SHA-256 (`20261124T124459-a74fce`) garante que, se um cidadão contestar uma priorização meses depois (LGPD, art. 20), o controlador audite exatamente os bytes que o analista viu naquela data, além de impedir que uma carga parcial ou mutação concorrente exponha registros não validados.

5. **P05 — *"Como vocês evitaram comandos `DROP TABLE` acidentais em banco persistente e condições de corrida na leitura do CSV?"***
   - **Resposta:** Em `etl/sql_runner.py`, a função `validar_seguranca_execucao_sql()` levanta `PermissionError("[Gate A06]...")` se qualquer comando contiver `DROP` ou `TRUNCATE` fora de bancos terminados em `_teste`/`_test`/`_lab`/`_ci` ou sem `permitir_reset_laboratorio=True`; e em `etl/carregar_receita.py`, `ler_snapshot_atomico()` executa uma única chamada `Path.read_bytes()` para extrair simultaneamente o digest SHA-256, o tamanho em bytes e as linhas CSV em memória, eliminando qualquer janela *TOCTOU* (`Gate A13`).

6. **P06 — *"Vocês encontraram vícios nos notebooks de exemplo recebidos na disciplina?"***
   - **Resposta:** Sim, e documentamos cada correção com respeito e rigor metodológico nos **Anexos B e C**: no `EDA_INADIMPLENTES.ipynb` e no `Previsao_Inadimplentes.ipynb`, identificamos leitura truncada nas primeiras `1.000` de `20.000` linhas, aplicação de `SMOTEN` **antes** de separar treino e teste (contaminando o teste com vizinhos sintéticos do treino), uso de um alvo (`divida_recuperada_12m`) e de `iptu_social` como *features* para prever o outro alvo, e erro de mapeamento de rótulos que zerava o recall. Substituímos tudo por scripts determinísticos (`analisar_carteira_coordenacao.py` e `analisar_dimensoes_m1_m2.py`) sobre as bases inteiras.

### Eixo II — Modelagem de IA, Cura em Mistura (`v3`) e Rigor Estatístico

7. **P07 — *"Não há circularidade no `v3`, já que vocês mesmos definiram a regra de cura em mistura que o M2 aprendeu?"***
   - **Resposta:** Declaramos exatamente esse limite no resumo, na seção 9 do `MODEL_CARD.md` e no parecer simulado da ANPD! O `v3` não afirma validar o `M2` para produção; ele resolve uma pergunta científica fundamental deixada pelo `v2`: *"Se a dívida ativa de Palmas seguir um processo de cura em mistura compatível com os `4,06%` reais do SICONFI, com a prescrição de 5 anos e com a vacância real do Censo 2022, o pipeline consegue capturar sinal e qual é o impacto disso na fila?"*. Registramos os pesos iguais (`0,5` DP) **antes** do treino (`configs/recuperacao_v3.yaml`, `ADR-ML-15`), medimos a ablação (`0,633` → `0,605` sem desocupação) e descobrimos um efeito colateral crucial de equidade (`38,4×` mais `Q5` no topo) que ficava invisível quando o `M2` valia `0,507`.

8. **P08 — *"Por que no `v3` o M2 quase não dá peso para `idade_divida_dias` (`-0,011`), se na cura em mistura dívidas mais velhas pagam menos?"***
   - **Resposta:** Porque nossa auditoria de variáveis (`MODEL_CARD.md`, seção 2.3) revelou um efeito real do recorte temporal de treino: nas fotografias de treino (`29/06/2022` e `30/06/2023`), os créditos inscritos só tinham entre **`476` e `842` dias** de idade, faixa curta demais para separar os curados dos não pagadores, enquanto no teste (`31/07/2025`) a idade chega a **`1.604` dias** (`69,3%` fora da faixa do treino). Já na carteira de 5 anos da coordenação (`Anexo C`), `tempo_inadimplencia_dias` domina a recuperação (`AUC = 0,660` sozinha). Mostrar isso prova que inspecionamos os coeficientes do modelo por dentro, e não só o `ROC-AUC`.

9. **P09 — *"Por que escolher Regressão Logística no M1 se vocês testaram Random Forest, XGBoost e até um Banco Vetorial de 13 dimensões?"***
   - **Resposta:** Pela regra pré-registrada de **um erro-padrão** (HASTIE; TIBSHIRANI; FRIEDMAN, 2009) aliada à equidade e à explicabilidade exata: no protocolo principal, o *XGBoost* ficou `-0,0032` abaixo da Logística em *Average Precision* na validação (`comparacao_xgboost.csv`) e o *Random Forest* empatou (`AP = 0,599` vs. `0,602`). Já a Base Vetorial (`E5_base_vetorial.md`) subiu a AP para `0,641`, mas só o fez injetando agregados socioeconômicos do setor censitário que elevaram os falsos positivos nos bairros mais pobres (`ADR-ML-10`). A Regressão Logística entrega o mesmo poder de ordenação sem atributos territoriais proibidos e permite **SHAP linear exato** (`erro 1,11e-15`).

10. **P10 — *"Por que o limiar do M1 mudou de `0,305` no `v2` para `0,299` no `v3` se o desfecho de inadimplência no vencimento é o mesmo?"***
    - **Resposta:** Explicamos esse fenômeno na seção 8 do `MODEL_CARD.md`: das cinco entradas do `M1`, apenas `debitos_abertos_t0` depende de quais dívidas inscritas foram pagas antes de $t_0$. Ao trocar a regra de recuperação para cura em mistura no `v3`, o peso quase nulo dessa coluna mudou ligeiramente (`-0,0007` de log-chance), e como a curva de `F1` na validação é quase plana perto do máximo (`0,6151` em `0,299` contra `0,6150` em `0,305`), o máximo deslocou-se `0,006` para baixo, marcando `1.258` créditos a mais no teste. Por honestidade metodológica, não forçamos o limiar antigo nem misturamos as tabelas do `v2` com as do `v3`.

### Eixo III — Ética Digital, *Fairness*, LGPD Art. 20 e Governança

11. **P11 — *"Se a renda e o setor estão na lista `PROIBIDAS`, como a renda ainda afeta tanto o M1 (`45,4%` de FP no `Q1` vs. `10,9%` no `Q5`)?"***
    - **Resposta:** Medimos as três origens no RIA (seção 2): (1) o gradiente socioeconômico do próprio gerador da Sprint 3; (2) a diferença real de prevalência (`52,8%` em `Q1` vs. `16,1%` em `Q5`), que pelo teorema da impossibilidade (CHOULDECHOVA, 2017, DOI `10.1089/big.2016.0047`; KLEINBERG et al., 2017, DOI `10.4230/LIPIcs.ITCS.2017.43`) impede igualar simultaneamente calibração e taxas de erro; e (3) **codificação redundante (*proxy*)**: medimos que a variável permitida `valor_relativo_anterior` separa sozinha os créditos do `Q1` dos do `Q5` com **`AUC = 0,969`** (BAROCAS; SELBST, 2016, DOI `10.15779/Z38BG31`). Por isso recomendamos reavaliar a permanência dessa variável antes de qualquer uso real.

12. **P12 — *"Vocês testaram mitigações técnicas de fairness no código ou ficaram só no discurso?"***
    - **Resposta:** Implementamos e medimos duas mitigações clássicas em `pipeline/governanca/mitigacao.py` (`mitigacao.json`), com critério de aceitação pré-registrado antes de ver os dados: (1) **reponderação de Kamiran & Calders (2012)** no treino, que falhou porque não reduziu suficientemente a diferença de falsos positivos; e (2) **limiares específicos por quintil (Hardt et al., 2016)** no pós-processamento, que reduziram a disparidade de FP, mas violaram o teto máximo permitido de perda de recall global, além de implicarem tratamento tributário díspar pela renda média do setor. Documentamos a reprovação técnica em `ADR-ML-12` e deslocamos a proteção para regras vinculantes de uso.

13. **P13 — *"Qual é o perigo ético da fila de cobrança concentrar `38,4×` mais devedores do `Q5` no topo no pacote `v3`?"***
    - **Resposta:** À primeira vista parece "proteger os mais pobres", mas na gestão tributária pública cria dois riscos sérios apontados no RIA (seção 2.4) e no parecer simulado da ANPD: primeiro, sob a **Lei de Responsabilidade Fiscal (art. 11)** e o **art. 174 do CTN**, se a Sefin abordar apenas os bairros mais ricos, os créditos inscritos nos demais setores **prescrevem em 5 anos sem nenhum contato amigável ou oferta de parcelamento**, configurando renúncia indireta ou tratamento territorial desigual; segundo, o `M2` ainda reflete premissas simuladas. Daí a recomendação obrigatória de **cobertura mínima garantida em todos os setores**.

14. **P14 — *"A LGPD obriga revisão por pessoa humana no Art. 20? E como funciona a carta de explicação de vocês?"***
    - **Resposta:** Precisão jurídica registrada no RIA (seção 3.1): o § 3º do art. 20 da LGPD, que exigia revisão por pessoa natural, foi **vetado na Lei nº 13.853/2019** (diferentemente do art. 22 do GDPR europeu), mas o *caput* e o § 1º exigem direito à revisão e informações claras sobre os critérios. Mesmo sem imposição literal de pessoa natural na lei, adotamos **revisão humana por servidor distinto** como regra de governança administrativa, acompanhada de carta gerada automaticamente por **SHAP linear exato (`erro 1,11e-15`)** nos moldes contrastivos, seletivos e sociais de Miller (2019, DOI `10.1016/j.artint.2018.07.007`).

15. **P15 — *"Qual foi o achado sobre acionabilidade contrafactual na carta do Art. 20?"***
    - **Resposta:** Ao testar a explicação contrafactual (WACHTER; MITTELSTADT; RUSSELL, 2017, DOI `10.2139/ssrn.3063289`) em `pipeline/governanca/explicacao.py`, provamos que a única variável que o contribuinte poderia alterar no curto prazo (`debitos_abertos_t0`) tem peso ínfimo e sinal negativo no `v3` (`-0,001` por DP): quitar um débito em aberto hoje **não reduz** o score, porque o modelo decide pelo histórico passado consumado. Esconder isso enganaria o cidadão; declará-lo orienta a revisão para **correção de erros de registro (LGPD, art. 18, III)** e proíbe penalidades automáticas perpétuas pelo passado.

### Eixo IV — Privacidade de Repositório, Licenciamento, Acessibilidade e Uso de IA

16. **P16 — *"Há dados pessoais reais, modelos sem verificação de hash ou artefatos sem licença no repositório?"***
    - **Resposta:** Não. (1) Na raiz do repositório, removemos `dados/servidores.csv` nominal (`A04`) e arquivos `0-byte` (`A12`); (2) no protótipo isolado `leitor_identidades`, `Workflow` minimiza por padrão o `BLOB` bruto em SQLite (`preservar_blob_original=False`) e bloqueia entradas sem marcador sintético quando em modo acadêmico estrito (`Gate A14`); (3) `verificar_sprint5.py` (`privacidade`) varre caminhos locais, e-mails e CPFs em todos os documentos e JSONs (`0` achados); (4) todo `.joblib` só carrega via `artefatos.conferir()` validando SHA-256 e versão do `scikit-learn` (`A08`); e (5) `LICENSE` (`MIT`) e `NOTICE.md` (`A15`) demarcam a titularidade de código, fontes `Raleway` (`SIL OFL 1.1`) e bases públicas.

17. **P17 — *"Como a acessibilidade foi verificada nas interfaces?"***
    - **Resposta:** A suíte `tests/ml/test_painel_qt.py` roda em modo *offscreen* conferindo matematicamente o contraste **WCAG 2.2** de todos os pares de cores do tema `app/qt/tema.py`, nome acessível e ordem de tabulação de cada controle interativo e hachura de supressão para setores com `< 10` imóveis; complementarmente, `test_remediacao_s3_a07_a10_v01.py` valida os rótulos programáticos `<label for>` e `aria-label` do painel HTML interativo da Sprint 3 (`A10`).

18. **P18 — *"Qual foi o papel de agentes de IA e como garantiram que nenhum número ou referência fosse alucinado?"***
    - **Resposta:** Declaramos com transparência no `README.md` da Sprint 5 e nos Diários de Bordo o uso governado de agentes de programação sob um **ciclo de seis controles** inspirado em governança de agentes (planejamento humano prévio, execução em ambiente simulado sem envio automático ao GitHub, verificação automatizada bloqueante, revisão estilo ANPD, trilha de commits e contenção *fail-safe*). Nenhum número de `MODEL_CARD.md` ou `RIA.md` é digitado à mão: `gerar_documentos_sprint5.py` preenche cada `{{marca}}` diretamente dos JSONs/CSVs medidos, testa mais de `30` premissas lógicas antes de publicar e `verificar_referencias.py` conferiu `61/61` DOIs nas APIs oficiais do Crossref e DataCite.

---

## 7. Comando Único de Ensaio Geral Pré-Banca (Offline, `< 10 s`)

Na raiz do repositório `Projeto-integrador-eixo-2`:

```powershell
python scripts/ensaio_defesa_ponta_a_ponta.py
```

O script percorre as **5 entregas oficiais**, valida os gates `A01–A15`, inspeciona o lote ativo `v3` (`20261124T124459-a74fce` — `53.078` devedores cobráveis e `0` protegidos expostos) e grava o certificado atualizado em [`RELATORIO_PRONTIDAO_BANCA.json`](RELATORIO_PRONTIDAO_BANCA.json).
