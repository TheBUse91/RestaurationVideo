# Plan 3 — Empaquetage & installateur Windows — Conception

**Date :** 2026-12-14
**Statut :** conception approuvée en attente (brainstorming)

## Intention & pourquoi

Rendre l'application installable et lançable par **une personne sans
connaissances informatiques**, sur **son propre PC Windows**, sans rien
configurer : ni Python, ni FFmpeg, ni variable d'environnement. L'application
(noyau `vrestore` + interface `vrestore_gui`, déjà sur `main`) existe
aujourd'hui uniquement comme code source exécuté depuis un environnement de
développement. Ce plan produit les **livrables distribuables**.

Public visé (confirmé) : **l'auteur et d'autres personnes**, chacune sur son
propre PC Windows. L'app doit donc s'installer proprement chez autrui, pas
seulement sur la machine de développement.

## Objectifs

- **Deux livrables à partir d'une seule construction** :
  1. un **ZIP portable** — décompresser, lancer `VRestore.exe`, aucune
     installation ;
  2. un **installateur français** (menu Démarrer, raccourci bureau,
     désinstallation propre).
- **FFmpeg embarqué** : l'utilisateur n'installe jamais FFmpeg séparément.
- **Zéro dépendance externe** côté utilisateur final.
- **Reconstructible** via des scripts versionnés (un `.spec` PyInstaller,
  un `.iss` Inno Setup, un script de construction PowerShell).
- **Interface et installateur en français.**

## Non-objectifs

- Signature de code / certificat d'éditeur → **reporté** (décision : on
  distribue **non signé** avec une consigne claire en français ; la
  signature pourra être ajoutée plus tard sans refonte).
- Mises à jour automatiques.
- Empaquetage macOS / Linux, Windows 32 bits, ARM.
- Publication sur le Microsoft Store.

## Anti-objectifs (un échec même si ça « marche »)

- **Modifier le comportement de restauration.** La contrainte de projet
  reste : restauration **fidèle**, aucune altération des personnages ni des
  paysages. L'empaquetage ne touche pas au noyau fonctionnel.
- **Embarquer un binaire GPL.** On passe à un build FFmpeg **LGPL** pour
  respecter l'objectif « licences permissives ».
- **Exiger quoi que ce soit de l'utilisateur** (installer un runtime, cocher
  une variable d'environnement, créer un compte, être en ligne).

## Contraintes (globales, héritées du projet)

- Cible : **Windows 11 x64** (fonctionne aussi sur Windows 10 x64).
- **Licences permissives / libres uniquement** : PyInstaller (Apache/GPL avec
  exception de distribution des exécutables produits — OK), Inno Setup
  (libre), FFmpeg **LGPL**, PySide6/Qt **LGPL**.
- Python ≥ 3.11 ; PySide6 ≥ 6.6.
- Aucune connexion réseau requise à l'exécution.

## Approches envisagées

**1. PyInstaller (mode dossier / onedir) → une base, deux livrables.**
*(retenue)* PyInstaller rassemble Python + PySide6 + FFmpeg (LGPL) + le code
dans un dossier autonome. Du même dossier on tire le ZIP portable et
l'installateur Inno Setup. Démarrage rapide, bonne prise en charge des
greffons Qt, outils éprouvés et libres. Le mode **dossier** (et non fichier
unique) est aussi ce qui satisfait le mieux la **LGPL** : les DLL de Qt
restent des fichiers séparés et remplaçables, et FFmpeg reste des
exécutables séparés appelés en sous-processus.

**2. PyInstaller « fichier unique » (onefile).** Un seul `.exe`. Mais
réextraction de ~150 Mo à chaque lancement (démarrage lent), pas de menu
Démarrer ni de désinstallateur, conformité LGPL plus délicate, et ne couvre
pas la demande d'installateur. Écartée comme base.

**3. Nuitka (compilation en C).** Exécution un peu plus rapide, mais
configuration Qt délicate et constructions longues/fragiles. Gain non
justifié. Écartée.

Également écartées : **MSIX** (une installation propre exige justement une
signature), **cx_Freeze** (moins fiable que PyInstaller avec Qt).

## Le « comment » décidé

### Arborescence des ressources embarquées

Le code existant cherche déjà aux bons endroits, en **relatif** :

- FFmpeg : `resolve_binary` regarde `<...>/resources/ffmpeg/<nom>.exe`
  (`vrestore/ffmpeg.py:44`).
- Style : `appliquer_style` lit `<dossier du module>/style.qss`
  (`vrestore_gui/app.py:88`).

