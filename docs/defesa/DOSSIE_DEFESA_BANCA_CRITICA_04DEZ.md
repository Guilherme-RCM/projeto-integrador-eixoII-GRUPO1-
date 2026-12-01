# Dossiê de Defesa Pública contra Banca Crítica Especializada — Fase Final (03 e 04/12/2026)

**Universidade Federal do Tocantins (UFT) — Bacharelado Interdisciplinar em Inteligência Artificial (BIINAR) — Eixo II (2026/2)**  
**Projeto:** Sistema de Inteligência Tributária — Priorização da Cobrança da Dívida Ativa de Palmas-TO (Opção D)  
**Coordenação:** Prof. Dr. David Nadler Prata e Colegiado Docente do Eixo II  
**Equipe Oficial (Grupo 1 — 4 Integrantes):**
- **Samuel Jacó (`@samueljaco591`)** — Bloco 1 (`00:00–04:00`): Problema Fiscal de Palmas, Estruturas de Dados, MySQL 8.4 em 3FN e Pipeline ETL Ético
- **José Guilherme (`@josegui04monici-arch`)** — Bloco 2 (`04:00–08:00`): Corte Anti-Vazamento em $t_0$, Seleção Estatística de M1 e Diagnóstico Científico de M2
- **Kaio Douglas Santos (`@kaiodouglassantos`)** — Bloco 3 (`08:00–12:00`): Demonstração ao Vivo do MVP (Qt + Contingência Streamlit), Prova *Antes → Depois* do Gate `A01` e Acessibilidade WCAG 2.2
- **Guilherme Rocha (`@Guilherme-RCM`)** — Bloco 4 (`12:00–16:00`): Governança Algorítmica, *Fairness* e Identidade de Chouldechova, SHAP/LGPD Art. 20, Transição Sefin (CTN Art. 198) e Régua da Banca

---

## 1. Alinhamento Estratégico com a Rubrica Oficial (`PI_FaseFinal_Defesa04dez2026.pdf`)

A Fase Final responde por **30% da nota semestral do Eixo II**, distribuída igualmente em **quatro dimensões de 25%**. O quadro abaixo vincula cada critério avaliativo às provas materiais auditáveis neste repositório:

| Critério da Rubrica (25% cada) | O que a Banca Crítica Inspeciona | Evidência Executável e Documental Blindada |
|---|---|---|
| **1. Engenharia de Dados e Software (25%)** | Modelagem relacional, estruturas com complexidade fundamentada, pipeline reprodutível, coleta ética, testes e CI. | `43` tabelas MySQL 8.4 em 3FN + migração `V002__tabelas_retorno_ml.sql` (`A06`), leitura atômica SHA-256 (`A13`), coleta RFC 9309 sem I/O em *import* (`A07`), pisos `V01`, `13` contratos `import-linter`, `400+` testes automatizados e CI ativa na raiz (`.github/workflows/qualidade.yml`, `A05`). |
| **2. Qualidade do Modelo de IA (25%)** | Ausência de vazamento temporal, validação cronológica, comparação honesta com *baselines* e integridade de artefatos. | Corte estrito em $t_0$ + lista `PROIBIDAS` + teste sentinela; Regressão Logística em M1 (`ROC-AUC = 0,741`, `AP = 0,606`, regra de 1 erro-padrão); diagnóstico transparente de M2 (`ROC-AUC = 0,508`, bloqueado para ranqueamento individual); verificação SHA-256 pré-`joblib.load` (`A08`). |
| **3. Rigor Ético e Governança (25%)** | LGPD, sigilo fiscal, proteção do IPTU Social provada em código, análise de *fairness*, SHAP (Art. 20) e minimização. | **Gate Crítico `A01` encerrado:** lote ativo `20261201T083000-a01f5e` com **`0` imóveis e `0` créditos protegidos expostos** (`37.863` devedores elegíveis; `categoria_sensivel_lida = False`); remoção de `servidores.csv` nominal (`A04`); canal presencial de 15 dias demarcado como `PROPOSTO_PARA_HOMOLOGACAO_MUNICIPAL` (`A03`); IC 95% de Wilson + Chouldechova + SHAP exato (`A09`). |
| **4. Apresentação e Defesa Oral (25%)** | Domínio conceitual equilibrado dos 4 integrantes, tempo entre **15 e 20 minutos**, MVP ao vivo com Plano B e postura científica na sabatina. | Roteiro cronometrado de **16 minutos** (`4 × 4 min`), MVP autossuficiente em `sprint 5/E4/mvp/` (`A02`), protocolo de troca `< 10s` para contingência e script unificado `scripts/ensaio_defesa_ponta_a_ponta.py`. |

---

## 2. Roteiro Cronometrado da Defesa Oral (16 Minutos — Janela Oficial 15–20 min)

### Bloco 1 (`00:00 – 04:00`) — Samuel Jacó (`@samueljaco591`)
**Tema:** *Problema Fiscal Real de Palmas, Arquitetura Relacional e Pipeline ETL Ético*

- **`00:00 – 01:15` | Relevância Pública e Reconciliação Macrofiscal (Slides 1–2):**
  - Contextualizar a Opção D perante a autonomia fiscal de Palmas (ODS 17.1 local entre **24,4% e 29,1%**) e o prazo prescricional quinquenal do **art. 174 do CTN**.
  - Distinguir com precisão contábil o **estoque inscrito em Dívida Ativa no SICONFI** (`R$ 1,06 bilhão` no início de 2024 → `R$ 919,6 milhões` no início de 2025 → salto contábil para `R$ 1,88 bilhão` no encerramento de 2025, tratado com nota técnica de cautela) da **taxa histórica mediana de recuperação anual (`4,06%`)**.
