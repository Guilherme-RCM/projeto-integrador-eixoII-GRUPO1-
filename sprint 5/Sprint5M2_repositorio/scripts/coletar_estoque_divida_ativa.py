"""Coleta única do estoque de dívida ativa de Palmas no SICONFI (Tesouro Nacional), para o cenário da Sprint 5.

Fonte oficial e aberta: API de dados do SICONFI, Declaração de Contas Anuais (DCA), Anexo I-AB (balanço
patrimonial), ente 1721000 (Palmas-TO), exercícios de 2015 a 2025. O cliente HTTP do projeto consulta o
robots.txt (ausente neste servidor: sem regras, RFC 9309), espera entre as requisições e confere o TLS.

Grava data/limpo/estoque_divida_ativa_siconfi.csv (ano; conta; descrição; valor em centavos) com as contas de
dívida ativa (curto e longo prazo, tributária e não tributária) e de ajuste para perdas, e a procedência ao
lado, com a URL, a data e o SHA-256. São dados agregados do balanço do município: nenhum dado pessoal.

Uso: python scripts/coletar_estoque_divida_ativa.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from pipeline.camadas import sha256_arquivo  # noqa: E402
from pipeline.coleta.http import ClienteHttp, PoliticaHttp  # noqa: E402
from pipeline.dominio import FUSO_PALMAS  # noqa: E402
from pipeline.tabelas import escrever_csv  # noqa: E402

URL = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca"
ENTE, ANEXO, ANOS = "1721000", "DCA-Anexo I-AB", range(2015, 2026)
CONTAS = ("1.1.2.5.0.00.00", "1.1.2.6.0.00.00", "1.2.1.1.1.04.00", "1.2.1.1.1.05.00", "1.1.2.9.0.00.00",
          "1.2.1.1.1.99.00")
SAIDA = RAIZ / "data" / "limpo" / "estoque_divida_ativa_siconfi.csv"


def main() -> int:
    cliente = ClienteHttp(PoliticaHttp(intervalo_minimo_s=1.5))
    linhas = []
    for ano in ANOS:
        resposta = cliente.obter(URL, {"an_exercicio": str(ano), "no_anexo": ANEXO, "id_ente": ENTE})
        for item in json.loads(resposta.conteudo).get("items", []):
            codigo = str(item.get("cod_conta", "")).lstrip("P")
            if codigo in CONTAS:
                linhas.append({"ano": ano, "conta": codigo, "descricao": " ".join(str(item.get("conta", "")).split()),
                               "valor_centavos": round(float(item["valor"]) * 100)})
    escrever_csv(SAIDA, linhas)
    procedencia = {"fonte": "SICONFI — Tesouro Nacional, API de dados (DCA, Anexo I-AB)", "url": URL,
                   "parametros": {"id_ente": ENTE, "no_anexo": ANEXO, "an_exercicio": f"{ANOS[0]}–{ANOS[-1]}"},
                   "coletado_em": datetime.now(FUSO_PALMAS).isoformat(timespec="seconds"),
                   "contas": list(CONTAS), "linhas": len(linhas), "sha256": sha256_arquivo(SAIDA),
                   "nota": "valores do balanço patrimonial em 31/12 de cada ano; dívida ativa bruta, antes do ajuste "
                           "para perdas; tributária = IPTU, ISS, ITBI e taxas, sem separação por tributo"}
    SAIDA.with_suffix(".procedencia.json").write_text(json.dumps(procedencia, ensure_ascii=False, indent=2) + "\n",
                                                      encoding="utf-8", newline="\n")
    print(f"{len(linhas)} linhas em {SAIDA.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
