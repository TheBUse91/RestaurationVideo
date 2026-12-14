# Interface PySide6 — Plan d'implémentation (plan 2/3)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Offrir une application de bureau moderne et intuitive (PySide6), utilisable par un débutant complet, qui guide en 3 temps — Ouvrir → Analyser/Choisir (avec aperçu avant/après) → Exporter — par-dessus le noyau `vrestore`.

**Architecture:** Le gros de la logique vit dans des unités **pures et testables** sans Qt : des *view-models* (traduction des résultats du noyau en textes et listes d'affichage) et un *présentateur* (machine d'états du parcours + orchestration via une interface « Moteur » injectable). La couche Qt (fenêtre, widgets, worker en arrière-plan) reste **fine** et câblée au présentateur. Le traitement long tourne hors du thread d'interface.

**Tech Stack:** Python 3.11+, PySide6 (Qt, LGPL), le noyau `vrestore` (plan 1), pytest + pytest-qt (tests en mode offscreen). FFmpeg via le noyau.

**Spec:** `docs/superpowers/specs/2026-12-14-restauration-video-design.md`

## Global Constraints

- **Public débutant** : zéro jargon ; gros boutons ; réglages en mots (« Léger »/« Moyen ») ; messages d'erreur en français clair ; parcours 1·2·3 visible.
- **Français** partout ; encodage UTF-8 (ne pas dépendre de la console Windows).
- **Fidélité** : l'UI n'expose que les opérations du catalogue du noyau ; aucune option générative.
- **Jamais écraser l'original** : l'export passe par `vrestore.restore` (qui garantit un nouveau fichier).
- **Réactivité** : analyse, aperçu et export s'exécutent hors du thread UI, avec barre de progression ; l'UI ne gèle jamais.
- **Sans Qt dans le noyau** : `vrestore` ne doit jamais importer PySide6. L'UI vit dans un paquet séparé `vrestore_gui`.
- **Portabilité** : fonctionne sans GPU. PySide6 est en LGPL (acceptable « libre »).
- **Nom de travail** : `vrestore_gui` (provisoire).

## Review Focus

1. **Fichier déposé qui n'est pas une vidéo** (image, .txt) → message clair, pas de plantage. *(Test → Tâche 3.)*
2. **L'utilisateur lance l'export sans rien cocher** → soit désactivé, soit ré-encodage simple assumé et expliqué. *(Test → Tâche 2 et Tâche 3.)*
3. **FFmpeg absent / erreur de traitement** → message français lisible dans l'UI, retour à un état réutilisable (pas d'UI bloquée). *(Test → Tâche 3.)*
4. **Vidéo sans défaut détecté** → l'UI dit « rien à améliorer » et propose quand même l'export (changement de format). *(Test → Tâche 2.)*
5. **Caractères accentués / Unicode dans les textes et chemins** → affichés correctement (UTF-8), jamais de mojibake ni d'exception. *(Test → Tâche 2.)*

---

## Task 1 : Dépendances + squelette lançable

**Files:**
- Modify: `pyproject.toml` (ajouter extra `gui` = PySide6 ; dev += pytest-qt)
- Create: `vrestore_gui/__init__.py`, `vrestore_gui/app.py`, `vrestore_gui/__main__.py`
- Test: `tests/gui/test_smoke.py`, `tests/gui/conftest.py`

