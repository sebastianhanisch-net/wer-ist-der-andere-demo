"""Die vier Kern-Dateien sind unveränderte Kopien aus dem Messkern der Linie (LF-normalisiertes SHA-256)."""

import hashlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PRUEFSUMMEN = {
    "pm_rng.py": "76eb2bca74ed0acf557f780937f4f2bf8b07178ec9a36f6b27da0f28e8cdd186",
    "pm_welt.py": "008e066fd18ea507e009cc6757963b203997607da50aa9d2c8b0de5f56a06eb1",
    "pn_fremd.py": "185967c398fc119761765c627c0545ef25e2d201b8d4900fdf1331ff488fc960",
    "pn_agenten.py": "afe67aefabec1b397d7e75a935afb97cfb79d050499f728d7d0c6dcee1579643",
}


@pytest.mark.parametrize("name", sorted(PRUEFSUMMEN))
def test_kerndatei_unveraendert(name):
    inhalt = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(inhalt).hexdigest() == PRUEFSUMMEN[name]
