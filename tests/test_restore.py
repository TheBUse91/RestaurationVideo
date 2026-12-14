import os

import pytest

from vrestore.restore import (
    build_restore_command,
    restore,
    safe_output_path,
)


def test_commande_contient_filtres_et_encodage():
    cmd = build_restore_command("in.mp4", "out.mp4", [("nettete", "leger")], "mp4_h264")
    assert "-vf" in cmd
    assert "unsharp=5:5:0.4:5:5:0.0" in cmd
    assert "libx264" in cmd
    assert cmd[-1] == "out.mp4"


def test_chemin_avec_accents_non_altere():  # Review Focus #2
    chemin = "C:/Vidéos de famille/Noël.mp4"
    cmd = build_restore_command(chemin, "out.mp4", [], "mp4_h264")
    assert chemin in cmd  # passé comme argument, jamais concaténé dans un shell


def test_safe_output_path_evite_ecrasement(tmp_path):  # Review Focus #4
    (tmp_path / "film (restauré).mp4").write_text("x")
    p = safe_output_path(str(tmp_path), "film", "mp4")
    assert p.endswith("film (restauré 2).mp4")


def test_format_inconnu_leve_erreur():
    with pytest.raises(ValueError):
        build_restore_command("in.mp4", "out.mp4", [], "format_bidon")


@pytest.mark.integration
def test_restauration_bout_en_bout(tmp_path):
    from vrestore.ffmpeg import (
        FFmpegIntrouvableError,
        resolve_binary,
        run_ffmpeg,
    )
    from vrestore.probe import analyze_properties

    try:
        resolve_binary("ffmpeg")
        resolve_binary("ffprobe")
    except FFmpegIntrouvableError:
        pytest.skip("FFmpeg absent : test d'intégration ignoré")

    src = tmp_path / "source.mp4"
    run_ffmpeg([
        "-f", "lavfi", "-i", "testsrc=size=320x240:rate=25:duration=2",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
        "-shortest", str(src),
    ])
    assert src.is_file()

    out = restore(
        str(src),
        [("debruitage_video", "leger"), ("son_volume", "moyen")],
        "mp4_h264",
    )
    assert os.path.isfile(out)
    props = analyze_properties(out)
    assert props.duration_s > 1.0 and props.has_audio
