"""Eingefrorene Verläufe und Zahlen laden (erzeugt von tools/wda_messen.py). Die App rechnet nichts nach."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

import wda_constants as C

WURZEL = Path(__file__).resolve().parent
DATEN = WURZEL / "data" / "wda_verlaeufe.npz"
ZAHLEN = WURZEL / "wda_zahlen.json"


@dataclass(frozen=True)
class Verlauf:
    """Eine Aufgabe mit einem Planer. zustaende[t] = (Palette, Palette, unser, er) als Feldnummern nach t Zügen."""

    schritte: int             # Züge bis gelöst, HORIZONT + 1 = nicht gelöst
    ohne_weg: bool            # nicht gelöst und auch mit bekanntem Verhalten kein Weg mehr
    zuege: tuple
    zustaende: tuple
    gewichte: tuple = ()      # nur beim Filter: je Zustand zwölf Gewichte als Bytes

    @property
    def moeglich(self) -> tuple:
        return tuple(sum(1 for g in zeile if g > 0) for zeile in self.gewichte)


def lade_zahlen() -> dict:
    return json.loads(ZAHLEN.read_text(encoding="utf-8"))


def lade_verlaeufe() -> dict:
    with np.load(DATEN) as z:
        return {k: z[k] for k in z.files}


def verlauf(daten: dict, lager: int, fam: str, j: int, planer: str) -> Verlauf:
    """Die erste der drei Aufgaben des Verhaltens j im Testlager `lager`."""
    f, l, i = C.FAMILIEN.index(fam), C.TEST_LAGER.index(lager), C.PLANER.index(planer)
    e = j * C.JE_VERHALTEN
    n = int(daten["spur_n"][f, l, j, i])
    zuege = tuple(int(a) for a in daten["spur_zuege"][f, l, j, i, :n])
    zustaende = tuple(tuple(int(v) for v in z) for z in daten["spur_zustaende"][f, l, j, i, :n + 1])
    gewichte = tuple(tuple(int(g) for g in z) for z in daten["spur_gewichte"][f, l, j, :n + 1]) if planer == "filter" else ()
    return Verlauf(int(daten["erg"][f, l, e, i]), bool(daten["tot"][f, l, e, i]), zuege, zustaende, gewichte)


def lagerplan(daten: dict, lager: int) -> tuple:
    """(Regale, Stellplätze, Stationen A, B, C) als Feldnummern."""
    l = C.TEST_LAGER.index(lager)
    return tuple(tuple(int(v) for v in daten[k][l]) for k in ("regale", "ziele", "stationen"))
