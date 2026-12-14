# Empaquetage — Restauration Vidéo

Produit, à partir d'une seule construction, **deux livrables** :

- `dist/VRestore-portable-<version>.zip` — version portable (décompresser et
  lancer `VRestore.exe`, aucune installation) ;
- `dist/RestaurationVideo-Setup-<version>.exe` — installateur Windows français
  (menu Démarrer, raccourci bureau, désinstallateur).

## Prérequis (machine de construction)

- **Windows x64** avec accès Internet (pour télécharger FFmpeg la 1re fois).
- **Python ≥ 3.11** avec l'environnement du projet (`.venv`) et les
  dépendances `gui` + `dev`, plus **PyInstaller** :
  ```powershell
  .venv\Scripts\python.exe -m pip install -e ".[gui,dev]" pyinstaller
  ```
- **Inno Setup 6** (pour l'étape installateur) : https://jrsoftware.org/isdl.php
  La commande `ISCC.exe` doit être accessible (dans le PATH). Si Inno Setup
  n'est pas installé, la construction produit quand même le ZIP portable et
  saute l'installateur en affichant un avertissement.

## Construire

```powershell
pwsh packaging\build.ps1
```

Le script enchaîne :
1. `fetch-ffmpeg.ps1` — télécharge et vérifie (empreinte SHA256) un build
   **FFmpeg GPL statique** dans `resources/ffmpeg/`, et place sa licence dans
   `licenses/ffmpeg/`. (Rien n'est fait si les binaires sont déjà présents.)
2. PyInstaller (`vrestore.spec`, mode dossier) → `dist/VRestore/`.
3. Compression en `dist/VRestore-portable-<version>.zip`.
4. Si `ISCC.exe` est présent : compilation de `installateur.iss` →
   `dist/RestaurationVideo-Setup-<version>.exe`.

## Notes

- Les binaires FFmpeg ne sont **pas** versionnés (voir `.gitignore`).
- FFmpeg est **GPL** (nécessaire pour H.264/HEVC/stabilisation) ; il est
  appelé comme programme séparé, donc le code de l'application reste sous sa
  propre licence. Les textes de licence sont inclus dans `licenses/`.
- Pour le développement hors empaquetage, l'application trouve FFmpeg via la
  variable d'environnement `VRESTORE_FFMPEG` (voir `Sources/`).
