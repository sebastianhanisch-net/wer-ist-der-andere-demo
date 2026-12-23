"""Orakel mit anderem Rechenweg (tests/unabhaengig.py: eigene Geometrie, eigene Regeln, eigene Suche, Bruchzahlen).

1. Regeln des anderen gegen die Übergangstabellen des Kerns (beide Familien, alle zwölf Verhalten).
2. Züge bis gelöst bei bekanntem Verhalten: eingefrorenes Ergebnis gegen eigene Vorwärtssuche.
3. Gewichte des Filters in den eingefrorenen Verläufen gegen das Auszählen aller Anfangsmöglichkeiten.
4. Zugwahl des Filters (QMDP) auf 3×3-Zufallslagern gegen eine eigene Rechnung mit Bruchzahlen.
5. Zählen und Wertiteration („geraten“, „gezählt“) auf 3×3-Lagern gegen eine eigene, skalare Rechnung."""

import random
from fractions import Fraction
from itertools import combinations

import numpy as np
import pytest

import pm_welt as pw
import pn_agenten as pa
import pn_fremd as pf
import wda_constants as C
import wda_daten as D
import wda_fall as F
from unabhaengig import Bild, als_zustand, bild_von, verborgene
from wda_suche import Kontext
from wda_zaehlen import Planraum, Zuschauen, geraten, wahrscheinlichkeiten

H = C.HORIZONT


# ------------------------------------------------------------------ 1. Regeln

@pytest.mark.parametrize("fam,nummer", [("P", 10000), ("A", 10000), ("P", 10013), ("A", 10021)])
def test_regeln_gegen_tabellen_des_kerns(fam, nummer):
    welt = pf.Welt(nummer)
    bild, rng = bild_von(welt), random.Random(nummer)
    idx = {frozenset(welt.frei[i] for i in c): n for n, c in enumerate(welt.komb)}
    ort = {f: i for i, f in enumerate(welt.frei)}
    gueltig = np.flatnonzero(welt.gueltig)
    for mitglied in pf.familie(fam):
        fx, M = welt.fremd(mitglied)
        assert M == verborgene(mitglied)
        for _ in range(120):
            x, m, a = int(gueltig[rng.randrange(len(gueltig))]), rng.randrange(M), rng.randrange(5)
            c, r, s = int(welt.gc[x]), int(welt.gr[x]), int(welt.gs[x])
            zustand = als_zustand(welt, c, r, s, m)
            (pal, r2, s2, m2), fertig = bild.schritt(mitglied, zustand, a)
            assert bool(welt.fertig[x, a]) == fertig
            if fertig:
                continue
            soll = ((idx[pal] * welt.F + ort[r2]) * welt.F + ort[s2]) * M + m2
            assert int(fx[int(welt.mitte[x, a]) * M + m]) == soll, (mitglied, zustand, a)
            assert s2 != r2 and r2 not in pal and s2 not in pal


# ------------------------------------------------------------------ 2. Verhalten bekannt

def _start(nummer, fam, j):
    """Startzustand der ersten Aufgabe des Verhaltens j (Ziehung des Kerns) als Zustand mit Feldnummern."""
    welt = pf.Welt(nummer)

    class Liste:
        mitglieder, w = pf.familie(fam), welt

    ep = F.aufgaben(Liste(), nummer)[j * C.JE_VERHALTEN]
    assert ep[0] == j
    return welt, als_zustand(welt, *ep[1:])


@pytest.mark.parametrize("fam", C.FAMILIEN)
@pytest.mark.parametrize("nummer", [10000, 10011])
def test_bekanntes_verhalten_gegen_vorwaertssuche(daten, fam, nummer):
    for j, mitglied in enumerate(pf.familie(fam)):
        welt, start = _start(nummer, fam, j)
        v = D.verlauf(daten, nummer, fam, j, "bekannt")
        assert v.zustaende[0] == tuple(sorted(start[0])) + (start[1], start[2])
        d = bild_von(welt).restzuege(mitglied, start, grenze=H)
        assert v.schritte == (d if d is not None else H + 1), (fam, nummer, j)


# ------------------------------------------------------------------ 3. Filtergewichte gegen Auszählen

