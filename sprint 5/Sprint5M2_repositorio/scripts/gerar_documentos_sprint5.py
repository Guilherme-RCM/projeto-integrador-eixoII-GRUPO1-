"""Documentos da Sprint 5 (Model Card, RIA e E3) preenchidos com os números dos relatórios, e os PDFs.

Cada documento nasce de um modelo em docs/sprint5/modelos/*.modelo.md, escrito à mão, em que todo número
é uma marca {{nome}} preenchida aqui a partir de models/sprint5/v3 (alternativa 3), reports/sprint5 e data/protegido.
Antes de preencher, o script confere as PREMISSAS que o texto afirma em palavras (por exemplo, "o Q1 é
marcado mais vezes que o Q5" ou "nenhuma mitigação passou no critério"); se um resultado mudar e a frase
deixar de ser verdadeira, o script para, em vez de publicar texto que contradiz o número ao lado.

Uso:
    python scripts/gerar_documentos_sprint5.py         # grava docs/sprint5/{MODEL_CARD,RIA,E3_iptu_social}.md
    python scripts/gerar_documentos_sprint5.py --pdf   # grava também os PDFs (Edge em modo headless)
"""
from __future__ import annotations

import argparse
import html
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))

import gerar_doc_base_vetorial as base_doc  # noqa: E402  (conversor, preenchimento e estilo do PDF)
from pipeline import referencias  # noqa: E402
from pipeline.governanca import variaveis  # noqa: E402
from pipeline.ml import publicacao  # noqa: E402
from pipeline.tabelas import ler_tabela  # noqa: E402

DOCS = RAIZ / "docs" / "sprint5"
MODELOS = DOCS / "modelos"
GOV = RAIZ / "reports" / "sprint5" / "governanca"
DOCUMENTOS = {
    "MODEL_CARD": "Model Card · pacote v3",
    "RIA": "Relatório de Impacto Algorítmico",
    "E3_iptu_social": "E3 · Proteção do IPTU Social",
    "ANEXO_B_recuperacao": "Anexo B do RIA · Recuperação e correlações",
    "ANEXO_C_dimensoes": "Anexo C · Dimensões de treino para M1 e M2",
}
REC = RAIZ / "reports" / "sprint5" / "recuperacao"
CART = RAIZ / "reports" / "sprint5" / "carteira_coordenacao"
DIM = RAIZ / "reports" / "sprint5" / "dimensoes"
REF_V2_PASTA = RAIZ / "reports" / "sprint5" / "referencia_v2"   # cópia, pelo git, das saídas do v2 oficial
QUINTIS = ("1", "2", "3", "4", "5")
br, pct, mil, tabela = base_doc.br, base_doc.pct, base_doc.mil, base_doc.tabela


def _json(caminho: Path) -> Any:
    return json.loads(caminho.read_text(encoding="utf-8"))


def _pred_m1_validacao() -> pd.DataFrame:
    p = ler_tabela(RAIZ / "reports" / "sprint5" / "predicoes_m1.csv.gz", usecols=["split", "y_real", "y_prob"])
    return p.loc[p["split"] == "validacao"].reset_index(drop=True)


def carregar() -> dict[str, Any]:
    lote = publicacao.resolver(RAIZ / "reports" / "sprint5" / "lote")
    return {
        "m2v": _json(RAIZ / "models" / "sprint5" / "v3" / "metrics.json"),       # alternativa 3: pacote v3
        "m2v_v2": _json(RAIZ / "models" / "sprint5" / "v2" / "metrics.json"),    # o v2 oficial, para comparar
        "meta_v2": _json(RAIZ / "models" / "sprint5" / "v2" / "metadata.json"),
        "sensibilidade_v3": _json(RAIZ / "reports" / "sprint5" / "sensibilidade_v3" / "sensibilidade.json"),
        "base_v3": _json(RAIZ / "data" / "pronto" / "base_analitica_creditos_v3.procedencia.json"),
        "m1v": _json(RAIZ / "models" / "sprint4" / "v1" / "metrics.json"),
        "meta": _json(RAIZ / "models" / "sprint5" / "v3" / "metadata.json"),
        "splits": _json(RAIZ / "reports" / "sprint5" / "splits.json"),
        "manifesto": _json(lote / "manifesto.json"), "lote_v1": _json(RAIZ / "reports" / "sprint4" / "lote" / "ativo.json"),
        "resumo": _json(GOV / "equidade_resumo.json"),
        "grupos": ler_tabela(GOV / "equidade_grupos.csv", dtype={"valor": str}),
        # v2 oficial (ramo sprint-5), para as comparações da alternativa 3
        "grupos_v2": ler_tabela(REF_V2_PASTA / "equidade_grupos.csv", dtype={"valor": str}),
        "resumo_v2": _json(REF_V2_PASTA / "equidade_resumo.json"),
        "lista_v2": _json(REF_V2_PASTA / "lista_decomposicao.json"),
        "desempenho_v2": _json(REF_V2_PASTA / "desempenho.json"),
        "pred_m1_validacao": _pred_m1_validacao(),   # escores do M1 v3 na validação (seção 8: curva de F1)
        "mitigacao": _json(GOV / "mitigacao.json"),
        "mit_grupos": ler_tabela(GOV / "mitigacao_grupos.csv", dtype={"valor": str}),
        "explicacao": _json(GOV / "explicacao.json"),
        "importancia": ler_tabela(GOV / "explicacao_importancia.csv"),
        "lista": _json(GOV / "lista_decomposicao.json"),
        "cadastro": _json(RAIZ / "data" / "protegido" / "cadastro_iptu_social.procedencia.json"),
        "sensibilidade": ler_tabela(RAIZ / "reports" / "sprint5" / "iptu_social_sensibilidade.csv"),
        "governanca": _json(GOV / "governanca.json"),
        "indicador": ler_tabela(REC / "indicador_real.csv"), "cenarios": _json(REC / "cenarios.json"),
        "calibracao": _json(REC / "calibracao.json"), "carteira": _json(CART / "resumo.json"),
        "correlacoes": ler_tabela(CART / "correlacoes.csv"),
        "carteira_proc": _json(RAIZ / "data" / "externo" / "carteira_contribuintes_coordenacao.procedencia.json"),
        "variaveis": ler_tabela(RAIZ / "reports" / "sprint5" / "variaveis" / "dicionario_variaveis.csv"),
        "variaveis_resumo": _json(RAIZ / "reports" / "sprint5" / "variaveis" / "dicionario_variaveis.json"),
        "parametros": ler_tabela(RAIZ / "reports" / "sprint5" / "variaveis" / "parametros_do_modelo.csv"),
        "desempenho": _json(RAIZ / "reports" / "sprint5" / "desempenho" / "desempenho.json"),
        "dim_carteira": ler_tabela(DIM / "carteira_dimensoes.csv"), "dim_grupos": ler_tabela(DIM / "carteira_grupos.csv"),
        "dim_projeto": ler_tabela(DIM / "projeto_dimensoes.csv"), "dim_series": ler_tabela(DIM / "series_iptu.csv"),
        "censo_dom": _json(RAIZ / "data" / "limpo" / "censo2022_domicilios_setores_palmas.procedencia.json"),
    }


def _g(d: dict, objeto: str, grupo: str = "quintil_renda") -> pd.DataFrame:
    t = d["grupos"]
    return t.loc[(t["objeto"] == objeto) & (t["grupo"] == grupo)].set_index("valor")


def _decisao(d: dict, nome: str) -> dict:
    return next(x for x in d["mitigacao"]["decisoes"] if x["tecnica"].startswith(nome))


def premissas(d: dict) -> list[str]:
    """O que o texto afirma em palavras; cada item falso interrompe a geração."""
    m1, lista = _g(d, "m1"), _g(d, "lista_teste")
    exp, prox = d["explicacao"], d["explicacao"]["proxies_de_renda"]
    regras = {
        "M1 marca mais o Q1 que o Q5": m1.loc["1", "taxa_selecao"] > m1.loc["5", "taxa_selecao"],
        "M1 com alerta dos 4/5 por quintil": d["resumo"]["m1"]["quintil_renda"]["taxa_selecao"]["alerta_quatro_quintos"],
        "M1 com mais falsos positivos no Q1": m1.loc["1", "fpr"] > m1.loc["5", "fpr"],
        "a fila põe mais o Q5 que o Q1": lista.loc["5", "taxa_selecao"] > lista.loc["1", "taxa_selecao"],
        "nenhuma mitigação adotada": not any(x["adotada"] for x in d["mitigacao"]["decisoes"]),
        "limiares falham só pelo recall": (_decisao(d, "limiares")["condicoes"]["reducao_diferenca_fp"]
                                           and not _decisao(d, "limiares")["condicoes"]["perda_recall"]),
        "reponderação falha pela redução": not _decisao(d, "reponder")["condicoes"]["reducao_diferenca_fp"],
        "explicação exata": exp["fidelidade_erro_maximo"] <= exp["tolerancia"],
        "M2 com sinal modesto e acima do v2": 0.55 < d["m2v"]["M2"]["probabilidade"]["roc_auc"] < 0.75
        and d["m2v"]["M2"]["probabilidade"]["roc_auc"] > d["m2v_v2"]["M2"]["probabilidade"]["roc_auc"] + 0.05,
        "fila ainda segue sobretudo o principal, mas menos que no v2":
            0.8 < d["lista"]["spearman_valor_esperado_vs_principal"] < d["lista_v2"]["spearman_valor_esperado_vs_principal"],
        "valor relativo é o maior carregador de renda": max(prox, key=lambda k: prox[k]["auc_separa_q1_de_q5"])
        == "valor_relativo_anterior",
        "pagar débitos abertos não muda a faixa": not exp["casos"]["exemplo"]["carta"]["contrafactual"][0]["possivel"],
        "v3: no pacote v3, quitar débito em aberto aumenta a log-chance (sinal invertido)":
            exp["casos"]["exemplo"]["carta"]["contrafactual"][0]["efeito_por_unidade"] < 0
            and "reducao_necessaria" not in exp["casos"]["exemplo"]["carta"]["contrafactual"][0],
        "exemplo de fato não pagou": exp["casos"]["exemplo"]["desfecho_observado"] == 1,
        "v2 com desempenho igual ao v1 (±0,01 de AP)": abs(d["m2v"]["M1"]["probabilidade"]["average_precision"]
                                                         - d["m1v"]["M1"]["probabilidade"]["average_precision"]) < 0.01,
        "atestado concilia": d["manifesto"]["protecao"]["iptu_social"]["concilia"],
        "quase três em cada dez classificações erradas": 0.68 <= d["m2v"]["M1"]["classificacao"]["acuracia"] < 0.75,
        "M1 marca menos a cada quintil de renda mais alta": all(m1.loc[a, "taxa_selecao"] > m1.loc[b, "taxa_selecao"]
                                                               for a, b in zip(QUINTIS, QUINTIS[1:])),
        "prevalência maior no Q1 que no Q5": m1.loc["1", "prevalencia"] > m1.loc["5", "prevalencia"],
        "região com alerta dos 4/5": d["resumo"]["m1"]["regiao"]["taxa_selecao"]["alerta_quatro_quintos"],
        "fatores da carta na ordem do texto": [f["atributo"] for f in exp["casos"]["exemplo"]["carta"]["fatores"]]
        == ["inadimplente_exercicio_anterior", "inadimplencias_anteriores", "valor_relativo_anterior"],
        "contraste do Q5 com os mesmos três fatores": [f["atributo"] for f in exp["casos"]["contraste_q5"]["carta"]["fatores"]]
        == [f["atributo"] for f in exp["casos"]["exemplo"]["carta"]["fatores"]],
        "valor relativo é o 2º na importância global": list(d["importancia"]["atributo"])[1] == "valor_relativo_anterior",
        "valor relativo do exemplo abaixo do típico": exp["casos"]["exemplo"]["atributos"]["valor_relativo_anterior"] < 1,
        "cerca de um terço dos protegidos no Q1, em todas as taxas": all(
            0.30 <= g.loc[g["quintil_renda"] == 1, "fracao_dos_protegidos"].iloc[0] <= 0.40
            for _, g in d["sensibilidade"].groupby("taxa_alvo")),
        "fração protegida do Q1 cerca de seis vezes a do Q5": all(
            5 <= g.loc[g["quintil_renda"] == 1, "fracao_protegida"].iloc[0]
            / g.loc[g["quintil_renda"] == 5, "fracao_protegida"].iloc[0] <= 7 for _, g in d["sensibilidade"].groupby("taxa_alvo")),
        "M1 deixa escapar a maior parte dos inadimplentes do Q5": m1.loc["5", "tpr"] < 0.5,
        "M2 melhora o Brier sobre a média": d["m2v"]["M2"]["probabilidade"]["ganho_brier_sobre_constante"] > 0.005,
        "Q5 domina a fila também no lote publicado": _g(d, "lista_lote").loc["5", "taxa_selecao"]
        > _g(d, "lista_lote").loc["1", "taxa_selecao"],
        "todos os beneficiários excluídos": d["manifesto"]["protecao"]["iptu_social"]["imoveis_excluidos"]
        == d["cadastro"]["beneficiarios"],
    }
    regras.update(premissas_anexo(d))
    regras.update(premissas_variaveis(d))
    regras.update(premissas_desempenho(d))
    regras.update(premissas_dimensoes(d))
    regras.update(premissas_v3(d))
    return [nome for nome, ok in regras.items() if not ok]


