"""Exécution d'un travail long hors du thread d'interface (Qt).

`Tache` enveloppe une fonction `fn(progress_cb)` et expose des signaux ;
`lancer_en_arriere_plan` la déplace dans un QThread et branche les callbacks.
"""
from __future__ import annotations

from typing import Any, Callable

from PySide6.QtCore import QObject, QThread, Signal


class Tache(QObject):
    progression = Signal(float)
    fini = Signal(object)
    echoue = Signal(str)

    def __init__(self, fn: Callable[[Callable[[float], None]], Any]) -> None:
        super().__init__()
        self._fn = fn

    def run(self) -> None:
        try:
            resultat = self._fn(self.progression.emit)
        except Exception as exc:  # noqa: BLE001 - routé vers le signal echoue
            self.echoue.emit(str(exc))
        else:
            self.fini.emit(resultat)


def lancer_en_arriere_plan(
    fn: Callable[[Callable[[float], None]], Any],
    on_progress: Callable[[float], None] | None = None,
    on_fini: Callable[[Any], None] | None = None,
    on_echec: Callable[[str], None] | None = None,
) -> QThread:
    """Exécute `fn` dans un QThread, livre les résultats via les callbacks.

    Nécessite une boucle d'événements Qt active (interface réelle)."""
    thread = QThread()
    tache = Tache(fn)
    tache.moveToThread(thread)

    if on_progress is not None:
        tache.progression.connect(on_progress)
    if on_fini is not None:
        tache.fini.connect(on_fini)
    if on_echec is not None:
        tache.echoue.connect(on_echec)

    thread.started.connect(tache.run)
    tache.fini.connect(lambda *_: thread.quit())
    tache.echoue.connect(lambda *_: thread.quit())
    thread.finished.connect(tache.deleteLater)
    thread.finished.connect(thread.deleteLater)

    # Conserver une référence pour éviter le ramasse-miettes prématuré.
    thread._tache = tache  # type: ignore[attr-defined]
    thread.start()
    return thread
