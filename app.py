"""Wer ist der andere? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Zweites der drei Schlussstücke „Wenn einer nicht mitmacht“ der Linie „Viele Fahrzeuge, eine Fläche“: In einem kleinen Palettenlager fährt ein fremder
Stapler nach einem von zwölf Verhalten, welches, sieht unser Stapler nicht. Ein Filter streicht, was nicht zur Beobachtung passt, und mittelt über den
Rest. Alle Verläufe und Zahlen sind vorgerechnet (tools/wda_messen.py).

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import wda_constants as C
import wda_daten as D
import wda_evaluation as E
from wda_layout import dunkles_design, kopf_css
from wda_presets import SETTING_SPECS, init_session_state_defaults, load_permalink_settings, sync_query_params
from wda_visualization import build_gewichte, build_lager, build_lohnt, build_ohne_liste

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Wer ist der andere? – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _zahlen():
    return D.lade_zahlen()


@st.cache_data(show_spinner=False)
def _verlaeufe():
    return D.lade_verlaeufe()


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in wda_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🕵️ Wer ist der andere?")
st.markdown(
    """
In einem kleinen Palettenlager fährt ein **fremder Stapler** nach einem von **zwölf Verhalten**. Welches es ist, sieht unser Stapler nicht. Er schaut
zu, **streicht** alles, was nicht zur Beobachtung passt, und wählt seinen Zug nach dem, was übrig ist. Im Stück davor (`um-den-anderen-herum-demo`)
nimmt er stattdessen an, der andere bleibe stehen oder fahre geradeaus; im Stück danach (`der-andere-reagiert-demo`) wartet der andere oder weicht
aus, wenn wir neben ihm stehen. Die Lagerwelt ist klein und selbst gebaut, **nicht** die Fläche der ersten acht Stücke der Linie.

Weiter unten: die Reiter **🕵️ Mit Liste** mit den Experimenten **🔬 Wer ist er?** und **🔬 Lohnt sich das Erschließen?** und **📋 Ohne Liste**,
dann **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/wer-ist-der-andere-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein fremder Stapler fährt nach einer festen Regel, aber welche es ist, sehen wir nicht. Unser Stapler hält eine Liste aller möglichen Regeln und streicht jede, die nicht zu dem passt, was der andere gerade getan hat. Dann nimmt er den Zug, für den im Mittel über alles noch Mögliche die wenigsten Restzüge herauskommen, gerechnet, als wäre danach alles bekannt. Ohne Liste kann er annehmen, der andere stehe, den nächsten Zug des anderen raten oder aus vielen Beobachtungen zählen. Die Demo zeigt an ausgedachten Lagern, wie nah der Planer mit Liste an den Planer herankommt, der die Regel kennt.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/wer-ist-der-andere-erklaert.html)
        """
    )
# erklaerseite:einfach:end

zahlen = _zahlen()
eps = zahlen["einstellungen"]["eps"]

with st.expander("So funktioniert Wer ist der andere?", expanded=True):
    st.markdown(
        """
1. **Das Lager:** 5 mal 5 Felder, 3 Regale, 2 Paletten und 2 Stellplätze. Wir fahren nach oben, unten, links, rechts oder warten und **schieben** die
   Paletten auf die Stellplätze (ziehen geht nicht). Je Zug fährt erst unser Stapler, dann der fremde. 30 Züge stehen zur Verfügung. Ob die Aufgabe
   gelöst ist, wird nach **unserem** Zug geprüft (schiebt der andere die letzte Palette hin, zählt das mit unserem nächsten Zug).
2. **Zwölf Verhalten je Familie:** drei Drehregeln (Familie P, Patrouille: dreht bei einem Hindernis rechts, links oder kehrt um) bzw. drei
   Stationspaare (Familie A, Aufträge: pendelt zwischen zwei von drei Stationen), jeweils jeden oder jeden zweiten Schritt und mit oder ohne
   Paletten schieben. **Er folgt immer seiner Regel.**
