# Sprint 4 — Modelo de IA e MVP (documentação)

A Sprint 4 transforma a base preparada na Sprint 3 em dois modelos avaliados com rigor temporal e num painel que um analista da Sefin consegue usar, e esta pasta reúne a documentação de cada entregável. A ordem de leitura recomendada vai do método aos resultados e destes ao produto, porque os números só têm significado à luz do protocolo que os produziu.

| Documento | Conteúdo |
|---|---|
| [E1_metodologia.md](E1_metodologia.md) | o que o modelo pode saber em t0, as duas tarefas, atributos autorizados e proibidos, janelas, invariantes, baselines e contratos de dados |
| [E2_modelos.md](E2_modelos.md) | dissertação do E2 pelas etapas da AULA01: modelagem, treinamento (candidatos, busca, Matriz de Esforço × Impacto), avaliação do M1 e do M2, faixas, análise extra do XGBoost e métricas por subgrupo |
| [E3_notebook_artefatos.md](E3_notebook_artefatos.md) | notebook executado, pacote versionado, reprodutibilidade byte a byte, segurança da desserialização e testes |
| [E4_mvp.md](E4_mvp.md) | painel Qt (interface principal): persona, desenho no Figma com o gov.br DS, telas, avaliação heurística, execução e testes; Streamlit como reserva |
| [E5_base_vetorial.md](E5_base_vetorial.md) e [PDF](E5_base_vetorial.pdf) | dissertação da base vetorial (10 e 11/11/2026): referencial, dimensões de idade e alfabetização por setor, normalização, banco com busca por cosseno, proporção 80/20 e 69/31, seleção entre doze candidatos, resultados, equidade, LGPD e a justificativa da adoção do banco |
| [Revisao_Tecnica_E3_E4.md](Revisao_Tecnica_E3_E4.md) | revisão técnica de 09/11/2026: R06 e R03 corrigidos com testes escritos antes, notebook e pacote conferidos, achados do painel Qt |
| [ADRs.md](ADRs.md) | decisões de arquitetura ADR-ML-01 a ADR-ML-10 |
| [Relatorio_Sprint4_Grupo1.pdf](Relatorio_Sprint4_Grupo1.pdf) | relatório final da sprint (E1 a E4), com os números gerados dos arquivos versionados |
| [Relatorio_Etapas_Projeto_ML_Sprint4.pdf](Relatorio_Etapas_Projeto_ML_Sprint4.pdf) | as quatro etapas do roteiro "Etapas de um Projeto" (modelagem, treinamento, avaliação e publicação): o que cada um dos 41 itens usou, não aplicou ou deixou sem teste, e por quê |
| [REFERENCIAS.md](REFERENCIAS.md) | 65 referências; os 48 DOIs conferidos no Crossref em 10/11/2026 |

Os artefatos ficam fora desta pasta, cada um no lugar que o enunciado e a arquitetura pedem: o protocolo em [`configs/sprint4.yaml`](../../configs/sprint4.yaml), o código em [`pipeline/ml`](../../pipeline/ml), o comando em [`treinar_sprint4.py`](../../treinar_sprint4.py), o notebook em [`notebooks/04_modelos_sprint4.ipynb`](../../notebooks/04_modelos_sprint4.ipynb), os modelos em [`models/sprint4/v1`](../../models/sprint4/v1), as evidências e o lote do painel em [`reports/sprint4`](../../reports/sprint4), o painel Qt em [`app/qt`](../../app/qt) e o painel Streamlit de reserva em [`app/painel_sprint4.py`](../../app/painel_sprint4.py). A base vetorial tem os próprios artefatos: o protocolo em [`configs/base_vetorial.yaml`](../../configs/base_vetorial.yaml), o código em [`pipeline/vetorial`](../../pipeline/vetorial), o comando em [`base_vetorial.py`](../../base_vetorial.py), o banco em [`banco_vetorial`](../../banco_vetorial), os relatórios em [`reports/sprint4/base_vetorial`](../../reports/sprint4/base_vetorial) e o pacote em [`models/sprint4/vetorial-v1`](../../models/sprint4/vetorial-v1); o texto-modelo da dissertação fica em [`modelos`](modelos). O resumo da sprint, com a lista de verificação de E1 a E4 e as pendências, está em [`SPRINT4.md`](../../SPRINT4.md).

**Dados individuais sintéticos.** Créditos e imóveis são simulados sobre os setores censitários reais de Palmas (ADR-003 da Sprint 3); as métricas demonstram que o pipeline funciona, não que o modelo funciona no mundo real.
