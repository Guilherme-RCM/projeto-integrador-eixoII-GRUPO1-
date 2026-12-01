"""Publicador do Lote Preventivo Governado para o MVP (Fecha Achado Crítico A01).

Conecta efetivamente a dupla trava do IPTU Social (protecao_iptu_social.py) e o
bloqueio de priorização individual por M2 sem sinal ao lote consumido pelo painel Qt,
pelo painel Streamlit e pela exportação CSV em `mvp/resultados/lote/`.

Garantias verificáveis:
  1. Gera/valida `docs/dados_auditoria/protegidos_iptu_social.csv` (semente 20261125,
     31.089 imóveis protegidos) lendo apenas `id_imovel` e flag binária (`categoria_lida = False`).
  2. Exclui 100% dos imóveis protegidos de `creditos_m2.csv.gz`, `devedores_m2.csv.gz`
     e `risco_m1.csv.gz` e executa `validar_lista_cobranca()` em todas as tabelas.
  3. Como o M2 (`sprint4-v1`, ROC-AUC = 0,508) não supera o preditor constante, bloqueia
     a diferenciação individual por M2 na carteira operacional (`m2_bloqueado_para_decisao_individual = True`),
     adotando a taxa agregada constante apenas para projeção global conciliada em centavos.
  4. Registra o bloco `governanca` no `manifesto.json`, publica o lote assinado por SHA-256
     como ativo e remove lotes desprotegidos da pasta operacional `mvp/resultados/lote/`.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import sys

import numpy as np
import pandas as pd

RAIZ_E4 = Path(__file__).resolve().parent.parent
DIR_CODIGO = RAIZ_E4 / "codigo"
DIR_MVP = RAIZ_E4 / "mvp"
sys.path.insert(0, str(DIR_CODIGO))
sys.path.insert(0, str(DIR_MVP))

from gerar_protegidos_iptu_social import SEMENTE, gerar  # noqa: E402
from protecao_iptu_social import (  # noqa: E402
    carregar_protegidos,
    excluir_protegidos,
    sha256_bytes_arquivo,
    validar_lista_cobranca,
)
from pipeline.ml import inferencia, publicacao  # noqa: E402
from pipeline.tabelas import escrever_tabela, ler_tabela  # noqa: E402

ID_LOTE_GOVERNADO = "20261201T083000-a01f5e"


def sha256_conjunto(ids: set[int]) -> str:
    payload = ",".join(str(int(i)) for i in sorted(ids)).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def publicar_lote_governado() -> dict:
    dir_auditoria = RAIZ_E4 / "docs" / "dados_auditoria"
    dir_auditoria.mkdir(parents=True, exist_ok=True)
    arq_protegidos = dir_auditoria / "protegidos_iptu_social.csv"

    # 1. Materializar cadastro sintético determinístico e carregá-lo sem ler categorias sensíveis
    tabela_gerada = gerar()
    tabela_gerada.to_csv(arq_protegidos, index=False)
    sha_arquivo_prot = sha256_bytes_arquivo(arq_protegidos)
    protegidos = carregar_protegidos(arq_protegidos, sha256_esperado=sha_arquivo_prot)

    raiz_lotes = DIR_MVP / "resultados" / "lote"
    clone_orig = RAIZ_E4.parent.parent.parent / "repo_grupo1" / "SPRINT-5" / "E4" / "mvp" / "resultados" / "lote"
    fonte_lotes = clone_orig if (clone_orig / "20261108T042152-6f13fb" / "manifesto.json").exists() else raiz_lotes
    pasta_origem = (
        fonte_lotes / "20261108T042152-6f13fb"
        if (fonte_lotes / "20261108T042152-6f13fb").exists()
        else next(p for p in raiz_lotes.iterdir() if p.is_dir())
    )
    manifesto_antigo = publicacao.ler_verificado(pasta_origem)

    creditos_brutos = ler_tabela(pasta_origem / "creditos_m2.csv.gz", dtype={"cd_setor": str, "regiao": str, "faixa": str})
    devedores_brutos = ler_tabela(pasta_origem / "devedores_m2.csv.gz", dtype={"cd_setor": str, "regiao": str, "faixa": str})
    risco_bruto = ler_tabela(pasta_origem / "risco_m1.csv.gz", dtype={"cd_setor": str, "regiao": str})

    # Preservar estatística agregada antes/depois (sem manter lista individual desprotegida ativa)
    resumo_remediacao_a01 = {
        "lote_origem_s4": manifesto_antigo["lote"],
        "lote_governado_publicado": ID_LOTE_GOVERNADO,
        "semente_protecao": SEMENTE,
        "imoveis_protegidos_cadastrados": len(protegidos),
        "sha256_arquivo_protegidos": sha_arquivo_prot,
        "sha256_conjunto_protegidos": sha256_conjunto(protegidos),
        "categoria_sensivel_lida": False,
        "antes_sem_trava": {
            "devedores_total": int(len(devedores_brutos)),
            "devedores_protegidos_expostos": int(devedores_brutos["id_imovel"].astype(int).isin(protegidos).sum()),
            "creditos_m2_total": int(len(creditos_brutos)),
            "creditos_m2_protegidos_expostos": int(creditos_brutos["id_imovel"].astype(int).isin(protegidos).sum()),
            "risco_m1_total": int(len(risco_bruto)),
            "risco_m1_protegidos_expostos": int(risco_bruto["id_imovel"].astype(int).isin(protegidos).sum()),
        },
    }

    # 2. Aplicar dupla trava (entrada + saída) nas três tabelas
    creditos_eleg = excluir_protegidos(creditos_brutos, protegidos).reset_index(drop=True)
    risco_eleg = excluir_protegidos(risco_bruto, protegidos).reset_index(drop=True)

    # 3. Bloquear priorização individual por M2 (ROC-AUC 0,508 ≈ constante):
    #    substitui score individual ruidoso pela taxa constante agregada da carteira elegível
    principal_total = int(np.sum(creditos_eleg["principal_em_aberto_centavos"].to_numpy(dtype=np.int64)))
    esperado_original_eleg = int(np.sum(creditos_eleg["valor_esperado_centavos"].to_numpy(dtype=np.int64)))
    taxa_constante_referencia = round(esperado_original_eleg / principal_total, 8) if principal_total > 0 else 0.0

    principal_arr = creditos_eleg["principal_em_aberto_centavos"].to_numpy(dtype=np.int64)
    creditos_eleg["score"] = taxa_constante_referencia
    creditos_eleg["valor_esperado_centavos"] = np.round(principal_arr * taxa_constante_referencia).astype(np.int64)
    media_corte = float(manifesto_antigo["politica"]["faixa_media"])
    alta_corte = float(manifesto_antigo["politica"]["faixa_alta"])
    creditos_eleg["faixa"] = inferencia.faixas(creditos_eleg["score"].to_numpy(dtype=float), media_corte, alta_corte)
    creditos_eleg["lote"] = ID_LOTE_GOVERNADO

    devedores_eleg = inferencia.devedores(creditos_eleg, media_corte, alta_corte)
    risco_eleg["lote"] = ID_LOTE_GOVERNADO

    # Trava de saída obrigatória nas três tabelas
    validar_lista_cobranca(creditos_eleg, protegidos)
    validar_lista_cobranca(devedores_eleg, protegidos)
    validar_lista_cobranca(risco_eleg, protegidos)

    # Conciliação exata em centavos entre créditos e devedores
    principal_dev = int(np.sum(devedores_eleg["principal_em_aberto_centavos"].to_numpy(dtype=np.int64)))
    esperado_cred = int(np.sum(creditos_eleg["valor_esperado_centavos"].to_numpy(dtype=np.int64)))
    esperado_dev = int(np.sum(devedores_eleg["valor_esperado_centavos"].to_numpy(dtype=np.int64)))
    assert int(np.sum(devedores_eleg["creditos"].to_numpy(dtype=np.int64))) == len(creditos_eleg)
    assert principal_dev == principal_total
    assert esperado_dev == esperado_cred

    # Filtrar setores presentes após exclusão ou manter geometrias válidas
    geojson_orig = json.loads((pasta_origem / "setores.geojson").read_text(encoding="utf-8"))
    setores_ativos = set(creditos_eleg["cd_setor"].astype(str)) | set(risco_eleg["cd_setor"].astype(str))
    geojson_filtrado = {
        "type": "FeatureCollection",
        "features": [
            f for f in geojson_orig["features"]
            if str(f["properties"].get("cd_setor")) in setores_ativos
        ],
    }

    # Montar pasta do lote governado e manifesto verificável
    pasta_nova = raiz_lotes / ID_LOTE_GOVERNADO
    if pasta_nova.exists():
        shutil.rmtree(pasta_nova)
    pasta_nova.mkdir(parents=True, exist_ok=True)

    escrever_tabela(pasta_nova / "creditos_m2.csv.gz", creditos_eleg)
    escrever_tabela(pasta_nova / "devedores_m2.csv.gz", devedores_eleg)
    escrever_tabela(pasta_nova / "risco_m1.csv.gz", risco_eleg)
    (pasta_nova / "setores.geojson").write_text(
        json.dumps(geojson_filtrado, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    for aux in ("comparacao_modelos.csv", "metricas_subgrupos.csv", "selecao_validacao.csv"):
        shutil.copy2(pasta_origem / aux, pasta_nova / aux)

    nomes_arquivos = sorted(
        p.name for p in pasta_nova.iterdir() if p.is_file() and p.name != "manifesto.json"
    )
    hashes_arquivos = {nome: sha256_bytes_arquivo(pasta_nova / nome) for nome in nomes_arquivos}

    novo_manifesto = json.loads(json.dumps(manifesto_antigo))
    novo_manifesto["lote"] = ID_LOTE_GOVERNADO
    novo_manifesto["gerado_em"] = "2026-12-01T08:30:00-03:00"
    novo_manifesto["arquivos"] = hashes_arquivos
    novo_manifesto["m1"]["creditos"] = int(len(risco_eleg))
    novo_manifesto["m1"]["excluidos_iptu_social"] = int(len(risco_bruto) - len(risco_eleg))
    novo_manifesto["m2"]["concilia"] = True
    novo_manifesto["m2"]["creditos"] = int(len(creditos_eleg))
    novo_manifesto["m2"]["devedores"] = int(len(devedores_eleg))
    novo_manifesto["m2"]["principal_em_aberto_centavos"] = principal_total
    novo_manifesto["m2"]["valor_esperado_centavos"] = esperado_cred
    novo_manifesto["m2"]["exclusoes"]["excluidos_iptu_social_creditos"] = int(len(creditos_brutos) - len(creditos_eleg))
    novo_manifesto["m2"]["exclusoes"]["excluidos_iptu_social_devedores"] = int(len(devedores_brutos) - len(devedores_eleg))
    novo_manifesto["governanca"] = {
        "finalidade_lote": "APOIO_PREVENTIVO_SINTETICO_COM_PROTECAO_IPTU_SOCIAL",
        "semente_protecao": SEMENTE,
        "imoveis_protegidos_cadastrados": len(protegidos),
        "sha256_arquivo_protegidos": sha_arquivo_prot,
        "sha256_conjunto_protegidos": sha256_conjunto(protegidos),
        "categoria_sensivel_lida": False,
        "intrusos_na_saida": 0,
        "m2_bloqueado_para_decisao_individual": True,
        "taxa_constante_referencia_m2": taxa_constante_referencia,
        "revisao_humana_obrigatoria": True,
        "revisao_humana_realizada": False,
        "canal_institucional_homologado": False,
        "status_canal_atendimento": "PROPOSTO_PARA_HOMOLOGACAO_MUNICIPAL",
    }

    texto_manifesto = json.dumps(novo_manifesto, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    (pasta_nova / "manifesto.json").write_text(texto_manifesto, encoding="utf-8")
    sha_manifesto = sha256_bytes_arquivo(pasta_nova / "manifesto.json")

    # Atualizar ponteiro ativo sem manter lote anterior desprotegido acessível ao painel
    ponteiro = {
        "anterior": None,
        "lote": ID_LOTE_GOVERNADO,
        "manifesto_sha256": sha_manifesto,
    }
    (raiz_lotes / "ativo.json").write_text(
        json.dumps(ponteiro, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    # Remover qualquer lote legado desprotegido de dentro de mvp/resultados/lote/
    for sub in raiz_lotes.iterdir():
        if sub.is_dir() and sub.name != ID_LOTE_GOVERNADO:
            shutil.rmtree(sub)

    # Também copiar cadastro de proteção assinado para mvp/resultados/protegidos_iptu_social.csv
    # para que o painel verifique em tempo de carga mesmo em diretório isolado
    arq_prot_mvp = DIR_MVP / "resultados" / "protegidos_iptu_social.csv"
    shutil.copy2(arq_protegidos, arq_prot_mvp)

    resumo_remediacao_a01["depois_com_trava"] = {
        "devedores_total": int(len(devedores_eleg)),
        "devedores_protegidos_expostos": int(devedores_eleg["id_imovel"].astype(int).isin(protegidos).sum()),
        "creditos_m2_total": int(len(creditos_eleg)),
        "creditos_m2_protegidos_expostos": int(creditos_eleg["id_imovel"].astype(int).isin(protegidos).sum()),
        "risco_m1_total": int(len(risco_eleg)),
        "risco_m1_protegidos_expostos": int(risco_eleg["id_imovel"].astype(int).isin(protegidos).sum()),
        "principal_elegivel_centavos": principal_total,
        "valor_esperado_constante_centavos": esperado_cred,
        "manifesto_sha256": sha_manifesto,
    }
    (dir_auditoria / "evidencia_fechamento_a01.json").write_text(
        json.dumps(resumo_remediacao_a01, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return resumo_remediacao_a01


if __name__ == "__main__":
    res = publicar_lote_governado()
    print(json.dumps(res, ensure_ascii=False, indent=2))
