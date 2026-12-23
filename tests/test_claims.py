"""Jede Zahl der App und der README aus den eingefrorenen Ergebnissen nachrechnen, und die Ergebnisse selbst stichprobenweise neu erzeugen.

Die vollständige Neurechnung aller Ergebnisse macht `python tools/wda_messen.py --check` (rund eine halbe Stunde mit drei Prozessen); hier wird je Familie
ein Lager neu gerechnet."""

from pathlib import Path

import numpy as np
import pytest

import wda_constants as C
import wda_daten as D
import wda_evaluation as E
import wda_fall as F

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
H = C.HORIZONT
FAM = {"P": 0, "A": 1}
P = {name: i for i, name in enumerate(C.PLANER)}


def _anteil(x):
    """Eigene Fassung von Mittel und Standardfehler über Lager, in Prozentpunkten (x [Lager, Aufgabe])."""
    je = [sum(float(v) for v in zeile) / len(zeile) for zeile in x]
    n = len(je)
    mittel = sum(je) / n
    var = sum((v - mittel) ** 2 for v in je) / (n - 1)
    return 100 * mittel, 100 * (var / n) ** 0.5


def _geloest(daten, fam, planer):
    return (daten["erg"][FAM[fam]][:, :, P[planer]] <= H).astype(float)


def _gleich(eintrag, x):
    wert, se = _anteil(x)
    assert eintrag["wert"] == pytest.approx(wert, rel=1e-9, abs=1e-9)
    assert eintrag["se"] == pytest.approx(se, rel=1e-9, abs=1e-9)
    assert eintrag["faelle"] == x.size


def _k(x, stellen=1):
    return f"{x:.{stellen}f}".replace(".", ",")


# ------------------------------------------------------------------ wda_zahlen.json aus den Ergebnissen

@pytest.mark.parametrize("fam", C.FAMILIEN)
def test_wegweiser_und_alle_sechs_differenzen(daten, zahlen, fam):
    w = zahlen["wegweiser"][fam]
    for p in ("steht", "geraten", "gezaehlt", "filter"):
        _gleich(w[p], _geloest(daten, fam, p))
    namen = ("geraten_steht", "gezaehlt_steht", "gezaehlt_geraten", "filter_steht", "filter_geraten", "filter_gezaehlt")
    assert sorted(w["diff"]) == sorted(namen)
    for name in namen:
        a, b = name.split("_")
        _gleich(w["diff"][name], _geloest(daten, fam, a) - _geloest(daten, fam, b))


