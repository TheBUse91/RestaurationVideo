import os

import pytest

from vrestore.ffmpeg import run_ffmpeg
from vrestore.preview import build_preview_command, extraire_apercu


def test_commande_apercu_extrait_une_image_filtree():
    cmd = build_preview_command("in.mp4", "out.png", [("nettete", "leger")], 3.0)
    joined = " ".join(cmd)
    assert "-ss" in cmd and "3" in joined
    assert "-frames:v" in cmd
    assert "unsharp=5:5:0.4:5:5:0.0" in joined
    assert cmd[-1] == "out.png"


def test_commande_apercu_sans_filtre_ne_met_pas_de_vf():
    cmd = build_preview_command("in.mp4", "out.png", [], 1.0)
    assert "-vf" not in cmd
    assert cmd[-1] == "out.png"


def test_commande_apercu_ignore_la_stabilisation():
    # La stabilisation exige une passe de détection : inapplicable à une image fixe.
    cmd = build_preview_command("in.mp4", "out.png", [("stabilisation", "moyen")], 1.0)
    assert "vidstab" not in " ".join(cmd)
    assert "-vf" not in cmd


@pytest.mark.integration
def test_extraire_apercu_produit_deux_images(tmp_path):
    src = str(tmp_path / "src.mp4")
    run = run_ffmpeg([
        "-f", "lavfi", "-i", "testsrc=duration=2:size=320x240:rate=10", src,
    ])
    assert run.returncode == 0, run.stderr
    avant, apres = extraire_apercu(src, [("nettete", "leger")])
    assert os.path.getsize(avant) > 0
    assert os.path.getsize(apres) > 0
