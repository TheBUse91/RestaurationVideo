import os

import vrestore_gui


def test_appliquer_style_remplit_la_feuille_de_style(qtbot):
    from vrestore_gui.app import appliquer_style, creer_application

    app = creer_application()
    appliquer_style(app)
    assert app.styleSheet().strip()


def test_le_fichier_qss_existe_et_contient_des_regles():
    chemin = os.path.join(os.path.dirname(vrestore_gui.__file__), "style.qss")
    assert os.path.exists(chemin)
    with open(chemin, encoding="utf-8") as f:
        contenu = f.read()
    assert "QPushButton" in contenu
