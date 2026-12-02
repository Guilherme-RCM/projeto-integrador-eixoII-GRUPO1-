"""Sensibilidade do M2 do pacote v3 (alternativa 3, ADR-ML-15): quanto vale a dimensão de desocupação.

Treina o M2 com o protocolo v3 em duas versões, na mesma base v3 e com a mesma seleção de modelos:
1. completo — com o atributo imovel_desocupado (é o M2 do pacote);
2. sem o atributo — a regra continua ponderando a desocupação, mas o modelo não a vê, como aconteceria com um
   cadastro que não registra a ocupação do imóvel (heterogeneidade não observada).
A diferença mede o valor da informação: quanto do sinal depende de a Prefeitura registrar a ocupação.

Grava reports/sprint5/sensibilidade_v3/sensibilidade.json. Uso: python scripts/sensibilidade_v3.py   (≈ 2 min)
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from pipeline.ml import experimento  # noqa: E402

PROTOCOLO = RAIZ / "configs" / "sprint5_v3.yaml"
TEMPORARIA = RAIZ / "saida" / "sensibilidade_v3"
SAIDA = RAIZ / "reports" / "sprint5" / "sensibilidade_v3"
ATRIBUTO = "imovel_desocupado"


def _protocolo_sem_atributo() -> Path:
    cfg = yaml.safe_load(PROTOCOLO.read_text(encoding="utf-8"))
    cfg["m2"]["atributos"] = [a for a in cfg["m2"]["atributos"] if a != ATRIBUTO]
    TEMPORARIA.mkdir(parents=True, exist_ok=True)
    destino = TEMPORARIA / "sprint5_v3_sem_desocupacao.yaml"
    destino.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return destino


def rodar(nome: str, protocolo: Path) -> dict:
    ctx = experimento.preparar(RAIZ, protocolo)
    d = experimento.conjuntos(ctx, "M2")
    t = experimento.treinar(ctx, "M2", d)
    a = experimento.avaliar(ctx, "M2", d, t, f"sensibilidade-v3-{nome}")
    p, c = a.metricas["probabilidade"], a.metricas["classificacao"]
    return {"versao": nome, "atributos": list(experimento.atributos(ctx, "M2")), "familia": t.selecao.escolhido,
            "supera_referencia": bool(t.selecao.supera_referencia), "roc_auc": p["roc_auc"],
            "average_precision": p["average_precision"], "prevalencia": p["media_observada"],
            "ganho_brier_sobre_constante": p["ganho_brier_sobre_constante"], "f1": c["f1"]}


def main() -> int:
    resultados = [rodar("completo", PROTOCOLO), rodar("sem_desocupacao", _protocolo_sem_atributo())]
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / "sensibilidade.json").write_text(json.dumps({"resultados": resultados}, ensure_ascii=False, indent=2)
                                              + "\n", encoding="utf-8", newline="\n")
    shutil.rmtree(TEMPORARIA, ignore_errors=True)
    for r in resultados:
        print(json.dumps({k: r[k] for k in ("versao", "roc_auc", "average_precision", "prevalencia",
                                            "ganho_brier_sobre_constante")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
