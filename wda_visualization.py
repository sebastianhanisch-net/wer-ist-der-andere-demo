"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import wda_constants as C

BREITE = 5                                    # Felder je Zeile
_PFEIL = ((0, -1), (0, 1), (-1, 0), (1, 0))   # (dx, dy) für oben, unten, links, rechts; y wächst nach unten
_STATION = ("A", "B", "C")


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=-0.15),
                      plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def _xy(feld):
    z, s = divmod(feld, BREITE)
    return s, z


def _rahmen(x, y, rand, **kw):
    return dict(type="rect", x0=x - rand, x1=x + rand, y0=y - rand, y1=y + rand, **kw)


def build_lager(regale, ziele, stationen, zustand, zug=None, familie="P"):
    """Das Lager nach t Zügen: Regale grau, Stellplätze gestrichelt, Paletten, wir (grün, rund), er (rot, Raute), Pfeil = unser nächster Zug."""
    p1, p2, uns, er = zustand
    formen = [_rahmen(x, y, 0.5, line=dict(color="rgba(128,128,128,0.5)", width=1)) for x in range(BREITE) for y in range(BREITE)]
    formen += [_rahmen(*_xy(f), 0.5, fillcolor=C.COLOR_REGAL, line=dict(width=0)) for f in regale]
    formen += [_rahmen(*_xy(f), 0.44, line=dict(color=C.COLOR_PALETTE, width=3, dash="dash")) for f in ziele]
    formen += [_rahmen(*_xy(f), 0.3, fillcolor=C.COLOR_PALETTE, line=dict(width=0)) for f in (p1, p2)]
    anmerkungen = [dict(x=_xy(f)[0], y=_xy(f)[1], text="Palette ✓" if f in ziele else "Palette", showarrow=False,
                        font=dict(color="white", size=11)) for f in (p1, p2)]
    if familie == "A":
        anmerkungen += [dict(x=_xy(f)[0] - 0.34, y=_xy(f)[1] - 0.34, text=_STATION[i], showarrow=False, font=dict(size=13, color=C.COLOR_ER))
                        for i, f in enumerate(stationen)]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[-0.55, BREITE - 0.45], y=[-0.55, BREITE - 0.45], mode="markers", marker=dict(opacity=0), hoverinfo="skip",
                             showlegend=False))
    for feld, name, farbe, symbol in ((uns, "wir", C.COLOR_UNS, "circle"), (er, "er", C.COLOR_ER, "diamond")):
        x, y = _xy(feld)
        fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers+text", text=[name], textfont=dict(color="white", size=13), name=name,
                                 marker=dict(size=34, color=farbe, symbol=symbol), hovertemplate=name + "<extra></extra>"))
    if zug is not None and zug < 4:
        x, y = _xy(uns)
        dx, dy = _PFEIL[zug]
        anmerkungen.append(dict(x=x + 0.62 * dx, y=y + 0.62 * dy, ax=x + 0.22 * dx, ay=y + 0.22 * dy, xref="x", yref="y", axref="x", ayref="y",
                                text="", showarrow=True, arrowhead=2, arrowsize=1.2, arrowwidth=3, arrowcolor=C.COLOR_UNS))
    fig.update_layout(shapes=formen, annotations=anmerkungen, showlegend=False)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, autorange="reversed", scaleanchor="x", scaleratio=1)
    _base(fig, height=380)
    fig.update_layout(margin=dict(l=4, r=4, t=4, b=4))
    return fig


def kurzname(fam, j):
    return f"{fam}{j + 1} {C.verhalten_name(fam, j)}"


def build_gewichte(gewichte, fam, wahr):
    """Zwölf Balken: Gewicht je Verhalten in Prozent; das wirkliche Verhalten (das der Planer nicht kennt) ist dunkel hervorgehoben."""
    namen = [kurzname(fam, j) for j in range(12)]
    werte = [100.0 * g / 255 for g in gewichte]
    farben = [C.COLOR_ER if j == wahr else C.COLOR_FILTER for j in range(12)]
    texte = ["" if g == 0 else ("unter 1 %" if w < 1 else f"{w:.0f} %") for g, w in zip(gewichte, werte)]
    texte = [(t + " (wirklich)").strip() if j == wahr else t for j, t in enumerate(texte)]
    fig = go.Figure(go.Bar(y=namen, x=werte, orientation="h", marker_color=farben, text=texte, textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x:.0f} %<extra></extra>"))
    fig.update_yaxes(autorange="reversed", automargin=True, tickfont=dict(size=11))
    fig.update_xaxes(range=[0, 135], title_text="Gewicht in %", tickvals=[0, 25, 50, 75, 100])
    _base(fig, height=380)
    fig.update_layout(margin=dict(l=4, r=4, t=4, b=4), showlegend=False)
    return fig


_GRUPPEN = (("alle", "alle"), ("schiebt", "er schiebt"), ("schiebt_nicht", "er schiebt nicht"))


def build_lohnt(lohnt):
    """Gelöst in 30 Zügen je Familie: bekannt, Filter, „er bleibt stehen“, für alle Aufgaben und nach Schieben getrennt."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=[f"Familie {f}: {C.FAMILIE_NAME[f]}" for f in C.FAMILIEN], shared_yaxes=True)
    for s, fam in enumerate(C.FAMILIEN, start=1):
        for planer in ("bekannt", "filter", "steht"):
            werte = [lohnt[fam][g][planer] for g, _ in _GRUPPEN]
            fig.add_trace(go.Bar(x=[t for _, t in _GRUPPEN], y=[w["wert"] for w in werte], name=C.NAMEN[planer], marker_color=C.FARBE[planer],
                                 error_y=dict(type="data", array=[w["se"] for w in werte], thickness=1.2),
                                 showlegend=s == 1, legendgroup=planer,
                                 hovertemplate=C.NAMEN[planer] + ", %{x}: %{y:.1f} %<extra></extra>"), row=1, col=s)
    fig.update_yaxes(range=[0, 100], title_text="gelöst in 30 Zügen (%)", col=1)
    fig.update_layout(barmode="group")
    return _base(fig, height=400)


def build_ohne_liste(wegweiser):
    """Je Familie vier Balken: er bleibt stehen, geraten, gezählt, Filter mit Liste (mit Standardfehler)."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=[f"Familie {f}: {C.FAMILIE_NAME[f]}" for f in C.FAMILIEN], shared_yaxes=True)
    beschriftung = {"steht": "er bleibt<br>stehen", "geraten": "geraten", "gezaehlt": "gezählt<br>(1000 Schritte)", "filter": "Filter<br>(mit Liste)"}
    for s, fam in enumerate(C.FAMILIEN, start=1):
        werte = [wegweiser[fam][p] for p in ("steht", "geraten", "gezaehlt", "filter")]
        fig.add_trace(go.Bar(x=list(beschriftung.values()), y=[w["wert"] for w in werte],
                             marker_color=[C.FARBE[p] for p in beschriftung], error_y=dict(type="data", array=[w["se"] for w in werte]),
                             text=[f"{w['wert']:.1f}".replace(".", ",") for w in werte], textposition="inside",
                             hovertemplate="%{x}: %{y:.1f} %<extra></extra>", showlegend=False), row=1, col=s)
    fig.update_yaxes(range=[0, 100], title_text="gelöst in 30 Zügen (%)", col=1)
    return _base(fig, height=400)
