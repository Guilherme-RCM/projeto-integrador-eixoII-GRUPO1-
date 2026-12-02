"""Dicionário das variáveis de entrada do pacote de modelos (Model Card, seção 2), gerado do próprio pacote.

Duas tabelas saem daqui. O dicionário (`dicionario_tarefa`) tem uma linha por variável: o que ela mede, como é
calculada em t0, o tipo e os valores que assumiu no treino e no teste. Os parâmetros (`componentes`) têm uma linha
por coluna da matriz que a regressão logística recebe — as variáveis e os indicadores de ausência —, com o valor
posto no lugar do dado ausente, a média e o desvio da padronização, o peso e a contribuição de cada coluna ao
logito dos créditos de teste (φ = peso × valor padronizado, a mesma decomposição exata do RIA, seção 3.2).

A lista, a ordem e os parâmetros vêm do pacote treinado, e as estatísticas vêm dos conjuntos refeitos pelo mesmo
protocolo; assim o documento não pode descrever uma variável que o modelo não usa, nem omitir uma que ele usa.
As definições em texto ficam aqui, ao lado do código que as calcula (`pipeline/ml/dados.py`, funções
`_historico_m1` e `_atributos_m2`).
"""
from __future__ import annotations

import math
from typing import cast

import numpy as np
import pandas as pd

from pipeline.governanca import explicacao

QUASE_NULO = 0.05   # log-chance por desvio-padrão: abaixo disso, um desvio a mais muda a chance em menos de ~5%
CONSTANTE = 1e-12   # amplitude da contribuição no teste abaixo da qual ela é igual para todos os créditos
PERIODO = "t0"      # uma data de decisão por exercício (M1) ou por fotografia (M2)
IGUAL_PARA_TODOS = "igual para todos no teste (só desloca o nível)"

DEFINICOES: dict[str, dict[str, str]] = {
    "inadimplente_exercicio_anterior": {
        "o_que_mede": "se o IPTU do ano anterior do mesmo imóvel ficou sem pagamento até o vencimento",
        "calculo": "1 se o crédito do exercício anterior foi inadimplente no vencimento (10/03), 0 se não; ausente "
                   "quando o imóvel não tem exercício anterior na base (exercício de 2021)",
        "tipo": "binária (0 ou 1)"},
    "inadimplencias_anteriores": {
        "o_que_mede": "quantos IPTUs anteriores do imóvel ficaram sem pagamento no vencimento",
        "calculo": "contagem dos créditos do imóvel com vencimento anterior a t0 e inadimplentes no vencimento",
        "tipo": "contagem (créditos)"},
    "exercicios_anteriores": {
        "o_que_mede": "quantos anos de IPTU o imóvel já tem no histórico",
        "calculo": "contagem dos créditos do imóvel com vencimento anterior a t0",
        "tipo": "contagem (exercícios)"},
    "debitos_abertos_t0": {
        "o_que_mede": "quantos débitos anteriores do imóvel estavam em aberto na data da decisão",
        "calculo": "créditos do imóvel vencidos antes de t0 e sem pagamento conhecido até t0 (pagamento posterior "
                   "a t0 conta como aberto)",
        "tipo": "contagem (créditos)"},
    "valor_relativo_anterior": {
        "o_que_mede": "o valor do IPTU anterior do imóvel comparado ao valor típico daquele ano",
        "calculo": "principal lançado no exercício anterior ÷ mediana do principal de todos os imóveis no mesmo "
                   "exercício; ausente sem exercício anterior (2021)",
        "tipo": "razão (1 = valor típico)"},
    "idade_divida_dias": {
        "o_que_mede": "há quanto tempo a dívida venceu",
        "calculo": "dias entre o vencimento do crédito e t0 (data da fotografia da carteira)",
        "tipo": "dias"},
    "dias_desde_inscricao": {
        "o_que_mede": "há quanto tempo a dívida foi inscrita em dívida ativa",
        "calculo": "dias entre a inscrição em dívida ativa e t0",
        "tipo": "dias"},
    "valor_relativo_credito": {
        "o_que_mede": "o tamanho desta dívida comparado ao valor típico do mesmo exercício",
        "calculo": "principal do crédito ÷ mediana do principal no mesmo exercício",
        "tipo": "razão (1 = valor típico)"},
    "creditos_inscritos_abertos_imovel": {
        "o_que_mede": "quantas dívidas do mesmo imóvel estão inscritas e em aberto",
        "calculo": "créditos do imóvel inscritos até t0 e sem pagamento conhecido em t0",
        "tipo": "contagem (créditos)"},
    "inadimplencias_imovel_t0": {
        "o_que_mede": "quantos IPTUs do imóvel ficaram sem pagamento no vencimento até t0",
        "calculo": "contagem dos créditos do imóvel vencidos antes de t0 e inadimplentes no vencimento",
        "tipo": "contagem (créditos)"},
    "imovel_desocupado": {
        "o_que_mede": "se o imóvel não tem morador permanente (vago ou de uso ocasional) segundo o cadastro",
        "calculo": "1 se o cadastro registra o imóvel sem morador permanente, 0 se não; na base sintética v3, sorteado "
                   "com a proporção de domicílios vagos e de uso ocasional do setor no Censo 2022",
        "tipo": "binária (0 ou 1)"},
    "inadimplente_ultimo_exercicio": {
        "o_que_mede": "se o IPTU mais recente já vencido do imóvel ficou sem pagamento no vencimento",
        "calculo": "1 se o crédito de vencimento mais recente anterior a t0 foi inadimplente no vencimento, 0 se não",
        "tipo": "binária (0 ou 1)"},
}
MOMENTO = {"M1": "t0 = 1º de janeiro do exercício, antes do vencimento de 10/03",
           "M2": "t0 = data da fotografia da carteira inscrita e aberta"}