def auszaehlen(bild, mitglieder, start_beobachtet, zuege, beobachtet):
    """Je Zustand die Gewichte: alle Anfangsmöglichkeiten einzeln durchspielen und die behalten, die bisher zur Beobachtung passen."""
    paletten, r, s = start_beobachtet
    offen = [(j, (paletten, r, s, m), Fraction(1, len(mitglieder) * verborgene(mit)))
             for j, mit in enumerate(mitglieder) for m in range(verborgene(mit))]

    def je_verhalten():
        g = [Fraction(0)] * len(mitglieder)
        for j, _, w in offen:
            g[j] += w
        return [x / sum(g) for x in g]

    aus = [je_verhalten()]
    for a, soll in zip(zuege, beobachtet):
        neu = []
        for j, zustand, w in offen:
            z2, fertig = bild.schritt(mitglieder[j], zustand, a)
            if not fertig and (z2[0], z2[1], z2[2]) == soll:
                neu.append((j, z2, w))
        if not neu:                                      # der lösende Zug bringt keine Beobachtung mehr
            break
        offen = neu
        aus.append(je_verhalten())
    return aus


def pruefe_spur(daten, nummer, fam, j):
    v = D.verlauf(daten, nummer, fam, j, "filter")
    regale, ziele, stationen = D.lagerplan(daten, nummer)
    bild = Bild(5, 5, regale, ziele, stationen)
    beob = [(frozenset(z[:2]), z[2], z[3]) for z in v.zustaende]
    exakt = auszaehlen(bild, pf.familie(fam), beob[0], v.zuege, beob[1:])
    geloest = v.schritte <= H
    assert len(exakt) == (len(v.zuege) if geloest else len(v.zuege) + 1)
    for t, g in enumerate(exakt):
        # gespeichert ist ein Byte je Verhalten: 0 genau dann, wenn gestrichen, sonst 255 * Gewicht gerundet (mindestens 1);
        # genau bei ,5 darf die Gleitkommarechnung anders runden als die Bruchrechnung
        for x, byte in zip(g, v.gewichte[t]):
            assert (byte == 0) == (x == 0), (nummer, fam, j, t)
            assert x == 0 or abs(byte - 255 * x) <= Fraction(1, 2) or (byte == 1 and 255 * x < 1), (nummer, fam, j, t, float(x), byte)


@pytest.mark.parametrize("fam", C.FAMILIEN)
@pytest.mark.parametrize("nummer", [10000, 10007, 10019])
def test_filtergewichte_gegen_auszaehlen(daten, fam, nummer):
    for j in range(12):
        pruefe_spur(daten, nummer, fam, j)


# ------------------------------------------------------------------ 4. Zugwahl auf Mini-Lagern

class Mini(pf.Welt):
    """3×3-Lager mit einem Regal und einer Palette als Welt des Kerns."""

    def __init__(self, nummer):
        rng = random.Random(nummer)
        self.nummer, self.h, self.w, self.k = nummer, 3, 3, 1
        while True:
            regal = rng.randrange(9)
            frei = [f for f in range(9) if f != regal]
            self.lager = pw.Lager(3, 3, (regal,), (rng.choice(frei),))
            self._geometrie()
            self.d_frei = self._abstand_ohne_fremden()
            if (self.d_frei >= 2).any():
                break
        self.stationen = [self.frei.index(f) for f in rng.sample(frei, 3)]
        self._wege = {}


class Entfernungen:
    """Züge bis gelöst für ALLE Zustände eines Verhaltens (eigene Rückwärtsrechnung über die eigenen Regeln)."""

    def __init__(self, bild, mitglied):
        frei = bild.frei()
        zustaende = [(frozenset({p}), r, s, m) for p in frei for r in frei for s in frei for m in range(verborgene(mitglied))
                     if r != s and p not in (r, s)] if mitglied[0] != "steht" else \
            [(frozenset({p}), r, s, 0) for p in frei for r in frei for s in frei if r != s and p not in (r, s)]
        folgen = {}
        for z in zustaende:
            folgen[z] = [bild.schritt(mitglied, z, a) if mitglied[0] != "steht" else _stehend_schritt(bild, z, a) for a in range(5)]
        self.d = {}
        neu = [z for z in zustaende if any(f for _, f in folgen[z])]
        stufe = 1
        while neu:
            for z in neu:
                self.d[z] = stufe
            stufe += 1
            neu = [z for z in zustaende if z not in self.d and any(not f and y in self.d and self.d[y] == stufe - 1 for y, f in folgen[z])]
        self.folgen = folgen


def _stehend_schritt(bild, z, a):
    paletten, r, s, m = z
    paletten, r = bild.unser_zug(paletten, r, s, a)
    return (paletten, r, s, 0), paletten == bild.ziele


