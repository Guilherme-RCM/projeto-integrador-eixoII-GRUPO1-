# Componente A — MVP do Sistema de Inteligência Tributária (Consolidado em `/docs`)

**Universidade Federal do Tocantins (UFT) — BIINAR — Eixo II — Projeto Integrador (2026/2)**  
**Equipe:** Grupo 1 | **Componente do Portfólio:** Componente A — MVP Técnico, Pipeline e Interfaces Auditáveis  
**Pacote de Modelos Homologado no Lote:** `sprint4-v1` | **Governança Integrada:** Sprint 5 (E3 + E4)

---

## 1. Visão Sistêmica do MVP: Da Coleta Ética ao Painel Auditável

**O Produto Mínimo Viável (MVP) do Sistema de Inteligência Tributária integra engenharia de dados, modelagem preditiva sem vazamento temporal e interfaces gráficas acessíveis em um único fluxo auditável.** Em sistemas de apoio à decisão fazendária, a confiabilidade operacional exige que nenhuma tela exiba estimativas improvisadas ou desconectadas da base verificada; cada indicador precisa ser rastreável desde a coleta pública até o lote imutável assinado criptograficamente. Especificamente na arquitetura construída pelo Grupo 1 ao longo das Sprints 2 a 5, o fluxo percorre cinco estágios rigorosamente encadeados: (1) coleta ética automatizada de sete fontes oficiais com verificação de `robots.txt`, atraso mínimo de `1 segundo` entre requisições, validação TLS e manifesto `SHA-256`; (2) persistência relacional em MySQL 8.4 modelada na Terceira Forma Normal (3FN) com separação explícita entre receitas reais agregadas e camada operacional sintética (`origem_dado = 'SINTETICO'`); (3) reconstrução de fotografias temporais em $t_0$ e treinamento reprodutível do pacote `sprint4-v1` (**M1** e **M2**); (4) filtragem determinística dos beneficiários do **IPTU Social** e publicação atômica do lote; e (5) visualização somente leitura no **Painel Principal em Qt** (padrão `gov.br DS` e `WCAG 2.2`) e no **Painel Reserva em Streamlit**. Dessa maneira, garante-se coerência matemática exata entre banco, modelos, painéis e relatórios éticos.

---

## 2. Regras de Negócio Compartilhadas, Integridade por SHA-256 e Conciliação em Centavos

**As duas interfaces gráficas do MVP operam exclusivamente em modo de leitura sobre uma camada única de regras de negócio protegida por verificação prévia de integridade SHA-256 e governança do IPTU Social.** Na engenharia de software para o setor público, permitir que uma interface reajuste modelos ou recalcule escores em tempo de interação destruiria a reprodutibilidade e a trilha de auditoria exigidas pelos órgãos de controle. Por esse motivo, tanto a aplicação desktop em Qt (`app/qt`) quanto a aplicação web de contingência em Streamlit (`app/painel_sprint4.py`) consomem exatamente o mesmo módulo `pipeline/ml/painel.py`, que antes de exibir qualquer número confere em sequência: o ponteiro atômico `ativo.json`, o esquema estrutural do `manifesto.json`, o digest `SHA-256` dos sete arquivos do lote, os digests do pacote `sprint4-v1` (comprovando integridade de conteúdo, e não assinatura criptográfica de chave privada — Achado `A08`) e a trava `_conferir_governanca_lote()` (que bloqueia qualquer lote sem auditoria de *fairness* ou com interseção não nula perante o IPTU Social — Achado Crítico `A01`). Na remedição pré-defesa, o lote da Sprint 4 (`20261108T042152-6f13fb`, que expunha `14.647` devedores protegidos) foi substituído pelo **lote governado ativo `20261201T083000-a01f5e`** (`publicar_lote_governado_e4.py`), conciliado ao centavo (`concilia: true`), conforme demonstrado na tabela comparativa *Antes → Depois* abaixo.

