# Inventário de Governança e Minimização do Acervo Externo (`dados/`) — Resolve Achados A04 e A12

Conforme os princípios de **finalidade**, **adequação** e **necessidade/minimização** (Lei nº 13.709/2018 — LGPD, art. 6º, I a III) e os princípios **FAIR** (Wilkinson et al., 2016, DOI: `10.1038/sdata.2016.18`) e **Datasheets for Datasets** (Gebru et al., 2021, DOI: `10.1145/3458723`), este inventário documenta o estado, a granularidade e a decisão de retenção de cada arquivo originalmente listado no acervo didático do Eixo II.

| Arquivo Original | Linhas / Tamanho Auditado | Granularidade e Natureza | Status Verificado | Decisão de Governança neste Repositório |
|---|---:|---|---|---|
| `receita_palmas.csv` | `3.542` linhas | Consolidado orçamentário anual (sem dados pessoais) | `DISPONIVEL_VALIDADA` | **Mantido.** Insumo fiscal agregado para reconciliação histórica. **Não somar** diretamente com `receita_acessoinformacao.csv` (granularidades distintas). |
| `receita_acessoinformacao.csv` | `176.993` linhas | Extrato analítico de lançamentos de receita pública (sem dados pessoais) | `DISPONIVEL_COM_NULOS_ESTRUTURAIS` | **Mantido.** Série pública detalhada do Portal de Acesso à Informação de Palmas. |
| `contratos.csv` | `8.936` linhas | Contratos administrativos públicos | `DISPONIVEL_AUXILIAR` | **Mantido apenas como referência contextual** do acervo original do Eixo II; não entra nos modelos M1/M2. |
| `despesas.csv` | `1.545` linhas | Execução agregada de despesas | `DISPONIVEL_AUXILIAR` | **Mantido apenas como referência contextual**; não entra nos modelos M1/M2. |
| `licitacoes.csv` | `2.129` linhas | Processos licitatórios públicos | `DISPONIVEL_AUXILIAR` | **Mantido apenas como referência contextual**; não entra nos modelos M1/M2. |
| `servidores.csv` | `28.577` linhas (no fork anterior) | Registros nominais de agentes públicos (nome, matrícula, lotação e CPF mascarado) | `REMOVIDO_POR_MINIMIZACAO_A04` | **NÃO REDISTRIBUÍDO (Achado A04).** Embora oriundo de transparência ativa (LAI), o mascaramento parcial de CPF não anonimiza registro nominal e a folha de pessoal não integra a finalidade de priorização tributária do IPTU. Consulta direta apenas na fonte oficial: `https://acessoainformacao.palmas.to.gov.br/`. |
| `dispensas.csv` | `0 bytes` | Sem cabeçalho e sem observações na extração original | `INDISPONIVEL_FONTE_VAZIA_A12` | **Não distribuído como CSV válido (Achado A12).** Evita que arquivo vazio seja interpretado erroneamente como "zero dispensas ocorridas no período". |
| `estagiarios.csv` | `0 bytes` | Sem cabeçalho e sem observações na extração original | `INDISPONIVEL_FONTE_VAZIA_A12` | **Não distribuído como CSV válido (Achado A12).** Bloqueado pelas travas de ingestão `0-byte`. |
