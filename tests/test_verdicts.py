"""Verdikte als reine Funktionen: beide Seiten jeder Schwelle und jede Zahl im Text an handgesetzten Werten."""

import wda_evaluation as E

H = E.H


def _d(wert, se):
    return {"wert": wert, "se": se, "faelle": 1080}


def _anteil(wert):
    return _d(wert, 1.0)


# ------------------------------------------------------------------ Wer ist er?

def test_wer_bekannt_ungeloest():
    art, text = E.verdict_wer(H + 1, H + 1, [12, 4], False)
    assert art == "info" and text == "Auch mit bekanntem Verhalten lässt sich diese Aufgabe nicht in 30 Zügen lösen."


def test_wer_filter_ungeloest_festgefahren_oder_nicht():
    art, text = E.verdict_wer(H + 1, 7, [12, 4], True)
    assert art == "warning" and text == ("Mit bekanntem Verhalten ließe sie sich in 7 Zügen lösen. Der Filter hat sich festgefahren: Von seiner letzten "
                                          "Lage führt auch mit bekanntem Verhalten kein Weg mehr zum Ziel.")
    art, text = E.verdict_wer(H + 1, 7, [12, 4], False)
    assert art == "warning" and text == "Mit bekanntem Verhalten ließe sie sich in 7 Zügen lösen. Der Filter schafft die Aufgabe nicht in 30 Zügen."


def test_wer_an_der_grenze_von_30_schritten():
    assert E.verdict_wer(H, H, [12, 3], False)[0] == "info"                       # in genau 30 gelöst zählt als gelöst
    assert E.verdict_wer(H + 1, H, [12, 3], False)[0] == "warning"


def test_wer_nach_k_schritten_nur_noch_ein_verhalten():
    art, text = E.verdict_wer(6, 4, [12, 5, 2, 1, 1, 1, 1], False)
    assert art == "success"
    assert text == ("Nach 3 Zügen ist nur noch ein Verhalten möglich, das wirkliche. Der Filter löst die Aufgabe in 6 Zügen, "
                    "mit bekanntem Verhalten ginge es in 4 Zügen.")
    art, text = E.verdict_wer(3, 3, [12, 1, 1, 1], False)
    assert text.startswith("Nach 1 Zug ist nur noch ein Verhalten möglich")


def test_wer_geloest_bevor_feststand_wer_er_ist():
    art, text = E.verdict_wer(3, 3, [12, 5, 2, 2], False)
    assert art == "info"
    assert text == ("Der Filter löst die Aufgabe in 3 Zügen, bevor feststeht, wer der andere ist: Noch sind 2 Verhalten möglich. "
                    "Mit bekanntem Verhalten ginge es in 3 Zügen.")


def test_steht_fest_ab():
    assert E.steht_fest_ab([12, 3, 1, 1]) == 2 and E.steht_fest_ab([12, 3, 2]) is None


# ------------------------------------------------------------------ Ein Fall

def test_fall_alle_fuenf_ausgaenge():
    assert E.verdict_fall(H + 1, H + 1, H + 1) == ("info", "Auch mit bekanntem Verhalten lässt sich diese Aufgabe nicht in 30 Zügen lösen.")
    assert E.verdict_fall(4, H, H) == ("success", "Der Filter und „er bleibt stehen“ lösen die Aufgabe beide in höchstens 30 Zügen.")
    assert E.verdict_fall(4, 4, H + 1) == ("success", "Von diesen beiden schafft nur der Filter die Aufgabe in 30 Zügen, "
                                                      "„er bleibt stehen“ schafft sie nicht.")
    assert E.verdict_fall(4, H + 1, 9) == ("warning", "Von diesen beiden schafft nur „er bleibt stehen“ die Aufgabe in 30 Zügen, "
                                                      "der Filter schafft sie nicht.")
    assert E.verdict_fall(4, H + 1, H + 1) == ("warning", "Weder der Filter noch „er bleibt stehen“ löst die Aufgabe in 30 Zügen; "
                                                          "mit bekanntem Verhalten wäre das möglich.")


# ------------------------------------------------------------------ Lohnt sich das Erschließen?

def _block(filter_steht, nicht):
    return {"alle": {"bekannt": _anteil(92.46), "filter": _anteil(89.94), "steht": _anteil(78.04)},
            "diff": {"filter_steht": filter_steht, "filter_steht_schiebt_nicht": nicht}}


def test_lohnt_deutlich_und_schrumpft():
    art, text = E.verdict_lohnt("P", _block(_d(11.9, 1.2), _d(3.0, 1.0)))
    assert art == "success"
    assert text == ("Familie P: In 30 Zügen löst der Filter 89,9 % der Aufgaben, mit bekanntem Verhalten sind es 92,5 %, "
                    "mit „er bleibt stehen“ 78,0 %. Schiebt er keine Paletten, schrumpft der Vorsprung des Filters vor "
                    "„er bleibt stehen“ auf 3,0 Punkte.")


