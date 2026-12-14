from vrestore.diagnosis import diagnose
from vrestore.metrics import QualityMetrics
from vrestore.probe import FichierVideoInvalideError, VideoProperties
from vrestore_gui.main_window import MainWindow
from vrestore_gui.presenter import Presenter, synchrone


def mk_props(has_audio: bool = True) -> VideoProperties:
    return VideoProperties(
        duration_s=10.0, width=640, height=480, fps=25.0, video_codec="h264",
        container="mp4", size_bytes=1_000_000, bitrate_kbps=1000,
        has_audio=has_audio, audio_codec="aac" if has_audio else None,
    )


def mk_diag(brightness=0.18):
    return diagnose(mk_props(), QualityMetrics(
        brightness_0_1=brightness, noise_estimate=2.0, is_interlaced=False,
        audio_rms_db=-16.0, audio_noise_floor_db=-65.0,
    ))


class FauxMoteur:
    def __init__(self, diag=None, erreur=None):
        self._diag = diag
        self._erreur = erreur
        self.appels_restaurer = 0

    def analyser(self, path):
        if self._erreur:
            raise self._erreur
        return self._diag

    def restaurer(self, path, selection, fmt_id, progress_cb):
        self.appels_restaurer += 1
        progress_cb(1.0)
        return "/sortie (restauré).mp4"


def test_charger_un_fichier_affiche_les_ameliorations(qtbot):
    w = MainWindow(presenter=Presenter(moteur=FauxMoteur(diag=mk_diag()), executeur=synchrone))
    qtbot.addWidget(w)
    w.show()
    w.charger_fichier("video.mp4")
    assert w.panneau_ameliorations.isVisible()
    assert w.liste_ameliorations.count() >= 1


def test_message_d_erreur_affiche_dans_l_ui(qtbot):  # Review Focus #1,#3
    moteur = FauxMoteur(erreur=FichierVideoInvalideError("Impossible de lire cette vidéo"))
    w = MainWindow(presenter=Presenter(moteur=moteur, executeur=synchrone))
    qtbot.addWidget(w)
    w.show()
    w.charger_fichier("photo.jpg")
    assert w.label_erreur.isVisible()
    assert "lire" in w.label_erreur.text().lower()


def test_un_chargement_en_erreur_cache_les_anciens_resultats(qtbot):
    presenter = Presenter(moteur=FauxMoteur(diag=mk_diag()), executeur=synchrone)
    w = MainWindow(presenter=presenter)
    qtbot.addWidget(w)
    w.show()
    w.charger_fichier("bon.mp4")
    assert w.panneau_ameliorations.isVisible()

    presenter.moteur = FauxMoteur(
        erreur=FichierVideoInvalideError("Impossible de lire cette vidéo")
    )
    w.charger_fichier("mauvais.txt")
    assert not w.panneau_ameliorations.isVisible()
    assert not w.panneau_export.isVisible()
    assert w.label_erreur.isVisible()


def test_export_sans_amelioration_est_autorise(qtbot):  # Review Focus #2
    moteur = FauxMoteur(diag=mk_diag(brightness=0.5))  # aucune suggestion
    w = MainWindow(presenter=Presenter(moteur=moteur, executeur=synchrone))
    qtbot.addWidget(w)
    w.show()
    w.charger_fichier("video.mp4")
    w.bouton_exporter.click()
    assert moteur.appels_restaurer == 1
