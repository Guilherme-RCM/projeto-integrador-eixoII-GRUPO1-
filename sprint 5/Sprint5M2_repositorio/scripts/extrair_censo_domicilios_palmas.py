"""Extrai do pacote de dados brutos os indicadores de domicílio do Censo 2022 para os setores de Palmas.

Lê o zip `dados_brutos_prefeitura_ibge_2010-2026.zip` sem descompactá-lo por inteiro: cada arquivo do IBGE
(Agregados por Setores: básico e características do domicílio, partes 1 e 2) é copiado para uma pasta
temporária, lido em blocos e filtrado para o município de Palmas (1721000). Só entram contagens de domicílios
— nenhuma variável de cor ou raça, que o projeto não usa por serem dado sensível (LGPD, art. 5º, II) —, e as
células que o IBGE suprime por sigilo ("X") ficam ausentes, não zeradas.

Grava data/limpo/censo2022_domicilios_setores_palmas.csv e o arquivo de procedência ao lado.
Uso: python scripts/extrair_censo_domicilios_palmas.py <caminho do zip>
"""
from __future__ import annotations

import hashlib
import io
import json
import sys
import tempfile
import zipfile
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from pipeline.tabelas import escrever_tabela  # noqa: E402

MUNICIPIO = "1721000"
PASTA = "4_ibge_censo2022_coleta_2026-11-15/"
ARQUIVOS = {   # arquivo no pacote → (coluna do setor, variáveis lidas)
    "basico": ("Agregados_por_setores_basico_BR_20260520.zip", "CD_SETOR",
               ["v0001", "v0003", "v0005", "v0007", "v0008", "v0009"]),
    "domicilio1": ("Agregados_por_setores_caracteristicas_domicilio1_BR_20261021.zip", "setor",
                   ["V00001", "V00017", "V00047", "V00048", "V00049", "V00052"]),
    "domicilio2": ("Agregados_por_setores_caracteristicas_domicilio2_BR_20250417.zip", "setor",
                   ["V00111", "V00234", "V00235", "V00238", "V00309", "V00310", "V00312", "V00397", "V00398"]),
}
INDICADORES = {   # nome → (numerador, denominador, o que mede)
    "taxa_vacancia": (["v0009"], "v0003", "domicílios particulares permanentes vagos ÷ domicílios particulares"),
    "taxa_uso_ocasional": (["v0008"], "v0003", "domicílios de uso ocasional ÷ domicílios particulares"),
    "media_moradores": (["v0005"], None, "média de moradores por domicílio particular ocupado"),
    "prop_apartamento": (["V00049"], "V00001", "apartamentos ÷ domicílios ocupados"),
    "prop_casa_condominio": (["V00048"], "V00001", "casas de vila ou condomínio ÷ domicílios ocupados"),
    "prop_estrutura_degradada": (["V00052"], "V00001", "estrutura degradada ou inacabada ÷ domicílios ocupados"),
    "prop_um_morador": (["V00017"], "V00001", "domicílios com um morador ÷ domicílios ocupados"),
    "prop_agua_rede": (["V00111"], "V00001", "abastecidos pela rede geral de água ÷ domicílios ocupados"),
    "prop_esgoto_rede": (["V00309", "V00310"], "V00001", "esgoto na rede geral ou fossa ligada à rede ÷ ocupados"),
    "prop_fossa_rudimentar": (["V00312"], "V00001", "fossa rudimentar ou buraco ÷ domicílios ocupados"),
    "prop_lixo_coletado": (["V00397", "V00398"], "V00001", "lixo coletado ou em caçamba ÷ domicílios ocupados"),
    "prop_tres_banheiros": (["V00234", "V00235"], "V00001", "3 ou mais banheiros exclusivos ÷ domicílios ocupados"),
    "prop_sem_banheiro": (["V00238"], "V00001", "sem banheiro nem sanitário ÷ domicílios ocupados"),
}
SAIDA = RAIZ / "data" / "limpo" / "censo2022_domicilios_setores_palmas.csv"


