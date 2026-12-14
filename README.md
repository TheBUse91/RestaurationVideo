# Application de restauration vidéo fidèle (nom de travail : vrestore)

Outil grand public pour **restaurer** des vidéos sans jamais en modifier le
contenu (ni visages, ni paysages) : analyse automatique, améliorations fidèles
(image, couleur, son, stabilité), export dans plusieurs formats expliqués, et
assistant IA **optionnel et sans compte**.

Ce dépôt contient d'abord le **noyau** (headless), puis l'interface PySide6 et
l'empaquetage Windows (voir `docs/superpowers/`).

## Développement

```bash
py -3 -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"
.venv/Scripts/python -m pytest          # tests rapides
.venv/Scripts/python -m pytest -m integration   # tests nécessitant FFmpeg
```

## Licences

Noyau sous licence permissive ; FFmpeg utilisé en build LGPL. Détails à venir.
