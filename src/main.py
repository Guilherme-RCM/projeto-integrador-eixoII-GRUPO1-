"""Ponto de entrada diagnóstico da raiz do repositório PI2 (Grupo 1 — BIINAR/UFT).

Substitui o print meramente ilustrativo do esqueleto inicial por uma verificação
determinística de contrato monetário em centavos inteiros e dos artefatos canônicos
das 5 entregas, orientando o avaliador aos comandos exatos do MVP.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

RAIZ_REPOSITORIO = Path(__file__).resolve().parent.parent
PASTAS_ENTREGAS = (
    "Atividade Final engenharia de software",
    "sprint 2",
    "sprint 3",
    "sprint 4",
    "sprint 5",
)


@dataclass(frozen=True)
class RegistroReceitaSintetico:
    exercicio: int
    tributo: str
    valor_previsto_centavos: int
    valor_arrecadado_centavos: int

    def validar(self) -> None:
        if self.exercicio < 2010 or self.exercicio > 2026:
            raise ValueError(f"Exercicio fora do intervalo valido [2010, 2026]: {self.exercicio}")
        if self.valor_previsto_centavos < 0 or self.valor_arrecadado_centavos < 0:
            raise ValueError("Valores monetarios em centavos inteiros nao podem ser negativos.")
        if not self.tributo.strip():
            raise ValueError("Identificador do tributo obrigatorio.")

    @property
    def taxa_realizacao(self) -> float:
        if self.valor_previsto_centavos == 0:
            return 0.0
        return self.valor_arrecadado_centavos / self.valor_previsto_centavos


def executar_autodiagnostico(raiz: Path = RAIZ_REPOSITORIO) -> dict[str, object]:
    amostra = RegistroReceitaSintetico(
        exercicio=2025,
        tributo="IPTU-DIVIDA-ATIVA",
        valor_previsto_centavos=5_000_000_00,
        valor_arrecadado_centavos=1_850_000_00,
    )
    amostra.validar()
    entregas_presentes = [nome for nome in PASTAS_ENTREGAS if (raiz / nome).is_dir()]
    return {
        "status": "OK" if len(entregas_presentes) == len(PASTAS_ENTREGAS) else "INCOMPLETO",
        "entregas_encontradas": len(entregas_presentes),
        "tributo_teste": amostra.tributo,
        "taxa_realizacao_teste": round(amostra.taxa_realizacao, 4),
        "mvp_desktop_qt": "cd \"sprint 5/E4/mvp\" && python -m app.qt",
        "mvp_web_streamlit": "cd \"sprint 5/E4/mvp\" && streamlit run app/painel_sprint4.py",
        "verificador_portfolio": "python \"sprint 5/E4/codigo/verificar_portfolio_e4.py\"",
    }


if __name__ == "__main__":
    diag = executar_autodiagnostico()
    for chave, valor in diag.items():
        print(f"{chave}: {valor}")
