# Restauration Vidéo

**Améliorez et restaurez vos vidéos — fidèlement, sans jamais rien inventer dans l'image ni le son.**

Restauration Vidéo est une application Windows **gratuite** pour redonner vie à vos vidéos anciennes, tremblantes, trop sombres ou au son parasité. Elle est conçue pour être simple : vous ouvrez une vidéo, l'application l'analyse et vous **propose** les corrections utiles, et vous obtenez un nouveau fichier amélioré.

> **Le principe, c'est la fidélité.** L'application ne fait **pas** d'« intelligence artificielle générative » : elle n'invente aucun détail, ne modifie ni les visages ni les décors, ne « réimagine » rien. Elle se contente de nettoyer et de corriger ce qui existe déjà. Votre vidéo reste **votre** vidéo.

---

## 📥 Télécharger l'application

Rendez-vous sur la page **[Releases](../../releases/latest)** et téléchargez l'un des deux fichiers :

| Fichier | Pour qui ? |
|---|---|
| **`RestaurationVideo-Setup-….exe`** | **La plupart des gens.** Un installateur classique : double-cliquez, suivez l'assistant, un raccourci apparaît dans le menu Démarrer. |
| **`VRestore-portable-….zip`** | Si vous ne voulez **rien installer** : décompressez le dossier et lancez `VRestore.exe`. |

> **⚠️ Au premier lancement, Windows peut afficher une fenêtre bleue « Windows a protégé votre PC ».**
> C'est **normal** pour une application récente qui n'a pas été signée par un éditeur payant — l'application est sûre.
> Cliquez sur **« Informations complémentaires »**, puis sur **« Exécuter quand même »**. Windows ne reposera plus la question.

Aucune connexion Internet n'est nécessaire pour utiliser l'application, et **vos vidéos ne quittent jamais votre ordinateur**.

---

## ✨ Ce que l'application sait corriger

Vous cochez ce dont vous avez besoin (l'application en pré-coche certaines après analyse) :

- **Stabiliser l'image** — réduit les tremblements d'une vidéo filmée à la main.
- **Réduire le bruit de l'image** — atténue le « grain » qui fourmille.
- **Désentrelacer** — corrige les « peignes » horizontaux des vieilles vidéos.
- **Éclaircir** une image trop sombre, en douceur.
- **Raviver les couleurs et le contraste**, sans les fausser.
- **Rendre l'image plus nette**.
- **Réduire le souffle / bruit de fond** du son.
- **Rendre les voix plus claires**.
- **Normaliser le volume** quand le son est trop faible.

À la fin, vous choisissez un format d'export, chacun **expliqué en français simple**. La vidéo restaurée est **toujours enregistrée dans un nouveau fichier** (par ex. `mon film (restauré).mp4`) : votre original reste intact.

---

## 🛠️ Les logiciels utilisés pour créer cette application

Tout repose sur des outils **libres et gratuits** :

| Outil | Rôle | Licence |
|---|---|---|
| **[Python](https://www.python.org/) 3.11+** | Langage de programmation de l'application | PSF (libre) |
| **[FFmpeg](https://ffmpeg.org/)** | Le moteur qui traite réellement l'image et le son | GPL |
| **[PySide6](https://doc.qt.io/qtforpython/) (Qt)** | L'interface graphique (fenêtres, boutons) | LGPL v3 |
| **[PyInstaller](https://pyinstaller.org/)** | Transforme le code en un `.exe` autonome | GPL (avec exception) |
| **[Inno Setup](https://jrsoftware.org/isinfo.php)** | Fabrique l'installateur Windows en français | Libre |
| **[pytest](https://pytest.org/)** | Vérifie automatiquement que tout fonctionne (tests) | MIT |

> **Pourquoi FFmpeg en version GPL ?** Certaines corrections (stabilisation, export en H.264/HEVC) nécessitent des composants disponibles uniquement dans la version GPL de FFmpeg. FFmpeg est appelé comme un **programme séparé** : le code de l'application reste donc sous sa propre licence. Les textes de licence complets sont inclus avec l'application (dossier `licenses`).

---

## 🧭 Comment cette application a été construite

L'application n'a pas été écrite d'un bloc : elle a été construite **par étapes**, chacune conçue, planifiée, programmée puis testée avant la suivante.

👉 **[Lire le détail complet des étapes de création](docs/COMMENT-CA-A-ETE-CONSTRUIT.md)**

En résumé :

1. **Le noyau** — le « moteur » qui analyse une vidéo et applique les corrections (sans interface).
2. **L'interface graphique** — les fenêtres que vous utilisez, pensées pour un débutant.
3. **L'empaquetage** — la transformation en application installable (le `.exe` et l'installateur).
4. **Les améliorations issues des tests réels** — en testant sur de vraies vidéos, on a renforcé la stabilisation et ajouté la détection automatique du tremblement.

Les documents de conception et les plans détaillés se trouvent dans [`docs/superpowers/`](docs/superpowers/).

---

## 👩‍💻 Pour les développeurs

```bash
py -3 -m venv .venv
.venv/Scripts/python -m pip install -e ".[gui,dev]"
.venv/Scripts/python -m pytest                 # tests rapides
.venv/Scripts/python -m pytest -m integration  # tests nécessitant FFmpeg
```

Pour reconstruire les livrables Windows (exe portable + installateur), voir [`packaging/README.md`](packaging/README.md).

---

## 📄 Licence

Le code de l'application est publié sous licence **MIT** (voir [`licenses/vrestore-LICENSE.txt`](licenses/vrestore-LICENSE.txt)). Les outils tiers embarqués (FFmpeg, Qt/PySide6) conservent leurs licences respectives, incluses avec l'application.