3. **Filter:** Am Anfang hat jedes Verhalten das Gewicht 1/12. Nach jeder Beobachtung wird gestrichen, was nicht passt.
4. **Zug wählen:** Für jeden eigenen Zug rechnet er je noch möglichem Verhalten die Restzüge bis gelöst (Sackgasse zählt 100), mittelt nach Gewicht
   und nimmt den kleinsten. Er tut so, als wäre ab dem nächsten Zug alles bekannt, und fährt nie los, nur um etwas herauszufinden. Fachlich ein
   **POMDP** (verborgen ist das Verhalten) mit der Wahlregel **QMDP**; mehr dazu in
   [Welches Verfahren wann?](https://sebastianhanisch-pomdp-verfahrenswahl-demo.streamlit.app/).
5. **Gegen Endlosschleifen:** Kehrt dieselbe Lage (alle Positionen) wieder, zieht er mit einem festen Anteil zufällig. Ist jede Möglichkeit
   unlösbar, zieht er wie mit der Annahme „er bleibt stehen“.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    st.header("⚙️ Einstellungen")
    spec = SETTING_SPECS["lager_slider"]
    lager = st.slider("Lager", spec.lo, spec.hi, key="lager_slider",
                      help="Eines der 30 Testlager; Regale, Stellplätze und Startlagen stehen mit festem Zufalls-Seed fest.")
    wahl = st.selectbox("Verhalten des anderen", range(len(C.VERHALTEN)), format_func=C.auswahl_name, key="verhalten_select",
                        help="Familie (P: Patrouille, A: Aufträge) und Nummer. Der Planer mit Filter kennt die Familie, aber nicht die Nummer.")

sync_query_params({"lager_slider": int(lager), "verhalten_select": int(wahl)})

lager, wahl = int(lager), int(wahl)
fam, j = C.VERHALTEN[wahl]
daten = _verlaeufe()
filt = D.verlauf(daten, lager, fam, j, "filter")
bekannt = D.verlauf(daten, lager, fam, j, "bekannt")
steht = D.verlauf(daten, lager, fam, j, "steht")
regale, stellplaetze, stationen = D.lagerplan(daten, lager)

reiter_liste, reiter_ohne = st.tabs(["🕵️ Mit Liste", "📋 Ohne Liste"])


def _zuege(v):
    return str(v.schritte) if v.schritte <= C.HORIZONT else f"nicht in {C.HORIZONT}"


def _mehr(v):
    """Argumente für st.metric: Mehrzüge gegen das bekannte Verhalten; ohne Unterschied ohne Farbe und Pfeil."""
    if v.schritte > C.HORIZONT or bekannt.schritte > C.HORIZONT:
        return {}
    mehr = v.schritte - bekannt.schritte
    if mehr == 0:
        return {"delta": "gleich wie bekannt", "delta_color": "off", "delta_arrow": "off"}
    return {"delta": f"{mehr:+d} gegen bekannt", "delta_color": "inverse"}


# --- Mit Liste -------------------------------------------------------------------------------------------------------------------------------

with reiter_liste:
    st.markdown("## 🎯 Ergebnis")
    st.caption(f"Lager {lager}, Verhalten {C.kurz_name(fam, j)}; Züge, bis beide Paletten am Platz sind.")
    m1, m2, m3 = st.columns(3)
    m1.metric("Filter", _zuege(filt), **_mehr(filt))
    m2.metric("Verhalten bekannt", _zuege(bekannt), delta="Referenz", delta_color="off", delta_arrow="off")
    m3.metric("„er bleibt stehen“", _zuege(steht), **_mehr(steht))

    st.subheader("🔬 Wer ist er?")
    n = len(filt.zuege)
    t = st.slider("Nach wie vielen Zügen?", 0, n, key=f"schritt_{lager}_{wahl}", help="0 = Startlage; rechts steht, was der Filter dann noch für möglich hält.")
    links, rechts = st.columns([2, 3])
    with links:
        zug = filt.zuege[t] if t < n else None
        st.plotly_chart(build_lager(regale, stellplaetze, stationen, filt.zustaende[t], zug, fam), width="stretch", key="lager_chart")
        am_platz = set(filt.zustaende[t][:2]) == set(stellplaetze)
        if zug is not None:
            st.markdown(f"Nächster Zug des Filters: **{C.ZUEGE[zug]}**."
                        + (" Der andere hat die letzte Palette geschoben; gezählt wird mit unserem nächsten Zug." if am_platz else ""))
        elif filt.schritte <= C.HORIZONT:
            st.markdown("**Gelöst:** beide Paletten stehen am Platz.")
        elif am_platz:
            st.markdown(f"**Ende** nach {C.HORIZONT} Zügen: Der andere hat erst im letzten Zug die letzte Palette geschoben; das zählt nicht mehr.")
        else:
            st.markdown(f"**Ende** nach {C.HORIZONT} Zügen, nicht gelöst.")
    with rechts:
        moeglich = filt.moeglich[t]
        st.markdown(f"**Noch möglich: {moeglich} von 12 Verhalten.**")
        st.plotly_chart(build_gewichte(filt.gewichte[t], fam, j), width="stretch", key="gewichte_chart")
    st.caption(
        "Der Pfeil zeigt unseren nächsten Zug (ein versperrter Zug ändert nichts). Paletten mit ✓ stehen auf einem Stellplatz. "
        "Der rot hervorgehobene Balken ist das wirkliche Verhalten; der Planer kennt es nicht."
        + (" A, B, C sind die drei Stationen." if fam == "A" else "")
    )
    art, text = E.verdict_wer(filt.schritte, bekannt.schritte, filt.moeglich, filt.ohne_weg)
    getattr(st, art)(text)

    st.markdown("---")
    st.subheader("🔬 Lohnt sich das Erschließen?")
    st.markdown(f"Gelöst in {C.HORIZONT} Zügen: mit bekanntem Verhalten, mit dem Filter und mit „er bleibt stehen“, je {C.AUFGABEN_JE_FAMILIE} "
                f"Aufgaben je Familie ({len(C.TEST_LAGER)} Lager mal 12 Verhalten mal {C.JE_VERHALTEN} Startlagen). Die Striche sind ein Standardfehler.")
    st.plotly_chart(build_lohnt(zahlen["lohnt"]), width="stretch", key="lohnt_chart")
    for f in C.FAMILIEN:
        art, text = E.verdict_lohnt(f, zahlen["lohnt"][f])
        getattr(st, art)(text)
    e = zahlen["erschliessen"]
    st.caption(
        "Wie schnell der Filter streicht (Mittel über die noch laufenden Aufgaben): Nach 1, 5 und 10 Zügen sind noch so viele Verhalten möglich. "
        + " ".join(f"Familie {f}: {', '.join(E.zahl(e[f][str(z)]['moeglich']) for z in C.SPUR_ZEITEN)}." for f in C.FAMILIEN)
        + f" Gelöst werden die Aufgaben trotzdem fast so oft wie mit bekanntem Verhalten (Abstand "
        f"{E.zahl(zahlen['lohnt']['P']['diff']['bekannt_filter']['wert'])} bzw. "
        f"{E.zahl(zahlen['lohnt']['A']['diff']['bekannt_filter']['wert'])} Punkte)."
    )
    art, text = E.verdict_fall(bekannt.schritte, filt.schritte, steht.schritte)
    st.markdown(f"**Ihr Fall** (Lager {lager}, Verhalten {fam}{j + 1}):")
    getattr(st, art)(text)

# --- Ohne Liste ------------------------------------------------------------------------------------------------------------------------------

with reiter_ohne:
    st.subheader("📋 Und wenn man die Verhaltensweisen nicht aufschreiben kann?")
    st.markdown(
        """
Dann kennt der Planer die zwölf Verhalten nicht. „geraten“ und „gezählt“ rechnen nur damit, **wohin der andere als Nächstes fährt**, je nach
seinem Feld und einem kurzen Gedächtnis (letzte Fahrtrichtung; stand er zuletzt?). Verglichen werden:

* **„er bleibt stehen“:** Der Planer rechnet, als stünde der andere still (das Stück davor).
* **geraten** (ohne Zuschauen): mit ½ in der zuletzt gesehenen Richtung weiter, sonst alle fünf Züge (stehen oder eine Richtung) gleich.
* **gezählt:** Der Planer schaut vorher demselben Stapler im selben Lager 1000 Schritte zu und zählt. Die Zählungen werden mit den geratenen
  Werten gemischt.
* **Filter (mit Liste):** zum Vergleich, mit den zwölf Verhalten.
        """
    )
    st.plotly_chart(build_ohne_liste(zahlen["wegweiser"]), width="stretch", key="ohne_chart")
    st.caption(
        f"Gelöst in {C.HORIZONT} Zügen, je {C.AUFGABEN_JE_FAMILIE} Aufgaben je Familie; Striche: ein Standardfehler. **Voraussetzung:** Zugeschaut wird "
        "**demselben Stapler im selben Lager** (Fahrten zu 30 Schritten aus Zufallsstarts, unser Stapler zieht dabei zufällig). Ob der andere Paletten "
        "schiebt, ist für „geraten“ und „gezählt“ **vorgegeben** (Familie P: nein, Familie A: ja), nicht gelernt; auch das Gedächtnis ist auf diese "
        "Familien zugeschnitten."
    )
    for f in C.FAMILIEN:
        art, text = E.verdict_ohne_liste(f, zahlen["wegweiser"][f], zahlen["ohne_liste"][f])
        getattr(st, art)(text)

# --- Grenzen ---------------------------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    f"""
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| Sein Verhalten steht in der Liste | Nicht gemessen. Der Reiter „Ohne Liste“ ist etwas anderes: dort sind es dieselben Staplerregeln, nur kennt der Planer die Liste nicht. | – |
| Er folgt immer seiner Regel | Nicht gemessen. Weicht er ab, kann der Filter das wirkliche Verhalten streichen. | – |
| Er richtet sich nicht nach uns | Auf uns reagiert er nur wie auf ein Hindernis: Stehen wir ihm im Weg, wartet er oder dreht ab. Gezielt Abstand zu uns hält er nicht; ein solches Verhalten ist hier nicht gemessen. | `der-andere-reagiert-demo` |
| Das Lager ist klein (5 mal 5, 2 Paletten, 30 Züge) | Größere Lager sind nicht gemessen. | – |
| Alle Positionen sind sichtbar | Verborgene Positionen sind nicht gemessen. | – |
| Zuschauen am selben Stapler im selben Lager | Mit den Zahlen eines anderen Staplers oder Lagers ist hier nichts gemessen. | – |

Die Familien sind selbst entworfen; alle Zahlen gelten nur für sie und nicht für wirkliche Lager. Die Anteile des Zufallszugs wurden auf
{len(C.ABSTIMM_LAGER)} anderen Lagern gewählt (Filter P {E.zahl(eps['P']['filter'])}, A {E.zahl(eps['A']['filter'])}; „er bleibt stehen“
{E.zahl(C.EPS_STEHT)} aus dem Stück davor).
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/wer-ist-der-andere-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist die beobachtbare Lage $x$ (Paletten, unser Stapler, fremder Stapler). Verborgen ist, welches der zwölf Verhalten $v$ der andere hat, samt seinem inneren Zustand $m$. Gesucht ist der nächste eigene Zug $a$.

| Symbol | Bedeutung |
|---|---|
| $x$ | beobachtete Lage: Felder der Paletten und beider Stapler |
| $a$ | unser Zug: oben, unten, links, rechts, warten |
| $v$, $m$ | Verhalten (1 bis 12) und sein innerer Zustand, $M_v$ Zustände je Verhalten |
| $b(v,m)$ | Gewicht (Wahrscheinlichkeit) der Möglichkeit $(v,m)$ |
| $f_v(x,m,a)$ | neue Lage und neuer Zustand, wenn er nach Verhalten $v$ zieht |
| $d_v(x,m)$ | Züge bis gelöst bei bekanntem $v$ und $m$ |
| $Q_v(x,m,a)$ | Züge bis gelöst, wenn wir jetzt $a$ ziehen |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/wer-ist-der-andere-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist die beobachtbare Lage $x$ (Paletten, unser Stapler, fremder Stapler). Verborgen ist, welches der zwölf Verhalten $v$ der
andere hat, samt seinem inneren Zustand $m$ (Blickrichtung bzw. Auftrag, bei Takt 2 auch, ob er in diesem Zug fährt). Gesucht ist der nächste eigene
Zug $a$.

| Symbol | Bedeutung |
|---|---|
| $x$ | beobachtete Lage: Felder der Paletten und beider Stapler |
| $a$ | unser Zug: oben, unten, links, rechts, warten |
| $v$, $m$ | Verhalten (1 bis 12) und sein innerer Zustand, $M_v$ Zustände je Verhalten |
| $b(v,m)$ | Gewicht (Wahrscheinlichkeit) der Möglichkeit $(v,m)$ |
| $f_v(x,m,a)$ | neue Lage und neuer Zustand, wenn er nach Verhalten $v$ zieht |
| $d_v(x,m)$ | Züge bis gelöst bei bekanntem $v$ und $m$ (Rückwärts-Breitensuche) |
| $Q_v(x,m,a)$ | Züge bis gelöst, wenn wir jetzt $a$ ziehen |

**Anfang:** $b(v,m) = \frac{1}{12} \cdot \frac{1}{M_v}$.

**Filter:** nach unserem Zug $a$ und der Beobachtung $x'$
$$b'(v,m') \;\propto \sum_{m:\, f_v(x,m,a) = (x',m')} b(v,m).$$

