from vrestore.diagnosis import diagnose
from vrestore.metrics import QualityMetrics
from vrestore.probe import VideoProperties
from vrestore_gui.viewmodels import (
    AnalyseView,
    OperationChoix,
    analyse_view,
    operations_pour_ui,
    proprietes_lisibles,
    selection_depuis_ui,
)


def mk_props(has_audio: bool = True) -> VideoProperties:
    return VideoProperties(
        duration_s=10.0, width=640, height=480, fps=25.0, video_codec="h264",
        container="mp4", size_bytes=1_000_000, bitrate_kbps=1000,
        has_audio=has_audio, audio_codec="aac" if has_audio else None,
    )


def mk_metrics(brightness=0.5) -> QualityMetrics:
    return QualityMetrics(
        brightness_0_1=brightness, noise_estimate=2.0, is_interlaced=False,
        audio_rms_db=-16.0, audio_noise_floor_db=-65.0,
    )


def test_proprietes_lisibles_formate_la_duree_et_le_son():
    rows = dict(proprietes_lisibles(mk_props(has_audio=False)))
    assert rows["Son"] == "non"
    assert "640" in rows["Taille d'image"]
    assert "10 s" in rows["Durée"]


def test_operations_pour_ui_precoche_les_suggestions_et_exclut_le_son_si_muet():
    diag = diagnose(mk_props(has_audio=False), mk_metrics(brightness=0.18))
    ops = operations_pour_ui(diag)
    expo = next(o for o in ops if o.id == "exposition")
    assert expo.propose is True
    assert all(o.kind != "audio" for o in ops)  # pas d'op son si pas de son


def test_selection_depuis_ui_mappe_id_et_intensite():
    choix = [OperationChoix("nettete", "", "", "video", True, "moyen")]
    assert selection_depuis_ui(choix) == [("nettete", "moyen")]


def test_selection_vide_est_autorisee():  # Review Focus #2
    assert selection_depuis_ui([]) == []


def test_aucun_defaut_permet_quand_meme_l_export():  # Review Focus #4
    view = analyse_view(diagnose(mk_props(), mk_metrics()))
    assert isinstance(view, AnalyseView)
    assert all(o.propose is False for o in view.operations)
    assert len(view.formats) >= 1


def test_textes_accentues_preserves():  # Review Focus #5
    view = analyse_view(diagnose(mk_props(), mk_metrics(brightness=0.18)))
    assert "é" in view.resume_fr or "è" in view.resume_fr
