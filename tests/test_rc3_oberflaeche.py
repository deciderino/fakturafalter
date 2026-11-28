# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""1.0.0-rc3 Block 6a: Testfunde aus der Oberfläche (fiktive Daten).

1. CSV-Block-Assistent „Spalten je Block“: Klick auf den Spaltenkopf wählt die ganze Spalte."""

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest


@pytest.fixture
def qapp():
    from fakturafalter.gui.app import anwendung

    return anwendung()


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
