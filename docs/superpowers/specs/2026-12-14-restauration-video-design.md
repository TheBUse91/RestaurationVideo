# Document de conception — Application de restauration vidéo fidèle

- **Date :** 2026-12-14
- **Statut :** ✅ validé le 2026-12-14
- **Nom de travail :** *à définir* (propositions : « ClairVidéo », « RestoNet », « VidéoClair »)
- **Dépôt :** `D:\Git_AppliAmeliorationVideo`

---

## 1. Intention et pourquoi

Donner à un **grand public sans aucune connaissance informatique** un moyen **simple et rassurant** de nettoyer et d'améliorer ses vidéos (souvenirs de famille, vieux films, enregistrements) **sans jamais les dénaturer**.

L'application suit toujours le même parcours en 3 temps :
1. **Analyse** automatique de la vidéo → verdict en langage courant : « peut-on l'améliorer, et comment ? »
2. **Choix** des améliorations proposées (image, couleur, son, stabilité…), avec aperçu avant/après.
3. **Export** dans le format choisi, chaque format étant expliqué simplement.

Un **assistant IA (LLM) optionnel** explique l'analyse et conseille les réglages en français. Il n'est jamais indispensable.

## 2. Objectifs / Non-objectifs / Anti-objectifs

### Objectifs
- Fonctionner sur **Windows 11** en priorité, et sur **tout PC** (même sans carte graphique dédiée).
- **Zéro jargon** : interface compréhensible par un débutant complet.
- **Restauration fidèle** : réparer le signal existant, jamais inventer de contenu.
- Livraison en **exécutable autonome** + **installateur en français**.
- N'utiliser que des ressources **libres de droits / licences permissives** (MIT, Apache, BSD, LGPL, licences FFmpeg).
- **Rester léger** : installateur de base sans modèle IA embarqué.

### Non-objectifs (hors de ce projet)
- Montage vidéo (coupe, titres, transitions, effets créatifs).
- Agrandissement / « passage en HD » par IA générative.
- Traitement par lots professionnel / ligne de commande.
- Édition multipiste audio avancée.

### Anti-objectifs (échec même si « ça marche »)
- **Modifier les personnages ou les paysages** (visages « embellis », détails inventés) → **INTERDIT**.
- Une interface qui perd un débutant (termes techniques, choix non expliqués).
- Une dépendance obligatoire à Internet ou à un compte pour utiliser le cœur de l'appli.
- Une installation qui échoue ou effraie l'utilisateur.

## 3. Contraintes

- **Fidélité absolue** : aucune opération générative. Toute opération qui *invente* du détail (super-résolution IA, interpolation de mouvement agressive, restauration de visages par GAN) est exclue.
- **Portabilité** : traitement réalisable sur CPU uniquement (FFmpeg). Pas de GPU requis.
- **Licences** : uniquement libres / permissives. FFmpeg utilisé en build LGPL quand c'est possible ; licences documentées dans le dépôt.
- **Aucun compte requis (principe du partenaire)** : aucune voie IA n'impose la création d'un compte ou d'une clé. Voie principale = modèle **local** ; voie en ligne = uniquement endpoints **sans clé**.
- **Sobriété IA** : si LLM en ligne, n'envoyer que le **résumé texte** de l'analyse (jamais la vidéo), pour minimiser les échanges.
- **Vie privée** : la vidéo ne quitte jamais le PC. En mode local, rien ne sort du PC du tout. L'éventuel endpoint en ligne ne reçoit que des métadonnées textuelles, et seulement si l'utilisateur l'active.

## 4. Utilisateur cible et parcours

**Cible :** personne non technique. Conséquences de conception :
- Un seul écran principal, progression guidée (étapes 1-2-3 visibles).
- Glisser-déposer d'un fichier, ou gros bouton « Ouvrir une vidéo ».
- Réglages en **mots** (« Léger », « Moyen ») et non en valeurs techniques.
- Toujours un **aperçu avant/après** avant d'appliquer.
- Messages d'erreur réécrits en langage humain.