| Indicador Auditado da Carteira (`31/07/2026`) | Antes (`20261108T042152-6f13fb` — S4) | Depois (`20261201T083000-a01f5e` — Ativo) | Regra de Integridade e Governança Aplicada (`A01` / `A02`) |
|---|---:|---:|---|
| **Devedores sintéticos na fila operacional** | `52.510` | **`37.863`** | Remoção determinística de `14.647` devedores protegidos pelo IPTU Social (`0` expostos). |
| **Créditos inscritos em dívida ativa e abertos** | `78.122` | **`56.458`** | Remoção de `21.664` créditos protegidos; conciliação exata entre `creditos_m2` e `devedores_m2`. |
| **Créditos na fotografia preventiva M1 (`2025`)** | `111.252` | **`80.163`** | Exclusão integral dos `31.089` imóveis protegidos (`SEMENTE = 20261125`, `categoria_sensivel_lida = False`). |
| **Principal elegível em aberto** | `R$ 60.118.722,19` | **`R$ 43.522.220,57`** | Aritmética exata em centavos inteiros (`4.352.222.057` centavos) sem ponto flutuante. |
| **Linha de base estatística em 365 dias** | `R$ 6.948.081,53` (`11,56%`) | **`R$ 5.027.701,82`** (`11,55%`) |Diferenciação individual do M2 bloqueada (`ROC-AUC = 0,508`); aplicada taxa constante agregada (`0,11552034`). |
| **Distribuição nas faixas do M2** | Baixa: `52.510` · Média/Alta: `0` | Baixa: **`37.863`** · Média/Alta: **`0`** | Zero explícito nas faixas Média e Alta, expondo com honestidade a ausência de sinal discriminativo do M2. |
| **Polígonos territoriais no mapa coroplético** | `635` setores | **`635` setores** | Supressão visual automática (cinza hachurado) onde restam `< 10` imóveis elegíveis para proteção territorial. |

---

## 3. Design Centrado no Serviço Público (`gov.br DS`), Acessibilidade WCAG 2.2 e Telas do MVP

**A interface visual do MVP foi projetada previamente no Figma sob os padrões do Governo Digital (`@govbr-ds/core`), assegurando acessibilidade verificada pela norma WCAG 2.2 e avaliação pelas dez heurísticas de Nielsen.** Para evitar que o analista fazendário interprete probabilidades como certezas jurídicas, cinco princípios orientaram o desenho de todas as telas: linguagem simples, aviso permanente de dados sintéticos, primazia da decisão humana (*"o painel apoia a decisão do analista: ele não decide a cobrança"*), operação completa por teclado com foco visível e contraste mínimo auditado automaticamente (`≥ 4,5:1` nos 20 pares de texto e `≥ 3,0:1` nos 8 pares gráficos). Abaixo apresentam-se as cinco telas nucleares capturadas no marco histórico da Sprint 4 (`figuras/mvp/`, pré-filtragem `A01`, com `52.510` devedores); ao executar o MVP atual em `mvp/`, as mesmas telas carregam automaticamente o lote governado `20261201T083000-a01f5e` (`37.863` devedores elegíveis e `0` protegidos expostos).

### 3.1 Tela 1 — Resumo Executivo da Carteira e Limites Operacionais
**A tela inicial contextualiza os quatro macroindicadores da carteira ao lado do aviso fixo de dados sintéticos e do alerta explícito sobre a limitação do modelo M2.** Antes de permitir qualquer filtragem operacional, a interface apresenta a distribuição real nas três faixas de recuperabilidade (com `0` explícito nas faixas Média e Alta) e instrui o servidor sobre o papel estritamente auxiliar da ferramenta.

![Tela 1 — Resumo da Carteira no Painel Qt](figuras/mvp/01_resumo.png)

