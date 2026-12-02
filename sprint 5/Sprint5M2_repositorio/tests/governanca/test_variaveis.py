"""Model Card, seção 2: o dicionário das variáveis e os parâmetros saem do pacote e descrevem o que o modelo usa."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pipeline.governanca import explicacao, variaveis
from pipeline.ml import artefatos, dados
from tests.governanca.conftest import MundoProtegido

pytestmark = pytest.mark.sprint5
RAIZ = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def m1(protegido: MundoProtegido):
    meta = artefatos.ler_metadados(protegido.modelos)
    if meta["modelos"]["M1"]["familia"] != "regressao_logistica":
        pytest.skip("o dicionário quantificado vale para o pipeline logístico")
    modelo = artefatos.carregar_modelo(protegido.modelos, meta["modelos"]["M1"]["arquivo"])
    atributos = tuple(meta["modelos"]["M1"]["atributos"])
    c = protegido.divisoes["M1"].conjuntos
    return (modelo, atributos, variaveis.dicionario_tarefa("M1", modelo, atributos, c.treino, c.teste),
            variaveis.componentes("M1", modelo, atributos, c.teste), c)


def test_lista_e_ordem_sao_as_do_contrato_do_pacote(m1):
    _, atributos, tabela, par, _ = m1
    assert tabela["atributo"].tolist() == list(atributos)
    assert tabela["ordem"].tolist() == list(range(1, len(atributos) + 1))
    assert par.loc[par["papel"] == "variável", "atributo"].tolist() == list(atributos)


def test_parametros_sao_os_do_pipeline_coluna_a_coluna(m1):
    modelo, atributos, _, par, _ = m1
    lin = explicacao.decompor(modelo, atributos)
    numericos = lin.pipeline.named_steps["prep"].named_transformers_["numericos"]
    imputar, escalar = numericos.named_steps["imputar"], numericos.named_steps["escalar"]
    assert par["coluna"].tolist() == [n.removeprefix(explicacao.PREFIXO) for n in lin.colunas]
    for k, r in enumerate(par.to_dict(orient="records")):
        assert r["coef_log_chance_por_dp"] == pytest.approx(lin.coef[k])
        assert r["media_padronizacao"] == pytest.approx(escalar.mean_[k])
        assert r["dp_padronizacao"] == pytest.approx(escalar.scale_[k])
        if r["papel"] == "variável":
            assert r["valor_se_ausente"] == pytest.approx(imputar.statistics_[atributos.index(r["atributo"])])
        else:
            assert np.isnan(r["valor_se_ausente"])


def test_contribuicoes_no_teste_recompoem_a_probabilidade_do_modelo(m1):
    modelo, atributos, _, par, c = m1
    lin = explicacao.decompor(modelo, atributos)
    X = dados.matriz(c.teste, atributos)
    phi = np.asarray(lin.pipeline.named_steps["prep"].transform(X), dtype=float) * lin.coef
    assert par["contrib_teste_min"].to_numpy() == pytest.approx(phi.min(axis=0))
    assert par["contrib_teste_max"].to_numpy() == pytest.approx(phi.max(axis=0))
    risco = variaveis.risco_no_teste(modelo, atributos, c.teste)
    p = np.asarray(modelo.predict_proba(X))[:, 1]
    assert risco["mediana"] == pytest.approx(float(np.median(p)), abs=1e-9)
    assert risco["minimo"] <= risco["p05"] <= risco["mediana"] <= risco["p95"] <= risco["maximo"]


def test_estatisticas_vem_do_treino_e_a_extrapolacao_do_teste(m1):
    _, _, tabela, _, c = m1
    for r in tabela.to_dict(orient="records"):
        x = c.treino[r["atributo"]].to_numpy(dtype=float)
        assert r["ausente_treino"] == pytest.approx(np.mean(np.isnan(x)))
        assert r["maximo"] == pytest.approx(np.nanmax(x))
        y = c.teste[r["atributo"]].to_numpy(dtype=float)
        assert r["ausente_teste"] == pytest.approx(np.mean(np.isnan(y)))
        y = y[~np.isnan(y)]
        fora = np.mean((y < np.nanmin(x)) | (y > np.nanmax(x)))
        assert r["teste_fora_da_faixa_do_treino"] == pytest.approx(fora)


def test_variavel_que_so_identifica_o_periodo_e_detectada():
    df = pd.DataFrame({"t0": ["2021", "2021", "2022", "2022"], "ano": [0, 0, 1, 1], "imovel": [0, 3, 1, 2]})
    assert variaveis._so_identifica_o_periodo(df, "ano")
    assert not variaveis._so_identifica_o_periodo(df, "imovel")
    assert not variaveis._so_identifica_o_periodo(df.loc[df["t0"] == "2021"], "ano")   # um período só não prova nada


def test_efeito_constante_quase_nulo_e_sentido_de_cada_desfecho():
    assert variaveis._efeito("M1", 0.9, np.array([0.1, 0.1])) == variaveis.IGUAL_PARA_TODOS
    assert variaveis._efeito("M1", 0.01, np.array([0.0, 0.5])) == "quase nulo"
    assert variaveis._efeito("M1", 0.3, np.array([0.0, 0.5])) == "aumenta o risco de inadimplência"
    assert variaveis._efeito("M2", -0.3, np.array([0.0, 0.5])) == "reduz a chance de pagamento"


def test_grupos_de_colunas_nao_vistas_cobrem_exatamente_as_proibidas():
    spec = importlib.util.spec_from_file_location("dicionario", RAIZ / "scripts" / "dicionario_variaveis_sprint5.py")
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    listadas = [c for colunas in modulo.NAO_VISTAS.values() for c in colunas]
    assert len(listadas) == len(set(listadas))
    assert set(listadas) == set(dados.PROIBIDAS)
    modulo.conferir_nao_vistas()


def test_toda_variavel_tem_definicao_escrita():
    for nome, d in variaveis.DEFINICOES.items():
        assert d["o_que_mede"] and d["calculo"] and d["tipo"], nome
