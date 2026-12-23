# Wer ist der andere? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-wer-ist-der-andere-demo.streamlit.app/)**

Zweites der drei Schlussstücke „Wenn einer nicht mitmacht“ der Linie „Viele Fahrzeuge, eine Fläche“: In einem kleinen Palettenlager fährt ein fremder Stapler nach einem von zwölf Verhalten, welches, sieht unser Stapler nicht. Er schaut zu, streicht alles, was nicht zur Beobachtung passt, und wählt seinen Zug nach dem, was übrig ist.

Nachbarn: `um-den-anderen-herum-demo` (davor; der andere wird als stehend oder geradeaus fahrend angenommen) und `der-andere-reagiert-demo` (danach; der andere reagiert auf uns). Die drei Stücke nutzen eine eigene kleine Lagerwelt mit Paletten zum Schieben, **nicht** die Fläche der ersten acht Stücke der Linie.

## Warum dieses Problem

Wer neben einem anderen fährt, dessen Regel er nicht kennt, kann ihn als stehendes Hindernis behandeln oder versuchen, ihn aus dem Verlauf zu erschließen. Die Kernfrage: Reicht es, alle Möglichkeiten zu behalten, die noch zur Beobachtung passen, und über sie zu mitteln, und was tut man, wenn man die Möglichkeiten gar nicht aufschreiben kann?

## Modell

* **Lager:** 5×5 Felder, 3 Regale, 2 Paletten und 2 Stellplätze; unser Stapler fährt nach oben, unten, links, rechts oder wartet und schiebt die Paletten (ziehen geht nicht). Je Zug fährt erst unser Stapler, dann der fremde. 30 Züge je Aufgabe; ob sie gelöst ist, wird nach unserem Zug geprüft (schiebt der andere die letzte Palette hin, zählt das erst mit unserem nächsten Zug, nach dem 30. Zug nicht mehr). Lager und Aufgaben werden mit festem Zufalls-Seed (20261222, SplitMix64) gezogen.
* **Familie P (Patrouille):** fährt geradeaus, dreht bei Hindernis rechts, links oder um. **Familie A (Aufträge):** pendelt zwischen zwei von drei Stationen. Je Familie zwölf Verhalten: drei Drehregeln bzw. Stationspaare × jeden oder jeden zweiten Schritt × mit oder ohne Paletten schieben.
* **Voraussetzung:** Er folgt immer seiner Regel, sein Verhalten steht in der Liste, und alle Positionen sind sichtbar.
* **Aufgaben:** 30 Testlager (10000 bis 10029) mal 12 Verhalten mal 3 Startlagen, also 1080 Aufgaben je Familie. Der Start: Unser Feld und die Paletten brauchen ohne den anderen mindestens 8 Züge, sein Feld und sein innerer Zustand sind zufällig.

Die Formeln stehen im Expander **📐 Mathematische Formulierung** der App.

## Methodik

| Verfahren | Was es weiß | Wie es den Zug wählt |
|---|---|---|
| Verhalten bekannt | Regel, Richtung, Auftrag, Takt | kürzester Weg (Vergleich) |
| Filter | die Liste der zwölf Verhalten | Gewicht 1/12 je Verhalten, nach jeder Beobachtung streichen, mittlere Restzüge (Sackgasse 100) minimieren (QMDP) |
| „er bleibt stehen“ | nichts | plant, als stünde der andere (Stück davor) |
| geraten | nichts | mit ½ in der zuletzt gesehenen Richtung weiter, sonst alle fünf Züge gleich; erwartete Restzüge |
| gezählt | 1000 beobachtete Schritte desselben Staplers im selben Lager | wie geraten, mit gezählten statt geratenen Häufigkeiten ((Zählwert + ¼ · geratener Anteil) / (Beobachtungen + ¼)) |