def _var(d: dict, tarefa: str) -> pd.DataFrame:
    v = d["variaveis"]
    return v.loc[v["tarefa"] == tarefa].sort_values("ordem").reset_index(drop=True)


def _par(d: dict, tarefa: str) -> pd.DataFrame:
    v = d["parametros"]
    return v.loc[v["tarefa"] == tarefa].sort_values("ordem").reset_index(drop=True)


def _registros(t: pd.DataFrame) -> list[dict[str, Any]]:
    return [{str(k): v for k, v in r.items()} for r in t.to_dict(orient="records")]


def _amplitude(p: pd.DataFrame) -> pd.Series:
    """Maior contribuição, em módulo, de cada coluna do modelo nos créditos de teste."""
    return p[["contrib_teste_min", "contrib_teste_max"]].abs().max(axis=1)


# a seção 1 do Model Card descreve estas variáveis em palavras; se o contrato mudar, o texto precisa mudar junto
VARIAVEIS_NO_TEXTO = {
    "M1": ["inadimplente_exercicio_anterior", "inadimplencias_anteriores", "exercicios_anteriores",
           "debitos_abertos_t0", "valor_relativo_anterior"],
    "M2": ["idade_divida_dias", "dias_desde_inscricao", "valor_relativo_credito", "creditos_inscritos_abertos_imovel",
           "inadimplencias_imovel_t0", "inadimplente_ultimo_exercicio", "imovel_desocupado"]}


def _premissas_m1(d: dict) -> dict[str, bool]:
    m1, p1 = _var(d, "M1").set_index("atributo"), _par(d, "M1")
    v1 = p1.loc[p1["papel"] == "variável"].set_index("atributo")
    ordem_peso = v1["coef_log_chance_por_dp"].abs().sort_values(ascending=False).index.tolist()
    ex, ina = m1.loc["exercicios_anteriores"], m1.loc["inadimplencias_anteriores"]
    com_ausencia = m1.loc[m1["ausente_treino"] > 0]
    return {
        "M1: maior peso no IPTU do ano anterior, 2º no valor relativo (negativo)":
            ordem_peso[:2] == ["inadimplente_exercicio_anterior", "valor_relativo_anterior"]
            and v1.loc["valor_relativo_anterior", "coef_log_chance_por_dp"] < 0,
        "M1: valor relativo tem o maior alcance de contribuição": p1.loc[_amplitude(p1).idxmax(), "coluna"]
        == "valor_relativo_anterior",
        "M1: exercícios anteriores só identifica o ano (0, 1 e 2 no treino; 4 em todo o teste)":
            bool(ex["so_identifica_o_periodo_no_treino"]) and (ex["minimo"], ex["maximo"], ex["valores_distintos"])
            == (0, 2, 3) and ex["teste_minimo"] == ex["teste_maximo"] == 4
            and v1.loc["exercicios_anteriores", "efeito"] == variaveis.IGUAL_PARA_TODOS,
        "só exercícios anteriores identifica o período": m1.index[m1["so_identifica_o_periodo_no_treino"]].tolist()
        == ["exercicios_anteriores"] and not bool(_var(d, "M2")["so_identifica_o_periodo_no_treino"].any()),
        "M1: inadimplências anteriores vai até 2 no treino e passa de 2 no teste":
            ina["maximo"] == 2 and ina["teste_maximo"] > 2 and ina["teste_fora_da_faixa_do_treino"] > 0,
        "M1: débitos abertos sai da faixa, com peso quase nulo":
            m1.loc["debitos_abertos_t0", "teste_fora_da_faixa_do_treino"] > 0
            and v1.loc["debitos_abertos_t0", "efeito"] == "quase nulo",
        "M1: ausência só nas duas variáveis do ano anterior, em um terço do treino, e nunca no teste":
            set(com_ausencia.index) == {"inadimplente_exercicio_anterior", "valor_relativo_anterior"}
            and all(abs(x - 1 / 3) < 0.01 for x in com_ausencia["ausente_treino"])
            and bool((m1["ausente_teste"] == 0).all()) and bool(m1.loc[com_ausencia.index, "indicador_de_ausencia"].all()),
        "M1: indicadores de ausência com peso quase nulo e iguais para todos no teste":
            all(abs(x) < variaveis.QUASE_NULO for x in p1.loc[p1["papel"] != "variável", "coef_log_chance_por_dp"])
            and bool((p1.loc[p1["papel"] != "variável", "efeito"] == variaveis.IGUAL_PARA_TODOS).all()),
    }


def _premissas_m2(d: dict) -> dict[str, bool]:
    m2, p2 = _var(d, "M2").set_index("atributo"), _par(d, "M2")
    v2 = p2.loc[p2["papel"] == "variável"].set_index("atributo")
    t2 = d["variaveis_resumo"]["tarefas"]["M2"]
    return {
        "M2: sem dado ausente e sem indicador": bool((m2["ausente_treino"] == 0).all() and (m2["ausente_teste"] == 0).all())
        and bool((p2["papel"] == "variável").all()),
        "M2: a desocupação é o maior peso e reduz a chance de pagar":
            v2["coef_log_chance_por_dp"].abs().idxmax() == "imovel_desocupado"
            and v2.loc["imovel_desocupado", "coef_log_chance_por_dp"] < 0,
        "M2: idade e dias desde a inscrição com peso quase nulo":
            all(v2.loc[a, "efeito"] == "quase nulo" for a in ("idade_divida_dias", "dias_desde_inscricao")),
        "M2: o treino só tem dívidas de até 2,5 anos, e o teste vai além de 4": m2.loc["idade_divida_dias", "maximo"] < 920
        and m2.loc["idade_divida_dias", "teste_maximo"] > 1460 and m2.loc["idade_divida_dias", "teste_fora_da_faixa_do_treino"] > 0.5,
        "M2: a probabilidade de treino média fica perto da prevalência": abs(t2["prevalencia_treino"] - 0.068) < 0.01,
        "M2: o maior afastamento vem do valor relativo da dívida": p2.loc[_amplitude(p2).idxmax(), "coluna"]
        == "valor_relativo_credito",
    }


def premissas_variaveis(d: dict) -> dict[str, bool]:
    """A seção 2 do Model Card descreve exatamente as variáveis do pacote, e cada frase dela bate com os números."""
    regras = {}
    for tarefa in ("M1", "M2"):
        contrato = d["meta"]["modelos"][tarefa]["atributos"]
        p = _par(d, tarefa)
        regras[f"variáveis do {tarefa} = contrato do pacote = texto da seção 1"] = (
            _var(d, tarefa)["atributo"].tolist() == contrato == VARIAVEIS_NO_TEXTO[tarefa]
            and p.loc[p["papel"] == "variável", "atributo"].tolist() == contrato)
    return {**regras, **_premissas_m1(d), **_premissas_m2(d)}


def _num(x: float, casas: int = 2) -> str:
    if pd.isna(x):
        return "—"
    return mil(float(x)) if float(x).is_integer() else br(float(x), casas)


def _sinal(x: float, casas: int = 3) -> str:
    x = float(x)
    return ("+" if x > 0 else "−" if x < 0 else "") + br(abs(x), casas)


def _faixa(a: float, b: float) -> str:
    return _num(a) if a == b else f"{_num(a)} – {_num(b)}"


def _contribuicao(r: dict[str, Any]) -> str:
    a, b = float(r["contrib_teste_min"]), float(r["contrib_teste_max"])
    return f"{_sinal(a)} (todos)" if b - a < 1e-12 else f"{_sinal(a)} a {_sinal(b)}"


def _coluna(r: dict[str, Any]) -> str:
    return f"`{r['atributo']}`" if r["papel"] == "variável" else f"ausência de `{r['atributo']}` (0 ou 1)"


def tabelas_variaveis(d: dict, tarefa: str) -> tuple[str, str, str]:
    """Três tabelas por modelo: o que cada variável é, que valores assumiu e como o modelo a usa."""
    var, par = _registros(_var(d, tarefa)), _registros(_par(d, tarefa))
    definicoes = tabela(["#", "variável", "o que mede", "como é calculada em t0", "tipo"],
                        [[str(int(r["ordem"])), f"`{r['atributo']}`", str(r["o_que_mede"]), str(r["calculo"]),
                          str(r["tipo"])] for r in var])
    valores = tabela(["variável", "treino: mín – máx (mediana)", "ausente no treino", "teste: mín – máx",
                      "teste fora da faixa do treino"],
                     [[f"`{r['atributo']}`", f"{_faixa(r['minimo'], r['maximo'])} ({_num(r['mediana'])})",
                       pct(float(r["ausente_treino"])), _faixa(r["teste_minimo"], r["teste_maximo"]),
                       pct(float(r["teste_fora_da_faixa_do_treino"]))] for r in var])
    parametros = tabela(["coluna do modelo", "se ausente, recebe", "média", "desvio-padrão",
                         "peso por 1 desvio (log-chance)", "contribuição no teste (log-chance)", "efeito"],
                        [[_coluna(r), _num(r["valor_se_ausente"]), _num(r["media_padronizacao"], 3),
                          _num(r["dp_padronizacao"], 3), _sinal(r["coef_log_chance_por_dp"]), _contribuicao(r),
                          str(r["efeito"])] for r in par])
    return definicoes, valores, parametros


