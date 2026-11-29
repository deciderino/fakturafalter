# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S6: PDF-Anlernen in der Oberfläche (offscreen) – Zusatzfelder, Feldrahmen anfassen, Überlappung.
Mausbedienung mit echten Qt-Ereignissen (QTest). Fiktive Belege aus ``beispiele/industrie``."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
pytest.importorskip("pypdfium2")

from fakturafalter import anlernen  # noqa: E402
from fakturafalter.gui import texte  # noqa: E402

from .test_gui_anlernen import IND, fenster, nur_pdf, qapp  # noqa: E402,F401
from .test_rc3_anlernen_rahmen import R_BEMERKUNG, R_BESTELLNR, R_BESTELLZEILE  # noqa: E402


def _assistent(qapp, fenster, nr="NB-26-1001"):
    from fakturafalter.gui.anlernen import AnlernAssistent

    pdfs = anlernen.in_warteschlange(fenster.k, [IND / "eingang" / f"{nr}.pdf"])
    d = AnlernAssistent(fenster, fenster.k, fenster.konfig_pfad, pdfs, fenster.c)
    d.show()
    d.resize(1280, 900)
    d.schritt_setzen(2)
    qapp.processEvents()
    return d


def _waehlen(d, feld):
    w = d.zusatz_wahl
    i = w.findData(feld)
    assert i > 0, feld
    w.setCurrentIndex(i)
    w.activated.emit(i)


# ---------------------------------------------------------------- S6.1 Zusatzfelder
@pytest.mark.parametrize("sprache", ["de", "en"])
def test_s61_weiteres_feld_hinzufuegen_und_entfernen(qapp, fenster, sprache):
    texte.sprache_setzen(sprache)
    try:
        d = _assistent(qapp, fenster)
        w = d.zusatz_wahl
        assert w.itemText(0) == ("Weiteres Feld hinzufügen …" if sprache == "de" else "Add another field …")
        texte_liste = [w.itemText(i).strip() for i in range(w.count())]
        assert ("Bezüge" if sprache == "de" else "References") in texte_liste
        assert ("Bemerkung zur Rechnung" if sprache == "de" else "Invoice note") in texte_liste
        kopf = w.model().item(texte_liste.index("Bezüge" if sprache == "de" else "References"))
        assert not kopf.isEnabled()  # Gruppentitel nicht wählbar
        assert not d.l_zusatz.isVisible()
        _waehlen(d, "BT-22")
        qapp.processEvents()
        z = d.zeilen["BT-22"]
        assert z.isVisible() and d.l_zusatz.isVisible() and z.b_entfernen.isVisible()
        assert d.ziel == ("bereich", "BT-22") and d.pdf.seite.modus == "rahmen"  # wartet gleich auf den Rahmen
        assert w.findData("BT-22") < 0  # gewählt: nicht mehr in der Liste
        d.pdf.seite.rahmen_gezogen.emit(*R_BEMERKUNG)
        qapp.processEvents()
        assert z.e.text() == "Wir liefern Ihnen zu unseren Verkaufs- und Lieferbedingungen"
        assert d.ziel is None and d.s.werte["BT-22"].bereich
        z.b_entfernen.click()
        qapp.processEvents()
        assert "BT-22" not in d.zeilen and "BT-22" not in d.s.zusatz and w.findData("BT-22") > 0
        d.reject()
    finally:
        texte.sprache_setzen("de")
