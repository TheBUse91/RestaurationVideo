"""Mesures de qualité image/son via FFmpeg (signalstats, idet, astats).

Décision (voir journal) : FFmpeg ne fournit pas de scalaire fiable de
« netteté » ni de « tremblement » en une seule passe. On mesure donc ce qui
est fiable — luminosité (YAVG), proxy de bruit (YDIF), entrelacement (idet),
niveaux audio (astats) — et les opérations netteté/stabilisation restent
proposées à l'utilisateur sans détection automatique.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass

from .ffmpeg import resolve_binary


@dataclass
class QualityMetrics:
    brightness_0_1: float
    noise_estimate: float
    is_interlaced: bool
    audio_rms_db: float | None
    audio_noise_floor_db: float | None


def parse_signalstats(text: str) -> tuple[float, float]:
    """Moyennes de luminosité (YAVG/255 ∈ [0,1]) et de bruit (YDIF)."""
    yavg = [float(m) for m in re.findall(r"signalstats\.YAVG=([\d.]+)", text)]
    ydif = [float(m) for m in re.findall(r"signalstats\.YDIF=([\d.]+)", text)]
    brightness = (sum(yavg) / len(yavg) / 255.0) if yavg else 0.0
    noise = (sum(ydif) / len(ydif)) if ydif else 0.0
    return brightness, noise


def parse_idet(text: str) -> bool:
    """Vrai si la détection « Multi frame » voit plus d'entrelacé que de progressif."""
    m = re.search(
        r"Multi frame detection:\s*TFF:\s*(\d+)\s*BFF:\s*(\d+)\s*Progressive:\s*(\d+)",
        text,
    )
    if not m:
        return False
    tff, bff, progressive = int(m[1]), int(m[2]), int(m[3])
    return (tff + bff) > progressive


def parse_astats(text: str) -> tuple[float, float | None] | None:
    """Renvoie (RMS level dB, Noise floor dB) ; le bruit de fond est None si
    FFmpeg ne le fournit pas (pour ne pas signaler un souffle à tort)."""
    rms = re.search(r"RMS level dB:\s*(-?[\d.]+)", text)
    if not rms:
        return None
    noise = re.search(r"Noise floor dB:\s*(-?[\d.]+)", text)
    noise_val = float(noise[1]) if noise else None
    return float(rms[1]), noise_val


def _run_analysis(path: str, has_audio: bool) -> tuple[str, str]:
    """Une passe FFmpeg d'analyse. Renvoie (stdout signalstats, stderr idet/astats).

    On n'utilise pas run_ffmpeg ici : les résumés idet/astats sont émis au
    niveau de log « info », que run_ffmpeg masque.
    """
    cmd = [
        resolve_binary("ffmpeg"),
        "-hide_banner", "-nostdin",
        "-i", path,
        "-vf", "signalstats,metadata=print,idet",
    ]
    if has_audio:
        cmd += ["-af", "astats=metadata=0"]
    cmd += ["-f", "null", "-"]
    proc = subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    return proc.stdout, proc.stderr


def measure_quality(path: str, has_audio: bool) -> QualityMetrics:
    """Mesure la qualité d'une vidéo. Les champs audio restent None sans piste son."""
    stdout, stderr = _run_analysis(path, has_audio)
    # Selon les versions de FFmpeg, les métadonnées signalstats sortent sur
    # stdout ou sur stderr : on lit les deux pour être robuste.
    brightness, noise = parse_signalstats(stdout + "\n" + stderr)
    is_interlaced = parse_idet(stderr)

    audio_rms_db: float | None = None
    audio_noise_floor_db: float | None = None
    if has_audio:
        astats = parse_astats(stderr)
        if astats is not None:
            audio_rms_db, audio_noise_floor_db = astats

    return QualityMetrics(
        brightness_0_1=brightness,
        noise_estimate=noise,
        is_interlaced=is_interlaced,
        audio_rms_db=audio_rms_db,
        audio_noise_floor_db=audio_noise_floor_db,
    )
