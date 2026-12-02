"""Dimensões de treino para o M1 e o M2: o que o pacote de dados brutos oferece e quanto cada dimensão vale.

Segue, para cada dimensão, os passos do notebook de exemplo da coordenação (`Previsao_Inadimplentes.ipynb`):
estrutura e ausentes, distribuição por classe, desempenho do modelo com a dimensão (AUC, AP, F1, MCC e matriz
de confusão) e importância por permutação. Corrige os três vícios do exemplo: não reamostra antes de separar
treino e teste (o SMOTEN aplicado à base inteira vaza o teste para o treino), não usa um alvo para prever o
outro e não usa a amostra parcial (`head(1000)`).

Bancadas:
1. carteira de exemplo da coordenação (sintética; os dois alvos; validação cruzada estratificada em 5 dobras,
   porque a carteira não tem datas), com a origem de cada dimensão: o zip de dados brutos, o cadastro
   imobiliário ou o histórico de pagamento da Sefin;
2. base sintética do projeto (setores reais de Palmas; divisão temporal do protocolo: treino 2021–2023,
   validação 2024, teste 2025), em que as dimensões do zip — Censo 2022 por setor e uso da quadra no
   GeoPalmas — são acrescentadas, uma a uma, aos atributos do pacote v2; o controle de circularidade repete o
   teste com a renda que o simulador usou (`z_renda`);
3. séries municipais reais de IPTU (NUCLEOGOV, 2019–2025): arrecadado, orçado, multas e dívida ativa.

Grava reports/sprint5/dimensoes/. Uso: python scripts/analisar_dimensoes_m1_m2.py   (≈ 5 min)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import cast

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from pipeline.governanca import desempenho  # noqa: E402
from pipeline.ml import avaliacao, dados, experimento, modelos  # noqa: E402
from pipeline.tabelas import escrever_tabela, ler_tabela  # noqa: E402

SEMENTE = 20261124
SAIDA = RAIZ / "reports" / "sprint5" / "dimensoes"
LIMPO = RAIZ / "data" / "limpo"
PROTOCOLO = RAIZ / "configs" / "sprint5_v3.yaml"
MEDIDAS = ("roc_auc", "average_precision", "f1", "mcc", "acuracia_balanceada", "precisao", "recall", "vp", "fp",
           "fn", "vn")

# ------------------------------------------------------------------ bancada 1: carteira de exemplo da coordenação
CARTEIRA = RAIZ / "data" / "externo" / "carteira_contribuintes_coordenacao.csv"
ALVOS = {"M1": "inadimplente_proximo_exercicio", "M2": "divida_recuperada_12m"}
LOG = ("area_construida_m2", "valor_venal", "valor_iptu_anual", "valor_divida_consolidada")
ORIGEM = {  # dimensão → (onde o dado existe, está no zip?, uso permitido pelo protocolo?)
    "setor_urbano": ("GeoPalmas e malha do IBGE", "sim", False),
    "faixa_renda_setor": ("Censo 2022, renda do responsável", "sim", False),
    "distancia_centro_km": ("geometria do GeoPalmas e do IBGE", "sim", False),
    "tipo_imovel": ("cadastro imobiliário (o zip só tem o uso da quadra)", "parcial", True),
    "area_construida_m2": ("cadastro imobiliário", "não", True),
    "valor_venal": ("cadastro imobiliário (planta de valores)", "não", True),
    "valor_iptu_anual": ("lançamento do IPTU", "não", True),
    "aliquota_efetiva": ("derivada: IPTU anual ÷ valor venal", "não", True),
    "exercicios_inadimplentes_5a": ("histórico de pagamento (Sefin)", "não", True),
    "tempo_inadimplencia_dias": ("dívida ativa (Sefin)", "não", True),
    "valor_divida_consolidada": ("dívida ativa (Sefin)", "não", True),
    "qtd_parcelamentos_anteriores": ("parcelamentos (Sefin)", "não", True),
    "parcelamento_rompido": ("parcelamentos (Sefin)", "não", True),
    "qtd_notificacoes": ("cobrança administrativa (Sefin)", "não", True),
}
CATEGORICAS = ("setor_urbano", "faixa_renda_setor", "tipo_imovel")
GRUPOS = {
    "o que o zip fornece (setor, renda, distância)": ["setor_urbano", "faixa_renda_setor", "distancia_centro_km"],
    "cadastro imobiliário": ["tipo_imovel", "area_construida_m2", "valor_venal", "valor_iptu_anual", "aliquota_efetiva"],
    "histórico de pagamento e dívida": ["exercicios_inadimplentes_5a", "tempo_inadimplencia_dias",
                                        "valor_divida_consolidada", "qtd_parcelamentos_anteriores",
                                        "parcelamento_rompido", "qtd_notificacoes"],
}


def carregar_carteira() -> pd.DataFrame:
    df = pd.read_csv(CARTEIRA, sep=";", encoding="utf-8-sig")
    df = df.loc[df["iptu_social"] == 0].copy()                      # E3: beneficiários fora da modelagem
    df["aliquota_efetiva"] = df["valor_iptu_anual"] / df["valor_venal"].replace(0, np.nan)
    for coluna in LOG:
        df[coluna] = np.log1p(df[coluna])
    return df


def _modelo(colunas: list[str]) -> Pipeline:
    cat = [c for c in colunas if c in CATEGORICAS]
    num = [c for c in colunas if c not in CATEGORICAS]
    prep = ColumnTransformer([("num", Pipeline([("imp", SimpleImputer(strategy="median")),
                                                ("esc", StandardScaler())]), num),
                              ("cat", OneHotEncoder(handle_unknown="ignore"), cat)])
    return Pipeline([("prep", prep), ("lr", LogisticRegression(max_iter=3000))])


def _medidas(y: np.ndarray, p: np.ndarray, marcado: np.ndarray) -> dict:
    r = desempenho.no_limiar(y, marcado.astype(float), 0.5)
    return {"roc_auc": float(roc_auc_score(y, p)), "average_precision": float(average_precision_score(y, p)),
            **{k: r[k] for k in MEDIDAS[2:]}}


def validacao_cruzada(df: pd.DataFrame, y: np.ndarray, colunas: list[str], permutar: bool = False) -> dict:
    """Probabilidade fora da dobra; limiar de F1 máximo escolhido no treino de cada dobra; queda de AUC."""
    dobras = StratifiedKFold(5, shuffle=True, random_state=SEMENTE)
    p, marcado = np.zeros(len(y)), np.zeros(len(y), dtype=int)
    quedas: dict[str, list[float]] = {c: [] for c in colunas}
    rng = np.random.default_rng(SEMENTE)
    for treino, teste in dobras.split(df, y):
        m = _modelo(colunas).fit(df.iloc[treino][colunas], y[treino])
        limiar = avaliacao.limiar_maximo_f1(y[treino], m.predict_proba(df.iloc[treino][colunas])[:, 1])
        p[teste] = m.predict_proba(df.iloc[teste][colunas])[:, 1]
        marcado[teste] = p[teste] >= limiar
        if permutar:
            base = roc_auc_score(y[teste], p[teste])
            for c in colunas:
                for _ in range(3):
                    X = df.iloc[teste][colunas].copy()
                    X[c] = rng.permutation(X[c].to_numpy())
                    quedas[c].append(base - roc_auc_score(y[teste], m.predict_proba(X)[:, 1]))
    r = _medidas(y, p, marcado)
    if permutar:
        r["queda_auc_permutacao"] = {c: float(np.mean(v)) for c, v in quedas.items()}
    return r


def _perfil(x: pd.Series, y: np.ndarray) -> dict:
    """Estrutura e distribuição por classe, como no notebook: ausentes, valores distintos, média ou taxa."""
    perfil = {"ausentes": int(x.isna().sum()), "valores_distintos": int(x.nunique())}
    if x.name in CATEGORICAS:
        taxa = cast(pd.Series, pd.Series(y, index=x.index).groupby(x).mean()).sort_values()
        perfil["por_classe"] = "; ".join(f"{k}: {v:.1%}" for k, v in taxa.items())
    else:
        perfil["por_classe"] = f"média com alvo 0: {x[y == 0].mean():.3f}; com alvo 1: {x[y == 1].mean():.3f}"
    return perfil


def bancada_carteira() -> tuple[pd.DataFrame, pd.DataFrame]:
    base = carregar_carteira()
    linhas, grupos = [], []
    for tarefa, alvo in ALVOS.items():
        df = base if tarefa == "M1" else base.loc[base["exercicios_inadimplentes_5a"] > 0]
        df = df.reset_index(drop=True)
        y = df[alvo].to_numpy(dtype=int)
        permitidas = [c for c, (_, _, ok) in ORIGEM.items() if ok]
        completo = validacao_cruzada(df, y, permitidas, permutar=True)
        for c, (onde, no_zip, ok) in ORIGEM.items():
            r = validacao_cruzada(df, y, [c])
            linhas.append({"tarefa": tarefa, "dimensao": c, "onde_existe": onde, "no_zip": no_zip,
                           "uso_permitido": ok, "n": len(df), "prevalencia": float(y.mean()), **_perfil(df[c], y),
                           **r, "queda_auc_permutacao": completo["queda_auc_permutacao"].get(c, np.nan)})
        for nome, colunas in {**GRUPOS, "cadastro + histórico (todas as permitidas)": permitidas,
                              "todas, com as proibidas": list(ORIGEM)}.items():
            r = completo if colunas == permitidas else validacao_cruzada(df, y, colunas)
            grupos.append({"tarefa": tarefa, "grupo": nome, "dimensoes": len(colunas), "n": len(df),
                           **{k: r[k] for k in MEDIDAS}})
    return pd.DataFrame(linhas), pd.DataFrame(grupos)


# --------------------------------------------------------------- bancada 2: base sintética do projeto (temporal)
def _chave(s: pd.Series) -> pd.Series:
    return s.astype(str).str.replace(r"\.0$", "", regex=True)


def dimensoes_do_zip() -> tuple[pd.DataFrame, dict[str, str]]:
    """Indicadores por setor (Censo 2022) e uso da quadra (GeoPalmas), todos vindos do pacote de dados brutos."""
    renda = ler_tabela(LIMPO / "renda_setores_censo2022.csv")[["cd_setor", "renda_media"]]
    socio = ler_tabela(LIMPO / "sociodemografia_setores_censo2022.csv").drop(columns=["moradores_censo"])
    dom = ler_tabela(LIMPO / "censo2022_domicilios_setores_palmas.csv").drop(columns=["prop_estrutura_degradada"])
    setor = renda.assign(cd_setor=_chave(renda["cd_setor"]))
    for t in (socio, dom):
        setor = setor.merge(t.assign(cd_setor=_chave(t["cd_setor"])), on="cd_setor", how="outer")
    fonte = {"renda_media": "Censo 2022: renda do responsável (proibida como atributo)",
             **{c: "Censo 2022: demografia e alfabetização" for c in socio.columns if c != "cd_setor"},
             **{c: "Censo 2022: características do domicílio" for c in dom.columns if c != "cd_setor"}}
    return setor, fonte


def _uso_quadra() -> pd.DataFrame:
    quadras = ler_tabela(LIMPO / "quadras_geopalmas.csv")[["pk", "uso"]]
    imoveis = pd.read_csv(RAIZ / "data" / "pronto" / "simulacao_imoveis.csv.gz", sep=";",
                          usecols=["id_imovel", "quadra_principal", "z_renda"])
    m = imoveis.merge(quadras, left_on="quadra_principal", right_on="pk", how="left")
    m["uso"] = m["uso"].fillna("SEM_QUADRA")
    usos = pd.get_dummies(m["uso"], prefix="uso_quadra", dtype=float)
    return pd.concat([m[["id_imovel", "z_renda"]], usos], axis=1)


def _inadimplencia_da_quadra(c: pd.DataFrame, coluna: str) -> pd.Series:
    """Inadimplência anterior dos vizinhos de quadra, sem o próprio imóvel (Alm et al., 2016)."""
    g = c.groupby(["t0", "quadra_principal"])[coluna]
    soma, n = g.transform("sum"), g.transform("count")
    proprio = c[coluna].fillna(0)
    return ((soma - proprio) / (n - c[coluna].notna().astype(int))).where(n > 1)


def _enriquecer(c: pd.DataFrame, setor: pd.DataFrame, quadra: pd.DataFrame, vizinho: str) -> pd.DataFrame:
    imoveis = pd.read_csv(RAIZ / "data" / "pronto" / "simulacao_imoveis.csv.gz", sep=";",
                          usecols=["id_imovel", "quadra_principal"])
    out = c.assign(cd_setor=_chave(c["cd_setor"])).merge(setor, on="cd_setor", how="left") \
        .merge(quadra, on="id_imovel", how="left").merge(imoveis, on="id_imovel", how="left")
    out["inadimplencia_quadra_anterior"] = _inadimplencia_da_quadra(out, vizinho)
    return out


def _ajustar(c: object, colunas: tuple[str, ...], C: float) -> dict:
    """Mesmo pipeline do pacote (mediana + indicador, padronização, logística); limiar de F1 máximo na validação."""
    tr, va, te = (getattr(c, k) for k in ("treino", "validacao", "teste"))
    m = Pipeline([("prep", modelos.preprocessador(colunas, True)), ("modelo", LogisticRegression(C=C, max_iter=3000))])
    m.fit(tr.loc[:, list(colunas)].astype(float), dados.rotulos(tr))
    limiar = avaliacao.limiar_maximo_f1(dados.rotulos(va), m.predict_proba(va.loc[:, list(colunas)].astype(float))[:, 1])
    y, p = dados.rotulos(te), m.predict_proba(te.loc[:, list(colunas)].astype(float))[:, 1]
    return {**_medidas(y, p, (p >= limiar).astype(int)), "limiar": float(limiar)}


class _Conjuntos:
    def __init__(self, treino: pd.DataFrame, validacao: pd.DataFrame, teste: pd.DataFrame) -> None:
        self.treino, self.validacao, self.teste = treino, validacao, teste


def bancada_projeto() -> pd.DataFrame:
    ctx = experimento.preparar(RAIZ, PROTOCOLO)
    setor, fonte = dimensoes_do_zip()
    quadra = _uso_quadra()
    usos = [c for c in quadra.columns if c.startswith("uso_quadra_")]
    censo = [c for c in setor.columns if c != "cd_setor" and c != "renda_media"]
    linhas = []
    for tarefa, C, vizinho in (("M1", 10.0, "inadimplente_exercicio_anterior"),
                               ("M2", 0.1, "inadimplente_ultimo_exercicio")):
        bruto = experimento.conjuntos(ctx, tarefa).conjuntos
        c = _Conjuntos(*(_enriquecer(getattr(bruto, k), setor, quadra, vizinho)
                         for k in ("treino", "validacao", "teste")))
        base = experimento.atributos(ctx, tarefa)
        testes = {"atributos do pacote (referência)": (), **{d: (d,) for d in [*censo, "renda_media"]},
                  "uso da quadra (GeoPalmas)": tuple(usos), "inadimplência da quadra no ano anterior":
                      ("inadimplencia_quadra_anterior",),
                  "todas as dimensões do Censo e da quadra": (*censo, *usos),
                  "controle: renda usada pelo simulador (z_renda)": ("z_renda",),
                  "controle: z_renda + todas as dimensões do Censo e da quadra": ("z_renda", *censo, *usos)}
        fontes = {**fonte, "atributos do pacote (referência)": "histórico do imóvel (base sintética)",
                  "uso da quadra (GeoPalmas)": "GeoPalmas: uso do solo da quadra",
                  "inadimplência da quadra no ano anterior": "quadra do GeoPalmas + histórico dos vizinhos",
                  "todas as dimensões do Censo e da quadra": "Censo 2022 e GeoPalmas",
                  "controle: renda usada pelo simulador (z_renda)": "simulador da Sprint 3 (não é dado real)",
                  "controle: z_renda + todas as dimensões do Censo e da quadra": "simulador + Censo e GeoPalmas"}
        for nome, extras in testes.items():
            r = _ajustar(c, (*base, *extras), C)
            ausente = float(c.teste[list(extras)].isna().any(axis=1).mean()) if extras else 0.0
            linhas.append({"tarefa": tarefa, "dimensao": nome, "fonte": fontes[nome],
                           "teste_sem_dado": ausente, **r})
    return pd.DataFrame(linhas)


# ------------------------------------------------------------------------ bancada 3: séries municipais reais
def series_iptu() -> pd.DataFrame:
    r = ler_tabela(LIMPO / "receita_nucleogov.csv")
    r = r.loc[(r["tributo"] == "IPTU") & (r["ano"].between(2019, 2025))]
    total = r.loc[r["papel"] == "TOTAL"]
    comp = r.loc[r["papel"] == "COMPONENTE"].pivot_table(index="ano", columns="componente", values="valor_centavos",
                                                         aggfunc="sum")
    ano = total.groupby("ano").agg(arrecadado=("valor_centavos", "sum"), orcado=("orcado_centavos", "max"))
    ate_marco = total.loc[total["mes"] <= 3].groupby("ano")["valor_centavos"].sum()
    out = ano.join(comp).assign(realizacao_do_orcado=lambda t: t["arrecadado"] / t["orcado"],
                                parcela_ate_marco=ate_marco / ano["arrecadado"],
                                parcela_divida_ativa=lambda t: (t["DIVIDA_ATIVA"] + t["DIVIDA_ATIVA_MULTAS_JUROS"])
                                / t["arrecadado"])
    for c in ("arrecadado", "orcado", "PRINCIPAL", "MULTAS_JUROS", "DIVIDA_ATIVA", "DIVIDA_ATIVA_MULTAS_JUROS"):
        out[c] = out[c] / 100
    return out.reset_index()


def main() -> int:
    SAIDA.mkdir(parents=True, exist_ok=True)
    dims, grupos = bancada_carteira()
    escrever_tabela(SAIDA / "carteira_dimensoes.csv", dims)
    escrever_tabela(SAIDA / "carteira_grupos.csv", grupos)
    projeto = bancada_projeto()
    escrever_tabela(SAIDA / "projeto_dimensoes.csv", projeto)
    series = series_iptu()
    escrever_tabela(SAIDA / "series_iptu.csv", series)
    resumo = {"semente": SEMENTE, "carteira_n": {t: int(dims.loc[dims["tarefa"] == t, "n"].iloc[0]) for t in ALVOS}}
    (SAIDA / "resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.max_rows", 200):
        print(dims[["tarefa", "dimensao", "no_zip", "uso_permitido", "ausentes", "roc_auc", "average_precision",
                    "f1", "mcc", "queda_auc_permutacao"]].round(3))
        print(grupos[["tarefa", "grupo", "roc_auc", "average_precision", "f1", "mcc", "vp", "fp", "fn", "vn"]].round(3))
        print(projeto[["tarefa", "dimensao", "teste_sem_dado", "roc_auc", "average_precision", "f1", "mcc"]].round(4))
        print(series.round(3).T)
    return 0


if __name__ == "__main__":
    sys.exit(main())
