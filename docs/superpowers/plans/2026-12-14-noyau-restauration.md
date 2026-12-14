# Noyau de restauration vidéo — Plan d'implémentation (plan 1/3)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fournir un noyau Python headless qui analyse une vidéo, en diagnostique les défauts en langage simple, applique des restaurations fidèles via FFmpeg, exporte dans plusieurs formats, et expose un assistant optionnel — le tout pilotable par une petite CLI.

**Architecture:** Paquet Python `vrestore` en couches pures + une couche d'exécution FFmpeg isolée. Les constructeurs de commandes (filtres, formats) sont des fonctions pures testables sans FFmpeg ; seule l'exécution réelle appelle le binaire. L'assistant est derrière une interface commune avec 3 implémentations interchangeables (pré-écrit / en ligne sans clé / local), le pré-écrit étant toujours disponible.

**Tech Stack:** Python 3.11+, FFmpeg/ffprobe (binaires externes), pytest. Aucune dépendance IA obligatoire. (PySide6 arrive au plan 2 ; empaquetage au plan 3.)

**Spec:** `docs/superpowers/specs/2026-12-14-restauration-video-design.md`

## Global Constraints

- **Python** : 3.11 minimum.
- **Fidélité (anti-objectif)** : aucune opération générative/inventive. Interdits : super-résolution IA, interpolation de mouvement (`minterpolate`), restauration de visages. Autorisé : filtres FFmpeg déterministes de réparation du signal.
- **Teintes de peau** : les gains couleur sont bornés — saturation ≤ 1.15, contraste ≤ 1.12.
- **Aucune réécriture de l'original** : l'export écrit toujours un **nouveau** fichier ; si le chemin existe, suffixer ` (restauré)`, puis ` (restauré 2)`, etc.
- **IA sans compte** : aucune implémentation n'exige d'inscription ni de clé. En ligne = endpoints **keyless** uniquement, avec repli automatique vers le pré-écrit.
- **Confidentialité** : la vidéo ne sort jamais du PC ; l'assistant en ligne ne reçoit que le résumé texte du diagnostic.
- **Langue** : tous les textes destinés à l'utilisateur sont en **français**.
- **Portabilité** : CPU uniquement, pas de GPU requis. Résolution du binaire FFmpeg : variable d'env `VRESTORE_FFMPEG` → binaire embarqué → `PATH`.
- **Paquet** : nom de travail `vrestore` (provisoire, changera avec le nom définitif de l'appli).

## Review Focus

Entrées/défaillances que la spec implique mais qu'aucune tâche n'exerce « naturellement » — les 5 plus susceptibles de gêner un utilisateur réel. Chaque ligne reçoit son test dans la tâche propriétaire (indiquée).

1. **Vidéo sans piste audio** → l'analyse et les opérations son ne doivent ni planter ni être proposées. *(Test → Tâche 2 et Tâche 4.)*
2. **Chemin avec espaces/accents/Unicode** (« Vidéos de famille.mp4 ») → commandes FFmpeg correctes sous Windows. *(Test → Tâche 7.)*
3. **Binaire FFmpeg absent** → erreur claire en français, pas de trace technique. *(Test → Tâche 1.)*
4. **Fichier de sortie déjà existant** → jamais d'écrasement, nom de repli automatique. *(Test → Tâche 7.)*
5. **Fichier illisible/non supporté** → message d'erreur simple, pas de crash. *(Test → Tâche 2.)*

---

## Task 1 : Couche d'exécution FFmpeg (`ffmpeg.py`)

**Files:**
- Create: `vrestore/__init__.py`, `vrestore/ffmpeg.py`, `pyproject.toml`
- Test: `tests/test_ffmpeg.py`, `tests/conftest.py`

**Interfaces:**
- Produces :
  - `resolve_binary(name: str) -> str` (name ∈ {"ffmpeg","ffprobe"}) ; lève `FFmpegIntrouvableError` (message FR) si absent.
  - `run_ffmpeg(args: list[str], total_duration_s: float | None = None, progress_cb: Callable[[float], None] | None = None) -> CompletedRun` ; `CompletedRun(returncode:int, stderr:str)`.
  - `parse_progress_line(line: str) -> float | None` (microsecondes → secondes depuis `out_time_us=`).

- [ ] **Step 1 : test d'échec**
```python
def test_parse_progress_line_extrait_les_secondes():
    assert parse_progress_line("out_time_us=1500000") == 1.5
    assert parse_progress_line("frame=12") is None

def test_resolve_binary_absent_leve_erreur_fr(monkeypatch):
    monkeypatch.setenv("VRESTORE_FFMPEG", r"C:\inexistant")
    monkeypatch.setattr("shutil.which", lambda n: None)
    with pytest.raises(FFmpegIntrouvableError) as e:
        resolve_binary("ffmpeg")
    assert "FFmpeg" in str(e.value) and "introuv" in str(e.value).lower()
```
- [ ] **Step 2 : lancer, vérifier l'échec** — `pytest tests/test_ffmpeg.py -v` → FAIL (noms non définis).
- [ ] **Step 3 : implémenter** `parse_progress_line`, `resolve_binary` (ordre env→embarqué `resources/ffmpeg/`→`shutil.which`), `run_ffmpeg` (subprocess avec `-progress pipe:1 -nostats`, lecture ligne à ligne, appel `progress_cb(sec/total)` borné à [0,1]).
- [ ] **Step 4 : vérifier le passage** — tests PASS.
- [ ] **Step 5 : commit** — `git add vrestore/ pyproject.toml tests/ && git commit -m "noyau: couche d'exécution FFmpeg + progression"`

---

## Task 2 : Analyse des propriétés (`probe.py`)

**Files:** Create `vrestore/probe.py` ; Test `tests/test_probe.py` ; fixtures `tests/fixtures/ffprobe_*.json`.

**Interfaces:**
- Consumes : `resolve_binary`, `run_ffmpeg` (Tâche 1).
- Produces :
  - `@dataclass VideoProperties(duration_s, width, height, fps, video_codec, container, size_bytes, bitrate_kbps: int|None, has_audio: bool, audio_codec: str|None)`.
  - `parse_ffprobe_json(data: dict, size_bytes: int) -> VideoProperties`.
  - `analyze_properties(path: str) -> VideoProperties` ; lève `FichierVideoInvalideError` (message FR) si ffprobe échoue.

- [ ] **Step 1 : test d'échec** (sur fixtures JSON, sans FFmpeg)
```python
def test_parse_video_avec_audio():
    p = parse_ffprobe_json(json.load(open("tests/fixtures/ffprobe_avec_audio.json")), 10_000_000)
    assert p.width == 640 and p.has_audio is True and p.audio_codec == "aac"
    assert round(p.fps, 2) == 25.0

def test_parse_video_sans_audio_has_audio_false():   # Review Focus #1
    p = parse_ffprobe_json(json.load(open("tests/fixtures/ffprobe_sans_audio.json")), 5_000_000)
    assert p.has_audio is False and p.audio_codec is None

def test_analyze_fichier_invalide_message_fr(monkeypatch):   # Review Focus #5
    monkeypatch.setattr("vrestore.probe._run_ffprobe", lambda path: (1, "moov atom not found"))
    with pytest.raises(FichierVideoInvalideError) as e:
        analyze_properties("casse.mp4")
    assert "lire" in str(e.value).lower()
```
- [ ] **Step 2 : FAIL.**
- [ ] **Step 3 : implémenter** le parsing (flux `video`/`audio` de `streams`, `fps` depuis `r_frame_rate` "num/den", durée depuis `format.duration`) et `analyze_properties` (appelle ffprobe `-print_format json -show_format -show_streams`).
- [ ] **Step 4 : PASS.**
- [ ] **Step 5 : commit** — `… -m "noyau: analyse des propriétés (ffprobe)"`

---

## Task 3 : Mesures de qualité (`metrics.py`)

**Files:** Create `vrestore/metrics.py` ; Test `tests/test_metrics.py` ; fixtures `tests/fixtures/stats_*.txt`.

**Interfaces:**
- Consumes : Tâche 1.
- Produces :
  - `@dataclass QualityMetrics(brightness_0_1, noise_estimate, sharpness, is_interlaced, shake_score, audio_rms_db: float|None, audio_noise_floor_db: float|None)`.
  - `parse_signalstats(text: str) -> tuple[float,float,float]` (luminosité, bruit, netteté).
  - `parse_idet(text: str) -> bool`, `parse_astats(text: str) -> tuple[float,float] | None`.
  - `measure_quality(path: str, has_audio: bool) -> QualityMetrics`.

- [ ] **Step 1 : test d'échec** (sur fixtures capturées, sans FFmpeg) : vérifie que luminosité ∈ [0,1], `is_interlaced` vrai sur fixture entrelacée, et que `measure_quality(path, has_audio=False)` laisse `audio_* = None` (Review Focus #1).
- [ ] **Step 2 : FAIL.**
- [ ] **Step 3 : implémenter** l'analyse via `ffmpeg -i IN -vf signalstats,idet -af astats -f null -` (son uniquement si `has_audio`), parsing des lignes `YAVG`, `idet` single/multi, `RMS_level`/`Noise_floor`.
- [ ] **Step 4 : PASS.**
- [ ] **Step 5 : commit** — `… -m "noyau: mesures de qualité image/son"`

---

## Task 4 : Diagnostic en langage simple (`diagnosis.py`)

**Files:** Create `vrestore/diagnosis.py` ; Test `tests/test_diagnosis.py`.

**Interfaces:**
- Consumes : `VideoProperties` (T2), `QualityMetrics` (T3), ids d'opérations (T5).
- Produces :
  - `@dataclass Finding(operation_id, titre_fr, explication_fr)`.
  - `@dataclass Diagnosis(properties, metrics, findings: list[Finding], resume_fr: str)` ; `has_improvements -> bool` (property).
  - `diagnose(props, metrics) -> Diagnosis` (table de seuils → findings pertinents uniquement).

- [ ] **Step 1 : test d'échec**
```python
def test_video_sombre_propose_exposition():
    d = diagnose(props_ok, metrics(brightness=0.18))
    assert "exposition" in [f.operation_id for f in d.findings]

def test_sans_audio_ne_propose_aucune_operation_son():   # Review Focus #1
    d = diagnose(props_sans_audio, metrics(audio_rms_db=None))
    assert all(not f.operation_id.startswith("son_") for f in d.findings)

def test_video_impeccable_aucune_amelioration():
    d = diagnose(props_ok, metrics_parfaites)
    assert d.has_improvements is False and "aucune" in d.resume_fr.lower()
```
- [ ] **Step 2 : FAIL.** → **Step 3 :** implémenter les seuils (sombre/clair, bruit, netteté, entrelacement, tremblement, souffle, volume) → findings FR. → **Step 4 : PASS.** → **Step 5 : commit** `… -m "noyau: diagnostic en langage simple"`.

---

## Task 5 : Catalogue d'opérations & filtergraph (`operations.py`)

**Files:** Create `vrestore/operations.py` ; Test `tests/test_operations.py`.

**Interfaces:**
- Produces :
  - `@dataclass Operation(id, label_fr, description_fr, kind: Literal["video","audio"], fragments: dict[str,str])` (clés `"leger"`,`"moyen"`).
  - `CATALOGUE: dict[str, Operation]`.
  - `build_filters(selection: list[tuple[str,str]]) -> tuple[list[str], list[str]]` → (filtres vidéo, filtres audio) dans l'ordre canonique.
  - `needs_two_pass(selection) -> bool` (vrai si stabilisation présente).

Valeurs figées (fidèles, bornées) :
```
debruitage_video  leger hqdn3d=1.5:1.5:6:6      moyen hqdn3d=4:4:9:9
nettete           leger unsharp=5:5:0.4:5:5:0.0 moyen unsharp=5:5:0.8:5:5:0.0
desentrelacement  (les deux) bwdif
contraste_couleur leger eq=contrast=1.05:saturation=1.05  moyen eq=contrast=1.12:saturation=1.15
exposition        leger eq=brightness=0.06     moyen eq=brightness=0.12
stabilisation     (deux passes) vidstabtransform=smoothing=10:zoom=0:crop=black (leger) / smoothing=30 (moyen)
son_debruitage    leger afftdn=nr=6            moyen afftdn=nr=12
son_volume        (les deux) loudnorm=I=-16:TP=-1.5:LRA=11
son_voix          (les deux) highpass=f=80,equalizer=f=3000:t=q:w=1:g=2
```

- [ ] **Step 1 : test d'échec**
```python
def test_ordre_canonique_video():
    v, a = build_filters([("nettete","leger"), ("debruitage_video","moyen")])
    assert v == ["hqdn3d=4:4:9:9", "unsharp=5:5:0.4:5:5:0.0"]   # débruitage avant netteté

def test_saturation_bornee():
    assert "saturation=1.15" in CATALOGUE["contraste_couleur"].fragments["moyen"]
    assert float(re.search(r"saturation=([\d.]+)", CATALOGUE["contraste_couleur"].fragments["moyen"])[1]) <= 1.15

def test_pas_de_minterpolate_dans_le_catalogue():   # anti-objectif
    assert all("minterpolate" not in f for op in CATALOGUE.values() for f in op.fragments.values())
```
- [ ] **Step 2 : FAIL.** → **Step 3 :** implémenter catalogue + `build_filters` (ordre : débruitage→désentrelacement→stabilisation→netteté→exposition→couleur ; audio : débruitage→voix→volume). → **Step 4 : PASS.** → **Step 5 : commit** `… -m "noyau: catalogue d'opérations fidèles"`.

> **Note — Fluidité / cadence (spec §7.2) :** volontairement **différée** à la phase de calibrage (design §8). Aucune interpolation de mouvement (anti-objectif). Une normalisation prudente à cadence constante (`-vsync cfr`) pourra être ajoutée une fois validée sur vidéos réelles, sans altérer le minutage perçu. Non incluse dans ce plan pour ne pas livrer un réglage non éprouvé.

---

## Task 6 : Formats d'export (`formats.py`)

**Files:** Create `vrestore/formats.py` ; Test `tests/test_formats.py`.

**Interfaces:**
- Produces :
  - `@dataclass ExportFormat(id, label_fr, explication_fr, extension, encode_args: list[str])`.
  - `FORMATS: dict[str, ExportFormat]` (ids : `mp4_h264`, `mp4_hevc`, `webm_vp9`, `mkv`, `qualite_max`, `audio_mp3`).
  - `format_default() -> str` → `"mp4_h264"`.

- [ ] **Step 1 : test d'échec** : `FORMATS["mp4_h264"].encode_args[:2] == ["-c:v","libx264"]` ; chaque format a une `explication_fr` non vide ; `FORMATS["audio_mp3"].extension == "mp3"` et ses args n'encodent pas de vidéo (`-vn`) ; `qualite_max` (spec §7.3 « garder la qualité d'origine ») encode en H.264 quasi sans perte (`-crf 16` ou mieux) et son `explication_fr` mentionne « qualité maximale ».
- [ ] **Step 2 : FAIL.** → **Step 3 :** implémenter la table. → **Step 4 : PASS.** → **Step 5 : commit** `… -m "noyau: formats d'export expliqués"`.

---

## Task 7 : Moteur de restauration (`restore.py`)

**Files:** Create `vrestore/restore.py` ; Test `tests/test_restore.py`.

**Interfaces:**
- Consumes : T1, T5 (`build_filters`,`needs_two_pass`), T6 (`FORMATS`).
- Produces :
  - `safe_output_path(base_dir, stem, extension) -> str` (évite l'écrasement : ` (restauré)`, ` (restauré 2)`…).
  - `build_restore_command(input_path, output_path, selection, fmt_id) -> list[str]` (pure).
  - `restore(input_path, selection, fmt_id, output_dir=None, progress_cb=None) -> str` (exécute, renvoie le chemin de sortie ; gère la 2ᵉ passe de stabilisation).

- [ ] **Step 1 : test d'échec** (pur + Review Focus #2 et #4)
```python
def test_commande_contient_filtres_et_encodage():
    cmd = build_restore_command("in.mp4","out.mp4",[("nettete","leger")],"mp4_h264")
    assert "-vf" in cmd and "unsharp=5:5:0.4:5:5:0.0" in cmd and "libx264" in cmd

def test_chemin_avec_accents_non_altere():   # Review Focus #2
    cmd = build_restore_command("C:/Vidéos de famille/Noël.mp4","out.mp4",[],"mp4_h264")
    assert "C:/Vidéos de famille/Noël.mp4" in cmd

def test_safe_output_path_evite_ecrasement(tmp_path):   # Review Focus #4
    (tmp_path/"film (restauré).mp4").write_text("x")
    p = safe_output_path(str(tmp_path), "film", "mp4")
    assert p.endswith("film (restauré 2).mp4")
```
- [ ] **Step 2 : FAIL.** → **Step 3 :** implémenter (filtres via `build_filters`, args via `FORMATS`, 2 passes si stabilisation, progression via `run_ffmpeg` avec la durée de T2). → **Step 4 : PASS.**
- [ ] **Step 6 : test d'intégration (optionnel, si FFmpeg présent)** : `@pytest.mark.integration` — générer une vidéo `testsrc`+`sine` 2 s, lancer `restore` avec débruitage+volume, vérifier que la sortie existe et est lisible par `analyze_properties`. Skippé si `resolve_binary` échoue.
- [ ] **Step 7 : commit** — `… -m "noyau: moteur de restauration + chemins sûrs"`

---

## Task 8 : Assistant optionnel (`assistant/`)

**Files:** Create `vrestore/assistant/__init__.py`, `base.py`, `prewritten.py`, `online.py`, `local.py` ; Test `tests/test_assistant.py`.

**Interfaces:**
- Consumes : `Diagnosis` (T4).
- Produces :
  - `class Assistant(Protocol)` : `disponible() -> bool` ; `expliquer(d: Diagnosis) -> str` ; `conseiller(d: Diagnosis, question: str | None) -> str`.
  - `PrewrittenAssistant` (toujours disponible ; génère le texte depuis les findings).
  - `OnlineKeylessAssistant(endpoint: str, repli: Assistant)` (POST texte-seul ; sur erreur/réseau → `repli`).
  - `LocalAssistant(model_path: str | None, repli: Assistant)` (llama.cpp si modèle présent, sinon → `repli`).
  - `resumer_pour_ia(d: Diagnosis) -> str` (résumé texte, **sans données personnelles ni chemins**).
  - `get_assistant(mode: Literal["aucun","local","en_ligne"], **cfg) -> Assistant`.

- [ ] **Step 1 : test d'échec**
```python
def test_prewritten_toujours_disponible_et_mentionne_les_defauts():
    a = PrewrittenAssistant()
    assert a.disponible() is True
    txt = a.expliquer(diag_sombre_bruite)
    assert "sombre" in txt.lower() and "bruit" in txt.lower()

def test_online_replie_sur_prewritten_si_reseau_ko():   # IA "au mieux"
    a = OnlineKeylessAssistant("http://x", repli=PrewrittenAssistant())
    a._poster = lambda payload: (_ for _ in ()).throw(ConnectionError())
    assert a.conseiller(diag_sombre_bruite, None)  # renvoie le repli, pas d'exception

def test_resume_ia_ne_contient_pas_le_chemin():   # confidentialité
    assert "C:" not in resumer_pour_ia(diag_avec_chemin)
```
- [ ] **Step 2 : FAIL.** → **Step 3 :** implémenter interface + 3 implémentations + fabrique + `resumer_pour_ia`. → **Step 4 : PASS.** → **Step 5 : commit** `… -m "noyau: assistant optionnel (pré-écrit/en ligne sans clé/local)"`.

---

## Task 9 : CLI minimale (`cli.py`)

**Files:** Create `vrestore/cli.py` ; Modify `pyproject.toml` (entry point `vrestore=vrestore.cli:main`) ; Test `tests/test_cli.py`.

**Interfaces:**
- Consumes : T2, T3, T4, T5, T6, T7.
- Produces : `main(argv: list[str] | None = None) -> int`. Sous-commandes : `analyser <fichier>` (affiche propriétés + diagnostic FR + opérations proposées) ; `restaurer <fichier> --operations id:intensite,… --format <id> [--sortie DIR]`.

- [ ] **Step 1 : test d'échec** : `main(["analyser","in.mp4"])` avec T2/T3/T4 monkeypatchés affiche le résumé FR et retourne 0 ; une opération inconnue retourne un code ≠ 0 avec message FR ; `main([])` affiche l'aide.
- [ ] **Step 2 : FAIL.** → **Step 3 :** implémenter (argparse, messages FR, barre de progression texte via `progress_cb`). → **Step 4 : PASS.**
- [ ] **Step 6 : test d'intégration (optionnel)** : `@pytest.mark.integration` — `restaurer` sur une vidéo `testsrc` générée, vérifier le fichier de sortie. → **Step 7 : commit** `… -m "noyau: CLI analyser/restaurer"`.

---

## Clôture

- [ ] Lancer toute la suite : `pytest -v` (+ `pytest -m integration` si FFmpeg présent). Tout vert.
- [ ] Le noyau est utilisable de bout en bout via la CLI → base prête pour le plan 2 (interface PySide6).
