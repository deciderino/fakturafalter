# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc6: Spaltenvorschläge für Bezeichnung und Beschreibung. „Artikel“/„Bezeichnung“ -> BT-153, „Beschreibung“ -> BT-154
(Block-Modus und normaler Aufbau). Fiktive Daten, offline."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path

import pytest

from fakturafalter import csv_einrichtung as ce

from .test_gui import BEISPIELE, fenster, konfig_datei, qapp  # noqa: F401 – Fixtures

DATEN = Path(__file__).resolve().parent / "daten_rc6"


def _v(kopf: str, *zeilen: str) -> dict:
    v = ce.spalten_vorschlagen(kopf.split(";"), [z.split(";") for z in zeilen])
    return {f: v.get(f) for f in ("BT-153", "BT-154", "BT-155")}


@pytest.mark.parametrize(
    ("kopf", "zeile", "soll"),
    [
        # Fall d (Block) und Fall b (normal) aus der Analyse
        (
            "Rechnungsnr;Artikel;Beschreibung;Menge",
            "RE-1;Schutzblech hinten;Farbe schwarz;2",
            ("Artikel", "Beschreibung", None),
        ),
        (
            "Rechnungsnr;Bezeichnung;Beschreibung;Menge",
            "RE-1;Schutzblech hinten;Farbe schwarz;2",
            ("Bezeichnung", "Beschreibung", None),
        ),
        ("Invoice;Item;Description;Qty", "R-1;Fender;black;2", ("Item", "Description", None)),
        # unverändert
        (
            "Rechnungsnr;Beschreibung;Menge",
            "RE-1;Schutzblech hinten;2",
            ("Beschreibung", None, None),
        ),
        ("Invoice;Description;Qty", "R-1;Fender;2", ("Description", None, None)),
        ("Rechnungsnr;Artikel;Menge", "RE-1;Schutzblech hinten;2", ("Artikel", None, None)),
        (
            "Rechnungsnr;Artikel;Bezeichnung;Menge",
            "RE-1;A-100;Schutzblech hinten;2",
            ("Bezeichnung", None, "Artikel"),
        ),
        # „Artikel“ mit Nummern bleibt Artikelnummer, die Beschreibung ist dann die Bezeichnung
        (
            "Rechnungsnr;Artikel;Beschreibung;Menge",
            "RE-1;A-100;Schutzblech hinten;2",
            ("Beschreibung", None, "Artikel"),
        ),
        # alle drei: nichts zu tauschen
        (
            "Rechnungsnr;Artikel;Bezeichnung;Beschreibung;Menge",
            "RE-1;A-100;Schutzblech hinten;Farbe schwarz;2",
            ("Bezeichnung", "Beschreibung", "Artikel"),
        ),
        (
            "Rechnungsnr;Artikelnummer;Langtext;Bezeichnung;Menge",
            "RE-1;A-1;lang;kurz;2",
            ("Bezeichnung", "Langtext", "Artikelnummer"),
        ),
    ],
)
def test_vorschlag(kopf, zeile, soll):
    assert tuple(_v(kopf, zeile).values()) == soll


def test_ohne_zeilen_artikel_und_beschreibung():
    """Nur der Kopf (keine Werte): „Artikel“ + „Beschreibung“ wie Fall d."""
    v = ce.spalten_vorschlagen(["Rechnungsnr", "Artikel", "Beschreibung", "Menge"])
    assert (v.get("BT-153"), v.get("BT-154"), v.get("BT-155")) == ("Artikel", "Beschreibung", None)


def test_gui_normaler_aufbau_beschreibung(fenster, qapp):
    from fakturafalter.gui.datenassistent import CsvAssistent

    a = CsvAssistent(fenster, fenster)
    a.show()
    a.datei_setzen(DATEN / "b_normal_beschreibungsspalte.csv")
    a.name.setText("rc6-b")
    qapp.processEvents()
    a.gehe(2)
    qapp.processEvents()
    z = a.zuordnung()
    assert (z.get("BT-153"), z.get("BT-154"), z.get("BT-155")) == (
        "Bezeichnung",
        "Beschreibung",
        None,
    )
    a.reject()


def test_gui_block_artikel_beschreibung(fenster, qapp):
    from fakturafalter.gui.datenassistent import CsvAssistent

    a = CsvAssistent(fenster, fenster)
    a.show()
    a.datei_setzen(DATEN / "d_block_beschreibungsspalte.csv")
    a.name.setText("rc6-d")
    qapp.processEvents()
    for i, (st, _n) in enumerate(a._folge()):
        a.gehe(i)
        qapp.processEvents()
        if st == 8:
            break
    assert a.art == "bloecke"
    p = a.profil()
    pos = next(b for b in p["bloecke"] if b["typ"] == "positionen")["felder"]
    assert pos["BT-153"]["spalte"] == "Artikel"
    assert pos["BT-154"]["spalte"] == "Beschreibung"
    assert "BT-155" not in pos
    a.reject()