* Gleichstände: der erste Zug in der Reihenfolge oben, unten, links, rechts, warten.
* Ist jede Möglichkeit unlösbar, zieht der Filter wie „er bleibt stehen“.
* Kehrt dieselbe Lage wieder, zieht jeder Planer außer „bekannt“ mit festem Anteil zufällig (nur unter Zügen, nach denen die Karte ohne den anderen lösbar bleibt). Der Anteil wurde auf 10 anderen Lagern (20000 bis 20009) aus 0 / 0,3 / 0,6 / 0,9 / 1,0 gewählt; „er bleibt stehen“ behält 1,0 aus dem Stück davor.

| Familie | Filter | geraten | gezählt |
|---|---|---|---|
| P | 0,3 | 0,6 | 1,0 |
| A | 0,3 | 0,9 | 0,9 |

* **Vorgegeben, nicht gelernt:** ob der andere Paletten schiebt („geraten“, „gezählt“: Familie P nein, Familie A ja, für alle zwölf). Auch das Gedächtnis (letzte Fahrtrichtung; stand er zuletzt?) ist auf diese Familien zugeschnitten.
* **Wertiteration** (geraten, gezählt): höchstens 50 Durchläufe ab dem Abstand ohne den anderen, Abbruch bei größter Änderung unter 0,05. 778 von 780 Tafeln brauchten alle 50, die Werte sind also nicht auskonvergiert.
* Die App rechnet nichts: Verläufe und Tabellen sind eingefroren (`tools/wda_messen.py`, Prüfung mit `--check`).

## Befunde (gemessen, keine Behauptungen)

Alle Anteile: gelöst in 30 Zügen in Prozent, ± ein Standardfehler über die 30 Testlager, 1080 Aufgaben je Familie, Familien selbst entworfen. Differenzen gepaart je Aufgabe.

### Mit Liste

| Verfahren | P | A |
|---|---|---|
| Verhalten bekannt | 92,5 ± 1,0 | 84,0 ± 2,0 |
| Filter | 89,9 ± 1,7 | 81,1 ± 2,4 |
| „er bleibt stehen“ | 78,0 ± 2,1 | 69,1 ± 2,7 |
| bekannt minus Filter (gepaart) | 2,6 ± 0,8 | 2,9 ± 0,7 |
| Filter minus „steht“ (gepaart) | 11,9 ± 1,2 | 12,0 ± 1,5 |
| davon: er schiebt | 20,9 ± 2,0 | 15,9 ± 2,1 |
| davon: er schiebt nicht | 3,0 ± 1,0 | 8,1 ± 1,4 |

Der Filter löst mehr als „er bleibt stehen“ (gepaart 11,9 Punkte in Familie P, 12,0 in Familie A) und bleibt 2,6 bzw. 2,9 Punkte hinter dem bekannten Verhalten, gemessen auf diesen 30 Lagern und zwölf Verhalten je Familie. Der Vorsprung ist größer, wenn der andere Paletten schiebt (20,9 bzw. 15,9 Punkte), als wenn er nicht schiebt (3,0 bzw. 8,1 Punkte).

### Wie weit kommt das Erschließen?

Noch laufende Aufgaben (Familie P / A), nach so vielen Zügen:

| Züge | noch mögliche Verhalten | Gewicht auf dem richtigen |
|---|---|---|
| 1 | 10,8 / 9,2 | 11 % / 13 % |
| 5 | 3,1 / 3,6 | 47 % / 36 % |
| 10 | 2,0 / 2,5 | 59 % / 54 % |

Die Mittel gelten über die jeweils noch laufenden Aufgaben (nach 10 Zügen 845 von 1080 in Familie P, 860 von 1080 in Familie A). Von den Aufgaben, die mit bekanntem Verhalten in 30 Zügen gelöst werden, vom jeweiligen Planer aber nicht, endeten beim Filter 6 von 28 (Familie P) und 10 von 31 (Familie A) in einer Lage, aus der auch mit bekanntem Verhalten kein Weg mehr führt; bei „er bleibt stehen“ waren es 118 von 157 und 98 von 161. (Das Stück davor zählt für „er bleibt stehen“ anders: Ausgangsmenge sind dort die Aufgaben, die mit bekanntem Verhalten in bis zu 100 Schritten lösbar sind, deshalb stehen dort 121 von 174 und 105 von 188.)

