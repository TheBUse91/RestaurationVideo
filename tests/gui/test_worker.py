def test_la_tache_emet_fini_avec_le_resultat(qtbot):
    from vrestore_gui.worker import Tache

    tache = Tache(lambda cb: "resultat")
    with qtbot.waitSignal(tache.fini, timeout=2000) as blocker:
        tache.run()
    assert blocker.args == ["resultat"]


def test_la_tache_emet_echoue_sur_exception(qtbot):
    from vrestore_gui.worker import Tache

    def plante(cb):
        raise RuntimeError("boum")

    tache = Tache(plante)
    with qtbot.waitSignal(tache.echoue, timeout=2000) as blocker:
        tache.run()
    assert "boum" in blocker.args[0]


def test_la_tache_transmet_la_progression(qtbot):
    from vrestore_gui.worker import Tache

    def travail(cb):
        cb(0.5)
        return "ok"

    tache = Tache(travail)
    with qtbot.waitSignal(tache.progression, timeout=2000) as blocker:
        tache.run()
    assert blocker.args == [0.5]
