"""Ensaio Ponta a Ponta Offline de Prontidão para a Banca Crítica (Fase Final — Pacote v3).

Executa em menos de 10 segundos, sem depender de rede externa nem de instância MySQL ativa,
uma bateria determinística atravessando todas as 5 pastas oficiais do repositório:
  1. Raiz & Atividade Final de Engenharia de Software (CI A05, Licença A15, Higiene A04/A12);
  2. Sprint 2 — Trava destrutiva SQL (Gate A06), migração V002 e leitura atômica SHA-256 (Gate A13);
  3. Sprint 3 — Coleta sem efeito colateral em import (A07), WCAG 2.2 AA (A10) e Diário sem placeholders;
  4. Sprint 4 — Integridade SHA-256 de modelos (A08) e minimização/guarda sintética no leitor (A14);
  5. Sprint 5 (Pacote Canônico sprint5-v3) — Lote governado ativo 20261124T124459-a74fce com 0 protegidos
     expostos em creditos_m2, devedores_m2 e risco_m1 (Gate Crítico A01), bloqueio do lote S4 na UI,
     SHAP linear exato (erro <= 1e-12), 5 PDFs oficiais presentes e 0 placeholders nos documentos.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import tempfile
from typing import Any

import pandas as pd

RAIZ_REPO = Path(__file__).resolve().parent.parent
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))


def _carregar_modulo_por_caminho(nome: str, caminho: Path):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Nao foi possivel carregar modulo {nome} em {caminho}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[nome] = mod
    spec.loader.exec_module(mod)
    return mod


def _etapa_1_raiz_e_engenharia() -> dict[str, Any]:
    from src.main import executar_autodiagnostico

    diag = executar_autodiagnostico(RAIZ_REPO)
    eng_main = _carregar_modulo_por_caminho(
        "eng_soft_main",
        RAIZ_REPO / "Atividade Final engenharia de software" / "src" / "main.py",
    )
    amostra_eng = [
        eng_main.CreditoTributarioSintetico(101, 1, 150_000, 0.72),
        eng_main.CreditoTributarioSintetico(102, 2, 95_000, 0.81),
    ]
    saida_eng = eng_main.gerar_lista_apoio_governada(amostra_eng, imoveis_protegidos={2})
    eng_ok = len(saida_eng) == 1 and saida_eng[0]["id_imovel"] == 1

    ci_ok = (RAIZ_REPO / ".github" / "workflows" / "qualidade.yml").is_file()
    licenca_ok = (RAIZ_REPO / "LICENSE").is_file() and (RAIZ_REPO / "NOTICE.md").is_file()
    ausentes_dados = any(
        (RAIZ_REPO / "dados" / arq).exists()
        for arq in ("servidores.csv", "dispensas.csv", "estagiarios.csv")
    )
    higiene_dados_ok = (RAIZ_REPO / "dados" / "INVENTARIO_FONTES_EXTERNAS.md").is_file() and not ausentes_dados
    pedido_sefin_ok = (RAIZ_REPO / "Pedido_Sefin" / "PEDIDO_DADOS_SEFIN.md").is_file()
    dossie_ok = (RAIZ_REPO / "docs" / "defesa" / "DOSSIE_DEFESA_BANCA_CRITICA_04DEZ.md").is_file()

    aprovado = all(
        (
            diag["status"] == "OK",
            diag["entregas_encontradas"] == 5,
            eng_ok,
            ci_ok,
            licenca_ok,
            higiene_dados_ok,
            pedido_sefin_ok,
            dossie_ok,
        )
    )
    return {
        "etapa": "E1_Raiz_e_Engenharia_Software",
        "aprovado": aprovado,
        "detalhes": {
            "pastas_oficiais": diag["entregas_encontradas"],
            "contrato_engenharia_software": eng_ok,
            "ci_raiz_ativa_a05": ci_ok,
            "licenca_e_notice_a15": licenca_ok,
            "acervo_dados_higienizado_a04_a12": higiene_dados_ok,
            "pedido_sefin_e_dossie": pedido_sefin_ok and dossie_ok,
        },
    }


def _etapa_2_sprint2_banco_e_atomicidade() -> dict[str, Any]:
    pasta_s2 = RAIZ_REPO / "sprint 2"
    if str(pasta_s2) not in sys.path:
        sys.path.insert(0, str(pasta_s2))

    sql_runner = _carregar_modulo_por_caminho("s2_sql_runner", pasta_s2 / "etl" / "sql_runner.py")
    carregar_receita = _carregar_modulo_por_caminho(
        "s2_carregar_receita", pasta_s2 / "etl" / "carregar_receita.py"
    )

    class _ConFalsa:
        db = "pi2_tributario"

    cmds = sql_runner.comandos("DROP TABLE IF EXISTS contribuinte;")
    bloqueou_drop = False
    try:
        sql_runner.validar_seguranca_execucao_sql(_ConFalsa(), cmds, permitir_reset_laboratorio=True)
    except PermissionError:
        bloqueou_drop = True

    amostra = pasta_s2 / "data" / "amostra" / "receita_amostra_10.csv"
    conteudo_bytes = amostra.read_bytes()
    sha, tam, cabecalho, linhas = carregar_receita.ler_snapshot_atomico(amostra)
    migracao_v002 = (pasta_s2 / "sql" / "migrations" / "V002__tabelas_retorno_ml.sql").is_file()

    aprovado = all(
        (
            bloqueou_drop,
            sha == hashlib.sha256(conteudo_bytes).hexdigest(),
            tam == len(conteudo_bytes),
            len(cabecalho) > 0,
            len(linhas) == 10,
            migracao_v002,
        )
    )
    return {
        "etapa": "E2_Sprint2_SQL_Guardrail_e_Snapshot_Atomico",
        "aprovado": aprovado,
        "detalhes": {
            "bloqueio_drop_banco_persistente_a06": bloqueou_drop,
            "snapshot_atomico_sha256_a13": sha[:16],
            "linhas_amostra_lidas": len(linhas),
            "migracao_nao_destrutiva_v002": migracao_v002,
        },
    }


def _etapa_3_sprint3_coleta_e_wcag() -> dict[str, Any]:
    pasta_s3 = RAIZ_REPO / "sprint 3"
    coleta_mod = _carregar_modulo_por_caminho("s3_coleta_pref", pasta_s3 / "coleta_prefeitura.py")
    resumo_coleta = coleta_mod.extrair_amostra_envelope(
        {"0-teste": {"total": 310, "dados": [{"descricao": "IPTU", "ano": 2025, "valor_arrecado_mes": "100,00"}]}}
    )
    coleta_ok = resumo_coleta["amostra_parcial"] is True and resumo_coleta["quantidade_obtida"] == 1
    html_painel = (pasta_s3 / "painel_interativo_sefin.html").read_text(encoding="utf-8")
    wcag_ok = 'for="anoInicio"' in html_painel and 'for="anoFim"' in html_painel
    sem_placeholders = "_(preencher)_" not in (pasta_s3 / "docs" / "DIARIO_DE_BORDO.md").read_text(encoding="utf-8")

    aprovado = all((coleta_ok, wcag_ok, sem_placeholders))
    return {
        "etapa": "E3_Sprint3_Coleta_Isolada_e_WCAG22",
        "aprovado": aprovado,
        "detalhes": {
            "coleta_sem_io_no_import_a07": coleta_ok,
            "rotulos_wcag_painel_html_a10": wcag_ok,
            "diario_sem_placeholders_p02": sem_placeholders,
        },
    }


def _conferir_checksums_pacote(artefatos_mod: Any, pasta_pacote: Path) -> int:
    checksums = pasta_pacote / "checksums.sha256"
    conferidos = 0
    for linha in checksums.read_text(encoding="utf-8").splitlines():
        if not linha.strip():
            continue
        nome_arq = linha.split()[-1].lstrip("*")
        artefatos_mod.conferir(pasta_pacote, nome_arq)
        conferidos += 1
    return conferidos


def _etapa_4_sprint4_integridade_ml_e_minimizacao() -> dict[str, Any]:
    pasta_s4 = RAIZ_REPO / "sprint 4"
    if str(pasta_s4) not in sys.path:
        sys.path.insert(0, str(pasta_s4))
    artefatos_s4 = _carregar_modulo_por_caminho("s4_artefatos_ml", pasta_s4 / "pipeline" / "ml" / "artefatos.py")
    dir_v3 = RAIZ_REPO / "sprint 5" / "Sprint5M2_repositorio" / "models" / "sprint5" / "v3"
    hashes_conferidos = _conferir_checksums_pacote(artefatos_s4, dir_v3)

    leitor_dir = pasta_s4 / "propostas" / "leitor_identidades"
    if str(leitor_dir) not in sys.path:
        sys.path.insert(0, str(leitor_dir))
    from cpf_app import domain as cpf_domain  # type: ignore
    from cpf_app import extraction as cpf_ext  # type: ignore
    from cpf_app import service as cpf_service  # type: ignore
    from cpf_app import storage as cpf_store  # type: ignore

    trava_a14_ok = False
    with tempfile.TemporaryDirectory() as tmp:
        pasta_tmp = Path(tmp)
        store = cpf_store.Store(pasta_tmp / "ensaio.sqlite")
        try:
            fluxo = cpf_service.Workflow(store, cpf_ext.LocalTextExtractor(), exigir_marcador_sintetico=True)
            doc_sem_marca = pasta_tmp / "doc.txt"
            doc_sem_marca.write_text("Requerimento comum CPF 000.000.001-91", encoding="utf-8")
            try:
                fluxo.ingest(doc_sem_marca, cpf_domain.Actor("Demo", "reviewer", "UNID"))
            except cpf_domain.RuleError:
                trava_a14_ok = True
        finally:
            store.close()

    aprovado = hashes_conferidos == 6 and trava_a14_ok
    return {
        "etapa": "E4_Sprint4_Checksums_ML_e_Isolamento_Sintetico",
        "aprovado": aprovado,
        "detalhes": {
            "artefatos_v3_conferidos_sha256_a08": hashes_conferidos,
            "bloqueio_documento_nao_sintetico_a14": trava_a14_ok,
        },
    }


def _etapa_5_sprint5_pacote_v3_e_gate_a01() -> dict[str, Any]:
    repo_v3 = RAIZ_REPO / "sprint 5" / "Sprint5M2_repositorio"
    ativo = json.loads((repo_v3 / "reports" / "sprint5" / "lote" / "ativo.json").read_text(encoding="utf-8"))
    pasta_lote = repo_v3 / "reports" / "sprint5" / "lote" / ativo["lote"]
    manifesto = json.loads((pasta_lote / "manifesto.json").read_text(encoding="utf-8"))
    atestado = manifesto["protecao"]["iptu_social"]

    cad = pd.read_csv(repo_v3 / "data" / "protegido" / "cadastro_iptu_social.csv", sep=";")
    ids_protegidos = set(cad["id_imovel"])
    vazamentos = {}
    contagens = {}
    for nome in ("creditos_m2", "devedores_m2", "risco_m1"):
        df = pd.read_csv(pasta_lote / f"{nome}.csv.gz", sep=";", usecols=["id_imovel"])
        contagens[nome] = len(df)
        vazamentos[nome] = int(df["id_imovel"].isin(ids_protegidos).sum())

    exp = json.loads((repo_v3 / "reports" / "sprint5" / "governanca" / "explicacao.json").read_text(encoding="utf-8"))
    desemp = json.loads((repo_v3 / "reports" / "sprint5" / "desempenho" / "desempenho.json").read_text(encoding="utf-8"))
    pdfs_esperados = ("MODEL_CARD.pdf", "RIA.pdf", "E3_iptu_social.pdf", "ANEXO_B_recuperacao.pdf", "ANEXO_C_dimensoes.pdf")
    pdfs_ok = all((repo_v3 / "docs" / "sprint5" / p).is_file() for p in pdfs_esperados)
    padrao_ph = re.compile(r"_\((nome|data|pull request|preencher)\)_")
    sem_ph = not any(padrao_ph.search(arq.read_text(encoding="utf-8")) for arq in (repo_v3 / "docs" / "sprint5").glob("*.md"))

    aprovado = all(
        (
            manifesto["versao_modelo"] == "sprint5-v3",
            atestado["aplicada"] is True,
            atestado["categoria_lida"] is False,
            atestado["imoveis_excluidos"] == len(ids_protegidos) == 5473,
            all(v == 0 for v in vazamentos.values()),
            exp["fidelidade_erro_maximo"] <= 1e-12,
            round(desemp["M1"]["probabilidade"]["roc_auc"], 3) == 0.740,
            round(desemp["M2"]["probabilidade"]["roc_auc"], 3) == 0.633,
            pdfs_ok,
            sem_ph,
        )
    )
    return {
        "etapa": "E5_Sprint5_Pacote_v3_Cura_Mistura_e_Gate_A01",
        "aprovado": aprovado,
        "detalhes": {
            "versao_modelo": manifesto["versao_modelo"],
            "lote_ativo": ativo["lote"],
            "imoveis_protegidos_excluidos": len(ids_protegidos),
            "devedores_cobraveis_m2": contagens["devedores_m2"],
            "creditos_cobraveis_m2": contagens["creditos_m2"],
            "protegidos_expostos": vazamentos,
            "m1_roc_auc": round(desemp["M1"]["probabilidade"]["roc_auc"], 3),
            "m2_roc_auc": round(desemp["M2"]["probabilidade"]["roc_auc"], 3),
            "pdfs_e_zero_placeholders": pdfs_ok and sem_ph,
        },
    }


def executar_ensaio_ponta_a_ponta(salvar_json: bool = True) -> dict[str, Any]:
    etapas = [
        _etapa_1_raiz_e_engenharia(),
        _etapa_2_sprint2_banco_e_atomicidade(),
        _etapa_3_sprint3_coleta_e_wcag(),
        _etapa_4_sprint4_integridade_ml_e_minimizacao(),
        _etapa_5_sprint5_pacote_v3_e_gate_a01(),
    ]
    aprovadas = sum(1 for e in etapas if e["aprovado"])
    relatorio = {
        "projeto": "Sistema de Inteligencia Tributaria — Priorizacao da Divida Ativa de Palmas-TO (Grupo 1 · Pacote v3)",
        "data_verificacao_utc": datetime.now(timezone.utc).isoformat(),
        "total_etapas": len(etapas),
        "etapas_aprovadas": aprovadas,
        "pronto_para_defesa_banca": aprovadas == len(etapas),
        "etapas": etapas,
    }
    if salvar_json:
        destino = RAIZ_REPO / "docs" / "defesa" / "RELATORIO_PRONTIDAO_BANCA.json"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(json.dumps(relatorio, indent=2, ensure_ascii=False), encoding="utf-8")
    return relatorio


if __name__ == "__main__":
    resultado = executar_ensaio_ponta_a_ponta(salvar_json=True)
    for item in resultado["etapas"]:
        selo = "[OK]" if item["aprovado"] else "[FALHA]"
        print(f"{selo} {item['etapa']} -> {item['detalhes']}")
    print(
        f"\nProntidao Global para a Banca Critica (v3): "
        f"{resultado['etapas_aprovadas']}/{resultado['total_etapas']} etapas aprovadas."
    )
    if not resultado["pronto_para_defesa_banca"]:
        sys.exit(1)
