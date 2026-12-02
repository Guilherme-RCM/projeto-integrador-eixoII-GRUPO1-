# Mapa de Direitos, Licenciamento e Transferência Institucional (Resolve Achado A15)

Este documento explicita os regimes jurídicos aplicáveis a cada categoria de ativo distribuída neste repositório (`Sprint5M2_repositorio` — pacote `sprint5-v3`), assegurando clareza para auditoria acadêmica (UFT) e eventual homologação institucional futura pela Secretaria Municipal de Finanças de Palmas-TO (Sefin).

| Categoria do Ativo | Localização Principal | Titularidade / Origem | Licença / Regime Aplicável |
|---|---|---|---|
| Código-fonte autoral, pipelines, modelos sintéticos e testes | `app/`, `etl/`, `pipeline/`, `scripts/`, `src/`, `tests/` | Grupo 1 (Guilherme Rocha, José Guilherme, Samuel Jacó e Kaio Douglas Santos) | `MIT License` (`SPDX-License-Identifier: MIT` em `LICENSE`) |
| Fontes tipográficas embarcadas na interface Qt (`Raleway`) | `app/qt/fontes/` | The Raleway Project Authors | `SIL Open Font License 1.1` (`OFL.txt` preservado junto aos binários `.ttf`) |
| Séries fiscais públicas agregadas e malhas territoriais | `data/amostra/`, `data/limpo/` | STN/SICONFI, Prefeitura de Palmas (NUCLEOGOV / GeoPalmas), IBGE (Censo 2022) e BCB (SGS 433) | Dados Abertos Governamentais (Lei nº 12.527/2011 — LAI e Decreto nº 8.777/2016), exigindo citação da fonte e data de extração |
| Carteira sintética externa de referência da coordenação | `data/externo/carteira_contribuintes_coordenacao.csv` | Coordenação BIINAR/UFT (PoC PI2) | Uso educacional e acadêmico restrito ao curso (`procedencia.json` preservado) |
| Carteira analítica individual (`v2`/`v3`) e cadastro IPTU Social | `data/pronto/`, `data/protegido/`, `reports/sprint5/` | Gerador estatístico acadêmico do Grupo 1 (`origem_dado = 'SINTETICO'`) | Dados 100% sintéticos de demonstração; **vedado uso para cobrança real sem homologação formal, ato administrativo e dados oficiais sob o art. 198 do CTN** |
