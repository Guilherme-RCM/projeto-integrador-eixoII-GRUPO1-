"""Testa se a arrecadação real de Palmas (2010–2025) basta para calibrar a recuperação da dívida ativa de IPTU.

Resultado registrado (anexo B do RIA): NÃO basta. Só com o fluxo anual de recebimentos, o ajuste vai para a
borda dos limites e o intervalo de 95% de π cobre quase todo o intervalo [0, 1]: a série é quase estável enquanto
o IPTU do exercício cresce, e o modelo a explica como "estoque antigo pagando devagar". Por isso o cenário da
Sprint 5 (`scripts/cenario_recuperacao.py`) usa o ESTOQUE oficial do SICONFI, que identifica a taxa do estoque.

Pergunta. Que fração da dívida inscrita um dia é paga (π) e com que velocidade (λ) os pagadores pagam?

Modelo (cura por mistura; Dirick, Claeskens e Baesens, 2017): uma dívida inscrita é paga algum dia com
probabilidade π; quem paga, paga após um tempo exponencial de taxa λ (anos). Os que nunca pagam ficam no
estoque, e por isso a taxa agregada cai com a idade da dívida (Vaupel, Manton e Stallard, 1979).

Coortes. A dívida inscrita em cada ano vem da arrecadação real do IPTU do exercício e das premissas da
Sprint 3 (`pipeline/simulacao/parametros.py`): lançado = principal arrecadado / (1 − 0,33); 33% ficam
inadimplentes no vencimento; 45% deles pagam antes da inscrição, um ano depois. A dívida inscrita antes da
série (coortes anteriores a 2011) entra como um estoque legado de pagadores, que se esgota à mesma taxa λ.

Ajuste. Mínimos quadrados no logaritmo da arrecadação anual de "IPTU – dívida ativa" (principal), com perda
robusta (soft L1), para que anos de programa de parcelamento não dominem o ajuste; intervalo de 95% por
bootstrap dos resíduos (Efron, 1979). É a lógica do método dos momentos (McFadden, 1989): escolher os
parâmetros que fazem o modelo reproduzir os momentos observados.

Limites. A série real tem lacuna em 2018 e o valor da API de 2017 está sob suspeita (Sprint 3, D-REC-05);
ambos os anos de arrecadação do exercício são interpolados. O resultado depende das premissas da Sprint 3
(33% e 45%), e a receita inclui recuperação por programas de parcelamento e por execução judicial.

Uso: python scripts/calibrar_recuperacao.py   (grava reports/sprint5/recuperacao/)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from pipeline.simulacao.parametros import ParametrosSimulacao  # noqa: E402
from pipeline.tabelas import ler_tabela  # noqa: E402

SAIDA = RAIZ / "reports" / "sprint5" / "recuperacao"
ANOS_AJUSTE = [a for a in range(2011, 2026) if a != 2018]   # 2018: lacuna declarada da série
INTERPOLADOS = (2017, 2018)                                  # arrecadação do exercício sob suspeita ou ausente
INICIO_INSCRICAO = 0.30                                      # fração do ano já passada na inscrição (março + folga)
SEMENTE, REAMOSTRAS = 20261124, 2000


def series() -> tuple[dict[int, float], dict[int, float]]:
    """Arrecadação anual nominal (R$ milhões) do IPTU do exercício (P) e da dívida ativa do IPTU (R)."""
    t = ler_tabela(RAIZ / "data" / "pronto" / "receita_tributaria.csv", dtype={"ano": int})
    t = t.loc[(t["tributo"] == "IPTU") & (t["ano"] <= 2025)]
    soma = t.groupby(["componente", "ano"])["valor_nominal_centavos"].sum() / 1e8
    principal = {int(a): float(v) for a, v in soma["PRINCIPAL"].items()}
    divida = {int(a): float(v) for a, v in soma["DIVIDA_ATIVA"].items()}
    a, b = principal[2016], principal[2019]                    # interpolação geométrica entre anos confiáveis
    for k, ano in enumerate(INTERPOLADOS, start=1):
        principal[ano] = a * (b / a) ** (k / 3)
    return principal, divida


def inscricoes(principal: dict[int, float]) -> dict[int, float]:
    """Dívida inscrita no ano c+1 a partir do exercício c, pelas premissas da Sprint 3."""
    p = ParametrosSimulacao()
    fator = p.taxa_inadimplencia_alvo * (1 - p.prob_pagar_antes_inscricao) / (1 - p.taxa_inadimplencia_alvo)
    return {ano + 1: fator * v for ano, v in principal.items()}


def previsto(theta: np.ndarray, insc: dict[int, float], anos: list[int]) -> np.ndarray:
    """Recebimentos anuais da dívida ativa: coortes conhecidas mais o estoque legado de pagadores."""
    pi, lam, legado = theta
    saida = []
    for y in anos:
        total = legado * np.exp(-lam * (y - 2011))
        for c, valor in insc.items():
            inicio, fim = max(0.0, y - c - INICIO_INSCRICAO), y + 1 - c - INICIO_INSCRICAO
            if fim > 0:
                total += valor * pi * (np.exp(-lam * inicio) - np.exp(-lam * fim))
        saida.append(total)
    return np.asarray(saida)


def ajustar(insc: dict[int, float], anos: list[int], observado: np.ndarray) -> np.ndarray:
    residuo = lambda th: np.log(previsto(th, insc, anos)) - np.log(observado)  # noqa: E731
    r = least_squares(residuo, x0=[0.5, 0.5, 5.0], bounds=([0.01, 0.01, 0.0], [1.0, 5.0, 100.0]),
                      loss="soft_l1", f_scale=0.3)
    return r.x


def main() -> int:
    principal, divida = series()
    insc = inscricoes(principal)
    obs = np.array([divida[a] for a in ANOS_AJUSTE])
    theta = ajustar(insc, ANOS_AJUSTE, obs)
    ajuste = previsto(theta, insc, ANOS_AJUSTE)
    residuos = np.log(obs) - np.log(ajuste)
    rng = np.random.default_rng(SEMENTE)
    boot = np.array([ajustar(insc, ANOS_AJUSTE, ajuste * np.exp(rng.choice(residuos, len(residuos))))
                     for _ in range(REAMOSTRAS)])
    ic = {nome: [float(np.quantile(boot[:, k], 0.025)), float(np.quantile(boot[:, k], 0.975))]
          for k, nome in enumerate(("pi", "lambda", "legado"))}
    pi, lam = float(theta[0]), float(theta[1])
    resultado = {
        "modelo": "cura por mistura: P(pagar algum dia) = pi; tempo até pagar ~ exponencial(lambda) nos pagadores",
        "pi": pi, "lambda_por_ano": lam, "legado_milhoes": float(theta[2]), "ic95_bootstrap": ic,
        "identificado": bool(ic["pi"][1] - ic["pi"][0] < 0.5 and ic["lambda"][1] - ic["lambda"][0] < 1.0),
        "prob_pagar_no_1o_ano_apos_inscricao": pi * (1 - np.exp(-lam)),
        "prob_pagar_no_1o_ano_ic95": [float(np.quantile(boot[:, 0] * (1 - np.exp(-boot[:, 1])), q)) for q in (0.025, 0.975)],
        "comparacao_premissa_sprint3": "12% ao ano, constante, para toda dívida inscrita",
        "anos_ajuste": ANOS_AJUSTE, "anos_interpolados_no_exercicio": list(INTERPOLADOS),
        "observado_milhoes": dict(zip(map(str, ANOS_AJUSTE), np.round(obs, 3).tolist())),
        "ajustado_milhoes": dict(zip(map(str, ANOS_AJUSTE), np.round(ajuste, 3).tolist())),
        "inscricoes_milhoes": {str(k): round(v, 3) for k, v in sorted(insc.items())},
        "reamostras": REAMOSTRAS, "semente": SEMENTE,
        "premissas": {"inadimplencia_no_vencimento": 0.33, "paga_antes_da_inscricao": 0.45, "inscricao_apos_dias": 365}}
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / "calibracao.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n",
                                          encoding="utf-8", newline="\n")
    print(json.dumps({k: resultado[k] for k in ("pi", "lambda_por_ano", "legado_milhoes", "ic95_bootstrap",
                                                  "prob_pagar_no_1o_ano_apos_inscricao", "prob_pagar_no_1o_ano_ic95")},
                     indent=1))
    for a, o, f in zip(ANOS_AJUSTE, obs, ajuste):
        print(f"  {a}: observado {o:6.2f}  ajustado {f:6.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
