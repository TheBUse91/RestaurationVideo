"""Assistant pré-écrit : toujours disponible, sans réseau ni modèle."""
from __future__ import annotations

from ..diagnosis import Diagnosis


class PrewrittenAssistant:
    def disponible(self) -> bool:
        return True

    def expliquer(self, d: Diagnosis) -> str:
        if not d.findings:
            return d.resume_fr
        lignes = [d.resume_fr, ""]
        lignes += [f"• {f.titre_fr} : {f.explication_fr}" for f in d.findings]
        return "\n".join(lignes)

    def conseiller(self, d: Diagnosis, question: str | None) -> str:
        base = self.expliquer(d)
        if d.findings:
            ordre = ", ".join(f.titre_fr.lower() for f in d.findings)
            return (
                base
                + f"\n\nConseil : vous pouvez corriger {ordre}. Lancez un aperçu "
                "avant/après avant d'appliquer — rien n'est modifié tant que vous "
                "n'avez pas validé."
            )
        return base + "\n\nAucun réglage n'est nécessaire : la vidéo est déjà bonne."
