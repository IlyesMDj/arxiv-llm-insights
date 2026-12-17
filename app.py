"""Point d'entrée Streamlit : ``streamlit run app.py``."""

import sys
from pathlib import Path

# Permet de lancer l'application sans installer le paquet (``pip install -e .`` reste conseillé).
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from arxiv_insights.presentation.streamlit_app import main

main()
