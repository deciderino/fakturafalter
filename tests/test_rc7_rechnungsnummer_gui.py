# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc7: Assistent ohne Spalte für die Rechnungsnummer – „Weiter“ frei, Pflichtangaben-Spalte „✓ aus dem Dateinamen“,
eine Hinweiszeile mit der Nummer, die der Dateiname ergibt (DE/EN). Fiktive Daten (tests/daten_rc6), offline."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import shutil

import pytest

pytest.importorskip("PySide6")

from .test_gui import fenster, konfig_datei, qapp  # noqa: F401 – Fixtures
from .test_rc3_gui_steuerpflicht import _spalten_je_block
from .test_rc6_assistent_layout import _assistent
from .test_rc6_vorsatz import DATEN

HINWEIS = "Keine Rechnungsnummer zugeordnet – der Dateiname wird verwendet: RE-2026-9003."


def _ohne_nummer(s, beispiel="RE-2026-9003"):
    s.nummer_beispiel = beispiel
    s.felder[0].pop(1)  # Rechnungsnr abwählen
    s._karten()
    s._pflicht_aktualisieren()


def test_block_pflichtspalte_aus_dem_dateinamen(qapp):
    s = _spalten_je_block(qapp, "steuerblock_ust")
    try:
        assert ("ok", "Rechnungsnummer", "Kopf · Sp. 2 Rechnungsnr") in s.pflicht_zeilen()
        assert not s.box_hinweis.isVisible()
        _ohne_nummer(s)
        assert ("ok", "Rechnungsnummer", "aus dem Dateinamen") in s.pflicht_zeilen()
        assert s.l_pflicht_status.text() == "✓  Alle Pflichtangaben zugeordnet"
        s.show()
        qapp.processEvents()
        assert s.box_hinweis.isVisible()
        assert HINWEIS in s.l_hinweis.voller_text()
        assert "genau eine Rechnung" in s.l_hinweis.voller_text()
    finally:
        s.close()


def test_block_englisch(qapp):
    from fakturafalter.gui import texte

    texte.sprache_setzen("en")
    try:
        s = _spalten_je_block(qapp, "steuerblock_ust")
        _ohne_nummer(s)
        assert ("ok", "Invoice number", "from the file name") in s.pflicht_zeilen()
        assert "No invoice number assigned – the file name is used: RE-2026-9003." in s.l_hinweis.voller_text()
        s.close()
    finally:
        texte.sprache_setzen("de")


def test_normaler_aufbau_weiter_frei_und_hinweis(fenster, qapp, tmp_path):
    datei = shutil.copy(DATEN / "a_normal_textzeile.csv", tmp_path / "RE-2026-0042.csv")
    a = _assistent(fenster, qapp, datei, "dunkel", 2)
    try:
        assert not a.l_nummer.isVisible()
        b = a.spalten[[x.currentData() for x in a.spalten].index("BT-1")]
        b.setCurrentIndex(0)
        qapp.processEvents()
        assert a.l_fehlt.text() == "✓  Alle Pflichtangaben zugeordnet"
        assert a.l_nummer.isVisible()
        assert "der Dateiname wird verwendet: RE-2026-0042." in a.l_nummer.text()
        assert "RE-2026-0042.csv wird zu RE-2026-0042" in a.l_nummer.toolTip()
        assert not a._fehlt_pflicht()
        p = a.profil()
        assert "rechnung_schluessel" not in p["aufbau"] and "BT-1" not in p["felder"]["kopf"]
    finally:
        a.reject()


def test_tooltip_rechnungsnummer_de_en(qapp):
    from fakturafalter.gui import texte
    from fakturafalter.gui.feldsuche import feld_tooltip

    assert "Ordnest du keine Spalte zu, nimmt Fakturafalter den Dateinamen ohne Endung" in feld_tooltip("BT-1")
    texte.sprache_setzen("en")
    try:
        assert "If you assign no column, Fakturafalter uses the file name without its extension" in feld_tooltip("BT-1")
    finally:
        texte.sprache_setzen("de")
