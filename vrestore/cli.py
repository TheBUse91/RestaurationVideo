"""Interface en ligne de commande du noyau : analyser / restaurer.

Permet d'utiliser tout le noyau de bout en bout sans interface graphique (base
pour le plan 2). Tous les messages sont en français.
"""
from __future__ import annotations

import argparse

from .diagnosis import diagnose
from .ffmpeg import FFmpegIntrouvableError
from .formats import FORMATS, format_default
from .metrics import measure_quality
from .operations import build_filters
from .probe import FichierVideoInvalideError, analyze_properties
from .restore import RestaurationEchoueeError, restore


def _parse_selection(spec: str) -> list[tuple[str, str]]:
    """Transforme 'id:intensite,id2' en [(id, intensite), ...] (défaut : moyen)."""
    selection: list[tuple[str, str]] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        oid, _, intensite = part.partition(":")
        selection.append((oid.strip(), intensite.strip() or "moyen"))
    return selection


def _cmd_analyser(args: argparse.Namespace) -> int:
    try:
        props = analyze_properties(args.fichier)
        metrics = measure_quality(args.fichier, props.has_audio)
    except (FichierVideoInvalideError, FFmpegIntrouvableError) as e:
        print(f"Erreur : {e}")
        return 2

    diag = diagnose(props, metrics)
    son = "avec son" if props.has_audio else "sans son"
    print(
        f"Vidéo : {props.width}x{props.height}, {props.fps:.0f} i/s, "
        f"{props.duration_s:.0f} s, {son}"
    )
    print(diag.resume_fr)
    if diag.findings:
        print("\nAméliorations proposées :")
        for f in diag.findings:
            print(f"  - [{f.operation_id}] {f.titre_fr} — {f.explication_fr}")
    return 0


def _cmd_restaurer(args: argparse.Namespace) -> int:
    selection = _parse_selection(args.operations)
    try:
        build_filters(selection)  # valide les identifiants et intensités
    except ValueError as e:
        print(f"Erreur : {e}")
        return 2
    if args.format not in FORMATS:
        choix = ", ".join(FORMATS)
        print(f"Erreur : format inconnu « {args.format} ». Choix : {choix}.")
        return 2

    def progression(fraction: float) -> None:
        plein = int(fraction * 20)
        barre = "#" * plein + "." * (20 - plein)
        print(f"\rProgression : [{barre}] {fraction * 100:.0f}%", end="", flush=True)

    try:
        sortie = restore(
            args.fichier, selection, args.format,
            output_dir=args.sortie, progress_cb=progression,
        )
    except (FichierVideoInvalideError, RestaurationEchoueeError,
            FFmpegIntrouvableError, ValueError) as e:
        print(f"\nErreur : {e}")
        return 2

    print(f"\nVidéo restaurée enregistrée : {sortie}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vrestore", description="Restauration vidéo fidèle"
    )
    sub = parser.add_subparsers(dest="commande")

    a = sub.add_parser("analyser", help="Analyser une vidéo et proposer des améliorations")
    a.add_argument("fichier", help="Chemin de la vidéo à analyser")

    r = sub.add_parser("restaurer", help="Appliquer des améliorations et exporter")
    r.add_argument("fichier", help="Chemin de la vidéo à restaurer")
    r.add_argument(
        "--operations", default="",
        help="Liste séparée par des virgules, ex. debruitage_video:leger,son_volume:moyen",
    )
    r.add_argument("--format", default=format_default(), help="Format de sortie")
    r.add_argument("--sortie", default=None, help="Dossier de sortie (défaut : à côté de l'original)")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.commande:
        parser.print_help()
        return 0
    if args.commande == "analyser":
        return _cmd_analyser(args)
    if args.commande == "restaurer":
        return _cmd_restaurer(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
