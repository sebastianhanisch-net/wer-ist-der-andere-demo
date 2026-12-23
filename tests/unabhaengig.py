"""Zweiter Rechenweg für die Tests: eigene Lagergeometrie auf (Zeile, Spalte), eigene, schrittweise Fassung der Regeln des anderen und eigene
Vorwärtssuche. Benutzt weder die Nachbar- noch die Schiebetabellen noch die Suche des Kerns (`pn_fremd.Welt`).

Zustand: (Paletten als frozenset von Feldnummern, unser Feld, sein Feld, sein innerer Zustand m). Feld = Zeile * Breite + Spalte."""

from collections import deque

RICHTUNG = ((-1, 0), (1, 0), (0, -1), (0, 1))                       # oben, unten, links, rechts
DREHEN = {"rechts": (3, 2, 0, 1), "links": (2, 3, 1, 0), "kehrt": (1, 0, 3, 2)}
WARTEN = 4


class Bild:
    def __init__(self, hoehe, breite, regale, ziele, stationen=()):
        self.h, self.w = hoehe, breite
        self.regale, self.ziele = frozenset(int(x) for x in regale), frozenset(int(x) for x in ziele)
        self.stationen = tuple(int(x) for x in stationen)

    def frei(self):
        return [f for f in range(self.h * self.w) if f not in self.regale]

    def nachbar(self, feld, a):
        z, s = divmod(feld, self.w)
        z, s = z + RICHTUNG[a][0], s + RICHTUNG[a][1]
        if not (0 <= z < self.h and 0 <= s < self.w) or z * self.w + s in self.regale:
            return None
        return z * self.w + s

    def unser_zug(self, paletten, r, s, a):
        """(Paletten, unser Feld) nach unserem Zug; ein versperrter Zug ändert nichts."""
        if a == WARTEN:
            return paletten, r
        t = self.nachbar(r, a)
        if t is None or t == s:
            return paletten, r
        if t in paletten:
            u = self.nachbar(t, a)
            if u is None or u == s or u in paletten:
                return paletten, r
            return (paletten - {t}) | {u}, t
        return paletten, t

    def _fahrt(self, paletten, r, s, a, schieben):
        """Er versucht, in Richtung a zu fahren: (Paletten, sein Feld) oder None."""
        t = self.nachbar(s, a)
        if t is None or t == r:
            return None
        if t in paletten:
            u = self.nachbar(t, a)
            if not schieben or u is None or u == r or u in paletten:
                return None
            return (paletten - {t}) | {u}, t
        return paletten, t

    def abstaende(self, ziel, sperre):
        """Weglängen zu `ziel` um die gesperrten Felder herum (Breitensuche von der Station aus)."""
        if ziel in sperre:
            return {}
        d = {ziel: 0}
        offen = deque([ziel])
        while offen:
            f = offen.popleft()
            for a in range(4):
                g = self.nachbar(f, a)
                if g is not None and g not in d and g not in sperre:
                    d[g] = d[f] + 1
                    offen.append(g)
        return d

    def er_zug(self, mitglied, paletten, r, s, m):
        """Ein Zug des anderen nach seiner Regel: (Paletten, sein Feld, neuer innerer Zustand)."""
        familie, takt, schieben = mitglied[0], mitglied[2], mitglied[3]
        basis = 4 if familie == "P" else 2
        richtung, phase = m % basis, m // basis
        if takt == 2 and phase == 1:                                 # dieser Zug: er ruht
            return paletten, s, richtung
        plus = basis if takt == 2 else 0
        if familie == "P":
            erg = self._fahrt(paletten, r, s, richtung, schieben)
            if erg is None:
                richtung = DREHEN[mitglied[1]][richtung]
                erg = self._fahrt(paletten, r, s, richtung, schieben)
            paletten, s = erg if erg is not None else (paletten, s)
            return paletten, s, richtung + plus
        orte = [self.stationen[mitglied[1][0]], self.stationen[mitglied[1][1]]]
        auftrag = richtung
        if s == orte[auftrag]:
            auftrag = 1 - auftrag
        d = self.abstaende(orte[auftrag], frozenset() if schieben else paletten)
        wahl = None
        if s in d:
            for a in range(4):
                g = self.nachbar(s, a)
                if g is not None and d.get(g) == d[s] - 1:
                    wahl = a
                    break
        if wahl is None:                                             # Station unerreichbar: anderen Auftrag nehmen
            if s != orte[auftrag]:
                auftrag = 1 - auftrag
            return paletten, s, auftrag + plus
        erg = self._fahrt(paletten, r, s, wahl, schieben)
        paletten, s = erg if erg is not None else (paletten, s)
        return paletten, s, auftrag + plus

    def schritt(self, mitglied, zustand, a):
        """-> (neuer Zustand, gelöst). Ist gelöst, fährt der andere nicht mehr."""
        paletten, r, s, m = zustand
        paletten, r = self.unser_zug(paletten, r, s, a)
        if paletten == self.ziele:
            return (paletten, r, s, m), True
        paletten, s, m = self.er_zug(mitglied, paletten, r, s, m)
        return (paletten, r, s, m), False

    def restzuege(self, mitglied, zustand, grenze=60):
        """Kürzeste Zahl von Zügen bis gelöst bei bekanntem Verhalten (Vorwärts-Breitensuche), None = nicht in `grenze` Zügen."""
        rand, gesehen = [zustand], {zustand}
        for n in range(1, grenze + 1):
            neu = []
            for z in rand:
                for a in range(5):
                    z2, fertig = self.schritt(mitglied, z, a)
                    if fertig:
                        return n
                    if z2 not in gesehen:
                        gesehen.add(z2)
                        neu.append(z2)
            if not neu:
                return None
            rand = neu
        return None

    def restzuege_ohne_ihn(self, paletten, r, grenze=60):
        """Kürzeste Zahl von Zügen ohne den anderen, None = unlösbar."""
        rand, gesehen = [(paletten, r)], {(paletten, r)}
        for n in range(1, grenze + 1):
            neu = []
            for p, q in rand:
                for a in range(4):
                    p2, q2 = self.unser_zug(p, q, None, a)
                    if p2 == self.ziele:
                        return n
                    if (p2, q2) not in gesehen:
                        gesehen.add((p2, q2))
                        neu.append((p2, q2))
            if not neu:
                return None
            rand = neu
        return None


def verborgene(mitglied):
    """Zahl der inneren Zustände eines Verhaltens."""
    return (4 if mitglied[0] == "P" else 2) * mitglied[2]


def als_zustand(welt, c, r, s, m):
    """Kern-Indizes (Palettenkombination, freies Feld) -> Zustand mit Feldnummern."""
    return frozenset(welt.frei[i] for i in welt.komb[c]), welt.frei[r], welt.frei[s], m


def bild_von(welt):
    lager = welt.lager
    return Bild(lager.h, lager.w, lager.regale, lager.ziele, [welt.frei[s] for s in welt.stationen])
