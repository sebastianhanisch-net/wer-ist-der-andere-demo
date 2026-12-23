"""Die schnelle Rückwärtssuche liefert dasselbe wie die Suche des Kerns (`pn_fremd.suche_rueckwaerts`)."""

import numpy as np
import pytest

import pn_fremd as pf
from wda_suche import modell, rueck


@pytest.mark.parametrize("mitglied", [("steht",), pf.familie("P")[0], pf.familie("P")[11], pf.familie("A")[3]])
def test_schnelle_suche_gleich_kern(mitglied):
    welt = pf.Welt(10000)
    nach, fertig, d, M = welt.modell(mitglied)
    gueltig = np.repeat(welt.gueltig, M)
    assert np.array_equal(rueck(nach, fertig, gueltig), d)
    assert np.array_equal(modell(welt, mitglied)[2], d)
    assert np.array_equal(modell(welt, mitglied)[0], nach)