### Ohne Liste

| Verfahren | P | A |
|---|---|---|
| „er bleibt stehen“ | 78,0 ± 2,1 | 69,1 ± 2,7 |
| geraten | 82,9 ± 1,8 | 66,6 ± 2,9 |
| gezählt (1000 Schritte) | 81,7 ± 1,9 | 76,2 ± 2,7 |
| Filter (mit Liste) | 89,9 ± 1,7 | 81,1 ± 2,4 |
| gezählt minus „steht“ (gepaart) | +3,7 ± 0,9 | +7,1 ± 1,5 |
| gezählt minus geraten (gepaart) | −1,2 ± 0,7 | +9,6 ± 1,5 |
| Filter minus gezählt (gepaart) | +8,2 ± 1,0 | +4,9 ± 0,6 |

Bei Aufträgen (Familie A) hilft Zuschauen im Mittel: „gezählt“ löst 7,1 Punkte mehr als „er bleibt stehen“, das dort der bessere der beiden einfachen Planer ist, und 4,9 Punkte weniger als der Filter mit Liste. Der Vorsprung vor „er bleibt stehen“ stammt aber von den schiebenden Verhalten (+13,7 ± 2,3 Punkte); bei den nicht schiebenden ist er nicht messbar (+0,6 ± 1,5). Bei der Patrouille (Familie P) bringt das Zählen gegenüber dem bloßen Raten nichts Messbares (−1,2 ± 0,7 Punkte, innerhalb der Unsicherheit), auch nicht bei Patrouillen, die Paletten schieben (−2,0 ± 1,2). Beide liegen dort über „er bleibt stehen“ (gezählt +3,7, geraten +4,9 Punkte, gepaart).

## Voreingestelltes Beispiel

Beim Start zeigt die App Lager 10002 mit Verhalten A2 (pendelt A–B, jeden Schritt, schiebt). Das ist ein **ausgesuchtes**, kein typisches Beispiel: Gesucht wurde unter allen Paaren aus Lager und Verhalten (je die erste Startlage) ein Fall, den der Filter in höchstens 20 Zügen löst und „er bleibt stehen“ nicht, und bei dem erst nach 4 bis 8 Zügen feststeht, wer der andere ist (mindestens fünf verschiedene Stufen, mindestens 4 Züge vor dem Ende). 4 von 720 erfüllen das, genommen ist der erste. Filter und bekanntes Verhalten brauchen dort 11 Züge; die Zahl der möglichen Verhalten fällt 12, 8, 4, 4, 4, 2, 1.

## Ehrliche Grenzen

* Nur 5×5-Felder, 2 Paletten, 30 Züge; zwei selbst entworfene Familien mit je zwölf Verhalten. Keine Aussage über größere Lager oder wirkliche Lager.
* Verhalten außerhalb der Liste, ein anderer, der manchmal von seiner Regel abweicht, und verborgene Positionen sind hier nicht gemessen.
* Der Filter entscheidet unter Unsicherheit nicht optimal: QMDP tut so, als wäre ab dem nächsten Zug alles bekannt, und fährt nie los, um etwas herauszufinden.
* „gezählt“ wurde nur mit 1000 beobachteten Schritten gemessen, am selben Stapler im selben Lager.
* Dass ein Planer lernt, ist nicht behauptet: er zählt.

## Befunde und Korrekturen gegenüber dem Plan

Vor der Messung waren acht Erwartungen mit Schwellen festgehalten; sieben trafen ein, eine nicht:

