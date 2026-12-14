"""Couche d'exécution FFmpeg isolée : localisation des binaires et suivi de progression.

Seul module du noyau qui lance réellement un processus externe. Le reste du
noyau construit des commandes (fonctions pures) et s'appuie sur ce module pour
les exécuter.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import threading
from dataclasses import dataclass
from typing import Callable, IO


class FFmpegIntrouvableError(RuntimeError):
    """Levée quand le binaire ffmpeg/ffprobe est introuvable."""


@dataclass
class CompletedRun:
    returncode: int
    stderr: str


_EXE = ".exe" if os.name == "nt" else ""


def resolve_binary(name: str) -> str:
    """Localise 'ffmpeg' ou 'ffprobe'.

    Ordre : variable d'environnement VRESTORE_FFMPEG (dossier) → binaire
    embarqué (resources/ffmpeg/) → PATH. Lève FFmpegIntrouvableError sinon.
    """
    filename = name + _EXE

    env_dir = os.environ.get("VRESTORE_FFMPEG")
    if env_dir:
        candidate = os.path.join(env_dir, filename)
        if os.path.isfile(candidate):
            return candidate

    bundled = os.path.normpath(
        os.path.join(os.path.dirname(__file__), "..", "resources", "ffmpeg", filename)
    )
    if os.path.isfile(bundled):
        return bundled

    found = shutil.which(name)
    if found:
        return found

    raise FFmpegIntrouvableError(
        "FFmpeg est introuvable. Installez FFmpeg ou laissez l'application le "
        "télécharger, puis réessayez."
    )


def parse_progress_line(line: str) -> float | None:
    """Extrait les secondes depuis une ligne 'out_time_us=...'. Sinon None."""
    line = line.strip()
    prefix = "out_time_us="
    if not line.startswith(prefix):
        return None
    try:
        return int(line[len(prefix):]) / 1_000_000
    except ValueError:
        return None


def _read_progress(
    stream: IO[str],
    total_duration_s: float | None,
    progress_cb: Callable[[float], None] | None,
) -> None:
    """Lit le flux '-progress' et signale une fraction [0,1] via progress_cb.

    Si aucune durée totale n'est connue ou aucun callback fourni, le flux est
    simplement vidé.
    """
    if progress_cb is None or not total_duration_s:
        for _ in stream:
            pass
        return
    for line in stream:
        sec = parse_progress_line(line)
        if sec is None:
            continue
        fraction = sec / total_duration_s
        progress_cb(min(max(fraction, 0.0), 1.0))


def run_ffmpeg(
    args: list[str],
    total_duration_s: float | None = None,
    progress_cb: Callable[[float], None] | None = None,
    cwd: str | None = None,
) -> CompletedRun:
    """Lance ffmpeg avec 'args' (arguments placés après le binaire) et suivi de
    progression. stderr est drainé en parallèle pour éviter tout blocage.

    'cwd' fixe le dossier de travail (utile pour la stabilisation en 2 passes,
    qui échange un fichier transforms.trf par chemin relatif).
    """
    binary = resolve_binary("ffmpeg")
    # -progress / -nostats sont des options globales : placées avant les
    # arguments, elles s'appliquent quel que soit l'ordre des entrées/sorties.
    cmd = [
        binary, "-hide_banner", "-loglevel", "error", "-nostdin", "-nostats",
        "-progress", "pipe:1", "-y", *args,
    ]
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=cwd,
    )
    assert proc.stdout is not None and proc.stderr is not None

    err_chunks: list[str] = []

    def _drain_err(s: IO[str]) -> None:
        err_chunks.append(s.read())

    err_thread = threading.Thread(target=_drain_err, args=(proc.stderr,))
    err_thread.start()
    _read_progress(proc.stdout, total_duration_s, progress_cb)
    err_thread.join()
    proc.wait()
    return CompletedRun(returncode=proc.returncode, stderr="".join(err_chunks))
