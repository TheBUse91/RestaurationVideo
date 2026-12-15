"""Tests de l'assistant de chemins conscient du bundle (mode gelé)."""
import os
import sys

from vrestore.paths import bundle_root, resource_path
from vrestore.ffmpeg import resolve_binary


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
    attendu = os.path.normpath(
        os.path.join(bundle_root(), "resources", "ffmpeg", "ffmpeg.exe")
    )
    assert resource_path("resources", "ffmpeg", "ffmpeg.exe") == attendu


def test_resource_path_accents_et_espaces(monkeypatch, tmp_path):
    base = tmp_path / "José" / "Mes Vidéos"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(base), raising=False)
    assert resource_path("resources", "ffmpeg", "ffmpeg.exe") == os.path.normpath(
        str(base / "resources" / "ffmpeg" / "ffmpeg.exe")
    )


def test_resolve_binary_prend_lembarque_quand_gele(monkeypatch, tmp_path):
    monkeypatch.delenv("VRESTORE_FFMPEG", raising=False)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    nom = "ffmpeg" + (".exe" if os.name == "nt" else "")
    binaire = tmp_path / "resources" / "ffmpeg" / nom
    binaire.parent.mkdir(parents=True)
    binaire.write_text("x")
    assert resolve_binary("ffmpeg") == str(binaire)


def test_resolve_binary_env_reste_prioritaire(monkeypatch, tmp_path):
    nom = "ffmpeg" + (".exe" if os.name == "nt" else "")
    binaire = tmp_path / nom
    binaire.write_text("x")
    monkeypatch.setenv("VRESTORE_FFMPEG", str(tmp_path))
    assert resolve_binary("ffmpeg") == str(binaire)


def test_appliquer_style_tolere_fichier_absent(monkeypatch):
    # Un style introuvable (erreur d'empaquetage) ne doit pas lever.
    from vrestore_gui import app

    monkeypatch.setattr(app, "resource_path", lambda *p: "chemin/inexistant.qss")

    class FakeApp:
        def setStyleSheet(self, _):
            raise AssertionError("ne devrait pas être appelé")

    app.appliquer_style(FakeApp())  # ne lève pas