# o desfecho do M1 é a inadimplência; o do M2, o pagamento: o sentido do efeito se diz em termos de cada um
SENTIDO = {"M1": ("aumenta o risco de inadimplência", "reduz o risco de inadimplência"),
           "M2": ("aumenta a chance de pagamento", "reduz a chance de pagamento")}


def _matriz(df: pd.DataFrame, atributos: tuple[str, ...]) -> pd.DataFrame:
    return cast(pd.DataFrame, df.loc[:, list(atributos)]).astype(float)


def _presentes(x: pd.Series) -> np.ndarray:
    v = x.to_numpy(dtype=float)
    return v[~np.isnan(v)]


def _descritivas(x: pd.Series) -> dict:
    v, presente = x.to_numpy(dtype=float), _presentes(x)
    vazio = len(presente) == 0
    return {"n_treino": int(len(v)), "ausente_treino": float(np.mean(np.isnan(v))) if len(v) else math.nan,
            "minimo": math.nan if vazio else float(presente.min()),
            "mediana": math.nan if vazio else float(np.median(presente)),
            "maximo": math.nan if vazio else float(presente.max()), "valores_distintos": int(len(np.unique(presente)))}


def _no_teste(treino: pd.Series, teste: pd.Series) -> dict:
    """Valores do teste e quanto deles cai fora da faixa do treino: ali o modelo extrapola o que aprendeu."""
    a, b = _presentes(treino), _presentes(teste)
    ausente = float(np.mean(np.isnan(teste.to_numpy(dtype=float)))) if len(teste) else math.nan
    if len(a) == 0 or len(b) == 0:
        return {"ausente_teste": ausente, "teste_minimo": math.nan, "teste_maximo": math.nan,
                "teste_fora_da_faixa_do_treino": math.nan}
    fora = float(np.mean((b < a.min()) | (b > a.max())))
    return {"ausente_teste": ausente, "teste_minimo": float(b.min()), "teste_maximo": float(b.max()),
            "teste_fora_da_faixa_do_treino": fora}


def _so_identifica_o_periodo(df: pd.DataFrame, atributo: str) -> bool:
    """Verdadeiro se a variável tem um único valor em cada data de decisão: então ela mede o período, não o imóvel."""
    if PERIODO not in df.columns or df[PERIODO].nunique() < 2:
        return False
    return bool(df.groupby(PERIODO)[atributo].nunique(dropna=False).max() == 1)


def _partes_do_pipeline(lin: explicacao.Linear) -> tuple[object, object]:
    numericos = lin.pipeline.named_steps["prep"].named_transformers_["numericos"]
    return numericos.named_steps["imputar"], numericos.named_steps["escalar"]