def _data(texto: str) -> str:
    return pd.Timestamp(texto).strftime("%d/%m/%Y")


def _valores_tabelas(d: dict) -> dict[str, str]:
    t, valores = d["variaveis_resumo"]["tarefas"], {}
    for tarefa in ("M1", "M2"):
        k = tarefa.lower()
        valores[f"tab_var_def_{k}"], valores[f"tab_var_val_{k}"], valores[f"tab_var_par_{k}"] = tabelas_variaveis(d, tarefa)
        valores[f"b0_{k}"] = _sinal(t[tarefa]["intercepto"])
        valores[f"b0_{k}_p"] = pct(t[tarefa]["intercepto_como_probabilidade"])
    nao = d["variaveis_resumo"]["nao_vistas"]
    valores["lista_nao_vistas"] = "\n".join(f"- **{grupo}:** " + ", ".join(f"`{c}`" for c in colunas) + "."
                                            for grupo, colunas in nao.items())
    valores["fotos_treino_m2"] = " e ".join(_data(x) for x in t["M2"]["periodos"]["treino"])
    valores["foto_teste_m2"] = " e ".join(_data(x) for x in t["M2"]["periodos"]["teste"])
    return valores


def _valores_variaveis(d: dict) -> dict[str, str]:
    m1, m2 = _var(d, "M1").set_index("atributo"), _var(d, "M2").set_index("atributo")
    p1, p2 = _par(d, "M1").set_index("coluna"), _par(d, "M2").set_index("coluna")
    t = d["variaveis_resumo"]["tarefas"]
    r2 = t["M2"]["risco_no_teste"]
    indicadores = p1.loc[p1["papel"] != "variável", "contrib_teste_min"]
    return {**_valores_tabelas(d),
            "c_ant_max": _sinal(p1.loc["inadimplente_exercicio_anterior", "contrib_teste_max"]),
            "c_ant_min": _sinal(p1.loc["inadimplente_exercicio_anterior", "contrib_teste_min"]),
            "c_val_p05": _sinal(p1.loc["valor_relativo_anterior", "contrib_teste_p05"]),
            "c_val_p95": _sinal(p1.loc["valor_relativo_anterior", "contrib_teste_p95"]),
            "c_val_min": _sinal(p1.loc["valor_relativo_anterior", "contrib_teste_min"], 1),
            "auc_proxy": br(d["explicacao"]["proxies_de_renda"]["valor_relativo_anterior"]["auc_separa_q1_de_q5"], 3),
            "c_exe": _sinal(p1.loc["exercicios_anteriores", "contrib_teste_min"]),
            "fora_inad": pct(float(m1.loc["inadimplencias_anteriores", "teste_fora_da_faixa_do_treino"])),
            "max_inad_teste": _num(m1.loc["inadimplencias_anteriores", "teste_maximo"]),
            "c_inad_max": _sinal(p1.loc["inadimplencias_anteriores", "contrib_teste_max"]),
            "fora_deb": pct(float(m1.loc["debitos_abertos_t0", "teste_fora_da_faixa_do_treino"])),
            "var_ausente_m1": pct(float(m1.loc["inadimplente_exercicio_anterior", "ausente_treino"])),
            "aus_ant": _num(m1.loc["inadimplente_exercicio_anterior", "valor_se_ausente"]),
            "aus_val": _num(m1.loc["valor_relativo_anterior", "valor_se_ausente"]),
            "c_ind": _sinal(float(indicadores.iloc[0])),
            "c_m2": br(d["meta"]["modelos"]["M2"]["hiperparametros"]["modelo__C"], 1),
            "m2_p05": pct(r2["p05"]), "m2_p95": pct(r2["p95"]), "prev_treino_m2": pct(t["M2"]["prevalencia_treino"]),
            "c_vrc_min": _sinal(p2.loc["valor_relativo_credito", "contrib_teste_min"]),
            "fora_idade": pct(float(m2.loc["idade_divida_dias", "teste_fora_da_faixa_do_treino"])),
            "cart_variaveis": _variaveis_carteira(d),
            "var_m2_lista": ", ".join(f"`{a}`" for a in d["meta"]["modelos"]["M2"]["atributos"])}


# ------------------------------------------------------------------------- alternativa 3 (pacote v3)
def _vezes(grupos: pd.DataFrame, objeto: str) -> float:
    q = grupos.loc[(grupos["objeto"] == objeto) & (grupos["grupo"] == "quintil_renda")].set_index("valor")
    return float(q.loc["5", "taxa_selecao"] / q.loc["1", "taxa_selecao"])


def _f1_no_limiar(p: pd.DataFrame, limiar: float) -> float:
    marcado, positivo = p["y_prob"] >= limiar, p["y_real"] == 1
    return float(2 * (marcado & positivo).sum() / (marcado.sum() + positivo.sum()))


def _m1_v2_v3(d: dict) -> dict[str, Any]:
    """Seção 8 do Model Card: o M1 do v3 diante do v2 oficial (mesma ordem, limiar deslocado)."""
    q2 = d["grupos_v2"]
    q2 = q2.loc[(q2["objeto"] == "m1") & (q2["grupo"] == "quintil_renda")].set_index("valor")
    q3 = _g(d, "m1")
    n2, n3 = d["desempenho_v2"]["M1"]["no_limiar"], d["desempenho"]["M1"]["no_limiar"]
    p2, p3 = d["m2v_v2"]["M1"]["probabilidade"], d["m2v"]["M1"]["probabilidade"]
    lim2, lim3 = float(d["m2v_v2"]["M1"]["limiar"]), float(d["m2v"]["M1"]["limiar"])
    return {"n2": n2, "n3": n3, "ap2": p2["average_precision"], "ap3": p3["average_precision"],
            "roc2": p2["roc_auc"], "roc3": p3["roc_auc"], "lim2": lim2, "lim3": lim3,
            "lim2_pacote": float(d["desempenho_v2"]["M1"]["limiar"]),
            "f1v2": _f1_no_limiar(d["pred_m1_validacao"], lim2), "f1v3": _f1_no_limiar(d["pred_m1_validacao"], lim3),
            "marc2": int(n2["vp"] + n2["fp"]), "marc3": int(n3["vp"] + n3["fp"]),
            "fpr_q1_v2": float(q2.loc["1", "fpr"]), "fpr_q1_v3": float(q3.loc["1", "fpr"]),
            "vezes2": float(q2.loc["1", "taxa_selecao"] / q2.loc["5", "taxa_selecao"]),
            "vezes3": float(q3.loc["1", "taxa_selecao"] / q3.loc["5", "taxa_selecao"]),
            "coef_debitos": float(_par(d, "M1").set_index("coluna").loc["debitos_abertos_t0", "coef_log_chance_por_dp"])}


def premissas_v3(d: dict) -> dict[str, bool]:
    """O que o texto da alternativa 3 afirma sobre o M2 do v3, a fila, a sensibilidade e a conciliação do E3."""
    m2q, s = _g(d, "m2"), {r["versao"]: r for r in d["sensibilidade_v3"]["resultados"]}
    a = d["manifesto"]["protecao"]["iptu_social"]
    c = _m1_v2_v3(d)
    return {
        "v3 (seção 8): M1 com a mesma ordem do v2 (±0,001 de AP e de ROC-AUC; AP igual na 3ª casa)":
            abs(c["ap3"] - c["ap2"]) < 0.001 and abs(c["roc3"] - c["roc2"]) < 0.001 and br(c["ap3"], 3) == br(c["ap2"], 3),
        "v3 (seção 8): limiar do M1 abaixo do v2 e mais créditos marcados no teste":
            c["lim3"] < c["lim2"] and abs(c["lim2"] - c["lim2_pacote"]) < 1e-12 and c["marc3"] > c["marc2"],
        "v3 (seção 8): recall sobe, precisão e MCC caem em relação ao v2":
            c["n3"]["recall"] > c["n2"]["recall"] and c["n3"]["precisao"] < c["n2"]["precisao"]
            and c["n3"]["mcc"] < c["n2"]["mcc"],
        "v3 (seção 8): F1 da validação quase plano entre os dois limiares, maior no do v3":
            0 <= c["f1v3"] - c["f1v2"] < 0.001,
        "v3 (seção 8): falsos positivos do Q1 e razão Q1/Q5 de marcados sobem em relação ao v2":
            c["fpr_q1_v3"] > c["fpr_q1_v2"] and c["vezes3"] > c["vezes2"],
        "v3 (seção 8): peso de debitos_abertos_t0 negativo e quase nulo": -0.01 < c["coef_debitos"] < 0,
        "v3: M2 marca mais o Q5 que o Q1, com razão de paridade abaixo de 0,8":
            m2q.loc["5", "taxa_selecao"] > m2q.loc["1", "taxa_selecao"]
            and d["resumo"]["m2"]["quintil_renda"]["taxa_selecao"]["razao"] < 0.8,
        "v3: fila mais concentrada no Q5 do que no v2": _vezes(d["grupos"], "lista_teste") > _vezes(d["grupos_v2"], "lista_teste"),
        "v3: sem o atributo de desocupação, o M2 perde mais de 0,01 de AUC":
            abs(s["completo"]["roc_auc"] - d["m2v"]["M2"]["probabilidade"]["roc_auc"]) < 1e-9
            and s["sem_desocupacao"]["roc_auc"] < s["completo"]["roc_auc"] - 0.01,
        "v3: M1 igual ao do v2 (±0,001 de AP)": abs(d["m2v"]["M1"]["probabilidade"]["average_precision"]
                                                  - d["m2v_v2"]["M1"]["probabilidade"]["average_precision"]) < 0.001,
        "v3: carteira cobrável + protegida = dívida ativa da base v3 no corte":
            a["m2_carteira_cobravel"] + a["m2_carteira_protegida_nao_pontuada"] == d["base_v3"]["situacoes"]["v3"]["DIVIDA_ATIVA"]
            and d["manifesto"]["m2"]["creditos"] == a["m2_carteira_cobravel"],
        "v3: no M2, a prevalência do Q5 é maior que a do Q1": m2q.loc["5", "prevalencia"] > m2q.loc["1", "prevalencia"],
        "v3: quitar débitos aumenta a log-chance e não leva o exemplo abaixo do limiar":
            d["explicacao"]["casos"]["exemplo"]["carta"]["contrafactual"][0]["efeito_por_unidade"] < 0
            and not d["explicacao"]["casos"]["exemplo"]["carta"]["contrafactual"][0]["possivel"],
        "v3: rótulo do M1 inalterado e λ igual ao do anexo B": bool(d["base_v3"]["rotulo_m1_inalterado"])
        and abs(d["base_v3"]["lambda"] - d["cenarios"]["calibracao_lambda"]["0.3"]["lam"]) < 1e-9,
    }