def test_lohnt_ohne_schieben_innerhalb_der_unsicherheit():
    text = E.verdict_lohnt("P", _block(_d(11.9, 1.2), _d(1.9, 1.0)))[1]
    assert text.endswith("auf 1,9 Punkte (innerhalb der Unsicherheit).") and "schrumpft der Vorsprung" in text
    text = E.verdict_lohnt("P", _block(_d(11.9, 1.2), _d(2.1, 1.0)))[1]
    assert text.endswith("auf 2,1 Punkte.") and "schrumpft der Vorsprung" in text


def test_lohnt_vorsprung_groesser_ohne_schieben_wird_nicht_als_schrumpfen_bezeichnet():
    text = E.verdict_lohnt("A", _block(_d(5.0, 1.0), _d(8.0, 1.0)))[1]
    assert "schrumpft" not in text and "beträgt der Vorsprung des Filters vor „er bleibt stehen“ 8,0 Punkte" in text


def test_lohnt_zwei_standardfehler():
    assert E.verdict_lohnt("P", _block(_d(2.1, 1.0), _d(1.0, 1.0)))[0] == "success"
    art, text = E.verdict_lohnt("P", _block(_d(1.9, 1.0), _d(1.0, 1.0)))
    assert art == "info" and "innerhalb der Unsicherheit" in text
    art, text = E.verdict_lohnt("P", _block(_d(-2.1, 1.0), _d(1.0, 1.0)))
    assert art == "warning" and "weniger" in text


# ------------------------------------------------------------------ Ohne Liste

def _ohne(diff, schiebt, bester="geraten", nicht=None):
    weg = {"gezaehlt": _anteil(75.7), "steht": _anteil(69.3), "geraten": _anteil(66.7), "filter": _anteil(81.1)}
    return weg, {"bester_einfacher": bester, "diff": diff, "diff_schiebt": schiebt, "diff_schiebt_nicht": nicht or _d(3.0, 1.0)}


def test_ohne_liste_mehr():
    weg, o = _ohne(_d(6.5, 1.9), _d(5.0, 2.0), "steht")
    art, text = E.verdict_ohne_liste("A", weg, o)
    assert art == "success"
    assert text == ("Familie A: „gezählt“ löst 75,7 % der Aufgaben in 30 Zügen, mehr als „er bleibt stehen“ (69,3 %), das bessere der "
                    "beiden einfachen Vorgehen. Mit der Liste sind es 81,1 %.")


def test_ohne_liste_weniger_und_schadet():
    weg, o = _ohne(_d(-1.7, 0.8), _d(-3.7, 1.5))
    art, text = E.verdict_ohne_liste("P", weg, o)
    assert art == "warning"
    assert text == ("Familie P: „gezählt“ löst weniger Aufgaben als „geraten“: 75,7 % gegen 66,7 %. "
                    "Schiebt er Paletten, schadet das Zählen.")


def test_ohne_liste_innerhalb_der_unsicherheit_an_beiden_schwellen():
    for diff in (_d(1.9, 1.0), _d(-1.9, 1.0)):
        weg, o = _ohne(diff, _d(0.0, 1.0))
        art, text = E.verdict_ohne_liste("P", weg, o)
        assert art == "info" and "innerhalb der Unsicherheit" in text and "schadet" not in text
    weg, o = _ohne(_d(2.1, 1.0), _d(0.0, 1.0))
    assert E.verdict_ohne_liste("P", weg, o)[0] == "success"
    weg, o = _ohne(_d(-2.1, 1.0), _d(0.0, 1.0))
    assert E.verdict_ohne_liste("P", weg, o)[0] == "warning"


def test_ohne_liste_schadet_nur_unter_zwei_standardfehlern():
    weg, o = _ohne(_d(0.0, 1.0), _d(-1.9, 1.0))
    assert "schadet" not in E.verdict_ohne_liste("P", weg, o)[1]
    weg, o = _ohne(_d(0.0, 1.0), _d(-2.1, 1.0))
    assert E.verdict_ohne_liste("P", weg, o)[1].endswith(" Schiebt er Paletten, schadet das Zählen.")


def test_ohne_liste_vorsprung_nur_von_den_schiebenden():
    """Der Zusatz erscheint nur, wenn der Vorsprung gesichert ist, bei den Schiebenden auch, bei den anderen nicht."""
    weg, o = _ohne(_d(7.1, 1.5), _d(13.7, 2.3), "steht", _d(0.6, 1.5))
    text = E.verdict_ohne_liste("A", weg, o)[1]
    assert text.endswith(" Der Vorsprung stammt von den schiebenden Verhalten (+13,7 Punkte); schiebt er keine Paletten, liegt der "
                         "Unterschied innerhalb der Unsicherheit (+0,6 Punkte).")
    weg, o = _ohne(_d(7.1, 1.5), _d(13.7, 2.3), "steht", _d(-0.6, 1.5))
    assert "(−0,6 Punkte)" in E.verdict_ohne_liste("A", weg, o)[1]
    for schiebt, nicht in ((_d(13.7, 2.3), _d(3.1, 1.5)), (_d(3.0, 2.0), _d(0.6, 1.5))):
        weg, o = _ohne(_d(7.1, 1.5), schiebt, "steht", nicht)
        assert "stammt" not in E.verdict_ohne_liste("A", weg, o)[1]


def test_zahl_mit_komma():
    assert E.zahl(89.94) == "89,9" and E.zahl(0.3) == "0,3"
