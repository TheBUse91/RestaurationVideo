"""Formats d'export, chacun accompagné d'une explication simple pour l'utilisateur."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ExportFormat:
    id: str
    label_fr: str
    explication_fr: str
    extension: str
    encode_args: list[str]


FORMATS: dict[str, ExportFormat] = {
    "mp4_h264": ExportFormat(
        "mp4_h264", "MP4 (compatible partout)",
        "Le choix sûr : se lit sur presque tous les appareils et sites.",
        "mp4",
        ["-c:v", "libx264", "-crf", "20", "-preset", "medium",
         "-c:a", "aac", "-b:a", "192k"],
    ),
    "mp4_hevc": ExportFormat(
        "mp4_hevc", "MP4 HEVC (fichier plus léger)",
        "Même qualité dans un fichier plus petit ; idéal pour les appareils "
        "récents, un peu moins universel.",
        "mp4",
        ["-c:v", "libx265", "-crf", "24", "-preset", "medium",
         "-c:a", "aac", "-b:a", "160k"],
    ),
    "webm_vp9": ExportFormat(
        "webm_vp9", "WebM (format libre, pour le web)",
        "Format ouvert, bien adapté à une mise en ligne.",
        "webm",
        ["-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0",
         "-c:a", "libopus", "-b:a", "128k"],
    ),
    "mkv": ExportFormat(
        "mkv", "MKV (conteneur robuste)",
        "Solide et polyvalent ; garde plusieurs pistes (son, sous-titres).",
        "mkv",
        ["-c:v", "libx264", "-crf", "20", "-preset", "medium",
         "-c:a", "aac", "-b:a", "192k"],
    ),
    "qualite_max": ExportFormat(
        "qualite_max", "Qualité maximale (fichier plus lourd)",
        "Qualité maximale, quasiment sans perte : à privilégier pour conserver "
        "l'original ; le fichier est plus lourd.",
        "mp4",
        ["-c:v", "libx264", "-crf", "16", "-preset", "slow",
         "-c:a", "aac", "-b:a", "256k"],
    ),
    "audio_mp3": ExportFormat(
        "audio_mp3", "Son seul (MP3)",
        "Extrait uniquement la bande-son au format MP3.",
        "mp3",
        ["-vn", "-c:a", "libmp3lame", "-q:a", "2"],
    ),
}


def format_default() -> str:
    """Identifiant du format proposé par défaut."""
    return "mp4_h264"
