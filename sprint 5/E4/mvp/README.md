# Componente A — Artefatos Executáveis Autossuficientes do MVP (`sprint4-v1` Governado)

**Este subdiretório reúne os artefatos executáveis autossuficientes, os modelos serializados e o lote preventivo com integridade verificada por SHA-256 contra o manifesto.** Importante distinção de segurança da cadeia de suprimentos (**Achado A08 corrigido**): os digests **SHA-256** em `checksums.sha256` e `manifesto.json` comprovam **integridade de conteúdo** contra o pacote congelado no repositório, não constituindo assinatura criptográfica de chave privada do emissor (a qual deverá ser adicionada via GPG/Sigstore em eventual distribuição institucional externa).

Tanto a interface principal Desktop em Qt (`python -m app.qt`) quanto a interface web de contingência em Streamlit (`streamlit run app/painel_sprint4.py`) iniciam diretamente a partir desta pasta sem necessidade de `PYTHONPATH` externo (**Achado A02 corrigido**) e exigem em tempo de carga **interseção zero (`0` imóveis e `0` créditos)** com o cadastro de proteção do IPTU Social, além do bloqueio de diferenciação individual pelo M2 (`ROC-AUC = 0,508`) (**Achado Crítico A01 corrigido**).

---

## Conteúdo Verificável desta Pasta

| Subpasta | Artefatos Reunidos | Papel no Componente A (MVP) |
|---|---|---|
| `pyproject.toml` + `pipeline/` | Pacote `pipeline` completo (`ml/`, `vetorial/`, `camadas.py`, `tabelas.py`, `geo.py`, `dominio.py`) | Garante resolução limpa de `import pipeline.*` sem dependências de pastas externas. |
| `app/qt/` | `janela.py`, `telas.py`, `mapa.py`, `graficos.py`, `componentes.py`, `tema.py`, `servico.py`, fontes `Raleway` (`SIL OFL 1.1`) | Interface principal Desktop com contraste `WCAG 2.2` e paridade completa de indicadores. |
| `app/painel_sprint4.py` | Aplicação Streamlit e `.streamlit/config.toml` | Interface web de contingência lendo exatamente o mesmo lote governado e manifesto. |
| `modelos/v1/` e `modelos/vetorial-v1/` | `.joblib`, `metadata.json`, `feature_contract.json`, `metrics.json`, `model_card.md`, `checksums.sha256` | Pacotes congelados verificados por digest SHA-256 antes de qualquer desserialização. |
| `resultados/lote/` e `resultados/protegidos_iptu_social.csv` | `ativo.json` e lote governado `20261201T083000-a01f5e/` (`37.863` devedores elegíveis, `56.458` créditos elegíveis, `R$ 43.522.220,57` em aberto, `0` protegidos expostos; M2 individual bloqueado) | Carteira sintética preventiva conciliada em centavos após exclusão determinística dos `31.089` imóveis protegidos. |
