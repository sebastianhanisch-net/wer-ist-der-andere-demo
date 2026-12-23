"""Ein Lager, eine Familie: alle Aufgaben mit den fünf Planern durchspielen (nur zum Vorrechnen; benutzt von tools/wda_messen.py und den Tests).

Ein Zustand wird als vier Feldnummern (0..24) festgehalten: Palette, Palette, unser Stapler, fremder Stapler."""

import numpy as np

import pn_agenten as pa
import pn_fremd as pf
import wda_constants as C
from wda_suche import Kontext
from wda_zaehlen import Planer, Planraum, Zuschauen, geraten, wahrscheinlichkeiten

H = C.HORIZONT


def felder(w, x):
    """Zustand x = (c*F + r)*F + s -> (Palette, Palette, unser, er) als Feldnummern."""
    F = w.F
    c, rest = divmod(int(x), F * F)
    r, s = divmod(rest, F)
    a, b = w.komb[c]
    return (w.frei[a], w.frei[b], w.frei[r], w.frei[s])


def als_bytes(gewichte):
    """Gewicht je Verhalten als Byte: gerundet auf 1/255, ein positives Gewicht mindestens 1."""
    g = np.asarray(gewichte, dtype=float)
    return np.where(g > 0, np.maximum(np.round(g * 255), 1), 0).astype(np.uint8)


def gewichte_je_verhalten(agent, n=12):
    g = np.zeros(n)
    for j, _, gew in agent.hyp:
        g[j] = gew.sum()
    return g


def aufgaben(k, nummer):
    """36 Aufgaben (j, c, r, s, m): je Verhalten drei, wie in der Linie (Strom 302, Lauf = Lagernummer)."""
    return pf.episoden(k.w, k.mitglieder, C.JE_VERHALTEN, pf.Zufall(pf.STROM_EPISODE, nummer))


def agent_zufall(nummer, e):
    return pf.Zufall(pf.STROM_AGENT, (nummer * 64 + e) % 65536)


def spiele(k, ep, agent, beobachter=None, horizont=H):
    """Eine Aufgabe. Rückgabe: (Züge bis gelöst oder horizont + 1, festgefahren, Züge, Zustände 0..n).

    festgefahren: nicht gelöst, und vom Endzustand aus gibt es auch mit bekanntem Verhalten keinen Weg mehr.
    beobachter(t, agent, j): nach jedem Zug t, der die Aufgabe nicht löst."""
    j, c, r, s, m = ep
    w = k.w
    F = w.F
    nach, fertig, d, M = k.modelle[j]
    x = (c * F + r) * F + s
    zuege, zustaende = [], [felder(w, x)]
    for t in range(horizont):
        a = agent.zug(x, m)
        X = x * M + m
        zuege.append(a)
        if fertig[X, a]:
            zustaende.append(felder(w, w.mitte[x, a]))
            return t + 1, False, zuege, zustaende
        y, m = divmod(int(nach[X, a]), M)
        agent.gesehen(x, a, y)
        x = y
        zustaende.append(felder(w, x))
        if beobachter is not None:
            beobachter(t + 1, agent, j)
    return horizont + 1, bool(d[x * M + m] < 0), zuege, zustaende


class Lagerlauf:
    """Alle Tabellen eines Lagers für eine Familie; `agent(planer, j, zf, eps)` baut den Planer einer Aufgabe."""

    def __init__(self, fam, nummer, zaehlplaner=True):
        self.fam, self.nummer = fam, nummer
        self.w = pf.Welt(nummer)
        self.k = Kontext(self.w, pf.familie(fam))
        self.aufgaben = aufgaben(self.k, nummer)
        self.iterationen = []
        self.tafel_geraten, self.tafeln_gezaehlt = None, []
        if zaehlplaner:
            self.raum = Planraum(self.w, C.SCHIEBEN[fam])
            q = geraten(C.RATEN_P)
            self.tafel_geraten = self.raum.werte(wahrscheinlichkeiten(np.zeros((q.shape[0], self.w.F, 5)), q, 1.0))
            self.iterationen.append(self.raum.iterationen)
            for j, mit in enumerate(self.k.mitglieder):
                N = Zuschauen(self.w, mit, j, C.N_SCHAU).zaehlung(C.N_SCHAU)
                self.tafeln_gezaehlt.append(self.raum.werte(wahrscheinlichkeiten(N, q, C.ALPHA)))
                self.iterationen.append(self.raum.iterationen)

    def agent(self, planer, j, zf, eps):
        if planer == "bekannt":
            return pa.Orakel(self.k, j, zf)
        if planer == "filter":
            return pa.Bayes(self.k, zf, eps)
        if planer == "steht":
            return pa.Stehend(self.k, zf, eps)
        if planer == "geraten":
            return Planer(self.raum, self.tafel_geraten, zf, eps)
        if planer == "gezaehlt":
            return Planer(self.raum, self.tafeln_gezaehlt[j], zf, eps)
        raise ValueError(planer)

    def spiele_aufgabe(self, planer, e, eps, beobachter=None):
        ep = self.aufgaben[e]
        return spiele(self.k, ep, self.agent(planer, ep[0], agent_zufall(self.nummer, e), eps), beobachter)

    def filter_spur(self, e, eps):
        """Verlauf des Filters mit den zwölf Gewichten je Zustand (Bytes)."""
        gewichte = [als_bytes(gewichte_je_verhalten(self.agent("filter", 0, None, eps)))]

        def merke(t, agent, j):
            gewichte.append(als_bytes(gewichte_je_verhalten(agent)))

        schritte, fest, zuege, zustaende = self.spiele_aufgabe("filter", e, eps, merke)
        if len(gewichte) < len(zustaende):          # der lösende Zug bringt keine neue Beobachtung mehr
            gewichte.append(gewichte[-1])
        return schritte, fest, zuege, zustaende, np.array(gewichte)

    def diagnose(self, e, eps):
        """Filter: [Zeitpunkt, (läuft noch, mögliche Verhalten, Gewicht auf dem richtigen)] für die Zeitpunkte SPUR_ZEITEN."""
        aus = np.zeros((len(C.SPUR_ZEITEN), 3))

        def merke(t, agent, j):
            if t in C.SPUR_ZEITEN:
                g = gewichte_je_verhalten(agent)
                aus[C.SPUR_ZEITEN.index(t)] = (1, (g > 0).sum(), g[j])

        self.spiele_aufgabe("filter", e, eps, merke)
        return aus
