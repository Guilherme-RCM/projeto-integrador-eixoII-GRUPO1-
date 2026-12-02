"""Cadastro SINTÉTICO de beneficiários do IPTU Social (Sprint 5, E3).

Por que existe. A Sefin decide quem é isento pelo art. 20, II, do Código Tributário de Palmas (Lei
Complementar nº 285/2013): idosos com mais de 65 anos, aposentados, pensionistas e deficientes físicos
incapacitados para o trabalho, desde que, cumulativamente (§ 1º), tenham um único imóvel edificado,
renda mensal de até 2 salários mínimos, imóvel residencial e imposto inferior a 150 UFIP. A base do
projeto é sintética e não traz idade, renda, aposentadoria nem deficiência de ninguém; por isso este
script imita o cadastro de isenções que a Sefin manteria, para que a porta de proteção
(pipeline/governanca/protecao.py) tenha o que honrar.

Como sorteia. Cada imóvel sintético recebe a probabilidade
    logito(p) = a + beta_renda · (−z_renda do setor) + beta_idosos · (proporção de 60+ do setor, padronizada),
com `a` ajustado por bisseção até a média bater a taxa-alvo. A renda e a idade são AGREGADOS do setor
(Censo 2022), não da pessoa: o sorteio é uma hipótese ecológica, declarada no E3. A taxa-alvo de 5% é
hipótese: as notícias oficiais citam o total de imóveis isentos (30.304 em 2026, somando o inciso III,
automático), mas não o número do inciso II; por isso o script também mede a sensibilidade a 2,5% e 10%.

O que grava. data/protegido/cadastro_iptu_social.csv (id_imovel; categoria; vigente_desde; vigente_ate;
fonte) e a procedência ao lado, com os hashes. A categoria existe aqui porque o cadastro de origem precisa
dela para conceder a isenção; a cobrança não a lê (minimização, LGPD art. 6º, III).

Uso:
    python scripts/gerar_cadastro_iptu_social.py                 # cadastro oficial do projeto (taxa 5%)
    python scripts/gerar_cadastro_iptu_social.py --sensibilidade # só a tabela de sensibilidade (2,5%, 5%, 10%)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from pipeline.camadas import sha256_arquivo  # noqa: E402
from pipeline.tabelas import escrever_tabela, ler_tabela  # noqa: E402

IMOVEIS = RAIZ / "data" / "pronto" / "simulacao_imoveis.csv.gz"
BASE = RAIZ / "data" / "pronto" / "base_analitica_creditos.csv.gz"
CENSO = RAIZ / "data" / "limpo" / "sociodemografia_setores_censo2022.csv"
SAIDA = RAIZ / "data" / "protegido" / "cadastro_iptu_social.csv"
SENSIBILIDADE = RAIZ / "reports" / "sprint5" / "iptu_social_sensibilidade.csv"

SEMENTE = 20261123
TAXA_ALVO = 0.05
BETA_RENDA = 1.0
BETA_IDOSOS = 0.5
VIGENTE_DESDE = "2021-01-01"   # simplificação: isenção vigente em todo o período simulado (2021–2026)
# Proporções ARBITRÁRIAS entre as quatro categorias do art. 20, II: servem só para o teste por categoria.
CATEGORIAS = {"IDOSO_65_MAIS": 0.40, "APOSENTADO": 0.30, "PENSIONISTA": 0.15, "PESSOA_COM_DEFICIENCIA": 0.15}
BASE_LEGAL = ("Lei Complementar nº 285/2013 (Código Tributário de Palmas), art. 20, II, a–d, e § 1º; texto "
              "consolidado em legislativo.palmas.to.gov.br, versão de 21/02/2024, consultado em 23/11/2026")


def insumos() -> pd.DataFrame:
    """Imóvel, setor, z_renda do setor, proporção de 60+ do setor e quintil de renda (da base)."""
    imoveis = ler_tabela(IMOVEIS, usecols=["id_imovel", "cd_setor", "z_renda"], dtype={"cd_setor": str})
    censo = ler_tabela(CENSO, usecols=["cd_setor", "proporcao_60_mais_setor"], dtype={"cd_setor": str})
    quintil = (ler_tabela(BASE, usecols=["id_imovel", "quintil_renda"]).drop_duplicates("id_imovel"))
    tabela = imoveis.merge(censo, on="cd_setor", how="left", validate="many_to_one")
    tabela = tabela.merge(quintil, on="id_imovel", how="left", validate="one_to_one")
    if bool(tabela[["z_renda", "proporcao_60_mais_setor", "quintil_renda"]].isna().any().any()):
        raise ValueError("imóvel sem renda, idade do setor ou quintil: o sorteio não pode completar o dado")
    return tabela.sort_values("id_imovel", ignore_index=True)


def probabilidades(tabela: pd.DataFrame, taxa: float) -> np.ndarray:
    """Probabilidade por imóvel com a média igual à taxa-alvo (bisseção no intercepto)."""
    idosos = tabela["proporcao_60_mais_setor"].to_numpy(dtype=float)
    termo = (BETA_RENDA * -tabela["z_renda"].to_numpy(dtype=float)
             + BETA_IDOSOS * (idosos - idosos.mean()) / idosos.std())
    baixo, alto = -20.0, 20.0
    for _ in range(200):
        meio = (baixo + alto) / 2
        if float(np.mean(1 / (1 + np.exp(-(meio + termo))))) < taxa:
            baixo = meio
        else:
            alto = meio
    return 1 / (1 + np.exp(-((baixo + alto) / 2 + termo)))


def sortear(tabela: pd.DataFrame, taxa: float, semente: int = SEMENTE) -> pd.DataFrame:
    """Beneficiários sorteados, com categoria e vigência; a ordem fixa e a semente tornam o arquivo idêntico."""
    rng = np.random.default_rng(semente)
    escolhido = rng.random(len(tabela)) < probabilidades(tabela, taxa)
    beneficiarios = tabela.loc[escolhido, ["id_imovel", "quintil_renda"]].reset_index(drop=True)
    beneficiarios["categoria"] = rng.choice(list(CATEGORIAS), size=len(beneficiarios), p=list(CATEGORIAS.values()))
    beneficiarios["vigente_desde"] = VIGENTE_DESDE
    beneficiarios["vigente_ate"] = ""
    beneficiarios["fonte"] = "SINTETICO"
    return beneficiarios


def composicao(tabela: pd.DataFrame, beneficiarios: pd.DataFrame, taxa: float) -> list[dict]:
    """Quantos imóveis de cada quintil de renda ficam protegidos (para o E3 e para a sensibilidade)."""
    linhas = []
    for q, total in tabela.groupby("quintil_renda")["id_imovel"].count().items():
        protegidos = int((beneficiarios["quintil_renda"] == q).sum())
        linhas.append({"taxa_alvo": taxa, "quintil_renda": int(q), "imoveis": int(total), "protegidos": protegidos,
                       "fracao_protegida": round(protegidos / int(total), 6),
                       "fracao_dos_protegidos": round(protegidos / max(1, len(beneficiarios)), 6)})
    return linhas


def gravar(tabela: pd.DataFrame) -> dict:
    beneficiarios = sortear(tabela, TAXA_ALVO)
    colunas = ["id_imovel", "categoria", "vigente_desde", "vigente_ate", "fonte"]
    escrever_tabela(SAIDA, beneficiarios[colunas])
    procedencia = {
        "fonte": "SINTETICO", "gerador": "scripts/gerar_cadastro_iptu_social.py", "base_legal": BASE_LEGAL,
        "semente": SEMENTE, "taxa_alvo": TAXA_ALVO, "beta_renda": BETA_RENDA, "beta_idosos": BETA_IDOSOS,
        "vigente_desde": VIGENTE_DESDE, "proporcoes_categorias_arbitrarias": CATEGORIAS,
        "insumos_sha256": {str(p.relative_to(RAIZ).as_posix()): sha256_arquivo(p) for p in (IMOVEIS, BASE, CENSO)},
        "imoveis_no_universo": int(len(tabela)), "beneficiarios": int(len(beneficiarios)),
        "por_categoria": {k: int(v) for k, v in beneficiarios["categoria"].value_counts().sort_index().items()},
        "por_quintil": composicao(tabela, beneficiarios, TAXA_ALVO),
        "sha256_cadastro": sha256_arquivo(SAIDA),
        "nota": ("cadastro sintético: nenhum imóvel ou pessoa real; a renda e a idade usadas no sorteio são "
                 "agregados do setor censitário (hipótese ecológica). A cobrança lê só id_imovel e vigência.")}
    destino = SAIDA.with_name("cadastro_iptu_social.procedencia.json")
    destino.write_text(json.dumps(procedencia, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8", newline="\n")
    return procedencia


def sensibilidade(tabela: pd.DataFrame, taxas: tuple[float, ...] = (0.025, 0.05, 0.10)) -> pd.DataFrame:
    linhas = [linha for taxa in taxas for linha in composicao(tabela, sortear(tabela, taxa), taxa)]
    resultado = pd.DataFrame(linhas)
    escrever_tabela(SENSIBILIDADE, resultado)
    return resultado


def main(argv: list[str] | None = None) -> int:
    opcoes = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcoes.add_argument("--sensibilidade", action="store_true", help="só grava a tabela de sensibilidade")
    args = opcoes.parse_args(argv)
    tabela = insumos()
    if args.sensibilidade:
        print(sensibilidade(tabela).to_string(index=False))
        return 0
    p = gravar(tabela)
    print(f"cadastro: {p['beneficiarios']} beneficiários sintéticos de {p['imoveis_no_universo']} imóveis; "
          f"SHA-256 {p['sha256_cadastro']}")
    print(json.dumps(p["por_categoria"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
