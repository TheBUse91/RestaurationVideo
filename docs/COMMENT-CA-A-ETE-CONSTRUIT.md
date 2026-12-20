# Comment cette application a été construite

Ce document raconte **toutes les étapes** qui ont mené à l'application Restauration Vidéo, pour que n'importe qui — même sans connaissances techniques — comprenne comment on passe d'une idée à un logiciel installable.

---

## 1. Les règles fixées dès le départ

Avant d'écrire la moindre ligne, on a défini ce que l'application **devait** et ne **devait pas** être :

- **Restauration fidèle** : améliorer sans jamais inventer. Pas d'« IA générative », pas de modification des visages ou des décors.
- **Gratuite et libre** : uniquement des outils aux licences permissives, rien à payer.
- **Fonctionne sur n'importe quel PC** (principalement Windows 11), sans dépendance compliquée.
- **Interface pour débutant** : tout expliqué en français simple.
- **Installable facilement** : un `.exe` autonome et un installateur Windows.
- Un assistant d'aide par IA resté **optionnel** et **sans création de compte**.

Ces règles ont servi de boussole à chaque décision.

---

## 2. La méthode : par petites étapes, testées à chaque fois

Plutôt que de tout écrire d'un coup, chaque partie a suivi le même cycle :

1. **Réflexion (brainstorming)** — clarifier le besoin et les choix possibles.
2. **Conception (design)** — un document écrit décrivant la solution retenue et pourquoi.
3. **Plan** — découper le travail en petites tâches vérifiables.
4. **Programmation guidée par les tests (TDD)** — pour chaque fonctionnalité, on écrit d'abord un **test** qui échoue, puis le code qui le fait réussir. Ainsi, rien n'est considéré comme « fait » tant que ce n'est pas prouvé.
5. **Relecture** — une vérification finale avant d'intégrer le travail.

> Le développement a été réalisé **en binôme avec l'assistant Claude Code** (c'est pourquoi les commits portent la mention `Co-Authored-By: Claude`). La méthode ci-dessus, et les tests automatiques, garantissent que chaque étape est maîtrisée et reproductible.

Tous les documents de conception et les plans détaillés sont consultables dans le dossier [`docs/superpowers/`](superpowers/).

---

## 3. Étape A — Le noyau (le « moteur »)

📄 Conception : [`docs/superpowers/specs/2026-12-14-restauration-video-design.md`](superpowers/specs/2026-12-14-restauration-video-design.md)
📋 Plan : [`docs/superpowers/plans/2026-12-14-noyau-restauration.md`](superpowers/plans/2026-12-14-noyau-restauration.md)

Le noyau est la partie invisible qui fait le vrai travail, **sans interface**. Il sait :

- **analyser** une vidéo (luminosité, bruit, entrelacement, mouvement, niveaux sonores) ;
- **diagnostiquer** les défauts et **proposer** les corrections adaptées, en français ;
- **appliquer** les corrections grâce à FFmpeg, dans un ordre réfléchi ;
- **exporter** dans plusieurs formats, chacun expliqué.

Le moteur utilise uniquement des traitements **déterministes** de FFmpeg (débruitage, stabilisation, désentrelacement, ajustements d'image et de son) — jamais de génération d'images.

---

## 4. Étape B — L'interface graphique

📋 Plan : [`docs/superpowers/plans/2026-12-14-interface-pyside6.md`](superpowers/plans/2026-12-14-interface-pyside6.md)

Par-dessus le noyau, on a ajouté les **fenêtres** que vous utilisez, construites avec **PySide6 (Qt)**. L'interface a été pensée pour un débutant :

- on ouvre une vidéo, l'application l'analyse et affiche ses propriétés ;
- elle présente ses **suggestions** sous forme de cases à cocher claires ;
- on choisit une **intensité** (léger / moyen) et un **format de sortie** expliqué ;
- une barre de progression suit le traitement, et l'original n'est jamais écrasé.

---

## 5. Étape C — L'empaquetage et l'installateur

📄 Conception : [`docs/superpowers/specs/2026-12-14-empaquetage-installateur-design.md`](superpowers/specs/2026-12-14-empaquetage-installateur-design.md)
📋 Plan : [`docs/superpowers/plans/2026-12-14-empaquetage-installateur.md`](superpowers/plans/2026-12-14-empaquetage-installateur.md)

Transformer du code en une application que l'on peut **simplement installer** :

- **PyInstaller** rassemble le code, Python et toutes les dépendances dans un dossier autonome, avec un `VRestore.exe`.
- **FFmpeg (version GPL)** est embarqué pour que l'utilisateur n'ait rien d'autre à installer.
- On produit deux livrables : un **ZIP portable** et un **installateur Windows en français** fabriqué avec **Inno Setup**.
- L'installateur prévient, dès l'accueil, de l'avertissement bleu de Windows (application non signée) et explique comment passer outre.

---

## 6. Étape D — Les améliorations issues des tests réels

Une fois l'application utilisable, elle a été testée sur de **vraies vidéos**. Ces essais ont révélé des points à améliorer, corrigés ensuite :

- **Stabilisation renforcée** : le réglage d'origine corrigeait trop peu les tremblements et laissait des « sauts » d'image (bords noirs). On a renforcé le lissage et ajouté un léger zoom automatique pour supprimer ces bords.
- **Détection automatique du tremblement** : au départ, une vidéo très tremblante n'était pas signalée. L'application mesure désormais le mouvement et **propose la stabilisation** quand c'est utile — comme elle le fait déjà pour le bruit ou le son.

Ces corrections illustrent l'intérêt des tests sur cas réels : ils transforment une impression (« ça tremble encore ») en amélioration concrète et vérifiée.

---

## 7. Comment la qualité est garantie

- **Tests automatiques** (pytest) : à chaque modification, une série de tests vérifie que le comportement reste correct.
- **Petits commits** : chaque étape est enregistrée séparément dans l'historique Git, ce qui rend le travail traçable.
- **Fidélité vérifiée** : un test garde même la trace de l'anti-objectif — s'assurer qu'aucun traitement « inventant » des images ne se glisse dans l'application.

---

## En bref

De l'idée à l'installateur, l'application a été construite **étape par étape, en prouvant chaque fois que ça marche**, avec des outils entièrement libres, et une règle qui n'a jamais changé : **améliorer sans trahir** la vidéo d'origine.
