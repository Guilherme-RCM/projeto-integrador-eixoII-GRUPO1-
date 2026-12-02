"""Serviço do painel Qt: a ponte entre a interface e pipeline.ml.painel, sem regra de negócio nova.

A interface Qt não lê arquivo nem calcula indicador por conta própria; pede tudo a esta classe, que só
encadeia as funções puras já testadas do painel (as mesmas do Streamlit) e guarda o lote carregado. Por isso,
os números da interface principal e os da reserva são sempre os mesmos. Nada aqui importa o Qt, e por isso o
serviço é testado sem janela.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field, replace
from pathlib import Path

import pandas as pd

from pipeline.ml import painel
from pipeline.ml.painel import ErroLote, Lote, Selecao

RAIZ = Path(__file__).resolve().parent.parent.parent
FAIXAS = ("ALTA", "MEDIA", "BAIXA")
NOMES_FAIXA = {"ALTA": "Alta", "MEDIA": "Média", "BAIXA": "Baixa"}
NOMES_MODELO = {"dummy": "Dummy (prevalência)", "regressao_logistica": "Regressão logística",
                "arvore_decisao": "Árvore de decisão", "random_forest": "Random Forest"}
MEDIDAS = {"taxa_observada": "Inadimplência observada (M1)", "risco_previsto": "Risco previsto (M1)",
           "valor_esperado_centavos": "Valor esperado (M2)"}


def pastas_padrao() -> tuple[Path, Path]:
    """Pastas padrão do painel Qt (pacote v3 governado por padrão).

    O lote histórico da Sprint 4 (reports/sprint4/lote, anterior ao E3) permanece congelado apenas para
    conferência de reprodutibilidade e não abre na interface sem PI2_PERMITIR_LOTE_HISTORICO_S4=1.
    """
    lote = Path(os.environ.get("PI2_LOTE_SPRINT4", RAIZ / "reports" / "sprint5" / "lote"))
    modelos = Path(os.environ.get("PI2_MODELOS_SPRINT4", RAIZ / "models" / "sprint5" / "v3"))
    lote_s4 = (RAIZ / "reports" / "sprint4" / "lote").resolve()
    lote_resolvido = (lote if lote.is_absolute() else RAIZ / lote).resolve()
    if lote_resolvido == lote_s4 and os.environ.get("PI2_PERMITIR_LOTE_HISTORICO_S4") != "1":
        raise ErroLote(
            "[Gate A01] O lote histórico reports/sprint4/lote é anterior à proteção do IPTU Social (E3) e está "
            "bloqueado para uso no painel operacional. Use o lote governado padrão (reports/sprint5/lote)."
        )
    return lote, modelos


def numero(n: float | int) -> str:
    """Inteiro com separador de milhar brasileiro (52.510)."""
    return f"{int(n):,}".replace(",", ".")


def percentual(x: float, casas: int = 1) -> str:
    return f"{100 * x:.{casas}f}%".replace(".", ",")


def decimal(x: float, casas: int = 3) -> str:
    return f"{x:.{casas}f}".replace(".", ",")


@dataclass(frozen=True)
class Estado:
    """O que o analista escolheu: filtros, ordenação do ranking e quantos devedores mostrar."""
    regioes: tuple[str, ...] = ()
    faixas: tuple[str, ...] = ()
    setores: tuple[str, ...] = ()
    ordem: str = "valor_esperado"
    k: int = 50

    def filtro(self) -> painel.Filtro:
        return painel.Filtro(self.regioes, self.setores, self.faixas)

    def com(self, **mudancas: object) -> Estado:
        return replace(self, **mudancas)  # type: ignore[arg-type]


@dataclass
class Painel:
    """Lote carregado e verificado, com as consultas que as telas fazem."""
    pasta_lote: Path
    pasta_modelos: Path
    lote: Lote | None = None
    assinatura: str = ""
    erros: list[str] = field(default_factory=list)

    def carregar(self) -> Lote:
        """Lê o lote ativo pela mesma função do Streamlit; ErroLote sobe com a mensagem clara do painel."""
        self.assinatura = painel.assinatura_lote(self.pasta_lote, self.pasta_modelos)
        self.lote = painel.carregar_lote(self.pasta_lote, self.pasta_modelos)
        return self.lote

    def exigir(self) -> Lote:
        if self.lote is None:
            raise ErroLote("nenhum lote carregado")
        return self.lote

    def ha_lote_novo(self) -> bool:
        """O ponteiro ou o pacote mudaram desde a última carga (outra publicação, por exemplo)."""
        return painel.assinatura_lote(self.pasta_lote, self.pasta_modelos) != self.assinatura

    def manifesto(self) -> dict:
        return self.exigir().manifesto

    def opcoes(self) -> dict[str, list[str]]:
        devedores = self.exigir().devedores
        return {"regioes": sorted(map(str, devedores["regiao"].dropna().unique())),
                "setores": sorted(map(str, devedores["cd_setor"].dropna().unique())), "faixas": list(FAIXAS)}

    def nomes_faixa(self) -> dict[str, str]:
        return painel.legenda_faixas(self.manifesto()["politica"])

    def selecionar(self, estado: Estado) -> Selecao:
        return painel.selecionar(self.exigir(), estado.filtro())

    def indicadores(self, sel: Selecao) -> dict:
        return painel.projecao(sel.creditos)

    def faixas(self, sel: Selecao) -> pd.DataFrame:
        return painel.por_faixa(sel.devedores)

    def ranking(self, sel: Selecao, estado: Estado) -> pd.DataFrame:
        return painel.ranking(sel.devedores, estado.ordem, estado.k)

    def mapa(self, sel: Selecao) -> pd.DataFrame:
        return painel.mapa_setores(sel.risco, sel.creditos, int(self.manifesto()["politica"]["k_minimo_imoveis"]))

    def creditos_do_devedor(self, sel: Selecao, id_imovel: object) -> pd.DataFrame:
        creditos = sel.creditos
        return creditos.loc[creditos["id_imovel"].astype(str) == str(id_imovel)].sort_values("exercicio")

    def faixa_do_score(self) -> tuple[float, float]:
        score = self.exigir().devedores["score_devedor"]
        return float(score.min()), float(score.max())

    def exportar(self, sel: Selecao, caminho: Path) -> int:
        """Os créditos dos devedores selecionados, no mesmo formato da exportação do Streamlit."""
        Path(caminho).write_bytes(sel.creditos.to_csv(index=False, sep=";").encode("utf-8-sig"))
        return len(sel.creditos)

    def modelo_no_teste(self, tarefa: str) -> dict:
        """Métricas do modelo escolhido no teste congelado, lidas da comparação publicada no lote."""
        c = self.exigir().comparacao
        linha = c.loc[(c["tarefa"] == tarefa) & (c["conjunto"] == "teste") & c["escolhido"].astype(bool)]
        if linha.empty:
            return {}
        return {k: (v.item() if hasattr(v, "item") else v) for k, v in linha.iloc[0].to_dict().items()}

    def comparacao_no_teste(self) -> pd.DataFrame:
        c = self.exigir().comparacao
        return c.loc[c["conjunto"] == "teste"].reset_index(drop=True)

    def achado_m2(self) -> dict | None:
        return painel.achado_m2(self.exigir())

    def precisao_no_topo(self, fracao: float = 0.1) -> float:
        return painel.precisao_no_topo(self.exigir().risco, fracao)
