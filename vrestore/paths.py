"""Localisation des ressources, en développement comme en mode « gelé ».

En développement, la racine des ressources est le dossier du dépôt (parent du
paquet `vrestore`). Une fois l'application empaquetée par PyInstaller, c'est
`sys._MEIPASS` (ou, à défaut, le dossier de l'exécutable).
"""
from __future__ import annotations

import os
import sys


def bundle_root() -> str:
    """Racine sous laquelle se trouvent les ressources embarquées."""
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        return meipass if meipass else os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resource_path(*parts: str) -> str:
    """Chemin absolu d'une ressource, relatif à `bundle_root()`."""
    return os.path.normpath(os.path.join(bundle_root(), *parts))
