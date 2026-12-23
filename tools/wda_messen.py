"""Vorrechnen aller Zahlen und Verläufe der App.

Aufruf (im Ordner der Demo):
    python tools/wda_messen.py [--prozesse 3] [--cache ORDNER]     rechnet und schreibt data/wda_verlaeufe.npz und wda_zahlen.json
    python tools/wda_messen.py --check [--prozesse 3]              rechnet alles neu (ohne Zwischenstände) und vergleicht mit beiden Dateien

Ablauf: (1) Abstimmlager 20000 bis 20009: Anteil des Zufallszugs bei wiederholter Lage je Planer aus dem Raster; (2) Testlager 10000 bis 10029 mit
den gewählten Anteilen. Je Lager und Familie eine Aufgabe; mit --cache werden fertige Aufgaben wiederverwendet. Dauer: je Prozess rund eine Stunde
geteilt durch die Zahl der Prozesse."""

import argparse
import json
import os
import sys
import tempfile
import time
from multiprocessing import Pool
from pathlib import Path

for _n in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_n] = "1"

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import numpy as np  # noqa: E402

import wda_constants as C  # noqa: E402
import wda_evaluation as E  # noqa: E402
import wda_fall as F  # noqa: E402

DATEN = WURZEL / "data" / "wda_verlaeufe.npz"
ZAHLEN = WURZEL / "wda_zahlen.json"
H = C.HORIZONT


def _speichere(pfad, **arrays):
    tmp = str(pfad) + ".tmp.npz"
    np.savez_compressed(tmp, **arrays)
    os.replace(tmp, pfad)


def abst_aufgabe(args):
    fam, nummer, cache = args
    ziel = Path(cache) / f"abst_{fam}_{nummer}.npz"
    if ziel.exists():
        return f"abst {fam} {nummer}: vorhanden"
    t0 = time.time()
    lauf = F.Lagerlauf(fam, nummer)
    erg = np.zeros((len(C.ABZUSTIMMEN), len(C.EPS_RASTER), len(lauf.aufgaben)), dtype=np.uint8)
    for i, planer in enumerate(C.ABZUSTIMMEN):
        for k, eps in enumerate(C.EPS_RASTER):
            for e in range(len(lauf.aufgaben)):
                erg[i, k, e] = lauf.spiele_aufgabe(planer, e, eps)[0]
    _speichere(ziel, erg=erg)
    return f"abst {fam} {nummer}: {time.time() - t0:.0f} s"


def mess_aufgabe(args):
    fam, nummer, eps, cache = args
    ziel = Path(cache) / f"mess_{fam}_{nummer}.npz"
    if ziel.exists():
        return f"mess {fam} {nummer}: vorhanden"
    t0 = time.time()
    lauf = F.Lagerlauf(fam, nummer)
    n = len(lauf.aufgaben)
    erg = np.zeros((n, len(C.PLANER)), dtype=np.uint8)
    tot = np.zeros((n, len(C.PLANER)), dtype=bool)
    diag = np.zeros((n, len(C.SPUR_ZEITEN), 3), dtype=np.float64)
    spur_n = np.zeros((12, len(C.PLANER)), dtype=np.uint8)
    spur_zuege = np.full((12, len(C.PLANER), H), 255, dtype=np.uint8)
    spur_zustaende = np.full((12, len(C.PLANER), H + 1, 4), 255, dtype=np.uint8)
    spur_gewichte = np.zeros((12, H + 1, 12), dtype=np.uint8)
    for e in range(n):
        j = lauf.aufgaben[e][0]
        behalten = e % C.JE_VERHALTEN == 0          # die erste der drei Aufgaben je Verhalten zeigt die App
        for i, planer in enumerate(C.PLANER):
            if planer == "filter" and behalten:
                schritte, fest, zuege, zustaende, gewichte = lauf.filter_spur(e, eps[planer])
                spur_gewichte[j, :len(gewichte)] = gewichte
            else:
                schritte, fest, zuege, zustaende = lauf.spiele_aufgabe(planer, e, eps.get(planer, 0.0))
            erg[e, i], tot[e, i] = schritte, fest
            if behalten:
                spur_n[j, i] = len(zuege)
                spur_zuege[j, i, :len(zuege)] = zuege
                spur_zustaende[j, i, :len(zustaende)] = zustaende
        diag[e] = lauf.diagnose(e, eps["filter"])
    w = lauf.w
    _speichere(ziel, erg=erg, tot=tot, diag=diag, spur_n=spur_n, spur_zuege=spur_zuege, spur_zustaende=spur_zustaende,
               spur_gewichte=spur_gewichte, regale=np.array(w.lager.regale, dtype=np.uint8), ziele=np.array(w.lager.ziele, dtype=np.uint8),
               stationen=np.array([w.frei[s] for s in w.stationen], dtype=np.uint8), iterationen=np.array(lauf.iterationen))
    return f"mess {fam} {nummer}: {time.time() - t0:.0f} s"


