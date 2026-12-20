from vrestore.diagnosis import Diagnosis, Finding, diagnose
from vrestore.metrics import QualityMetrics
from vrestore.probe import VideoProperties


def mk_props(has_audio: bool = True) -> VideoProperties:
    return VideoProperties(
        duration_s=10.0, width=640, height=480, fps=25.0,
        video_codec="h264", container="mp4", size_bytes=1_000_000,
        bitrate_kbps=1000, has_audio=has_audio,
        audio_codec="aac" if has_audio else None,
    )


def mk_metrics(
    brightness=0.5, noise=2.0, is_interlaced=False,
    audio_rms_db=-16.0, audio_noise_floor_db=-65.0, motion=0.0,
) -> QualityMetrics:
    return QualityMetrics(
        brightness_0_1=brightness, noise_estimate=noise,
        is_interlaced=is_interlaced, audio_rms_db=audio_rms_db,
        audio_noise_floor_db=audio_noise_floor_db, motion_estimate=motion,
    )


def _ids(d: Diagnosis) -> list[str]:
    return [f.operation_id for f in d.findings]


def test_video_sombre_propose_exposition():
    d = diagnose(mk_props(), mk_metrics(brightness=0.18))
    assert "exposition" in _ids(d)
    assert d.has_improvements is True


def test_video_bruitee_propose_debruitage():
    d = diagnose(mk_props(), mk_metrics(noise=15.0))
    assert "debruitage_video" in _ids(d)


def test_video_entrelacee_propose_desentrelacement():
    d = diagnose(mk_props(), mk_metrics(is_interlaced=True))
    assert "desentrelacement" in _ids(d)


def test_video_tremblante_propose_stabilisation():
    d = diagnose(mk_props(), mk_metrics(motion=12.0))
    assert "stabilisation" in _ids(d)


def test_video_stable_ne_propose_pas_stabilisation():
    d = diagnose(mk_props(), mk_metrics(motion=3.0))
    assert "stabilisation" not in _ids(d)


def test_son_souffle_propose_debruitage_son():
    d = diagnose(mk_props(), mk_metrics(audio_noise_floor_db=-40.0))
    assert "son_debruitage" in _ids(d)


def test_sans_audio_ne_propose_aucune_operation_son():  # Review Focus #1
    d = diagnose(
        mk_props(has_audio=False),
        mk_metrics(audio_rms_db=None, audio_noise_floor_db=None),
    )
    assert all(not oid.startswith("son_") for oid in _ids(d))


def test_video_impeccable_aucune_amelioration():
    d = diagnose(mk_props(), mk_metrics())
    assert d.has_improvements is False
    assert "aucune" in d.resume_fr.lower()
    assert all(isinstance(f, Finding) for f in d.findings)
