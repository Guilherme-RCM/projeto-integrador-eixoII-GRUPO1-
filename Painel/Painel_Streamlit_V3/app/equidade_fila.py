"""Comunicação territorial do lote sintético, igual nas duas interfaces."""
import pandas as pd

from pipeline.governanca.equidade import lista_de_acao


def alcance_territorial(devedores: pd.DataFrame) -> str:
    if devedores.empty or "quintil_renda" not in devedores:
        return "Seleção por quintil territorial indisponível neste lote."
    ids = lista_de_acao(devedores, 0.10, "valor_esperado_centavos")
    selecionados = devedores["id_imovel"].isin(ids)
    contagens = selecionados.groupby(devedores["quintil_renda"]).agg(["sum", "size"])
    grupos = [f"Q{q} {int(r['sum']):,}/{int(r['size']):,}".replace(",", ".")
              for q, r in contagens.iterrows()]
    return "Primeiros 10% do lote integral por valor esperado (selecionados/elegíveis): " + " · ".join(grupos)
