"""Présentateur : machine d'états du parcours + orchestration du noyau.

Aucun import Qt. Le traitement est délégué à un « exécuteur » injectable :
synchrone en test, en arrière-plan (QThread) dans l'interface réelle.
"""
from __future__ import annotations

from typing import Any, Callable, Literal, Protocol

from vrestore.diagnosis import Diagnosis
from vrestore.ffmpeg import FFmpegIntrouvableError
from vrestore.probe import FichierVideoInvalideError
from vrestore.restore import RestaurationEchoueeError

from .viewmodels import AnalyseView, analyse_view

Etat = Literal["vide", "analyse", "resultats", "export", "termine", "erreur"]

_ERREURS_FR = (FichierVideoInvalideError, RestaurationEchoueeError, FFmpegIntrouvableError)


def _message_fr(exc: Exception) -> str:
    if isinstance(exc, _ERREURS_FR):
        return str(exc)
    return f"Une erreur inattendue est survenue : {exc}"


def synchrone(
    travail: Callable[[], Any],
    succes: Callable[[Any], None],
    echec: Callable[[Exception], None],
) -> None:
    """Exécuteur synchrone (tests) : lance le travail et route le résultat."""
    try:
        resultat = travail()
    except Exception as exc:  # noqa: BLE001 - routé vers le callback d'échec
        echec(exc)
    else:
        succes(resultat)


class Moteur(Protocol):
    def analyser(self, path: str) -> Diagnosis: ...
    def restaurer(
        self, path: str, selection: list[tuple[str, str]], fmt_id: str,
        progress_cb: Callable[[float], None],
    ) -> str: ...


Executeur = Callable[
    [Callable[[], Any], Callable[[Any], None], Callable[[Exception], None]], None
]


class Presenter:
    def __init__(self, moteur: Moteur, executeur: Executeur) -> None:
        self.moteur = moteur
        self.executeur = executeur
        self.etat: Etat = "vide"
        self._chemin: str | None = None

        # Callbacks branchés par l'interface (no-op par défaut).
        self.on_etat_change: Callable[[Etat], None] = lambda e: None
        self.on_progress: Callable[[float], None] = lambda f: None
        self.on_erreur: Callable[[str], None] = lambda msg: None
        self.on_resultats: Callable[[AnalyseView], None] = lambda vue: None
        self.on_termine: Callable[[str], None] = lambda chemin: None

    def _set_etat(self, etat: Etat) -> None:
        self.etat = etat
        self.on_etat_change(etat)

    def ouvrir(self, path: str) -> None:
        self._chemin = path
        self._set_etat("analyse")

        def travail() -> Diagnosis:
            return self.moteur.analyser(path)

        def succes(diag: Diagnosis) -> None:
            self._set_etat("resultats")
            self.on_resultats(analyse_view(diag))

        def echec(exc: Exception) -> None:
            self._set_etat("erreur")
            self.on_erreur(_message_fr(exc))

        self.executeur(travail, succes, echec)

    def exporter(
        self, selection: list[tuple[str, str]], fmt_id: str,
        dossier: str | None = None,
    ) -> None:
        if not self._chemin:
            self._set_etat("erreur")
            self.on_erreur("Ouvrez d'abord une vidéo.")
            return
        chemin = self._chemin
        self._set_etat("export")

        def travail() -> str:
            return self.moteur.restaurer(chemin, selection, fmt_id, self.on_progress)

        def succes(sortie: str) -> None:
            self._set_etat("termine")
            self.on_termine(sortie)

        def echec(exc: Exception) -> None:
            self._set_etat("erreur")
            self.on_erreur(_message_fr(exc))

        self.executeur(travail, succes, echec)
