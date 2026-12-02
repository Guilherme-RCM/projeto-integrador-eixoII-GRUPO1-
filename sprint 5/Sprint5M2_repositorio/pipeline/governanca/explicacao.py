"""Explicação exata do M1 (RIA, seção 3; LGPD, art. 20, § 1º): SHAP linear, carta ao contribuinte e avaliação.

Por que é exata. O M1 v2 é uma regressão logística sobre atributos imputados pela mediana e padronizados
pela média e pelo desvio do próprio treino. Para um modelo linear com atributos tratados como
independentes, o valor SHAP do atributo j é φⱼ = βⱼ (xⱼ − E[xⱼ]) (Lundberg e Lee, 2017); como a
padronização zera a média de cada coluna no treino, φⱼ = βⱼ · zⱼ e o valor de base é o intercepto. A soma
φ₀ + Σφⱼ reproduz o logito da probabilidade publicada, sem amostragem e sem a biblioteca `shap`; o teste de
fidelidade confere isso em todo o conjunto de teste. O indicador de ausência de um atributo soma-se ao
próprio atributo, para que a carta fale de cinco fatores, e não de colunas internas.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.frozen import FrozenEstimator
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

PREFIXO, AUSENCIA = "numericos__", "missingindicator_"
DESCRICAO = {
    "inadimplente_exercicio_anterior": "o IPTU do ano anterior ficou sem pagamento até o vencimento",
    "inadimplencias_anteriores": "quantos IPTUs anteriores do imóvel ficaram sem pagamento no vencimento",
    "exercicios_anteriores": "quantos anos de IPTU anteriores o imóvel tem no histórico",
    "debitos_abertos_t0": "quantos débitos anteriores estavam em aberto em 1º de janeiro",
    "valor_relativo_anterior": "o valor do IPTU anterior comparado ao valor típico (mediana) do mesmo ano",
}


@dataclass(frozen=True)
class Linear:
    """Pedaços do pipeline que a explicação usa: transformação, coeficientes e nomes."""
    pipeline: Pipeline
    colunas: tuple[str, ...]          # colunas transformadas (com os indicadores de ausência)
    atributo_de: tuple[str, ...]      # atributo original de cada coluna transformada
    coef: np.ndarray
    intercepto: float
    atributos: tuple[str, ...]


def desembrulhar(modelo: object) -> Pipeline:
    """Desembrulha FixedThresholdClassifier → FrozenEstimator → Pipeline."""
    interno = getattr(modelo, "estimator_", getattr(modelo, "estimator", modelo))
    if isinstance(interno, FrozenEstimator):
        interno = interno.estimator
    if not isinstance(interno, Pipeline) or not isinstance(interno.named_steps.get("modelo"), LogisticRegression):
        raise TypeError("a explicação exata (SHAP linear) só vale para o pipeline com regressão logística")
    return interno


def decompor(modelo: object, atributos: tuple[str, ...]) -> Linear:
    pipe = desembrulhar(modelo)
    nomes = tuple(str(n) for n in pipe.named_steps["prep"].get_feature_names_out())
    originais = tuple(n.removeprefix(PREFIXO).removeprefix(AUSENCIA) for n in nomes)
    if set(originais) - set(atributos):
        raise ValueError(f"colunas transformadas sem atributo de origem: {sorted(set(originais) - set(atributos))}")
    lr = pipe.named_steps["modelo"]
    return Linear(pipe, nomes, originais, np.asarray(lr.coef_[0], dtype=float), float(lr.intercept_[0]), atributos)


def contribuicoes(lin: Linear, X: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray]:
    """φ por atributo original (log-chance) e o logito reconstruído φ₀ + Σφ, linha a linha."""
    z = np.asarray(lin.pipeline.named_steps["prep"].transform(X), dtype=float)
    phi_colunas = z * lin.coef
    phi = pd.DataFrame(0.0, index=X.index, columns=list(lin.atributos))
    for k, atributo in enumerate(lin.atributo_de):
        phi[atributo] += phi_colunas[:, k]
    return phi, lin.intercepto + phi_colunas.sum(axis=1)


def logito(p: np.ndarray) -> np.ndarray:
    p = np.clip(np.asarray(p, dtype=float), 1e-15, 1 - 1e-15)
    return np.log(p / (1 - p))


def fidelidade(lin: Linear, modelo: object, X: pd.DataFrame) -> float:
    """Maior |φ₀ + Σφ − logito(p)| no conjunto: zero (a menos do arredondamento) prova a exatidão."""
    _, reconstruido = contribuicoes(lin, X)
    prob = np.asarray(modelo.predict_proba(X))[:, 1]  # type: ignore[attr-defined]
    return float(np.max(np.abs(reconstruido - logito(prob))))


def estabilidade(lin: Linear, phi: pd.DataFrame, X: pd.DataFrame, indice: int, k: int) -> dict:
    """Similaridade (cosseno) entre a explicação do exemplo e a dos k vizinhos mais próximos no espaço do modelo."""
    z = np.asarray(lin.pipeline.named_steps["prep"].transform(X), dtype=float)
    distancia = np.linalg.norm(z - z[indice], axis=1)
    distancia[indice] = np.inf
    vizinhos = np.argsort(distancia, kind="stable")[:k]
    alvo, outros = phi.to_numpy()[indice], phi.to_numpy()[vizinhos]
    cos = outros @ alvo / (np.linalg.norm(outros, axis=1) * np.linalg.norm(alvo) + 1e-12)
    mesmo_topo = [_topo(phi.iloc[v], 1) == _topo(phi.iloc[indice], 1) for v in vizinhos]
    return {"vizinhos": int(k), "cosseno_medio": float(np.mean(cos)), "cosseno_minimo": float(np.min(cos)),
            "fracao_mesmo_fator_principal": float(np.mean(mesmo_topo))}


def _topo(linha: pd.Series, n: int) -> list[str]:
    return [str(k) for k in linha.abs().sort_values(ascending=False, kind="stable").index[:n]]


def _numeros(linha: pd.Series) -> dict[str, float]:
    """Linha do pandas como dicionário de floats (NaN preservado), para contas escalares sem ambiguidade de tipo."""
    return {str(k): float(v) for k, v in zip(linha.index, linha.to_numpy(dtype=float))}


def contrafactual(lin: Linear, x: pd.Series, limiar: float, acionaveis: tuple[str, ...]) -> list[dict]:
    """Menor redução inteira de um atributo acionável que leva o risco abaixo do limiar (Wachter et al., 2017)."""
    escalar = lin.pipeline.named_steps["prep"].named_transformers_["numericos"].named_steps["escalar"]
    alvo = float(logito(np.array([limiar]))[0])
    atual = float(contribuicoes(lin, x.to_frame().T.astype(float))[1][0])
    valores = _numeros(x)
    saida = []
    for atributo in acionaveis:
        k = lin.colunas.index(PREFIXO + atributo)
        efeito = float(lin.coef[k]) / float(escalar.scale_[k])     # mudança no logito por unidade do atributo
        valor = 0.0 if math.isnan(valores[atributo]) else valores[atributo]
        if efeito <= 0 or atual < alvo:
            saida.append({"atributo": atributo, "possivel": False, "efeito_por_unidade": efeito})
            continue
        necessario = math.ceil((atual - alvo) / efeito - 1e-12)
        saida.append({"atributo": atributo, "efeito_por_unidade": efeito, "valor_atual": valor,
                      "reducao_necessaria": necessario, "possivel": bool(necessario <= valor)})
    return saida


def importancia_global(modelo: object, X: pd.DataFrame, y: np.ndarray, repeticoes: int, semente: int) -> pd.DataFrame:
    """Importância por permutação na validação (queda da average precision quando o atributo é embaralhado)."""
    r = permutation_importance(modelo, X, y, scoring="average_precision", n_repeats=repeticoes, random_state=semente)
    imp = r["importances_mean"] if isinstance(r, dict) else r.importances_mean  # type: ignore[union-attr]
    dp = r["importances_std"] if isinstance(r, dict) else r.importances_std  # type: ignore[union-attr]
    return pd.DataFrame({"atributo": list(X.columns), "queda_average_precision": imp, "desvio": dp}).sort_values(
        "queda_average_precision", ascending=False, kind="stable", ignore_index=True)


def carta(phi: pd.Series, x: pd.Series, prob: float, limiar: float, base: float, fatores: int,
          contra: list[dict]) -> dict:
    """Explicação em linguagem simples: o que o modelo estimou, por quê, e o que mudaria o resultado."""
    principais = []
    valores, contrib = _numeros(x), _numeros(phi)
    log_chance = float(logito(np.array([prob]))[0])
    for atributo in _topo(phi, fatores):
        principais.append({"atributo": atributo, "descricao": DESCRICAO.get(atributo, atributo),
                           "valor": None if math.isnan(valores[atributo]) else valores[atributo],
                           "contribuicao_log_chance": contrib[atributo],
                           "sentido": "aumentou" if contrib[atributo] > 0 else "diminuiu",
                           "probabilidade_sem_este_fator": 1 / (1 + math.exp(-(log_chance - contrib[atributo])))})
    return {"probabilidade": prob, "limiar": limiar, "marcado": bool(prob >= limiar),
            "probabilidade_base": float(1 / (1 + math.exp(-base))), "fatores": principais, "contrafactual": contra}
