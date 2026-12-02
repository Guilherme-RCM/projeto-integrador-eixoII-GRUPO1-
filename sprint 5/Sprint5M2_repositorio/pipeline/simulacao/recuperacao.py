"""Recuperação da dívida ativa por cura em mistura (cenário do anexo B, ADR-ML-14; regra do pacote v3, ADR-ML-15).

A simulação oficial da Sprint 3 dá a toda dívida inscrita a mesma probabilidade anual de pagamento (12%).
Este módulo propõe uma regra alternativa, com forma da literatura e nível ancorado em dado real de Palmas:

- Forma: modelo de cura por mistura (Farewell, 1982; Amico e Van Keilegom, 2018), usado em crédito para separar
  se e quando o evento ocorre (Tong, Mues e Thomas, 2012; Dirick, Claeskens e Baesens, 2017). Uma dívida
  inscrita será paga algum dia com probabilidade π_i; quem paga, paga depois de um tempo exponencial de taxa λ.
  Os que nunca pagam ficam no estoque, e por isso a taxa do estoque cai com a idade da dívida (Vaupel, Manton e
  Stallard, 1979).
- Heterogeneidade: logito(π_i) = α + g_valor·z(log valor relativo do imóvel) + g_hist·z(atrasos anteriores)
  + g_desocupado·z(imóvel sem morador permanente). As direções vêm da literatura sobre inadimplência de imposto
  predial: mais inadimplência em imóveis de menor valor e em imóveis não ocupados pelo dono (Alm, Hodge, Sands e
  Skidmore, 2014; Gobbo e Raiher, 2021), abandono quando esperar compensa (O'Flaherty, 1990) e persistência do
  atraso (premissa da Sprint 3). As magnitudes são premissas, com sensibilidade.
- Nível: λ é escolhido para que o estoque simulado com a história real das inscrições de Palmas tenha a mesma
  taxa anual de recuperação observada no estoque oficial (SICONFI + NUCLEOGOV), mediana de 2016 a 2025.

Funções puras, sem rede nem banco: recebem tabelas e parâmetros e devolvem tabelas.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

INICIO_INSCRICAO = 0.30          # fração do ano já passada quando a dívida é inscrita (março + folga)
PRESCRICAO_ANOS = 5.0            # CTN, art. 174: o pagador típico precisa pagar antes de a cobrança prescrever


@dataclass(frozen=True)
class Recuperacao:
    pi: float                    # fração média das dívidas inscritas que um dia é paga
    lam: float                   # taxa (por ano) do tempo até o pagamento, entre os que pagam
    g_valor: float = 0.0         # efeito do valor relativo do imóvel no logito de π
    g_hist: float = 0.0          # efeito dos atrasos anteriores no logito de π
    semente: int = 20261124
    g_desocupado: float = 0.0    # efeito do imóvel sem morador permanente (vago ou de uso ocasional) no logito de π


def taxa_observada(estoque: dict[int, float], recebido: dict[int, float]) -> pd.DataFrame:
    """Taxa anual = recebido de dívida ativa no ano ÷ estoque no fim do ano anterior (dados oficiais)."""
    linhas = [{"ano": a, "estoque_inicio": estoque[a - 1], "recebido": recebido[a], "taxa": recebido[a] / estoque[a - 1]}
              for a in sorted(recebido) if a - 1 in estoque and estoque[a - 1] > 0]
    return pd.DataFrame(linhas)


def _parcela_paga(lam: float, inicio: float, fim: float) -> float:
    """Fração dos pagadores de uma coorte que paga entre `inicio` e `fim` anos depois da inscrição."""
    inicio, fim = max(0.0, inicio), max(0.0, fim)
    return math.exp(-lam * inicio) - math.exp(-lam * fim)


def taxas_coortes(inscricoes: dict[int, float], pi: float, lam: float, anos: list[int]) -> np.ndarray:
    """Taxa anual de recuperação do estoque no modelo de coortes (mesma definição do dado oficial)."""
    taxas = []
    for y in anos:
        estoque = recebido = 0.0
        for c, valor in inscricoes.items():
            idade = y - c - INICIO_INSCRICAO          # anos desde a inscrição no início do ano y
            if idade > 0:
                estoque += valor * ((1 - pi) + pi * math.exp(-lam * idade))
            if idade + 1 > 0:
                recebido += valor * pi * _parcela_paga(lam, idade, idade + 1)
        taxas.append(recebido / estoque if estoque > 0 else math.nan)
    return np.asarray(taxas)


def calibrar_lambda(inscricoes: dict[int, float], pi: float, alvo: float, anos: list[int]) -> dict:
    """λ que reproduz a mediana da taxa observada, entre os λ em que o pagador típico paga antes da prescrição.

    A taxa do estoque não é monotônica em λ (pagador muito lento ou muito rápido quase não aparece no estoque
    no início do ano); por isso a busca é numa grade, e vence a menor raiz com mediana de pagamento ≤ 5 anos.
    """
    grade = np.exp(np.linspace(math.log(0.02), math.log(20.0), 800))
    medianas = np.array([np.nanmedian(taxas_coortes(inscricoes, pi, lam, anos)) for lam in grade])
    minimo = math.log(2) / PRESCRICAO_ANOS
    sinal = np.sign(medianas - alvo)
    raizes = [float(grade[i] + (grade[i + 1] - grade[i]) * (alvo - medianas[i]) / (medianas[i + 1] - medianas[i]))
              for i in range(len(grade) - 1) if sinal[i] != sinal[i + 1]]
    validas = [r for r in raizes if r >= minimo]
    if validas:
        lam = min(validas)
        return {"lam": lam, "exata": True, "raizes": raizes, "mediana_pagamento_anos": math.log(2) / lam}
    candidatos = grade >= minimo
    i = int(np.argmin(np.abs(medianas - alvo) + np.where(candidatos, 0.0, np.inf)))
    return {"lam": float(grade[i]), "exata": False, "raizes": raizes, "mediana_pagamento_anos": math.log(2) / grade[i],
            "taxa_obtida": float(medianas[i])}


def _padronizar(x: np.ndarray) -> np.ndarray:
    desvio = float(np.std(x))
    return (x - float(np.mean(x))) / desvio if desvio > 0 else np.zeros_like(x, dtype=float)


def probabilidade_pagar(valor_relativo: np.ndarray, atrasos: np.ndarray, r: Recuperacao,
                        desocupado: np.ndarray | None = None) -> np.ndarray:
    """π_i com média igual a r.pi (bisseção no intercepto α); a desocupação só entra se for informada."""
    termo = r.g_valor * _padronizar(np.log(valor_relativo)) + r.g_hist * _padronizar(atrasos.astype(float))
    if desocupado is not None:
        termo = termo + r.g_desocupado * _padronizar(desocupado.astype(float))
    baixo, alto = -30.0, 30.0
    for _ in range(200):
        meio = (baixo + alto) / 2
        if float(np.mean(1 / (1 + np.exp(-(meio + termo))))) < r.pi:
            baixo = meio
        else:
            alto = meio
    return 1 / (1 + np.exp(-((baixo + alto) / 2 + termo)))


def atrasos_anteriores(base: pd.DataFrame) -> np.ndarray:
    """Exercícios anteriores do mesmo imóvel que ficaram sem pagamento no vencimento (alinhado à base)."""
    ordem = base.sort_values(["id_imovel", "exercicio"], kind="stable")
    acumulado = ordem.groupby("id_imovel")["inadimplente"].cumsum() - ordem["inadimplente"]
    return acumulado.reindex(base.index).to_numpy(dtype=float)


def sortear_desocupacao(setor_do_imovel: pd.Series, taxa_por_setor: pd.Series, semente: int) -> pd.Series:
    """Imóvel sem morador permanente (1) ou ocupado (0), sorteado com a taxa do seu setor (vagos + uso ocasional).

    Setor sem taxa (sem domicílio no Censo ou com célula sob sigilo) recebe a média dos setores com taxa.
    """
    taxas = taxa_por_setor.dropna().clip(0.0, 1.0)
    p = setor_do_imovel.map(taxas).fillna(float(taxas.mean())).to_numpy(dtype=float)
    sorteio = np.random.default_rng(semente).random(len(p))
    return pd.Series((sorteio < p).astype(int), index=setor_do_imovel.index, name="imovel_desocupado")


def reamostrar_pagamentos(base: pd.DataFrame, valor_imovel: pd.Series, r: Recuperacao,
                          corte: np.datetime64, desocupado_imovel: pd.Series | None = None) -> pd.DataFrame:
    """Refaz o pagamento das dívidas inscritas pela regra de cura em mistura; o resto da base não muda."""
    nova = base.copy()
    for coluna in ("data_inscricao", "data_pagamento"):   # a base lida do CSV traz as datas como texto
        nova[coluna] = pd.to_datetime(nova[coluna])
    inscrito = nova["data_inscricao"].notna().to_numpy()
    valor = valor_imovel.reindex(nova["id_imovel"].to_numpy()).to_numpy(dtype=float)
    desocupado = None if desocupado_imovel is None else \
        desocupado_imovel.reindex(nova["id_imovel"].to_numpy()).to_numpy(dtype=float)[inscrito]
    pi_i = probabilidade_pagar(valor[inscrito], atrasos_anteriores(nova)[inscrito], r, desocupado)
    rng = np.random.default_rng(r.semente)
    paga = rng.random(inscrito.sum()) < pi_i
    dias = np.ceil(rng.exponential(1.0, inscrito.sum()) / r.lam * 365).astype(np.int64)
    inscricao = nova.loc[inscrito, "data_inscricao"].to_numpy().astype("datetime64[D]")
    pagamento = inscricao + dias.astype("timedelta64[D]")
    pagamento = np.where(paga & (pagamento <= corte), pagamento, np.datetime64("NaT", "D"))
    nova.loc[inscrito, "data_pagamento"] = pd.to_datetime(pagamento)
    return nova