def dicionario_tarefa(tarefa: str, modelo: object, atributos: tuple[str, ...], treino: pd.DataFrame,
                      teste: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por variável de entrada, na ordem do contrato: definição, valores no treino e no teste, ausência."""
    lin = explicacao.decompor(modelo, atributos)
    imputar, _ = _partes_do_pipeline(lin)
    com_indicador = {lin.atributo_de[k] for k, nome in enumerate(lin.colunas) if explicacao.AUSENCIA in nome}
    linhas = []
    for k, atributo in enumerate(atributos):
        x_treino, x_teste = cast(pd.Series, treino[atributo]), cast(pd.Series, teste[atributo])
        linhas.append({"tarefa": tarefa, "ordem": k + 1, "atributo": atributo, **DEFINICOES[atributo],
                       "momento": MOMENTO[tarefa], **_descritivas(x_treino), **_no_teste(x_treino, x_teste),
                       "so_identifica_o_periodo_no_treino": _so_identifica_o_periodo(treino, atributo),
                       "valor_se_ausente": float(getattr(imputar, "statistics_")[k]),
                       "indicador_de_ausencia": atributo in com_indicador})
    return pd.DataFrame(linhas)


def _efeito(tarefa: str, coef: float, contribuicao: np.ndarray) -> str:
    """Leitura do efeito: igual para todos no teste, quase nulo pelo peso, ou o sentido em que move o risco."""
    if len(contribuicao) and float(np.ptp(contribuicao)) < CONSTANTE:
        return IGUAL_PARA_TODOS
    if abs(coef) < QUASE_NULO:
        return "quase nulo"
    return SENTIDO[tarefa][0] if coef > 0 else SENTIDO[tarefa][1]


def componentes(tarefa: str, modelo: object, atributos: tuple[str, ...], teste: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por coluna da matriz do modelo (variáveis e indicadores de ausência): a equação inteira."""
    lin = explicacao.decompor(modelo, atributos)
    imputar, escalar = _partes_do_pipeline(lin)
    z = np.asarray(lin.pipeline.named_steps["prep"].transform(_matriz(teste, atributos)), dtype=float)
    phi = z * lin.coef
    media, desvio = getattr(escalar, "mean_"), getattr(escalar, "scale_")
    linhas = []
    for k, nome in enumerate(lin.colunas):
        atributo, indicador = lin.atributo_de[k], explicacao.AUSENCIA in nome
        coef, c = float(lin.coef[k]), phi[:, k]
        linhas.append({"tarefa": tarefa, "ordem": k + 1, "coluna": nome.removeprefix(explicacao.PREFIXO),
                       "atributo": atributo, "papel": "indicador de ausência" if indicador else "variável",
                       "valor_se_ausente": math.nan if indicador
                       else float(getattr(imputar, "statistics_")[atributos.index(atributo)]),
                       "media_padronizacao": float(media[k]), "dp_padronizacao": float(desvio[k]),
                       "coef_log_chance_por_dp": coef, "coef_log_chance_por_unidade": coef / float(desvio[k]),
                       "contrib_teste_min": float(c.min()), "contrib_teste_p05": float(np.quantile(c, 0.05)),
                       "contrib_teste_p95": float(np.quantile(c, 0.95)), "contrib_teste_max": float(c.max()),
                       "efeito": _efeito(tarefa, coef, c)})
    return pd.DataFrame(linhas)


def intercepto(modelo: object, atributos: tuple[str, ...]) -> float:
    return explicacao.decompor(modelo, atributos).intercepto


def risco_no_teste(modelo: object, atributos: tuple[str, ...], teste: pd.DataFrame) -> dict[str, float]:
    """Distribuição da probabilidade prevista no teste, refeita pela soma exata intercepto + Σφ."""
    lin = explicacao.decompor(modelo, atributos)
    _, logito = explicacao.contribuicoes(lin, _matriz(teste, atributos))
    p = 1.0 / (1.0 + np.exp(-logito))
    return {"minimo": float(p.min()), "p05": float(np.quantile(p, 0.05)), "mediana": float(np.median(p)),
            "p95": float(np.quantile(p, 0.95)), "maximo": float(p.max())}
