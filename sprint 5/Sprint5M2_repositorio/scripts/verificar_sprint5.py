"""Verificações da Sprint 5 num só comando — o "agente de governança" da entrega.

Uso:
    python scripts/verificar_sprint5.py      (≈ 2 min; grava reports/sprint5/verificacoes.json)

Controles (todos obrigatórios; mesmo contrato de estado da Sprint 4: aprovado, reprovado ou não executado):
    testes            tests/governanca, tests/ml e tests/vetorial
    contratos         import-linter (inclui os contratos da governança)
    tipos             Pyright no código de produção (etl, src, pipeline)
    estrutura         complexidade ≤ 10, função ≤ 50 linhas, módulo ≤ 250 linhas e manutenibilidade ≥ 20
                      em pipeline/ml e pipeline/governanca
    pacote_v2         integridade de cada arquivo do models/sprint5/v2 contra o checksums.sha256
    v1_intacto        o pacote v1 continua íntegro e com os mesmos modelos da Sprint 4
    lote_v2           lote ativo lido como o painel lê (com o atestado do IPTU Social), protocolo compatível e
                      VARREDURA: nenhum imóvel do cadastro de beneficiários aparece nos arquivos do lote
    governanca        saídas da análise íntegras, feitas sobre as predições e o protocolo atuais; explicação exata
    documentos        premissas do texto verdadeiras e documentos iguais aos regerados dos relatórios
    referencias       todos os DOIs da Sprint 5 conferidos (cache do Crossref e do DataCite)
    links             links locais dos documentos da Sprint 5 apontam para arquivos que existem
    privacidade       documentos e relatórios sem caminho local, e-mail ou número no formato de CPF
"""
from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))

import verificar_sprint4 as v4  # noqa: E402  (mesmos estados, mesma execução protegida e mesmos limites)
from pipeline.dominio import FUSO_PALMAS  # noqa: E402

SAIDA = RAIZ / "reports" / "sprint5" / "verificacoes.json"
PROTOCOLO = RAIZ / "configs" / "sprint5_v3.yaml"
LOTE, PACOTE = RAIZ / "reports" / "sprint5" / "lote", RAIZ / "models" / "sprint5" / "v3"
DOCS = RAIZ / "docs" / "sprint5"
V1_ESPERADO = {"inadimplencia.joblib": "5533b49c", "recuperabilidade.joblib": "c139f6ca"}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
CPF = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


def testes() -> dict:
    proc = v4.rodar(sys.executable, "-m", "pytest", "tests/governanca", "tests/ml", "tests/vetorial", "-q",
                    "-p", "no:cacheprovider")
    return {"status": v4.situacao(proc.returncode == 0), "resumo": v4._ultima_linha(proc)}


def estrutura() -> dict:
    alvos = ("pipeline/ml", "pipeline/governanca")
    cc = {k: v for a in alvos for k, v in json.loads(v4.rodar("radon", "cc", "-j", a).stdout).items()}
    raw = {k: v for a in alvos for k, v in json.loads(v4.rodar("radon", "raw", "-j", a).stdout).items()}
    mi = {k: v for a in alvos for k, v in json.loads(v4.rodar("radon", "mi", "-j", a).stdout).items()}
    blocos = [b for lista in cc.values() for b in lista]
    funcoes = [b.get("endline", b["lineno"]) - b["lineno"] + 1 for b in blocos if b["type"] in ("function", "method")]
    r = {"complexidade_max": max(b["complexity"] for b in blocos), "maior_funcao_linhas": max(funcoes),
         "maior_modulo_sloc": max(v["sloc"] for v in raw.values()),
         "menor_manutenibilidade": round(min(v["mi"] for v in mi.values()), 1)}
    return {"status": v4.situacao(v4._dentro_dos_limites(r)), **r}


def pacote_v2() -> dict:
    conferidos = v4._integridade(PACOTE)
    return {"status": v4.APROVADO, "arquivos_conferidos": len(conferidos),
            "modelos": {m: conferidos[m][:12] for m in v4.MODELOS_DO_PACOTE}}


def v1_intacto() -> dict:
    conferidos = v4._integridade(RAIZ / "models" / "sprint4" / "v1")
    iguais = {m: conferidos[m].startswith(p) for m, p in V1_ESPERADO.items()}
    return {"status": v4.situacao(all(iguais.values())), "modelos_iguais_aos_da_sprint4": iguais}


def lote_v2() -> dict:
    from pipeline.governanca import protecao
    from pipeline.ml import artefatos, config, painel
    from pipeline.ml import lote as publicador
    p = config.carregar(PROTOCOLO)
    l = painel.carregar_lote(LOTE, PACOTE)                        # confere manifesto, hashes, pacote e atestado
    publicador.exigir_compatibilidade(p, artefatos.ler_metadados(PACOTE))
    regra = p.iptu_social
    assert regra is not None, "o protocolo da Sprint 5 precisa do bloco iptu_social"
    cadastro = protecao.carregar_cadastro(p.caminho(regra.cadastro, RAIZ), regra.sha256, p.data_corte)
    protegidos = sorted(cadastro.imoveis)
    vazados = {nome: int(tabela["id_imovel"].isin(protegidos).sum())
               for nome, tabela in (("creditos_m2", l.creditos), ("devedores_m2", l.devedores), ("risco_m1", l.risco))}
    atestado = l.manifesto["protecao"]["iptu_social"]
    ok = not any(vazados.values()) and atestado["concilia"] and atestado["imoveis_excluidos"] == len(protegidos)
    return {"status": v4.situacao(ok), "lote": l.manifesto["lote"], "imoveis_protegidos": len(protegidos),
            "protegidos_encontrados_no_lote": vazados, "atestado_concilia": atestado["concilia"]}