@pytest.mark.parametrize("fam", C.FAMILIEN)
def test_lohnt_und_ohne_liste(daten, zahlen, fam):
    schiebt = np.array([(e // 3) % 2 == 1 for e in range(36)])
    lohnt, ohne = zahlen["lohnt"][fam], zahlen["ohne_liste"][fam]
    for p in ("bekannt", "filter", "steht"):
        g = _geloest(daten, fam, p)
        _gleich(lohnt["alle"][p], g)
        _gleich(lohnt["schiebt"][p], g[:, schiebt])
        _gleich(lohnt["schiebt_nicht"][p], g[:, ~schiebt])
    d = _geloest(daten, fam, "filter") - _geloest(daten, fam, "steht")
    _gleich(lohnt["diff"]["filter_steht"], d)
    _gleich(lohnt["diff"]["filter_steht_schiebt"], d[:, schiebt])
    _gleich(lohnt["diff"]["filter_steht_schiebt_nicht"], d[:, ~schiebt])
    _gleich(lohnt["diff"]["bekannt_filter"], _geloest(daten, fam, "bekannt") - _geloest(daten, fam, "filter"))
    bester = ohne["bester_einfacher"]
    mittel = {p: _geloest(daten, fam, p).mean() for p in ("steht", "geraten")}
    assert mittel[bester] == max(mittel.values())
    d = _geloest(daten, fam, "gezaehlt") - _geloest(daten, fam, bester)
    _gleich(ohne["diff"], d)
    _gleich(ohne["diff_schiebt"], d[:, schiebt])
    _gleich(ohne["diff_schiebt_nicht"], d[:, ~schiebt])


def test_erschliessen_und_festgefahren(daten, zahlen):
    for fam, f in FAM.items():
        for i, t in enumerate(C.SPUR_ZEITEN):
            summe = daten["diag"][f, :, :, i].astype(np.float64).reshape(-1, 3).sum(axis=0)
            e = zahlen["erschliessen"][fam][str(t)]
            assert e["laufend"] == int(summe[0]) == int((daten["erg"][f, :, :, P["filter"]] > t).sum())
            assert e["moeglich"] == pytest.approx(summe[1] / summe[0])
            assert e["gewicht_wahr"] == pytest.approx(100 * summe[2] / summe[0])
        for p, i in P.items():
            offen = (daten["erg"][f, :, :, P["bekannt"]] <= H) & (daten["erg"][f, :, :, i] > H)
            fg = zahlen["festgefahren"][fam][p]
            assert fg["offen"] == int(offen.sum()) and fg["davon_ohne_weg"] == int((offen & daten["tot"][f, :, :, i]).sum())


def test_zufallsanteile_aus_den_abstimmlagern(daten, zahlen):
    for fam, f in FAM.items():
        eps = zahlen["einstellungen"]["eps"][fam]
        assert eps["steht"] == 1.0
        for i, planer in enumerate(C.ABZUSTIMMEN):
            x = daten["abst"][f, :, i].astype(int)                       # [Lager, Raster, Aufgabe]
            geloest = [int((x[:, k] <= H).sum()) for k in range(len(C.EPS_RASTER))]
            zuege = [int(x[:, k].sum()) for k in range(len(C.EPS_RASTER))]
            best = min(range(len(C.EPS_RASTER)), key=lambda k: (-geloest[k], zuege[k], -C.EPS_RASTER[k]))
            assert eps[planer] == C.EPS_RASTER[best], (fam, planer, geloest)
            for k, raster in enumerate(C.EPS_RASTER):
                assert zahlen["abstimmung"][fam][planer][str(raster)] == pytest.approx(100 * geloest[k] / x[:, k].size)


def test_bloecke_sind_die_der_auswertung(daten, zahlen):
    b = E.bloecke(daten["erg"])
    for name in ("wegweiser", "lohnt", "ohne_liste"):
        assert b[name] == zahlen[name]
    assert zahlen["einstellungen"]["aufgaben_je_familie"] == C.AUFGABEN_JE_FAMILIE == 1080


def test_wertiteration_brach_fast_nie_frueh_ab(zahlen):
    w = zahlen["wertiteration"]
    assert w["tafeln"] == 30 * 2 * 13                                    # je Lager und Familie: geraten und zwölf gezählte Tafeln
    assert w["durchlaeufe_max"] == 50 and w["frueher_abbruch"] == 2 and w["durchlaeufe_min"] == 39
    assert f"{w['tafeln'] - w['frueher_abbruch']} von {w['tafeln']}" in README


def test_voreingestelltes_beispiel_erfuellt_das_genannte_kriterium(daten):
    treffer = []
    for lager in C.TEST_LAGER:
        for wahl, (fam, j) in enumerate(C.VERHALTEN):
            f, b, s = (D.verlauf(daten, lager, fam, j, p) for p in ("filter", "bekannt", "steht"))
            if not (f.schritte <= 20 and b.schritte <= H and s.schritte > H and 1 in f.moeglich):
                continue
            ab = f.moeglich.index(1)
            if 4 <= ab <= 8 and len(set(f.moeglich[:ab + 1])) >= 5 and f.schritte >= ab + 4:
                treffer.append((lager, wahl))
    assert treffer[0] == (C.DEFAULT_LAGER, C.DEFAULT_VERHALTEN)
    assert f"{len(treffer)} von {len(C.TEST_LAGER) * len(C.VERHALTEN)}" in README


# ------------------------------------------------------------------ Neu erzeugen

def test_ein_lager_familie_a_vollstaendig_neu(daten, zahlen):
    """Alle fünf Planer mit allen zwölf gezählten Tafeln: Ergebnisse, Diagnose und gezeigte Verläufe gleich den eingefrorenen."""
    nummer, f = 10003, FAM["A"]
    l = C.TEST_LAGER.index(nummer)
    eps = zahlen["einstellungen"]["eps"]["A"]
    lauf = F.Lagerlauf("A", nummer)
    for e in range(36):
        for i, planer in enumerate(C.PLANER):
            schritte, fest, zuege, zustaende = lauf.spiele_aufgabe(planer, e, eps.get(planer, 0.0))
            assert (schritte, fest) == (int(daten["erg"][f, l, e, i]), bool(daten["tot"][f, l, e, i])), (planer, e)
            if e % 3 == 0:
                v = D.verlauf(daten, nummer, "A", e // 3, planer)
                assert (tuple(zuege), tuple(zustaende)) == (v.zuege, v.zustaende), (planer, e)
        assert np.allclose(lauf.diagnose(e, eps["filter"]), daten["diag"][f, l, e])
    assert tuple(sorted(lauf.w.lager.regale)) == D.lagerplan(daten, nummer)[0]


def test_ein_lager_familie_p_filter_neu(daten, zahlen):
    nummer, f = 10003, FAM["P"]
    l = C.TEST_LAGER.index(nummer)
    eps = zahlen["einstellungen"]["eps"]["P"]
    lauf = F.Lagerlauf("P", nummer, zaehlplaner=False)
    for e in range(36):
        for planer in ("bekannt", "filter", "steht"):
            assert lauf.spiele_aufgabe(planer, e, eps.get(planer, 0.0))[0] == int(daten["erg"][f, l, e, P[planer]]), (planer, e)
        if e % 3 == 0:
            schritte, fest, zuege, zustaende, gewichte = lauf.filter_spur(e, eps["filter"])
            v = D.verlauf(daten, nummer, "P", e // 3, "filter")
            assert tuple(zuege) == v.zuege and tuple(zustaende) == v.zustaende and fest == v.ohne_weg
            assert tuple(tuple(int(g) for g in z) for z in gewichte) == v.gewichte


# ------------------------------------------------------------------ README

def test_readme_tabelle_mit_liste(zahlen):
    zeilen = {"bekannt": "Verhalten bekannt", "filter": "Filter", "steht": "„er bleibt stehen“"}
    for p, name in zeilen.items():
        a = {fam: zahlen["lohnt"][fam]["alle"][p] for fam in C.FAMILIEN}
        assert f"| {name} | {_k(a['P']['wert'])} ± {_k(a['P']['se'])} | {_k(a['A']['wert'])} ± {_k(a['A']['se'])} |" in README
    for key, name in (("bekannt_filter", "bekannt minus Filter (gepaart)"), ("filter_steht", "Filter minus „steht“ (gepaart)"),
                      ("filter_steht_schiebt", "davon: er schiebt"), ("filter_steht_schiebt_nicht", "davon: er schiebt nicht")):
        a = {fam: zahlen["lohnt"][fam]["diff"][key] for fam in C.FAMILIEN}
        assert f"| {name} | {_k(a['P']['wert'])} ± {_k(a['P']['se'])} | {_k(a['A']['wert'])} ± {_k(a['A']['se'])} |" in README


def test_readme_tabelle_ohne_liste(zahlen):
    w = zahlen["wegweiser"]
    for p, name in (("steht", "„er bleibt stehen“"), ("geraten", "geraten"), ("gezaehlt", "gezählt (1000 Schritte)"),
                    ("filter", "Filter (mit Liste)")):
        assert f"| {name} | {_k(w['P'][p]['wert'])} ± {_k(w['P'][p]['se'])} | {_k(w['A'][p]['wert'])} ± {_k(w['A'][p]['se'])} |" in README
    for name, beschriftung in (("gezaehlt_steht", "gezählt minus „steht“"), ("gezaehlt_geraten", "gezählt minus geraten"),
                               ("filter_gezaehlt", "Filter minus gezählt")):
        d = {fam: w[fam]["diff"][name] for fam in C.FAMILIEN}
        vz = {fam: ("+" if d[fam]["wert"] >= 0 else "−") + _k(abs(d[fam]["wert"])) for fam in C.FAMILIEN}
        assert f"| {beschriftung} (gepaart) | {vz['P']} ± {_k(d['P']['se'])} | {vz['A']} ± {_k(d['A']['se'])} |" in README
    d = zahlen["ohne_liste"]["P"]["diff_schiebt"]
    assert f"−{_k(abs(d['wert']))} ± {_k(d['se'])}" in README
    a = zahlen["ohne_liste"]["A"]
    assert a["bester_einfacher"] == "steht"
    ja, nein = a["diff_schiebt"], a["diff_schiebt_nicht"]
    assert (f"schiebenden Verhalten (+{_k(ja['wert'])} ± {_k(ja['se'])} Punkte); bei den nicht schiebenden ist er nicht messbar "
            f"(+{_k(nein['wert'])} ± {_k(nein['se'])})") in README
    assert ja["wert"] > 2 * ja["se"] and abs(nein["wert"]) <= 2 * nein["se"]


def test_readme_erschliessen_und_festgefahren(zahlen):
    e = zahlen["erschliessen"]
    for t in C.SPUR_ZEITEN:
        assert (f"| {t} | {_k(e['P'][str(t)]['moeglich'])} / {_k(e['A'][str(t)]['moeglich'])} | "
                f"{_k(e['P'][str(t)]['gewicht_wahr'], 0)} % / {_k(e['A'][str(t)]['gewicht_wahr'], 0)} % |") in README
    for fam in C.FAMILIEN:
        fg = zahlen["festgefahren"][fam]
        assert f"{fg['filter']['davon_ohne_weg']} von {fg['filter']['offen']}" in README
        assert f"{fg['steht']['davon_ohne_weg']} von {fg['steht']['offen']}" in README


def test_readme_zufallsanteile(zahlen):
    for fam in C.FAMILIEN:
        e = zahlen["einstellungen"]["eps"][fam]
        assert f"| {fam} | {_k(e['filter'])} | {_k(e['geraten'])} | {_k(e['gezaehlt'])} |" in README


def test_readme_testzahl_und_dateistruktur():
    for datei in ("wda_fall.py", "wda_zaehlen.py", "wda_suche.py", "wda_daten.py", "wda_evaluation.py", "tools/wda_messen.py",
                  "wda_zahlen.json", "data/wda_verlaeufe.npz"):
        assert f"`{datei}`" in README, datei