def _sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def _ler_palmas(pacote: zipfile.ZipFile, interno: str, coluna_setor: str, variaveis: list[str],
                temporaria: Path) -> tuple[pd.DataFrame, str]:
    """Copia o zip do IBGE para a pasta temporária e lê só as linhas de Palmas, em blocos."""
    destino = temporaria / interno
    with pacote.open(PASTA + interno) as origem, destino.open("wb") as copia:
        while bloco := origem.read(1 << 22):
            copia.write(bloco)
    partes = []
    with zipfile.ZipFile(destino) as z, z.open(z.namelist()[0]) as csv:
        texto = io.TextIOWrapper(csv, encoding="latin-1")
        for bloco in pd.read_csv(texto, sep=";", dtype=str, usecols=[coluna_setor, *variaveis], chunksize=200_000):
            partes.append(bloco.loc[bloco[coluna_setor].str.startswith(MUNICIPIO)])
    df = pd.concat(partes).rename(columns={coluna_setor: "cd_setor"})
    return df, _sha256(destino)


def _numeros(df: pd.DataFrame) -> pd.DataFrame:
    """Converte para número; "X" (sigilo) e "." viram ausentes; decimal com vírgula."""
    return df.apply(lambda s: pd.to_numeric(s.str.replace(",", ".", regex=False), errors="coerce"))


def main(caminho_zip: Path) -> int:
    procedencia = {"fonte": "IBGE, Censo Demográfico 2022, Agregados por Setores Censitários (universo)",
                   "pacote": caminho_zip.name, "sha256_pacote": _sha256(caminho_zip), "municipio": MUNICIPIO,
                   "extraido_em": date.today().isoformat(), "arquivos": {}, "indicadores": {}}
    tabelas = []
    with zipfile.ZipFile(caminho_zip) as pacote, tempfile.TemporaryDirectory() as tmp:
        for nome, (interno, coluna, variaveis) in ARQUIVOS.items():
            df, sha = _ler_palmas(pacote, interno, coluna, variaveis, Path(tmp))
            brutos = df.set_index("cd_setor")[variaveis]
            procedencia["arquivos"][nome] = {"arquivo": interno, "sha256": sha, "setores": int(len(df)),
                                             "celulas_sigilosas": int(brutos.isin(["X"]).sum().sum())}
            tabelas.append(_numeros(brutos))
    base = pd.concat(tabelas, axis=1)
    saida = pd.DataFrame(index=base.index)
    for indicador, (numeradores, denominador, descricao) in INDICADORES.items():
        numerador = base[numeradores].sum(axis=1, min_count=len(numeradores))
        valor = numerador if denominador is None else numerador / base[denominador].replace(0, np.nan)
        saida[indicador] = valor.round(6)
        procedencia["indicadores"][indicador] = {"calculo": descricao, "variaveis": numeradores + ([denominador] if
                                                 denominador else []), "ausentes": int(valor.isna().sum())}
    saida = saida.reset_index().sort_values("cd_setor")
    escrever_tabela(SAIDA, saida)
    procedencia["setores"] = int(len(saida))
    procedencia["sha256_extrato"] = _sha256(SAIDA)
    SAIDA.with_suffix(".procedencia.json").write_text(json.dumps(procedencia, ensure_ascii=False, indent=2) + "\n",
                                                      encoding="utf-8", newline="\n")
    print(json.dumps({k: procedencia[k] for k in ("setores", "arquivos")}, ensure_ascii=False))
    print(saida.describe().T[["count", "mean", "min", "max"]].round(3).to_string())
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("uso: python scripts/extrair_censo_domicilios_palmas.py <dados_brutos_prefeitura_ibge_2010-2026.zip>")
    sys.exit(main(Path(sys.argv[1])))