- **`01:15 – 02:35` | Estruturas de Dados Fundamentadas e MySQL 8.4 em 3FN (Slide 3):**
  - Apresentar o trio algorítmico da `sprint 2`: Tabela Hash com capacidade prima ($\mathcal{O}(1)$ médio), Max-Heap de ações de cobrança com remoção preguiçosa ($\mathcal{O}(\log n)$) e Grafo bipartido contribuinte–imóvel–processo ($\mathcal{O}(V+E)$).
  - Mostrar a arquitetura relacional em **3FN (`43` tabelas)**, a migração não destrutiva `V002__tabelas_retorno_ml.sql`, o bloqueio em *runtime* contra `DROP`/`TRUNCATE` fora de bancos `*_teste` (`sql_runner.py`, `A06`) e a leitura atômica em memória com SHA-256 (`carregar_receita.py`, `A13`).
- **`02:35 – 04:00` | Coleta Ética RFC 9309, Camadas ETL e Higiene de Privacidade (Slide 4):**
  - Explicar o pipeline `bruto → limpo → pronto` da `sprint 3`: obediência a `robots.txt` (RFC 9309), atraso `>= 1 s`, TLS `>= 1.2`, aritmética em centavos inteiros deflacionados pelo IPCA (SGS 433) e `33` validações com pisos mínimos (`6` regiões, `284` quadras, `320` meses de IPCA).
  - Destacar a ética de dados desde a raiz: zero dados fiscais individuais reais coletados (CTN, art. 198) e higienização do acervo externo com exclusão definitiva de `servidores.csv` nominal (`A04`).
  - *Deixa de transição:* *"Com a base pública íntegra e a camada individual estritamente sintética selada por SHA-256, passo a palavra ao José Guilherme para apresentar o protocolo anti-vazamento e a modelagem preditiva."*

### Bloco 2 (`04:00 – 08:00`) — José Guilherme (`@josegui04monici-arch`)
**Tema:** *Prevenção de Vazamento Temporal ($t_0$), Seleção de M1 e Honestidade Científica em M2*

- **`04:00 – 05:20` | Barreira Tripla contra *Data Leakage* em $t_0$ (Slide 5):**
  - Demonstrar por que prever inadimplência tributária falha quando se misturam eventos futuros: na `sprint 4`, toda *feature* de **M1** é reconstruída estritamente até $t_0 = \text{1º de janeiro}$ do exercício; a lista `PROIBIDAS` bloqueia o valor lançado corrente (calibrado pela arrecadação anual simulada) e atributos censitários diretos (`renda_media`, `cd_setor`, `regiao`); e um **teste sentinela automatizado** altera pagamentos futuros provando invariância matemática da matriz $X_{t_0}$ (KAUFMAN et al., 2012).
- **`05:20 – 06:45` | Validação Temporal e Escolha Parcimoniosa do M1 (Slide 6):**
  - Partição cronológica sem embaralhamento: treino `2021–2023`, validação `2024` (limiar `0,306856`), teste congelado `2025` ($n = 111.252$).
  - Pela regra de **um erro-padrão** (HASTIE; TIBSHIRANI; FRIEDMAN, 2009), a **Regressão Logística (`C = 10`)** alcançou `ROC-AUC = 0,741`, `Average Precision = 0,606` e `Brier = 0,1909`, superando *baselines* e entregando decomposição linear exata em *log-odds*, enquanto modelos mais complexos (incluindo o experimento `vetorial-v1`) não justificaram o custo adicional de complexidade e disparidade em `Q1`.
- **`06:45 – 08:00` | Diagnóstico Transparente do M2 e Integridade de Artefatos (Slide 7):**
  - Expor sem retoques o resultado científico do **M2 (Recuperabilidade em 365 dias)**: `ROC-AUC = 0,508` e `Brier = 0,104446` contra `0,104451` do preditor constante (`99,3%` rotulados como positivos).
  - Explicar a causa estrutural: o gerador da Sprint 3 aplicou probabilidade uniforme de recuperação (~12%) após a inscrição, ao passo que no mundo real (SICONFI `4,06%`) coexistem créditos curáveis e créditos estruturalmente irrecuperáveis (*mixture cure*). Em vez de mascarar o número, bloqueamos o M2 para ranqueamento individual e verificamos os digests SHA-256 antes de qualquer `joblib.load` (`A08`).
  - *Deixa de transição:* *"Para mostrar ao vivo como essas travas operam nas interfaces gráficas e no lote publicado, passo a palavra ao Kaio Douglas."*

### Bloco 3 (`08:00 – 12:00`) — Kaio Douglas Santos (`@kaiodouglassantos`)
**Tema:** *Demonstração ao Vivo do MVP Governado, Fechamento do Gate `A01` e Acessibilidade*