**Interfaces:**
- Produces : `creer_application() -> QApplication` (idempotent) ; `creer_fenetre() -> QMainWindow` (fenêtre vide titrée) ; `main() -> int` (lance l'app).

- [ ] **Step 1 : test d'échec** (mode offscreen, via pytest-qt `qtbot`)
```python
def test_la_fenetre_se_cree_et_a_un_titre(qtbot):
    from vrestore_gui.app import creer_fenetre
    w = creer_fenetre()
    qtbot.addWidget(w)
    assert w.windowTitle()  # titre non vide
```
- [ ] **Step 2 : FAIL** — `QT_QPA_PLATFORM=offscreen pytest tests/gui/test_smoke.py` → ModuleNotFoundError / import PySide6.
- [ ] **Step 3 : installer PySide6 + pytest-qt** (`pip install -e ".[gui,dev]"`) et implémenter `app.py` (QApplication singleton, QMainWindow minimal), `__main__.py`. `conftest.py` force `QT_QPA_PLATFORM=offscreen`.
- [ ] **Step 4 : PASS.**
- [ ] **Step 5 : commit** — `git add pyproject.toml vrestore_gui/ tests/gui/ && git commit -m "ui: squelette PySide6 lançable"`

---

## Task 2 : View-models (traduction pour l'affichage)

**Files:** Create `vrestore_gui/viewmodels.py` ; Test `tests/gui/test_viewmodels.py`. (Aucun import Qt.)

**Interfaces:**
- Consumes : `Diagnosis`, `Finding` (noyau diagnosis), `VideoProperties`, `CATALOGUE` (operations), `FORMATS` (formats).
- Produces :
  - `@dataclass OperationChoix(id, label_fr, description_fr, kind, propose: bool, intensite: str)` — une ligne cochable (propose=True si le diagnostic l'a suggérée).
  - `@dataclass FormatChoix(id, label_fr, explication_fr)`.
  - `@dataclass AnalyseView(proprietes: list[tuple[str,str]], resume_fr: str, operations: list[OperationChoix], formats: list[FormatChoix])` — tout ce qu'il faut à la fenêtre pour afficher les panneaux 1·2·3.
  - `proprietes_lisibles(props) -> list[tuple[str,str]]` (ex. [("Taille d'image","640 × 480"), ("Durée","0 min 10 s"), ("Son","oui")]).
  - `operations_pour_ui(diag) -> list[OperationChoix]` (toutes les opérations du catalogue applicables à la vidéo — son exclu si pas d'audio —, pré-cochées si proposées, intensité par défaut « leger »).
  - `formats_pour_ui() -> list[FormatChoix]`.
  - `selection_depuis_ui(choix_coches: list[OperationChoix]) -> list[tuple[str,str]]`.
  - `analyse_view(diag) -> AnalyseView` (agrège les quatre précédents ; c'est ce que le présentateur transmet à `on_resultats`).

- [ ] **Step 1 : test d'échec**
```python
def test_proprietes_lisibles_formate_la_duree_et_le_son():
    rows = dict(proprietes_lisibles(mk_props(has_audio=False)))
    assert rows["Son"] == "non"
    assert "640" in rows["Taille d'image"]

def test_operations_pour_ui_precoche_les_suggestions_et_exclut_le_son_si_muet():  # Review Focus #4,#5
    diag = diagnose(mk_props(has_audio=False), mk_metrics(brightness=0.18))
    ops = operations_pour_ui(diag)
    expo = next(o for o in ops if o.id == "exposition")
    assert expo.propose is True
    assert all(o.kind != "audio" for o in ops)  # pas d'op son si pas de son

def test_selection_depuis_ui_mappe_id_et_intensite():
    choix = [OperationChoix("nettete","","","video",True,"moyen")]
    assert selection_depuis_ui(choix) == [("nettete","moyen")]

def test_selection_vide_est_autorisee():  # Review Focus #2 (export = simple ré-encodage)
    assert selection_depuis_ui([]) == []

def test_aucun_defaut_permet_quand_meme_l_export():  # Review Focus #4
    view = analyse_view(diagnose(mk_props(), mk_metrics()))  # métriques parfaites
    assert all(o.propose is False for o in view.operations)
    assert len(view.formats) >= 1  # l'export (changement de format) reste possible

def test_textes_accentues_preserves():  # Review Focus #5 (UTF-8, pas de mojibake)
    view = analyse_view(diagnose(mk_props(), mk_metrics(brightness=0.18)))
    assert "é" in view.resume_fr or "è" in view.resume_fr  # accents intacts
```
- [ ] **Step 2 : FAIL.** → **Step 3 :** implémenter (durée en « min/s », son oui/non, filtrage audio selon `props.has_audio`, pré-cochage depuis `diag.findings`, `analyse_view` agrège le tout). → **Step 4 : PASS.** → **Step 5 : commit** `… -m "ui: view-models d'affichage"`.

---

## Task 3 : Présentateur (machine d'états + orchestration)

**Files:** Create `vrestore_gui/presenter.py` ; Test `tests/gui/test_presenter.py`. (Aucun import Qt.)

**Interfaces:**
- Consumes : view-models (T2), et une interface `Moteur` (Protocol) : `analyser(path) -> Diagnosis` ; `restaurer(path, selection, fmt_id, progress_cb) -> str`. Le moteur réel enveloppe le noyau ; les tests injectent un faux.
- Produces :
  - `Etat` = Literal["vide","analyse","resultats","export","termine","erreur"].
  - `class Presenter` avec callbacks d'UI injectés (`on_etat_change`, `on_progress`, `on_erreur`, `on_resultats`, `on_termine`) et un `executeur` (fonction qui lance une tâche en arrière-plan ; en test, synchrone).
  - `ouvrir(path)` → lance l'analyse → `on_resultats(AnalyseView)` ou `on_erreur(msg_fr)`.
  - `exporter(selection, fmt_id, dossier)` → lance la restauration → `on_termine(chemin)` / `on_erreur`.
  - `etat` courant.

- [ ] **Step 1 : test d'échec** (faux Moteur, exécuteur synchrone)
```python
def test_ouvrir_un_fichier_valide_passe_en_resultats():
    p = Presenter(moteur=FauxMoteur(diag=mk_diag()), executeur=synchrone)
    p.ouvrir("video.mp4")
    assert p.etat == "resultats"

def test_erreur_d_analyse_passe_en_erreur_avec_message_fr():  # Review Focus #1,#3
    p = Presenter(moteur=FauxMoteur(erreur=FichierVideoInvalideError("Impossible de lire cette vidéo")), executeur=synchrone)
    msgs = []
    p.on_erreur = msgs.append
    p.ouvrir("photo.jpg")
    assert p.etat == "erreur" and "lire" in msgs[0].lower()

def test_apres_erreur_on_peut_rouvrir_un_fichier():  # Review Focus #3 (UI non bloquée)
    p = Presenter(moteur=FauxMoteur(erreur=RuntimeError("x")), executeur=synchrone)
    p.ouvrir("casse.mp4")
    p.moteur = FauxMoteur(diag=mk_diag())
    p.ouvrir("ok.mp4")
    assert p.etat == "resultats"
```
- [ ] **Step 2 : FAIL.** → **Step 3 :** implémenter la machine d'états, la capture des exceptions du noyau en messages FR, le retour à un état réutilisable après erreur. → **Step 4 : PASS.** → **Step 5 : commit** `… -m "ui: présentateur et machine d'états"`.

---

## Task 4 : Extension du noyau — aperçu avant/après (image)

**Files:** Create `vrestore/preview.py` ; Test `tests/test_preview.py`. (Dans le noyau, pas d'import Qt.)

**Interfaces:**
- Consumes : `build_filters` (operations), `run_ffmpeg`/`resolve_binary` (ffmpeg).
- Produces :
  - `build_preview_command(input_path, output_png, selection, at_second) -> list[str]` (extrait **une image** à `at_second`, filtres appliqués ou non ; pur).
  - `extraire_apercu(input_path, selection, at_second=None) -> tuple[str,str]` → (image_avant_png, image_apres_png) dans un dossier temporaire ; `at_second` par défaut = milieu de la vidéo.

- [ ] **Step 1 : test d'échec**
```python
def test_commande_apercu_extrait_une_image_filtree():
    cmd = build_preview_command("in.mp4","out.png",[("nettete","leger")], 3.0)
    assert "-ss" in cmd and "3" in " ".join(cmd)
    assert "-frames:v" in cmd and "unsharp=5:5:0.4:5:5:0.0" in cmd
    assert cmd[-1] == "out.png"

def test_commande_apercu_sans_filtre_ne_met_pas_de_vf():
    cmd = build_preview_command("in.mp4","out.png", [], 1.0)
    assert "-vf" not in cmd
```
- [ ] **Step 2 : FAIL.** → **Step 3 :** implémenter (`-ss <t> -i <in> -frames:v 1 -update 1 <png>` + `-vf` si filtres vidéo). `extraire_apercu` génère les 2 images. → **Step 4 : PASS.**
- [ ] **Step 6 : test d'intégration (optionnel, si FFmpeg présent)** `@pytest.mark.integration` — sur une vidéo `testsrc`, `extraire_apercu` produit 2 PNG existants et non vides. → **Step 7 : commit** `… -m "noyau: aperçu avant/après (image)"`.

---

## Task 5 : Worker Qt (traitement en arrière-plan)

**Files:** Create `vrestore_gui/worker.py` ; Test `tests/gui/test_worker.py` (pytest-qt).

**Interfaces:**
- Consumes : le `Moteur` réel (enveloppe noyau).
- Produces :
  - `class Tache(QObject)` avec signaux `progression(float)`, `fini(object)`, `echoue(str)` ; méthode `run()` exécutée dans un `QThread`.
  - `lancer_en_arriere_plan(fn, on_progress, on_fini, on_echec) -> QThread` (utilitaire réutilisé par le présentateur côté UI).

- [ ] **Step 1 : test d'échec** (pytest-qt `qtbot.waitSignal`)
```python
def test_la_tache_emet_fini_avec_le_resultat(qtbot):
    tache = Tache(lambda cb: "resultat")
    with qtbot.waitSignal(tache.fini, timeout=2000) as blocker:
        tache.run()
    assert blocker.args == ["resultat"]

def test_la_tache_emet_echoue_sur_exception(qtbot):
    tache = Tache(lambda cb: (_ for _ in ()).throw(RuntimeError("boum")))
    with qtbot.waitSignal(tache.echoue, timeout=2000):
        tache.run()
```
- [ ] **Step 2 : FAIL.** → **Step 3 :** implémenter Tache/QThread + utilitaire ; capture d'exception → signal `echoue(str)` en français. → **Step 4 : PASS.** → **Step 5 : commit** `… -m "ui: worker Qt en arrière-plan"`.

---

## Task 6 : Fenêtre principale — parcours guidé 1·2·3

**Files:** Create `vrestore_gui/main_window.py` ; Modify `vrestore_gui/app.py` (utiliser MainWindow) ; Test `tests/gui/test_main_window.py` (pytest-qt, offscreen).

**Interfaces:**
- Consumes : `Presenter` (T3), view-models (T2), worker (T5), `extraire_apercu` (T4), `creer_application` (T1).
- Produces : `class MainWindow(QMainWindow)` avec :
  - zone **Ouvrir** (bouton + glisser-déposer) ;
  - panneau **1 Analyse** (propriétés lisibles + résumé + explications pré-écrites du noyau) ;
  - panneau **2 Améliorations** (cases à cocher depuis `operations_pour_ui`, choix d'intensité, bouton **Aperçu**) ;
  - panneau **3 Export** (choix de format expliqué + bouton Exporter + barre de progression) ;
  - `charger_fichier(path)` (appelle `presenter.ouvrir`) ; les panneaux 2/3 se dévoilent après l'analyse.

- [ ] **Step 1 : test d'échec** (offscreen ; Presenter avec faux Moteur injecté)
```python
def test_charger_un_fichier_affiche_les_ameliorations(qtbot):
    w = MainWindow(presenter=Presenter(moteur=FauxMoteur(diag=mk_diag()), executeur=synchrone))
    qtbot.addWidget(w)
    w.charger_fichier("video.mp4")
    assert w.panneau_ameliorations.isVisible()
    assert w.liste_ameliorations.count() >= 1

def test_message_d_erreur_affiche_dans_l_ui(qtbot):  # Review Focus #1,#3
    w = MainWindow(presenter=Presenter(moteur=FauxMoteur(erreur=FichierVideoInvalideError("Impossible de lire cette vidéo")), executeur=synchrone))
    qtbot.addWidget(w)
    w.charger_fichier("photo.jpg")
    assert "lire" in w.label_erreur.text().lower()
```
- [ ] **Step 2 : FAIL.** → **Step 3 :** implémenter les widgets et le câblage au présentateur (dévoilement progressif, barre de progression reliée au worker, bouton Aperçu → `extraire_apercu` → 2 vignettes). Export via `presenter.exporter`. → **Step 4 : PASS.** → **Step 5 : commit** `… -m "ui: fenêtre principale, parcours guidé 1·2·3"`.

---

## Task 7 : Style moderne + accessibilité + lancement réel

**Files:** Create `vrestore_gui/style.qss` ; Modify `vrestore_gui/app.py` (charger le style) ; Test `tests/gui/test_style.py`.

**Interfaces:**
- Produces : `appliquer_style(app: QApplication) -> None` (charge le QSS embarqué) ; thème clair moderne, grandes cibles, contrastes lisibles.

- [ ] **Step 1 : test d'échec** : `appliquer_style` rend `app.styleSheet()` non vide et le fichier `style.qss` existe et contient des règles (`QPushButton`).
- [ ] **Step 2 : FAIL.** → **Step 3 :** écrire le QSS (couleurs douces, coins arrondis, boutons larges) et `appliquer_style`. → **Step 4 : PASS.**
- [ ] **Step 6 : vérification réelle (manuelle)** : lancer `python -m vrestore_gui` avec `VRESTORE_FFMPEG` réglé, ouvrir une vidéo de test, vérifier le parcours et faire une capture d'écran. → **Step 7 : commit** `… -m "ui: style moderne et accessibilité"`.

---

## Clôture

- [ ] Suite complète : `QT_QPA_PLATFORM=offscreen pytest -q` (+ `pytest -m integration` si FFmpeg présent). Tout vert.
- [ ] Lancement réel de l'application vérifié (Tâche 7, step 6).
- [ ] Base prête pour le plan 3 (empaquetage exécutable + installateur).

## Notes de portée (hors plan 2, à prévoir plus tard)
- **Assistant IA conversationnel** : la fenêtre affiche déjà les explications pré-écrites du noyau. Le panneau de dialogue avec choix du mode (local à télécharger / en ligne sans clé) et la configuration associée sont **reportés** (petit plan dédié ou intégration au plan 3).
- **Aperçu** : réalisé par comparaison d'**images fixes** avant/après (plus simple et clair qu'un double lecteur vidéo pour un débutant).
