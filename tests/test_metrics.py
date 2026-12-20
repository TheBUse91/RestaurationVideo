import pytest

from vrestore.metrics import (
    QualityMetrics,
    measure_quality,
    parse_astats,
    parse_idet,
    parse_motion,
    parse_signalstats,
)

SIGNALSTATS = """\
frame:0    pts:0       pts_time:0
lavfi.signalstats.YAVG=51.000000
lavfi.signalstats.YDIF=2.000000
frame:1    pts:1       pts_time:0.04
lavfi.signalstats.YAVG=102.000000
lavfi.signalstats.YDIF=4.000000
"""

IDET_INTERLACED = (
    "[Parsed_idet_0 @ 0x0] Multi frame detection: "
    "TFF:    90 BFF:     5 Progressive:     5 Undetermined:     0\n"
)
IDET_PROGRESSIVE = (
    "[Parsed_idet_0 @ 0x0] Multi frame detection: "
    "TFF:     1 BFF:     0 Progressive:    99 Undetermined:     0\n"
)
ASTATS = (
    "[Parsed_astats_0 @ 0x0] Overall\n"
    "[Parsed_astats_0 @ 0x0] RMS level dB: -20.500000\n"
    "[Parsed_astats_0 @ 0x0] Noise floor dB: -60.200000\n"
)


def test_parse_signalstats_moyennes():
    brightness, noise = parse_signalstats(SIGNALSTATS)
    assert round(brightness, 3) == 0.3  # (51+102)/2 /255
    assert noise == 3.0  # (2+4)/2


def test_parse_motion_moyenne():
    assert parse_motion(SIGNALSTATS) == 76.5  # (51+102)/2


def test_parse_motion_sans_donnees_renvoie_zero():
    assert parse_motion("aucune stat") == 0.0


def test_parse_idet_detecte_entrelacement():
    assert parse_idet(IDET_INTERLACED) is True
    assert parse_idet(IDET_PROGRESSIVE) is False


def test_parse_astats_niveaux():
    assert parse_astats(ASTATS) == (-20.5, -60.2)
    assert parse_astats("pas de stats") is None


def test_parse_astats_sans_noise_floor_renvoie_none():
    txt = (
        "[Parsed_astats_0 @ 0x0] Overall\n"
        "[Parsed_astats_0 @ 0x0] RMS level dB: -18.000000\n"
    )
    assert parse_astats(txt) == (-18.0, None)


def test_measure_quality_lit_signalstats_meme_sur_stderr(monkeypatch):
    # Selon les versions de FFmpeg, metadata=print écrit sur stderr.
    monkeypatch.setattr(
        "vrestore.metrics._run_analysis",
        lambda path, has_audio: ("", SIGNALSTATS + IDET_PROGRESSIVE),
    )
    monkeypatch.setattr("vrestore.metrics._run_motion", lambda path: "")
    m = measure_quality("video.mp4", has_audio=False)
    assert round(m.brightness_0_1, 3) == 0.3
    assert m.is_interlaced is False


def test_measure_quality_sans_audio_audio_none(monkeypatch):  # Review Focus #1
    monkeypatch.setattr(
        "vrestore.metrics._run_analysis",
        lambda path, has_audio: (SIGNALSTATS, IDET_INTERLACED),
    )
    monkeypatch.setattr("vrestore.metrics._run_motion", lambda path: "")
    m = measure_quality("muet.avi", has_audio=False)
    assert isinstance(m, QualityMetrics)
    assert 0.0 <= m.brightness_0_1 <= 1.0
    assert m.is_interlaced is True
    assert m.audio_rms_db is None and m.audio_noise_floor_db is None
