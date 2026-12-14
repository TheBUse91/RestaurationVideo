import json
from pathlib import Path

import pytest

from vrestore.probe import (
    FichierVideoInvalideError,
    VideoProperties,
    analyze_properties,
    parse_ffprobe_json,
)

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_parse_video_avec_audio():
    p = parse_ffprobe_json(_load("ffprobe_avec_audio.json"), 10_000_000)
    assert isinstance(p, VideoProperties)
    assert p.width == 640 and p.height == 480
    assert p.video_codec == "h264"
    assert p.has_audio is True and p.audio_codec == "aac"
    assert round(p.fps, 2) == 25.0
    assert round(p.duration_s, 1) == 10.0
    assert p.size_bytes == 10_000_000


def test_parse_video_sans_audio_has_audio_false():  # Review Focus #1
    p = parse_ffprobe_json(_load("ffprobe_sans_audio.json"), 5_000_000)
    assert p.has_audio is False and p.audio_codec is None
    assert round(p.fps, 2) == 29.97


def test_analyze_fichier_invalide_message_fr(monkeypatch):  # Review Focus #5
    monkeypatch.setattr(
        "vrestore.probe._run_ffprobe", lambda path: (1, "moov atom not found")
    )
    with pytest.raises(FichierVideoInvalideError) as e:
        analyze_properties("casse.mp4")
    assert "lire" in str(e.value).lower()