def governanca() -> dict:
    from pipeline.camadas import sha256_arquivo
    pasta = RAIZ / "reports" / "sprint5" / "governanca"
    g = json.loads((pasta / "governanca.json").read_text(encoding="utf-8"))
    saidas = {n: sha256_arquivo(pasta / n) == h for n, h in g["saidas_sha256"].items()}
    entradas = {n: sha256_arquivo(RAIZ / n) == h for n, h in g["entradas_sha256"].items()}
    e = json.loads((pasta / "explicacao.json").read_text(encoding="utf-8"))
    exata = e["fidelidade_erro_maximo"] <= e["tolerancia"]
    ok = all(saidas.values()) and all(entradas.values()) and exata
    return {"status": v4.situacao(ok), "saidas_integras": saidas, "entradas_atuais": entradas,
            "fidelidade_erro_maximo": e["fidelidade_erro_maximo"]}


def documentos() -> dict:
    import gerar_documentos_sprint5 as gd
    import gerar_doc_base_vetorial as base_doc
    dados = gd.carregar()
    violadas = gd.premissas(dados)
    v = gd.valores(dados)
    desatualizados = [nome for nome in gd.DOCUMENTOS
                      if base_doc.preencher((gd.MODELOS / f"{nome}.modelo.md").read_text(encoding="utf-8"), v)
                      != (DOCS / f"{nome}.md").read_text(encoding="utf-8")]
    pdfs = {nome: (DOCS / f"{nome}.pdf").exists() for nome in gd.DOCUMENTOS}
    ok = not violadas and not desatualizados and all(pdfs.values())
    return {"status": v4.situacao(ok), "premissas_violadas": violadas, "documentos_desatualizados": desatualizados,
            "pdfs_presentes": pdfs}


def _markdowns() -> list[Path]:
    return sorted(DOCS.glob("*.md")) + [RAIZ / "SPRINT5.md"]


def links() -> dict:
    quebrados = []
    for arquivo in _markdowns():
        for alvo in LINK.findall(arquivo.read_text(encoding="utf-8")):
            if not alvo.startswith(("http://", "https://", "mailto:")) and not (arquivo.parent / alvo).exists():
                quebrados.append(f"{arquivo.relative_to(RAIZ).as_posix()} → {alvo}")
    return {"status": v4.situacao(not quebrados), "quebrados": quebrados}


def privacidade() -> dict:
    alvos = _markdowns() + sorted((RAIZ / "reports" / "sprint5" / "governanca").glob("*.json"))
    achados = []
    for arquivo in alvos:
        texto = arquivo.read_text(encoding="utf-8")
        for nome, padrao in (("caminho local", v4.CAMINHO_LOCAL), ("e-mail", EMAIL), ("CPF", CPF)):
            if padrao.search(texto):
                achados.append(f"{arquivo.relative_to(RAIZ).as_posix()}: {nome}")
    return {"status": v4.situacao(not achados), "achados": achados}


CONTROLES: dict[str, Callable[[], dict]] = {
    "testes": testes, "contratos": v4.contratos, "tipos": v4.tipos, "estrutura": estrutura, "pacote_v2": pacote_v2,
    "v1_intacto": v1_intacto, "lote_v2": lote_v2, "governanca": governanca, "documentos": documentos,
    "referencias": lambda: v4.referencias("docs/sprint5"), "links": links, "privacidade": privacidade}


def consolidar(controles: dict[str, dict]) -> dict:
    estados = {n: (controles[n].get("status") if isinstance(controles.get(n), dict) else "ausente") for n in CONTROLES}
    reprovados = [n for n, s in estados.items() if s not in (v4.APROVADO, v4.NAO_EXECUTADO)]
    pendentes = [n for n, s in estados.items() if s == v4.NAO_EXECUTADO]
    estado = v4.REPROVADO if reprovados else v4.PENDENTE if pendentes else v4.APROVADO
    return {"estado": estado, "reprovados": reprovados, "pendentes": pendentes}


def main() -> int:
    controles = {nome: v4.executar(funcao) for nome, funcao in CONTROLES.items()}
    final = consolidar(controles)
    resultado = {"executado_em": datetime.now(FUSO_PALMAS).isoformat(timespec="seconds"),
                 "commit": v4.rodar("git", "rev-parse", "--short", "HEAD").stdout.strip(), **final,
                 "controles": controles}
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(resultado, ensure_ascii=False, indent=1))
    print(v4.mensagem(final))
    return v4.CODIGO_DE_SAIDA[final["estado"]]


if __name__ == "__main__":
    sys.exit(main())
