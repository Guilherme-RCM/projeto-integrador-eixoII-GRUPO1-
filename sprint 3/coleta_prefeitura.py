"""Exemplo didático isolado de consulta paginada inicial à API de Receitas (Fecha Achado A07).

IMPORTANTE:
  - Este módulo NÃO executa requisições HTTP nem grava arquivos ao ser importado.
  - Solicita apenas 15 registros como demonstração de conectividade (`amostra_parcial = True`)
    e grava saída explicitamente rotulada como `amostra_didatica_15_registros_nao_oficial.csv`.
  - A coleta oficial completa com paginação integral, `robots.txt` (RFC 9309), TLS >= 1.2 e
    manifesto encadeado SHA-256 reside em `pipeline.coleta` / `pipeline.orquestrador`.
"""
from __future__ import annotations

import csv
from datetime import datetime
import json
from pathlib import Path
from typing import Any

BASE = "https://acessoainformacao.palmas.to.gov.br"
USER_AGENT_ACADEMICO = "PI2-BIINAR-UFT-Grupo1/1.0 (+https://github.com/Guilherme-RCM/projeto-integrador-eixoII-GRUPO1-)"


def montar_parametros_amostra(limite: int = 15) -> dict[str, str]:
    if limite <= 0:
        raise ValueError("Limite da amostra deve ser positivo.")
    return {
        "multi_request": "true",
        "params": json.dumps({
            "0-teste": {
                "order": {},
                "limit": f"0, {limite}",
                "acao": "sgreceitas/listar",
            }
        }),
    }


def extrair_amostra_envelope(dados: dict[str, Any]) -> dict[str, Any]:
    bloco = dados.get("0-teste")
    if not isinstance(bloco, dict):
        raise ValueError("Envelope inesperado da API: chave '0-teste' ausente.")
    registros = bloco.get("dados") or []
    if not isinstance(registros, list):
        raise ValueError("Campo 'dados' inválido na resposta da API.")
    total_anunciado = int(bloco.get("total", len(registros)))
    return {
        "registros": registros,
        "quantidade_obtida": len(registros),
        "total_anunciado": total_anunciado,
        "amostra_parcial": len(registros) < total_anunciado,
    }


def coletar_amostra_didatica(pasta_destino: Path = Path("data/bruto"), sessao_http: Any = None) -> dict[str, Any]:
    import requests

    sessao = sessao_http or requests.Session()
    pagina = f"{BASE}/cidadao/transparencia/sgreceitas"
    api = f"{BASE}/api"
    cabecalhos = {"User-Agent": USER_AGENT_ACADEMICO}

    resp_pag = sessao.get(pagina, headers=cabecalhos, timeout=30)
    resp_pag.raise_for_status()
    resp_api = sessao.post(api, data=montar_parametros_amostra(15), headers=cabecalhos, timeout=30)
    resp_api.raise_for_status()

    envelope = resp_api.json()
    resumo = extrair_amostra_envelope(envelope)
    registros = resumo["registros"]

    pasta_destino = Path(pasta_destino)
    pasta_destino.mkdir(parents=True, exist_ok=True)
    data_hora = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    arq_json = pasta_destino / f"amostra_didatica_15_registros_{data_hora}_NAO_OFICIAL.json"
    arq_csv = pasta_destino / "amostra_didatica_15_registros_NAO_OFICIAL.csv"

    arq_json.write_text(json.dumps(envelope, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(arq_csv, "w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(["descricao", "ano", "valor_arrecado_mes", "aviso_escopo"])
        for item in registros:
            escritor.writerow([
                item.get("descricao", ""),
                item.get("ano", ""),
                item.get("valor_arrecado_mes", ""),
                "AMOSTRA_DIDATICA_PARCIAL_15_LINHAS",
            ])

    return {
        "arquivo_csv": str(arq_csv),
        "quantidade_obtida": resumo["quantidade_obtida"],
        "total_anunciado": resumo["total_anunciado"],
        "amostra_parcial": resumo["amostra_parcial"],
    }


if __name__ == "__main__":
    info = coletar_amostra_didatica()
    print(f"[AMOSTRA DIDÁTICA NÃO-OFICIAL] {info}")
