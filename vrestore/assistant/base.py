"""Interface commune de l'assistant et résumé texte confidentiel pour l'IA."""
from __future__ import annotations

from typing import Protocol

from ..diagnosis import Diagnosis


class Assistant(Protocol):
    def disponible(self) -> bool: ...
    def expliquer(self, d: Diagnosis) -> str: ...
    def conseiller(self, d: Diagnosis, question: str | None) -> str: ...


def resumer_pour_ia(d: Diagnosis) -> str:
    """Résumé texte envoyé à l'IA. Ne contient JAMAIS le nom ni le chemin du fichier."""
    p = d.properties
    son = "avec son" if p.has_audio else "sans son"
    points = ", ".join(f.titre_fr for f in d.findings) or "aucun point particulier"
    return (
        f"Vidéo {p.width}x{p.height}, {p.fps:.0f} images/s, {p.duration_s:.0f} s, "
        f"codec {p.video_codec}, {son}.\n"
        f"Points détectés : {points}."
    )
