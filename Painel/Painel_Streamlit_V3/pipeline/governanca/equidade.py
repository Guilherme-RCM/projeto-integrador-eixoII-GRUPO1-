"""Equidade (RIA, seção 2): paridade demográfica, igualdade de oportunidade e falsos positivos por grupo.

Entrada padronizada: uma linha por crédito com o grupo, `sel` (1 = marcado: previsto positivo ou na lista
de ação), `y` (desfecho observado, ausente quando ainda é futuro) e `id_imovel` (o devedor sintético).

- Paridade demográfica: taxa de marcados P(sel = 1 | grupo).
- Igualdade de oportunidade: taxa de verdadeiros positivos P(sel = 1 | y = 1, grupo) (Hardt et al., 2016).
- Igualdade de falsos positivos: P(sel = 1 | y = 0, grupo); num uso de cobrança, é o grupo que pagaria e
  mesmo assim foi marcado (Corbett-Davies et al., 2017; Chouldechova, 2017).

Cada teste é resumido pela diferença (máximo − mínimo) e pela razão (mínimo / máximo) entre os grupos com
suporte; a razão abaixo de 0,8 é sinal de alerta, não veredito (Roth et al., 2006). Cada taxa leva o
intervalo de Wilson (Brown et al., 2001); diferenças e razões levam intervalo por bootstrap de imóveis,
porque os créditos de um mesmo imóvel não são independentes.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

METRICAS = {"taxa_selecao": ("sel", "n"), "tpr": ("vp", "positivos"), "fpr": ("fp", "negativos")}
NOMES = {"taxa_selecao": "paridade demográfica (taxa de marcados)",
         "tpr": "igualdade de oportunidade (taxa de verdadeiros positivos)",
         "fpr": "igualdade de falsos positivos (taxa de falsos positivos)"}
_Z = {0.90: 1.6448536269514722, 0.95: 1.959963984540054, 0.99: 2.5758293035489004}


def wilson(sucessos: float, n: float, confianca: float = 0.95) -> tuple[float, float]:
    """Intervalo de Wilson para uma proporção (Brown, Cai e DasGupta, 2001)."""
    if n <= 0:
        return math.nan, math.nan
    z, p = _Z[confianca], sucessos / n
    centro = (p + z * z / (2 * n)) / (1 + z * z / n)
    meia = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centro - meia), min(1.0, centro + meia)


def _contagens(df: pd.DataFrame) -> pd.DataFrame:
    """Contagens por linha: marcado, positivo, negativo, verdadeiro positivo e falso positivo."""
    sel = df["sel"].to_numpy(dtype=float)
    y = np.asarray(pd.to_numeric(df["y"], errors="coerce"), dtype=float)
    observado = ~np.isnan(y)
    pos, neg = observado & (y == 1), observado & (y == 0)
    return pd.DataFrame({"n": 1.0, "sel": sel, "positivos": pos.astype(float), "negativos": neg.astype(float),
                         "vp": sel * pos, "fp": sel * neg}, index=df.index)


def por_grupo(df: pd.DataFrame, grupo: str, suporte_minimo: int = 30, confianca: float = 0.95) -> pd.DataFrame:
    """Taxas por grupo, com intervalos de Wilson e a marca de suporte baixo."""
    contagens = _contagens(df).assign(_g=df[grupo].astype(str).to_numpy(), _i=df["id_imovel"].to_numpy())
    linhas = []
    colunas = ["n", "sel", "positivos", "negativos", "vp", "fp"]
    for valor, g in contagens.groupby("_g", sort=True):
        soma = dict(zip(colunas, g[colunas].to_numpy(dtype=float).sum(axis=0).tolist()))
        linha: dict = {"grupo": grupo, "valor": str(valor), "n": int(soma["n"]),
                       "imoveis": int(len(np.unique(g["_i"].to_numpy()))), "suporte_baixo": bool(soma["n"] < suporte_minimo),
                       "prevalencia": (soma["positivos"] / (soma["positivos"] + soma["negativos"])
                                      if soma["positivos"] + soma["negativos"] else math.nan)}
        for nome, (num, den) in METRICAS.items():
            linha[nome] = soma[num] / soma[den] if soma[den] else math.nan
            linha[f"{nome}_ic_inf"], linha[f"{nome}_ic_sup"] = wilson(soma[num], soma[den], confianca)
            linha[f"{nome}_base"] = int(soma[den])
        linhas.append(linha)
    return pd.DataFrame(linhas)


def _extremos(valores: dict[str, float]) -> dict:
    validos = {k: v for k, v in valores.items() if not math.isnan(v)}
    if len(validos) < 2:
        return {"diferenca": math.nan, "razao": math.nan, "grupo_max": None, "grupo_min": None}
    gmax, gmin = max(validos, key=lambda k: validos[k]), min(validos, key=lambda k: validos[k])
    maior, menor = validos[gmax], validos[gmin]
    return {"diferenca": maior - menor, "razao": menor / maior if maior > 0 else math.nan,
            "grupo_max": gmax, "grupo_min": gmin, "valor_max": maior, "valor_min": menor}


def resumo(tabela: pd.DataFrame, razao_alerta: float = 0.8) -> dict[str, dict]:
    """Diferença e razão de cada teste entre os grupos com suporte."""
    com_suporte = tabela.loc[~tabela["suporte_baixo"].astype(bool)]
    saida = {}
    for nome in METRICAS:
        e = _extremos(dict(zip(com_suporte["valor"], com_suporte[nome].astype(float))))
        e["estado"] = ("suporte_insuficiente" if len(com_suporte) < 2 else
                       "nao_estimavel" if math.isnan(e["razao"]) else "medido")
        e["alerta_quatro_quintos"] = e["razao"] < razao_alerta if e["estado"] == "medido" else None
        saida[nome] = e
    return saida


def bootstrap(df: pd.DataFrame, grupo: str, reamostras: int, semente: int, suporte_minimo: int = 30,
              confianca: float = 0.95) -> dict[str, dict]:
    """Intervalos por bootstrap de imóveis (cada imóvel pertence a um só grupo) para diferença e razão."""
    contagens = _contagens(df)
    imoveis, cluster = np.unique(df["id_imovel"].to_numpy(), return_inverse=True)
    grupos, g_linha = np.unique(df[grupo].astype(str).to_numpy(), return_inverse=True)
    g_imovel = np.zeros(len(imoveis), dtype=int)
    g_imovel[cluster] = g_linha
    if bool((g_imovel[cluster] != g_linha).any()):
        raise ValueError(f"um mesmo imóvel aparece em mais de um grupo de {grupo}: bootstrap por imóvel inválido")
    colunas = ["n", "sel", "positivos", "negativos", "vp", "fp"]
    por_imovel = np.column_stack([np.bincount(cluster, weights=contagens[c].to_numpy(), minlength=len(imoveis))
                                  for c in colunas])
    suporte = np.bincount(g_imovel, weights=por_imovel[:, 0], minlength=len(grupos)) >= suporte_minimo
    rng = np.random.default_rng(semente)
    amostras: dict[str, list[tuple[float, float]]] = {nome: [] for nome in METRICAS}
    for _ in range(reamostras):
        pesos = rng.multinomial(len(imoveis), np.full(len(imoveis), 1 / len(imoveis)))
        somas = np.column_stack([np.bincount(g_imovel, weights=pesos * por_imovel[:, k], minlength=len(grupos))
                                 for k in range(len(colunas))])
        for nome, (num, den) in METRICAS.items():
            d = somas[:, colunas.index(den)]
            taxa = np.divide(somas[:, colunas.index(num)], d, out=np.full(len(grupos), np.nan), where=d > 0)
            e = _extremos({str(k): float(v) for k, v, s in zip(grupos, taxa, suporte) if s})
            amostras[nome].append((e["diferenca"], e["razao"]))
    return {nome: _intervalos(valores, confianca) for nome, valores in amostras.items()}


def _intervalos(valores: list[tuple[float, float]], confianca: float) -> dict:
    arr = np.asarray(valores, dtype=float)
    a = (1 - confianca) / 2
    saida = {}
    for k, nome in enumerate(("diferenca", "razao")):
        coluna = arr[:, k][~np.isnan(arr[:, k])]
        saida[f"{nome}_ic"] = ([float(np.quantile(coluna, a)), float(np.quantile(coluna, 1 - a))]
                               if len(coluna) else [math.nan, math.nan])
    return saida


def dispersao_setores(tabela: pd.DataFrame, global_: dict[str, float], razao_alerta: float = 0.8) -> dict:
    """Setores com suporte: quantis das taxas e quantos ficam, com o intervalo inteiro, longe da taxa global."""
    s = tabela.loc[~tabela["suporte_baixo"].astype(bool)]
    saida: dict = {"setores_com_suporte": int(len(s)), "setores_sem_suporte": int(len(tabela) - len(s))}
    for nome in METRICAS:
        taxa, g = s[nome].to_numpy(dtype=float), global_[nome]
        taxa = taxa[~np.isnan(taxa)]
        acima = int(np.sum(s[f"{nome}_ic_inf"].to_numpy(dtype=float) > g / razao_alerta))
        abaixo = int(np.sum(s[f"{nome}_ic_sup"].to_numpy(dtype=float) < g * razao_alerta))
        quantis = [float(np.quantile(taxa, q)) if len(taxa) else math.nan for q in (0.10, 0.50, 0.90)]
        saida[nome] = {"global": g, "p10": quantis[0], "mediana": quantis[1], "p90": quantis[2],
                       "setores_acima_de_global_sobre_0_8": acima if len(taxa) and np.isfinite(g) else None,
                       "setores_abaixo_de_0_8_global": abaixo if len(taxa) and np.isfinite(g) else None}
    return saida


def taxas_globais(df: pd.DataFrame) -> dict[str, float]:
    soma = _contagens(df).sum()
    return {nome: float(soma[num] / soma[den]) if soma[den] else math.nan for nome, (num, den) in METRICAS.items()}


def lista_de_acao(devedores: pd.DataFrame, fracao: float, ordem: str) -> np.ndarray:
    """Devedores no topo da fila (a fração pedida, pela ordem pedida), com desempate estável pelo imóvel."""
    n = max(1, int(round(len(devedores) * fracao)))
    topo = devedores.sort_values([ordem, "id_imovel"], ascending=[False, True], kind="stable").head(n)
    return topo["id_imovel"].to_numpy()