- **`08:00 – 09:30` | Abertura ao Vivo do Painel Qt (`gov.br DS`) e Prova *Antes → Depois* do Gate `A01` (Slide 8 + Tela Viva):**
  - Mostrar o painel Desktop Qt (`python -m app.qt` em `sprint 5/E4/mvp/`, com Streamlit já aberto em aba local como Plano B) carregando autonomamente o **lote governado ativo `20261201T083000-a01f5e`** (`A02`).
  - Apresentar com transparência o fechamento do **Achado Crítico `A01`**: no lote bruto da Sprint 4 (`20261108T042152-6f13fb`, `52.510` devedores / `78.122` créditos), `14.647` devedores e `21.664` créditos pertenciam ao cadastro sintético do IPTU Social. Com o publicador governado (`publicar_lote_governado_e4.py`) e a trava em *runtime* `_conferir_governanca_lote()`, a carteira ativa exibe exatamente **`37.863` devedores elegíveis**, **`56.458` créditos elegíveis**, **`R$ 43.522.220,57`** de principal em aberto e **`0` imóveis protegidos** na tela e no CSV exportado!
- **`09:30 – 10:50` | Navegação pelo Ranking, Mapa Territorial (`k < 10`) e Faixas Honestamente Vazias do M2 (Tela Viva):**
  - Percorrer **Tela 1 (Resumo)** mostrando `37.863` na faixa Baixa e **`0` explícito nas faixas Média e Alta** (M2 individual bloqueado, projeção agregada pela taxa constante de `11,55%` = `R$ 5.027.701,82`).
  - Percorrer **Tela 2 (Ranking)** inspecionando os créditos de um imóvel elegível e **Tela 3 (Mapa Coroplético)** destacando os `635` setores com hachura automática de supressão onde há **menos de `10` imóveis** (prevenção de singularização territorial).
- **`10:50 – 12:00` | Acessibilidade WCAG 2.2 AA e Prova Executável no Terminal (Slide 9 + Terminal):**
  - Destacar os `28` pares de contraste verificados no tema Qt (`>= 4,5:1` texto; `>= 3,0:1` gráfico), navegação integral por teclado e correção semântica WCAG 2.2 AA nos seletores do painel HTML da Sprint 3 (`A10`).
  - Exibir no terminal a saída instantânea de `python scripts/ensaio_defesa_ponta_a_ponta.py` confirmando `15/15` controles `[OK]`.
  - *Deixa de transição:* *"Comprovada na prática a interseção zero no MVP, passo ao Guilherme Rocha para o fechamento ético, jurídico e a resposta à Régua da Banca."*

### Bloco 4 (`12:00 – 16:00`) — Guilherme Rocha (`@Guilherme-RCM`)
**Tema:** *Governança Pública, Fairness (Chouldechova), SHAP/LGPD Art. 20 e Régua da Banca*

- **`12:00 – 13:20` | Assimetria Estatal, *Fairness* por Subgrupo e Identidade de Chouldechova (Slides 10–11):**
  - Enquadrar o sistema sob a compulsoriedade tributária: o cidadão não pode "trocar de prefeitura".
  - Expor a auditoria de equidade do M1 com **IC 95% de Wilson** (`auditoria_fairness_e4.py`): em `Q1` (menor renda, prevalência `52,93%`), o FPR atinge **`42,86%`** contra **`10,69%`** em `Q5` (maior renda, prevalência `16,14%` — razão `4,01×`, Regra dos 4/5 = `0,253`).
  - Demonstrar pela **identidade exata de Chouldechova (2017)** (`erro máx. = 2,22e-16`) que, sob taxas-base desiguais, nenhum classificador imperfeito equaliza simultaneamente `PPV`, `TPR` e `FPR`; por isso rejeitamos limiares díspares arbitrários por renda do bairro e deslocamos a mitigação para **travas sociotécnicas vinculantes** (uso exclusivamente preventivo/educativo do M1, dupla trava determinística do IPTU Social sem ler atributo sensível de saúde/deficiência — `categoria_sensivel_lida = False`, LGPD art. 5º, II — e marcação de `SEM_QUADRA` para saneamento cadastral).
- **`13:20 – 14:35` | Explicabilidade SHAP, Art. 20 da LGPD e Honestidade Institucional (`A03`) (Slide 12):**
  - Apresentar a decomposição `LinearExplainer` SHAP (`inadimplente_exercicio_anterior = 0,6305`, caso local `-0,918 → +1,035` *log-odds* ≈ `73,8%` versionado em `shap_local_m1_v1.json`, `A09`) e apontar seu limite crítico: como os fatores predominantes são históricos (falta de acionabilidade contrafactual imediata), o foco jurídico recai sobre **retificação cadastral gratuita (LGPD, art. 18, III)**, supervisão humana obrigatória e protocolo de atendimento presencial gratuito em até 15 dias claramente demarcado como **`PROPOSTO_PARA_HOMOLOGACAO_MUNICIPAL`** (`A03`).
- **`14:35 – 16:00` | Pedido Formal à Sefin (CTN Art. 198) e Resposta em Dois Níveis à Régua da Banca (Slides 13–14):**
  - Apresentar a minuta formal em `Pedido_Sefin/PEDIDO_DADOS_SEFIN.md` (convênio sob art. 198 do CTN e arts. 23, 38 e 41 da LGPD, priorizando histórico de parcelamento/rompimento e cadastro oficial da LC Palmas nº 285/2013, art. 20, II).
  - Encerrar respondendo frontalmente à pergunta do edital — ***"Este sistema poderia ser entregue à Sefin amanhã?"*** — com a síntese de dois níveis abaixo.

