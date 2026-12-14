def test_la_fenetre_se_cree_et_a_un_titre(qtbot):
    from vrestore_gui.app import creer_fenetre

    w = creer_fenetre()
    qtbot.addWidget(w)
    assert w.windowTitle()  # titre non vide
