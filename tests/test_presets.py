"""Permalink: Werte aus der Adresszeile, begrenzt auf die Reglergrenzen; Unsinn wird ignoriert."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

import wda_constants as C

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _app(**query):
    at = AppTest.from_file(APP, default_timeout=300)
    for k, v in query.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _werte(at):
    return at.sidebar.slider(key="lager_slider").value, at.sidebar.selectbox(key="verhalten_select").value


def test_ohne_adresse_gilt_die_voreinstellung():
    assert _werte(_app()) == (C.DEFAULT_LAGER, C.DEFAULT_VERHALTEN)


def test_adresse_wird_uebernommen():
    assert _werte(_app(lager="10017", verhalten="14")) == (10017, 14)


def test_adresse_wird_begrenzt_und_unsinn_ignoriert():
    assert _werte(_app(lager="5", verhalten="999")) == (C.LAGER_MIN, len(C.VERHALTEN) - 1)
    assert _werte(_app(lager="abc", verhalten="-3")) == (C.DEFAULT_LAGER, 0)
