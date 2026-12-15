"""Point d'entrée de l'exécutable empaqueté (PyInstaller)."""
import sys

from vrestore_gui.app import main

if __name__ == "__main__":
    sys.exit(main())
