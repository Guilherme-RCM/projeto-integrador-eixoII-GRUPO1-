"""Figuras da Sprint 5 (RIA), no estilo das sprints anteriores: título que afirma o achado, subtítulo com
recorte e período, marca SIMULADO e rótulos diretos (a paleta do projeto passa no validador de daltonismo,
mas o verde tem contraste baixo com o fundo; por isso o valor vai escrito ao lado de cada marca).
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from pipeline.eda import estilo as e

PAINEIS = (("taxa_selecao", "marcados"), ("tpr", "verdadeiros positivos (recall)"),
           ("fpr", "falsos positivos"))


def _pontos(ax, tabela: pd.DataFrame, coluna: str, cor: str, deslocamento: float = 0.0, rotular: bool = True) -> None:
    x = np.arange(len(tabela)) + deslocamento
    v = tabela[coluna].to_numpy(dtype=float)
    inf, sup = tabela[f"{coluna}_ic_inf"].to_numpy(dtype=float), tabela[f"{coluna}_ic_sup"].to_numpy(dtype=float)
    ax.errorbar(x, v, yerr=[v - inf, sup - v], fmt="o", color=cor, markersize=6, elinewidth=1.4, capsize=0,
                markeredgecolor=e.SUPERFICIE, zorder=3)
    if rotular:
        for xi, vi in zip(x, v):
            ax.annotate(f"{e.br(100 * vi, 1)}%", (xi, vi), xytext=(7, 0), textcoords="offset points", va="center",
                        fontsize=7.5, color=e.TINTA_SECUNDARIA)


def equidade_por_grupo(tabela: pd.DataFrame, titulo: str, subtitulo: str, rotulo_x: str) -> Figure:
    """Três painéis (marcados, verdadeiros positivos, falsos positivos) com o intervalo de Wilson de 95%."""
    e.aplicar()
    fig, eixos = plt.subplots(1, 3, figsize=(9.6, 3.9), layout="constrained", sharey=True)
    for ax, (coluna, nome) in zip(eixos, PAINEIS):
        _pontos(ax, tabela, coluna, e.CATEGORICAS[0])
        ax.set_xticks(np.arange(len(tabela)), tabela["valor"].astype(str))
        ax.set_xlabel(rotulo_x)
        ax.set_title(nome, loc="left", fontsize=9, color=e.TINTA)
        ax.set_xlim(-0.5, len(tabela) - 0.2)
        e.marcar_simulado(ax)
        marca = ax.texts[-1]          # a marca d'água de 58 pt não cabe num painel estreito: fica menor e
        marca.set_fontsize(30)        # fora do cálculo do layout, que senão espreme o eixo para acomodá-la
        marca.set_in_layout(False)
    eixos[0].set_ylim(0, 1)
    eixos[0].yaxis.set_major_formatter(lambda v, _: f"{e.br(100 * v)}%")
    fig.suptitle(f"{titulo}\n{subtitulo}", x=0.01, ha="left", fontsize=10.5, fontweight="semibold", color=e.TINTA)
    return fig


def mitigacao(tabelas: dict[str, pd.DataFrame], titulo: str, subtitulo: str) -> Figure:
    """Taxa de falsos positivos por quintil em cada regra de decisão (pontos lado a lado, com intervalo)."""
    fig, ax = e.figura(8.2, 4.1)
    deslocamentos = np.linspace(-0.22, 0.22, len(tabelas))
    for (nome, tabela), cor, d in zip(tabelas.items(), e.CATEGORICAS, deslocamentos):
        _pontos(ax, tabela, "fpr", cor, d, rotular=False)
        ax.plot([], [], "o", color=cor, label=nome)
        ultimo = len(tabela) - 1
        ax.annotate(f"{e.br(100 * float(tabela['fpr'].iloc[ultimo]), 1)}%", (ultimo + d, float(tabela["fpr"].iloc[ultimo])),
                    xytext=(8, 0), textcoords="offset points", va="center", fontsize=7.5, color=e.TINTA_SECUNDARIA)
        ax.annotate(f"{e.br(100 * float(tabela['fpr'].iloc[0]), 1)}%", (d, float(tabela["fpr"].iloc[0])),
                    xytext=(-8, 0), textcoords="offset points", va="center", ha="right", fontsize=7.5,
                    color=e.TINTA_SECUNDARIA)
    primeira = next(iter(tabelas.values()))
    ax.set_xticks(np.arange(len(primeira)), primeira["valor"].astype(str))
    ax.set_xlabel("quintil de renda do setor (1 = mais pobre)")
    ax.set_ylabel("taxa de falsos positivos")
    ax.yaxis.set_major_formatter(lambda v, _: f"{e.br(100 * v)}%")
    ax.set_xlim(-0.8, len(primeira) - 0.2)
    ax.legend(loc="upper right")
    e.cabecalho(fig, ax, titulo, subtitulo)
    e.marcar_simulado(ax)
    return fig


def contribuicoes(fatores: pd.Series, base: float, final: float, titulo: str, subtitulo: str,
                  rotulos: dict[str, str]) -> Figure:
    """Barras horizontais com a contribuição de cada fator (log-chance), da base ao risco do exemplo."""
    fig, ax = e.figura(8.2, 3.9)
    ordem = fatores.reindex(fatores.abs().sort_values(ascending=True, kind="stable").index)
    y = np.arange(len(ordem))
    cores = [e.CATEGORICAS[1] if v > 0 else e.CATEGORICAS[0] for v in ordem.to_numpy(dtype=float)]
    ax.barh(y, ordem.to_numpy(dtype=float), height=0.5, color=cores, zorder=2)
    for yi, v in zip(y, ordem.to_numpy(dtype=float)):
        ax.annotate(f"{'+' if v > 0 else '−'}{e.br(abs(v), 2)}", (v, yi), xytext=(5 if v > 0 else -5, 0),
                    textcoords="offset points", va="center", ha="left" if v > 0 else "right", fontsize=7.5,
                    color=e.TINTA_SECUNDARIA)
    ax.set_yticks(y, [rotulos.get(str(k), str(k)) for k in ordem.index])
    ax.axvline(0, color=e.EIXO, linewidth=0.8)
    ax.grid(axis="x")
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("contribuição para a log-chance de não pagar (laranja aumenta, azul diminui)")
    limite = float(np.max(np.abs(ordem.to_numpy(dtype=float)))) * 1.35
    ax.set_xlim(-limite, limite)
    e.cabecalho(fig, ax, titulo, subtitulo)
    e.rodape(ax, f"base (crédito típico do treino): {e.br(100 * base, 1)}% · este crédito: {e.br(100 * final, 1)}%",
             deslocamento_pt=-30)
    e.marcar_simulado(ax)
    return fig
