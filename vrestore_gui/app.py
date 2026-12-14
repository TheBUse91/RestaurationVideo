"""Point d'entrée de l'interface : création de l'application et de la fenêtre."""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QMainWindow

APP_TITRE = "Restauration Vidéo"  # nom de travail (provisoire)


def creer_application(argv: list[str] | None = None) -> QApplication:
    """Renvoie l'unique QApplication (la crée si besoin)."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(argv if argv is not None else sys.argv)
        app.setApplicationName(APP_TITRE)
    return app


def creer_fenetre() -> QMainWindow:
    """Crée la fenêtre principale (vide à ce stade)."""
    fenetre = QMainWindow()
    fenetre.setWindowTitle(APP_TITRE)
    fenetre.resize(900, 640)
    return fenetre


def main() -> int:
    app = creer_application()
    fenetre = creer_fenetre()
    fenetre.show()
    return app.exec()