def lauf_mini(nummer, fam, zuege=8):
    """Vergleicht die Zugwahl und die Gewichte des Kern-Filters (eps 0) mit einer eigenen Rechnung. Zahl der verglichenen Züge."""
    welt = Mini(nummer)
    bild = bild_von(welt)
    mitglieder = pf.familie(fam)
    tafeln = [Entfernungen(bild, m) for m in mitglieder]
    rng = random.Random(1000 + nummer)
    j_wahr = rng.randrange(12)
    frei = bild.frei()
    while True:
        p, r, s = rng.sample(frei, 3)
        m = rng.randrange(verborgene(mitglieder[j_wahr]))
        if bild.restzuege_ohne_ihn(frozenset({p}), r):
            break
    zustand = (frozenset({p}), r, s, m)
    hyp = {(j, mm): Fraction(1, 12 * verborgene(mit)) for j, mit in enumerate(mitglieder) for mm in range(verborgene(mit))}
    filt = pa.Bayes(Kontext(welt, mitglieder), _Nie(), 0.0)
    ort = {f: i for i, f in enumerate(welt.frei)}

    def x_von(z):
        return (welt.komb.index((ort[min(z[0])],)) * welt.F + ort[z[1]]) * welt.F + ort[z[2]]

    verglichen = 0
    for _ in range(zuege):
        paletten, r, s, _m = zustand
        werte = [Fraction(0)] * 5
        for (j, mm), g in hyp.items():
            tafel = tafeln[j]
            for a, (y, fertig) in enumerate(tafel.folgen[(paletten, r, s, mm)]):
                werte[a] += g * (1 if fertig else (min(tafel.d[y] + 1, 100) if y in tafel.d else 100))
        if min(werte) >= 100 * sum(hyp.values()):
            break                                        # Rückfall des Kerns: hier nicht nachgestellt
        a = werte.index(min(werte))
        assert filt.zug(x_von(zustand), None) == a, (nummer, fam, verglichen, werte)
        verglichen += 1
        z2, fertig = bild.schritt(mitglieder[j_wahr], zustand, a)
        if fertig:
            break
        neu = {}
        for (j, mm), g in hyp.items():
            y, f = bild.schritt(mitglieder[j], (paletten, r, s, mm), a)
            if not f and y[:3] == z2[:3]:
                neu[(j, y[3])] = neu.get((j, y[3]), 0) + g
        hyp = {q: g / sum(neu.values()) for q, g in neu.items()}
        filt.gesehen(x_von(zustand), a, x_von(z2))
        kern = {(j, int(mm)): float(g) for j, ms, gew in filt.hyp for mm, g in zip(ms, gew)}
        assert set(kern) == set(hyp) and all(abs(kern[q] - float(hyp[q])) < 1e-9 for q in hyp)
        zustand = z2
    return verglichen


class _Nie:
    def ganz(self, hoch):
        raise AssertionError("es wurde gelost")

    u = ganz


@pytest.mark.parametrize("fam", C.FAMILIEN)
def test_zugwahl_des_filters_auf_mini_lagern(fam):
    assert sum(lauf_mini(nummer, fam) for nummer in range(12)) >= 25


# ------------------------------------------------------------------ 5. Zählen und Wertiteration

def _gueltige(welt):
    """Gültige (c, r, s) in der Reihenfolge des Rasters."""
    return [(c, r, s) for c in range(welt.C) for r in range(welt.F) for s in range(welt.F)
            if r != s and r not in welt.komb[c] and s not in welt.komb[c]]


