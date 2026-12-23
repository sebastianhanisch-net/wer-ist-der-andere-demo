"""End-to-end-Rauchtest mit AppTest: Start, alle Verhalten, Regler an den Rändern, Schritt-Regler, ungelöste Fälle."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import wda_constants as C
import wda_daten as D

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_startet_ohne_fehler_und_ohne_warnung_zum_cache():
    at = _app()
    assert not at.error
    assert at.title[0].value == "🕵️ Wer ist der andere?"


@pytest.mark.parametrize("wahl", range(len(C.VERHALTEN)))
def test_jedes_verhalten_laesst_sich_waehlen(wahl):
    at = _app()
    at.sidebar.selectbox(key="verhalten_select").set_value(wahl).run()
    assert not at.exception, [str(e) for e in at.exception]


@pytest.mark.parametrize("lager", [C.LAGER_MIN, C.LAGER_MAX])
def test_lager_an_den_grenzen(lager):
    at = _app()
    at.sidebar.slider(key="lager_slider").set_value(lager).run()
    assert not at.exception


def test_schritt_regler_bis_zum_ende():
    at = _app()
    schritt = at.main.slider[0]
    assert schritt.value == 0
    schritt.set_value(int(schritt.max)).run()
    assert not at.exception


def test_ungeloester_fall_wird_gemeldet(daten):
    """Ein Fall, den der Filter nicht löst: Meldung in Verdikt und Kennzahl, Schritt-Regler bis Zug 30."""
    erg = daten["erg"]
    f, p = 0, C.PLANER.index("filter")
    for f, fam in enumerate(C.FAMILIEN):
        treffer = [(l, j) for l in range(30) for j in range(12) if erg[f, l, 3 * j, p] > C.HORIZONT and erg[f, l, 3 * j, 0] <= C.HORIZONT]
        if treffer:
            break
    assert treffer, "kein Fall gefunden"
    l, j = treffer[0]
    at = _app()
    at.sidebar.slider(key="lager_slider").set_value(C.TEST_LAGER[l]).run()
    at.sidebar.selectbox(key="verhalten_select").set_value(12 * f + j).run()
    assert not at.exception
    assert any("Der Filter" in w.value for w in at.warning)
    assert at.metric[0].value == "nicht in 30"
    at.main.slider[0].set_value(C.HORIZONT).run()
    assert not at.exception


def test_kennzahlen_entsprechen_den_eingefrorenen_verlaeufen(daten):
    at = _app()
    lager, (fam, j) = C.DEFAULT_LAGER, C.VERHALTEN[C.DEFAULT_VERHALTEN]
    for i, planer in enumerate(("filter", "bekannt", "steht")):
        v = D.verlauf(daten, lager, fam, j, planer)
        erwartet = str(v.schritte) if v.schritte <= C.HORIZONT else "nicht in 30"
        assert at.metric[i].value == erwartet


def test_reiter_ohne_liste_zeigt_beide_verdikte(zahlen):
    import wda_evaluation as E
    at = _app()
    texte = [b.value for b in list(at.success) + list(at.info) + list(at.warning)]
    for fam in C.FAMILIEN:
        assert E.verdict_ohne_liste(fam, zahlen["wegweiser"][fam], zahlen["ohne_liste"][fam])[1] in texte
        assert E.verdict_lohnt(fam, zahlen["lohnt"][fam])[1] in texte
