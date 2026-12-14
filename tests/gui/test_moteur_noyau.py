"""Tests d'intégration du moteur réel (interface → noyau → FFmpeg)."""
import os

import pytest

from vrestore.diagnosis import Diagnosis
from vrestore.ffmpeg import run_ffmpeg
from vrestore_gui.app import MoteurNoyau


def _video(tmp_path, avec_son: bool) -> str:
    src = str(tmp_path / "src.mp4")
    args = ["-f", "lavfi", "-i", "testsrc=duration=2:size=320x240:rate=12"]
    if avec_son:
        args += ["-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-shortest"]
    args.append(src)
    run = run_ffmpeg(args)
    assert run.returncode == 0, run.stderr
    return src


@pytest.mark.integration
@pytest.mark.parametrize("avec_son", [True, False])
def test_moteur_analyser_sur_fichier_reel(tmp_path, avec_son):
    diag = MoteurNoyau().analyser(_video(tmp_path, avec_son))
    assert isinstance(diag, Diagnosis)
    assert diag.properties.has_audio is avec_son


@pytest.mark.integration
def test_moteur_restaurer_produit_un_nouveau_fichier(tmp_path):
    src = _video(tmp_path, avec_son=True)
    sortie = MoteurNoyau().restaurer(
        src, [("son_volume", "leger")], "mp4_h264", lambda f: None
    )
    assert os.path.isfile(sortie)
    assert sortie != src
