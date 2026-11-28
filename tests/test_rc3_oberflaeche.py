# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""1.0.0-rc3 Block 6a: Testfunde aus der Oberfläche (fiktive Daten).

1. CSV-Block-Assistent „Spalten je Block“: Klick auf den Spaltenkopf wählt die ganze Spalte.
2. Dunkles Theme: Auswahl-/Markierungsfarbe mit deutlichem Kontrast (WCAG: Fläche ≥ 3:1, Text ≥ 4,5:1)."""

import pytest
from PySide6.QtCore import QModelIndex, QPoint, QRect, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QStyle, QStyleOptionViewItem

from fakturafalter.gui import thema


@pytest.fixture
def qapp():
    from fakturafalter.gui.app import anwendung

    return anwendung()


def _lum(c: str) -> float:
    q = QColor(c)

    def f(x):
        x /= 255
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4

    return 0.2126 * f(q.red()) + 0.7152 * f(q.green()) + 0.0722 * f(q.blue())


def kontrast(a: str, b: str) -> float:
    x, y = sorted((_lum(a), _lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


ZEILEN = [
    ["Rechnung", "Datum", "Kunde", "Betrag"],
    ["RE-2026-0901", "01.11.2026", "Musterbau GmbH", "119,00"],
    ["RE-2026-0902", "02.11.2026", "Beispiel AG", "238,00"],
]
BLOECKE = [{"typ": "kopf", "start": 1, "kopf": ZEILEN[0], "daten": [(2, ZEILEN[1]), (3, ZEILEN[2])]}]


def _seite(qapp, hell=True):
    from fakturafalter.gui.blockassistent import SpaltenJeBlock

    s = SpaltenJeBlock()
    s.set_hell(hell)
    s.resize(1000, 600)
    s.setzen(ZEILEN, [dict(b) for b in BLOECKE])
    s.show()
    qapp.processEvents()
    return s


def _kopf_klicken(s, spalte):
    hdr = s.tabelle.horizontalHeader()
    x = hdr.sectionViewportPosition(spalte) + hdr.sectionSize(spalte) // 2
    QTest.mouseClick(hdr.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(x, hdr.height() // 2))


# ------------------------------------------------------------------ 1. Spaltenkopf wählt die Spalte
def test_klick_auf_spaltenkopf_waehlt_spalte(qapp):
    s = _seite(qapp)
    assert s.spalte_i == 0
    _kopf_klicken(s, 3)                                       # Tabellenspalte 3 = Datenspalte 3 („Kunde“)
    qapp.processEvents()
    assert s.spalte_i == 2
    assert s.l_spalte.text() == "Spalte 3 in diesem Block"
    fett = [s.tabelle.item(r, 3).font().bold() for r in range(s.tabelle.rowCount())]
    assert fett and all(fett)                                 # ganze Spalte hervorgehoben
    assert not any(s.tabelle.item(r, 1).font().bold() for r in range(1, s.tabelle.rowCount()))
    _kopf_klicken(s, 0)                                       # Spalte „Zeile“: keine Datenspalte
    qapp.processEvents()
    assert s.spalte_i == 2
    s.close()


def test_klick_in_zelle_weiter_wie_bisher(qapp):
    s = _seite(qapp)
    s.tabelle.cellClicked.emit(1, 4)
    assert s.spalte_i == 3
    s.close()


# ------------------------------------------------------------------ 2. Kontrast der Auswahl im dunklen Theme
def test_auswahlfarbe_dunkel_kontrast():
    hg, schrift = thema.AUSWAHL_DUNKEL
    c = thema.farben(False)
    assert (c["sel"], c["sel_t"]) == (hg, schrift)
    assert kontrast(hg, schrift) >= 4.5                        # Text auf der Auswahl lesbar
    flaechen = [c["base"], c["win"], c["card"], "#1a202c", "#2d3748"]
    flaechen += [f[0] for f in thema.BLOCK_DUNKEL.values()]
    for f in flaechen:                                         # Auswahl hebt sich von jeder dunklen Fläche ab
        assert kontrast(hg, f) >= 3.0, f
    assert kontrast("#1f4f6f", c["base"]) < 3.0                # rc2-Farbe (zur Erinnerung): zu schwach


def test_auswahl_papier_kontrast():
    """Layouteditor: Auswahlrahmen auf dem weißen Blatt, in beiden Themes gleich."""
    assert kontrast(thema.AUSWAHL_PAPIER, "#ffffff") >= 4.5
    assert kontrast(thema.farben(False)["acc"], "#ffffff") < 3.0   # warum nicht die dunkle Akzentfarbe


def test_css_nutzt_auswahlschrift():
    css = thema.css(thema.farben(False))
    assert f"selection-background-color: {thema.AUSWAHL_DUNKEL[0]}; selection-color: {thema.AUSWAHL_DUNKEL[1]}" in css
    assert f"QMenu::item:selected {{ background: {thema.AUSWAHL_DUNKEL[0]}; color: {thema.AUSWAHL_DUNKEL[1]}; }}" in css
    hell = thema.css(thema.farben(True))
    assert "selection-color: #222222" in hell                  # hell unverändert dunkle Schrift


def test_spalte_dunkel_deutlich(qapp):
    s = _seite(qapp, hell=False)
    _kopf_klicken(s, 2)
    qapp.processEvents()
    hg, schrift = thema.AUSWAHL_DUNKEL
    for r in range(s.tabelle.rowCount()):
        it = s.tabelle.item(r, 2)
        assert it.background().color().name() == hg
        assert it.foreground().color().name() == schrift
        nachbar = s.tabelle.item(r, 1).background().color().name()
        assert kontrast(hg, nachbar) >= 3.0
    s.close()


def test_spalte_hell_unveraendert(qapp):
    s = _seite(qapp, hell=True)
    hg = thema.BLOCK_HELL["kopf"][0]
    assert s.tabelle.item(1, 1).background().color().name() == QColor(hg).lighter(130).name()
    s.close()


def _gemalt(tabelle, zeile, spalte, gewaehlt):
    deleg = tabelle.itemDelegate()
    idx = tabelle.model().index(zeile, spalte, QModelIndex())
    opt = QStyleOptionViewItem()
    opt.initFrom(tabelle.viewport())
    opt.rect = QRect(0, 0, 80, 24)
    if gewaehlt:
        opt.state |= QStyle.StateFlag.State_Selected
    img = QImage(80, 24, QImage.Format.Format_RGB32)
    img.fill(QColor("#000000"))
    p = QPainter(img)
    deleg.paint(p, opt, idx)
    p.end()
    return img.pixelColor(2, 2).name()


def test_blocktabelle_auswahl_dunkel_deckend(qapp):
    from fakturafalter.gui.blockassistent import BlockTabelle

    t = BlockTabelle()
    t.set_hell(False)
    t.setzen(ZEILEN, [dict(b) for b in BLOECKE])
    qapp.processEvents()
    normal, gewaehlt = _gemalt(t, 1, 1, False), _gemalt(t, 1, 1, True)
    assert gewaehlt == thema.AUSWAHL_DUNKEL[0]
    assert kontrast(gewaehlt, normal) >= 3.0
    t.set_hell(True)
    t.setzen(ZEILEN, [dict(b) for b in BLOECKE])
    hell_normal, hell_gew = _gemalt(t, 1, 1, False), _gemalt(t, 1, 1, True)
    assert hell_gew != hell_normal and hell_gew != thema.AUSWAHL_DUNKEL[0]   # hell: Auflage wie bisher


# --- B6a.4: „Word“ -> „Textdokumente (.docx, .doc, .odt, .rtf)“ ---------------------------------------------

def test_app_texte_sagen_textdokumente_statt_word():
    import re
    from pathlib import Path

    import fakturafalter

    wurzel = Path(fakturafalter.__file__).parent
    funde = []
    for f in wurzel.rglob("*.py"):
        for nr, zeile in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            code = zeile.split("#", 1)[0]
            if re.search(r"\bWord\b", code):
                funde.append(f"{f.name}:{nr}")
    assert not funde, funde


def test_textdokument_fehlermeldung(tmp_path, konfig):
    from fakturafalter import pipeline

    d = tmp_path / "brief.docx"
    d.write_bytes(b"PK\x03\x04 nicht leer")
    with pytest.raises(ValueError) as e:
        pipeline.einlesen(d, konfig)
    assert "Textdokumente (.docx, .doc, .odt, .rtf) werden nicht unterstützt" in str(e.value)
    assert "Nur PDF" in str(e.value)
