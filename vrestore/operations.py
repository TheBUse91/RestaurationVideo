"""Catalogue d'opérations de restauration fidèles et construction du filtergraph.

Chaque opération correspond à un filtre FFmpeg déterministe (aucune invention
de contenu). Les intensités « leger » / « moyen » sont des préréglages pensés
pour rester discrets ; les gains couleur sont bornés pour protéger les teintes
de peau.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass
class Operation:
    id: str
    label_fr: str
    description_fr: str
    kind: Literal["video", "audio"]
    fragments: dict[str, str]  # clés : "leger", "moyen"


def _both(fragment: str) -> dict[str, str]:
    return {"leger": fragment, "moyen": fragment}


CATALOGUE: dict[str, Operation] = {
    "debruitage_video": Operation(
        "debruitage_video", "Réduire le grain / bruit",
        "Atténue le fourmillement de l'image sans en inventer les détails.",
        "video", {"leger": "hqdn3d=1.5:1.5:6:6", "moyen": "hqdn3d=4:4:9:9"},
    ),
    "nettete": Operation(
        "nettete", "Accentuer la netteté (douce)",
        "Renforce légèrement les contours existants, sans halo artificiel.",
        "video", {"leger": "unsharp=5:5:0.4:5:5:0.0", "moyen": "unsharp=5:5:0.8:5:5:0.0"},
    ),
    "desentrelacement": Operation(
        "desentrelacement", "Corriger l'entrelacement",
        "Supprime l'effet de « peigne » des vidéos anciennes lors des mouvements.",
        "video", _both("bwdif"),
    ),
    "stabilisation": Operation(
        "stabilisation", "Stabiliser l'image",
        "Réduit les tremblements de caméra (recadre légèrement les bords).",
        # Lissage renforcé (un lissage faible ne corrige presque rien) et zoom
        # automatique (optzoom) pour supprimer les bords noirs qui, sinon,
        # provoquent des sauts d'image. « Moyen » ajoute un léger zoom fixe.
        "video", {
            "leger": "vidstabtransform=smoothing=30:optzoom=1:crop=black",
            "moyen": "vidstabtransform=smoothing=60:optzoom=1:zoom=8:crop=black",
        },
    ),
    "exposition": Operation(
        "exposition", "Éclaircir l'image",
        "Rend une vidéo sombre plus lisible, sans changer les couleurs.",
        "video", {"leger": "eq=brightness=0.06", "moyen": "eq=brightness=0.12"},
    ),
    "contraste_couleur": Operation(
        "contraste_couleur", "Raviver contraste et couleurs",
        "Redonne un peu de peps à l'image ; réglage borné pour préserver les "
        "teintes de peau.",
        "video", {
            "leger": "eq=contrast=1.05:saturation=1.05",
            "moyen": "eq=contrast=1.12:saturation=1.15",
        },
    ),
    "son_debruitage": Operation(
        "son_debruitage", "Réduire le souffle / bruit de fond",
        "Atténue le bruit de fond du son tout en gardant les voix.",
        "audio", {"leger": "afftdn=nr=6", "moyen": "afftdn=nr=12"},
    ),
    "son_voix": Operation(
        "son_voix", "Rendre les voix plus claires",
        "Nettoie les basses parasites et met légèrement les voix en avant.",
        "audio", _both("highpass=f=80,equalizer=f=3000:t=q:w=1:g=2"),
    ),
    "son_volume": Operation(
        "son_volume", "Égaliser le volume",
        "Remonte et régularise le volume à un niveau d'écoute confortable.",
        "audio", _both("loudnorm=I=-16:TP=-1.5:LRA=11"),
    ),
}

# Ordre d'application canonique (indépendant de l'ordre de sélection).
CANONICAL_VIDEO = [
    "debruitage_video", "desentrelacement", "stabilisation",
    "nettete", "exposition", "contraste_couleur",
]
CANONICAL_AUDIO = ["son_debruitage", "son_voix", "son_volume"]


def _fragment(op_id: str, intensity: str) -> str:
    if op_id not in CATALOGUE:
        raise ValueError(f"Opération inconnue : {op_id!r}")
    op = CATALOGUE[op_id]
    if intensity not in op.fragments:
        raise ValueError(
            f"Intensité inconnue {intensity!r} pour l'opération {op_id!r}"
        )
    return op.fragments[intensity]


def build_filters(selection: list[tuple[str, str]]) -> tuple[list[str], list[str]]:
    """Construit les chaînes de filtres (vidéo, audio) dans l'ordre canonique."""
    chosen = dict(selection)
    unknown = set(chosen) - set(CATALOGUE)
    if unknown:
        raise ValueError(f"Opération(s) inconnue(s) : {', '.join(sorted(unknown))}")

    video = [_fragment(oid, chosen[oid]) for oid in CANONICAL_VIDEO if oid in chosen]
    audio = [_fragment(oid, chosen[oid]) for oid in CANONICAL_AUDIO if oid in chosen]
    return video, audio


def needs_two_pass(selection: list[tuple[str, str]]) -> bool:
    """Vrai si la sélection contient la stabilisation (passe de détection préalable)."""
    return any(oid == "stabilisation" for oid, _ in selection)