**Parcours type :**
1. L'utilisateur ouvre une vidéo (glisser-déposer).
2. L'appli affiche les **propriétés** (durée, taille d'image, son, poids) + un **diagnostic** simple (« image un peu sombre », « son qui souffle », « caméra qui tremble »).
3. L'appli **propose** des améliorations cochables, chacune avec une phrase d'explication.
4. L'utilisateur clique « Aperçu », compare avant/après, ajuste l'intensité (Léger/Moyen).
5. L'utilisateur choisit un **format de sortie** (expliqué) et lance l'export avec barre de progression.
6. Fichier enregistré ; l'original n'est jamais écrasé.

## 5. Approches considérées (et choix)

### Fork principal — nature de l'amélioration (DÉCIDÉ)
- **A. Restauration fidèle** ✅ **CHOISI** — ne répare que le signal présent. Respecte l'anti-objectif, tourne sur tout PC.
- **B. Amélioration IA générative** ❌ écarté — agrandissement/HD qui invente du détail et peut retoucher les visages. Contraire à l'anti-objectif.

### Langage + interface (DÉCIDÉ — le partenaire a délégué ce choix)
- **Python + PySide6 (Qt)** ✅ **CHOISI** — écosystème idéal pour piloter FFmpeg et l'IA ; interface moderne ; **aperçu vidéo avant/après natif** (QtMultimedia) ; portable ; empaquetage Windows bien documenté.
- CustomTkinter (MIT) — écarté : plus léger mais trop limité pour l'aperçu vidéo et une UI riche.
- Electron (JS) — écarté : trop volumineux (« pas trop gros »).
- .NET/WinUI (C#) — écarté : excellent sous Windows mais écosystème FFmpeg/LLM moins direct, et moins portable.

### Moteur de restauration (DÉCIDÉ)
- **FFmpeg** ✅ — filtres libres et éprouvés, CPU, qualité maîtrisée.
- Modèles de restauration par deep learning — écartés pour le cœur (coût CPU, risque de dérive générative, poids). Réservés éventuellement à une évolution future, hors périmètre.

### Assistant LLM (DÉCIDÉ — optionnel, **sans compte**)
- **Principe du partenaire : aucun compte / aucune clé à créer.** Toute voie imposant une inscription chez un fournisseur est écartée.
- **Voie principale — local / hors-ligne** ✅ — petit modèle GGUF (ex. Qwen/Gemma/Phi-mini) via llama.cpp, **téléchargé à la demande** (sans compte), exécuté sur le PC. Fiable, privé, sans Internet.
- **Voie en ligne — uniquement points d'accès SANS clé** ✅ (optionnelle) — endpoints keyless (ex. Pollinations « classic », LLM7, OVHcloud, Kilo). Avantage : aucun téléchargement. Inconvénient assumé : **« au mieux »** — quotas serrés (ex. ~100 réponses/jour/IP), modèles limités, disponibilité non garantie, avec repli propre.
- **Base toujours disponible** ✅ — explications **pré-écrites**, sans LLM, sans compte, sans téléchargement.
- Fournisseurs à clé/compte (Gemini/Groq/OpenRouter) — **écartés par principe**.
- Embarquer le modèle dans l'exe — écarté (2–3 Go → « trop gros »).

### Livraison (DÉCIDÉ)
- **PyInstaller** (exe autonome, FFmpeg embarqué) **+ Inno Setup** (installateur FR). Chemin validé par des exemples existants (Persepolis).

## 6. Architecture / décisions techniques

```
┌─────────────────────────────────────────────┐
│  Interface PySide6 (Qt) — écran guidé 1·2·3   │
├─────────────────────────────────────────────┤
│  Noyau applicatif (Python)                    │
│   • Analyse (ffprobe + mesures FFmpeg)        │
│   • Moteur de restauration (FFmpeg)           │
│   • Gestion des exports / formats             │
│   • Assistant LLM (optionnel, abstrait)       │
├───────────────┬───────────────┬──────────────┤
│   FFmpeg       │  llama.cpp    │  API en ligne │
│  (embarqué)    │  (optionnel)  │  (optionnel)  │
└───────────────┴───────────────┴──────────────┘
```

- **Isolation du moteur** : une couche abstraite « opération de restauration » (débruitage, netteté…) → construit une commande FFmpeg. Testable sans IHM.
- **Assistant LLM derrière une interface commune** (`expliquer()`, `conseiller()`), avec 3 implémentations interchangeables : *aucun LLM* (textes pré-écrits), *en ligne*, *hors-ligne*. Le cœur ne dépend jamais d'un LLM.
- **Traitement en tâche de fond** (thread/QProcess) pour garder l'interface réactive + barre de progression.
- **Jamais d'écrasement** : export vers un nouveau fichier ; original préservé.

## 7. Fonctionnalités détaillées

### 7.1 Analyse
- **Propriétés** (ffprobe) : durée, résolution, images/seconde, codec, débit, présence/qualité du son, poids du fichier.
- **Mesures de qualité** (FFmpeg) : luminosité moyenne, estimation du bruit, netteté, niveau sonore, souffle/bruit de fond, détection de tremblement.
- **Diagnostic en langage courant** : traduction des mesures en phrases simples + suggestions d'amélioration pertinentes uniquement.

### 7.2 Améliorations proposées (toutes fidèles, réversibles, avec aperçu)
- **Image :** débruitage/anti-grain (`hqdn3d`/`nlmeans`) ; netteté douce (`unsharp`) ; stabilisation (`vidstab`) ; désentrelacement (`bwdif`).
- **Couleur/Lumière :** exposition (`eq`) ; balance des blancs (`colorbalance`/`curves`) ; contraste/saturation doux — **réglages bornés pour protéger les teintes de peau**.
- **Son :** réduction souffle/bruit (`afftdn`/`arnndn`) ; normalisation du volume (`loudnorm`) ; clarté des voix.
- **Fluidité :** correction de cadence prudente (`fps`) — pas d'interpolation inventée par défaut.
- Intensités : **Léger / Moyen** (pas de valeurs techniques exposées).

### 7.3 Formats d'export (chacun expliqué dans l'UI)
- **MP4 (H.264)** — « lisible partout » (par défaut).
- **MP4 (HEVC/H.265)** — « fichier plus léger, appareils récents ».
- **WebM (VP9)** — « format libre, pour le web ».
- **MKV** — « conteneur robuste, garde plusieurs pistes ».
- **Audio seul (MP3/AAC)** — « extraire le son ».
- Option « garder la qualité d'origine » (ré-encodage minimal).

### 7.4 Assistant IA (optionnel, **sans compte**)
- Désactivé par défaut ; activable dans un réglage simple. **Aucun compte ni clé à créer.**
- **Local (recommandé)** : proposition de télécharger un petit modèle une seule fois ; ensuite tout se passe sur le PC, hors ligne.
- **En ligne sans clé (optionnel)** : uniquement des points d'accès keyless ; on n'envoie que le résumé texte de l'analyse ; présenté comme « au mieux » (peut être limité/indisponible), avec repli vers les textes pré-écrits.
- **Sans IA** : explications pré-écrites toujours proposées, sans rien installer.
- Rôle : reformuler le diagnostic, répondre aux questions, recommander des réglages. **Jamais** de traitement vidéo.

### 7.5 Installateur (Inno Setup, français)
- Assistant pas-à-pas en français, langage accessible, explications à chaque étape.
- Choix du dossier, raccourci bureau, option « lancer après installation ».
- Écran final clair ; désinstallation propre.

## 8. Ce qui reste à la charge du constructeur / à décider

- **Nom définitif** de l'application et identité visuelle (icône, couleurs).
- Choix précis des **modèles/filtres** et calibrage des intensités « Léger/Moyen » (par expérimentation sur des vidéos réelles).
- **Modèle local** retenu (ex. Qwen/Gemma/Phi-mini) et source de téléchargement sûre.
- **Points d'accès keyless** retenus pour la voie en ligne optionnelle, avec repli propre s'ils sont indisponibles.
- Ergonomie fine de l'écran (maquette à valider séparément).
- Stratégie de tests (vidéos d'exemple libres de droits).

---

### Décisions déjà validées avec le partenaire
1. Restauration **fidèle** (option A).
2. LLM comme **« plus » optionnel** qui explique et conseille.
3. Choix techniques délégués à l'assistant (langage/empaquetage).
4. IA **sans compte** par principe : voie principale = modèle **local** ; voie en ligne = endpoints **sans clé** uniquement ; base = textes pré-écrits.