---

## 3. A Régua da Banca: Resposta Oficial em Dois Níveis (ML-TRL & NIST AI RMF 1.0)

> **"Este sistema poderia ser entregue à Sefin amanhã?"**
>
> **Nível 1 — Como plataforma auditável para homologação técnica assistida *in loco* na Sefin amanhã: SIM.**  
> Toda a engenharia de dados e governança já está construída, encapsulada e verificada por mais de `400` testes automatizados e `15` controles bloqueantes: coleta ética compatível com RFC 9309, esquema MySQL 8.4 em 3FN com proteção contra comandos destrutivos (`A06`), barreira matemática contra vazamento temporal em $t_0$, verificação de integridade SHA-256 antes da carga de modelos (`A08`), dupla trava *fail-closed* do IPTU Social acoplada ao lote ativo com **interseção zero comprovada (`0` protegidos expostos, `A01`)**, painéis Qt/Streamlit acessíveis (WCAG 2.2) e minuta técnico-jurídica pronta para tramitação (`Pedido_Sefin/PEDIDO_DADOS_SEFIN.md`).
>
> **Nível 2 — Para disparo operacional autônomo sobre contribuintes reais amanhã, sem etapa de homologação: NÃO DEVE — e o próprio software foi programado para impedi-lo.**  
> Cinco condições institucionais indelegáveis do Município precisam preceder qualquer efeito administrativo real:
> 1. **Base legal, RIPD e DPO (LGPD, arts. 23, 38 e 41):** aprovação do Relatório de Impacto à Proteção de Dados Pessoais e designação formal do Encarregado fazendário;
> 2. **Substituição da base sintética sob sigilo fiscal (CTN, art. 198):** reestimação prospectiva de M1 e reformulação de M2 (incluindo eventos de parcelamento/rompimento e modelagem de cura) sobre lançamentos reais pseudonimizados na origem;
> 3. **Conexão ao cadastro real do IPTU Social (LC Municipal nº 285/2013, art. 20, II):** acoplamento da dupla trava à visão oficial vigente de isentos (idosos, aposentados, pensionistas e PcD de baixa renda);
> 4. **Manutenção do veto individual ao M2 atual (`ROC-AUC = 0,508`):** uso exclusivo de regras contábeis determinísticas (saldo e prescrição quinquenal do art. 174 do CTN) enquanto novo modelo não superar o *baseline* com folga estatística;
> 5. **Homologação administrativa do balcão presencial gratuito de 15 dias (`A03`) e supervisão humana qualificada:** garantindo que nenhum cidadão dependa exclusivamente de meios digitais para retificar dados ou contestar sinalizações preventivas.

---

## 4. Blueprint Slide-a-Slide da Apresentação (14 Slides — 16 Minutos)

| Slide | Tempo | Orador | Título do Slide | Elementos Visuais e Números-Chave Obrigatórios |
|---:|---:|---|---|---|
| **01** | `00:30` | Samuel | **Inteligência Tributária Governada — Palmas/TO (Opção D)** | Identificação Grupo 1 (4 integrantes), UFT/BIINAR, declaração destacada `DADOS INDIVIDUAIS 100% SINTÉTICOS (CTN 198 / LGPD)`. |
| **02** | `00:45` | Samuel | **O Problema Real: Estoque Inscrito vs. Recuperação Efetiva** | SICONFI (`R$ 1,06 bi` → `R$ 919,6 mi` → nota de cautela `R$ 1,88 bi` fim/2025), recuperação mediana **`4,06%/ano`**, autonomia ODS 17.1 (`24,4%–29,1%`), prescrição de 5 anos (CTN art. 174). |
| **03** | `01:20` | Samuel | **Fundação de Engenharia: Estruturas $\mathcal{O}(1)/\mathcal{O}(\log n)$ e MySQL 3FN** | Diagrama `Hash primo + Max-Heap lazy + Grafo` + `43` tabelas MySQL 8.4 + `V002__tabelas_retorno_ml.sql` + trava `A06` e leitura atômica `A13` (`202 passed`). |
| **04** | `01:25` | Samuel | **Pipeline ETL Ético (`bruto → limpo → pronto`) e Higiene LGPD** | `7` fontes públicas, `robots.txt` (RFC 9309), atraso `>= 1s`, centavos inteiros + IPCA, pisos `V01`, remoção de `servidores.csv` (`A04`) (`134 passed`). |
| **05** | `01:20` | José | **Rigor Anti-Vazamento Temporal em $t_0$** | Linha do tempo `2021–2023` (treino) → `2024` (validação) → `2025` (teste congelado); lista `PROIBIDAS` + teste sentinela provando invariância a pagamentos futuros. |
| **06** | `01:25` | José | **Desempenho do M1 (`sprint4-v1`) e Regra de 1 Erro-Padrão** | `ROC-AUC = 0,741`, `AP = 0,606`, `Brier = 0,1909`, limiar `0,306856` (`+1.150` VP vs. `+1.967` FP sobre `0,50`); verificação SHA-256 pré-`joblib.load` (`A08`). |
| **07** | `01:15` | José | **Transparência Científica no M2 (`ROC-AUC = 0,508`)** | Comparação `Brier 0,104446` vs. constante `0,104451`; explicação do gerador uniforme (~12%) vs. *mixture cure* real; **bloqueio formal de uso individual**. |
| **08** | `01:30` | Kaio | **Gate Crítico `A01`: Antes vs. Depois no Lote Governado Ativo** | Tabela `20261108T042152-6f13fb` (`52.510` / `14.647` protegidos expostos) → **`20261201T083000-a01f5e`** (**`37.863` elegíveis / `56.458` créditos / `R$ 43,52 mi` / `0` protegidos expostos**). |
| **09** | `02:30` | Kaio | **Demonstração ao Vivo: Painel Qt (`gov.br DS` / WCAG 2.2)** | Transição para janela viva `app.qt` (Resumo com `0` nas faixas Média/Alta, Ranking auditável, Mapa `635` setores com supressão `< 10` imóveis, `15/15` controles no terminal). |
| **10** | `00:50` | Guilherme | **Assimetria Estatal e os 4 Pilares de Governança Pública** | Monopólio estatal fiscal vs. Valor Público; arquitetura *on-premise* aberta, falha fechada (`GovernancaBloqueioError`) e minimização (`categoria_sensivel_lida = False`). |
| **11** | `01:10` | Guilherme | **Auditoria de *Fairness* (IC 95% Wilson) e Teorema de Chouldechova** | Gráfico `fairness_quintis_m1.png`: FPR `42,86%` (`Q1`) vs. `10,69%` (`Q5`) (`4,01×`), Regra 4/5 = `0,253`, identidade exata (`erro 2,22e-16`) → proibição de uso punitivo. |
| **12** | `01:05` | Guilherme | **Explicabilidade SHAP (Art. 20 LGPD) e Protocolo de 15 Dias (`A03`)** | Gráfico `shap_waterfall_m1.png` (`-0,918 → +1,035`, `p = 73,8%`), falta de acionabilidade retroativa → foco em retificação (art. 18) e canal presencial `PROPOSTO_PARA_HOMOLOGACAO_MUNICIPAL`. |
| **13** | `00:35` | Guilherme | **Roteiro de Homologação Institucional na Sefin Palmas** | Síntese de `Pedido_Sefin/PEDIDO_DADOS_SEFIN.md`: sigilo fiscal (CTN art. 198), pseudonimização HMAC-SHA-256 na Sefin, cadastro oficial LC 285/2013 e variáveis de parcelamento. |
| **14** | `00:40` | Guilherme | **Síntese Final — A Régua da Banca: Entregar à Sefin Amanhã?** | Quadro lado a lado: **SIM para homologação técnica assistida *in loco*** (`400+` testes, `15/15` gates) vs. **NÃO para disparo autônomo sem os 5 atos estatais indelegáveis**. |