**Zugwahl (QMDP):**
$$Q_v(x,m,a) = \begin{cases} 1 & \text{wenn } a \text{ die Aufgabe löst} \\ 1 + d_v(x',m') & \text{wenn von } (x',m') = f_v(x,m,a) \text{ ein Weg bleibt} \\ 100 & \text{sonst} \end{cases}$$
$$a^* = \arg\min_a \sum_{v,m} b(v,m)\, Q_v(x,m,a),$$
bei Gleichstand der erste Zug in der Reihenfolge oben, unten, links, rechts, warten. Sind alle Möglichkeiten unlösbar, zählt die Karte mit stehendem
anderen. Bei wiederholter Lage mit Anteil $\varepsilon$ ein Zufallszug unter den Zügen, nach denen die Karte ohne ihn lösbar bleibt.

**Ohne Liste.** Statt der zwölf Verhalten ein Modell seines nächsten Zuges $z$ (stehen oder eine Richtung) je Gedächtnis $k$ und seinem Feld $s$:
$$P(z \mid k,s) = \frac{N(k,s,z) + \alpha\, q(z \mid k)}{N(k,s,\cdot) + \alpha}, \qquad \alpha = 0{,}25,$$
mit den Zählungen $N$ aus den beobachteten Schritten und den geratenen Werten $q$ ($N = 0$ bei „geraten“). Eine Wertiteration über (Gedächtnis, Lage)
mit höchstens 50 Durchläufen ab dem Abstand ohne den anderen:
$$W_k(y) = \sum_z P\big(z \mid k, s(y)\big)\, V_{k'(k,z)}\big(x'(y,z)\big), \qquad V_k(x) = \min\Big(100,\; 1 + \min_a W_k(y_a)\Big),$$
wobei $y_a$ die Lage nach unserem Zug ist (löst $a$ die Aufgabe, zählt statt $W_k(y_a)$ der Wert 0); ein versperrter Zug des anderen zählt als
Stehen. Ein Abbruch vor 50 Durchläufen (größte Änderung unter 0,05) kam fast nie vor; die Werte sind also nicht auskonvergiert.

**Literatur.** A. Cassandra, L. Kaelbling, J. Kurien, *Acting under uncertainty*, Brown University CS-96-17 / IROS 1996: die QMDP-Regel (über die
Unsicherheit gemittelter Q-Wert), optimal, wenn die Unsicherheit nur noch einen Schritt anhielte. In den Versuchen dieser Arbeit (unsicher war
dort die eigene Position, nicht ein anderer) brach sie in einzelnen Umgebungen ein.
S. Albrecht, P. Stone, *Autonomous agents modelling other agents*, Artificial Intelligence 2018 (Abschnitt 4.2 und 4.8): Schließen über eine
endliche Menge von Verhaltenstypen und Planen dagegen.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
