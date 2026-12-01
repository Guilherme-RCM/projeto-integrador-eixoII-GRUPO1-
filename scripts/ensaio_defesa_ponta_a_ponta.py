"""Ensaio Ponta a Ponta Offline de Prontidão para a Banca Crítica (Fase Final — ENT-10).

Executa em menos de 10 segundos, sem depender de rede externa nem de instância MySQL ativa,
uma bateria determinística atravessando todas as 5 pastas oficiais do repositório:
  1. Raiz & Atividade Final de Engenharia de Software (CI A05, Licença A15, Higiene A04/A12);
  2. Sprint 2 — Estruturas de Dados, trava destrutiva SQL (A06), migração V002 e leitura atômica SHA-256 (A13);
  3. Sprint 3 — Coleta sem efeito colateral em import (A07), WCAG 2.2 AA (A10) e Diário sem placeholders;
  4. Sprint 4 — Integridade SHA-256 pré-desserialização de modelos (A08) e minimização em leitor sintético (A14);
  5. Sprint 5 — 15 controles do portfólio E4 (C01–C15), incluindo Gate Crítico A01 (0 protegidos no lote ativo)
     e autossuficiência do MVP (A02).
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys
from typing import Any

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
        sql_runner.validar_seguranca_execucao_sql(
            _ConFalsa(), cmds, permitir_reset_laboratorio=True
        )
    except PermissionError:
        bloqueou_drop = True

    amostra = pasta_s2 / "data" / "amostra" / "receita_amostra_10.csv"
    conteudo_bytes = amostra.read_bytes()
    sha_esperado = hashlib.sha256(conteudo_bytes).hexdigest()
    sha, tam, cabecalho, linhas = carregar_receita.ler_snapshot_atomico(amostra)
    migracao_v002 = (pasta_s2 / "sql" / "migrations" / "V002__tabelas_retorno_ml.sql").is_file()

    aprovado = bool(
        bloqueou_drop
        and sha == sha_esperado
        and tam == len(conteudo_bytes)
        and len(cabecalho) > 0
        and len(linhas) == 10
        and migracao_v002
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

    diario_s3 = (pasta_s3 / "docs" / "DIARIO_DE_BORDO.md").read_text(encoding="utf-8")
    sem_placeholders = "_(preencher)_" not in diario_s3

    aprovado = bool(coleta_ok and wcag_ok and sem_placeholders)
    return {
        "etapa": "E3_Sprint3_Coleta_Isolada_e_WCAG22",
        "aprovado": aprovado,
        "detalhes": {
            "coleta_sem_io_no_import_a07": coleta_ok,
            "rotulos_wcag_painel_html_a10": wcag_ok,
            "diario_sem_placeholders_p02": sem_placeholders,
        },
    }


def _etapa_4_sprint4_integridade_ml_e_minimizacao() -> dict[str, Any]:
    pasta_s4 = RAIZ_REPO / "sprint 4"
    if str(pasta_s4) not in sys.path:
        sys.path.insert(0, str(pasta_s4))
    artefatos_s4 = _carregar_modulo_por_caminho(
        "s4_artefatos_ml", pasta_s4 / "pipeline" / "ml" / "artefatos.py"
    )
    dir_modelos_v1 = RAIZ_REPO / "sprint 5" / "E4" / "mvp" / "modelos" / "v1"
    checksums_v1 = dir_modelos_v1 / "checksums.sha256"
    hashes_conferidos = 0
    todos_integros = True
    for linha in checksums_v1.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha:
            continue
        partes = linha.split()
        sha_esp, nome_arq = partes[0], partes[-1].lstrip("*")
        artefatos_s4.conferir(dir_modelos_v1, nome_arq)
        sha_real = hashlib.sha256((dir_modelos_v1 / nome_arq).read_bytes()).hexdigest()
        if sha_real != sha_esp:
            todos_integros = False
        hashes_conferidos += 1

    leitor_dir = pasta_s4 / "propostas" / "leitor_identidades"
    if str(leitor_dir) not in sys.path:
        sys.path.insert(0, str(leitor_dir))
    import tempfile
    from cpf_app import domain as cpf_domain  # type: ignore
    from cpf_app import extraction as cpf_ext  # type: ignore
    from cpf_app import service as cpf_service  # type: ignore
    from cpf_app import storage as cpf_store  # type: ignore

    sig_init = inspect.signature(cpf_service.Workflow.__init__)
    default_blob_falso = sig_init.parameters["preservar_blob_original"].default is False

    trava_sintetico_ativa = False
    with tempfile.TemporaryDirectory() as tmp:
        pasta_tmp = Path(tmp)
        store = cpf_store.Store(pasta_tmp / "ensaio.sqlite")
        try:
            fluxo = cpf_service.Workflow(
                store, cpf_ext.LocalTextExtractor(), exigir_marcador_sintetico=True
            )
            doc_sem_marca = pasta_tmp / "doc.txt"
            doc_sem_marca.write_text("Requerimento comum CPF 000.000.001-91", encoding="utf-8")
            try:
                fluxo.ingest(doc_sem_marca, cpf_domain.Actor("Demo", "reviewer", "UNID"))
            except cpf_domain.RuleError:
                trava_sintetico_ativa = True
        finally:
            store.close()

    aprovado = bool(
        todos_integros and hashes_conferidos >= 5 and default_blob_falso and trava_sintetico_ativa
    )
    return {
        "etapa": "E4_Sprint4_Checksums_ML_e_Isolamento_Sintetico",
        "aprovado": aprovado,
        "detalhes": {
            "artefatos_v1_integros_a08": hashes_conferidos,
            "preservar_blob_original_default_false_a14": default_blob_falso,
            "bloqueio_documento_nao_sintetico_a14": trava_sintetico_ativa,
        },
    }


def _etapa_5_sprint5_portfolio_e_gate_a01() -> dict[str, Any]:
    pasta_e4 = RAIZ_REPO / "sprint 5" / "E4"
    pasta_cod_e4 = pasta_e4 / "codigo"
    for p in (pasta_cod_e4, pasta_e4):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
    verificador = _carregar_modulo_por_caminho(
        "s5_verificador_e4", pasta_cod_e4 / "verificar_portfolio_e4.py"
    )
    rel_e4 = verificador.executar_verificacao(salvar_json=False)
    evidencia_a01 = json.loads(
        (pasta_e4 / "docs" / "dados_auditoria" / "evidencia_fechamento_a01.json").read_text(
            encoding="utf-8"
        )
    )
    depois = evidencia_a01["depois_com_trava"]
    aprovado = bool(
        rel_e4["aprovado_integralmente"]
        and rel_e4["controles_aprovados"] == rel_e4["total_controles"] == 15
        and depois["creditos_m2_protegidos_expostos"] == 0
        and depois["devedores_protegidos_expostos"] == 0
        and depois["risco_m1_protegidos_expostos"] == 0
        and depois["devedores_total"] == 37863
    )
    return {
        "etapa": "E5_Sprint5_Portfolio_15_Controles_e_Gate_A01",
        "aprovado": aprovado,
        "detalhes": {
            "controles_e4": f"{rel_e4['controles_aprovados']}/{rel_e4['total_controles']}",
            "id_lote_governado_ativo": evidencia_a01["lote_governado_publicado"],
            "devedores_elegiveis": depois["devedores_total"],
            "creditos_elegiveis": depois["creditos_m2_total"],
            "protegidos_expostos": 0,
        },
    }


def executar_ensaio_ponta_a_ponta(salvar_json: bool = True) -> dict[str, Any]:
    etapas = [
        _etapa_1_raiz_e_engenharia(),
        _etapa_2_sprint2_banco_e_atomicidade(),
        _etapa_3_sprint3_coleta_e_wcag(),
        _etapa_4_sprint4_integridade_ml_e_minimizacao(),
        _etapa_5_sprint5_portfolio_e_gate_a01(),
    ]
    aprovadas = sum(1 for e in etapas if e["aprovado"])
    relatorio = {
        "projeto": "Sistema de Inteligencia Tributaria — Priorizacao da Divida Ativa de Palmas-TO (Grupo 1)",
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
        f"\nProntidao Global para a Banca Critica: "
        f"{resultado['etapas_aprovadas']}/{resultado['total_etapas']} etapas aprovadas."
    )
    if not resultado["pronto_para_defesa_banca"]:
        sys.exit(1)
