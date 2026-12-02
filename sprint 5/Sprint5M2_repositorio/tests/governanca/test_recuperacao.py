"""Cenário de recuperação (ADR-ML-14): a regra de cura em mistura faz o que diz, e a análise da carteira confere."""
from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd
import pytest

from pipeline.simulacao import recuperacao as rec

pytestmark = pytest.mark.sprint5
SCRIPT_CARTEIRA = Path(__file__).resolve().parents[2] / "scripts" / "analisar_carteira_coordenacao.py"


def _carteira() -> ModuleType:
    """Carrega o script de análise da carteira pelo caminho (scripts/ não é pacote)."""
    spec = importlib.util.spec_from_file_location("analisar_carteira_coordenacao", SCRIPT_CARTEIRA)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = modulo
    spec.loader.exec_module(modulo)
    return modulo
CORTE = np.datetime64("2026-07-31")


def _base(n: int = 4000, semente: int = 3) -> tuple[pd.DataFrame, pd.Series]:
    """Imóveis com dois exercícios; parte dos créditos inscrita em 2023, com pagamento antigo a ser refeito."""
    rng = np.random.default_rng(semente)
    imoveis = np.arange(1, n + 1)
    linhas = []
    for ano in (2021, 2022):
        inscrito = rng.random(n) < 0.6
        linhas.append(pd.DataFrame({
            "id_imovel": imoveis, "exercicio": ano, "inadimplente": inscrito.astype(int),
            "data_vencimento": pd.Timestamp(f"{ano}-03-10"),
            "data_inscricao": pd.to_datetime(np.where(inscrito, np.datetime64(f"{ano + 1}-04-01", "D"), np.datetime64("NaT", "D"))),
            "data_pagamento": pd.to_datetime(np.where(inscrito, np.datetime64("NaT"), np.datetime64(f"{ano}-03-01")))}))
    base = pd.concat(linhas, ignore_index=True)
    return base, pd.Series(np.exp(rng.normal(0, 0.6, n)), index=imoveis)


class TestModeloDeCoortes:
    def test_taxa_observada_divide_pelo_estoque_do_ano_anterior(self):
        t = rec.taxa_observada({2020: 100.0, 2021: 200.0}, {2021: 4.0, 2022: 10.0, 2019: 1.0})
        assert t["ano"].tolist() == [2021, 2022] and t["taxa"].tolist() == [0.04, 0.05]

    def test_uma_coorte_confere_com_a_conta_manual(self):
        lam, pi, s = 0.4, 0.3, rec.INICIO_INSCRICAO
        taxa = rec.taxas_coortes({2020: 100.0}, pi, lam, [2022])[0]
        idade = 2022 - 2020 - s
        estoque = 100 * ((1 - pi) + pi * math.exp(-lam * idade))
        recebido = 100 * pi * (math.exp(-lam * idade) - math.exp(-lam * (idade + 1)))
        assert taxa == pytest.approx(recebido / estoque)

    def test_calibracao_recupera_o_lambda_que_gerou_a_taxa(self):
        insc = {a: 10.0 * 1.08 ** (a - 2011) for a in range(2011, 2026)}
        anos = list(range(2016, 2026))
        alvo = float(np.median(rec.taxas_coortes(insc, 0.3, 0.3, anos)))
        c = rec.calibrar_lambda(insc, 0.3, alvo, anos)
        assert c["exata"] and c["lam"] == pytest.approx(0.3, rel=0.02)

    def test_sem_raiz_plausivel_a_calibracao_avisa(self):
        insc = {a: 10.0 for a in range(2011, 2026)}
        c = rec.calibrar_lambda(insc, 0.05, 0.20, list(range(2016, 2026)))   # 5% de pagadores não geram 20% ao ano
        assert c["exata"] is False