def _laufe(funktion, aufgaben, prozesse):
    if prozesse <= 1:
        for a in aufgaben:
            print(funktion(a), flush=True)
        return
    with Pool(prozesse) as pool:
        for meldung in pool.imap_unordered(funktion, aufgaben):
            print(meldung, flush=True)


def rechne(cache, prozesse):
    """Alles rechnen: (Arrays für die npz-Datei, Inhalt von wda_zahlen.json)."""
    _laufe(abst_aufgabe, [(fam, n, cache) for n in C.ABSTIMM_LAGER for fam in C.FAMILIEN], prozesse)
    abst = np.array([[np.load(Path(cache) / f"abst_{fam}_{n}.npz")["erg"] for n in C.ABSTIMM_LAGER] for fam in C.FAMILIEN])
    # abst: [Familie, Lager, Planer, Raster, Aufgabe]
    eps, abstimmung = {}, {}
    for f, fam in enumerate(C.FAMILIEN):
        eps[fam] = {"steht": C.EPS_STEHT}
        abstimmung[fam] = {}
        for i, planer in enumerate(C.ABZUSTIMMEN):
            teil = abst[f, :, i].transpose(1, 0, 2)
            eps[fam][planer] = E.waehle_eps(teil)
            abstimmung[fam][planer] = {str(x): 100.0 * float((teil[k] <= H).mean()) for k, x in enumerate(C.EPS_RASTER)}
    print("gewählt:", json.dumps(eps), flush=True)
    _laufe(mess_aufgabe, [(fam, n, eps[fam], cache) for n in C.TEST_LAGER for fam in C.FAMILIEN], prozesse)
    teile = [[np.load(Path(cache) / f"mess_{fam}_{n}.npz") for n in C.TEST_LAGER] for fam in C.FAMILIEN]
    daten = {k: np.array([[t[k] for t in reihe] for reihe in teile]) for k in
             ("erg", "tot", "diag", "spur_n", "spur_zuege", "spur_zustaende", "spur_gewichte")}
    for k in ("regale", "ziele", "stationen"):
        daten[k] = np.array([t[k] for t in teile[0]])
        assert all((a[k] == b[k]).all() for a, b in zip(teile[0], teile[1]))          # beide Familien: dasselbe Lager
    daten["diag"] = daten["diag"].astype(np.float32)
    daten["abst"] = abst
    iterationen = np.concatenate([t["iterationen"] for reihe in teile for t in reihe])
    zahlen = {
        "einstellungen": {"eps": eps, "n_schau": C.N_SCHAU, "raten_p": C.RATEN_P, "alpha": C.ALPHA, "horizont": H,
                          "aufgaben_je_familie": C.AUFGABEN_JE_FAMILIE},
        "abstimmung": abstimmung,
        **E.bloecke(daten["erg"]),
        "erschliessen": E.erschliessen(daten["diag"]),
        "festgefahren": E.festgefahren(daten["erg"], daten["tot"]),
        "wertiteration": {"tafeln": int(len(iterationen)), "durchlaeufe_min": int(iterationen.min()),
                          "durchlaeufe_max": int(iterationen.max()), "frueher_abbruch": int((iterationen < 50).sum())},
    }
    return daten, zahlen


def vergleiche(daten, zahlen):
    """Liste der Abweichungen zwischen dem eben Gerechneten und den eingefrorenen Dateien."""
    fehler = []
    alt = np.load(DATEN)
    if sorted(alt.files) != sorted(daten):
        fehler.append(f"Felder: {sorted(alt.files)} gegen {sorted(daten)}")
    for k in sorted(set(alt.files) & set(daten)):
        if alt[k].shape != daten[k].shape or not np.array_equal(alt[k], daten[k]):
            fehler.append(f"Abweichung in {k}")
    if json.loads(ZAHLEN.read_text(encoding="utf-8")) != json.loads(json.dumps(zahlen)):
        fehler.append("Abweichung in wda_zahlen.json")
    return fehler


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--check", action="store_true")
    p.add_argument("--prozesse", type=int, default=1)
    p.add_argument("--cache", default=None)
    args = p.parse_args()
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        cache = tmp if (args.check or not args.cache) else args.cache
        os.makedirs(cache, exist_ok=True)
        daten, zahlen = rechne(cache, args.prozesse)
    if args.check:
        fehler = vergleiche(daten, zahlen)
        print("\n".join(fehler) if fehler else "alle Felder und Zahlen stimmen überein")
        print(f"GESAMT: {len(daten) + 1} Prüfungen, {len(fehler)} Fehler ({time.time() - t0:.0f} s)")
        sys.exit(1 if fehler else 0)
    DATEN.parent.mkdir(exist_ok=True)
    _speichere(DATEN, **daten)
    ZAHLEN.write_text(json.dumps(zahlen, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"geschrieben: {DATEN} ({DATEN.stat().st_size // 1024} KB), {ZAHLEN} ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