### 3.2 Tela 2 — Ranking de Devedores e Inspeção Auditável de Créditos
**A tela de ranqueamento permite ordenar os registros elegíveis por valor esperado ou por escore, abrindo os créditos subjacentes de cada imóvel em um clique para viabilizar a explicação administrativa (Art. 20 da LGPD).** Os filtros superiores (região, faixa e setor) propagam-se de forma sincronizada entre todas as abas da carteira, impedindo leituras contraditórias na exportação operacional.

![Tela 2 — Ranking de Devedores no Painel Qt](figuras/mvp/02_ranking_de_devedores.png)

### 3.3 Tela 3 — Mapa Coroplético Territorial com Supressão de Pequenos Grupos
**A visualização espacial projeta a inadimplência simulada e o risco previsto pelo M1 sobre os 635 setores censitários de Palmas, aplicando hachura de supressão onde há menos de 10 imóveis.** Essa regra de privacidade territorial previne a singularização visual de imóveis isolados em setores pouco habitados e permite transitar diretamente do setor selecionado para a tabela filtrada.

![Tela 3 — Mapa por Setor Censitário no Painel Qt](figuras/mvp/03_mapa_por_setor.png)

### 3.4 Tela 4 — Projeção Financeira em 365 Dias e Quadro "O Que a Projeção Não É"
**A tela de projeção confronta o principal em aberto com o retorno estatístico esperado em 365 dias e previne interpretações causais equivocadas por meio de quadro explicativo dedicado.** Todo subconjunto filtrado mantém conciliação contábil exata em centavos entre os créditos individuais e o somatório exibido nos cartões.

![Tela 4 — Projeção de Arrecadação no Painel Qt](figuras/mvp/04_projecao_de_arrecadacao.png)

### 3.5 Tela 5 — Sobre o Modelo: Transparência Técnica e Cidadã na Própria Interface
**A aba institucional incorpora um resumo direto do Model Card dentro do próprio software, expondo matrizes de confusão, comparação com preditores constantes e limites éticos de M1 e M2.** Adicionalmente, o painel completo conta com quatro telas analíticas isoladas do lote (*Cenários do M2*, *Base Vetorial*, *Receita Tributária Real* e *Renda Censitária vs. Simulação*), sempre sinalizadas por tarja própria para evitar confusão entre dados reais agregados e simulações.

![Tela 5 — Sobre o Modelo no Painel Qt](figuras/mvp/05_sobre_o_modelo.png)

---

## 4. Integração com a Camada de Governança da Sprint 5 e Execução

**A revisão da Sprint 5 acopla formalmente as travas éticas e jurídicas do IPTU Social e do Art. 20 da LGPD tanto à ponte `codigo/pipeline_governado_e4.py` quanto à publicação física do lote `20261201T083000-a01f5e` (`codigo/publicar_lote_governado_e4.py`).** O subdiretório `mvp/` agora embarca integralmente o pacote `pipeline/` (`pyproject.toml`), permitindo iniciar ambos os painéis sem ajustes manuais de `PYTHONPATH` (Achado `A02`), ao passo que a notificação explicativa em linguagem cidadã distingue explicitamente a exigência técnica do protocolo presencial gratuito de 15 dias (`politica_canal_presencial_15_dias_exigida = True`) de sua condição administrativa (`PROPOSTO_PARA_HOMOLOGACAO_MUNICIPAL`, `canal_institucional_homologado = False` — Achado `A03`). Os comandos abaixo sintetizam a execução autossuficiente da auditoria e das interfaces gráficas.

```bash
# 1. Em sprint 5/E4/ (Governança, IPTU Social, Fairness e 15 controles C01-C15):
python -m pytest -v
python codigo/auditoria_fairness_e4.py
python codigo/verificar_portfolio_e4.py

# 2. Em sprint 5/E4/mvp/ (execução autossuficiente ao vivo sobre o lote governado 20261201T083000-a01f5e):
python -m app.qt                        # Interface principal Desktop (Qt / gov.br DS / WCAG 2.2)
streamlit run app/painel_sprint4.py     # Interface web de contingência (Streamlit)
```
