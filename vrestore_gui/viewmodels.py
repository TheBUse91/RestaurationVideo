"""Traduction des résultats du noyau en données prêtes à afficher.

Aucun import Qt : tout est testable sans interface.
"""
from __future__ import annotations

from dataclasses import dataclass

from vrestore.diagnosis import Diagnosis
from vrestore.formats import FORMATS
from vrestore.operations import CATALOGUE
from vrestore.probe import VideoProperties


@dataclass
class OperationChoix:
    id: str
    label_fr: str
    description_fr: str
    kind: str
    propose: bool
    intensite: str


@dataclass
class FormatChoix:
    id: str
    label_fr: str
    explication_fr: str


@dataclass
class AnalyseView:
    proprietes: list[tuple[str, str]]
    resume_fr: str
    operations: list[OperationChoix]
    formats: list[FormatChoix]


def _duree_lisible(secondes: float) -> str:
    total = int(round(secondes))
    minutes, s = divmod(total, 60)
    return f"{minutes} min {s} s"


def proprietes_lisibles(props: VideoProperties) -> list[tuple[str, str]]:
    poids_mo = props.size_bytes / (1024 * 1024)
    return [
        ("Taille d'image", f"{props.width} × {props.height}"),
        ("Durée", _duree_lisible(props.duration_s)),
        ("Images par seconde", f"{props.fps:.0f}"),
        ("Son", "oui" if props.has_audio else "non"),
        ("Format du fichier", props.container or "inconnu"),
        ("Poids", f"{poids_mo:.0f} Mo"),
    ]


def operations_pour_ui(diag: Diagnosis) -> list[OperationChoix]:
    proposees = {f.operation_id for f in diag.findings}
    choix: list[OperationChoix] = []
    for op in CATALOGUE.values():
        if op.kind == "audio" and not diag.properties.has_audio:
            continue
        choix.append(OperationChoix(
            id=op.id, label_fr=op.label_fr, description_fr=op.description_fr,
            kind=op.kind, propose=op.id in proposees, intensite="leger",
        ))
    return choix


def formats_pour_ui() -> list[FormatChoix]:
    return [FormatChoix(f.id, f.label_fr, f.explication_fr) for f in FORMATS.values()]


def selection_depuis_ui(choix_coches: list[OperationChoix]) -> list[tuple[str, str]]:
    return [(o.id, o.intensite) for o in choix_coches]


def analyse_view(diag: Diagnosis) -> AnalyseView:
    return AnalyseView(
        proprietes=proprietes_lisibles(diag.properties),
        resume_fr=diag.resume_fr,
        operations=operations_pour_ui(diag),
        formats=formats_pour_ui(),
    )
