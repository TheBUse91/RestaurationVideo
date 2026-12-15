"""Point d'entrée de l'interface : création de l'application et de la fenêtre."""
from __future__ import annotations

import os
import sys
from typing import Any, Callable

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal
from PySide6.QtWidgets import QApplication, QMainWindow

from vrestore.diagnosis import Diagnosis, diagnose
from vrestore.metrics import measure_quality
from vrestore.paths import resource_path
from vrestore.probe import analyze_properties
from vrestore.restore import restore

APP_TITRE = "Restauration Vidéo"  # nom de travail (provisoire)


class MoteurNoyau:
    """Adapte le noyau `vrestore` à l'interface Moteur du présentateur."""

    def analyser(self, path: str) -> Diagnosis:
        props = analyze_properties(path)
        metrics = measure_quality(path, props.has_audio)
        return diagnose(props, metrics)

    def restaurer(
        self, path: str, selection: list[tuple[str, str]], fmt_id: str,
        progress_cb: Callable[[float], None],
    ) -> str:
        return restore(path, selection, fmt_id, progress_cb=progress_cb)


class _Signaux(QObject):
    done = Signal(object)
    fail = Signal(object)


class _Job(QRunnable):
    def __init__(self, travail: Callable[[], Any], signaux: _Signaux) -> None:
        super().__init__()
        self._travail = travail
        self._signaux = signaux

    def run(self) -> None:
        try:
            resultat = self._travail()
        except Exception as exc:  # noqa: BLE001 - relayé au thread principal
            self._signaux.fail.emit(exc)
        else:
            self._signaux.done.emit(resultat)


_refs: list[_Signaux] = []


def executeur_qt(
    travail: Callable[[], Any], succes: Callable[[Any], None],
    echec: Callable[[Exception], None],
) -> None:
    """Exécute `travail` dans le pool de threads ; route le résultat (ou
    l'exception, type préservé) vers le thread principal via des signaux."""
    signaux = _Signaux()
    signaux.done.connect(succes)
    signaux.fail.connect(echec)
    _refs.append(signaux)

    def _nettoyer(*_: Any) -> None:
        if signaux in _refs:
            _refs.remove(signaux)

    signaux.done.connect(_nettoyer)
    signaux.fail.connect(_nettoyer)
    QThreadPool.globalInstance().start(_Job(travail, signaux))


def creer_application(argv: list[str] | None = None) -> QApplication:
    """Renvoie l'unique QApplication (la crée si besoin)."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(argv if argv is not None else sys.argv)
        app.setApplicationName(APP_TITRE)
    return app


def appliquer_style(app: QApplication) -> None:
    """Charge la feuille de style embarquée (thème clair moderne).

    Si la feuille est introuvable (erreur d'empaquetage), l'application
    continue sans style plutôt que de planter.
    """
    chemin = resource_path("vrestore_gui", "style.qss")
    if not os.path.isfile(chemin):
        return
    with open(chemin, encoding="utf-8") as fichier:
        app.setStyleSheet(fichier.read())


def creer_fenetre() -> QMainWindow:
    """Crée la fenêtre principale (vide à ce stade)."""
    fenetre = QMainWindow()
    fenetre.setWindowTitle(APP_TITRE)
    fenetre.resize(900, 640)
    return fenetre


def main() -> int:
    from .main_window import MainWindow
    from .presenter import Presenter

    app = creer_application()
    appliquer_style(app)
    presenter = Presenter(moteur=MoteurNoyau(), executeur=executeur_qt)
    fenetre = MainWindow(presenter)
    fenetre.show()
    return app.exec()
