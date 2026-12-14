"""Moteur de restauration : assemble et exécute la commande FFmpeg.

Garantit l'anti-objectif « ne jamais écraser l'original » : la sortie est
toujours un nouveau fichier. La stabilisation déclenche une passe de détection
préalable (vidstabdetect) exécutée dans un dossier temporaire.
"""
from __future__ import annotations

import os
import shutil
import tempfile
from typing import Callable

from .ffmpeg import run_ffmpeg
from .formats import FORMATS
from .operations import build_filters, needs_two_pass
from .probe import analyze_properties


class RestaurationEchoueeError(RuntimeError):
    """Levée quand FFmpeg ne produit pas le fichier de sortie attendu."""


def safe_output_path(base_dir: str, stem: str, extension: str) -> str:
    """Chemin de sortie qui n'écrase jamais un fichier existant.

    'mon film' → 'mon film (restauré).mp4', puis ' (restauré 2)', etc.
    """
    candidate = os.path.join(base_dir, f"{stem} (restauré).{extension}")
    if not os.path.exists(candidate):
        return candidate
    i = 2
    while True:
        candidate = os.path.join(base_dir, f"{stem} (restauré {i}).{extension}")
        if not os.path.exists(candidate):
            return candidate
        i += 1


def build_restore_command(
    input_path: str,
    output_path: str,
    selection: list[tuple[str, str]],
    fmt_id: str,
) -> list[str]:
    """Construit les arguments FFmpeg (après le binaire) pour une passe simple."""
    if fmt_id not in FORMATS:
        raise ValueError(f"Format inconnu : {fmt_id!r}")
    fmt = FORMATS[fmt_id]
    video, audio = build_filters(selection)

    cmd = ["-i", input_path]
    if video:
        cmd += ["-vf", ",".join(video)]
    if audio:
        cmd += ["-af", ",".join(audio)]
    cmd += fmt.encode_args
    cmd.append(output_path)
    return cmd


def _dernier_detail(stderr: str) -> str:
    lignes = [l for l in stderr.strip().splitlines() if l.strip()]
    return lignes[-1] if lignes else "aucune sortie générée."


def restore(
    input_path: str,
    selection: list[tuple[str, str]],
    fmt_id: str,
    output_dir: str | None = None,
    progress_cb: Callable[[float], None] | None = None,
) -> str:
    """Restaure 'input_path' et renvoie le chemin du nouveau fichier produit."""
    if fmt_id not in FORMATS:
        raise ValueError(f"Format inconnu : {fmt_id!r}")
    fmt = FORMATS[fmt_id]

    input_path = os.path.abspath(input_path)
    base_dir = output_dir or os.path.dirname(input_path)
    os.makedirs(base_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(input_path))[0]
    output_path = safe_output_path(base_dir, stem, fmt.extension)

    total = analyze_properties(input_path).duration_s or None

    if needs_two_pass(selection):
        workdir = tempfile.mkdtemp(prefix="vrestore_")
        try:
            detect = run_ffmpeg(
                ["-i", input_path, "-vf",
                 "vidstabdetect=shakiness=5:accuracy=15", "-f", "null", "-"],
                cwd=workdir,
            )
            if detect.returncode != 0:
                raise RestaurationEchoueeError(
                    "La stabilisation a échoué lors de l'analyse du mouvement. "
                    "Détail : " + _dernier_detail(detect.stderr)
                )
            cmd = build_restore_command(input_path, output_path, selection, fmt_id)
            result = run_ffmpeg(
                cmd, total_duration_s=total, progress_cb=progress_cb, cwd=workdir
            )
        finally:
            shutil.rmtree(workdir, ignore_errors=True)
    else:
        cmd = build_restore_command(input_path, output_path, selection, fmt_id)
        result = run_ffmpeg(cmd, total_duration_s=total, progress_cb=progress_cb)

    if result.returncode != 0 or not os.path.isfile(output_path):
        raise RestaurationEchoueeError(
            "La restauration a échoué. Détail technique : "
            + _dernier_detail(result.stderr)
        )
    return output_path
