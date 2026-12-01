"""Testes integrados de Governança Algorítmica, Fairness e Portfólio (Sprint 5, E4 — A01..A09)."""
from __future__ import annotations

import io
import pandas as pd
import numpy as np
import pytest

from auditoria_fairness_e4 import (
    calcular_auditoria_subgrupos,
    carregar_explicacao_shap_versionada,
    intervalo_wilson,
)
from gerar_protegidos_iptu_social import N_IMOVEIS, gerar
from pipeline_governado_e4 import (
    GovernancaBloqueioError,
    LIMIAR_OFICIAL_M1,
    executar_triagem_governada,
    gerar_explicacao_cidada_art20,
)
from verificar_portfolio_e4 import MVP, executar_verificacao


@pytest.fixture(scope="module")
def conjunto_protegidos() -> set[int]:
    tabela = gerar()
    return set(tabela.loc[tabela["protegido_iptu_social"] == 1, "id_imovel"].astype(int))


@pytest.fixture(scope="module")
def carteira_exercicio_2025() -> pd.DataFrame:
    rng = np.random.default_rng(20261125)
    regioes = np.array(["SUL", "SUDESTE", "SUDOESTE", "NOROESTE", "NORDESTE", "NORTE", "SEM_QUADRA"])
    return pd.DataFrame({
        "id_imovel": np.arange(1, N_IMOVEIS + 1),
        "exercicio": 2025,
        "probabilidade_m1": rng.uniform(0.05, 0.85, size=N_IMOVEIS),
        "regiao": rng.choice(regioes, size=N_IMOVEIS),
        "origem_dado": "SINTETICO",
    })


def test_triagem_governada_exclui_protegidos_e_gera_atestado_fiel(
    carteira_exercicio_2025: pd.DataFrame,
    conjunto_protegidos: set[int],
) -> None:
    lista, atestado = executar_triagem_governada(carteira_exercicio_2025, conjunto_protegidos)
    assert atestado.creditos_recebidos == 111_252
    assert atestado.creditos_excluidos_iptu_social == 31_089
    assert atestado.creditos_elegiveis_avaliados == 80_163
    assert atestado.intrusos_na_saida == 0
    assert atestado.origem_homogenea_verificada is True
    assert atestado.categoria_sensivel_lida is False
    assert atestado.revisao_humana_obrigatoria is True
    assert atestado.revisao_humana_realizada is False
    assert atestado.m2_bloqueado_para_decisao_individual is True
    assert atestado.politica_canal_presencial_15_dias_exigida is True
    assert atestado.canal_institucional_homologado is False
    assert "PROPOSTO_PARA_HOMOLOGACAO_MUNICIPAL" in atestado.status_canal_atendimento
    assert len(atestado.sha256_conjunto_protegido) == 64
    assert not lista["id_imovel"].isin(conjunto_protegidos).any()
    assert lista["revisao_humana_obrigatoria"].all()


def test_quarentena_origem_ausente_ou_mista_a03(
    carteira_exercicio_2025: pd.DataFrame,
    conjunto_protegidos: set[int],
) -> None:
    sem_origem = carteira_exercicio_2025.drop(columns=["origem_dado"])
    with pytest.raises(GovernancaBloqueioError, match="origem_dado"):
        executar_triagem_governada(sem_origem, conjunto_protegidos)

    mista = carteira_exercicio_2025.copy()
    mista.loc[0, "origem_dado"] = "HOMOLOGACAO_PSEUDONIMIZADA_SEFIN"
    with pytest.raises(GovernancaBloqueioError, match="origem mista"):
        executar_triagem_governada(mista, conjunto_protegidos)


def test_regiao_ausente_marca_saneamento_cadastral_a03(
    carteira_exercicio_2025: pd.DataFrame,
    conjunto_protegidos: set[int],
) -> None:
    sem_regiao = carteira_exercicio_2025.drop(columns=["regiao"])
    lista, atestado = executar_triagem_governada(sem_regiao, conjunto_protegidos)
    assert bool(lista["requer_saneamento_cadastral"].all()) is True
    assert atestado.registros_sem_quadra_sinalizados == len(lista)


def test_falha_fechada_quando_cadastro_protegidos_vazio(carteira_exercicio_2025: pd.DataFrame) -> None:
    with pytest.raises(GovernancaBloqueioError, match="Falha fechada"):
        executar_triagem_governada(carteira_exercicio_2025, set())