def _valores_v3(d: dict) -> dict[str, str]:
    m2q, s = _g(d, "m2"), {r["versao"]: r for r in d["sensibilidade_v3"]["resultados"]}
    v, p = _var(d, "M2").set_index("atributo"), _par(d, "M2").set_index("coluna")
    r2 = d["desempenho"]["M2"]
    regra, base = d["base_v3"]["regra"], d["base_v3"]
    c = _m1_v2_v3(d)
    secao8 = {"s8_ap_v2": br(c["ap2"], 3), "s8_limiar_v2": br(c["lim2"], 3),
              "s8_f1_val_v2": br(c["f1v2"], 4), "s8_f1_val_v3": br(c["f1v3"], 4),
              "s8_marcados_v2": mil(c["marc2"]), "s8_marcados_v3": mil(c["marc3"]),
              "s8_marcados_dif": mil(c["marc3"] - c["marc2"]),
              "s8_rec_v2": pct(c["n2"]["recall"]), "s8_prec_v2": pct(c["n2"]["precisao"]),
              "s8_mcc_v2": br(c["n2"]["mcc"], 3), "s8_mcc_v3": br(c["n3"]["mcc"], 3),
              "s8_fpr_q1_v2": pct(c["fpr_q1_v2"]), "s8_fpr_q1_v3": pct(c["fpr_q1_v3"]),
              "s8_vezes_v2": br(c["vezes2"], 1), "s8_vezes_v3": br(c["vezes3"], 1),
              "s8_coef_debitos": _sinal(c["coef_debitos"], 4)}
    return {**secao8, "roc_m2_ic": f"{br(r2['ic95']['roc_auc']['ic95'][0], 3)}–{br(r2['ic95']['roc_auc']['ic95'][1], 3)}",
            "roc_m2_v2": br(d["m2v_v2"]["M2"]["probabilidade"]["roc_auc"], 3),
            "m2_ganho_brier": pct(d["m2v"]["M2"]["probabilidade"]["ganho_brier_sobre_constante"]),
            "roc_sem_desoc": br(s["sem_desocupacao"]["roc_auc"], 3),
            "m2_sel_q5": pct(float(m2q.loc["5", "taxa_selecao"])), "m2_sel_q1": pct(float(m2q.loc["1", "taxa_selecao"])),
            "vezes_lista_v2": br(_vezes(d["grupos_v2"], "lista_teste"), 1),
            "lista_spearman_v2": br(d["lista_v2"]["spearman_valor_esperado_vs_principal"], 4),
            "desemp_prec_m2": pct(r2["no_limiar"]["precisao"]), "desemp_prev_m2": pct(r2["no_limiar"]["prevalencia"]),
            "c_desoc": _sinal(p.loc["imovel_desocupado", "coef_log_chance_por_dp"]),
            "c_idade": _sinal(p.loc["idade_divida_dias", "coef_log_chance_por_dp"]),
            "idade_min": mil(v.loc["idade_divida_dias", "minimo"]), "idade_max": mil(v.loc["idade_divida_dias", "maximo"]),
            "idade_teste_max": mil(v.loc["idade_divida_dias", "teste_maximo"]),
            "var_m2_lista_v2": ", ".join(f"`{x}`" for x in d["meta_v2"]["modelos"]["M2"]["atributos"]),
            "carteira_divida_ativa": mil(base["situacoes"]["v3"]["DIVIDA_ATIVA"]),
            "v3_pi": br(regra["pi_medio"], 2), "v3_lambda": br(base["lambda"], 3),
            "v3_mediana_anos": br(base["mediana_pagamento_anos"], 1),
            "v3_desocupados": mil(base["desocupacao"]["desocupados"]), "v3_desocupados_pct": pct(base["desocupacao"]["fracao"]),
            "v3_pagas_v2": mil(base["pagas_depois_da_inscricao"]["v2"]), "v3_pagas_v3": mil(base["pagas_depois_da_inscricao"]["v3"]),
            "v3_inscritas": mil(base["dividas_inscritas"]), "prev_m2_v3": pct(d["m2v"]["M2"]["probabilidade"]["media_observada"])}


# ---------------------------------------------------------------------- anexo C: dimensões de treino (zip)
REF_V2 = "atributos do pacote (referência)"
QUADRA_ANT = "inadimplência da quadra no ano anterior"
TODAS_ZIP = "todas as dimensões do Censo e da quadra"
CTRL_Z = "controle: renda usada pelo simulador (z_renda)"
CTRL_ZC = "controle: z_renda + todas as dimensões do Censo e da quadra"
NAO_INDIVIDUAIS = {REF_V2, QUADRA_ANT, TODAS_ZIP, CTRL_Z, CTRL_ZC, "uso da quadra (GeoPalmas)", "renda_media"}


def _dc(d: dict, tarefa: str) -> pd.DataFrame:
    t = d["dim_carteira"]
    return t.loc[t["tarefa"] == tarefa].reset_index(drop=True)


def _dg(d: dict, tarefa: str) -> pd.DataFrame:
    t = d["dim_grupos"]
    return t.loc[t["tarefa"] == tarefa].set_index("grupo")


def _dp(d: dict, tarefa: str) -> pd.DataFrame:
    t = d["dim_projeto"]
    return t.loc[t["tarefa"] == tarefa].set_index("dimensao")


def tabela_dim_carteira(d: dict, tarefa: str) -> str:
    linhas = []
    for r in _registros(_dc(d, tarefa)):
        queda = float(r["queda_auc_permutacao"])
        linhas.append([f"`{r['dimensao']}`", str(r["onde_existe"]), str(r["no_zip"]),
                       "sim" if bool(r["uso_permitido"]) else "não", br(float(r["roc_auc"]), 3), _n3s(r["mcc"]),
                       "—" if pd.isna(queda) else _n3s(queda)])
    return tabela(["dimensão", "onde o dado existe", "no zip?", "uso permitido?", "AUC sozinha", "MCC sozinha",
                   "queda de AUC ao permutar"], linhas)


def tabela_dim_grupos(d: dict, tarefa: str) -> str:
    linhas = [[nome, mil(r["dimensoes"]), br(r["roc_auc"], 3), br(r["average_precision"], 3), br(r["f1"], 3),
               _n3s(r["mcc"]), mil(r["vp"]), mil(r["fp"]), mil(r["fn"]), mil(r["vn"])]
              for nome, r in _dg(d, tarefa).iterrows()]
    return tabela(["grupo de dimensões", "dimensões", "AUC", "AP", "F1", "MCC", "VP", "FP", "FN", "VN"], linhas)


def tabela_dim_projeto(d: dict) -> str:
    m1, m2 = _dp(d, "M1"), _dp(d, "M2")
    base = float(m1.loc[REF_V2, "roc_auc"])
    linhas = []
    for nome, r in m1.iterrows():
        nome = str(nome)
        variacao = "" if nome == REF_V2 else f" ({_sinal(float(r['roc_auc']) - base, 4)})"
        rotulo = nome if nome in NAO_INDIVIDUAIS - {"renda_media"} else f"`{nome}`"
        linhas.append([rotulo, str(r["fonte"]), pct(float(r["teste_sem_dado"])), br(float(r["roc_auc"]), 4) + variacao,
                       br(float(r["average_precision"]), 4), _n3s(r["mcc"]), br(float(m2.loc[nome, "roc_auc"]), 4)])
    return tabela(["dimensão acrescentada", "fonte", "teste sem o dado", "M1: AUC (variação)", "M1: AP", "M1: MCC",
                   "M2: AUC"], linhas)


def tabela_series(d: dict) -> str:
    linhas = [[str(int(r["ano"])), br(float(r["arrecadado"]) / 1e6, 1), br(float(r["orcado"]) / 1e6, 1),
               pct(float(r["realizacao_do_orcado"])), pct(float(r["parcela_ate_marco"])),
               pct(float(r["parcela_divida_ativa"]))] for r in _registros(d["dim_series"])]
    return tabela(["ano", "IPTU arrecadado (R$ milhões)", "orçado (R$ milhões)", "arrecadado ÷ orçado",
                   "arrecadado até março", "parcela da dívida ativa"], linhas)


def _censo_individuais(t: pd.DataFrame) -> pd.DataFrame:
    return t.loc[[i for i in t.index if i not in NAO_INDIVIDUAIS]]


def premissas_dimensoes(d: dict) -> dict[str, bool]:
    """Cada frase do anexo C bate com os resultados de scripts/analisar_dimensoes_m1_m2.py."""
    g1, g2, p1, p2 = _dg(d, "M1"), _dg(d, "M2"), _dp(d, "M1"), _dp(d, "M2")
    zipg, hist = "o que o zip fornece (setor, renda, distância)", "histórico de pagamento e dívida"
    perm, proib = "cadastro + histórico (todas as permitidas)", "todas, com as proibidas"
    c1, c2 = _dc(d, "M1").set_index("dimensao"), _dc(d, "M2").set_index("dimensao")
    censo = _censo_individuais(p1)
    serie = d["dim_series"].set_index("ano")
    return {
        "C: o que o zip fornece quase não prevê (AUC < 0,62 e 0,55; MCC perto de zero)":
            g1.loc[zipg, "roc_auc"] < 0.62 and g2.loc[zipg, "roc_auc"] < 0.55
            and max(abs(g1.loc[zipg, "mcc"]), abs(g2.loc[zipg, "mcc"])) < 0.05,
        "C: com o zip, o limiar marca quase todos": g1.loc[zipg, "vn"] < 0.01 * g1.loc[zipg, ["vp", "fp", "fn", "vn"]].sum(),
        "C: o histórico carrega o sinal": min(g1.loc[hist, "roc_auc"], g2.loc[hist, "roc_auc"]) > 0.65,
        "C: os proibidos quase nada acrescentam": max(abs(g1.loc[proib, "roc_auc"] - g1.loc[perm, "roc_auc"]),
                                                     abs(g2.loc[proib, "roc_auc"] - g2.loc[perm, "roc_auc"])) < 0.01,
        "C: exercícios lidera o M1 e tempo de inadimplência lidera o M2":
            c1["queda_auc_permutacao"].idxmax() == "exercicios_inadimplentes_5a"
            and c2["queda_auc_permutacao"].idxmax() == "tempo_inadimplencia_dias"
            and c1["roc_auc"].idxmax() == "exercicios_inadimplentes_5a" and c2["roc_auc"].idxmax() == "tempo_inadimplencia_dias",
        "C: nenhuma dimensão do Censo sobe o M1 em 0,02 de AUC":
            float(censo["roc_auc"].max()) - float(p1.loc[REF_V2, "roc_auc"]) < 0.02,
        "C: o Censo não passa da renda do simulador e nada acrescenta a ela":
            float(p1.loc[TODAS_ZIP, "roc_auc"]) <= float(p1.loc[CTRL_Z, "roc_auc"]) + 0.001
            and float(p1.loc[CTRL_ZC, "roc_auc"]) - float(p1.loc[CTRL_Z, "roc_auc"]) < 0.002,
        "C: a inadimplência da quadra é a melhor dimensão não circular":
            float(p1.loc[QUADRA_ANT, "roc_auc"]) > float(censo["roc_auc"].max())
            and float(p1.loc[QUADRA_ANT, "roc_auc"]) - float(p1.loc[REF_V2, "roc_auc"]) > 0.01
            and float(p1.loc[QUADRA_ANT, "mcc"]) == float(p1["mcc"].max()),
        "C: no M2 do v3, nenhuma dimensão muda a AUC em mais de 0,005":
            float((p2["roc_auc"] - float(p2.loc[REF_V2, "roc_auc"])).abs().max()) < 0.005,
        "C: a parcela da dívida ativa no IPTU caiu de mais de 40% (2019) para menos de 20% (2024–2025)":
            serie.loc[2019, "parcela_divida_ativa"] > 0.4 and max(serie.loc[2024, "parcela_divida_ativa"],
                                                                 serie.loc[2025, "parcela_divida_ativa"]) < 0.2,
    }


