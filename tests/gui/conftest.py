"""Configuration des tests d'interface : Qt en mode hors-écran (headless)."""
import os

# Doit être positionné avant toute création de QApplication.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
