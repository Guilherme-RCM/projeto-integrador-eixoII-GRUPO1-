"""Entrada independente do painel v3 para o Streamlit Community Cloud."""
from pathlib import Path
import runpy

PAINEL = Path(__file__).resolve().parent
runpy.run_path(str(PAINEL / "app" / "painel_sprint4.py"), run_name="__main__")
