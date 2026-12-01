"""Módulo demonstrável da Atividade Final de Engenharia de Software (Grupo 1 — BIINAR/UFT).

Substitui o comentário vazio do esqueleto inicial por contrato executável de domínio
que valida a invariante arquitetural central do sistema: nenhuma lista operacional pode
ser emitida sem exclusão prévia de imóveis protegidos pelo IPTU Social e revisão humana.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CreditoTributarioSintetico:
    id_credito: int
    id_imovel: int
    principal_centavos: int
    probabilidade_m1: float


def gerar_lista_apoio_governada(
    creditos: list[CreditoTributarioSintetico],
    imoveis_protegidos: set[int],
    limiar_m1: float = 0.306856,
) -> list[dict[str, object]]:
    if not imoveis_protegidos:
        raise ValueError("Falha fechada: cadastro de proteção não pode estar vazio.")
    elegiveis = [c for c in creditos if c.id_imovel not in imoveis_protegidos]
    ordenados = sorted(elegiveis, key=lambda c: (-c.probabilidade_m1, c.id_imovel))
    saida = [
        {
            "id_credito": c.id_credito,
            "id_imovel": c.id_imovel,
            "principal_centavos": c.principal_centavos,
            "sinalizado_apoio": c.probabilidade_m1 >= limiar_m1,
            "revisao_humana_obrigatoria": True,
        }
        for c in ordenados
    ]
    assert all(int(item["id_imovel"]) not in imoveis_protegidos for item in saida)
    return saida


if __name__ == "__main__":
    amostra = [
        CreditoTributarioSintetico(101, 1, 150_000, 0.72),
        CreditoTributarioSintetico(102, 2, 95_000, 0.81),  # Protegido -> será excluído
        CreditoTributarioSintetico(103, 3, 210_000, 0.25),
    ]
    resultado = gerar_lista_apoio_governada(amostra, imoveis_protegidos={2})
    print(f"Lista governada emitida ({len(resultado)} elegíveis, 0 protegidos): {resultado}")
