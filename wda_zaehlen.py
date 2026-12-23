"""Die Planer ohne Liste („geraten“ und „gezählt“), nur zum Vorrechnen.

Beide nehmen an: Der andere macht seinen nächsten Schritt (stehen oder eine der vier Richtungen) mit Wahrscheinlichkeiten, die nur von seinem Feld und
einem kurzen Gedächtnis abhängen (letzte Fahrtrichtung; stand er zuletzt?). Damit rechnet eine Wertiteration über (Gedächtnis, Lage) die erwarteten
Restschritte (Sackgasse 100). „geraten“ nimmt feste Wahrscheinlichkeiten an, „gezählt“ schätzt sie aus Beobachtungen desselben Staplers im selben Lager."""

import numpy as np

import pn_agenten as pa
import pn_fremd as pf

KAPPE = 100.0
DURCHLAEUFE = 50        # höchstens so viele Durchläufe der Wertiteration ab dem Abstand ohne den anderen
ABBRUCH = 0.05          # früher Abbruch, wenn sich kein Wert mehr um so viel ändert
K = 10                  # Gedächtnis: letzte Richtung (0..3, 4 = noch keine) mal "stand zuletzt" (0/1); k = 2*d + stand
K_START = 8
STROM_SCHAU = 331
FAHRT = 30              # Züge je beobachteter Fahrt aus einem Zufallsstart


def geraten(p):
    """Geratene Regel je Gedächtnis k über die fünf Züge (0 = stehen, 1..4 = Richtung): mit p weiter in der letzten Richtung, sonst gleichverteilt."""
    q = np.zeros((K, 5))
    for k in range(K):
        d = k // 2
        if d < 4:
            q[k] = (1 - p) / 5.0
            q[k, d + 1] += p
        else:
            q[k] = 0.2
    return q