def zaehlen_eigen(welt, mitglied, nummer_mitglied, n):
    """Die beobachteten Fahrten einzeln nachfahren (gleiche Zufallsfolge, eigene Regeln): N[(k, sein Feld, Zug)]."""
    bild = bild_von(welt)
    gut = _gueltige(welt)
    zf = pf.Zufall(331, (welt.nummer * 16 + nummer_mitglied) % 65536)
    je = (n + 29) // 30
    N, gezaehlt = {}, 0
    for _ in range(je):
        start, verborgen = zf.u(), zf.u()
        aktionen = [int(zf.u() * 5) for _ in range(30)]
        zustand = als_zustand(welt, *gut[int(start * len(gut))], int(verborgen * verborgene(mitglied)))
        k = 8
        for a in aktionen:
            paletten, r = bild.unser_zug(zustand[0], zustand[1], zustand[2], a)
            paletten, s, m = bild.er_zug(mitglied, paletten, r, zustand[2], zustand[3])
            s_alt = zustand[2]
            z = 0 if s == s_alt else 1 + next(d for d in range(4) if bild.nachbar(s_alt, d) == s)
            if gezaehlt < n:
                N[(k, s_alt, z)] = N.get((k, s_alt, z), 0) + 1
                gezaehlt += 1
            k = 2 * (z - 1) if z else 2 * (k // 2) + 1
            zustand = (paletten, r, s, m)
    return N


def wertiteration_eigen(welt, schieben, P, durchlaeufe=50):
    """W[k][(paletten, unser, er)] wie in Planraum.werte, als einfache Schleifen."""
    bild = bild_von(welt)
    zustaende = [als_zustand(welt, c, r, s, 0)[:3] for c, r, s in _gueltige(welt)]
    unser = {z: [bild.unser_zug(z[0], z[1], z[2], a) for a in range(5)] for z in zustaende}
    er = {z: [bild._fahrt(z[0], z[1], z[2], e, schieben) for e in range(4)] for z in zustaende}
    ohne = {z: bild.restzuege_ohne_ihn(z[0], z[1]) for z in zustaende}
    V = {(k, z): 100 if ohne[z] is None else ohne[z] for k in range(10) for z in zustaende}
    W = {}
    for _ in range(durchlaeufe):
        for k in range(10):
            for z in zustaende:
                s = z[2]
                stehen = 2 * (k // 2) + 1
                wert = P(k, s, 0) * V[(stehen, z)]
                for e in range(4):
                    if er[z][e] is None:
                        wert += P(k, s, e + 1) * V[(stehen, z)]
                    else:
                        pal2, s2 = er[z][e]
                        wert += P(k, s, e + 1) * V[(2 * e, (pal2, z[1], s2))]
                W[(k, z)] = wert
        for k in range(10):
            for z in zustaende:
                best = min(0 if p == bild.ziele else W[(k, (p, r, z[2]))] for p, r in unser[z])
                V[(k, z)] = min(100, 1 + best)
    return W, zustaende


@pytest.mark.parametrize("nummer,fam,j", [(3, "P", 0), (4, "A", 1), (5, "P", 7)])
def test_zaehlen_gegen_eigene_fahrten(nummer, fam, j):
    welt = Mini(nummer)
    mitglied = pf.familie(fam)[j]
    N = Zuschauen(welt, mitglied, j, 300).zaehlung(300)
    eigen = zaehlen_eigen(welt, mitglied, j, 300)
    assert N.sum() == 300 == sum(eigen.values())
    for k in range(10):
        for i, feld in enumerate(welt.frei):
            for z in range(5):
                assert N[k, i, z] == eigen.get((k, feld, z), 0)


def test_wahrscheinlichkeiten_summieren_zu_eins():
    welt = Mini(3)
    N = Zuschauen(welt, pf.familie("P")[0], 0, 300).zaehlung(300)
    P = wahrscheinlichkeiten(N, geraten(C.RATEN_P), C.ALPHA)
    assert np.allclose(P.sum(axis=-1), 1.0, atol=1e-6)
    assert np.allclose(geraten(C.RATEN_P).sum(axis=1), 1.0)
    assert geraten(0.5)[0, 1] == pytest.approx(0.6) and geraten(0.5)[0, 0] == pytest.approx(0.1)   # ½ weiter wie zuletzt, sonst je 1/10


@pytest.mark.parametrize("nummer,fam,j,schieben", [(3, "P", 0, False), (4, "A", 1, True)])
def test_wertiteration_gegen_skalare_rechnung(nummer, fam, j, schieben):
    welt = Mini(nummer)
    mitglied = pf.familie(fam)[j]
    N = Zuschauen(welt, mitglied, j, 200).zaehlung(200)
    q = geraten(C.RATEN_P)
    raum = Planraum(welt, schieben)
    W = raum.werte(wahrscheinlichkeiten(N, q, C.ALPHA))
    ort = {f: i for i, f in enumerate(welt.frei)}

    def P(k, s, z):
        zeile = N[k, ort[s]]
        return float((zeile[z] + C.ALPHA * q[k, z]) / (zeile.sum() + C.ALPHA))

    eigen, zustaende = wertiteration_eigen(welt, schieben, P, durchlaeufe=raum.iterationen)
    groesste = 0.0
    for (c, r, s), z in zip(_gueltige(welt), zustaende):
        i = raum.comp[(c * welt.F + r) * welt.F + s]
        for k in range(10):
            groesste = max(groesste, abs(float(W[k, i]) - eigen[(k, z)]))
    assert groesste < 1e-3                                       # float32 gegen Python-float
