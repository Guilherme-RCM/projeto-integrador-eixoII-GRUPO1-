"""Análise de governança da Sprint 5 (RIA, seções 2 e 3), conforme o pré-registro configs/governanca_sprint5.yaml.

Lê só o que o treino do pacote (v3, na alternativa 3) gravou (predições de validação e teste, pacote e lote) e refaz as
fotografias do M1 com o mesmo protocolo (configs/sprint5.yaml) para a reponderação e a explicação.

Saídas em reports/sprint5/governanca:
    equidade_grupos.csv, equidade_resumo.json   paridade, oportunidade e falsos positivos por grupo
    mitigacao_grupos.csv, mitigacao.json        limiares por grupo e reponderação, com a decisão pré-registrada
    explicacao.json, explicacao_importancia.csv carta do art. 20, fidelidade, estabilidade e importância global
    lista_decomposicao.json                     quanto da fila de cobrança vem do principal e quanto do M2
    figuras/*.png                               figuras do RIA
    governanca.json                             hashes de entradas e saídas, para a auditoria

Uso: python scripts/analisar_governanca_sprint5.py   (≈ 1–2 min)
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import spearmanr
from sklearn.metrics import average_precision_score

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from pipeline.camadas import sha256_arquivo  # noqa: E402
from pipeline.governanca import equidade, explicacao, figuras, mitigacao  # noqa: E402
from pipeline.ml import artefatos, avaliacao, config, dados, experimento, publicacao  # noqa: E402
from pipeline.tabelas import escrever_tabela, ler_tabela  # noqa: E402

PROTOCOLO_GOV = RAIZ / "configs" / "governanca_sprint5.yaml"
ROTULO = "v3"   # alternativa 3: o pacote analisado é o v3 (no ramo oficial, v2)
NOMES_OBJETO = {"m1": "M1 no limiar do pacote (teste 2025)", "m2": "M2 no limiar do pacote (teste 31/07/2025)",
                "lista_teste": "Lista de ação: 10% dos devedores por valor esperado (teste 31/07/2025)",
                "lista_lote": "Lista de ação do lote publicado (projeção de 31/07/2026, sem desfecho)"}
ROTULOS = {"inadimplente_exercicio_anterior": "IPTU do ano anterior sem pagamento",
           "inadimplencias_anteriores": "nº de IPTUs anteriores sem pagamento",
           "exercicios_anteriores": "nº de anos de histórico",
           "debitos_abertos_t0": "nº de débitos em aberto em 1º/jan",
           "valor_relativo_anterior": "valor do IPTU anterior / mediana"}


def ler_json(caminho: Path) -> dict:
    return json.loads(caminho.read_text(encoding="utf-8"))


def gravar_json(caminho: Path, conteudo: object) -> str:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(conteudo, ensure_ascii=False, indent=2, sort_keys=True, default=_padrao) + "\n"
    caminho.write_text(texto.replace("NaN", "null"), encoding="utf-8", newline="\n")
    return sha256_arquivo(caminho)


def _padrao(valor: object) -> object:
    if isinstance(valor, (np.integer,)):
        return int(valor)
    if isinstance(valor, (np.floating,)):
        return None if math.isnan(float(valor)) else float(valor)
    if isinstance(valor, np.bool_):
        return bool(valor)
    if isinstance(valor, np.ndarray):
        return valor.tolist()
    return str(valor)


# ----------------------------------------------------------------------------------------- objetos de equidade
def predicoes(relatorios: Path, tarefa: str, split: str) -> pd.DataFrame:
    p = ler_tabela(relatorios / f"predicoes_{tarefa}.csv.gz", dtype={"cd_setor": str, "regiao": str})
    p = p.loc[p["split"] == split].reset_index(drop=True)
    return p.assign(y=p["y_real"].astype(int), sel=p["y_pred"].astype(int))


def lista_teste(m2: pd.DataFrame, fracao: float) -> pd.DataFrame:
    """A fila de cobrança aplicada ao teste do M2: devedores ordenados por valor esperado = Σ principal × p."""
    m2 = m2.assign(valor_esperado_centavos=np.round(m2["principal_centavos"] * m2["y_prob"]).astype(np.int64))
    devedores = m2.groupby("id_imovel", as_index=False)["valor_esperado_centavos"].sum()
    escolhidos = set(equidade.lista_de_acao(devedores, fracao, "valor_esperado_centavos").tolist())
    return m2.assign(sel=m2["id_imovel"].isin(escolhidos).astype(int))


def lista_lote(pasta_lote: Path, fracao: float, ordem: str) -> pd.DataFrame:
    pasta = publicacao.resolver(pasta_lote)
    devedores = ler_tabela(pasta / "devedores_m2.csv.gz", dtype={"cd_setor": str, "regiao": str})
    escolhidos = set(equidade.lista_de_acao(devedores, fracao, ordem).tolist())
    return devedores.assign(sel=devedores["id_imovel"].isin(escolhidos).astype(int), y=np.nan)


def analisar_equidade(cfg: dict, objetos: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, dict]:
    q = cfg["equidade"]
    tabelas, resumo = [], {}
    for nome, df in objetos.items():
        resumo[nome] = {"descricao": NOMES_OBJETO[nome], "n": int(len(df)), "globais": equidade.taxas_globais(df)}
        for grupo in q["grupos"]:
            t = equidade.por_grupo(df, grupo, q["suporte_minimo"], q["confianca"]).assign(objeto=nome)
            tabelas.append(t)
            r: dict = equidade.resumo(t, q["razao_alerta"])
            if grupo in q["grupos_com_bootstrap"]:
                ic = equidade.bootstrap(df, grupo, q["reamostras_bootstrap"], cfg["semente"], q["suporte_minimo"],
                                        q["confianca"])
                r = {m: {**r[m], **ic[m]} for m in r}
            else:
                r["dispersao"] = equidade.dispersao_setores(t, resumo[nome]["globais"], q["razao_alerta"])
            resumo[nome][grupo] = r
    return pd.concat(tabelas, ignore_index=True), resumo


# ------------------------------------------------------------------------------------------------- mitigação
def analisar_mitigacao(cfg: dict, conj, modelo: object, limiar: float, val: pd.DataFrame,
                       teste: pd.DataFrame) -> dict:
    m, grupo = cfg["mitigacao"], cfg["mitigacao"]["grupo"]
    suporte = cfg["equidade"]["suporte_minimo"]
    referencia = mitigacao.avaliar(f"{ROTULO} (limiar único do pacote)", teste, teste["sel"].to_numpy(), grupo, suporte)
    alvo = mitigacao.globais(val["y"].to_numpy(), val["sel"].to_numpy())["fpr"]
    cortes = mitigacao.limiares_por_grupo(val["y_prob"].to_numpy(), val["y"].to_numpy(), val[grupo].to_numpy(), alvo)
    sel_a = mitigacao.aplicar_limiares(teste["y_prob"].to_numpy(), teste[grupo].to_numpy(), cortes, limiar)
    limiares = mitigacao.avaliar("limiares por quintil", teste, sel_a, grupo, suporte)
    atributos = config.carregar(RAIZ / cfg["fontes"]["protocolo_modelos"]).m1.atributos
    X, y = dados.matriz(conj.treino, atributos), dados.rotulos(conj.treino)
    pesos = mitigacao.pesos_reponderacao(y, conj.treino[grupo].to_numpy())
    reponderado = mitigacao.reajustar_com_pesos(modelo, X, y, pesos)
    prob_v = np.asarray(reponderado.predict_proba(dados.matriz(conj.validacao, atributos)))[:, 1]  # type: ignore[attr-defined]
    corte_b = avaliacao.limiar_maximo_f1(dados.rotulos(conj.validacao), prob_v)
    prob_t = np.asarray(reponderado.predict_proba(dados.matriz(conj.teste, atributos)))[:, 1]  # type: ignore[attr-defined]
    sel_b = (prob_t >= corte_b).astype(int)
    rep = mitigacao.avaliar("reponderação (Kamiran e Calders)", teste, sel_b, grupo, suporte)
    ap = {"pacote": float(average_precision_score(teste["y"], teste["y_prob"])),
          "reponderacao": float(average_precision_score(teste["y"], prob_t))}
    return {"referencia": referencia, "tecnicas": [limiares, rep], "alvo_fpr_validacao": alvo,
            "limiares_por_quintil": cortes, "limiar_reponderacao": corte_b, "average_precision_teste": ap,
            "decisoes": [mitigacao.decidir(referencia, t, m["criterio_adocao"]) for t in (limiares, rep)],
            "pesos": {"minimo": float(pesos.min()), "maximo": float(pesos.max())}}


# ------------------------------------------------------------------------------------------------ explicação
def _indice(df: pd.DataFrame, prob: np.ndarray, filtro: np.ndarray) -> int:
    """Maior risco dentro do filtro; empate decidido pelo menor id_credito (regra fixa, sem escolha manual)."""
    candidatos = np.flatnonzero(filtro)
    ordem = np.lexsort((df["id_credito"].to_numpy()[candidatos], -prob[candidatos]))
    return int(candidatos[ordem[0]])


def explicar(cfg: dict, conj, modelo: object, limiar: float, atributos: tuple[str, ...]) -> tuple[dict, pd.DataFrame]:
    e = cfg["explicacao"]
    lin = explicacao.decompor(modelo, atributos)
    Xt = dados.matriz(conj.teste, atributos)
    phi, _ = explicacao.contribuicoes(lin, Xt)
    fidel = explicacao.fidelidade(lin, modelo, Xt)
    if fidel > float(e["tolerancia_fidelidade"]):
        raise RuntimeError(f"explicação não reproduz o modelo: erro máximo {fidel} acima da tolerância")
    prob = np.asarray(modelo.predict_proba(Xt))[:, 1]  # type: ignore[attr-defined]
    casos = {"exemplo": _indice(conj.teste, prob, np.ones(len(prob), dtype=bool)),
             "contraste_q5": _indice(conj.teste, prob, conj.teste["quintil_renda"].to_numpy() == 5)}
    saida: dict = {"fidelidade_erro_maximo": fidel, "tolerancia": float(e["tolerancia_fidelidade"]),
                   "base_log_chance": lin.intercepto, "limiar": limiar, "n_teste": int(len(prob)),
                   "media_abs_phi": {k: float(v) for k, v in phi.abs().mean().items()}, "casos": {}}
    for nome, i in casos.items():
        x = Xt.iloc[i]
        contra = explicacao.contrafactual(lin, x, limiar, tuple(e["atributos_acionaveis"]))
        saida["casos"][nome] = {
            "id_credito": int(conj.teste["id_credito"].iloc[i]), "id_imovel": int(conj.teste["id_imovel"].iloc[i]),
            "quintil_renda": int(conj.teste["quintil_renda"].iloc[i]), "regiao": str(conj.teste["regiao"].iloc[i]),
            "atributos": {k: (None if pd.isna(v) else float(v)) for k, v in x.items()},
            "phi": {k: float(v) for k, v in phi.iloc[i].items()},
            "carta": explicacao.carta(phi.iloc[i], x, float(prob[i]), limiar, lin.intercepto, e["fatores_na_carta"],
                                      contra),
            "estabilidade": explicacao.estabilidade(lin, phi, Xt, i, int(e["vizinhos_estabilidade"])),
            "desfecho_observado": int(dados.rotulos(conj.teste)[i])}
    Xv, yv = dados.matriz(conj.validacao, atributos), dados.rotulos(conj.validacao)
    importancia = explicacao.importancia_global(modelo, Xv, yv, int(e["reamostras_importancia"]), int(cfg["semente"]))
    return saida, importancia


def decompor_lista(pasta_lote: Path) -> dict:
    """Valor esperado do devedor = principal × score: quanto da ordem da fila vem de cada fator."""
    d = ler_tabela(publicacao.resolver(pasta_lote) / "devedores_m2.csv.gz")
    d = d.loc[(d["principal_em_aberto_centavos"] > 0) & (d["score_devedor"] > 0)]
    lp, ls = np.log(d["principal_em_aberto_centavos"].to_numpy(float)), np.log(d["score_devedor"].to_numpy(float))
    lv = lp + ls
    rho = spearmanr(d["valor_esperado_centavos"], d["principal_em_aberto_centavos"])
    return {"devedores": int(len(d)), "variancia_log_valor_esperado": float(np.var(lv)),
            "fracao_variancia_principal": float(np.var(lp) / np.var(lv)),
            "fracao_variancia_score": float(np.var(ls) / np.var(lv)),
            "spearman_valor_esperado_vs_principal": float(rho.statistic),  # type: ignore[attr-defined]
            "score_p05_p50_p95": [float(np.quantile(d["score_devedor"], q)) for q in (0.05, 0.5, 0.95)]}


# --------------------------------------------------------------------------------------------- figuras e saída
def titulo_equidade(t: pd.DataFrame, onde: str) -> str:
    """Título que afirma o achado, no sentido certo: quem é marcado mais vezes, Q1 ou Q5."""
    q1, q5 = t.iloc[0], t.iloc[-1]
    if q1["taxa_selecao"] >= q5["taxa_selecao"]:
        return (f"{onde}, o Q1 é marcado {vezes(q1['taxa_selecao'], q5['taxa_selecao'])} que o Q5 e tem "
                f"{vezes(q1['fpr'], q5['fpr'])} falsos positivos")
    return (f"{onde}, o Q5 entra {vezes(q5['taxa_selecao'], q1['taxa_selecao'])} que o Q1, "
            "porque a ordem segue o valor da dívida")


def vezes(a: float, b: float) -> str:
    return f"{figuras.e.br(a / b, 1)} vezes mais" if b > 0 else "mais"


def desenhar(pasta: Path, tabelas: pd.DataFrame, mit: dict, exp: dict) -> list[str]:
    feitas = []
    for objeto, onde, rotulo in (("m1", "No M1", "M1 no limiar do pacote, teste de 2025"),
                                 ("lista_teste", "Na fila de cobrança",
                                  "10% dos devedores com maior valor esperado, teste de 31/07/2025")):
        t = tabelas.loc[(tabelas["objeto"] == objeto) & (tabelas["grupo"] == "quintil_renda")]
        fig = figuras.equidade_por_grupo(t, titulo_equidade(t, onde),
                                         f"{rotulo} · intervalo de Wilson de 95% · pacote " + ROTULO,
                                         "quintil de renda do setor (1 = mais pobre)")
        feitas.append(str(figuras.e.salvar(fig, pasta / f"equidade_{objeto}_quintis.png").name))
    tabs = {mit["referencia"]["tecnica"]: mit["referencia"]["tabela"],
            **{t["tecnica"]: t["tabela"] for t in mit["tecnicas"]}}
    reducoes = {d["tecnica"]: d["reducao_diferenca_fp"] for d in mit["decisoes"]}
    titulo = (f"Limiares por quintil reduzem a distância de falsos positivos em "
              f"{figuras.e.br(100 * reducoes['limiares por quintil'])}%; a reponderação, em "
              f"{figuras.e.br(100 * reducoes['reponderação (Kamiran e Calders)'])}%")
    fig = figuras.mitigacao(tabs, titulo, f"M1 {ROTULO} · taxa de falsos positivos por quintil no teste de 2025 · "
                                          "intervalo de Wilson de 95%")
    feitas.append(str(figuras.e.salvar(fig, pasta / "mitigacao_fpr.png").name))
    caso = exp["casos"]["exemplo"]
    principal = max(caso["phi"], key=lambda k: abs(caso["phi"][k]))
    fig = figuras.contribuicoes(pd.Series(caso["phi"]), caso["carta"]["probabilidade_base"],
                                caso["carta"]["probabilidade"],
                                f"No crédito de maior risco, “{ROTULOS[principal]}” é o fator que mais pesa",
                                f"M1 {ROTULO} · crédito sintético {caso['id_credito']} (imóvel {caso['id_imovel']}), "
                                "teste de 2025 · SHAP linear exato", ROTULOS)
    feitas.append(str(figuras.e.salvar(fig, pasta / "explicacao_exemplo.png").name))
    return feitas


def proxies(teste: pd.DataFrame, atributos: tuple[str, ...]) -> dict:
    """Quanto cada atributo autorizado carrega da renda proibida: Spearman com o quintil e AUC para separar Q1 de Q5."""
    from sklearn.metrics import roc_auc_score
    saida = {}
    extremos = teste.loc[teste["quintil_renda"].isin([1, 5])]
    alvo = (extremos["quintil_renda"] == 1).astype(int).to_numpy()
    for a in atributos:
        x = teste[a].astype(float)
        ok = x.notna().to_numpy()
        if x[ok].nunique() < 2:   # ex.: exercicios_anteriores vale 4 para todos no teste de 2025
            saida[a] = {"spearman_com_quintil": math.nan, "auc_separa_q1_de_q5": 0.5, "ausentes": int((~ok).sum()),
                        "nota": "constante no teste: não carrega renda nem informação para o modelo"}
            continue
        rho = spearmanr(x[ok], teste["quintil_renda"][ok]).statistic  # type: ignore[attr-defined]
        xe = extremos[a].astype(float)
        oke = xe.notna().to_numpy()
        auc = float(roc_auc_score(alvo[oke], -xe[oke])) if len(set(alvo[oke])) == 2 else math.nan
        saida[a] = {"spearman_com_quintil": float(rho), "auc_separa_q1_de_q5": max(auc, 1 - auc),
                    "ausentes": int((~ok).sum())}
    return saida


def main() -> int:
    inicio = time.perf_counter()
    cfg = yaml.safe_load(PROTOCOLO_GOV.read_text(encoding="utf-8"))
    p = config.carregar(RAIZ / cfg["fontes"]["protocolo_modelos"])
    rel, saida = RAIZ / p.pasta_relatorios, RAIZ / cfg["saida"]
    meta = artefatos.ler_metadados(RAIZ / p.pasta_modelos)
    modelo = artefatos.carregar_modelo(RAIZ / p.pasta_modelos, meta["modelos"]["M1"]["arquivo"])
    limiar = float(meta["modelos"]["M1"]["limiar"])
    m1_teste, m2_teste = predicoes(rel, "m1", "teste"), predicoes(rel, "m2", "teste")
    objetos = {"m1": m1_teste, "m2": m2_teste,
               "lista_teste": lista_teste(m2_teste, cfg["equidade"]["lista_de_acao"]["fracao_topo"]),
               "lista_lote": lista_lote(RAIZ / cfg["fontes"]["lote"], cfg["equidade"]["lista_de_acao"]["fracao_topo"],
                                        cfg["equidade"]["lista_de_acao"]["ordem"])}
    tabelas, resumo = analisar_equidade(cfg, objetos)
    ctx = experimento.preparar(RAIZ, RAIZ / cfg["fontes"]["protocolo_modelos"])
    conj = experimento.conjuntos(ctx, "M1").conjuntos
    mit = analisar_mitigacao(cfg, conj, modelo, limiar, predicoes(rel, "m1", "validacao"), m1_teste)
    exp, importancia = explicar(cfg, conj, modelo, limiar, p.m1.atributos)
    exp["proxies_de_renda"] = proxies(conj.teste, p.m1.atributos)
    hashes = {"equidade_grupos.csv": _tabela(saida / "equidade_grupos.csv", tabelas),
              "equidade_resumo.json": gravar_json(saida / "equidade_resumo.json", resumo),
              "mitigacao_grupos.csv": _tabela(saida / "mitigacao_grupos.csv", pd.concat(
                  [t["tabela"].assign(tecnica=t["tecnica"]) for t in [mit["referencia"], *mit["tecnicas"]]])),
              "mitigacao.json": gravar_json(saida / "mitigacao.json", _sem_tabelas(mit)),
              "explicacao.json": gravar_json(saida / "explicacao.json", exp),
              "explicacao_importancia.csv": _tabela(saida / "explicacao_importancia.csv", importancia),
              "lista_decomposicao.json": gravar_json(saida / "lista_decomposicao.json",
                                                     decompor_lista(RAIZ / cfg["fontes"]["lote"]))}
    figs = desenhar(saida / "figuras", tabelas, mit, exp)
    entradas = {str(Path(cfg["fontes"][k]).as_posix()): sha256_arquivo(RAIZ / cfg["fontes"][k])
                for k in ("predicoes_m1", "predicoes_m2", "protocolo_modelos")}
    gravar_json(saida / "governanca.json", {
        "protocolo_governanca_sha256": sha256_arquivo(PROTOCOLO_GOV), "entradas_sha256": entradas,
        "pacote": {"versao_modelo": meta["versao_modelo"], "modelos_sha256": {t: m["sha256"] for t, m in
                                                                             meta["modelos"].items()}},
        "lote": publicacao.ativo(RAIZ / cfg["fontes"]["lote"]), "saidas_sha256": hashes, "figuras": figs,
        "codigo": artefatos.commit_git(RAIZ, ("reports",)), "segundos": round(time.perf_counter() - inicio, 1)})
    print(f"governança: {len(hashes)} arquivos e {len(figs)} figuras em {saida.relative_to(RAIZ)}")
    return 0


def _tabela(caminho: Path, df: pd.DataFrame) -> str:
    escrever_tabela(caminho, df)
    return sha256_arquivo(caminho)


def _sem_tabelas(mit: dict) -> dict:
    limpo = {k: v for k, v in mit.items() if k not in ("referencia", "tecnicas")}
    limpo["resumos"] = {t["tecnica"]: {"resumo": t["resumo"], "globais": t["globais"]}
                        for t in [mit["referencia"], *mit["tecnicas"]]}
    return limpo


if __name__ == "__main__":
    sys.exit(main())