---

## 5. Protocolo de Contingência Operacional — Plano B (`< 10 Segundos` de Troca)

Antes do início da apresentação (nos 5 minutos de preparação de bancada), Kaio Douglas deixa abertas e testadas **três camadas locais independentes de rede externa**:

1. **Camada Primária (Desktop Nativo):** `cd "sprint 5/E4/mvp" && python -m app.qt` já aberto na Tela 1 (Resumo do lote `20261201T083000-a01f5e`).
2. **Plano B.1 — Troca Imediata (`Alt+Tab`, `< 3 segundos`):** Servidor local Streamlit já iniciado (`cd "sprint 5/E4/mvp" && streamlit run app/painel_sprint4.py --server.headless true`) aberto em aba do navegador apontando para `http://localhost:8501`, lendo exatamente o mesmo `ativo.json` e `manifesto.json` (`37.863` elegíveis).
3. **Plano B.2 — Contingência Total contra Falha Gráfica (`< 10 segundos`):** Caso o projetor/driver de vídeo apresente incompatibilidade com janelas interativas, exibir diretamente a galeria local de alta resolução em [`sprint 5/E4/docs/figuras/mvp/`](../../sprint%205/E4/docs/figuras/mvp/) combinada com a execução em texto puro de `python scripts/ensaio_defesa_ponta_a_ponta.py` e leitura de [`RELATORIO_PRONTIDAO_BANCA.json`](RELATORIO_PRONTIDAO_BANCA.json).

---

## 6. Caderno de Sabatina Crítica: 18 Perguntas Difíceis e Respostas Fundamentadas

### Eixo I — Dados, Engenharia de Software e Banco Relacional

1. **P01 — *"Se os dados individuais são sintéticos, qual é a validade prática do sistema para Palmas?"***
   - **Resposta:** A malha territorial (`733` setores do Censo IBGE 2022 e `284` quadras do GeoPalmas) e toda a série macrofiscal (`176.993` linhas NUCLEOGOV, API municipal, SICONFI e IPCA/BCB) são **100% reais e auditadas**. Os registros individuais de imóveis e créditos foram simulados por imperativo legal inegociável de **sigilo fiscal (CTN, art. 198)** e **LGPD (art. 23)**. O valor entregue à Sefin é uma **arquitetura ponta a ponta à prova de vazamento e com travas éticas testadas**, pronta para receber a base real sob convênio formal (`Pedido_Sefin/PEDIDO_DADOS_SEFIN.md`) sem reescrever o pipeline (MORRIS; WHITE; CROWTHER, 2019, DOI `10.1002/sim.8086`).

