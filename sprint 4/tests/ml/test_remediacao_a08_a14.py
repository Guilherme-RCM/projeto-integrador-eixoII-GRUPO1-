"""Testes de remediação da Sprint 4: A08 (integridade SHA-256 do pacote) e A14 (minimização e trava sintética)."""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import pytest

from pipeline.ml import artefatos

RAIZ_S4 = Path(__file__).resolve().parents[2]
DIR_LEITOR = RAIZ_S4 / "propostas" / "leitor_identidades"


def test_a08_conferir_recusa_artefato_adulterado_ou_fora_do_manifesto(tmp_path: Path) -> None:
    arq = tmp_path / "metadata.json"
    arq.write_text('{"versao_modelo": "sprint4-v1"}\n', encoding="utf-8")
    artefatos.gravar_checksums(tmp_path, ["metadata.json"])

    # Integridade válida passa
    artefatos.conferir(tmp_path, "metadata.json")

    # Adulteração de 1 byte deve levantar ErroArtefato antes de qualquer uso
    arq.write_text('{"versao_modelo": "adulterado"}\n', encoding="utf-8")
    with pytest.raises(artefatos.ErroArtefato, match="SHA-256"):
        artefatos.conferir(tmp_path, "metadata.json")


def test_a14_leitor_identidades_minimiza_blob_por_padrao_e_bloqueia_nao_sintetico() -> None:
    sys.path.insert(0, str(DIR_LEITOR))
    try:
        from cpf_app.domain import Actor, RuleError  # type: ignore
        from cpf_app.extraction import LocalTextExtractor  # type: ignore
        from cpf_app.service import Workflow  # type: ignore
        from cpf_app.storage import Store  # type: ignore

        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            store = Store(pasta / "isolado.sqlite")
            try:
                fluxo = Workflow(store, LocalTextExtractor(), exigir_marcador_sintetico=True)
                ator = Actor("Revisor Ficticio", "reviewer", "UNID-DEMO")

                # Documento sem marcador sintético é bloqueado em modo acadêmico estrito
                doc_sem_marca = pasta / "sem_marca.txt"
                doc_sem_marca.write_text("Requerimento comum CPF 000.000.001-91", encoding="utf-8")
                with pytest.raises(RuleError, match="Gate A14"):
                    fluxo.ingest(doc_sem_marca, ator)

                # Documento sintético marcado é aceito, mas BLOB original é minimizado no SQLite
                doc_sintetico = pasta / "sintetico.txt"
                doc_sintetico.write_text("DOCUMENTO ARTIFICIAL FICTICIO CPF 000.000.001-91", encoding="utf-8")
                doc_id = fluxo.ingest(doc_sintetico, ator)
                raw_source = store.db.execute("SELECT source FROM document WHERE id=?", (doc_id,)).fetchone()[0]
                assert raw_source.startswith(b"[MINIMIZADO_LGPD_A14_SHA256:")
            finally:
                store.close()
    finally:
        if str(DIR_LEITOR) in sys.path:
            sys.path.remove(str(DIR_LEITOR))