def _valores_dimensoes(d: dict) -> dict[str, str]:
    g1, g2, p1, p2 = _dg(d, "M1"), _dg(d, "M2"), _dp(d, "M1"), _dp(d, "M2")
    zipg, hist, perm = ("o que o zip fornece (setor, renda, distância)", "histórico de pagamento e dívida",
                        "cadastro + histórico (todas as permitidas)")
    c1, c2 = _dc(d, "M1").set_index("dimensao"), _dc(d, "M2").set_index("dimensao")
    censo = _censo_individuais(p1)
    melhor = str(censo["roc_auc"].idxmax())
    serie, proc = d["dim_series"].set_index("ano"), d["censo_dom"]
    n1 = int(g1.loc[zipg, ["vp", "fp", "fn", "vn"]].sum())
    return {"tab_dim_c_m1": tabela_dim_carteira(d, "M1"), "tab_dim_c_m2": tabela_dim_carteira(d, "M2"),
            "tab_dim_g_m1": tabela_dim_grupos(d, "M1"), "tab_dim_g_m2": tabela_dim_grupos(d, "M2"),
            "tab_dim_projeto": tabela_dim_projeto(d), "tab_series": tabela_series(d),
            "dim_setores": mil(proc["arquivos"]["domicilio1"]["setores"]),
            "dim_sigilosas": mil(sum(a["celulas_sigilosas"] for a in proc["arquivos"].values())),
            "dim_sem_banheiros": pct(float(p1.loc["prop_tres_banheiros", "teste_sem_dado"])),
            "dim_sem_esgoto": pct(float(p1.loc["prop_esgoto_rede", "teste_sem_dado"])),
            "dim_n_m1": mil(n1), "dim_n_m2": mil(int(g2.loc[zipg, ["vp", "fp", "fn", "vn"]].sum())),
            "dim_auc_zip_m1": br(g1.loc[zipg, "roc_auc"], 3), "dim_auc_zip_m2": br(g2.loc[zipg, "roc_auc"], 3),
            "dim_vn_zip_m1": mil(g1.loc[zipg, "vn"]), "dim_mcc_zip_m1": _n3s(g1.loc[zipg, "mcc"]),
            "dim_auc_hist_m1": br(g1.loc[hist, "roc_auc"], 3), "dim_auc_hist_m2": br(g2.loc[hist, "roc_auc"], 3),
            "dim_mcc_hist_m1": _n3s(g1.loc[hist, "mcc"]), "dim_mcc_hist_m2": _n3s(g2.loc[hist, "mcc"]),
            "dim_auc_perm_m1": br(g1.loc[perm, "roc_auc"], 3), "dim_auc_perm_m2": br(g2.loc[perm, "roc_auc"], 3),
            "dim_auc_exerc": br(c1.loc["exercicios_inadimplentes_5a", "roc_auc"], 3),
            "dim_queda_exerc": _n3s(c1.loc["exercicios_inadimplentes_5a", "queda_auc_permutacao"]),
            "dim_auc_tempo": br(c2.loc["tempo_inadimplencia_dias", "roc_auc"], 3),
            "dim_queda_tempo": _n3s(c2.loc["tempo_inadimplencia_dias", "queda_auc_permutacao"]),
            "dim_auc_aliquota": br(c1.loc["aliquota_efetiva", "roc_auc"], 3),
            "dim_ref_m1": br(p1.loc[REF_V2, "roc_auc"], 3), "dim_melhor_censo": f"`{melhor}`",
            "dim_auc_melhor": br(p1.loc[melhor, "roc_auc"], 3), "dim_auc_renda": br(p1.loc["renda_media", "roc_auc"], 3),
            "dim_auc_todas": br(p1.loc[TODAS_ZIP, "roc_auc"], 3), "dim_auc_z": br(p1.loc[CTRL_Z, "roc_auc"], 3),
            "dim_auc_zc": br(p1.loc[CTRL_ZC, "roc_auc"], 4), "dim_auc_z4": br(p1.loc[CTRL_Z, "roc_auc"], 4),
            "dim_auc_quadra": br(p1.loc[QUADRA_ANT, "roc_auc"], 3), "dim_mcc_quadra": _n3s(p1.loc[QUADRA_ANT, "mcc"]),
            "dim_mcc_ref": _n3s(p1.loc[REF_V2, "mcc"]),
            "dim_m2_min": br(p2["roc_auc"].min(), 3), "dim_m2_max": br(p2["roc_auc"].max(), 3),
            "dim_da_2019": pct(serie.loc[2019, "parcela_divida_ativa"]),
            "dim_da_2025": pct(serie.loc[2025, "parcela_divida_ativa"]),
            "dim_real_min": pct(serie["realizacao_do_orcado"].min()), "dim_real_max": pct(serie["realizacao_do_orcado"].max())}


# ------------------------------------------------------------------------------- desempenho no teste (seção 8)
ROTULOS_CONFUSAO = {
    "M1": ("inadimplente (marcado)", "paga (não marcado)", "não pagou até o vencimento", "pagou até o vencimento"),
    "M2": ("paga em 365 dias (marcado)", "não paga (não marcado)", "pagou em 365 dias", "não pagou em 365 dias")}
# chave, rótulo, o que mede, formato, referência sem modelo (de onde vem o valor)
MEDIDAS_TABELA = [
    ("roc_auc", "ROC-AUC", "chance de um positivo receber escore maior que um negativo", "n3", "acaso"),
    ("average_precision", "AP (precisão média)", "qualidade da lista ordenada pelo escore", "n3", "ordem ao acaso"),
    ("brier", "Brier", "erro quadrático da probabilidade (menor é melhor)", "n4", "prever a média do treino"),
    ("log_loss", "log loss", "erro logarítmico da probabilidade (menor é melhor)", "n3", "prever a média do treino"),
    ("taxa_prevista_positiva", "marcados", "parcela dos créditos marcados como positivos", "p", None),
    ("acuracia", "acurácia", "acertos sobre o total", "p", "não marcar ninguém"),
    ("acuracia_balanceada", "acurácia balanceada", "média entre recall e especificidade", "p", "marcar todos"),
    ("precisao", "precisão", "dos marcados, quantos eram positivos", "p", "marcar todos"),
    ("recall", "recall (sensibilidade)", "dos positivos, quantos foram marcados", "p", None),
    ("especificidade", "especificidade", "dos negativos, quantos ficaram sem marca", "p", None),
    ("valor_preditivo_negativo", "valor preditivo negativo", "dos não marcados, quantos eram negativos", "p",
     "não marcar ninguém"),
    ("f1", "F1", "média harmônica entre precisão e recall", "n3", "marcar todos"),
    ("mcc", "MCC", "correlação entre previsto e real (de −1 a +1; 0 = acaso)", "n3", "marcar todos"),
]


def _n3s(x: float) -> str:
    return ("−" if x < 0 else "") + br(abs(float(x)), 3)


FORMATOS = {"n3": _n3s, "n4": lambda x: br(float(x), 4), "p": lambda x: pct(float(x))}


def tabela_confusao(d: dict, tarefa: str) -> str:
    r = d["desempenho"][tarefa]["no_limiar"]
    marcado, nao_marcado, real_pos, real_neg = ROTULOS_CONFUSAO[tarefa]
    vp, fp, fn, vn = r["vp"], r["fp"], r["fn"], r["vn"]
    return tabela([f"{tarefa} · limiar {br(r['limiar'], 3)}", f"previsto: {marcado}", f"previsto: {nao_marcado}",
                   "total"],
                  [[f"real: {real_pos}", f"{mil(vp)} (VP)", f"{mil(fn)} (FN)", mil(vp + fn)],
                   [f"real: {real_neg}", f"{mil(fp)} (FP)", f"{mil(vn)} (VN)", mil(fp + vn)],
                   ["total", mil(vp + fp), mil(fn + vn), mil(r["n"])]])


def _medida(r: dict, chave: str) -> float:
    return float(r["no_limiar"][chave] if chave in r["no_limiar"] else r["probabilidade"][chave])


def _com_ic(r: dict, chave: str, formato: str) -> str:
    f, ic = FORMATOS[formato], r["ic95"].get(chave)
    return f(_medida(r, chave)) + (f" ({f(ic['ic95'][0])} a {f(ic['ic95'][1])})" if ic else "")


def _sem_modelo(r: dict, chave: str, como: str) -> float:
    s = r["sem_modelo"]
    fonte = {"acaso": {"roc_auc": 0.5}, "ordem ao acaso": {"average_precision": r["no_limiar"]["prevalencia"]},
             "prever a média do treino": s["constante"], "não marcar ninguém": s["marcar_ninguem"],
             "marcar todos": s["marcar_todos"]}[como]
    return float(fonte[chave])


def tabela_desempenho(d: dict) -> str:
    r1, r2 = d["desempenho"]["M1"], d["desempenho"]["M2"]
    linhas = []
    for chave, rotulo, mede, formato, como in MEDIDAS_TABELA:
        f = FORMATOS[formato]
        ref = "—" if como is None else f"{f(_sem_modelo(r1, chave, como))} / {f(_sem_modelo(r2, chave, como))} ({como})"
        linhas.append([rotulo, mede, _com_ic(r1, chave, formato), _com_ic(r2, chave, formato), ref])
    return tabela(["medida", "o que mede", "M1 (IC 95%)", "M2 (IC 95%)", "sem modelo: M1 / M2"], linhas)


def premissas_desempenho(d: dict) -> dict[str, bool]:
    """Cada frase da seção 8 sobre a matriz de confusão bate com os números recalculados e com o pacote."""
    r1, r2 = d["desempenho"]["M1"], d["desempenho"]["M2"]
    a1, a2 = r1["no_limiar"], r2["no_limiar"]
    pacote = {"M1": d["m2v"]["M1"]["classificacao"], "M2": d["m2v"]["M2"]["classificacao"]}
    return {
        "desempenho recalculado reproduz o pacote (matriz e IC da métrica principal)":
            all(all(r["conferencia"].values()) for r in (r1, r2))
            and all(d["desempenho"][t]["no_limiar"][k] == pacote[t][k] for t in pacote for k in ("vp", "fp", "fn", "vn")),
        "M1: acurácia engana sozinha, mas o modelo supera não marcar ninguém":
            0.6 < r1["sem_modelo"]["marcar_ninguem"]["acuracia"] < a1["acuracia"],
        "M1: MCC bem acima do acaso e longe do perfeito": r1["ic95"]["mcc"]["ic95"][0] > 0.2 and a1["mcc"] < 0.6,
        "M2: marca cerca de um quarto da carteira": 0.2 < a2["taxa_prevista_positiva"] < 0.3,
        "M2: precisão acima da prevalência e F1 acima de marcar todos":
            a2["precisao"] > a2["prevalencia"] and a2["f1"] > r2["sem_modelo"]["marcar_todos"]["f1"],
        "M2: MCC pequeno, com intervalo inteiro acima de zero": 0 < r2["ic95"]["mcc"]["ic95"][0] and a2["mcc"] < 0.2,
        "M2: acurácia abaixo de não marcar ninguém": a2["acuracia"] < r2["sem_modelo"]["marcar_ninguem"]["acuracia"],
    }