2. **P02 — *"Na auditoria anterior havia imóveis do IPTU Social dentro do lote publicado. Como vocês resolveram isso?"***
   - **Resposta:** Com total transparência de engenharia: na versão preliminar da Sprint 4 (`20261108T042152-6f13fb`), as travas do E3 (`excluir_protegidos` e `validar_lista_cobranca`) rodavam nos testes mas ainda não haviam filtrado os CSVs físicos do lote do MVP, deixando `14.647` devedores protegidos visíveis (**Achado Crítico `A01`**). Criamos o publicador atômico `sprint 5/E4/codigo/publicar_lote_governado_e4.py`, geramos o lote governado `20261201T083000-a01f5e` (`37.863` devedores e `56.458` créditos elegíveis), removemos o lote desprotegido e adicionamos `_conferir_governanca_lote()` em `painel.py`, de modo que o próprio software recusa abrir qualquer lote cuja interseção com `protegidos_iptu_social.csv` não seja **exatamente zero** (`C13`).

3. **P03 — *"Por que os painéis consomem arquivos `.csv.gz` com `manifesto.json` em vez de consultar o MySQL 8.4 diretamente?"***
   - **Resposta:** Por separação arquitetural clássica entre **OLTP** e **OLAP/Auditoria Reprodutível** (`sprint 2/COMO_O_SISTEMA_FUNCIONA.md`, Etapa 9). O MySQL 8.4 (`43` tabelas em 3FN + `V002__tabelas_retorno_ml.sql`) garante integridade transacional, chaves estrangeiras e *constraints* (ex.: no máximo uma negociação ativa por crédito). Já o lote analítico imutável selado por SHA-256 garante que uma decisão administrativa ou auditoria judicial futura (LGPD, art. 20) reproduza *bit-for-bit* a fotografia exata daquele dia, sem sofrer mutação concorrente de `UPDATE`s transacionais nem expor o banco de produção a sobrecarga analítica.

4. **P04 — *"O executor SQL de vocês podia apagar tabelas em produção? Como isso está protegido hoje?"***
   - **Resposta:** Corrigimos esse flanco no **Achado `A06`**. Em `sprint 2/etl/sql_runner.py`, implementamos `validar_seguranca_destrutiva()`, que inspeciona os comandos SQL e **bloqueia em *runtime* (`ErroSegurancaSQL`) qualquer `DROP` ou `TRUNCATE`** a menos que o nome do banco termine explicitamente em sufixo efêmero (`_teste`, `_test`, `_lab`, `_ci`) **e** a flag `permitir_reset_destrutivo=True` seja declarada. Além disso, o `GRANT` documentado nas Sprints 2 e 4 retira `DROP` do usuário `pi2_app` no banco persistente `pi2_tributario.*`, e o retorno das predições usa migração aditiva `V002__tabelas_retorno_ml.sql`.

5. **P05 — *"Como vocês garantem que um arquivo CSV de entrada não foi alterado entre o cálculo do SHA-256 e a carga no banco?"***
   - **Resposta:** Eliminamos a janela *TOCTOU* (*Time-of-Check to Time-of-Use*, **Achado `A13`**) em `sprint 2/etl/carregar_receita.py` por meio de `ler_snapshot_atomico()`: o arquivo é lido **uma única vez para a memória (`read_bytes()`)**, e tanto o digest SHA-256 quanto o parser CSV operam sobre exatamente o mesmo buffer imutável em RAM, coberto por teste automatizado dedicado (`test_remediacao_a06_a13.py`).

6. **P06 — *"O saldo da Dívida Ativa de Palmas saltou para R$ 1,88 bilhão no fim de 2025. O modelo de vocês prevê essa explosão?"***
   - **Resposta:** Não extrapolamos esse salto como comportamento de inadimplência, e documentamos isso expressamente em `sprint 3/docs/sprint3/EDA.md` (§12.1). No SICONFI, o estoque era `R$ 1,06 bi` (início de 2024) e `R$ 919,6 mi` (início de 2025), saltando para `R$ 1,88 bi` no balanço de encerramento de 2025 — padrão típico de reclassificação contábil, inscrição em lote ou atualização monetária acumulada. Confundir ajuste de estoque patrimonial com fluxo comportamental violaria a validade de construto (JACOBS; WALLACH, 2021, DOI `10.1145/3442188.3445901`).

### Eixo II — Modelagem de IA, Vazamento Temporal e Seleção Estatística

7. **P07 — *"Como posso confiar que o `ROC-AUC = 0,741` do M1 não decorre de vazamento temporal (*data leakage*)?"***
   - **Resposta:** Aplicamos três travas independentes verificáveis em código (KAUFMAN et al., 2012, DOI `10.1145/2382577.2382579`): (1) filtragem temporal estrita de eventos anteriores a $t_0 = \text{01/01}$ de cada exercício; (2) bloqueio contratual em `PROIBIDAS` do `valor_principal_centavos` do exercício corrente (pois na simulação ele foi calibrado contra a arrecadação total daquele próprio ano); e (3) **teste sentinela automatizado** que corrompe deliberadamente datas e valores de pagamento pós-$t_0$ e comprova igualdade exata da matriz de atributos $X_{t_0}$ e dos *splits* temporais (`2021–2023` treino, `2024` validação, `2025` teste).

