import os

import pytest

from vrestore import cli
from vrestore.metrics import QualityMetrics
from vrestore.probe import VideoProperties


def _props(has_audio: bool = True) -> VideoProperties:
    return VideoProperties(
        duration_s=10.0, width=640, height=480, fps=25.0, video_codec="h264",
        container="mp4", size_bytes=1_000_000, bitrate_kbps=1000,
        has_audio=has_audio, audio_codec="aac" if has_audio else None,
    )


def _metrics() -> QualityMetrics:
    return QualityMetrics(
        brightness_0_1=0.18, noise_estimate=15.0, is_interlaced=False,
        audio_rms_db=-16.0, audio_noise_floor_db=-65.0,
    )


def test_analyser_affiche_le_resume(monkeypatch, capsys):
    monkeypatch.setattr(cli, "analyze_properties", lambda p: _props())
    monkeypatch.setattr(cli, "measure_quality", lambda p, has_audio: _metrics())
    code = cli.main(["analyser", "video.mp4"])
    out = capsys.readouterr().out
    assert code == 0
    assert "640x480" in out
    assert "sombre" in out.lower()  # diagnostic réel (exposition)


def test_restaurer_operation_inconnue_retourne_erreur(monkeypatch, capsys):
    def ne_doit_pas_etre_appele(*a, **k):
        raise AssertionError("restore ne doit pas être appelé")

    monkeypatch.setattr(cli, "restore", ne_doit_pas_etre_appele)
    code = cli.main(
        ["restaurer", "video.mp4", "--operations", "inexistant:leger",
         "--format", "mp4_h264"]
    )
    captured = capsys.readouterr()
    assert code != 0
    assert "erreur" in (captured.out + captured.err).lower()


def test_aide_sans_arguments(capsys):
    code = cli.main([])
    out = capsys.readouterr().out
    assert "analyser" in out and "restaurer" in out


@pytest.mark.integration
def test_cli_restaurer_bout_en_bout(tmp_path):
    from vrestore.ffmpeg import FFmpegIntrouvableError, resolve_binary, run_ffmpeg

    try:
        resolve_binary("ffmpeg")
        resolve_binary("ffprobe")
    except FFmpegIntrouvableError:
        pytest.skip("FFmpeg absent : test d'intégration ignoré")

    src = tmp_path / "clip.mp4"
    run_ffmpeg([
        "-f", "lavfi", "-i", "testsrc=size=320x240:rate=25:duration=2",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
        "-shortest", str(src),
    ])
    code = cli.main([
        "restaurer", str(src), "--operations", "debruitage_video:leger",
        "--format", "mp4_h264", "--sortie", str(tmp_path),
    ])
    assert code == 0
    produits = [f for f in os.listdir(tmp_path) if "restauré" in f]
    assert produits
