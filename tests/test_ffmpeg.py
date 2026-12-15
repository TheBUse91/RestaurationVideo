import io
import os

import pytest

from vrestore.ffmpeg import (
    FFmpegIntrouvableError,
    _read_progress,
    parse_progress_line,
    resolve_binary,
)


def test_parse_progress_line_extrait_les_secondes():
    assert parse_progress_line("out_time_us=1500000") == 1.5
    assert parse_progress_line("frame=12") is None


def test_resolve_binary_absent_leve_erreur_fr(monkeypatch):
    monkeypatch.setenv("VRESTORE_FFMPEG", r"C:\inexistant")
    # Neutralise aussi le binaire embarqué (présent après fetch-ffmpeg) et le PATH.
    monkeypatch.setattr("vrestore.ffmpeg.resource_path", lambda *p: r"C:\inexistant\x.exe")
    monkeypatch.setattr("shutil.which", lambda n: None)
    with pytest.raises(FFmpegIntrouvableError) as e:
        resolve_binary("ffmpeg")
    assert "FFmpeg" in str(e.value) and "introuv" in str(e.value).lower()


def test_resolve_binary_depuis_env_var(monkeypatch, tmp_path):
    exe = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
    (tmp_path / exe).write_text("x")
    monkeypatch.setenv("VRESTORE_FFMPEG", str(tmp_path))
    assert resolve_binary("ffmpeg") == str(tmp_path / exe)


def test_lecture_progression_appelle_le_callback():
    vals = []
    stream = io.StringIO(
        "frame=1\nout_time_us=500000\nout_time_us=1000000\nprogress=end\n"
    )
    _read_progress(stream, total_duration_s=2.0, progress_cb=vals.append)
    assert vals == [0.25, 0.5]