8. **P08 — *"Por que usar Regressão Logística no M1 em vez de algoritmos mais potentes como XGBoost ou Random Forest?"***
   - **Resposta:** Testamos famílias não lineares e aplicamos a **regra de seleção de um erro-padrão** (HASTIE; TIBSHIRANI; FRIEDMAN, 2009, DOI `10.1007/978-0-387-84858-7`) combinada à inferência corrigida para janelas temporais (NADEAU; BENGIO, 2003, DOI `10.1023/A:1024068626366`). Os ganhos marginais de árvores não superaram a Logística com folga estatística no contrato principal e, no experimento `vetorial-v1`, elevaram severamente os falsos positivos sobre o quintil mais pobre (`Q1`). A Regressão Logística entrega calibração superior (`Brier = 0,1909`), auditabilidade direta dos coeficientes e decomposição **SHAP linear exata** sem erro de aproximação estocástica.

9. **P09 — *"O modelo M2 teve `ROC-AUC = 0,508`, praticamente cara ou coroa. Isso não significa que a modelagem da dívida ativa falhou?"***
   - **Resposta:** Pelo contrário: reportar `ROC-AUC = 0,508` e **bloquear programaticamente o M2 para decisão individual** é uma das maiores provas de rigor científico do projeto. Nosso pipeline detectou corretamente que, na simulação da Sprint 3, a recuperação pós-inscrição foi gerada por sorteio de Bernoulli com taxa constante (~12%) independente dos atributos observados — logo, **qualquer** modelo que exibisse `AUC = 0,85` ali estaria vazando dados do futuro! Diagnosticamos a limitação estrutural e especificamos para a evolução com dados reais da Sefin um modelo de **mistura de cura (*mixture cure*)** calibrado na recuperação histórica real (`4,06%` SICONFI).

10. **P10 — *"Arquivos `.joblib` usam `pickle` por baixo dos panos e permitem execução arbitrária de código. Como vocês mitigaram isso?"***
    - **Resposta:** Tratamos esse vetor no **Achado `A08`**. Em `sprint 4/pipeline/ml/artefatos.py` e em `sprint 5/E2/codigo/analise_shap_m1.py` / `E4/codigo/analise_shap_m1.py`, a função `_verificar_sha256_artefato()` confere obrigatoriamente o digest SHA-256 do `.joblib` contra `checksums.sha256` **antes** de invocar `joblib.load()`, abortando imediatamente com `ErroArtefato` diante de qualquer byte divergente (`test_remediacao_a08_a14.py`). Também esclarecemos na documentação que SHA-256 atesta **integridade de conteúdo**, devendo ser complementado por assinatura criptográfica do emissor (GPG/Sigstore) em produção externa.

### Eixo III — Ética Digital, *Fairness*, LGPD e Impacto Social

11. **P11 — *"Se vocês retiraram `renda_media` e `regiao` das features do M1, por que a taxa de falsos positivos no Q1 (`42,86%`) ainda é 4 vezes maior que no Q5 (`10,69%`)?"***
    - **Resposta:** Por dois motivos científicos clássicos: **variáveis *proxy*** (BAROCAS; SELBST, 2016, DOI `10.15779/Z38BG31`) e o **Teorema da Impossibilidade de Chouldechova (2017)** (DOI `10.1089/big.2016.0047`). Primeiro, `valor_relativo_anterior` e o histórico de atraso refletem indiretamente a renda censitária. Segundo, como a prevalência real simulada em `Q1` (`52,93%`) é mais que o triplo de `Q5` (`16,14%`), a identidade algébrica $\text{FPR}_g = \frac{p_g}{1-p_g}\frac{1-\text{PPV}_g}{\text{PPV}_g}\text{TPR}_g$ (conferida em `C09` com erro `2,22e-16`) impede equalizar simultaneamente precisão, recall e FPR com um classificador imperfeito. Por isso vedamos qualquer efeito punitivo do escore, restringindo-o a lembretes educativos preventivos.

12. **P12 — *"Por que vocês não aplicaram limiares de corte diferentes para cada quintil de renda para igualar os falsos positivos?"***
    - **Resposta:** Avaliamos essa alternativa à luz de Corbett-Davies et al. (2017, DOI `10.1145/3097983.3098095`) e Lipton et al. (2018) e a rejeitamos em ADR por razões jurídicas e estatísticas: no Direito Tributário brasileiro (CF/88, art. 150, II — isonomia tributária), submeter dois contribuintes com idêntico histórico fiscal a réguas administrativas distintas apenas pela renda média agregada do setor censitário (sujeita à falácia ecológica de Robinson, 1950, DOI `10.2307/2087176`) seria juridicamente vulnerável, além de derrubar severamente a sensibilidade global. A mitigação legítima é **determinística por lei individual** (exclusão integral do IPTU Social) somada à **natureza não punitiva** da ação preventiva.

13. **P13 — *"Para excluir pessoas com deficiência (PcD) no IPTU Social, o sistema precisa ler um dado pessoal sensível (LGPD, art. 5º, II)?"***
    - **Resposta:** **Não na camada analítica de cobrança!** Desenhamos a interface de `protecao_iptu_social.py` e `pipeline_governado_e4.py` sob **minimização estrita (LGPD, art. 6º, III)**: o filtro consome exclusivamente o conjunto de identificadores elegíveis à proteção (`set[id_imovel]`), registrando no atestado auditável `categoria_sensivel_lida = False`. A qualificação clínica ou social permanece encapsulada no cadastro administrativo de benefícios da Prefeitura, jamais transitando pelo modelo de IA nem pelos painéis operacionais.

