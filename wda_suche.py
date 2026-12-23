"""Schnellere Rückwärtssuche und Lagerkontext zum Vorrechnen (die App braucht dieses Modul nicht).

`rueck` liefert dasselbe wie `pn_fremd.suche_rueckwaerts` (geprüft in tests/test_suche.py), geht aber über die Vorgängerliste statt je Stufe alle
offenen Zustände anzusehen. `Kontext` ist `pn_agenten.LagerKontext` mit dieser Suche; die Kern-Dateien selbst bleiben unverändert."""

import numpy as np

import pn_agenten as pa
import pn_fremd as pf


def rueck(nach, fertig, gueltig):
    """Abstand (Züge bis gelöst) je Zustand bei deterministischem Übergang, -1 = unlösbar oder ungültig."""
    n, anzahl = nach.shape
    ziel = nach.ravel()
    zeiger = np.zeros(n + 1, dtype=np.int64)
    np.cumsum(np.bincount(ziel, minlength=n), out=zeiger[1:])
    vor = (np.argsort(ziel, kind="stable") // anzahl).astype(np.int32)
    d = np.full(n, -1, dtype=np.int16)
    front = np.flatnonzero(gueltig & fertig.any(axis=1))
    d[front] = 1
    frei = gueltig & (d < 0)
    maske = np.zeros(n, dtype=bool)
    stufe = 1
    while front.size:
        stufe += 1
        unten = zeiger[front]
        laenge = zeiger[front + 1] - unten
        summe = int(laenge.sum())
        if not summe:
            break
        idx = np.repeat(unten - np.concatenate([[0], np.cumsum(laenge)[:-1]]), laenge) + np.arange(summe)
        p = vor[idx]
        p = p[frei[p]]
        maske[p] = True
        front = np.flatnonzero(maske)
        maske[front] = False
        frei[front] = False
        d[front] = stufe
    return d


def modell(welt, mitglied):
    """Wie `Welt.modell`: (nach [N, 5], fertig [N, 5], abstand [N], M), mit der schnellen Suche."""
    fx, M = welt.fremd(mitglied)
    n = len(welt.gc)
    nach = np.empty((n * M, pf.AKTIONEN), dtype=np.int32)
    for m in range(M):
        for a in range(pf.AKTIONEN):
            nach[m::M, a] = fx[welt.mitte[:, a].astype(np.int64) * M + m]
    fertig = np.repeat(welt.fertig, M, axis=0)
    gueltig = np.repeat(welt.gueltig, M)
    return nach, fertig, rueck(nach, fertig, gueltig), M


class Kontext(pa.LagerKontext):
    """Tabellen eines Lagers: die wahren Modelle aller Mitglieder und das stehende Hindernis."""

    def __init__(self, welt, mitglieder):
        self.w = welt
        self.mitglieder = list(mitglieder)
        self.modelle = [modell(welt, m) for m in self.mitglieder]
        self.steht = modell(welt, ("steht",))
        self.gerade = {}
