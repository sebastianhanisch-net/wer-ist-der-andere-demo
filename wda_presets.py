"""Permalink (Begrenzen) für die zwei Regler Lager und Verhalten. Die Demo hat keine Presets und keinen Zufalls-Seed-Regler."""

from dataclasses import dataclass

import streamlit as st

import wda_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: int
    hi: int


SETTING_SPECS = {
    "lager_slider": SettingSpec("lager", int, C.DEFAULT_LAGER, C.LAGER_MIN, C.LAGER_MAX),
    "verhalten_select": SettingSpec("verhalten", int, C.DEFAULT_VERHALTEN, 0, len(C.VERHALTEN) - 1),
}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            st.session_state[state_key] = min(spec.hi, max(spec.lo, value))
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass
