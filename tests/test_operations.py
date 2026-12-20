import re

import pytest

from vrestore.operations import (
    CATALOGUE,
    Operation,
    build_filters,
    needs_two_pass,
)


def test_ordre_canonique_video():
    v, a = build_filters([("nettete", "leger"), ("debruitage_video", "moyen")])
    assert v == ["hqdn3d=4:4:9:9", "unsharp=5:5:0.4:5:5:0.0"]  # débruitage avant netteté
    assert a == []


def test_build_filters_separe_audio_et_video():
    v, a = build_filters([("son_volume", "moyen"), ("exposition", "leger")])
    assert v == ["eq=brightness=0.06"]
    assert a == ["loudnorm=I=-16:TP=-1.5:LRA=11"]


def test_saturation_bornee():
    frag = CATALOGUE["contraste_couleur"].fragments["moyen"]
    assert "saturation=1.15" in frag
    assert float(re.search(r"saturation=([\d.]+)", frag)[1]) <= 1.15


def test_pas_de_minterpolate_dans_le_catalogue():  # anti-objectif : aucune invention
    assert all(
        "minterpolate" not in f
        for op in CATALOGUE.values()
        for f in op.fragments.values()
    )


def test_stabilisation_renforcee_et_sans_bords_noirs():
    # Diagnostic terrain : le lissage « Léger » d'origine (10) était trop faible
    # et crop=black seul laissait des sauts (bords noirs). Préréglages renforcés
    # + zoom automatique pour supprimer les bords.
    frag = CATALOGUE["stabilisation"].fragments
    leger = int(re.search(r"smoothing=(\d+)", frag["leger"])[1])
    moyen = int(re.search(r"smoothing=(\d+)", frag["moyen"])[1])
    assert leger >= 30
    assert moyen >= 60
    assert moyen > leger
    assert "optzoom=1" in frag["leger"] and "optzoom=1" in frag["moyen"]


def test_needs_two_pass_vrai_si_stabilisation():
    assert needs_two_pass([("stabilisation", "leger")]) is True
    assert needs_two_pass([("nettete", "leger")]) is False


def test_operation_inconnue_leve_erreur():
    with pytest.raises(ValueError):
        build_filters([("inexistant", "leger")])


def test_catalogue_complet_et_etiquete():
    assert len(CATALOGUE) == 9
    for op in CATALOGUE.values():
        assert isinstance(op, Operation)
        assert op.kind in ("video", "audio")
        assert op.label_fr and op.description_fr
        assert "leger" in op.fragments and "moyen" in op.fragments