* **Nicht eingetroffen:** Erwartet war, dass „gezählt“ bei Patrouillen, die Paletten schieben, um mehr als zwei Standardfehler schlechter ist als der beste einfache Planer. Gemessen sind −2,0 ± 1,2 Punkte; deshalb steht nirgends, dass Zählen dort schadet.
* Die Wertiteration brach nur in 2 von 780 Tafeln vor dem 50. Durchlauf ab; 778 von 780 brauchten alle Durchläufe.

## Verifikation

**133 Tests** (`pytest tests/`):

* **Handbeispiel** auf 3×3 Feldern mit Bruchzahlen: Gewichte 24, 4, 3, 1 noch mögliche Fälle, Züge rechts, rechts, unten, links, gelöst in 4 Zügen.
* **Orakel mit anderem Rechenweg** (eigene Geometrie und Regeln in `tests/unabhaengig.py`): Züge des anderen gegen die Übergangstabellen, Züge bei bekanntem Verhalten gegen eine Vorwärtssuche, Gewichte des Filters gegen das Auszählen aller Anfangsmöglichkeiten, Zugwahl auf 3×3-Zufallslagern gegen eine Bruchrechnung, Zählen und Wertiteration gegen eine zweite Fassung.
* Randfälle, Verdikte an beiden Seiten der Schwellen, die Zahlen der Tabellen aus den eingefrorenen Ergebnissen, je Familie ein Lager neu gerechnet, Prüfsummen des Messkerns, Oberfläche mit AppTest.

`python tools/wda_messen.py --check` rechnet alle eingefrorenen Ergebnisse neu und vergleicht (Messung dieser README, nicht im Test).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App; rechnet nichts, liest die eingefrorenen Dateien |
| `wda_constants.py` | Annahmen des Versuchs, Namen der Verhalten, Farben |
| `wda_daten.py` | eingefrorene Verläufe und Zahlen laden |
| `wda_evaluation.py` | Anteile, Standardfehler, Verdikte als reine Funktionen |
| `wda_visualization.py`, `wda_layout.py`, `wda_presets.py` | Abbildungen, fester Kopf, Permalink |
| `wda_fall.py`, `wda_suche.py`, `wda_zaehlen.py` | Vorrechnen: Aufgaben spielen, schnelle Rückwärtssuche, „geraten“ und „gezählt“ |
| `pm_rng.py`, `pm_welt.py`, `pn_fremd.py`, `pn_agenten.py` | unveränderte Kopien des Messkerns (Lager, Regeln, Filter); Prüfsumme im Test |
| `modul_frisch.py` | Hilfsmodule nach einem Update neu laden |
| `tools/wda_messen.py` | Messung; `--check` rechnet alles neu und vergleicht |
| `wda_zahlen.json`, `data/wda_verlaeufe.npz` | eingefrorene Zahlen (auch für die Tabelle im Stück danach) und Verläufe |
| `tests/` | Handbeispiel, Orakel, Randfälle, Verdikte, Zahlen, Oberfläche |

## Bewusst nicht enthalten

* Keine Live-Rechnung: Ein Lager der Familie P mit allen Tabellen braucht rund eine Minute.
* Keine Presets, kein Zufalls-Seed-Regler, kein PDF-Export: die App hat die zwei Regler Lager und Verhalten.
* Kein Vergleich „mit der wahrscheinlichsten Möglichkeit planen“ gegen „alle mitteln“; dazu siehe die Reihe zu teilbeobachtbaren Entscheidungen.
* Kein Netz statt Zählen.

## Literatur (im gelesenen Umfang)

* A. Cassandra, L. Kaelbling, J. Kurien, *Acting under uncertainty*, Brown University CS-96-17 / IROS 1996: QMDP als über die Unsicherheit gemittelter Q-Wert.
* S. Albrecht, P. Stone, *Autonomous agents modelling other agents*, Artificial Intelligence 2018 (Abschnitte 4.2 und 4.8): Schließen über eine endliche Menge von Verhaltenstypen.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly und NumPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
