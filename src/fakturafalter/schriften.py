# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Schriften für den Sichtteil (ab 1.0.0-rc3, S4).

Mitgeliefert (statische TTF der Hersteller, SIL OFL 1.1, siehe ``ressourcen/schriften/QUELLEN.txt``):
Liberation Sans (Standard), Source Sans 3, Noto Serif – je Normal und Fett.
"""

from __future__ import annotations

from importlib import resources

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
