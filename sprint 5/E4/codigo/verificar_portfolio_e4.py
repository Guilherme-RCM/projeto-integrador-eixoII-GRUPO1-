"""Verificador Automatizado Modular de Integridade e Governança (Sprint 5, E4).

Refatorado em controles modulares de baixa complexidade ciclomática (McCabe CC <= 8)
e ampliado de 12 para 15 controles objetivos para fechar os achados da auditoria:
  C01..C12 : Controles documentais, matemáticos (Chouldechova) e funcionais originais.
  C13 (A01): Interseção ZERO de imóveis protegidos no lote ativo publicado em mvp/resultados/lote/.
  C14 (A02): Resolução limpa de `pipeline` e abertura do serviço do MVP sem PYTHONPATH externo.
  C15 (A04): Varredura na raiz do repositório garantindo ausência de `servidores.csv` nominal e zero-byte soltos.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys
from typing import Callable

import pandas as pd

from auditoria_fairness_e4 import calcular_auditoria_subgrupos, carregar_explicacao_shap_versionada
from gerar_protegidos_iptu_social import N_IMOVEIS, gerar
from protecao_iptu_social import (
    ProtegidoNaListaError,
    excluir_protegidos,
    validar_lista_cobranca,
)

RAIZ = Path(__file__).resolve().parent.parent
RAIZ_REPO = RAIZ.parent.parent
DOCS = RAIZ / "docs"
MVP = RAIZ / "mvp"

PADRAO_LINK_MD = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
PADRAO_CPF = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")
PADRAO_CNPJ = re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b")


def _item(codigo: str, descricao: str, aprovado: bool, detalhe: str) -> dict:
    return {"codigo": codigo, "descricao": descricao, "aprovado": bool(aprovado), "detalhe": detalhe}


def _faltantes(caminhos: list[Path], exigir_nao_vazio: bool = False) -> list[str]:
    ausentes: list[str] = []
    for p in caminhos:
        if not p.exists() or (exigir_nao_vazio and p.stat().st_size == 0):
            ausentes.append(str(p.relative_to(RAIZ)))
    return ausentes


def _links_quebrados_em_md(arquivos_md: list[Path]) -> list[str]:
    quebrados: list[str] = []
    for arq in arquivos_md:
        texto_sem_codigo = re.sub(r"```.*?```", "", arq.read_text(encoding="utf-8"), flags=re.DOTALL)
        for m in PADRAO_LINK_MD.finditer(texto_sem_codigo):
            alvo = m.group(1).strip()
            if not alvo or alvo.startswith(("http://", "https://", "mailto:", "#")):
                continue
            caminho_limpo = alvo.split("#", 1)[0].strip()
            if caminho_limpo and not (arq.parent / caminho_limpo).resolve().exists():
                quebrados.append(f"{arq.relative_to(RAIZ)} -> {alvo}")
    return quebrados


def _c01_componentes_docs() -> dict:
    faltando = _faltantes([
        DOCS / "MVP_SISTEMA_INTELIGENCIA_TRIBUTARIA.md",
        DOCS / "MODEL_CARD.md",
        DOCS / "RELATORIO_IMPACTO_ALGORITMICO.md",
    ])
    return _item("C01", "Três componentes do portfólio (MVP, Model Card e RIA) presentes em /docs",
                 not faltando, "OK" if not faltando else f"Ausentes: {faltando}")


def _c02_governanca_docs() -> dict:
    faltando = _faltantes([
        RAIZ / "README.md", DOCS / "README.md", DOCS / "E4_PORTFOLIO_GOVERNANCA_ETICA.md",
        DOCS / "PROTECAO_IPTU_SOCIAL_E3.md", DOCS / "ADRs_SPRINT5.md", DOCS / "DIARIO_DE_BORDO.md",
    ])
    return _item("C02", "Documentação de governança, índice da banca, ADRs e Diário de Bordo presentes",
                 not faltando, "OK" if not faltando else f"Ausentes: {faltando}")


def _c03_artefatos_binarios() -> dict:
    esperados = [
        DOCS / "Model_Card_E1_Versao_Oficial.pdf", DOCS / "MODEL_CARD_CONSOLIDADO_E4.pdf",
        DOCS / "E4_PORTFOLIO_GOVERNANCA_ETICA.pdf", DOCS / "RELATORIO_IMPACTO_ALGORITMICO.pdf",
        DOCS / "MVP_SISTEMA_INTELIGENCIA_TRIBUTARIA.pdf",
        DOCS / "figuras" / "shap_summary_m1.png", DOCS / "figuras" / "shap_waterfall_m1.png",
        DOCS / "figuras" / "fairness_quintis_m1.png", DOCS / "figuras" / "fairness_regioes_m1.png",
        DOCS / "figuras" / "mvp" / "01_resumo.png", DOCS / "figuras" / "mvp" / "02_ranking_de_devedores.png",
        DOCS / "figuras" / "mvp" / "03_mapa_por_setor.png", DOCS / "figuras" / "mvp" / "04_projecao_de_arrecadacao.png",
        DOCS / "figuras" / "mvp" / "05_sobre_o_modelo.png",
        MVP / "modelos" / "v1" / "inadimplencia.joblib", MVP / "modelos" / "v1" / "recuperabilidade.joblib",
        MVP / "modelos" / "v1" / "checksums.sha256", MVP / "resultados" / "lote" / "ativo.json",
        MVP / "app" / "painel_sprint4.py",
    ]
    faltando = _faltantes(esperados, exigir_nao_vazio=True)
    return _item("C03", "PDFs oficiais, figuras (SHAP, Fairness e MVP) e binários do MVP íntegros na pasta E4",
                 not faltando, f"{len(esperados)} artefatos verificados" if not faltando else f"Ausentes/vazios: {faltando}")


def _c04_links_markdown() -> dict:
    mds = [p for p in sorted([RAIZ / "README.md", MVP / "README.md", *DOCS.glob("*.md")]) if p.exists()]
    quebrados = _links_quebrados_em_md(mds)
    return _item("C04", "Todos os links relativos e imagens nos documentos Markdown resolvem sem erro",
                 len(mds) >= 8 and not quebrados,
                 f"{len(mds)} arquivos Markdown auditados, 0 link quebrado" if not quebrados else f"Quebrados: {quebrados}")


def _checar_termos(caminho: Path, termos: list[str]) -> list[str]:
    if not caminho.exists():
        return termos
    txt = caminho.read_text(encoding="utf-8").lower()
    return [t for t in termos if t not in txt]


def _c05_secoes_model_card() -> dict:
    faltam = _checar_termos(DOCS / "MODEL_CARD.md", [
        "identificação e detalhes do modelo", "uso pretendido", "usos proibidos",
        "fatores e variáveis", "dados de treinamento", "métricas", "subgrupos",
        "vieses", "explicabilidade", "contestação", "iptu social",
    ])
    return _item("C05", "Model Card em /docs contempla todas as seções de Mitchell et al. (2019) e IPTU Social",
                 not faltam, "OK" if not faltam else f"Termos ausentes: {faltam}")


def _c06_secoes_ria() -> dict:
    faltam = _checar_termos(DOCS / "RELATORIO_IMPACTO_ALGORITMICO.md", [
        "inventário de dados e privacidade", "base legal", "retenção",
        "paridade demográfica", "igualdade de oportunidade", "shap",
        "art. 20 da lgpd", "impactos sociais", "iptu social", "31.089",
    ])
    return _item("C06", "RIA em /docs contempla as 4 seções obrigatórias (LGPD, Fairness, Art. 20/SHAP, Impactos) e E3",
                 not faltam, "OK" if not faltam else f"Termos ausentes: {faltam}")


def _c07_etica_digital() -> dict:
    faltam = _checar_termos(DOCS / "E4_PORTFOLIO_GOVERNANCA_ETICA.md", [
        "ética digital", "ativos estratégicos", "assimetria", "valor público",
        "soberania", "accountability", "quatro camadas", "exclusão digital",
        "atendimento presencial", "chouldechova",
    ])
    return _item("C07", "Documento principal do E4 articula Ética Digital, LGPD e Governança Pública",
                 not faltam, "OK" if not faltam else f"Termos ausentes: {faltam}")


def _c08_e_c09_chouldechova_e_shap() -> tuple[dict, dict]:
    try:
        m1_aud, resumo_aud = calcular_auditoria_subgrupos()
        dados_shap = carregar_explicacao_shap_versionada()
        erro_ch = float(resumo_aud["quintis_renda_m1"]["erro_max_identidade_chouldechova"])
        c08 = _item("C08", "Artefatos de auditoria e JSON SHAP versionado (A09) íntegros",
                    len(m1_aud) == 12 and dados_shap["versao_modelo"] == "sprint4-v1",
                    "12 subgrupos do M1 + JSON SHAP reconciliado")
        c09 = _item("C09", "Identidade matemática de Chouldechova (2017) conferida nos subgrupos do M1",
                    erro_ch < 1e-6, f"Erro absoluto máximo = {erro_ch:.2e}")
        return c08, c09
    except Exception as exc:
        return _item("C08", "Artefatos de auditoria íntegros", False, str(exc)), _item(
            "C09", "Identidade de Chouldechova conferida", False, str(exc)
        )


def _c10_e_c11_protecao_unitaria() -> tuple[dict, dict]:
    tabela_prot = gerar()
    protegidos = set(tabela_prot.loc[tabela_prot["protegido_iptu_social"] == 1, "id_imovel"].astype(int))
    carteira_teste = pd.DataFrame({"id_imovel": range(1, N_IMOVEIS + 1)})
    filtrada = excluir_protegidos(carteira_teste, protegidos)
    validar_lista_cobranca(filtrada, protegidos)
    ok_c10 = (len(protegidos) == 31_089) and (len(filtrada) == N_IMOVEIS - 31_089)
    c10 = _item("C10", "Trava de entrada e saída do IPTU Social exclui 100% dos 31.089 imóveis protegidos",
                ok_c10, f"Protegidos = {len(protegidos)}; elegíveis = {len(filtrada)}")

    bloqueou = False
    try:
        validar_lista_cobranca(carteira_teste, protegidos)
    except ProtegidoNaListaError:
        bloqueou = True
    c11 = _item("C11", "Trava de saída bloqueia lista sabotada levantando ProtegidoNaListaError",
                bloqueou, "Exceção ProtegidoNaListaError acionada sobre 31.089 intrusos")
    return c10, c11


def _c12_varredura_pii_e4() -> dict:
    ocorrencias: list[str] = []
    if (RAIZ / ".env").exists():
        ocorrencias.append(".env versionado")
    for arq in RAIZ.rglob("*"):
        if not arq.is_file() or arq.suffix.lower() not in {".py", ".md", ".csv", ".json", ".ini", ".txt"}:
            continue
        if ".pytest_cache" in arq.parts or "__pycache__" in arq.parts:
            continue
        txt = arq.read_text(encoding="utf-8", errors="ignore")
        if PADRAO_CPF.search(txt) or PADRAO_CNPJ.search(txt):
            ocorrencias.append(str(arq.relative_to(RAIZ)))
    return _item("C12", "Varredura de privacidade (LGPD): ausência de CPF, CNPJ ou arquivo .env em E4",
                 not ocorrencias, "0 ocorrência" if not ocorrencias else f"Alerta: {ocorrencias}")


def _c13_intersecao_zero_lote_publicado() -> dict:
    """Gate Crítico A01: verifica que o lote ativo em mvp/resultados/lote/ tem 0 protegidos."""
    try:
        tabela_prot = gerar()
        protegidos = set(tabela_prot.loc[tabela_prot["protegido_iptu_social"] == 1, "id_imovel"].astype(int))
        ativo = json.loads((MVP / "resultados" / "lote" / "ativo.json").read_text(encoding="utf-8"))
        pasta_lote = MVP / "resultados" / "lote" / str(ativo["lote"])
        intrusos_por_tabela: dict[str, int] = {}
        for nome in ("creditos_m2.csv.gz", "devedores_m2.csv.gz", "risco_m1.csv.gz"):
            ids = pd.read_csv(pasta_lote / nome, compression="gzip", sep=";", usecols=["id_imovel"])["id_imovel"]
            intrusos_por_tabela[nome] = int(ids.astype(int).isin(protegidos).sum())
        soma_intrusos = sum(intrusos_por_tabela.values())
        return _item(
            "C13",
            "Gate Crítico A01: lote ativo publicado em mvp/resultados/lote/ possui interseção ZERO com protegidos",
            soma_intrusos == 0,
            f"Lote {ativo['lote']} conferido: {intrusos_por_tabela}",
        )
    except Exception as exc:
        return _item("C13", "Gate Crítico A01: interseção zero no lote publicado", False, str(exc))


def _c14_abertura_autonoma_mvp() -> dict:
    """Gate Alto A02: verifica resolução do pacote pipeline e carga completa do serviço Qt/Streamlit."""
    inseriu = False
    if str(MVP) not in sys.path:
        sys.path.insert(0, str(MVP))
        inseriu = True
    try:
        from app.qt import servico  # type: ignore
        lote_dir, mod_dir = servico.pastas_padrao()
        painel_inst = servico.Painel(lote_dir, mod_dir)
        lote = painel_inst.carregar()
        sel = painel_inst.selecionar(servico.Estado())
        rk = painel_inst.ranking(sel, servico.Estado())
        ok = len(lote.devedores) > 0 and len(rk) == 50
        return _item(
            "C14",
            "Gate Alto A02: MVP resolve `pipeline.*` e carrega lote governado autonomamente",
            ok,
            f"Devedores elegíveis={len(lote.devedores)}, top-50 carregado sem erro",
        )
    except Exception as exc:
        return _item("C14", "Gate Alto A02: abertura autônoma do MVP", False, str(exc))
    finally:
        if inseriu and str(MVP) in sys.path:
            sys.path.remove(str(MVP))


def _c15_higiene_raiz_repositorio() -> dict:
    """Gates A04 e A12: garante que servidores.csv nominal e CSVs de 0 byte não estão distribuídos na raiz."""
    problemas: list[str] = []
    pasta_dados_raiz = RAIZ_REPO / "dados"
    if (pasta_dados_raiz / "servidores.csv").exists():
        problemas.append("dados/servidores.csv nominal presente na raiz (A04)")
    if pasta_dados_raiz.exists():
        for csv_arq in pasta_dados_raiz.glob("*.csv"):
            if csv_arq.stat().st_size == 0:
                problemas.append(f"CSV de zero byte sem remoção/tratamento: dados/{csv_arq.name} (A12)")
    return _item(
        "C15",
        "Gates A04/A12: acervo `dados/` da raiz livre de base nominal `servidores.csv` e de CSVs zero-byte",
        not problemas,
        "Acervo da raiz higienizado" if not problemas else f"Pendências: {problemas}",
    )


def executar_verificacao(salvar_json: bool = False) -> dict:
    c08, c09 = _c08_e_c09_chouldechova_e_shap()
    c10, c11 = _c10_e_c11_protecao_unitaria()
    regras: list[Callable[[], dict]] = [
        _c01_componentes_docs,
        _c02_governanca_docs,
        _c03_artefatos_binarios,
        _c04_links_markdown,
        _c05_secoes_model_card,
        _c06_secoes_ria,
        _c07_etica_digital,
        lambda: c08,
        lambda: c09,
        lambda: c10,
        lambda: c11,
        _c12_varredura_pii_e4,
        _c13_intersecao_zero_lote_publicado,
        _c14_abertura_autonoma_mvp,
        _c15_higiene_raiz_repositorio,
    ]
    controles = [regra() for regra in regras]
    aprovados = sum(1 for c in controles if c["aprovado"])
    resultado = {
        "sprint": "Sprint 5 — Governança e Ética (E4 — Portfólio Revisado e Remediado A01–A15)",
        "total_controles": len(controles),
        "controles_aprovados": aprovados,
        "aprovado_integralmente": aprovados == len(controles),
        "controles": controles,
    }
    if salvar_json:
        destino_json = DOCS / "dados_auditoria" / "verificacao_portfolio_e4.json"
        destino_json.parent.mkdir(parents=True, exist_ok=True)
        destino_json.write_text(json.dumps(resultado, indent=2, ensure_ascii=False), encoding="utf-8")
    return resultado


if __name__ == "__main__":
    rel = executar_verificacao(salvar_json=True)
    for item in rel["controles"]:
        selo = "[OK]" if item["aprovado"] else "[FALHA]"
        print(f"{selo} {item['codigo']} — {item['descricao']} ({item['detalhe']})")
    print(f"\nResultado final: {rel['controles_aprovados']}/{rel['total_controles']} controles aprovados.")
    sys.exit(0 if rel["aprovado_integralmente"] else 1)
