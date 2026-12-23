"""Layout (DEMO-PLAYBOOK §2): fester Kopf, genau die zwei Regler in der Seitenleiste, keine Presets."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

import wda_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value


def test_seitenleiste_hat_genau_die_zwei_regler_aus_setting_specs():
    at = _app()
    schluessel = {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
    assert schluessel == set(P.SETTING_SPECS)
    assert not list(at.sidebar.button)


def test_reiter_und_expander():
    at = _app()
    assert [t.label for t in at.tabs] == ["🕵️ Mit Liste", "📋 Ohne Liste"]
    titel = [e.label for e in at.expander]
    assert "So funktioniert Wer ist der andere?" in titel and "📐 Mathematische Formulierung" in titel
