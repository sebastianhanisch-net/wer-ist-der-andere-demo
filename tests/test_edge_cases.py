"""Randfälle: Auswahl der Zufallsanteile, Gewichtsbytes, Standardfehler, Grenzen der eingefrorenen Verläufe."""

import numpy as np
import pytest

import wda_constants as C
import wda_daten as D
import wda_evaluation as E
import wda_fall as F

H = C.HORIZONT


def test_eps_wahl_mehr_geloest_gewinnt_dann_weniger_zuege_dann_groesserer_anteil():
    raster = (0.0, 0.5, 1.0)
    erg = np.array([[[5, 31]], [[5, 30]], [[5, 31]]])                  # [Raster, Lager, Aufgabe]
    assert E.waehle_eps(erg, raster) == 0.5                            # als einziger beide gelöst
    erg = np.array([[[5, 30]], [[5, 29]], [[5, 30]]])
    assert E.waehle_eps(erg, raster) == 0.5                            # gleich viele gelöst, weniger Züge
    erg = np.array([[[5, 29]], [[5, 29]], [[5, 29]]])
    assert E.waehle_eps(erg, raster) == 1.0                            # völlig gleich: der größere Anteil


def test_gelöst_genau_mit_dem_dreissigsten_zug():
    erg = np.full((1, 1, 5), H, dtype=np.uint8)
    erg[0, 0, 1] = H + 1
    assert E.geloest(erg, "bekannt")[0, 0] == 1.0 and E.geloest(erg, "filter")[0, 0] == 0.0


def test_gewichte_als_bytes():
    assert list(F.als_bytes([0.0, 1.0, 0.5, 1e-9])) == [0, 255, 128, 1]


def test_mittel_se_ein_lager_hat_keinen_standardfehler():
    assert E.mittel_se(np.array([[1.0, 0.0]])) == {"wert": 50.0, "se": 0.0, "faelle": 2}


def test_mittel_se_ueber_lager():
    r = E.mittel_se(np.array([[1.0, 1.0], [0.0, 0.0]]))
    assert r["wert"] == 50.0 and r["se"] == pytest.approx(50.0)         # Lagermittel 1 und 0: s = 0,7071, SE = s / Wurzel(2) = 0,5


def test_maske_schiebt_folgt_der_familienreihenfolge():
    maske = E.maske_schiebt()
    assert len(maske) == 36 and maske.sum() == 18 and not maske[0] and maske[3]
    import pn_fremd as pf
    for fam in C.FAMILIEN:
        assert [m[3] for m in pf.familie(fam)] == [C.schiebt(j) for j in range(12)]


def test_namen_der_verhalten_passen_zur_familie_des_kerns():
    import pn_fremd as pf
    regel = {"rechts": "dreht rechts", "links": "dreht links", "kehrt": "kehrt um"}
    paar = {(0, 1): "pendelt A–B", (0, 2): "pendelt A–C", (1, 2): "pendelt B–C"}
    for fam in C.FAMILIEN:
        for j, mit in enumerate(pf.familie(fam)):
            kopf = regel[mit[1]] if fam == "P" else paar[mit[1]]
            takt = "jeden Schritt" if mit[2] == 1 else "jeden zweiten"
            assert C.verhalten_name(fam, j) == f"{kopf}, {takt}, {'schiebt' if mit[3] else 'schiebt nicht'}"
    assert len(C.VERHALTEN) == 24 and C.auswahl_name(0).startswith("P1 ·") and C.auswahl_name(23).startswith("A12 ·")


@pytest.mark.parametrize("planer", C.PLANER)
def test_jeder_eingefrorene_verlauf_ist_stimmig(daten, planer):
    """Alle 30 Lager, beide Familien, zwölf Verhalten: Länge, Startlage, gültige Felder, Lösung am Ende."""
    for lager in C.TEST_LAGER:
        regale, ziele, _ = D.lagerplan(daten, lager)
        ziele_menge = set(ziele)
        for fam in C.FAMILIEN:
            for j in range(12):
                v = D.verlauf(daten, lager, fam, j, planer)
                assert 1 <= len(v.zuege) <= H and len(v.zustaende) == len(v.zuege) + 1
                assert all(0 <= a <= 4 for a in v.zuege)
                for p1, p2, uns, er in v.zustaende:
                    felder = (p1, p2, uns, er)
                    assert not set(felder) & set(regale) and all(0 <= f < 25 for f in felder)
                    assert p1 != p2 and uns != er and uns not in (p1, p2) and er not in (p1, p2)
                am_ziel = set(v.zustaende[-1][:2]) == set(ziele)
                if v.schritte <= H:
                    assert v.schritte == len(v.zuege) and am_ziel and not v.ohne_weg
                else:
                    assert len(v.zuege) == H
                    # am Ziel und doch ungelöst geht nur, wenn erst der andere im letzten Zug die letzte Palette geschoben hat
                    assert not am_ziel or set(v.zustaende[-2][:2]) != ziele_menge
                if planer == "filter":
                    assert len(v.gewichte) == len(v.zustaende) and all(len(g) == 12 for g in v.gewichte)
                    assert v.moeglich[0] == 12 and v.gewichte[0][j] > 0 and all(g[j] > 0 for g in v.gewichte)
                    assert all(a >= b for a, b in zip(v.moeglich, v.moeglich[1:]))      # es wird nur gestrichen


def test_filter_kann_nicht_schneller_sein_als_bekanntes_verhalten(daten):
    erg = daten["erg"].astype(int)
    b = C.PLANER.index("bekannt")
    for i in range(len(C.PLANER)):
        assert (erg[..., i] >= erg[..., b]).all(), C.PLANER[i]