La construction doit donc **reproduire cette arborescence** dans le bundle :
placer les binaires sous `resources/ffmpeg/` et `style.qss` à côté du module
`vrestore_gui`. Ainsi les chemins relatifs actuels résolvent tels quels en
mode dossier. Pour la robustesse (et un éventuel onefile), on ajoute un petit
assistant « racine du bundle » conscient de `sys.frozen` / `sys._MEIPASS`,
couvert par des tests.

### FFmpeg LGPL

- Récupérer un build **LGPL statique** pour Windows x64 (deux exécutables
  autonomes `ffmpeg.exe` et `ffprobe.exe`, sans DLL externes — le plus simple
  à déposer dans `resources/ffmpeg/`). Source pressentie : les builds publics
  BtbN (`ffmpeg-master-latest-win64-lgpl.zip`). La **version est épinglée**
  (on note numéro de build + empreinte) pour la reproductibilité.
- On ne garde que `ffmpeg.exe` et `ffprobe.exe`.
- **Les binaires FFmpeg ne sont pas versionnés** (trop volumineux pour git) :
  `build.ps1` les télécharge et vérifie leur empreinte dans
  `resources/ffmpeg/`, et ce dossier est ajouté au `.gitignore`. *(appel
  réglé à la vérification.)*
- Le build GPL actuel de `Sources/` **reste en place** : il sert au
  développement (via `VRESTORE_FFMPEG`) et aux tests d'intégration existants.
  Le build **LGPL** est l'exemplaire *embarqué*, indépendant. *(appel réglé.)*

### Outils de construction (versionnés)

- `packaging/vrestore.spec` — recette PyInstaller (mode dossier) :
  collecte PySide6, `datas` pour `resources/ffmpeg/*` et
  `vrestore_gui/style.qss`, nom `VRestore`, icône `.ico`, fenêtre sans
  console.
- `packaging/installateur.iss` — script Inno Setup : `[Languages]` =
  French, page d'accueil avec la **consigne SmartScreen** en français, menu
  Démarrer + raccourci bureau, désinstallateur, licences incluses.
- `packaging/build.ps1` — orchestre tout : vérifie/épingle FFmpeg LGPL dans
  `resources/ffmpeg/`, lance PyInstaller, zippe le portable, compile
  l'installateur. Idempotent.
- `packaging/README.md` — comment reconstruire ; prérequis (Inno Setup
  installé pour l'étape installateur).

### Identité de l'application

- Nom affiché : **« Restauration Vidéo »** (déjà `APP_TITRE` dans l'app).
- Exécutable : `VRestore.exe`.
- Icône : un `.ico` simple fourni dans `packaging/` (placeholder libre si
  aucune fourni).
- Version : reprise de `pyproject.toml` (`0.1.0`).

### Conformité des licences

Un dossier `licenses/` embarqué et référencé par l'installateur :
texte **LGPL** de FFmpeg, mention **LGPL** de Qt/PySide6, et la licence du
projet. (Qt et FFmpeg restant des fichiers séparés remplaçables, l'obligation
LGPL est satisfaite.)

### SmartScreen (non signé)

- Page d'accueil de l'installateur : phrase rassurante en français
  expliquant le clic « Informations complémentaires → Exécuter quand même ».
- Une courte page d'aide / `LISEZMOI.txt` reprend la même consigne pour le
  ZIP portable.

## Ce qui est testable (et comment)

L'empaquetage lui-même s'automatise mal, mais les parties sensibles se
testent par TDD :

- **Résolution des ressources en mode gelé** : l'assistant « racine du
  bundle » et `resolve_binary` — tests unitaires en simulant
  `sys.frozen`/`sys._MEIPASS` et une arborescence temporaire.
- **Résolution de `style.qss`** quand l'app est gelée — test unitaire du
  chemin.
- **Présence et exécutabilité de FFmpeg** (`ffmpeg -version`,
  `ffprobe -version`) — vérification intégrée au script de construction.
- **Fumée sur l'exe construit** (il démarre puis se ferme) — test
  d'intégration lancé manuellement après construction (marqué `integration`,
  comme les tests FFmpeg réels existants).

## Laissé au responsable de la réalisation

- Les `hidden-imports` / options de collecte PySide6 exactes (greffons Qt).
- L'URL/version précise du build FFmpeg LGPL et son empreinte.
- Le dessin de l'icône `.ico`.
- Les détails fins du script Inno Setup (identifiants d'application, dossier
  d'installation par défaut).
