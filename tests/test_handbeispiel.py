"""Handbeispiel aus PLAN-02: 3×3-Lager, Regale auf den Feldern 0 und 1, eine Palette, vier Verhalten (Patrouille: dreht rechts oder links, jeden oder
jeden zweiten Schritt, schiebt nicht). Gerechnet mit Bruchzahlen und eigener Vorwärtssuche (tests/unabhaengig.py), verglichen mit dem Filter des
Kerns (`pn_agenten.Bayes`).

    Felder 0 1 2      # # .    # = Regal
           3 4 5      U . .    U = wir
           6 7 8      E P .    E = er (Blick nach links, steht auf dem Stellplatz 6), P = Palette
"""

from fractions import Fraction

import pn_agenten as pa
import pn_fremd as pf
import pm_welt as pw
from unabhaengig import Bild, verborgene
from wda_suche import Kontext

MITGLIEDER = [("P", regel, takt, False) for regel in ("rechts", "links") for takt in (1, 2)]
WAHR, M_WAHR = 1, 2                                   # dreht rechts, jeden zweiten Schritt; Blick links, in diesem Zug fährt er
NAMEN = ("oben", "unten", "links", "rechts", "warten")
BILD = Bild(3, 3, (0, 1), (6,))


class Klein(pf.Welt):
    """Das 3×3-Lager als Welt des Kerns."""

    def __init__(self):
        self.nummer, self.h, self.w, self.k = 0, 3, 3, 1
        self.lager = pw.Lager(3, 3, (0, 1), (6,))
        self._geometrie()
        self.d_frei = self._abstand_ohne_fremden()
        self.stationen, self._wege = [], {}


def anfang():
    hyp = {}
    for j, mit in enumerate(MITGLIEDER):
        for m in range(verborgene(mit)):
            hyp[(j, m)] = Fraction(1, 4 * verborgene(mit))
    return hyp


def restschritte(zustand, j):
    """Je Zug die Züge bis gelöst (100 = Sackgasse) mit eigener Vorwärtssuche."""
    aus = []
    for a in range(5):
        z2, fertig = BILD.schritt(MITGLIEDER[j], zustand, a)
        d = None if fertig else BILD.restzuege(MITGLIEDER[j], z2)
        aus.append(1 if fertig else (1 + d if d else 100))
    return aus


def lauf():
    zustand = (frozenset({7}), 3, 6, M_WAHR)
    hyp, spur = anfang(), []
    welt = Klein()
    idx = {f: i for i, f in enumerate(welt.frei)}
    filt = pa.Bayes(Kontext(welt, MITGLIEDER), _Nie(), 0.3)

    def x_von(z):
        return (welt.komb.index(tuple(sorted(idx[p] for p in z[0]))) * welt.F + idx[z[1]]) * welt.F + idx[z[2]]

    for t in range(30):
        paletten, r, s, m = zustand
        je = {q: restschritte((paletten, r, s, q[1]), q[0]) for q in hyp}
        werte = [sum(g * je[q][a] for q, g in hyp.items()) for a in range(5)]
        a = werte.index(min(werte))
        assert filt.zug(x_von(zustand), None) == a                        # Kern-Filter wählt denselben Zug
        spur.append(dict(zug=a, hyp=dict(hyp), je=je, werte=werte, lage=(min(paletten), r, s)))
        z2, fertig = BILD.schritt(MITGLIEDER[WAHR], zustand, a)
        if fertig:
            return t + 1, spur
        neu = {}
        for (j, mm), g in hyp.items():
            y, f = BILD.schritt(MITGLIEDER[j], (paletten, r, s, mm), a)
            if not f and (y[0], y[2]) == (z2[0], z2[2]):
                neu[(j, y[3])] = neu.get((j, y[3]), 0) + g
        summe = sum(neu.values())
        hyp = {q: g / summe for q, g in neu.items()}
        assert (WAHR, z2[3]) in hyp                                       # die wahre Möglichkeit bleibt
        filt.gesehen(x_von(zustand), a, x_von(z2))
        kern = {(j, int(mm)): float(g) for j, ms, gew in filt.hyp for mm, g in zip(ms, gew)}
        assert set(kern) == set(hyp) and all(abs(kern[q] - float(hyp[q])) < 1e-9 for q in hyp)
        zustand = z2
    return None, spur


class _Nie:
    """Zufallsquelle, die nie benutzt werden darf (im Beispiel wiederholt sich keine Lage)."""

    def ganz(self, hoch):
        raise AssertionError("es wurde gelost")

    u = ganz


def test_handbeispiel_wie_im_plan():
    assert len(anfang()) == 24 and anfang()[(0, 0)] == Fraction(1, 16) and anfang()[(1, 0)] == Fraction(1, 32)
    n, spur = lauf()
    assert n == 4
    assert BILD.restzuege(MITGLIEDER[WAHR], (frozenset({7}), 3, 6, M_WAHR)) == 4      # so viele wie mit bekanntem Verhalten
    assert [len(e["hyp"]) for e in spur] == [24, 4, 3, 1]
    assert [NAMEN[e["zug"]] for e in spur] == ["rechts", "rechts", "unten", "links"]
    e3 = spur[2]
    assert e3["lage"] == (7, 5, 3)                                       # Palette 7, wir 5, er 3
    kurz = ["rechts/1", "rechts/2", "links/1", "links/2"]
    assert {(kurz[q[0]], g) for q, g in e3["hyp"].items()} == {("rechts/2", Fraction(1, 4)), ("links/1", Fraction(1, 2)),
                                                               ("links/2", Fraction(1, 4))}
    assert {kurz[q[0]]: e3["je"][q] for q in e3["hyp"]} == {"links/1": [4, 4, 4, 4, 4], "rechts/2": [4, 2, 4, 3, 3], "links/2": [8, 2, 8, 3, 3]}
    assert e3["werte"] == [5, 3, 5, Fraction(7, 2), Fraction(7, 2)]
