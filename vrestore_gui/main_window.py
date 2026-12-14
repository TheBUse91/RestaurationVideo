"""Fenêtre principale : parcours guidé 1 · 2 · 3 (ouvrir → analyser → exporter).

Widgets fins câblés au présentateur. Choix de conception pour les débutants :
une intensité globale (Léger / Moyen) plutôt qu'un réglage par opération.
"""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
    QLabel, QListWidget, QListWidgetItem, QMainWindow, QProgressBar,
    QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from vrestore.formats import format_default
from vrestore.preview import extraire_apercu

from .presenter import Presenter
from .viewmodels import AnalyseView
from .worker import lancer_en_arriere_plan

_ROLE_ID = Qt.ItemDataRole.UserRole


class MainWindow(QMainWindow):
    _sig_progress = Signal(float)

    def __init__(
        self, presenter: Presenter,
        fonction_apercu: Callable[..., tuple[str, str]] = extraire_apercu,
    ) -> None:
        super().__init__()
        self.presenter = presenter
        self.fonction_apercu = fonction_apercu
        self._chemin: str | None = None
        self._thread_apercu = None

        self.setWindowTitle("Restauration Vidéo")
        self.resize(900, 680)
        self.setAcceptDrops(True)
        self._construire_ui()

        self._sig_progress.connect(self._maj_progress)
        presenter.on_resultats = self._afficher_resultats
        presenter.on_erreur = self._afficher_erreur
        presenter.on_progress = self._sig_progress.emit
        presenter.on_termine = self._afficher_termine

    # ------------------------------------------------------------------ UI
    def _construire_ui(self) -> None:
        racine = QWidget()
        vbox = QVBoxLayout(racine)
        vbox.setContentsMargins(24, 20, 24, 24)
        vbox.setSpacing(14)

        titre = QLabel("Restauration Vidéo")
        titre.setObjectName("titre")
        etapes = QLabel("1 · Ouvrir      2 · Améliorer      3 · Enregistrer")
        etapes.setObjectName("etapes")
        vbox.addWidget(titre)
        vbox.addWidget(etapes)

        self.bouton_ouvrir = QPushButton("Ouvrir une vidéo…")
        self.bouton_ouvrir.setObjectName("principal")
        self.bouton_ouvrir.clicked.connect(self._demander_fichier)
        vbox.addWidget(self.bouton_ouvrir)

        indice = QLabel("ou glissez-déposez une vidéo dans cette fenêtre")
        indice.setObjectName("indice")
        vbox.addWidget(indice)

        self.label_erreur = QLabel()
        self.label_erreur.setObjectName("erreur")
        self.label_erreur.setWordWrap(True)
        self.label_erreur.hide()
        vbox.addWidget(self.label_erreur)

        vbox.addWidget(self._construire_panneau_analyse())
        vbox.addWidget(self._construire_panneau_ameliorations())
        vbox.addWidget(self._construire_panneau_export())
        vbox.addStretch(1)

        zone = QScrollArea()
        zone.setWidgetResizable(True)
        zone.setWidget(racine)
        self.setCentralWidget(zone)

    def _construire_panneau_analyse(self) -> QGroupBox:
        self.panneau_analyse = QGroupBox("1 · Ce que contient la vidéo")
        lay = QVBoxLayout(self.panneau_analyse)
        self.form_proprietes = QFormLayout()
        lay.addLayout(self.form_proprietes)
        self.label_resume = QLabel()
        self.label_resume.setWordWrap(True)
        lay.addWidget(self.label_resume)
        self.panneau_analyse.hide()
        return self.panneau_analyse

    def _construire_panneau_ameliorations(self) -> QGroupBox:
        self.panneau_ameliorations = QGroupBox("2 · Améliorations proposées")
        lay = QVBoxLayout(self.panneau_ameliorations)
        aide = QLabel("Cochez ce que vous voulez améliorer. Les cases cochées "
                      "sont nos suggestions.")
        aide.setWordWrap(True)
        lay.addWidget(aide)

        self.liste_ameliorations = QListWidget()
        lay.addWidget(self.liste_ameliorations)

        ligne = QHBoxLayout()
        ligne.addWidget(QLabel("Intensité :"))
        self.combo_intensite = QComboBox()
        self.combo_intensite.addItem("Léger (recommandé)", "leger")
        self.combo_intensite.addItem("Moyen", "moyen")
        ligne.addWidget(self.combo_intensite)
        ligne.addStretch(1)
        self.bouton_apercu = QPushButton("Aperçu avant / après")
        self.bouton_apercu.clicked.connect(self._lancer_apercu)
        ligne.addWidget(self.bouton_apercu)
        lay.addLayout(ligne)

        self.panneau_ameliorations.hide()
        return self.panneau_ameliorations

    def _construire_panneau_export(self) -> QGroupBox:
        self.panneau_export = QGroupBox("3 · Enregistrer la vidéo améliorée")
        lay = QVBoxLayout(self.panneau_export)

        ligne = QHBoxLayout()
        ligne.addWidget(QLabel("Format :"))
        self.combo_format = QComboBox()
        ligne.addWidget(self.combo_format, 1)
        lay.addLayout(ligne)

        self.bouton_exporter = QPushButton("Enregistrer la vidéo améliorée")
        self.bouton_exporter.setObjectName("principal")
        self.bouton_exporter.clicked.connect(self._lancer_export)
        lay.addWidget(self.bouton_exporter)

        self.barre = QProgressBar()
        self.barre.setRange(0, 100)
        lay.addWidget(self.barre)

        self.label_sortie = QLabel()
        self.label_sortie.setObjectName("succes")
        self.label_sortie.setWordWrap(True)
        self.label_sortie.hide()
        lay.addWidget(self.label_sortie)

        self.panneau_export.hide()
        return self.panneau_export

    # ------------------------------------------------------------- Actions
    def _demander_fichier(self) -> None:
        chemin, _ = QFileDialog.getOpenFileName(
            self, "Choisir une vidéo", "",
            "Vidéos (*.mp4 *.mov *.avi *.mkv *.webm *.m4v *.wmv *.mpg *.mpeg);;"
            "Tous les fichiers (*)",
        )
        if chemin:
            self.charger_fichier(chemin)

    def charger_fichier(self, path: str) -> None:
        self._chemin = path
        self._cacher_erreur()
        self.barre.setValue(0)
        self.label_sortie.hide()
        # Masquer d'anciens résultats : si l'analyse échoue, rien de périmé
        # ne reste affiché (et donc rien à exporter par erreur).
        self.panneau_analyse.hide()
        self.panneau_ameliorations.hide()
        self.panneau_export.hide()
        self.presenter.ouvrir(path)

    def _afficher_resultats(self, view: AnalyseView) -> None:
        self._cacher_erreur()
        while self.form_proprietes.rowCount() > 0:
            self.form_proprietes.removeRow(0)
        for cle, valeur in view.proprietes:
            self.form_proprietes.addRow(QLabel(f"{cle} :"), QLabel(valeur))
        self.label_resume.setText(view.resume_fr)

        self.liste_ameliorations.clear()
        for op in view.operations:
            item = QListWidgetItem(op.label_fr)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked if op.propose else Qt.CheckState.Unchecked
            )
            item.setData(_ROLE_ID, op.id)
            item.setToolTip(op.description_fr)
            self.liste_ameliorations.addItem(item)

        if self.combo_format.count() == 0:
            for fmt in view.formats:
                self.combo_format.addItem(fmt.label_fr, fmt.id)
                i = self.combo_format.count() - 1
                self.combo_format.setItemData(
                    i, fmt.explication_fr, Qt.ItemDataRole.ToolTipRole
                )

        self.panneau_analyse.show()
        self.panneau_ameliorations.show()
        self.panneau_export.show()

    def _afficher_erreur(self, message: str) -> None:
        self.label_erreur.setText("⚠ " + message)
        self.label_erreur.show()

    def _cacher_erreur(self) -> None:
        self.label_erreur.hide()
        self.label_erreur.clear()

    def _maj_progress(self, fraction: float) -> None:
        self.barre.setValue(int(round(fraction * 100)))

    def _afficher_termine(self, chemin: str) -> None:
        self.barre.setValue(100)
        self.label_sortie.setText("✔ Vidéo enregistrée : " + chemin)
        self.label_sortie.show()

    def _selection(self) -> list[tuple[str, str]]:
        intensite = self.combo_intensite.currentData() or "leger"
        choix: list[tuple[str, str]] = []
        for i in range(self.liste_ameliorations.count()):
            item = self.liste_ameliorations.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                choix.append((item.data(_ROLE_ID), intensite))
        return choix

    def _format_choisi(self) -> str:
        return self.combo_format.currentData() or format_default()

    def _lancer_export(self) -> None:
        if not self._chemin:
            return
        self._cacher_erreur()
        self.label_sortie.hide()
        self.barre.setValue(0)
        self.presenter.exporter(self._selection(), self._format_choisi())

    def _lancer_apercu(self) -> None:
        if not self._chemin:
            return
        self._cacher_erreur()
        self.bouton_apercu.setEnabled(False)
        chemin = self._chemin
        selection = self._selection()

        def travail(_cb):
            return self.fonction_apercu(chemin, selection)

        def fini(images):
            self.bouton_apercu.setEnabled(True)
            self._montrer_apercu(images)

        def echec(message):
            self.bouton_apercu.setEnabled(True)
            self._afficher_erreur(message)

        self._thread_apercu = lancer_en_arriere_plan(
            travail, on_fini=fini, on_echec=echec
        )

    def _montrer_apercu(self, images: tuple[str, str]) -> None:
        avant, apres = images
        dlg = QDialog(self)
        dlg.setWindowTitle("Aperçu avant / après")
        lay = QHBoxLayout(dlg)
        for titre_txt, chemin_img in (("Avant", avant), ("Après", apres)):
            col = QVBoxLayout()
            col.addWidget(QLabel(titre_txt))
            vignette = QLabel()
            vignette.setPixmap(
                QPixmap(chemin_img).scaledToWidth(380, Qt.TransformationMode.SmoothTransformation)
            )
            col.addWidget(vignette)
            lay.addLayout(col)
        dlg.exec()

    # ------------------------------------------------------- Glisser-déposer
    def dragEnterEvent(self, event) -> None:  # noqa: N802 (API Qt)
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:  # noqa: N802 (API Qt)
        urls = event.mimeData().urls()
        if urls:
            chemin = urls[0].toLocalFile()
            if chemin:
                self.charger_fichier(chemin)
