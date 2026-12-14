"""Assistant IA optionnel, sans compte.

Trois implémentations interchangeables derrière une interface commune :
- PrewrittenAssistant : textes pré-écrits, toujours disponible, aucun réseau ;
- OnlineKeylessAssistant : point d'accès en ligne SANS clé, repli automatique ;
- LocalAssistant : modèle local (llama.cpp), téléchargé à la demande.
"""
from __future__ import annotations

from typing import Literal

from .base import Assistant, resumer_pour_ia
from .local import LocalAssistant
from .online import OnlineKeylessAssistant
from .prewritten import PrewrittenAssistant

__all__ = [
    "Assistant",
    "PrewrittenAssistant",
    "OnlineKeylessAssistant",
    "LocalAssistant",
    "resumer_pour_ia",
    "get_assistant",
]


def get_assistant(mode: Literal["aucun", "local", "en_ligne"], **cfg) -> Assistant:
    """Fabrique l'assistant selon le mode choisi. Le repli est toujours le pré-écrit."""
    repli = PrewrittenAssistant()
    if mode == "aucun":
        return repli
    if mode == "local":
        return LocalAssistant(cfg.get("model_path"), repli)
    if mode == "en_ligne":
        return OnlineKeylessAssistant(cfg.get("endpoint", ""), repli)
    raise ValueError(f"Mode d'assistant inconnu : {mode!r}")
