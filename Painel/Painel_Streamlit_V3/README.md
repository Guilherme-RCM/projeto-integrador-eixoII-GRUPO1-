# Painel Streamlit — pacote v3

Esta pasta é autossuficiente. Ela contém o código de leitura e visualização, o lote **sintético** v3, os metadados dos modelos e as dependências para abrir o painel por link. O painel oferece Ranking, Mapa por setor, Projeção, Evidências e **Entenda a v3**.

O painel confere o ponteiro, o manifesto, os hashes dos arquivos, a versão do pacote e o atestado de proteção do IPTU Social antes de exibir dados. Não faz treinamento nem consulta ao banco municipal. Os créditos e pagamentos individuais são simulados; os setores são usados como contexto territorial. A projeção não mede ganho causado por cobrança.

## Publicar no Streamlit Community Cloud

1. Envie a pasta `Painel` inteira ao [repositório do grupo](https://github.com/Guilherme-RCM/projeto-integrador-eixoII-GRUPO1-) pelo GitHub Desktop. Revise a seleção de arquivos antes de sincronizar, pois há outras alterações locais no repositório. Não inclua cadastros reais, `.env` ou credenciais.
2. Acesse [share.streamlit.io](https://share.streamlit.io/) com a conta que pode ler o repositório e escolha **Create app**.
3. Informe o repositório e a branch que recebeu a pasta. Se a pasta permanecer na raiz do projeto, use `Painel/streamlit_app.py` como **Main file path**. Se enviar apenas o conteúdo desta pasta para um repositório novo, use `streamlit_app.py`.
4. Nas opções avançadas, selecione uma versão de Python compatível com `requirements.txt` (recomendação para este pacote: Python 3.12). O aplicativo não requer segredos.
5. Após o deploy, abra o endereço `https://<nome-escolhido>.streamlit.app/` indicado pela plataforma. Confira o aviso de dados sintéticos, as cinco abas, a versão `sprint5-v3` e o M2 com ROC-AUC 0,633 no teste sintético. Teste também o endereço em outro navegador para conferir o acesso da banca.

O arquivo `requirements.txt` e a configuração `.streamlit/config.toml` estão nesta pasta, junto da entrada. O aplicativo usa caminhos relativos, para funcionar tanto dentro do repositório do projeto quanto como conteúdo de um repositório próprio.

## Testar antes do envio

No diretório desta pasta:

```bash
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

O endereço local serve para revisão no próprio computador. O link público só existe depois que a plataforma concluir o deploy.

## Conteúdo e origem

- `app/` e `pipeline/`: módulos usados pela interface e pela verificação do lote, copiados do pacote canônico `sprint 5/Sprint5M2_repositorio`.
- `models/sprint5/v3/`: metadados e arquivos do pacote usados na comparação de hashes. O painel não desserializa os modelos ao navegar.
- `reports/sprint5/lote/`: somente o lote ativo v3 (`20261124T124459-a74fce`), com dados sintéticos e manifesto. O lote histórico foi omitido.
- `origem_arquivos.json`: hashes dos arquivos copiados, para conferir a transferência. O manifesto interno preserva os hashes do lote.

Referência de implantação: [documentação oficial do Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).