class TestReamostragem:
    def test_media_de_pi_e_direcao_dos_efeitos(self):
        rng = np.random.default_rng(1)
        valor, atrasos = np.exp(rng.normal(0, 0.6, 20000)), rng.integers(0, 5, 20000)
        r = rec.Recuperacao(pi=0.3, lam=0.3, g_valor=0.5, g_hist=-0.5)
        pi = rec.probabilidade_pagar(valor, atrasos, r)
        assert pi.mean() == pytest.approx(0.3, abs=1e-6)
        assert np.corrcoef(np.log(valor), pi)[0, 1] > 0 and np.corrcoef(atrasos, pi)[0, 1] < 0

    def test_so_as_inscritas_mudam_e_nunca_antes_da_inscricao_nem_depois_do_corte(self):
        base, valor = _base()
        nova = rec.reamostrar_pagamentos(base, valor, rec.Recuperacao(pi=0.4, lam=0.8), CORTE)
        inscrito = base["data_inscricao"].notna()
        pd.testing.assert_series_equal(nova.loc[~inscrito, "data_pagamento"], base.loc[~inscrito, "data_pagamento"])
        pago = nova["data_pagamento"].notna() & inscrito
        assert (nova.loc[pago, "data_pagamento"] > nova.loc[pago, "data_inscricao"]).all()
        assert (nova.loc[pago, "data_pagamento"] <= pd.Timestamp(CORTE)).all()

    def test_fracao_de_pagadores_e_reprodutibilidade(self):
        base, valor = _base(20000)
        r = rec.Recuperacao(pi=0.4, lam=50.0)      # λ alto: quem paga, paga logo, antes do corte
        nova = rec.reamostrar_pagamentos(base, valor, r, CORTE)
        inscrito = base["data_inscricao"].notna()
        assert nova.loc[inscrito, "data_pagamento"].notna().mean() == pytest.approx(0.4, abs=0.015)
        assert nova.equals(rec.reamostrar_pagamentos(base, valor, r, CORTE))

    def test_aceita_datas_em_texto_como_vem_do_csv(self):
        base, valor = _base(200)
        texto = base.assign(data_inscricao=base["data_inscricao"].dt.strftime("%Y-%m-%d"),
                            data_pagamento=base["data_pagamento"].dt.strftime("%Y-%m-%d")).astype(
            {"data_inscricao": "str", "data_pagamento": "str"})
        texto = texto.replace({"data_inscricao": {"nan": None, "NaT": None}, "data_pagamento": {"nan": None, "NaT": None}})
        nova = rec.reamostrar_pagamentos(texto, valor, rec.Recuperacao(pi=0.4, lam=0.8), CORTE)
        assert pd.api.types.is_datetime64_any_dtype(nova["data_pagamento"])

    def test_atrasos_anteriores_contam_so_o_passado_do_imovel(self):
        base = pd.DataFrame({"id_imovel": [1, 1, 1, 2], "exercicio": [2023, 2021, 2022, 2021],
                             "inadimplente": [1, 1, 0, 1]})
        assert rec.atrasos_anteriores(base).tolist() == [1.0, 0.0, 1.0, 0.0]


class TestCarteiraDaCoordenacao:
    def test_benjamini_hochberg(self):
        carteira = _carteira()
        ajustado = carteira._bh(np.array([0.01, 0.04, 0.03, 0.20]))
        assert ajustado.tolist() == pytest.approx([0.04, 0.0533333, 0.0533333, 0.20], abs=1e-6)

    def test_qualidade_acusa_violacao_de_consistencia(self):
        carteira = _carteira()
        df = pd.DataFrame({"id_contribuinte": ["a", "b"], "exercicios_inadimplentes_5a": [0, 1],
                           "valor_divida_consolidada": [10.0, 5.0], "divida_recuperada_12m": [1, 0],
                           "parcelamento_rompido": [0, 0], "qtd_parcelamentos_anteriores": [0, 0],
                           "qtd_notificacoes": [0, 1], "tipo_imovel": ["casa", "casa"], "area_construida_m2": [1.0, 1.0],
                           "iptu_social": [0, 0], "inadimplente_proximo_exercicio": [0, 1]})
        for c in carteira.NUMERICOS:
            df[c] = df[c] if c in df else 0.0
        v = carteira.qualidade(df)["violacoes_de_consistencia"]
        assert v["divida_so_com_exercicio_inadimplente"] == 1 and v["recuperada_so_com_divida"] == 1
