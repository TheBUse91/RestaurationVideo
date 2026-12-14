from vrestore.diagnosis import diagnose
from vrestore.metrics import QualityMetrics
from vrestore.probe import FichierVideoInvalideError, VideoProperties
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
    def __init__(self, diag=None, erreur=None, sortie="/sortie (restauré).mp4"):
        self._diag = diag
        self._erreur = erreur
        self._sortie = sortie
        self.appels_restaurer = 0

    def analyser(self, path):
        if self._erreur:
            raise self._erreur
        return self._diag

    def restaurer(self, path, selection, fmt_id, progress_cb):
        self.appels_restaurer += 1
        if self._erreur:
            raise self._erreur
        progress_cb(1.0)
        return self._sortie


def test_ouvrir_un_fichier_valide_passe_en_resultats():
    p = Presenter(moteur=FauxMoteur(diag=mk_diag()), executeur=synchrone)
    vues = []
    p.on_resultats = vues.append
    p.ouvrir("video.mp4")
    assert p.etat == "resultats"
    assert len(vues) == 1 and vues[0].operations


def test_erreur_d_analyse_passe_en_erreur_avec_message_fr():  # Review Focus #1,#3
    moteur = FauxMoteur(erreur=FichierVideoInvalideError("Impossible de lire cette vidéo"))
    p = Presenter(moteur=moteur, executeur=synchrone)
    msgs = []
    p.on_erreur = msgs.append
    p.ouvrir("photo.jpg")
    assert p.etat == "erreur" and "lire" in msgs[0].lower()


def test_apres_erreur_on_peut_rouvrir_un_fichier():  # Review Focus #3 (UI non bloquée)
    p = Presenter(moteur=FauxMoteur(erreur=RuntimeError("boum")), executeur=synchrone)
    p.ouvrir("casse.mp4")
    assert p.etat == "erreur"
    p.moteur = FauxMoteur(diag=mk_diag())
    p.ouvrir("ok.mp4")
    assert p.etat == "resultats"


def test_exporter_appelle_le_moteur_et_termine():
    moteur = FauxMoteur(diag=mk_diag())
    p = Presenter(moteur=moteur, executeur=synchrone)
    p.ouvrir("video.mp4")
    termines = []
    p.on_termine = termines.append
    p.exporter([("nettete", "leger")], "mp4_h264", None)
    assert p.etat == "termine"
    assert moteur.appels_restaurer == 1
    assert termines == ["/sortie (restauré).mp4"]
