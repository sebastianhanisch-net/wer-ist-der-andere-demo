"""Auswertung: Anteile, Standardfehler und Verdikte als reine Funktionen (DEMO-PLAYBOOK §12). Nur numpy und Standardbibliothek.

`erg` hat die Form [Familie, Lager, Aufgabe, Planer] und enthält die Züge bis gelöst, HORIZONT + 1 = nicht gelöst. Standardfehler über die Lager,
Differenzen gepaart je Aufgabe."""

from itertools import combinations

import numpy as np

import wda_constants as C

H = C.HORIZONT
# Reihenfolge der sechs gepaarten Differenzen "a minus b" (Schlüssel wie in PLAN-02 §7)
WEGWEISER = ("steht", "geraten", "gezaehlt", "filter")
DIFFERENZEN = tuple(f"{b}_{a}" for a, b in combinations(WEGWEISER, 2))


def mittel_se(werte):
    """werte [Lager, Aufgabe]: (Mittel in Prozentpunkten, Standardfehler über die Lager, Zahl der Aufgaben)."""
    w = np.asarray(werte, dtype=float)
    je = w.mean(axis=1)
    se = float(je.std(ddof=1) / np.sqrt(len(je))) if len(je) > 1 else 0.0
    return {"wert": 100.0 * float(w.mean()), "se": 100.0 * se, "faelle": int(w.size)}


def teilmenge(werte, maske):
    """Wie mittel_se, nur über die Aufgaben mit maske [Aufgabe] (gleich für jedes Lager)."""
    return mittel_se(np.asarray(werte, dtype=float)[:, np.asarray(maske)])


def geloest(erg_fam, planer):
    """[Lager, Aufgabe] 1.0 = in HORIZONT Zügen gelöst."""
    return (erg_fam[:, :, C.PLANER.index(planer)] <= H).astype(float)