def test_bloqueia_acao_coercitiva_automatica(
    carteira_exercicio_2025: pd.DataFrame,
    conjunto_protegidos: set[int],
) -> None:
    with pytest.raises(GovernancaBloqueioError, match="Uso proibido"):
        executar_triagem_governada(
            carteira_exercicio_2025,
            conjunto_protegidos,
            acao_pretendida="PROTESTO_AUTOMATICO",
        )


def test_bloqueia_uso_individual_do_m2_sem_sinal(
    carteira_exercicio_2025: pd.DataFrame,
    conjunto_protegidos: set[int],
) -> None:
    with pytest.raises(GovernancaBloqueioError, match="M2"):
        executar_triagem_governada(
            carteira_exercicio_2025,
            conjunto_protegidos,
            usar_m2_para_decisao_individual=True,
            m2_supera_referencia=False,
        )


def test_explicacao_cidada_art20_distingue_canal_proposto_de_homologado() -> None:
    contribuicoes_ria = {
        "inadimplente_exercicio_anterior": 1.24,
        "inadimplencias_anteriores": 0.53,
        "valor_relativo_anterior": 0.27,
        "exercicios_anteriores": -0.11,
        "debitos_abertos_t0": 0.0,
    }
    exp_proposto = gerar_explicacao_cidada_art20(0.738, LIMIAR_OFICIAL_M1, contribuicoes_ria)
    assert exp_proposto["sinalizado_para_apoio"] is True
    assert exp_proposto["canal_institucional_homologado"] is False
    texto = str(exp_proposto["texto_notificacao_cidada"])
    assert "NÃO em cobrança automática" in texto
    assert "proposto para homologação municipal" in texto
    assert "IPTU Social" in texto


def test_auditoria_fairness_e_artefato_shap_versionado_a09() -> None:
    m1, resumo = calcular_auditoria_subgrupos()
    assert len(m1) == 12
    assert resumo["quintis_renda_m1"]["diferenca_paridade_demografica_pp"] == pytest.approx(44.72, abs=0.02)
    assert resumo["quintis_renda_m1"]["diferenca_igualdade_oportunidade_tpr_pp"] == pytest.approx(36.73, abs=0.02)
    assert resumo["quintis_renda_m1"]["diferenca_fpr_pp"] == pytest.approx(32.17, abs=0.02)
    assert resumo["quintis_renda_m1"]["passa_regra_quatro_quintos_paridade"] is False
    assert resumo["quintis_renda_m1"]["erro_max_identidade_chouldechova"] < 1e-6

    dados_shap = carregar_explicacao_shap_versionada()
    assert dados_shap["saida_log_odds"] == pytest.approx(1.035, abs=1e-6)
    inf, sup = intervalo_wilson(0.5, 100)
    assert 0.40 < inf < 0.50 < sup < 0.60


def test_cruzamento_fim_a_fim_ranking_e_csv_sem_protegidos_a01_a02(conjunto_protegidos: set[int]) -> None:
    import sys
    sys.path.insert(0, str(MVP))
    try:
        from app.qt import servico  # type: ignore
        from pipeline.ml import painel as painel_mod  # type: ignore
        lote_dir, mod_dir = servico.pastas_padrao()
        srv = servico.Painel(lote_dir, mod_dir)
        srv.carregar()
        sel = srv.selecionar(servico.Estado())
        top50 = srv.ranking(sel, servico.Estado())
        csv_bytes = painel_mod.csv_creditos(sel.creditos)
        df_csv = pd.read_csv(io.BytesIO(csv_bytes), sep=";", encoding="utf-8-sig")

        assert int(top50["id_imovel"].astype(int).isin(conjunto_protegidos).sum()) == 0
        assert int(df_csv["id_imovel"].astype(int).isin(conjunto_protegidos).sum()) == 0
        assert srv.manifesto()["governanca"]["m2_bloqueado_para_decisao_individual"] is True
    finally:
        if str(MVP) in sys.path:
            sys.path.remove(str(MVP))


def test_verificador_completo_do_portfolio_aprova_15_controles() -> None:
    relatorio = executar_verificacao()
    falhas = [c for c in relatorio["controles"] if not c["aprovado"]]
    assert not falhas, f"Controles reprovados no portfólio: {falhas}"
    assert relatorio["aprovado_integralmente"] is True
    assert relatorio["controles_aprovados"] == 15