def _intervalo(r: dict, chave: str) -> str:
    baixo, alto = r["ic95"][chave]["ic95"]
    return f"de {_n3s(baixo)} a {_n3s(alto)}"


def _valores_desempenho(d: dict) -> dict[str, str]:
    r1, r2 = d["desempenho"]["M1"], d["desempenho"]["M2"]
    a1, a2 = r1["no_limiar"], r2["no_limiar"]
    return {"tab_confusao_m1": tabela_confusao(d, "M1"), "tab_confusao_m2": tabela_confusao(d, "M2"),
            "tab_desempenho": tabela_desempenho(d), "desemp_reamostras": mil(d["desempenho"]["reamostras_bootstrap"]),
            "desemp_acc_m1": pct(a1["acuracia"]), "desemp_ninguem_m1": pct(r1["sem_modelo"]["marcar_ninguem"]["acuracia"]),
            "desemp_mcc_m1": _n3s(a1["mcc"]), "desemp_mcc_m1_ic": _intervalo(r1, "mcc"),
            "desemp_bal_m1": pct(a1["acuracia_balanceada"]), "desemp_fp_m1": mil(a1["fp"]),
            "desemp_fpr_m1": pct(a1["taxa_falsos_positivos"]), "desemp_fn_m1": mil(a1["fn"]),
            "desemp_fnr_m1": pct(a1["taxa_falsos_negativos"]), "desemp_marcados_m2": pct(a2["taxa_prevista_positiva"]),
            "desemp_recall_m2": pct(a2["recall"]), "desemp_f1_m2": _n3s(a2["f1"]),
            "desemp_f1_todos_m2": _n3s(r2["sem_modelo"]["marcar_todos"]["f1"]), "desemp_mcc_m2": _n3s(a2["mcc"]),
            "desemp_mcc_m2_ic": _intervalo(r2, "mcc"), "desemp_bal_m2": pct(a2["acuracia_balanceada"]),
            "desemp_acc_m2": pct(a2["acuracia"]), "desemp_ninguem_m2": pct(r2["sem_modelo"]["marcar_ninguem"]["acuracia"])}


def _variaveis_carteira(d: dict) -> str:
    m = d["carteira"]["modelos"]
    permitidos = m["recuperacao_permitidos"]["atributos"]
    extras = [a for a in m["recuperacao_com_proibidos"]["atributos"] if a not in permitidos]
    return tabela(["modelo", "variáveis de entrada"],
                  [["só atributos permitidos (os dois alvos)", ", ".join(f"`{a}`" for a in permitidos)
                    + " (tipo do imóvel em variáveis indicadoras)"],
                   ["com os proibidos (só para comparação)", "as anteriores + " + ", ".join(f"`{a}`" for a in extras)]])


def _viaveis(d: dict) -> list[dict]:
    return [f for f in d["cenarios"]["faixa_viavel_pi"] if f["viavel"]]


def premissas_anexo(d: dict) -> dict[str, bool]:
    """O que o anexo B afirma em palavras sobre o cenário de recuperação e a carteira da coordenação."""
    c, faixa, viaveis = d["cenarios"]["cenarios"], d["cenarios"]["faixa_viavel_pi"], _viaveis(d)
    pis = [f["pi"] for f in faixa]
    indices = [pis.index(f["pi"]) for f in viaveis]
    cart, corr = d["carteira"], d["correlacoes"]
    rec_t = corr.loc[corr["alvo"] == "divida_recuperada_12m"].reset_index(drop=True)
    notif = rec_t.loc[rec_t["atributo"] == "qtd_notificacoes", "valida"].iloc[0]
    m = cart["modelos"]
    return {
        "anexo: o fluxo de recebimentos não identifica a regra": d["calibracao"]["identificado"] is False,
        "anexo: faixa viável de π contínua e não vazia": bool(viaveis) and indices == list(range(indices[0], indices[-1] + 1)),
        "anexo: abaixo da faixa nem pagador instantâneo basta": all(f["lambda"] >= 19.9 for f in faixa[:indices[0]]),
        "anexo: acima da faixa o pagador passaria de 5 anos": all(abs(f["mediana_pagamento_anos"] - 5) < 0.01
                                                                  for f in faixa[indices[-1] + 1:]),
        "anexo: faixa entre um quarto e um terço": 0.2 <= viaveis[0]["pi"] and viaveis[-1]["pi"] <= 0.4,
        "anexo: só a estrutura já dá sinal ao M2": c[0]["supera_referencia"] and c[0]["roc_auc"] > 0.52,
        "anexo: heterogeneidade forte acima da moderada": c[4]["roc_auc"] > c[2]["roc_auc"],
        "anexo: todos os cenários com sinal": all(x["supera_referencia"] for x in c),
        "anexo: a fila segue concentrada no Q5": all(x["fila_q5"] > x["fila_q1"] for x in c),
        "anexo: M2 com sinal reduz a dependência do valor": all(x["spearman_fila_principal"]
                                                               < d["lista_v2"]["spearman_valor_esperado_vs_principal"]
                                                               for x in c),
        "anexo: carteira sem violações": sum(cart["qualidade"]["violacoes_de_consistencia"].values()) == 0,
        "anexo: carteira idêntica à da PoC": d["carteira_proc"]["conteudo_identico_ao_da_poc"] is True,
        "anexo: idade da inadimplência é a correlação mais forte da recuperação":
            rec_t.loc[0, "atributo"] == "tempo_inadimplencia_dias" and rec_t.loc[0, "spearman"] < 0,
        "anexo: notificações não válidas para a recuperação": not bool(notif),
        "anexo: proibidos quase não mudam": abs(m["inadimplencia_com_proibidos"]["roc_auc"]
                                                - m["inadimplencia_permitidos"]["roc_auc"]) < 0.01
        and abs(m["recuperacao_com_proibidos"]["roc_auc"] - m["recuperacao_permitidos"]["roc_auc"]) < 0.01,
        "anexo: modelos da carteira com sinal": m["inadimplencia_permitidos"]["roc_auc"] > 0.6
        and m["recuperacao_permitidos"]["roc_auc"] > 0.6,
    }


# ------------------------------------------------------------------------------------------------- tabelas
def _ic(linha: pd.Series, coluna: str) -> str:
    return f"{pct(linha[coluna])} ({br(100 * linha[coluna + '_ic_inf'], 1)}–{br(100 * linha[coluna + '_ic_sup'], 1)})"


def tabela_grupos(t: pd.DataFrame, rotulo: str, com_erros: bool = True) -> str:
    cab = [rotulo, "créditos", "prevalência", "marcados (IC 95%)"]
    cab += ["recall (IC 95%)", "falsos positivos (IC 95%)"] if com_erros else []
    linhas = []
    for valor, r in t.iterrows():
        linha = [str(valor), mil(r["n"]), pct(r["prevalencia"]), _ic(r, "taxa_selecao")]
        linha += [_ic(r, "tpr"), _ic(r, "fpr")] if com_erros else []
        linhas.append(linha)
    return tabela(cab, linhas)


def tabela_resumo(d: dict) -> str:
    nomes = {"m1": "M1 (limiar do pacote)", "lista_teste": "Fila de cobrança (teste)", "m2": "M2 (limiar do pacote)"}
    linhas = []
    for objeto, nome in nomes.items():
        for metrica, rot in (("taxa_selecao", "paridade demográfica"), ("tpr", "igualdade de oportunidade"),
                             ("fpr", "falsos positivos")):
            r = d["resumo"][objeto]["quintil_renda"][metrica]
            linhas.append([nome, rot, f"{br(100 * r['diferenca'], 1)} p.p. ({br(100 * r['diferenca_ic'][0], 1)}–"
                           f"{br(100 * r['diferenca_ic'][1], 1)})", f"{br(r['razao'], 3)} ({br(r['razao_ic'][0], 3)}–"
                           f"{br(r['razao_ic'][1], 3)})", f"Q{r['grupo_max']} / Q{r['grupo_min']}",
                           "sim" if r["alerta_quatro_quintos"] else "não"])
    return tabela(["objeto", "teste", "diferença máx − mín (IC 95%)", "razão mín/máx (IC 95%)", "maior / menor",
                   "abaixo de 0,8?"], linhas)


def tabela_mitigacao(d: dict) -> str:
    m = d["mitigacao"]
    linhas = []
    for nome, r in m["resumos"].items():
        g, s = r["globais"], r["resumo"]
        dec = next((x for x in m["decisoes"] if x["tecnica"] == nome), None)
        situacao = "referência" if dec is None else ("adotada" if dec["adotada"] else "não adotada")
        linhas.append([nome, pct(g["precisao"]), pct(g["recall"]), br(g["f1"], 3), pct(g["fpr"]),
                       f"{br(100 * s['fpr']['diferenca'], 1)} p.p.", br(s["fpr"]["razao"], 3),
                       f"{br(100 * s['tpr']['diferenca'], 1)} p.p.", situacao])
    return tabela(["regra de decisão", "precisão", "recall", "F1", "falsos positivos", "distância FP (máx − mín)",
                   "razão FP", "distância de recall", "critério pré-registrado"], linhas)


def tabela_importancia(d: dict) -> str:
    rot = {"inadimplente_exercicio_anterior": "IPTU do ano anterior sem pagamento",
           "inadimplencias_anteriores": "nº de IPTUs anteriores sem pagamento",
           "exercicios_anteriores": "nº de anos de histórico", "debitos_abertos_t0": "nº de débitos em aberto em 1º/jan",
           "valor_relativo_anterior": "valor do IPTU anterior / mediana"}
    phi, prox = d["explicacao"]["media_abs_phi"], d["explicacao"]["proxies_de_renda"]
    linhas = []
    for r in d["importancia"].itertuples():
        a = str(r.atributo)
        auc = prox[a]["auc_separa_q1_de_q5"]
        linhas.append([rot[a], br(float(r.queda_average_precision), 4), br(phi[a], 3), br(auc, 3)])
    return tabela(["fator", "queda da AP ao embaralhar (validação)", "|φ| médio no teste (log-chance)",
                   "AUC para separar Q1 de Q5"], linhas)


