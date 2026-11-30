# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc6 (Skizze rc6, go t276u/t278u): Datenassistent verkleinerbar mit Scrollfläche, kompakte Spaltenzuordnung im Schritt
„Spalten je Block“, deutlichere Markierung der Pflichtangaben in dunkel und hell. Fiktive Daten (tests/daten_rc6)."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6")

from .test_gui import fenster, konfig_datei, qapp  # noqa: F401 – Fixtures
from .test_rc3_gui_steuerpflicht import _spalten_je_block
from .test_rc6_vorsatz import DATEN


def _kontrast(a: str, b: str) -> float:
    from fakturafalter.gui.thema import _leuchtdichte

    la, lb = sorted((_leuchtdichte(a), _leuchtdichte(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _assistent(fenster, qapp, datei, design: str, bis_stapel: int):
    from PySide6.QtWidgets import QApplication

    from fakturafalter.gui import thema
    from fakturafalter.gui.datenassistent import CsvAssistent

    fenster.c = thema.anwenden(QApplication.instance(), design)
    a = CsvAssistent(fenster, fenster)
    a.show()
    a.datei_setzen(datei)
    a.name.setText("rc6-layout")
    qapp.processEvents()
    for i, _st in enumerate(a._folge()):
        a.gehe(i)
        qapp.processEvents()
        if a.stapel.currentIndex() == bis_stapel:
            break
    assert a.stapel.currentIndex() == bis_stapel
    return a


# ------------------------------------------------------------------ 1. Fenster verkleinerbar, Seite scrollt
@pytest.mark.parametrize("datei,stapel", [("c_block_textzeile.csv", 8), ("c_block_textzeile.csv", 7),
                                           ("a_normal_textzeile.csv", 2)])
def test_fenster_1024x640_scrollt_und_fuss_bleibt(fenster, qapp, datei, stapel):
    from PySide6.QtWidgets import QScrollArea

    a = _assistent(fenster, qapp, DATEN / datei, "dunkel", stapel)
    try:
        assert all(isinstance(a.stapel.widget(i), QScrollArea) for i in range(a.stapel.count()))
        assert a.isSizeGripEnabled()
        a.resize(1024, 640)
        for _ in range(4):
            qapp.processEvents()
        assert (a.width(), a.height()) == (1024, 640)
        assert a.minimumSizeHint().width() <= 1024 and a.minimumSizeHint().height() <= 640
        rolle = a.stapel.currentWidget()
        assert rolle.verticalScrollBar().maximum() > 0  # Inhalt höher als das Fenster -> Scrollleiste
        # Inhalt passt in die Breite (keine abgeschnittene rechte Kante, waagrecht wird nicht gescrollt)
        assert rolle.widget().width() <= rolle.viewport().width()
        for b in (a.b_zurueck, a.b_weiter):
            assert b.isVisible()
            oben_links = b.mapTo(a, b.rect().topLeft())
            assert 0 <= oben_links.y() and oben_links.y() + b.height() <= a.height()
        # nach unten gerollt: Fuß steht noch an derselben Stelle
        y_vorher = a.b_weiter.mapTo(a, a.b_weiter.rect().topLeft()).y()
        rolle.verticalScrollBar().setValue(rolle.verticalScrollBar().maximum())
        qapp.processEvents()
        assert a.b_weiter.mapTo(a, a.b_weiter.rect().topLeft()).y() == y_vorher
    finally:
        a.reject()


def test_tabellen_behalten_kleine_mindesthoehe(qapp):
    s = _spalten_je_block(qapp, "steuerblock_ust")
    assert s.tabelle.minimumHeight() == 170
    s.close()


# ------------------------------------------------------------------ 2. Spaltenzuordnung kompakt
@pytest.mark.parametrize("hell", [False, True])
def test_spalten_kompakt_pflichtspalte_rechts_feldwahl_unten(qapp, hell):
    from fakturafalter.gui.blockassistent import PFLICHT_BREITE

    s = _spalten_je_block(qapp, "steuerblock_ust")
    s.set_hell(hell)
    s.resize(1280, 820)
    s.show()
    for _ in range(3):
        qapp.processEvents()
    t, p, f = s.tabelle.geometry(), s.box_pflicht.geometry(), s.box_spalte.geometry()
    assert s.box_pflicht.width() == PFLICHT_BREITE == 270
    assert p.left() > t.right()  # Pflichtangaben rechts neben der Tabelle
    assert f.top() > t.bottom() and abs(f.left() - t.left()) <= 2  # Feldwahl unter der Tabelle
    # Feldwahl nebeneinander: Suche | Liste | Erklärung
    fs = s.b_feld
    assert fs.suche.geometry().right() < fs.liste.geometry().left() < fs.liste.geometry().right() < fs.l_tip.geometry().left()
    assert s.l_spalte.parent() is fs and s.l_andere.parent() is fs
    # alles zugeordnet: eine grüne Zeile
    assert s.l_pflicht_status.text() == "✓  Alle Pflichtangaben zugeordnet"
    gruen = "#2e7d32" if hell else "#66bb6a"
    assert gruen in s.l_pflicht_status.styleSheet()
    karte = "#ffffff" if hell else "#262626"
    assert _kontrast(gruen, karte) >= 4.5
    s.close()


def test_hinweis_eine_zeile_ganzer_text_im_tooltip(qapp):
    s = _spalten_je_block(qapp, "steuerblock_ust")
    s.resize(900, 700)
    s.show()
    qapp.processEvents()
    assert not s.box_hinweis.isVisible()  # kein Hinweis -> keine Zeile
    # Rechnungsnummer zusätzlich in den Positionen -> Hinweis „steckt in Kopf und Positionen“
    s.felder[1][0] = "BT-1"
    s._karten()
    s.resize(700, 700)
    qapp.processEvents()
    voll = s.l_hinweis.voller_text()
    assert s.box_hinweis.isVisible()
    assert "„Rechnungsnummer“ steckt in Kopf und Positionen" in voll
    assert "\n" not in voll and s.l_hinweis.toolTip() == voll
    assert s.l_hinweis.text().endswith("…") and len(s.l_hinweis.text()) < len(voll)
    assert s.box_hinweis.height() <= 40
    s.close()


def test_pflicht_offen_orange(qapp):
    s = _spalten_je_block(qapp, "steuerblock_ust")
    s.felder[1].pop(2)  # Menge abwählen
    s._pflicht_aktualisieren()
    assert s.l_pflicht_status.text() == "Noch offen: Menge"
    assert ("fehlt", "Menge", "fehlt noch") in s.pflicht_zeilen()
    s.close()


def test_normaler_aufbau_gruene_zeile_wenn_vollstaendig(fenster, qapp):
    a = _assistent(fenster, qapp, DATEN / "a_normal_textzeile.csv", "hell", 2)
    try:
        assert a.l_fehlt.isVisible()
        assert a.l_fehlt.text() == "✓  Alle Pflichtangaben zugeordnet"
        assert a.l_fehlt.objectName() == "gut"
        b = a.spalten[[x.currentData() for x in a.spalten].index("BT-129")]
        b.setCurrentIndex(0)
        qapp.processEvents()
        assert a.l_fehlt.text().startswith("Noch zuordnen:") and a.l_fehlt.objectName() == "warn"
    finally:
        a.reject()


# ------------------------------------------------------------------ 3. Markierung dunkel und hell
@pytest.mark.parametrize("hell", [False, True])
def test_markierung_formen_und_kontraste(qapp, hell):
    from fakturafalter.gui import thema
    from fakturafalter.gui.blockassistent import MARKER_FARBEN, PflichtZeile, status_farbe

    s = _spalten_je_block(qapp, None)  # ohne Steuerbetrag -> optionale Zeile
    s.set_hell(hell)
    s.felder[1].pop(2)
    s._pflicht_aktualisieren()
    zeilen = [z for z in s.findChildren(PflichtZeile) if not z.isHidden()]
    zustaende = {z.zustand for z in zeilen}
    assert zustaende == {"ok", "fehlt", "optional"}
    zeichen = {z.zustand: z.marker.text() for z in zeilen}
    assert zeichen == {"ok": "✓", "fehlt": "!", "optional": "○"}  # nie nur Farbe: drei Formen
    c = thema.farben(hell)
    for z in zeilen:
        assert z.marker.width() == 26 and z.marker.height() == 26
        if z.zustand == "optional":
            assert "transparent" in z.styleSheet()  # keine Tönung
            assert _kontrast(c["sub"], c["card"]) >= 4.5
            continue
        kasten, zeichenfarbe, ton = MARKER_FARBEN[(hell, z.zustand)]
        assert ton in z.styleSheet() and kasten in z.marker.styleSheet()
        assert _kontrast(zeichenfarbe, kasten) >= 4.5  # Zeichen auf Kästchen
        assert _kontrast(kasten, ton) >= 3.0  # Kästchen gegen Zeilenton (Grafik, WCAG 1.4.11)
        assert _kontrast(c["fg"], ton) >= 4.5  # Name auf Zeilenton
        unter = status_farbe("fehlt", hell) if z.zustand == "fehlt" else c["sec"]
        assert _kontrast(unter, ton) >= 4.5  # kleine Zeile darunter
    assert _kontrast(status_farbe("fehlt", hell), c["card"]) >= 4.5
    # Tooltip erklärt das Feld
    menge = next(z for z in zeilen if z.l_name.text() == "Menge")
    assert "Menge" in menge.toolTip() and "BT-129" in menge.toolTip()
    s.close()


def test_markierung_wechselt_mit_dem_design(qapp):
    from fakturafalter.gui.blockassistent import MARKER_FARBEN, PflichtZeile

    s = _spalten_je_block(qapp, "steuerblock_ust")
    s.set_hell(False)
    z = next(z for z in s.findChildren(PflichtZeile) if z.zustand == "ok")
    assert MARKER_FARBEN[(False, "ok")][2] in z.styleSheet()
    s.set_hell(True)
    assert MARKER_FARBEN[(True, "ok")][2] in z.styleSheet()
    s.close()


def test_englisch(qapp):
    from fakturafalter.gui import texte

    texte.sprache_setzen("en")
    try:
        s = _spalten_je_block(qapp, None)
        assert s.l_pflicht_status.text() == "✓  All required details assigned"
        assert ("optional", "VAT amount (optional)", "if missing, Fakturafalter calculates the VAT itself") in s.pflicht_zeilen()
        s.close()
    finally:
        texte.sprache_setzen("de")


def test_feldliste_ohne_waagerechte_bildlaufleiste(qapp):
    # rc6: schmale Feldliste – kein waagerechter Balken, lange Namen enden mit „…“
    from PySide6.QtCore import Qt

    from fakturafalter.gui.feldsuche import FeldSuche

    for quer in (False, True):
        fs = FeldSuche(wiederholend=True, quer=quer)
        fs.resize(520, 300)
        fs.show()
        qapp.processEvents()
        assert fs.liste.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        assert not fs.liste.horizontalScrollBar().isVisible()
        assert fs.liste.textElideMode() == Qt.TextElideMode.ElideRight
        fs.close()
