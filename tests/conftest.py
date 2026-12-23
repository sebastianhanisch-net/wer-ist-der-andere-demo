"""Gemeinsame Fixtures: die eingefrorenen Verläufe und Zahlen."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import wda_daten as D  # noqa: E402


@pytest.fixture(scope="session")
def daten():
    return D.lade_verlaeufe()


@pytest.fixture(scope="session")
def zahlen():
    return D.lade_zahlen()