def tabela_sensibilidade(d: dict) -> str:
    s = d["sensibilidade"]
    linhas = []
    for taxa, g in s.groupby("taxa_alvo"):
        q = g.set_index("quintil_renda")
        linhas.append([pct(float(taxa), 1), mil(g["protegidos"].sum())] +
                      [pct(float(q.loc[k, "fracao_protegida"]), 1) for k in range(1, 6)] +
                      [pct(float(q.loc[1, "fracao_dos_protegidos"]), 1)])
    return tabela(["taxa-alvo", "imóveis protegidos", "Q1 protegido", "Q2", "Q3", "Q4", "Q5",
                   "parcela dos protegidos no Q1"], linhas)


def tabela_metricas(d: dict) -> str:
    v1, v2, v3 = d["m1v"]["M1"], d["m2v_v2"]["M1"], d["m2v"]["M1"]
    linhas = []
    for rot, chave, fonte in (("Average precision (AP)", "average_precision", "probabilidade"),
                              ("ROC-AUC", "roc_auc", "probabilidade"), ("Brier", "brier", "probabilidade"),
                              ("Precisão no limiar", "precisao", "classificacao"), ("Recall no limiar", "recall",
                                                                                     "classificacao"),
                              ("F1 no limiar", "f1", "classificacao"), ("Acurácia", "acuracia", "classificacao")):
        linhas.append([rot, br(v1[fonte][chave], 4), br(v2[fonte][chave], 4), br(v3[fonte][chave], 4)])
    return tabela(["métrica do M1 (teste de 2025)", "v1 (Sprint 4)", "v2 (Sprint 5, oficial)", "v3 (alternativa 3)"],
                  linhas)


# ------------------------------------------------------------------------------------------------- valores
def _valores_modelo(d: dict) -> dict[str, str]:
    meta, m = d["meta"], d["m2v"]
    m1, m2 = m["M1"], m["M2"]
    topo = next(t for t in m1["topo"] if abs(t["fracao"] - 0.10) < 1e-9)
    s = d["splits"]
    return {
        "versao": meta["versao_modelo"], "execucao": meta["execucao"], "commit": meta["codigo"]["commit"][:7],
        "sha_m1": meta["modelos"]["M1"]["sha256"][:12], "sha_m2": meta["modelos"]["M2"]["sha256"][:12],
        "protocolo_sha": meta["protocolo_sha256"][:12], "c_m1": br(meta["modelos"]["M1"]["hiperparametros"]["modelo__C"], 1),
        "limiar_m1": br(m1["limiar"], 3), "limiar_m1_pct": pct(m1["limiar"]), "limiar_m2": br(m2["limiar"], 3),
        "n_treino_m1": mil(s["M1"]["conjuntos"]["treino"]["n"]), "n_val_m1": mil(s["M1"]["conjuntos"]["validacao"]["n"]),
        "n_teste_m1": mil(s["M1"]["conjuntos"]["teste"]["n"]), "n_treino_m2": mil(s["M2"]["conjuntos"]["treino"]["n"]),
        "n_teste_m2": mil(s["M2"]["conjuntos"]["teste"]["n"]),
        "ap_m1": br(m1["probabilidade"]["average_precision"], 3),
        "ap_m1_ic": f"{br(m1['bootstrap_metrica_principal']['ic95'][0], 3)}–{br(m1['bootstrap_metrica_principal']['ic95'][1], 3)}",
        "roc_m1": br(m1["probabilidade"]["roc_auc"], 3), "brier_m1": br(m1["probabilidade"]["brier"], 4),
        "brier_ref_m1": br(m1["probabilidade"]["brier_referencia_constante"], 4),
        "prec_m1": pct(m1["classificacao"]["precisao"]), "rec_m1": pct(m1["classificacao"]["recall"]),
        "acc_m1": pct(m1["classificacao"]["acuracia"]), "prev_m1": pct(m1["classificacao"]["prevalencia"]),
        "marcados_m1": pct(m1["classificacao"]["taxa_prevista_positiva"]),
        "prec_topo10": pct(topo["precisao_topo"]), "ap_v1": br(d["m1v"]["M1"]["probabilidade"]["average_precision"], 3),
        "roc_v1": br(d["m1v"]["M1"]["probabilidade"]["roc_auc"], 3),
        "roc_m2": br(m2["probabilidade"]["roc_auc"], 3), "brier_m2": br(m2["probabilidade"]["brier"], 5),
        "brier_ref_m2": br(m2["probabilidade"]["brier_referencia_constante"], 5),
        "prev_m2": pct(m2["probabilidade"]["media_observada"]),
        "tabela_metricas": tabela_metricas(d),
    }


def _valores_equidade(d: dict) -> dict[str, str]:
    m1, lista, r = _g(d, "m1"), _g(d, "lista_teste"), d["resumo"]
    rq = r["m1"]["quintil_renda"]
    set_m1 = r["m1"]["cd_setor"]["dispersao"]
    lote = _g(d, "lista_lote")
    v: dict[str, str] = {
        "tabela_m1_quintis": tabela_grupos(m1, "quintil"), "tabela_m1_regioes": tabela_grupos(_g(d, "m1", "regiao"), "região"),
        "tabela_lista_quintis": tabela_grupos(lista, "quintil"), "tabela_resumo": tabela_resumo(d),
        "tabela_lote_quintis": tabela_grupos(lote, "quintil", com_erros=False),
        "razao_sel_m1": br(rq["taxa_selecao"]["razao"], 3),
        "razao_sel_m1_ic": f"{br(rq['taxa_selecao']['razao_ic'][0], 3)}–{br(rq['taxa_selecao']['razao_ic'][1], 3)}",
        "razao_fpr_m1": br(rq["fpr"]["razao"], 3), "razao_tpr_m1": br(rq["tpr"]["razao"], 3),
        "dif_sel_m1": f"{br(100 * rq['taxa_selecao']['diferenca'], 1)} pontos percentuais",
        "dif_fpr_m1": f"{br(100 * rq['fpr']['diferenca'], 1)} pontos percentuais",
        "dif_tpr_m1": f"{br(100 * rq['tpr']['diferenca'], 1)} pontos percentuais",
        "vezes_sel_m1": br(m1.loc["1", "taxa_selecao"] / m1.loc["5", "taxa_selecao"], 1),
        "vezes_fpr_m1": br(m1.loc["1", "fpr"] / m1.loc["5", "fpr"], 1),
        "vezes_lista": br(lista.loc["5", "taxa_selecao"] / lista.loc["1", "taxa_selecao"], 1),
        "vezes_lote": br(lote.loc["5", "taxa_selecao"] / lote.loc["1", "taxa_selecao"], 1),
        "setores_suporte": mil(set_m1["setores_com_suporte"]), "setores_sem_suporte": mil(set_m1["setores_sem_suporte"]),
        "setores_sel_p10": pct(set_m1["taxa_selecao"]["p10"]), "setores_sel_p90": pct(set_m1["taxa_selecao"]["p90"]),
        "setores_sel_acima": mil(set_m1["taxa_selecao"]["setores_acima_de_global_sobre_0_8"]),
        "setores_sel_abaixo": mil(set_m1["taxa_selecao"]["setores_abaixo_de_0_8_global"]),
        "setores_fpr_acima": mil(set_m1["fpr"]["setores_acima_de_global_sobre_0_8"]),
        "m2_sel": pct(r["m2"]["globais"]["taxa_selecao"]), "m2_razao": br(r["m2"]["quintil_renda"]["taxa_selecao"]["razao"], 3),
        "lista_spearman": br(d["lista"]["spearman_valor_esperado_vs_principal"], 4),
        "lista_var_score": pct(d["lista"]["fracao_variancia_score"], 2),
        "lista_score_p05": pct(d["lista"]["score_p05_p50_p95"][0]), "lista_score_p95": pct(d["lista"]["score_p05_p50_p95"][2]),
        "reamostras": mil(1000),
    }
    for q in QUINTIS:
        for col, nome in (("taxa_selecao", "sel"), ("tpr", "tpr"), ("fpr", "fpr"), ("prevalencia", "prev")):
            v[f"m1_{nome}_q{q}"] = pct(m1.loc[q, col])
            v[f"lista_{nome}_q{q}"] = pct(lista.loc[q, col])
        v[f"lote_sel_q{q}"] = pct(lote.loc[q, "taxa_selecao"])
    return v


def _valores_mitigacao(d: dict) -> dict[str, str]:
    m = d["mitigacao"]
    lim, rep = _decisao(d, "limiares"), _decisao(d, "reponder")
    cortes = m["limiares_por_quintil"]
    return {"tabela_mitigacao": tabela_mitigacao(d), "alvo_fpr": pct(m["alvo_fpr_validacao"]),
            "lim_reducao": pct(lim["reducao_diferenca_fp"]), "lim_perda_recall": br(100 * lim["perda_recall"], 1),
            "lim_perda_precisao": br(100 * lim["perda_precisao"], 1), "rep_reducao": pct(rep["reducao_diferenca_fp"]),
            "rep_perda_recall": br(100 * rep["perda_recall"], 1), "rep_ganho_precisao": br(-100 * rep["perda_precisao"], 1),
            "corte_q1": br(cortes["1"], 3), "corte_q5": br(cortes["5"], 3), "corte_rep": br(m["limiar_reponderacao"], 3),
            "ap_rep": br(m["average_precision_teste"]["reponderacao"], 3), "ap_v2": br(m["average_precision_teste"]["pacote"], 3),
            "peso_min": br(m["pesos"]["minimo"], 2), "peso_max": br(m["pesos"]["maximo"], 2)}


def _valores_explicacao(d: dict) -> dict[str, str]:
    e = d["explicacao"]
    ex, q5 = e["casos"]["exemplo"], e["casos"]["contraste_q5"]
    fat = ex["carta"]["fatores"]
    prox = e["proxies_de_renda"]
    contra = ex["carta"]["contrafactual"][0]
    v = {"fidelidade": f"{e['fidelidade_erro_maximo']:.1e}".replace(".", ","), "base_prob": pct(ex["carta"]["probabilidade_base"]),
         "ex_credito": str(ex["id_credito"]), "ex_imovel": str(ex["id_imovel"]), "ex_quintil": str(ex["quintil_renda"]),
         "ex_prob": pct(ex["carta"]["probabilidade"]), "ex_debitos": mil(ex["atributos"]["debitos_abertos_t0"]),
         "ex_inad_ant": mil(ex["atributos"]["inadimplencias_anteriores"]),
         "ex_valor_rel": br(ex["atributos"]["valor_relativo_anterior"], 3),
         "ex_valor_rel_pct": pct(ex["atributos"]["valor_relativo_anterior"]),
         "q5_credito": str(q5["id_credito"]), "q5_prob": pct(q5["carta"]["probabilidade"]),
         "q5_valor_rel": br(q5["atributos"]["valor_relativo_anterior"], 3),
         "cf_efeito": br(abs(contra["efeito_por_unidade"]), 4),
         "est_cos": br(ex["estabilidade"]["cosseno_minimo"], 4), "est_vizinhos": str(ex["estabilidade"]["vizinhos"]),
         "est_topo": pct(ex["estabilidade"]["fracao_mesmo_fator_principal"], 0),
         "tabela_importancia": tabela_importancia(d),
         "auc_valor_rel": br(prox["valor_relativo_anterior"]["auc_separa_q1_de_q5"], 3),
         "rho_valor_rel": br(prox["valor_relativo_anterior"]["spearman_com_quintil"], 2),
         "auc_inad": br(prox["inadimplencias_anteriores"]["auc_separa_q1_de_q5"], 3)}
    for k, f in enumerate(fat, start=1):
        v[f"f{k}_desc"] = f["descricao"]
        v[f"f{k}_phi"] = ("+" if f["contribuicao_log_chance"] > 0 else "−") + br(abs(f["contribuicao_log_chance"]), 2)
        v[f"f{k}_sem"] = pct(f["probabilidade_sem_este_fator"])
    return v


