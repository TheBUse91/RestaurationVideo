"""Analyse des propriétés d'une vidéo via ffprobe."""
from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass

from .ffmpeg import resolve_binary


class FichierVideoInvalideError(RuntimeError):
    """Levée quand le fichier ne peut pas être lu comme une vidéo."""


@dataclass
class VideoProperties:
    duration_s: float
    width: int
    height: int
    fps: float
    video_codec: str
    container: str
    size_bytes: int
    bitrate_kbps: int | None
    has_audio: bool
    audio_codec: str | None


def _fps_from_rate(rate: str | None) -> float:
    """Convertit 'num/den' (ex. '30000/1001') en images/seconde."""
    if not rate:
        return 0.0
    try:
        num, _, den = rate.partition("/")
        den_val = float(den) if den else 1.0
        return float(num) / den_val if den_val else 0.0
    except (ValueError, ZeroDivisionError):
        return 0.0


def parse_ffprobe_json(data: dict, size_bytes: int) -> VideoProperties:
    """Construit VideoProperties depuis la sortie JSON de ffprobe."""
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt = data.get("format", {})

    bitrate = fmt.get("bit_rate")
    bitrate_kbps = int(int(bitrate) / 1000) if bitrate else None

    return VideoProperties(
        duration_s=float(fmt.get("duration", 0.0) or 0.0),
        width=int(video.get("width", 0) or 0),
        height=int(video.get("height", 0) or 0),
        fps=_fps_from_rate(video.get("r_frame_rate") or video.get("avg_frame_rate")),
        video_codec=video.get("codec_name", "inconnu"),
        container=(fmt.get("format_name", "") or "").split(",")[0],
        size_bytes=size_bytes,
        bitrate_kbps=bitrate_kbps,
        has_audio=audio is not None,
        audio_codec=audio.get("codec_name") if audio else None,
    )


def _run_ffprobe(path: str) -> tuple[int, str]:
    """Lance ffprobe en JSON. Renvoie (code de retour, sortie standard)."""
    cmd = [
        resolve_binary("ffprobe"),
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        path,
    ]
    proc = subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    return proc.returncode, proc.stdout


def analyze_properties(path: str) -> VideoProperties:
    """Analyse un fichier vidéo. Lève FichierVideoInvalideError si illisible."""
    returncode, output = _run_ffprobe(path)
    if returncode != 0 or not output.strip():
        raise FichierVideoInvalideError(
            "Impossible de lire cette vidéo : le fichier est peut-être endommagé "
            "ou son format n'est pas pris en charge."
        )
    try:
        data = json.loads(output)
    except json.JSONDecodeError as exc:
        raise FichierVideoInvalideError(
            "Impossible de lire cette vidéo : réponse d'analyse inattendue."
        ) from exc
    size_bytes = os.path.getsize(path) if os.path.isfile(path) else 0
    return parse_ffprobe_json(data, size_bytes)
