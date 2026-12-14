# Plan 3 — Empaquetage & installateur Windows

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produire, à partir d'une seule construction, un ZIP portable et un installateur Windows français d'une application (noyau `vrestore` + interface `vrestore_gui`) qui embarque FFmpeg, pour une personne non technique, sans aucune configuration.

**Architecture:** PyInstaller en mode dossier (onedir) assemble Python + PySide6 + FFmpeg + le code. Un assistant de chemins conscient du mode « gelé » permet au code existant de retrouver ses ressources (`resources/ffmpeg/`, `vrestore_gui/style.qss`) une fois empaqueté. Inno Setup enveloppe le dossier produit en installateur français ; le même dossier est aussi zippé en version portable.

**Tech Stack:** Python ≥ 3.11, PySide6 (LGPL), PyInstaller (onedir), Inno Setup, FFmpeg build GPL statique Windows x64, PowerShell pour l'orchestration.

**Spec:** `docs/superpowers/specs/2026-12-14-empaquetage-installateur-design.md`

## Global Constraints

- Cible **Windows 11 x64** (fonctionne aussi sur Windows 10 x64).
- **FFmpeg embarqué = build GPL statique** (`ffmpeg.exe` + `ffprobe.exe` autonomes) : l'app utilise `libx264`, `libx265`, `libvidstab`, tous GPL. Notre code Python reste sous sa licence permissive car FFmpeg est appelé en **sous-processus**.
- **Binaires FFmpeg non versionnés** : récupérés et vérifiés (empreinte) par script ; `resources/ffmpeg/`, `build/`, `dist/` sont ignorés par git.
- **Non signé** : consigne SmartScreen en français visible dans l'installateur et le portable.
- **Interface et installateur en français.**
- Aucune connexion réseau requise **à l'exécution** (le réseau ne sert qu'à la construction).
- **Anti-objectif intact** : l'empaquetage ne modifie pas le comportement de restauration (restauration fidèle).
- Le dossier `Sources/` et la variable `VRESTORE_FFMPEG` restent le mécanisme de développement ; l'exemplaire embarqué est indépendant.

## Review Focus

