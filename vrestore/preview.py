"""Aperçu avant/après : extraction d'une image fixe, filtres appliqués ou non.

Fonction pure (`build_preview_command`) + orchestration (`extraire_apercu`).
La stabilisation est ignorée : elle exige une passe de détection préalable et
n'a pas de sens sur une image isolée.
"""
from __future__ import annotations

import os
import tempfile

from .ffmpeg import run_ffmpeg
from .operations import build_filters
from .probe import analyze_properties


class ApercuEchoueError(RuntimeError):
    """Levée quand la génération d'une image d'aperçu échoue."""


def build_preview_command(
    input_path: str, output_png: str, selection: list[tuple[str, str]],
    at_second: float,
) -> list[str]:
    """Construit les arguments ffmpeg extrayant une image à `at_second`.

    Les filtres vidéo de `selection` sont appliqués (hors stabilisation) ;
    une sélection vide produit l'image d'origine (aucun -vf)."""
    selection_image = [(oid, inten) for oid, inten in selection if oid != "stabilisation"]
    video, _ = build_filters(selection_image)
    cmd = ["-ss", f"{at_second:g}", "-i", input_path, "-frames:v", "1", "-update", "1"]
    if video:
        cmd += ["-vf", ",".join(video)]
    cmd.append(output_png)
    return cmd


def extraire_apercu(
    input_path: str, selection: list[tuple[str, str]], at_second: float | None = None,
) -> tuple[str, str]:
    """Génère (image_avant, image_apres) dans un dossier temporaire.

    `at_second` par défaut = milieu de la vidéo."""
    if at_second is None:
        props = analyze_properties(input_path)
        at_second = max(props.duration_s / 2.0, 0.0)

    dossier = tempfile.mkdtemp(prefix="vrestore_apercu_")
    avant = os.path.join(dossier, "avant.png")
    apres = os.path.join(dossier, "apres.png")

    for sortie, sel in ((avant, []), (apres, selection)):
        run = run_ffmpeg(build_preview_command(input_path, sortie, sel, at_second))
        if run.returncode != 0 or not os.path.isfile(sortie):
            raise ApercuEchoueError(
                "Impossible de générer l'aperçu de cette vidéo."
            )
    return avant, apres
