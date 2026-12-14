"""Assistant en ligne via un point d'accès SANS clé (ex. Pollinations « classic »).

« Au mieux » : si le réseau échoue ou renvoie du vide, on se replie
silencieusement sur l'assistant pré-écrit. Seul le résumé texte est envoyé.
"""
from __future__ import annotations

import urllib.request

from ..diagnosis import Diagnosis
from .base import Assistant, resumer_pour_ia


class OnlineKeylessAssistant:
    def __init__(self, endpoint: str, repli: Assistant) -> None:
        self.endpoint = endpoint
        self.repli = repli

    def disponible(self) -> bool:
        return True  # disponibilité réelle vérifiée à l'usage (repli sinon)

    def _poster(self, payload: str) -> str:
        req = urllib.request.Request(
            self.endpoint,
            data=payload.encode("utf-8"),
            headers={"Content-Type": "text/plain; charset=utf-8"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read().decode("utf-8", "replace")

    def expliquer(self, d: Diagnosis) -> str:
        prompt = (
            "Explique simplement, en français et sans jargon, ce diagnostic "
            "d'une vidéo :\n" + resumer_pour_ia(d)
        )
        try:
            return self._poster(prompt).strip() or self.repli.expliquer(d)
        except Exception:
            return self.repli.expliquer(d)

    def conseiller(self, d: Diagnosis, question: str | None) -> str:
        prompt = (
            "Conseille des réglages de restauration fidèle (ne jamais modifier "
            "le contenu) en français simple :\n" + resumer_pour_ia(d)
        )
        if question:
            prompt += "\n\nQuestion de l'utilisateur : " + question
        try:
            return self._poster(prompt).strip() or self.repli.conseiller(d, question)
        except Exception:
            return self.repli.conseiller(d, question)
