"""Point d'entrée : écran de licence puis fenêtre principale."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.ui.main_window import main  # noqa: E402
from app.ui.splash import run_splash  # noqa: E402

if __name__ == "__main__":
    run_splash()
    main()