def neues_gedaechtnis(k, z):
    """k nach dem beobachteten Zug z (0 = gestanden)."""
    return 2 * (z - 1) if z > 0 else 2 * (k // 2) + 1


def fahrtcode(w, s, s2):
    """0 = steht, 1..4 = Richtung (vektorisiert)."""
    z = np.zeros(np.shape(s), dtype=np.int64)
    for a in range(4):
        z = np.where((s2 != s) & (w.nbr[s, a] == s2), a + 1, z)
    return z


class Zuschauen:
    """Beobachtet EINEN fremden Stapler in EINEM Lager: Fahrten zu 30 Schritten aus Zufallsstarts, unser Stapler zieht dabei zufällig.
    Die Folge ist fest; 100 beobachtete Schritte sind der Anfang von 1000 beobachteten Schritten."""

    def __init__(self, w, mitglied, nummer_mitglied, n_max):
        fx, M = w.fremd(mitglied)
        F = w.F
        je = (n_max + FAHRT - 1) // FAHRT
        zf = pf.Zufall(STROM_SCHAU, (w.nummer * 16 + nummer_mitglied) % 65536)
        gueltig = np.flatnonzero(w.gueltig)
        wurf = zf.u(je * (2 + FAHRT)).reshape(je, 2 + FAHRT)          # je Fahrt: Start, verborgener Zustand, 30 Züge
        x = gueltig[(wurf[:, 0] * len(gueltig)).astype(np.int64)]
        m = (wurf[:, 1] * M).astype(np.int64)
        k = np.full(je, K_START)
        folge = np.empty((FAHRT, je, 3), dtype=np.int64)              # (k, s, z)
        for t in range(FAHRT):
            a = (wurf[:, 2 + t] * pf.AKTIONEN).astype(np.int64)
            mitte = w.mitte[x, a].astype(np.int64)
            Y = fx[mitte * M + m].astype(np.int64)
            y, m = Y // M, Y % M
            s, s2 = mitte % F, y % F
            z = fahrtcode(w, s, s2)
            folge[t, :, 0], folge[t, :, 1], folge[t, :, 2] = k, s, z
            k = np.where(z > 0, 2 * (z - 1), 2 * (k // 2) + 1)
            x = y
        self.folge = folge.transpose(1, 0, 2).reshape(-1, 3)
        self.F = F

    def zaehlung(self, n):
        """N[k, s, z] aus den ersten n beobachteten Schritten."""
        k, s, z = self.folge[:n].T
        return np.bincount((k * self.F + s) * 5 + z, minlength=K * self.F * 5).reshape(K, self.F, 5).astype(np.float64)


def wahrscheinlichkeiten(N, q, alpha):
    """P[k, s, z] = (N + alpha q) / (Summe N + alpha)."""
    return ((N + alpha * q[:, None, :]) / (N.sum(-1, keepdims=True) + alpha)).astype(np.float32)


class Planraum:
    """Vorbereitete Indizes eines Lagers für die Wertiteration über (Gedächtnis, Zustand)."""

    def __init__(self, w, schieben):
        self.w, self.schieben = w, schieben
        n, F = len(w.gc), w.F
        self.gut = np.flatnonzero(w.gueltig)
        comp = np.full(n, -1, dtype=np.int64)
        comp[self.gut] = np.arange(len(self.gut))
        G = len(self.gut)
        self.s = (self.gut % F).astype(np.int64)
        c, r, s = w.gc[self.gut], w.gr[self.gut], w.gs[self.gut]
        self.ziel = np.empty((4, G), dtype=np.int64)
        self.gefahren = np.empty((4, G), dtype=bool)
        for e in range(4):
            ok, s2, c2 = w._fahre(c, r, s, np.full(G, e), schieben)
            self.ziel[e] = comp[(c2 * F + r) * F + s2]
            self.gefahren[e] = ok
        self.mitte = comp[w.mitte[self.gut].T.astype(np.int64)]             # [5, G]
        self.fertig = w.fertig[self.gut].T
        d = w.d_frei[c, r].astype(np.float32)
        self.start = np.where(d >= 0, d, KAPPE).astype(np.float32)
        self.comp = comp
        self.iterationen = 0

    def werte(self, P, abbruch=ABBRUCH, max_it=DURCHLAEUFE):
        """W[k, y] = erwartete Restschritte, nachdem unser Stapler gezogen hat (y = Zustand nach unserem Zug, komprimiert), Sackgasse 100."""
        G = len(self.gut)
        V = np.empty((K, G), np.float32)
        V[:] = self.start
        steht_p = np.empty((K, G), np.float32)
        faehrt_p = np.empty((K, 4, G), np.float32)
        for k in range(K):
            steht_p[k] = P[k, :, 0].take(self.s)
            for e in range(4):
                p = P[k, :, e + 1].take(self.s)
                faehrt_p[k, e] = np.where(self.gefahren[e], p, 0.0)
                steht_p[k] += np.where(self.gefahren[e], 0.0, p)
        mitte = self.mitte.ravel()
        fertig = self.fertig.ravel()
        W = np.empty((K, G), np.float32)
        q = np.empty(5 * G, np.float32)
        for it in range(max_it):
            fahr = [V[2 * e].take(self.ziel[e], mode="clip") for e in range(4)]
            for k in range(K):
                np.multiply(steht_p[k], V[2 * (k // 2) + 1], out=W[k])
                for e in range(4):
                    W[k] += faehrt_p[k, e] * fahr[e]
            delta = 0.0
            for k in range(K):
                np.take(W[k], mitte, out=q, mode="clip")
                q[fertig] = 0.0
                neu = np.minimum(q.reshape(5, G).min(axis=0) + 1.0, KAPPE)
                delta = max(delta, float(np.abs(neu - V[k]).max()))
                V[k] = neu
            if delta < abbruch:
                break
        self.iterationen = it + 1
        return W


class _Lage:
    """Was `pn_agenten.Ersatz` vom Lagerkontext braucht (für den Zufallszug bei wiederholter Lage)."""

    def __init__(self, w):
        self.w = w

    obs = pa.LagerKontext.obs


class Planer(pa.Ersatz):
    """Wählt den Zug mit den kleinsten erwarteten Restschritten (Gleichstand: erster der Reihenfolge); bei schon gesehener Lage mit Anteil eps ein
    Zufallszug nach der Regel des Kerns (`pn_agenten.Ersatz.zufall`)."""

    def __init__(self, raum, W, zf, eps):
        super().__init__(_Lage(raum.w), zf, eps)
        self.r, self.W = raum, W
        self.ged = K_START

    def zug(self, x, m_wahr):
        if self.schleife(x):
            return self.zufall(x)
        i = self.r.comp[x]
        q = [1.0 if self.r.fertig[a, i] else 1.0 + float(np.round(self.W[self.ged, self.r.mitte[a, i]], 3)) for a in range(pf.AKTIONEN)]
        return pa.waehle(q, self.zf, False)

    def gesehen(self, x, a, y):
        F = self.r.w.F
        s, s2 = x % F, y % F
        z = 0 if s == s2 else 1 + int(np.flatnonzero(self.r.w.nbr[s] == s2)[0])
        self.ged = neues_gedaechtnis(self.ged, z)