def maske_schiebt(aufgaben_je_lager=12 * C.JE_VERHALTEN):
    """[Aufgabe] True, wenn das Verhalten Paletten schiebt (Aufgabe e gehört zum Verhalten e // JE_VERHALTEN)."""
    return np.array([C.schiebt(e // C.JE_VERHALTEN) for e in range(aufgaben_je_lager)])


def waehle_eps(erg_abst, raster=C.EPS_RASTER):
    """erg_abst [Raster, Lager, Aufgabe]: Anteil mit den meisten gelösten Aufgaben; Gleichstand: weniger Züge im Mittel, dann der größere Anteil."""
    werte = []
    for i, eps in enumerate(raster):
        x = np.asarray(erg_abst[i], dtype=float)
        werte.append((-int((x <= H).sum()), float(x.sum()), -eps, eps))
    return min(werte)[3]


def bloecke(erg):
    """Die Blöcke `wegweiser`, `lohnt`, `ohne_liste` aus den Ergebnissen aller Aufgaben."""
    wegweiser, lohnt, ohne = {}, {}, {}
    nicht = ~maske_schiebt(erg.shape[2])
    ja = maske_schiebt(erg.shape[2])
    for f, fam in enumerate(C.FAMILIEN):
        g = {p: geloest(erg[f], p) for p in C.PLANER}
        wegweiser[fam] = {p: mittel_se(g[p]) for p in WEGWEISER}
        wegweiser[fam]["diff"] = {name: mittel_se(g[name.split("_")[0]] - g[name.split("_")[1]]) for name in DIFFERENZEN}
        lohnt[fam] = {
            "alle": {p: mittel_se(g[p]) for p in ("bekannt", "filter", "steht")},
            "schiebt": {p: teilmenge(g[p], ja) for p in ("bekannt", "filter", "steht")},
            "schiebt_nicht": {p: teilmenge(g[p], nicht) for p in ("bekannt", "filter", "steht")},
            "diff": {
                "bekannt_filter": mittel_se(g["bekannt"] - g["filter"]),
                "bekannt_steht": mittel_se(g["bekannt"] - g["steht"]),
                "filter_steht": mittel_se(g["filter"] - g["steht"]),
                "filter_steht_schiebt": teilmenge(g["filter"] - g["steht"], ja),
                "filter_steht_schiebt_nicht": teilmenge(g["filter"] - g["steht"], nicht),
            },
        }
        bester = max(C.EINFACHE, key=lambda p: (g[p].mean(), p == "steht"))       # bei Gleichstand "er bleibt stehen"
        ohne[fam] = {
            "bester_einfacher": bester,
            "diff": mittel_se(g["gezaehlt"] - g[bester]),
            "diff_schiebt": teilmenge(g["gezaehlt"] - g[bester], ja),
            "diff_schiebt_nicht": teilmenge(g["gezaehlt"] - g[bester], nicht),
            "schiebt": {p: teilmenge(g[p], ja) for p in WEGWEISER},
            "schiebt_nicht": {p: teilmenge(g[p], nicht) for p in WEGWEISER},
        }
    return {"wegweiser": wegweiser, "lohnt": lohnt, "ohne_liste": ohne}


def erschliessen(diag):
    """diag [Familie, Lager, Aufgabe, Zeitpunkt, (läuft, mögliche, Gewicht wahr)] -> je Familie und Zeitpunkt die Mittel über laufende Aufgaben."""
    aus = {}
    for f, fam in enumerate(C.FAMILIEN):
        aus[fam] = {}
        for i, t in enumerate(C.SPUR_ZEITEN):
            laufend, moeglich, wahr = (float(x) for x in np.asarray(diag[f, :, :, i], dtype=np.float64).sum(axis=(0, 1)))
            aus[fam][str(t)] = {"laufend": int(round(laufend)), "moeglich": moeglich / laufend, "gewicht_wahr": 100.0 * wahr / laufend}
    return aus


def festgefahren(erg, tot):
    """Je Familie und Planer: Aufgaben, die mit bekanntem Verhalten lösbar waren (bekannt gelöst) und nicht gelöst wurden; davon ohne Weg."""
    aus = {}
    b = C.PLANER.index("bekannt")
    for f, fam in enumerate(C.FAMILIEN):
        aus[fam] = {}
        for i, p in enumerate(C.PLANER):
            offen = (erg[f, :, :, b] <= H) & (erg[f, :, :, i] > H)
            aus[fam][p] = {"offen": int(offen.sum()), "davon_ohne_weg": int((offen & tot[f, :, :, i].astype(bool)).sum())}
    return aus


# ------------------------------------------------------------------ Texte und Verdikte

def zahl(x, stellen=1):
    """Deutsche Schreibweise mit Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",")


def in_zuegen(n):
    """Dativ, für „in“ und „nach“: „in 1 Zug“, „in 4 Zügen“."""
    return "1 Zug" if n == 1 else f"{n} Zügen"


def steht_fest_ab(moeglich):
    """Erster Zeitpunkt (nach so vielen Zügen), an dem nur noch ein Verhalten möglich ist; None, wenn das nie passiert."""
    for t, m in enumerate(moeglich):
        if m == 1:
            return t
    return None


def verdict_wer(filter_schritte, bekannt_schritte, moeglich, ohne_weg):
    """Verdikt zum Verlauf des Filters als (Art, Text). `moeglich`: Zahl der möglichen Verhalten je Zustand 0..n."""
    if bekannt_schritte > H:
        return "info", f"Auch mit bekanntem Verhalten lässt sich diese Aufgabe nicht in {H} Zügen lösen."
    if filter_schritte > H:
        ende = ("Der Filter hat sich festgefahren: Von seiner letzten Lage führt auch mit bekanntem Verhalten kein Weg mehr zum Ziel."
                if ohne_weg else f"Der Filter schafft die Aufgabe nicht in {H} Zügen.")
        return "warning", f"Mit bekanntem Verhalten ließe sie sich in {in_zuegen(bekannt_schritte)} lösen. {ende}"
    ab = steht_fest_ab(moeglich)
    bekannt = f"mit bekanntem Verhalten ginge es in {in_zuegen(bekannt_schritte)}."
    if ab is not None:
        return "success", (f"Nach {in_zuegen(ab)} ist nur noch ein Verhalten möglich, das wirkliche. "
                           f"Der Filter löst die Aufgabe in {in_zuegen(filter_schritte)}, {bekannt}")
    return "info", (f"Der Filter löst die Aufgabe in {in_zuegen(filter_schritte)}, bevor feststeht, wer der andere ist: "
                    f"Noch sind {moeglich[-1]} Verhalten möglich. {bekannt[0].upper()}{bekannt[1:]}")


def verdict_fall(bekannt, filt, steht):
    """Ein Lager, ein Verhalten: wer löst die Aufgabe?"""
    if bekannt > H:
        return "info", f"Auch mit bekanntem Verhalten lässt sich diese Aufgabe nicht in {H} Zügen lösen."
    if filt <= H and steht <= H:
        return "success", f"Der Filter und „er bleibt stehen“ lösen die Aufgabe beide in höchstens {H} Zügen."
    if filt <= H:
        return "success", f"Von diesen beiden schafft nur der Filter die Aufgabe in {H} Zügen, „er bleibt stehen“ schafft sie nicht."
    if steht <= H:
        return "warning", f"Von diesen beiden schafft nur „er bleibt stehen“ die Aufgabe in {H} Zügen, der Filter schafft sie nicht."
    return "warning", (f"Weder der Filter noch „er bleibt stehen“ löst die Aufgabe in {H} Zügen; "
                       "mit bekanntem Verhalten wäre das möglich.")


def _klar(d):
    """+1 über zwei Standardfehlern, -1 darunter, 0 innerhalb."""
    if d["wert"] > 2 * d["se"]:
        return 1
    if d["wert"] < -2 * d["se"]:
        return -1
    return 0


def verdict_lohnt(fam, block):
    """Lohnt sich das Erschließen? `block` = lohnt[fam]."""
    a, d = block["alle"], block["diff"]
    kopf = (f"Familie {fam}: In {H} Zügen löst der Filter {zahl(a['filter']['wert'])} % der Aufgaben, mit bekanntem Verhalten sind es "
            f"{zahl(a['bekannt']['wert'])} %, mit „er bleibt stehen“ {zahl(a['steht']['wert'])} %.")
    lage = _klar(d["filter_steht"])
    if lage == 0:
        return "info", kopf + " Der Unterschied zwischen dem Filter und „er bleibt stehen“ liegt innerhalb der Unsicherheit."
    if lage < 0:
        return "warning", kopf + " Hier löst der Filter weniger Aufgaben als „er bleibt stehen“."
    nicht = d["filter_steht_schiebt_nicht"]
    vorsprung = "der Vorsprung des Filters vor „er bleibt stehen“"
    verb = f"schrumpft {vorsprung} auf" if nicht["wert"] < d["filter_steht"]["wert"] else f"beträgt {vorsprung}"
    satz = f" Schiebt er keine Paletten, {verb} {zahl(nicht['wert'])} Punkte"
    satz += " (innerhalb der Unsicherheit)." if _klar(nicht) == 0 else "."
    return "success", kopf + satz


_VERFAHREN = {"steht": "„er bleibt stehen“", "geraten": "„geraten“"}


def _mit_vorzeichen(x):
    return ("+" if x >= 0 else "−") + zahl(abs(x))


def verdict_ohne_liste(fam, wegweiser, ohne):
    """Reiter „Ohne Liste“: gepaarte Differenz „gezählt minus bester einfacher Balken“. `wegweiser` = wegweiser[fam], `ohne` = ohne_liste[fam]."""
    bester = ohne["bester_einfacher"]
    x, y, z = (zahl(wegweiser[p]["wert"]) for p in ("gezaehlt", bester, "filter"))
    gegen = _VERFAHREN[bester]
    lage = _klar(ohne["diff"])
    if lage > 0:
        art, text = "success", (f"Familie {fam}: „gezählt“ löst {x} % der Aufgaben in {H} Zügen, mehr als {gegen} ({y} %), das bessere der "
                                f"beiden einfachen Vorgehen. Mit der Liste sind es {z} %.")
    elif lage < 0:
        art, text = "warning", f"Familie {fam}: „gezählt“ löst weniger Aufgaben als {gegen}: {x} % gegen {y} %."
    else:
        art, text = "info", (f"Familie {fam}: Zwischen „gezählt“ ({x} %) und {gegen} ({y} %), dem besseren der beiden einfachen "
                             "Vorgehen, liegt der Unterschied innerhalb der Unsicherheit.")
    if _klar(ohne["diff_schiebt"]) < 0:
        text += " Schiebt er Paletten, schadet das Zählen."
    nicht = ohne["diff_schiebt_nicht"]
    if lage > 0 and _klar(ohne["diff_schiebt"]) > 0 and _klar(nicht) == 0:
        text += (f" Der Vorsprung stammt von den schiebenden Verhalten ({_mit_vorzeichen(ohne['diff_schiebt']['wert'])} Punkte); "
                 f"schiebt er keine Paletten, liegt der Unterschied innerhalb der Unsicherheit ({_mit_vorzeichen(nicht['wert'])} Punkte).")
    return art, text