def _valores_iptu(d: dict) -> dict[str, str]:
    c, a, meta = d["cadastro"], d["manifesto"]["protecao"]["iptu_social"], d["meta"]["protecao_iptu_social"]
    cat = c["por_categoria"]
    q = {str(x["quintil_renda"]): x for x in c["por_quintil"]}
    v1_creditos = _json(RAIZ / "reports" / "sprint4" / "lote" / d["lote_v1"]["lote"] / "manifesto.json")["m2"]["creditos"]
    return {"benef": mil(c["beneficiarios"]), "universo": mil(c["imoveis_no_universo"]),
            "benef_pct": pct(c["beneficiarios"] / c["imoveis_no_universo"]), "taxa_alvo": pct(c["taxa_alvo"], 0),
            "semente_cadastro": str(c["semente"]), "cad_idoso": mil(cat["IDOSO_65_MAIS"]), "cad_apos": mil(cat["APOSENTADO"]),
            "cad_pens": mil(cat["PENSIONISTA"]), "cad_pcd": mil(cat["PESSOA_COM_DEFICIENCIA"]),
            "cad_q1": pct(q["1"]["fracao_protegida"]), "cad_q5": pct(q["5"]["fracao_protegida"], 2),
            "cad_q1_parcela": pct(q["1"]["fracao_dos_protegidos"]), "cadastro_sha": c["sha256_cadastro"][:12],
            "creditos_excluidos": mil(meta["creditos_excluidos"]), "creditos_cobraveis": mil(meta["creditos_cobraveis"]),
            "base_total": mil(meta["creditos_excluidos"] + meta["creditos_cobraveis"]),
            "lote_id": d["manifesto"]["lote"], "lote_creditos": mil(d["manifesto"]["m2"]["creditos"]),
            "lote_devedores": mil(d["manifesto"]["m2"]["devedores"]), "lote_protegidos": mil(a["m2_carteira_protegida_nao_pontuada"]),
            "lote_m1_protegidos": mil(a["m1_creditos_protegidos_nao_pontuados"]), "lote_v1_creditos": mil(v1_creditos),
            "tabela_sensibilidade": tabela_sensibilidade(d)}


def _tabela_correlacoes(corr: pd.DataFrame, alvo: str) -> str:
    linhas = []
    for r in corr.loc[corr["alvo"] == alvo].itertuples():
        forca = (f"ρ = {br(float(r.spearman), 3)}" if pd.notna(r.spearman)
                 else f"V de Cramér = {br(float(getattr(r, 'cramer_v')), 3)}")
        auc = "—" if pd.isna(r.auc_univariada) else br(float(r.auc_univariada), 3)
        p = f"{float(r.p_ajustado_bh):.1e}".replace(".", ",")
        linhas.append([f"`{r.atributo}`", forca, auc, p, "sim" if bool(r.estavel_5_partes) else "não", str(r.uso),
                       "**sim**" if bool(r.valida) else "não"])
    return tabela(["atributo", "força", "AUC univariada", "p ajustado (BH)", "estável nas 5 partes", "uso", "válida"],
                  linhas)


def _valores_anexo(d: dict) -> dict[str, str]:
    ind, cen, cart = d["indicador"], d["cenarios"], d["carteira"]
    viaveis = _viaveis(d)
    m = cart["modelos"]
    ic = d["calibracao"]["ic95_bootstrap"]
    tab_ind = tabela(["ano", "estoque no início (R$ mi)", "recebido no ano (R$ mi)", "taxa"],
                     [[str(int(r.ano)), br(float(r.estoque_inicio), 1), br(float(r.recebido), 1), pct(float(r.taxa))]
                      for r in ind.itertuples()])
    tab_via = tabela(["π (fração que um dia paga)", "compatível?", "λ (por ano)", "mediana até pagar", "chance no 1º ano"],
                     [[br(f["pi"], 2), "**sim**" if f["viavel"] else "não", br(f["lambda"], 3),
                       f"{br(f['mediana_pagamento_anos'], 1)} anos", pct(f["primeiro_ano"])] for f in cen["faixa_viavel_pi"]])
    tab_cen = tabela(["cenário", "λ", "ROC-AUC do M2", "AP", "prevalência", "supera a referência?", "fila Q1 / Q5"],
                     [[x["cenario"], br(x["lambda"], 3), br(x["roc_auc"], 3), br(x["average_precision"], 3),
                       pct(x["prevalencia"]), "sim" if x["supera_referencia"] else "não",
                       f"{pct(x['fila_q1'])} / {pct(x['fila_q5'])}"] for x in cen["cenarios"]])
    return {"tab_indicador": tab_ind, "taxa_mediana": pct(cen["alvo_mediana_taxa_real"], 2),
            "taxa_min": pct(cen["taxa_real_min"]), "taxa_max": pct(cen["taxa_real_max"]),
            "calib_pi_ic": f"{br(ic['pi'][0], 2)} a {br(ic['pi'][1], 2)}",
            "calib_lam_ic": f"{br(ic['lambda'][0], 2)} a {br(ic['lambda'][1], 2)} por ano", "tab_viavel": tab_via,
            "faixa_pi": f"{br(viaveis[0]['pi'], 2)} e {br(viaveis[-1]['pi'], 2)}",
            "primeiro_ano_min": pct(min(f["primeiro_ano"] for f in viaveis)),
            "primeiro_ano_max": pct(max(f["primeiro_ano"] for f in viaveis)), "tab_cenarios": tab_cen,
            "roc_estrutura": br(cen["cenarios"][0]["roc_auc"], 3), "roc_moderado": br(cen["cenarios"][2]["roc_auc"], 3),
            "roc_forte": br(cen["cenarios"][4]["roc_auc"], 3),
            "roc_oficial": br(d["m2v_v2"]["M2"]["probabilidade"]["roc_auc"], 3),
            "cart_linhas": mil(cart["qualidade"]["linhas"]),
            "cart_violacoes": mil(sum(cart["qualidade"]["violacoes_de_consistencia"].values())),
            "cart_social": mil(cart["qualidade"]["iptu_social"]), "cart_pop_inad": mil(cart["populacoes"]["inadimplencia"]),
            "cart_pop_rec": mil(cart["populacoes"]["recuperacao_devedores"]),
            "cart_roc_inad": br(m["inadimplencia_permitidos"]["roc_auc"], 3),
            "cart_roc_inad_proib": br(m["inadimplencia_com_proibidos"]["roc_auc"], 3),
            "cart_roc_rec": br(m["recuperacao_permitidos"]["roc_auc"], 3),
            "cart_roc_rec_proib": br(m["recuperacao_com_proibidos"]["roc_auc"], 3),
            "tab_corr_inad": _tabela_correlacoes(d["correlacoes"], "inadimplente_proximo_exercicio"),
            "tab_corr_rec": _tabela_correlacoes(d["correlacoes"], "divida_recuperada_12m")}


def valores(d: dict) -> dict[str, str]:
    return {**_valores_modelo(d), **_valores_equidade(d), **_valores_mitigacao(d), **_valores_explicacao(d),
            **_valores_iptu(d), **_valores_anexo(d), **_valores_variaveis(d), **_valores_desempenho(d), **_valores_dimensoes(d), **_valores_v3(d),
            "referencias": lista_referencias()}


def lista_referencias() -> str:
    catalogo = {r["id"]: r for r in _json(DOCS / "referencias.json")}
    cache = {c["id"]: c for c in _json(DOCS / "referencias_verificadas.json")}
    pendentes = [i for i, r in catalogo.items() if r.get("doi") and not cache.get(i, {}).get("verificado")]
    if pendentes:
        raise SystemExit(f"referências com DOI não conferido: {pendentes}")
    return "\n\n".join(sorted(referencias.formatar(r, cache.get(i)) for i, r in catalogo.items()))


# ---------------------------------------------------------------------------------------------------- PDF
def imprimir(md: str, destino: Path, rotulo: str) -> Path:
    """HTML impresso em PDF pelo Edge, com capa do projeto e numeração de páginas (PyMuPDF)."""
    navegador = next((e for e in base_doc.EDGE if e.exists()), None) or shutil.which("msedge")
    if navegador is None:
        raise SystemExit("Edge não encontrado: o PDF precisa de um navegador Chromium em modo headless")
    titulo, corpo = base_doc.converter(md, DOCS)
    capa = ('<div class="capa"><div class="proj">Projeto Integrador 2 · Sprint 5 · Grupo 1 · Opção D · UFT/BIINAR</div>'
            f"<h1>{html.escape(titulo)}</h1></div>")
    pagina = (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>{html.escape(titulo)}</title>'
              f"<style>{base_doc.CSS}</style></head><body>{capa}{corpo}</body></html>")
    with tempfile.TemporaryDirectory() as tmp:
        arquivo, bruto = Path(tmp) / "doc.html", Path(tmp) / "bruto.pdf"
        arquivo.write_text(pagina, encoding="utf-8")
        subprocess.run([str(navegador), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={bruto}", arquivo.as_uri()], check=True, timeout=240, capture_output=True)
        import pymupdf
        with pymupdf.open(bruto) as doc:
            for n, pagina_pdf in enumerate(doc, start=1):
                rodape = f"{rotulo}  ·  página {n} de {doc.page_count}"
                pagina_pdf.insert_text((pagina_pdf.rect.width / 2 - 90, pagina_pdf.rect.height - 28), rodape,
                                       fontsize=8, color=(0.4, 0.4, 0.4))
            doc.set_metadata({"title": titulo, "author": "Grupo 1 — PI2 (Sprint 5)"})
            doc.save(destino, garbage=3, deflate=True)
    return destino


def main(argv: list[str] | None = None) -> int:
    opcoes = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcoes.add_argument("--pdf", action="store_true", help="grava também os PDFs")
    args = opcoes.parse_args(argv)
    dados = carregar()
    violadas = premissas(dados)
    if violadas:
        print("o texto dos modelos não corresponde mais aos resultados:", *violadas, sep="\n  - ", file=sys.stderr)
        return 2
    v = valores(dados)
    for nome, rotulo in DOCUMENTOS.items():
        texto = base_doc.preencher((MODELOS / f"{nome}.modelo.md").read_text(encoding="utf-8"), v)
        (DOCS / f"{nome}.md").write_text(texto, encoding="utf-8", newline="\n")
        print(f"docs/sprint5/{nome}.md: {len(texto.split())} palavras")
        if args.pdf:
            print(f"  {imprimir(texto, DOCS / f'{nome}.pdf', rotulo).relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
