# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S1.4: Einstellung „Nachkommastellen bei Preisen“ im Daten- und Block-Assistenten (fiktive Daten)."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6")

from .test_gui import BEISPIELE, fenster, konfig_datei, qapp, warten  # noqa: F401 – Fixtures


def test_preis_stellen_standard_wie_in_der_quelle(fenster, qapp):
    from fakturafalter.gui.datenassistent import PREIS_STELLEN_TIPP, CsvAssistent

    d = CsvAssistent(fenster, fenster)
    d.datei_setzen(BEISPIELE / "variante-zjp_textzeilen.csv")
    d.name.setText("Preise")
    assert d.f_preis_stellen.currentData() == "quelle"
    assert d.f_preis_stellen.toolTip() == PREIS_STELLEN_TIPP
    assert "12,230000 wird 12,23" in PREIS_STELLEN_TIPP and "Zu prüfen" in PREIS_STELLEN_TIPP
    p = d.profil()
    assert "preis_stellen" not in p["zahlen"] and p["zahlen"]["dezimal"]
    d.f_preis_stellen.setCurrentIndex(d.f_preis_stellen.findData("3"))
    assert d.profil()["zahlen"]["preis_stellen"] == 3
    d.f_preis_stellen.setCurrentIndex(d.f_preis_stellen.findData("quelle"))
    assert "preis_stellen" not in d.profil()["zahlen"]
    d.reject()


def test_preis_stellen_beim_aendern_vorbelegt(fenster, qapp):
    from fakturafalter.gui.datenassistent import CsvAssistent

    d = CsvAssistent(fenster, fenster)
    d.datei_setzen(BEISPIELE / "variante-zjp_textzeilen.csv")
    d.name.setText("Preise")
    d.f_preis_stellen.setCurrentIndex(d.f_preis_stellen.findData("2"))
    alt = d.profil()
    d.reject()
    e = CsvAssistent(fenster, fenster, profil=alt)
    e.datei_setzen(BEISPIELE / "variante-zjp_textzeilen.csv")
    assert e.f_preis_stellen.currentData() == "2"
    assert e.profil()["zahlen"]["preis_stellen"] == 2
    e.reject()


def test_preis_stellen_altes_profil_ohne_schluessel(fenster, qapp):
    from fakturafalter.gui.datenassistent import CsvAssistent

    d = CsvAssistent(fenster, fenster)
    d.datei_setzen(BEISPIELE / "variante-zjp_textzeilen.csv")
    d.name.setText("Alt")
    alt = d.profil()
    alt["zahlen"].pop("preis_stellen", None)
    d.reject()
    e = CsvAssistent(fenster, fenster, profil=alt)
    e.datei_setzen(BEISPIELE / "variante-zjp_textzeilen.csv")
    assert e.f_preis_stellen.currentData() == "quelle"
    e.reject()


def test_preis_stellen_block_assistent(fenster, qapp):
    from fakturafalter.gui.datenassistent import CsvAssistent

    d = CsvAssistent(fenster, fenster)
    d.datei_setzen(BEISPIELE / "beispiel-bloecke-klassisch.csv")
    d.name.setText("Bloecke")
    d.f_art.setCurrentIndex(d.f_art.findData("bloecke"))
    qapp.processEvents()
    d.f_preis_stellen.setCurrentIndex(d.f_preis_stellen.findData("4"))
    p = d.profil()
    assert p["aufbau"]["art"] == "bloecke" and p["zahlen"]["preis_stellen"] == 4
    d.reject()
