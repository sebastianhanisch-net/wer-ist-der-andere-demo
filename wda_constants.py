"""Feste Annahmen des Versuchs, Namen der Verhalten und Farben. Nur Standardbibliothek: die App rechnet nichts nach, sie liest eingefrorene Zahlen."""

FAMILIEN = ("P", "A")
FAMILIE_NAME = {"P": "Patrouille", "A": "Aufträge"}

TEST_LAGER = tuple(range(10000, 10030))        # hier wird gemessen
ABSTIMM_LAGER = tuple(range(20000, 20010))     # nur hier werden die Zufallsanteile gewählt
LAGER_MIN, LAGER_MAX = TEST_LAGER[0], TEST_LAGER[-1]

HORIZONT = 30                                  # Züge, die für eine Aufgabe zur Verfügung stehen
JE_VERHALTEN = 3                               # Aufgaben je Verhalten und Lager
AUFGABEN_JE_FAMILIE = len(TEST_LAGER) * 12 * JE_VERHALTEN

EPS_RASTER = (0.0, 0.3, 0.6, 0.9, 1.0)         # Anteil des Zufallszugs bei wiederholter Lage
EPS_STEHT = 1.0                                # aus Stück 1 der Reihe übernommen, hier nicht neu gewählt
RATEN_P = 0.5                                  # „geraten“: mit dieser Wahrscheinlichkeit weiter in der letzten Richtung
ALPHA = 0.25                                   # Gewicht des geratenen Anteils neben den gezählten Beobachtungen
SCHIEBEN = {"P": False, "A": True}             # vorgegeben für „geraten“ und „gezählt“, nicht gelernt
N_SCHAU = 1000                                 # beobachtete Schritte für „gezählt“

PLANER = ("bekannt", "filter", "steht", "geraten", "gezaehlt")
ABZUSTIMMEN = ("filter", "geraten", "gezaehlt")
NAMEN = {"bekannt": "Verhalten bekannt", "filter": "Filter", "steht": "„er bleibt stehen“", "geraten": "geraten", "gezaehlt": "gezählt"}
EINFACHE = ("steht", "geraten")                # die einfachen Vorgehen ohne Liste und ohne Zuschauen
SPUR_ZEITEN = (1, 5, 10)                       # Zeitpunkte, an denen die Zahl der noch möglichen Verhalten gezählt wird

ZUEGE = ("oben", "unten", "links", "rechts", "warten")

_REGELN = ("dreht rechts", "dreht links", "kehrt um")
_PAARE = ("A–B", "A–C", "B–C")


def verhalten_name(fam: str, j: int) -> str:
    """Name des Verhaltens Nummer j (0 bis 11) in der Reihenfolge von pn_fremd.familie()."""
    takt = "jeden Schritt" if (j // 2) % 2 == 0 else "jeden zweiten"
    schieben = "schiebt" if j % 2 else "schiebt nicht"
    kopf = _REGELN[j // 4] if fam == "P" else f"pendelt {_PAARE[j // 4]}"
    return f"{kopf}, {takt}, {schieben}"


def kurz_name(fam: str, j: int) -> str:
    return f"{fam}{j + 1} ({verhalten_name(fam, j)})"


def schiebt(j: int) -> bool:
    return j % 2 == 1


VERHALTEN = tuple((fam, j) for fam in FAMILIEN for j in range(12))     # Reihenfolge der Auswahl in der Seitenleiste


def auswahl_name(i: int) -> str:
    fam, j = VERHALTEN[i]
    return f"{fam}{j + 1} · {FAMILIE_NAME[fam]}: {verhalten_name(fam, j)}"


# Voreinstellung: ein ausgesuchtes Beispiel (siehe README, Abschnitt „Voreingestelltes Beispiel“)
DEFAULT_LAGER = 10002
DEFAULT_VERHALTEN = 13      # Familie A, Verhalten 2

COLOR_FILTER = "#2F6B65"
COLOR_BEKANNT = "#4c78a8"
COLOR_STEHT = "#b0b0b0"
COLOR_GERATEN = "#d99a3d"
COLOR_GEZAEHLT = "#8a63a8"
COLOR_UNS = "#2F6B65"
COLOR_ER = "#c0504d"
COLOR_PALETTE = "#b8860b"
COLOR_REGAL = "rgba(110,110,110,0.85)"
FARBE = {"bekannt": COLOR_BEKANNT, "filter": COLOR_FILTER, "steht": COLOR_STEHT, "geraten": COLOR_GERATEN, "gezaehlt": COLOR_GEZAEHLT}
