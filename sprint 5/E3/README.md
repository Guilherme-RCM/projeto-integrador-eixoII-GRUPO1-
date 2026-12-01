# E3 — Proteção do IPTU Social (Sprint 5)

Exclui deterministicamente os imóveis protegidos pelo **IPTU Social** (idosos, aposentados, pensionistas e PcD de baixa renda) das ações preditivas de cobrança, com comprovação por testes automatizados e teste de sabotagem.

## Arquivos

- [`gerar_protegidos_iptu_social.py`](gerar_protegidos_iptu_social.py): gera a tabela sintética apartada de imóveis protegidos (`SEMENTE = 20261125`, `31.089` imóveis protegidos = `27,94%` de `111.252`, apenas `0/1` e `id_imovel`, sem dados pessoais).
- [`protecao_iptu_social.py`](protecao_iptu_social.py): implementa a dupla trava externa ao modelo — trava de entrada (`excluir_protegidos`) e trava de saída (`validar_lista_cobranca`, que levanta `ProtegidoNaListaError` sob falha fechada).
- [`test_protecao_iptu_social.py`](test_protecao_iptu_social.py): `5` testes automatizados (`pytest`), incluindo verificação contra sabotagem.
- [`TEXTOS_PARA_E1_E2.md`](TEXTOS_PARA_E1_E2.md): notas técnicas reconciliadas no Model Card e no RIA consolidados em [`../E4/docs/`](../E4/docs/README.md).

## Como rodar

```powershell
python "sprint 5/E3/gerar_protegidos_iptu_social.py"
python -m pytest "sprint 5/E3/test_protecao_iptu_social.py" -v
```

## Evidência e acoplamento ao lote publicado (Achado Crítico A01 encerrado)

- Na etapa E3 isolada, os `5` testes comprovaram o mecanismo sobre carteira simulada (`5 passed`; sob sabotagem proposital da trava de entrada, `validar_lista_cobranca` barrou imediatamente os `31.089` protegidos).
- Na consolidação final em [`../E4/`](../E4/README.md), o módulo foi acoplado diretamente à publicação física do lote governado [`20261201T083000-a01f5e`](../E4/mvp/resultados/lote/ativo.json) por [`../E4/codigo/publicar_lote_governado_e4.py`](../E4/codigo/publicar_lote_governado_e4.py) e fiscalizado em *runtime* por `_conferir_governanca_lote()` em [`../E4/mvp/pipeline/ml/painel.py`](../E4/mvp/pipeline/ml/painel.py), reduzindo de `14.647` devedores e `21.664` créditos protegidos expostos para **`0`**.

## Limites declarados para eventual homologação municipal

- A tabela de protegidos é **sintética**, com semente própria (`20261125`); as proporções parametrizadas são premissas de engenharia de testes, e não estatísticas oficiais de Palmas.
- Para eventual implantação institucional na Sefin Palmas, permanece obrigatório conectar as travas ao cadastro administrativo oficial de isenções (Lei Complementar Municipal nº 285/2013, art. 20, II) e parametrizar o corte legal exato de renda familiar aplicável a PcD.
