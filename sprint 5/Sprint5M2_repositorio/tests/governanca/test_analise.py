"""RIA, seções 2 e 3 — equidade, mitigação e explicação conferidas em casos que se calculam à mão."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from pipeline.governanca import equidade, explicacao, mitigacao
from pipeline.ml import artefatos, dados
from tests.governanca.conftest import MundoProtegido

pytestmark = pytest.mark.sprint5


def _tabela() -> pd.DataFrame:
    """Dois grupos, A e B: A tem 4 de 10 marcados, B tem 1 de 10; desfechos escolhidos para TPR e FPR exatos."""
    linhas = []
    for g, sel, y in (("A", [1, 1, 1, 1, 0, 0, 0, 0, 0, 0], [1, 1, 0, 0, 1, 0, 0, 0, 0, 0]),
                      ("B", [1, 0, 0, 0, 0, 0, 0, 0, 0, 0], [1, 1, 1, 0, 0, 0, 0, 0, 0, 0])):
        for i, (s, yy) in enumerate(zip(sel, y)):
            linhas.append({"g": g, "sel": s, "y": yy, "id_imovel": f"{g}{i}"})
    return pd.DataFrame(linhas)


class TestEquidade:
    def test_taxas_por_grupo_conferem_com_a_conta_manual(self):
        t = equidade.por_grupo(_tabela(), "g", suporte_minimo=1).set_index("valor")
        assert t.loc["A", "taxa_selecao"] == pytest.approx(0.4) and t.loc["B", "taxa_selecao"] == pytest.approx(0.1)
        assert t.loc["A", "tpr"] == pytest.approx(2 / 3) and t.loc["B", "tpr"] == pytest.approx(1 / 3)
        assert t.loc["A", "fpr"] == pytest.approx(2 / 7) and t.loc["B", "fpr"] == pytest.approx(0.0)

    def test_resumo_da_diferenca_e_razao(self):
        r = equidade.resumo(equidade.por_grupo(_tabela(), "g", suporte_minimo=1))
        assert r["taxa_selecao"]["diferenca"] == pytest.approx(0.3) and r["taxa_selecao"]["razao"] == pytest.approx(0.25)
        assert r["taxa_selecao"]["grupo_max"] == "A" and r["taxa_selecao"]["alerta_quatro_quintos"] is True

    def test_grupo_sem_suporte_fica_fora_do_resumo(self):
        r = equidade.resumo(equidade.por_grupo(_tabela(), "g", suporte_minimo=11))
        assert math.isnan(r["taxa_selecao"]["diferenca"])

    def test_wilson_confere_com_valor_de_referencia(self):
        # Brown, Cai e DasGupta (2001): Wilson de 95% para 4 sucessos em 10 ≈ [0,168; 0,687]
        inf, sup = equidade.wilson(4, 10)
        assert inf == pytest.approx(0.1682, abs=1e-4) and sup == pytest.approx(0.6873, abs=1e-4)

    def test_bootstrap_reprodutivel_e_contem_a_estimativa(self):
        df = pd.concat([_tabela()] * 20, ignore_index=True)
        df["id_imovel"] = df["id_imovel"] + "_" + (df.index // 20).astype(str)
        a = equidade.bootstrap(df, "g", 200, 7, suporte_minimo=1)
        b = equidade.bootstrap(df, "g", 200, 7, suporte_minimo=1)
        assert a == b
        inf, sup = a["taxa_selecao"]["diferenca_ic"]
        assert inf <= 0.3 <= sup

    def test_bootstrap_recusa_imovel_em_dois_grupos(self):
        df = _tabela()
        df.loc[0, "id_imovel"] = "B0"
        with pytest.raises(ValueError, match="mais de um grupo"):
            equidade.bootstrap(df, "g", 10, 1, suporte_minimo=1)

    def test_lista_de_acao_pega_o_topo_com_desempate_estavel(self):
        d = pd.DataFrame({"id_imovel": [5, 4, 3, 2, 1], "v": [10, 30, 30, 20, 0]})
        assert equidade.lista_de_acao(d, 0.4, "v").tolist() == [3, 4]


class TestMitigacao:
    def test_pesos_tornam_grupo_e_rotulo_independentes(self):
        rng = np.random.default_rng(3)
        g = rng.integers(1, 6, 5000)
        y = (rng.random(5000) < 0.1 * g).astype(int)
        w = mitigacao.pesos_reponderacao(y, g)
        taxas = [np.average(y[g == k], weights=w[g == k]) for k in range(1, 6)]
        assert max(taxas) - min(taxas) == pytest.approx(0.0, abs=1e-12)

    def test_limiares_levam_cada_grupo_ao_alvo_de_falsos_positivos(self):
        rng = np.random.default_rng(5)
        g = np.repeat(["1", "5"], 4000)
        y = (rng.random(8000) < 0.3).astype(int)
        prob = np.clip(rng.normal(0.4, 0.2, 8000) + 0.2 * (g == "1") + 0.2 * y, 0, 1)
        cortes = mitigacao.limiares_por_grupo(prob, y, g, 0.2)
        sel = mitigacao.aplicar_limiares(prob, g, cortes, 0.5)
        for k in ("1", "5"):
            fpr = sel[(g == k) & (y == 0)].mean()
            assert fpr <= 0.2 and fpr == pytest.approx(0.2, abs=0.01)

    def test_decisao_segue_o_criterio_pre_registrado(self):
        criterio = {"reducao_minima_diferenca_fp": 0.5, "perda_maxima_recall_global": 0.05,
                    "perda_maxima_precisao_global": 0.05}
        base = {"tecnica": "base", "resumo": {"fpr": {"diferenca": 0.30}}, "globais": {"recall": 0.64, "precisao": 0.60}}
        boa = {"tecnica": "boa", "resumo": {"fpr": {"diferenca": 0.10}}, "globais": {"recall": 0.62, "precisao": 0.59}}
        cara = {"tecnica": "cara", "resumo": {"fpr": {"diferenca": 0.04}}, "globais": {"recall": 0.55, "precisao": 0.58}}
        assert mitigacao.decidir(base, boa, criterio)["adotada"] is True
        d = mitigacao.decidir(base, cara, criterio)
        assert d["adotada"] is False and d["condicoes"] == {"reducao_diferenca_fp": True, "perda_recall": False,
                                                            "perda_precisao": True}


class TestExplicacao:
    @pytest.fixture(scope="class")
    def m1(self, protegido: MundoProtegido):
        meta = artefatos.ler_metadados(protegido.modelos)
        if meta["modelos"]["M1"]["familia"] != "regressao_logistica":
            pytest.skip("o mini-mundo escolheu outra família; a explicação exata vale só para a logística")
        modelo = artefatos.carregar_modelo(protegido.modelos, meta["modelos"]["M1"]["arquivo"])
        atributos = protegido.ctx.protocolo.m1.atributos
        X = dados.matriz(protegido.divisoes["M1"].conjuntos.teste, atributos)
        return modelo, explicacao.decompor(modelo, atributos), X, meta["modelos"]["M1"]["limiar"]

    def test_soma_das_contribuicoes_reproduz_o_modelo(self, m1):
        modelo, lin, X, _ = m1
        assert explicacao.fidelidade(lin, modelo, X) < 1e-9

    def test_contribuicoes_por_atributo_original(self, m1):
        _, lin, X, _ = m1
        phi, logito = explicacao.contribuicoes(lin, X)
        assert list(phi.columns) == list(lin.atributos) and len(logito) == len(X)

    def test_carta_traz_os_fatores_em_ordem_de_peso(self, m1):
        modelo, lin, X, limiar = m1
        phi, _ = explicacao.contribuicoes(lin, X)
        prob = np.asarray(modelo.predict_proba(X))[:, 1]
        i = int(np.argmax(prob))
        c = explicacao.carta(phi.iloc[i], X.iloc[i], float(prob[i]), limiar, lin.intercepto, 3, [])
        pesos = [abs(f["contribuicao_log_chance"]) for f in c["fatores"]]
        assert pesos == sorted(pesos, reverse=True) and len(pesos) == 3
        assert c["marcado"] is bool(prob[i] >= limiar)

    def test_contrafactual_coerente_com_o_modelo(self, m1):
        modelo, lin, X, limiar = m1
        prob = np.asarray(modelo.predict_proba(X))[:, 1]
        i = int(np.argmax(prob))
        for r in explicacao.contrafactual(lin, X.iloc[i], limiar, ("debitos_abertos_t0",)):
            if r["possivel"]:
                x = X.iloc[[i]].copy()
                x["debitos_abertos_t0"] = r["valor_atual"] - r["reducao_necessaria"]
                assert float(np.asarray(modelo.predict_proba(x))[0, 1]) < limiar

    def test_so_aceita_o_pipeline_logistico(self):
        with pytest.raises(TypeError, match="regressão logística"):
            explicacao.desembrulhar(object())
