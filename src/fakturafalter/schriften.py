# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Schriften für den Sichtteil (ab 1.0.0-rc3, S4).

Mitgeliefert (statische TTF der Hersteller, SIL OFL 1.1, siehe ``ressourcen/schriften/QUELLEN.txt``):
Liberation Sans (Standard), Source Sans 3, Noto Serif – je Normal und Fett.
"""

from __future__ import annotations

import hashlib
import logging
import threading
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

STANDARD = "Liberation Sans"
MITGELIEFERT: dict[str, tuple[str, str]] = {
    "Liberation Sans": ("LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"),
    "Source Sans 3": ("SourceSans3-Regular.ttf", "SourceSans3-Bold.ttf"),
    "Noto Serif": ("NotoSerif-Regular.ttf", "NotoSerif-Bold.ttf"),
}
# Zeichen, die eine Rechnungsschrift können muss (auch für eigene Schriften geprüft)
PFLICHTZEICHEN = "€äöüÄÖÜß0123456789.,;:!?-–()/%&@§+*=\"'"


def ressourcen_ordner():
    return resources.files("fakturafalter") / "ressourcen" / "schriften"


def mitgeliefert_pfade(familie: str) -> tuple:
    normal, fett = MITGELIEFERT[familie]
    d = ressourcen_ordner()
    return d / normal, d / fett


# ---------------------------------------------------------------- Schriftsatz für den Sichtteil (S4.2)
log = logging.getLogger(__name__)
ORDNER = "schriften"  # eigene Schriften: <Konfigurationsordner>/schriften/ (portabel, neben „layout/“)
ERSATZ_TEXT = "Schrift „{familie}“ fehlt ({datei}) – Ersatzschrift Liberation Sans verwendet"


@dataclass(frozen=True)
class Satz:
    """Schriftsatz eines Layouts: ReportLab-Namen für Normal und Fett. ``fehlt``: Ersatz-Grund (sonst leer)."""

    familie: str
    normal: str
    fett: str
    fehlt: str = ""


_lock = threading.Lock()
_registriert: dict[str, str] = {}  # SHA-256 der Datei -> ReportLab-Name


def sha256_datei(pfad: Path) -> str:
    return hashlib.sha256(Path(pfad).read_bytes()).hexdigest()


def registrieren(pfad, sha: str | None = None) -> str:
    """TTF bei ReportLab anmelden (je Dateiinhalt einmal) -> Schriftname für ``setFont``."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont as RLFont

    daten = Path(str(pfad)).read_bytes()
    h = sha or hashlib.sha256(daten).hexdigest()
    with _lock:
        if h not in _registriert:
            name = f"FF-{h[:16]}"
            pdfmetrics.registerFont(RLFont(name, str(pfad)))
            _registriert[h] = name
        return _registriert[h]


def standard_satz() -> Satz:
    return mitgeliefert_satz(STANDARD)


def mitgeliefert_satz(familie: str) -> Satz:
    if familie == STANDARD:  # wie bis rc2 („ER-Sans“), damit Layouts ohne Schriftart unverändert bleiben
        from .sicht import _schriften

        _schriften()
        return Satz(STANDARD, "ER-Sans", "ER-Sans-Bold")
    n, f = mitgeliefert_pfade(familie)
    return Satz(familie, registrieren(n), registrieren(f))


def _eigene_datei(eintrag: dict, teil: str, basis: Path | None) -> tuple[Path | None, str]:
    datei = str((eintrag or {}).get(teil) or "")
    if not datei:
        return None, ""
    p = Path(datei).expanduser()
    if not p.is_absolute() and basis is not None:
        p = Path(basis) / p
    return p, datei


def satz_fuer(familie: str, eigene: dict | None, basis: Path | None) -> Satz:
    """Schriftsatz für einen Familiennamen. Mitgelieferte direkt; eigene über den Layout-Eintrag
    ``schriften: {Familie: {normal, fett, normal_sha256, fett_sha256}}``. Fehlt die Datei (Konfigordner ohne
    ``schriften/`` kopiert) oder passt die Prüfsumme nicht -> Liberation Sans mit Grund in ``fehlt``."""
    familie = (familie or "").strip() or STANDARD
    if familie in MITGELIEFERT:
        return mitgeliefert_satz(familie)
    eintrag = (eigene or {}).get(familie)
    if not isinstance(eintrag, dict):
        std = standard_satz()
        return Satz(std.familie, std.normal, std.fett, ERSATZ_TEXT.format(familie=familie, datei="nicht eingetragen"))
    namen = {}
    for teil in ("normal", "fett"):
        p, datei = _eigene_datei(eintrag, teil, basis)
        if p is None:
            continue
        soll = str(eintrag.get(f"{teil}_sha256") or "")
        try:
            ist = sha256_datei(p)
        except OSError:
            std = standard_satz()
            return Satz(std.familie, std.normal, std.fett, ERSATZ_TEXT.format(familie=familie, datei=datei))
        if soll and soll != ist:
            std = standard_satz()
            return Satz(
                std.familie, std.normal, std.fett,
                ERSATZ_TEXT.format(familie=familie, datei=f"{datei} wurde verändert"),
            )
        namen[teil] = registrieren(p, ist)
    if "normal" not in namen:
        std = standard_satz()
        return Satz(std.familie, std.normal, std.fett, ERSATZ_TEXT.format(familie=familie, datei="keine Datei"))
    # ohne Fett-Datei: Fett = Normal (keine künstlich verdickte Schrift)
    return Satz(familie, namen["normal"], namen.get("fett", namen["normal"]))