- **Chemins avec accents et espaces** (p. ex. `C:\Users\José\Mes Vidéos\film été.mp4`) : la résolution des ressources et l'appel FFmpeg doivent fonctionner une fois l'app gelée. → test unitaire en Tâche 1, vérification d'intégration en Clôture.
- **Le FFmpeg embarqué doit réellement contenir `libx264`, `libx265`, `libvidstab`** (sinon 4 formats + la stabilisation cassent silencieusement). → vérification en Tâche 3.
- **Un `style.qss` manquant (erreur de collecte à l'empaquetage) ne doit pas faire planter l'app** : l'absence doit être tolérée. → test unitaire + implémentation en Tâche 1 ; présence vérifiée en Tâche 4.
- **App gelée sans `sys._MEIPASS`** (selon variantes PyInstaller) : repli sur le dossier de l'exécutable. → test unitaire en Tâche 1.
- **Consigne SmartScreen effectivement visible** pour un utilisateur non technique (sinon il est bloqué au premier lancement). → contenu vérifié en Tâche 2 (LISEZMOI) et Tâche 5 (page d'accueil de l'installateur).

---

### Task 1: Assistant de chemins conscient du bundle + câblage ffmpeg/style

**Files:**
- Create: `vrestore/paths.py`
- Modify: `vrestore/ffmpeg.py`, `vrestore_gui/app.py`
- Test: `tests/test_paths.py`

**Interfaces:**
- Consumes : `vrestore/ffmpeg.py::resolve_binary`, `vrestore_gui/app.py::appliquer_style` (existants).
- Produces :
  - `vrestore.paths.bundle_root() -> str` — racine des ressources : `sys._MEIPASS` si gelé et présent, sinon `os.path.dirname(sys.executable)` si gelé, sinon la racine du dépôt (parent du paquet `vrestore`).
  - `vrestore.paths.resource_path(*parts: str) -> str` — `os.path.normpath(os.path.join(bundle_root(), *parts))`.

- [ ] **Step 1: Écrire les tests qui échouent** dans `tests/test_paths.py`

```python
import os, sys
from vrestore.paths import bundle_root, resource_path
from vrestore.ffmpeg import resolve_binary, FFmpegIntrouvableError

def test_bundle_root_en_dev_contient_les_paquets():
    root = bundle_root()
    assert os.path.isdir(os.path.join(root, "vrestore"))
    assert os.path.isdir(os.path.join(root, "vrestore_gui"))

def test_bundle_root_gele_utilise_meipass(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert bundle_root() == str(tmp_path)

def test_bundle_root_gele_sans_meipass_utilise_le_dossier_de_lexe(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.delattr(sys, "_MEIPASS", raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "VRestore.exe"), raising=False)
    assert bundle_root() == str(tmp_path)

def test_resource_path_joint_sous_la_racine():
    attendu = os.path.normpath(os.path.join(bundle_root(), "resources", "ffmpeg", "ffmpeg.exe"))
    assert resource_path("resources", "ffmpeg", "ffmpeg.exe") == attendu

def test_resource_path_accents_et_espaces(monkeypatch, tmp_path):
    base = tmp_path / "José" / "Mes Vidéos"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(base), raising=False)
    assert resource_path("resources", "ffmpeg", "ffmpeg.exe") == \
        os.path.normpath(str(base / "resources" / "ffmpeg" / "ffmpeg.exe"))

def test_resolve_binary_prend_lembarque_quand_gele(monkeypatch, tmp_path):
    monkeypatch.delenv("VRESTORE_FFMPEG", raising=False)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    binaire = tmp_path / "resources" / "ffmpeg" / ("ffmpeg" + (".exe" if os.name == "nt" else ""))
    binaire.parent.mkdir(parents=True)
    binaire.write_text("x")
    assert resolve_binary("ffmpeg") == str(binaire)

def test_resolve_binary_env_reste_prioritaire(monkeypatch, tmp_path):
    binaire = tmp_path / ("ffmpeg" + (".exe" if os.name == "nt" else ""))
    binaire.write_text("x")
    monkeypatch.setenv("VRESTORE_FFMPEG", str(tmp_path))
    assert resolve_binary("ffmpeg") == str(binaire)

def test_appliquer_style_tolere_fichier_absent(monkeypatch):
    # Un style introuvable (erreur d'empaquetage) ne doit pas lever.
    from vrestore_gui import app
    monkeypatch.setattr(app, "resource_path", lambda *p: "chemin/inexistant.qss")
    class FakeApp:
        def setStyleSheet(self, _): raise AssertionError("ne devrait pas être appelé")
    app.appliquer_style(FakeApp())  # ne lève pas
```

- [ ] **Step 2: Lancer les tests et vérifier l'échec**

Run: `QT_QPA_PLATFORM=offscreen python -m pytest tests/test_paths.py -q`
Expected: FAIL (module `vrestore.paths` absent).

- [ ] **Step 3: Implémenter `vrestore/paths.py`**

```python
import os, sys

def bundle_root() -> str:
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        return meipass if meipass else os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def resource_path(*parts: str) -> str:
    return os.path.normpath(os.path.join(bundle_root(), *parts))
```

- [ ] **Step 4: Câbler `resolve_binary`** dans `vrestore/ffmpeg.py` : remplacer le calcul du chemin `bundled` par `resource_path("resources", "ffmpeg", filename)` (conserver l'ordre : variable d'environnement → embarqué → PATH).

- [ ] **Step 5: Câbler `appliquer_style`** dans `vrestore_gui/app.py` : importer `from vrestore.paths import resource_path` ; calculer `chemin = resource_path("vrestore_gui", "style.qss")` ; si le fichier n'existe pas, **retourner sans lever** (ne pas styliser) ; sinon charger comme aujourd'hui.

- [ ] **Step 6: Lancer la suite complète et vérifier le vert**

Run: `QT_QPA_PLATFORM=offscreen python -m pytest -q`
Expected: PASS (nouveaux tests + suite existante, aucun test d'intégration).

- [ ] **Step 7: Commit**

```bash
git add vrestore/paths.py vrestore/ffmpeg.py vrestore_gui/app.py tests/test_paths.py
git commit -m "empaquetage: resolution des ressources en mode gele"
```

---

### Task 2: Licences projet, LISEZMOI (SmartScreen), README d'empaquetage, .gitignore

**Files:**
- Create: `licenses/PySide6-Qt-LGPL.txt`, `licenses/vrestore-LICENSE.txt`, `LISEZMOI.txt`, `packaging/README.md`, `.gitignore`
- (Les fichiers de licence **de FFmpeg** sont produits en Tâche 3, depuis l'archive téléchargée.)

**Interfaces:**
- Produces : les fichiers `licenses/`, `LISEZMOI.txt` et `.gitignore` que les Tâches 4 et 5 référencent.

- [ ] **Step 1: Écrire `.gitignore`** avec au moins : `resources/ffmpeg/`, `build/`, `dist/`, `*.spec.bak`, et les dossiers de travail PyInstaller.

- [ ] **Step 2: Écrire `LISEZMOI.txt`** (français, pour le ZIP portable) : comment lancer `VRestore.exe`, et la **consigne SmartScreen** — expliquer qu'au premier lancement Windows peut afficher « Windows a protégé votre PC », et qu'il faut cliquer « Informations complémentaires » puis « Exécuter quand même ».

- [ ] **Step 3: Écrire les licences** : `licenses/vrestore-LICENSE.txt` (licence du projet) et `licenses/PySide6-Qt-LGPL.txt` (mention LGPL de Qt/PySide6 + où trouver les sources Qt).

- [ ] **Step 4: Écrire `packaging/README.md`** : prérequis (Python, PyInstaller, Inno Setup), et la commande unique de construction (`packaging/build.ps1`).

- [ ] **Step 5: Vérifier le contenu sensible**

Run: `grep -l "Exécuter quand même" LISEZMOI.txt`
Expected: `LISEZMOI.txt` (la consigne SmartScreen est bien présente).

- [ ] **Step 6: Commit**

```bash
git add .gitignore LISEZMOI.txt licenses/ packaging/README.md
git commit -m "empaquetage: licences, LISEZMOI (SmartScreen), README"
```

---

### Task 3: Récupération du FFmpeg GPL statique (fetch-ffmpeg.ps1)

**Files:**
- Create: `packaging/fetch-ffmpeg.ps1`
- Create (par le script, non versionnés) : `resources/ffmpeg/ffmpeg.exe`, `resources/ffmpeg/ffprobe.exe`, `licenses/ffmpeg/`

**Interfaces:**
- Consumes : rien du code applicatif.
- Produces : `resources/ffmpeg/{ffmpeg,ffprobe}.exe` et `licenses/ffmpeg/` (texte GPL + fichier `SOURCES.txt` indiquant l'URL des sources). Consommés par la Tâche 4 (spec) et la Tâche 5 (installateur).

- [ ] **Step 1: Écrire `packaging/fetch-ffmpeg.ps1`**

Comportement : si `resources/ffmpeg/ffmpeg.exe` existe déjà, ne rien faire. Sinon : télécharger un build **GPL statique** Windows x64 épinglé (URL + SHA256 en constantes en tête de script — variante statique, p. ex. `ffmpeg-*-win64-gpl.zip`, **pas** `gpl-shared`), **vérifier le SHA256**, extraire `ffmpeg.exe` et `ffprobe.exe` vers `resources/ffmpeg/`, copier le fichier de licence de l'archive vers `licenses/ffmpeg/` et écrire `licenses/ffmpeg/SOURCES.txt` (URL des sources correspondantes). Échouer bruyamment si l'empreinte ne correspond pas.

- [ ] **Step 2: Lancer le script**

Run: `pwsh packaging/fetch-ffmpeg.ps1`
Expected: `resources/ffmpeg/ffmpeg.exe` et `resources/ffmpeg/ffprobe.exe` présents ; `licenses/ffmpeg/` peuplé. *(Étape réseau / intégration.)*

- [ ] **Step 3: Vérifier les composants GPL requis** (Review Focus)

Run: `resources/ffmpeg/ffmpeg.exe -hide_banner -version`
Expected: la ligne `configuration:` contient `--enable-gpl`, `--enable-libx264`, `--enable-libx265` et `--enable-libvidstab`. Si l'un manque, changer de build — les formats et la stabilisation en dépendent.

- [ ] **Step 4: Commit** (le script seulement ; les binaires sont git-ignorés)

```bash
git add packaging/fetch-ffmpeg.ps1
git commit -m "empaquetage: recuperation verifiee du FFmpeg GPL statique"
```

---

### Task 4: Recette PyInstaller + construction du dossier et du ZIP portable

**Files:**
- Create: `packaging/vrestore_lanceur.py`, `packaging/vrestore.spec`, `packaging/icone.ico`, `packaging/build.ps1`

**Interfaces:**
- Consumes : `vrestore.paths` (Tâche 1), `resources/ffmpeg/` (Tâche 3), `vrestore_gui/style.qss`, `licenses/` + `LISEZMOI.txt` (Tâche 2).
- Produces : `dist/VRestore/VRestore.exe` (dossier autonome) et `dist/VRestore-portable-<version>.zip`, consommés par la Tâche 5.

- [ ] **Step 1: Écrire `packaging/vrestore_lanceur.py`** : point d'entrée gelé.

```python
import sys
from vrestore_gui.app import main
sys.exit(main())
```

- [ ] **Step 2: Écrire `packaging/vrestore.spec`** (mode dossier) :
  - `Analysis(['packaging/vrestore_lanceur.py'], ...)` avec `datas` plaçant **à l'identique de l'arborescence source** : `resources/ffmpeg/*` → `resources/ffmpeg`, `vrestore_gui/style.qss` → `vrestore_gui`, `licenses/*` → `licenses`, `LISEZMOI.txt` → `.` ; collecte PySide6 (`collect_all('PySide6')` ou hooks par défaut).
  - `EXE(... name='VRestore', console=False, icon='packaging/icone.ico')` puis `COLLECT(... name='VRestore')`.

- [ ] **Step 3: Fournir `packaging/icone.ico`** : une icône libre simple (placeholder si aucune fournie par l'utilisateur).

- [ ] **Step 4: Écrire `packaging/build.ps1`** : appelle `fetch-ffmpeg.ps1`, lance `pyinstaller packaging/vrestore.spec --noconfirm`, puis zippe `dist/VRestore/` vers `dist/VRestore-portable-<version>.zip` (version lue depuis `pyproject.toml`).

- [ ] **Step 5: Construire et vérifier**

Run: `pwsh packaging/build.ps1`
Expected (tout présent) :
  - `dist/VRestore/VRestore.exe` existe ;
  - `dist/VRestore/_internal/resources/ffmpeg/ffmpeg.exe` et `.../vrestore_gui/style.qss` existent (Review Focus : style bien collecté) ;
  - `dist/VRestore/_internal/resources/ffmpeg/ffmpeg.exe -version` fonctionne ;
  - `dist/VRestore-portable-<version>.zip` existe.

- [ ] **Step 6: Fumée manuelle** : lancer `dist/VRestore/VRestore.exe`, vérifier que la fenêtre « Restauration Vidéo » s'ouvre stylée, puis fermer. *(Intégration manuelle — Windows avec affichage.)*

- [ ] **Step 7: Commit**

```bash
git add packaging/vrestore_lanceur.py packaging/vrestore.spec packaging/icone.ico packaging/build.ps1
git commit -m "empaquetage: recette PyInstaller + ZIP portable"
```

---

### Task 5: Installateur Inno Setup français

**Files:**
- Create: `packaging/installateur.iss`
- Modify: `packaging/build.ps1`

**Interfaces:**
- Consumes : `dist/VRestore/` (Tâche 4), `licenses/` + `LISEZMOI.txt` (Tâches 2/3).
- Produces : `dist/RestaurationVideo-Setup-<version>.exe`.

- [ ] **Step 1: Écrire `packaging/installateur.iss`** :
  - `[Setup]` : `AppId` stable, `AppName=Restauration Vidéo`, `AppVersion` (depuis pyproject), `DefaultDirName={autopf}\Restauration Video`, `OutputBaseFilename=RestaurationVideo-Setup-<version>`, `Compression=lzma2`, `WizardStyle=modern`.
  - `[Languages]` : `french` (`compiler:Languages\French.isl`).
  - `[Files]` : `Source: "dist\VRestore\*"; Flags: recursesubdirs`.
  - `[Icons]` : raccourci menu Démarrer + bureau vers `VRestore.exe`.
  - **Consigne SmartScreen** : afficher sur une page d'accueil un message français (p. ex. via `[Messages] WelcomeLabel2` ou une page d'information) expliquant le clic « Informations complémentaires → Exécuter quand même » au premier lancement.
  - Désinstallateur automatique (fourni par Inno Setup).

- [ ] **Step 2: Étendre `packaging/build.ps1`** : après le ZIP, si `ISCC.exe` est disponible, compiler `installateur.iss` vers `dist/`. Sinon, avertir (sans échouer) que l'installateur est sauté faute d'Inno Setup.

- [ ] **Step 3: Compiler et vérifier**

Run: `pwsh packaging/build.ps1` (Inno Setup installé)
Expected: `dist/RestaurationVideo-Setup-<version>.exe` existe.

- [ ] **Step 4: Vérifier la consigne SmartScreen** (Review Focus)

Run: `grep -i "Exécuter quand même" packaging/installateur.iss`
Expected: la consigne française est présente dans le script de l'installateur.

- [ ] **Step 5: Installation manuelle** : exécuter le Setup, vérifier l'installation, le raccourci menu Démarrer qui lance l'app, puis la désinstallation propre. *(Intégration manuelle.)*

- [ ] **Step 6: Commit**

```bash
git add packaging/installateur.iss packaging/build.ps1
git commit -m "empaquetage: installateur Inno Setup francais"
```

---

## Clôture

- [ ] **Suite unitaire complète verte** : `QT_QPA_PLATFORM=offscreen python -m pytest -q` → tous passent, tests d'intégration désélectionnés.
- [ ] **Vérification d'intégration — chemin accentué** (Review Focus) : depuis le portable construit, analyser puis exporter une courte vidéo placée dans un dossier au nom accentué/avec espaces (p. ex. `…\Mes Vidéos\clip été.mp4`) ; un nouveau fichier `… (restauré).mp4` est produit, l'original intact.
- [ ] **Les deux livrables existent** : `dist/VRestore-portable-<version>.zip` et `dist/RestaurationVideo-Setup-<version>.exe`.
- [ ] Revue finale de toute la branche (relecteur frais si disponible), en portant une attention particulière à la section **Review Focus**.

## Notes de portée

- **Non couvert (reporté, par décision)** : signature de code / certificat, mises à jour automatiques, macOS/Linux, 32 bits, Microsoft Store.
- Les **étapes de construction et d'installation réelles** (Tâches 3–5, Clôture) exigent Windows x64 avec réseau (construction) et affichage (fumée) ; elles ne font pas partie de la suite unitaire hors-écran.
- `Sources/` (build GPL « shared ») reste pour le développement ; il n'est pas le binaire embarqué (lequel est un build **statique** récupéré par `fetch-ffmpeg.ps1`).
