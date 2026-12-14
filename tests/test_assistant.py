import pytest

from vrestore.assistant import (
    OnlineKeylessAssistant,
    PrewrittenAssistant,
    get_assistant,
    resumer_pour_ia,
)
from vrestore.diagnosis import diagnose
from vrestore.metrics import QualityMetrics
from vrestore.probe import VideoProperties


def _diag():
    props = VideoProperties(
        duration_s=10.0, width=640, height=480, fps=25.0, video_codec="h264",
        container="mp4", size_bytes=1000, bitrate_kbps=1000, has_audio=True,
        audio_codec="aac",
    )
    metrics = QualityMetrics(
        brightness_0_1=0.18, noise_estimate=15.0, is_interlaced=False,
        audio_rms_db=-16.0, audio_noise_floor_db=-65.0,
    )
    return diagnose(props, metrics)


def test_prewritten_toujours_disponible_et_mentionne_les_defauts():
    a = PrewrittenAssistant()
    assert a.disponible() is True
    txt = a.expliquer(_diag())
    assert "sombre" in txt.lower() and "bruit" in txt.lower()


def test_online_replie_sur_prewritten_si_reseau_ko():
    a = OnlineKeylessAssistant("http://exemple.invalide", repli=PrewrittenAssistant())

    def boom(payload):
        raise ConnectionError("pas de réseau")

    a._poster = boom
    res = a.conseiller(_diag(), None)
    assert isinstance(res, str) and res  # repli, pas d'exception


def test_resume_ia_ne_contient_pas_de_chemin():  # confidentialité
    resume = resumer_pour_ia(_diag())
    assert "C:" not in resume and "\\" not in resume


def test_get_assistant_modes():
    assert get_assistant("aucun").disponible() is True
    assert get_assistant("en_ligne", endpoint="http://x").disponible() is True
    assert get_assistant("local", model_path=None).disponible() is False
    with pytest.raises(ValueError):
        get_assistant("inconnu")
