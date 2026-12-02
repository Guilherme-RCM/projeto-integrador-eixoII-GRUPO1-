"""Dicionário das variáveis usadas para treinar o pacote v2 (M1 e M2), gerado do próprio pacote.

Grava em reports/sprint5/variaveis/:
- dicionario_variaveis.csv — uma linha por variável de entrada (definição, cálculo, valores no treino e no teste);
- parametros_do_modelo.csv — uma linha por coluna da matriz do modelo (imputação, padronização, peso e
  contribuição ao logito no teste), o que permite refazer o risco de qualquer crédito;
- dicionario_variaveis.json — os dois, mais o alvo, a população, as janelas, o intercepto, a distribuição do risco
  no teste e as colunas que o modelo NÃO vê (conferidas contra dados.PROIBIDAS).
O Model Card (seção 2) é preenchido a partir desses arquivos.

Uso: python scripts/dicionario_variaveis_sprint5.py   (≈ 1 min: refaz os conjuntos pelo protocolo)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from pipeline.governanca import variaveis  # noqa: E402
from pipeline.ml import artefatos, config, dados, experimento, pacote  # noqa: E402
from pipeline.tabelas import escrever_tabela  # noqa: E402

PROTOCOLO = RAIZ / "configs" / "sprint5_v3.yaml"
SAIDA = RAIZ / "reports" / "sprint5" / "variaveis"
NAO_VISTAS = {
    "o rótulo e as colunas brutas do crédito que podem olhar para depois de t0 (o código só as lê para construir o "
    "rótulo e, filtradas até t0, para calcular as variáveis acima)":
        ["alvo", "inadimplente", "data_pagamento", "data_inscricao", "situacao_corte", "saldo_corte_centavos",
         "valor_pago_centavos", "tempo_inadimplencia_dias", "meses_inadimplencia", "faixa_tempo_inadimplencia"],
    "valores calibrados com dado posterior ao lançamento (o principal do exercício que o M1 prevê foi ajustado "
    "à arrecadação real do mesmo ano)":
        ["valor_principal_centavos", "faixa_valor", "indice_sazonal_mes_vencimento"],
    "renda e território (proibidos como atributo; guardados só para a auditoria de equidade)":
        ["renda_media", "z_renda", "quintil_renda", "cd_setor", "quadra_principal", "densidade_hab_km2", "tipo",
         "regiao"],
    "identificadores": ["id_credito", "id_imovel"],
    "proteção do IPTU Social (decide quem sai da base; nunca é atributo)":
        ["beneficiario_iptu_social", "protegido_iptu_social", "categoria", "vigente_desde", "vigente_ate"],
}
PRE_PROCESSAMENTO = [
    "imputação pela mediana do treino, com indicador de ausência para as variáveis que tiveram ausência no treino",
    "padronização (média 0 e desvio 1, com média e desvio do treino)",
    "regressão logística com penalização L2: logito(p) = intercepto + Σ peso × (x − média) ÷ desvio",
    "limiar de decisão fixo, escolhido pelo F1 máximo na validação"]


def conferir_nao_vistas() -> None:
    """O Model Card diz que a lista vem de dados.PROIBIDAS: os grupos têm de cobri-la exatamente."""
    listadas = [c for colunas in NAO_VISTAS.values() for c in colunas]
    if len(listadas) != len(set(listadas)) or set(listadas) != set(dados.PROIBIDAS):
        raise SystemExit(f"grupos de colunas não vistas divergem de dados.PROIBIDAS: "
                         f"faltam {sorted(set(dados.PROIBIDAS) - set(listadas))}, "
                         f"sobram {sorted(set(listadas) - set(dados.PROIBIDAS))}")


def _tarefa(ctx: experimento.Contexto, pasta: Path, tarefa: str, m: dict) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    atributos = tuple(m["atributos"])
    modelo = artefatos.carregar_modelo(pasta, m["arquivo"])
    c = experimento.conjuntos(ctx, tarefa).conjuntos
    dados.matriz(c.treino, atributos)          # recusa se alguma variável estiver na lista de proibidas
    b0 = variaveis.intercepto(modelo, atributos)
    resumo = {**pacote.PERGUNTAS[tarefa], "atributos": list(atributos), "hiperparametros": m["hiperparametros"],
              "limiar": m["limiar"], "intercepto": b0, "intercepto_como_probabilidade": 1 / (1 + math.exp(-b0)),
              "periodos": m["periodos"], "n_treino": int(len(c.treino)), "n_teste": int(len(c.teste)),
              "prevalencia_treino": m["prevalencia_treino"],
              "risco_no_teste": variaveis.risco_no_teste(modelo, atributos, c.teste)}
    return (variaveis.dicionario_tarefa(tarefa, modelo, atributos, c.treino, c.teste),
            variaveis.componentes(tarefa, modelo, atributos, c.teste), resumo)


def main() -> int:
    conferir_nao_vistas()
    p = config.carregar(PROTOCOLO)
    pasta = RAIZ / p.pasta_modelos
    meta = artefatos.ler_metadados(pasta)
    ctx = experimento.preparar(RAIZ, PROTOCOLO)
    dicionarios, parametros, tarefas = [], [], {}
    for tarefa in ("M1", "M2"):
        d, c, r = _tarefa(ctx, pasta, tarefa, meta["modelos"][tarefa])
        dicionarios.append(d)
        parametros.append(c)
        tarefas[tarefa] = r
    dicionario, parametro = pd.concat(dicionarios, ignore_index=True), pd.concat(parametros, ignore_index=True)
    SAIDA.mkdir(parents=True, exist_ok=True)
    escrever_tabela(SAIDA / "dicionario_variaveis.csv", dicionario)
    escrever_tabela(SAIDA / "parametros_do_modelo.csv", parametro)
    resumo = {"versao_modelo": meta["versao_modelo"], "protocolo_sha256": meta["protocolo_sha256"],
              "pre_processamento": PRE_PROCESSAMENTO, "nao_vistas": NAO_VISTAS, "tarefas": tarefas,
              "variaveis": dicionario.to_dict(orient="records"), "parametros": parametro.to_dict(orient="records")}
    (SAIDA / "dicionario_variaveis.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2, default=str)
                                                     + "\n", encoding="utf-8", newline="\n")
    with pd.option_context("display.width", 250, "display.max_columns", 20):
        print(dicionario[["tarefa", "atributo", "minimo", "maximo", "ausente_treino", "ausente_teste", "teste_minimo",
                          "teste_maximo", "teste_fora_da_faixa_do_treino", "so_identifica_o_periodo_no_treino"]])
        print(parametro[["tarefa", "coluna", "media_padronizacao", "dp_padronizacao", "coef_log_chance_por_dp",
                         "contrib_teste_min", "contrib_teste_p05", "contrib_teste_p95", "contrib_teste_max", "efeito"]])
    print(json.dumps({t: {"intercepto": r["intercepto"], "p_intercepto": r["intercepto_como_probabilidade"],
                          "prev": r["prevalencia_treino"], "risco": r["risco_no_teste"]} for t, r in tarefas.items()},
                     ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
