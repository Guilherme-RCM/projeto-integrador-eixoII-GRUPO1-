# Solicitação Técnico-Jurídica de Homologação Assistida e Acesso a Dados Pseudonimizados

- **Data:** 01 de dezembro de 2026
- **Destinatário:** Secretaria Municipal de Finanças de Palmas-TO (Sefin Palmas) — Gabinete do(a) Secretário(a), Superintendência de Administração Tributária e Encarregado(a) pelo Tratamento de Dados Pessoais (LGPD, art. 41)
- **Instituição Proponente:** Universidade Federal do Tocantins (UFT — Câmpus de Palmas) · Bacharelado Interdisciplinar em Inteligência Artificial (BIINAR — Eixo II)
- **Coordenação Acadêmica:** Prof. Dr. David Nadler Prata (`davidprata@uft.edu.br`)
- **Equipe Técnica Responsável (Grupo 1):** Guilherme Rocha, José Guilherme, Samuel Jacó e Kaio Douglas Santos

---

## 1. Objeto e Respeito Estrito ao Sigilo Fiscal (CTN, Art. 198)

Apresentamos arquitetura computacional auditável de apoio à triagem administrativa da dívida ativa tributária municipal, desenvolvida integralmente sobre dados agregados públicos e carteira individual sintética. Para eventual etapa de **homologação científica assistida *in loco***, solicita-se avaliação de cooperação institucional sob ambiente controlado da própria Sefin, observando-se rigorosamente o **art. 198, *caput*, da Lei nº 5.172/1966 (Código Tributário Nacional — CTN)** — que veda a divulgação de situação econômica ou financeira sobre sujeitos passivos identificados — e distinguindo-o das hipóteses específicas do **art. 198, § 3º, I a III, do CTN** (inscrições em dívida ativa e parcelamentos, nos limites regulamentares).

Nenhuma extração nominal externa é solicitada: propõe-se execução **dentro do perímetro computacional controlado da Sefin**, com identificadores substituídos por chaves criptográficas salgadas (`HMAC-SHA256` sob custódia exclusiva do Município) e precedida de Relatório de Impacto à Proteção de Dados Pessoais (RIPD — LGPD, arts. 23 e 38).

---

## 2. Campos Prioritários Fundamentados em Evidência Empírica (Corte Estrito em $t_0$)

Com base nos testes pré-registrados de hipóteses (`2.200` ajustes avaliados sob inferência corrigida de Nadeau & Bengio, 2003, DOI: `10.1023/A:1024068626366`) e na literatura tributária municipal (Alm et al., 2014, DOI: `10.1177/152397211401400302`; Gering, Pinto & Vieira, 2021, DOI: `10.21527/2237-6453.2021.55.10665`), priorizam-se exclusivamente atributos observados até o instante da decisão ($t \le t_0$):

1. **Histórico de Parcelamentos Tomado como Par (`adesao_ate_t0` + `rompimento_ate_t0`):** único grupo com ganho preditivo robusto demonstrado nos experimentos (`+0,0074` de AP no M1 e `+0,0155` no M2), vedando qualquer data posterior a $t_0$.
2. **Indicador Binário `proprietario_residente`:** calculado internamente pela Sefin comparando igualdade entre endereço do imóvel e endereço de correspondência, **sem exportar nenhum dos dois endereços** (minimização LGPD, art. 6º, III).
3. **Indicador de `situacao_area_irregular`** e **variação relativa do valor lançado entre exercícios anteriores ($t \le t_0$)**.
4. **Indicador Binário Vigente de Elegibilidade ao IPTU Social por Exercício** (LC Municipal nº 285/2013, art. 20, II), **sem exportar a categoria clínica/deficiência** (proteção de dado pessoal sensível — LGPD, art. 5º, II), para acionamento automático da porta de exclusão preventiva (*fail-safe*).

---

## 3. Salvaguardas Institucionais Indelegáveis Antes de Qualquer Uso Operacional

1. Validação jurídica da base legal e emissão de RIPD pelo Controlador municipal;
2. Homologação oficial de canal presencial e digital gratuito de retificação e revisão administrativa (LGPD, arts. 18, 19 e 20);
3. Recalibração integral dos modelos (especialmente M2) sobre desfechos reais de arrecadação e bloqueio permanente de medidas coercitivas automáticas sem revisão humana fundamentada.

---

**Assinam tecnicamente a presente minuta acadêmica (Grupo 1 — BIINAR/UFT Palmas):**  
Guilherme Rocha · José Guilherme · Samuel Jacó · Kaio Douglas Santos  
*Sob orientação e coordenação do Prof. Dr. David Nadler Prata — UFT Palmas/TO*