14. **P14 — *"O gráfico SHAP mostra que o contribuinte recebeu probabilidade de 73,8% por atrasos em exercícios passados. Como ele pode agir sobre o passado para contestar isso sob o Art. 20 da LGPD?"***
    - **Resposta:** Excelente ponto — destacamos exatamente essa **falta de acionabilidade contrafactual retroativa** (WACHTER; MITTELSTADT; RUSSELL, 2018, DOI `10.2139/ssrn.3063289`) na Seção 5.2 do RIA! O cidadão não pode mudar o passado consumado, mas pode — e frequentemente precisa — contestar **erros cadastrais, pagamentos em compensação não baixados, homonímia de inscrição ou enquadramento superveniente no IPTU Social** (LGPD, art. 18, III, c/c art. 20; SILVA; SILVA, 2023, DOI `10.20873/uft.2359-0106.2023.v10n2.p584-612`). Por isso a notificação gerada em linguagem cidadã foca na conferência gratuita dos registros e veda qualquer sanção automática.

15. **P15 — *"Vocês afirmam no código que existe atendimento presencial gratuito em 15 dias na Prefeitura de Palmas?"***
    - **Resposta:** Não afirmamos que o balcão já esteja homologado na Prefeitura — corrigimos especificamente essa distinção semântica no **Achado `A03`**. Em `pipeline_governado_e4.py`, o `AtestadoGovernanca` separa `politica_canal_presencial_15_dias_exigida = True` (requisito técnico-normativo fundamentado nos arts. 18, § 5º, e 19, II, da LGPD e no modelo de exclusão digital de Helsper, 2012, DOI `10.1111/j.1468-2885.2012.01416.x`) de `canal_institucional_homologado = False` (`status_protocolo_atendimento = "PROPOSTO_PARA_HOMOLOGACAO_MUNICIPAL"`). Nenhum artefato nosso promete em nome do Município um serviço administrativo ainda não instituído por ato próprio.

### Eixo IV — Privacidade de Repositório, Acessibilidade, Autoria e Uso de IA

16. **P16 — *"Havia bases brutas do portal da transparência e um protótipo de CPF na árvore. Há algum dado pessoal real versionado no Git hoje?"***
    - **Resposta:** Na versão atual da branch de entrega, **zero arquivos com dados pessoais nominais são distribuídos na árvore ativa**: removemos `dados/servidores.csv` (`28.577` linhas nominais fora de finalidade — **Achado `A04`**) e os CSVs `0-byte` (`A12`), documentando o inventário em `dados/INVENTARIO_FONTES_EXTERNAS.md`; no protótipo isolado `sprint 4/propostas/leitor_identidades`, desativamos por padrão a retenção de blob bruto (`preservar_blob_original=False`, **Achado `A14`**) e exigimos marcador explícito de massa sintética; e o controle automatizado `C12`/`C15` varre continuamente expressões de CPF/CNPJ/segredos. Para higienização retroativa de blobs históricos no Git remoto antes de arquivamento público definitivo, deixamos documentado o procedimento `git filter-repo` sob autorização da coordenação.

17. **P17 — *"Como foi garantida a acessibilidade para servidores ou cidadãos com baixa visão ou navegação por teclado?"***
    - **Resposta:** Aplicamos a norma **WCAG 2.2 Nível AA** (W3C, 2023; Lei Brasileira de Inclusão, art. 63) em duas frentes verificadas por testes: no painel Desktop Qt (`gov.br DS`), auditamos matematicamente os `20` pares de contraste textual (`>= 4,5:1`) e `8` pares gráficos (`>= 3,0:1`), foco visível e atalhos de teclado; e no painel web interativo da Sprint 3 (`painel_interativo_sefin.html`), corrigimos os seletores `anoInicio` e `anoFim` com elementos `<label for>` e `aria-label` explícitos (**Achado `A10`**, validado em `test_remediacao_a07_a10_v01.py`).

18. **P18 — *"Como se deu a participação individual dos 4 integrantes e qual foi o papel de ferramentas de Inteligência Artificial no projeto?"***
    - **Resposta:** O Grupo 1 é composto oficialmente pelos **4 integrantes** (`Guilherme Rocha`, `José Guilherme`, `Samuel Jacó` e `Kaio Douglas Santos`), com histórico de commits, revisões cruzadas e Diários de Bordo 100% preenchidos sem placeholders em todas as sprints (`P0.2`). Em observância à integridade acadêmica (ACM Policy on Authorship, 2023), declaramos abertamente nos relatórios o uso assistivo de agentes de IA generativa no apoio à refatoração, estruturação documental e ampliação de testes — sempre sob **revisão humana nominal da equipe** e **verificação determinística automatizada** de cada cálculo em centavos, hash SHA-256, artigo legal e DOI bibliográfico.

---

## 7. Comando Único de Ensaio Geral Pré-Banca (Offline, `< 10 s`)

Antes de subir ao púlpito (e sem depender de internet nem de servidor MySQL local), execute na raiz do repositório:

```powershell
python scripts/ensaio_defesa_ponta_a_ponta.py
```

O script valida em sequência as **5 entregas do semestre**, confere todos os gates críticos (`A01` a `A15`), executa os `15` controles do portfólio (`C01–C15`) e atualiza o certificado auditável em [`RELATORIO_PRONTIDAO_BANCA.json`](RELATORIO_PRONTIDAO_BANCA.json).
