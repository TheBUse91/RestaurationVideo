"""Traduction des mesures techniques en diagnostic clair, en français.

Ne propose que des améliorations fiables à détecter automatiquement. La
netteté reste une option proposée par l'interface (non auto-diagnostiquée,
cf. journal). La stabilisation est suggérée au-dessus d'un seuil de
mouvement (proxy, cf. metrics.py). L'exposition n'est suggérée
automatiquement que pour une image trop sombre (l'opération éclaircit).
"""
from __future__ import annotations

from dataclasses import dataclass

from .metrics import QualityMetrics
from .probe import VideoProperties

# Seuils (calibrables en phase d'expérimentation, cf. conception §8)
SEUIL_SOMBRE = 0.25          # luminosité moyenne en dessous → éclaircir
SEUIL_BRUIT = 8.0            # YDIF au-dessus → débruitage image
SEUIL_SON_SOUFFLE = -50.0    # bruit de fond audio au-dessus (dB) → débruitage son
SEUIL_SON_FAIBLE = -30.0     # niveau RMS en dessous (dB) → normaliser le volume
SEUIL_TREMBLEMENT = 8.0      # mouvement moyen au-dessus → proposer la stabilisation


@dataclass
class Finding:
    operation_id: str
    titre_fr: str
    explication_fr: str


@dataclass
class Diagnosis:
    properties: VideoProperties
    metrics: QualityMetrics
    findings: list[Finding]
    resume_fr: str

    @property
    def has_improvements(self) -> bool:
        return bool(self.findings)


def diagnose(props: VideoProperties, metrics: QualityMetrics) -> Diagnosis:
    findings: list[Finding] = []

    if metrics.brightness_0_1 < SEUIL_SOMBRE:
        findings.append(Finding(
            "exposition",
            "Image trop sombre",
            "Votre vidéo paraît sombre. On peut l'éclaircir en douceur sans "
            "changer les couleurs.",
        ))

    if metrics.noise_estimate > SEUIL_BRUIT:
        findings.append(Finding(
            "debruitage_video",
            "Image qui « fourmille »",
            "On distingue du grain ou du bruit. Un nettoyage léger rend l'image "
            "plus nette, sans en inventer les détails.",
        ))

    if metrics.is_interlaced:
        findings.append(Finding(
            "desentrelacement",
            "Image en « peigne » (entrelacée)",
            "Cette vidéo ancienne montre des lignes lors des mouvements. Le "
            "désentrelacement les corrige.",
        ))

    if metrics.motion_estimate > SEUIL_TREMBLEMENT:
        findings.append(Finding(
            "stabilisation",
            "Image tremblante",
            "La caméra bouge beaucoup (vidéo tenue à la main). La "
            "stabilisation réduit les tremblements (elle recadre "
            "légèrement les bords).",
        ))

    if props.has_audio:
        if (metrics.audio_noise_floor_db is not None
                and metrics.audio_noise_floor_db > SEUIL_SON_SOUFFLE):
            findings.append(Finding(
                "son_debruitage",
                "Souffle / bruit de fond",
                "Le son contient un souffle audible. On peut l'atténuer tout en "
                "gardant les voix.",
            ))
        if (metrics.audio_rms_db is not None
                and metrics.audio_rms_db < SEUIL_SON_FAIBLE):
            findings.append(Finding(
                "son_volume",
                "Volume trop faible",
                "Le son est faible. On peut remonter le volume à un niveau "
                "confortable et régulier.",
            ))

    if findings:
        titres = ", ".join(f.titre_fr.lower() for f in findings)
        resume = (
            f"Nous avons repéré {len(findings)} point(s) à améliorer : {titres}."
        )
    else:
        resume = (
            "Cette vidéo est déjà de bonne qualité : aucune amélioration "
            "automatique n'est nécessaire."
        )

    return Diagnosis(properties=props, metrics=metrics, findings=findings,
                     resume_fr=resume)
