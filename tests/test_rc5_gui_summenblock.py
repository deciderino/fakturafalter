# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc5: Summenblock-Felder im PDF-Anlernen (offscreen) – Gruppe in „Weiteres Feld hinzufügen …“, Tooltips DE/EN,
Summenzeile mit Abzug/Zuschlag. Fiktive Belege (tests/pdfbau_rc5.py)."""

import os
from decimal import Decimal as D

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
pytest.importorskip("pypdfium2")

from PySide6.QtCore import Qt  # noqa: E402

from fakturafalter import anlernen  # noqa: E402
from fakturafalter.gui import texte  # noqa: E402

from .pdfbau_rc5 import POS_EIN_SATZ, rechnung_pdf  # noqa: E402
from .test_gui_anlernen import fenster, nur_pdf, qapp  # noqa: E402,F401
from .test_rc5_summenblock import _rahmen  # noqa: E402


def _assistent(qapp, fenster, pdf):
    from fakturafalter.gui.anlernen import AnlernAssistent

    pdfs = anlernen.in_warteschlange(fenster.k, [pdf])
    d = AnlernAssistent(fenster, fenster.k, fenster.konfig_pfad, pdfs, fenster.c)
    d.show()
    d.resize(1280, 900)
    d.schritt_setzen(2)
    qapp.processEvents()
    return d


@pytest.mark.parametrize("sprache", ["de", "en"])
def test_summenblock_gruppe_mit_tooltips(qapp, fenster, tmp_path, sprache):
    pdf, _ = rechnung_pdf(tmp_path, "ML-26-5101")
    texte.sprache_setzen(sprache)
    try:
        d = _assistent(qapp, fenster, pdf)
        w = d.zusatz_wahl
        liste = [w.itemText(i).strip() for i in range(w.count())]
        assert ("Summenblock" if sprache == "de" else "Totals block") in liste
        for f, de, en in (("BG-23", "USt-Zeilen je Steuersatz", "VAT lines per rate"),
                          ("BG-20", "Abzug auf die ganze Rechnung (Rabatt)", "Deduction on the whole invoice (discount)"),
                          ("BG-21", "Zuschlag auf die ganze Rechnung (z. B. Fracht)",
                           "Charge on the whole invoice (e.g. freight)")):
            i = w.findData(f)
            assert i > 0 and w.itemText(i).strip() == (de if sprache == "de" else en)
            tip = w.itemData(i, Qt.ItemDataRole.ToolTipRole)
            assert tip == texte._(anlernen.ZUSATZ_TIPPS[f])
            assert ("Rahmen" in tip) if sprache == "de" else ("frame" in tip and "Rahmen" not in tip)
        d.close()
    finally:
        texte.sprache_setzen("de")


def test_summenzeile_zeigt_abzug_und_zuschlag(qapp, fenster, tmp_path):
    pdf, soll = rechnung_pdf(tmp_path, "ML-26-5102", positionen=POS_EIN_SATZ, steuerzeilen=False,
                             abzuege=[("abzgl. 3 % Rabatt", D("12.00"), D("19"))])
    d = _assistent(qapp, fenster, pdf)
    s = d.s
    t = anlernen._de(soll["netto"])
    s.setzen("BT-109", t, s.fundstelle(t, "BT-109"))
    s.zusatzfeld_hinzufuegen("BG-20")
    s.bereich_setzen("BG-20", *_rahmen(s, "abzgl."))
    d._tabelle_anzeigen()
    qapp.processEvents()
    assert d.l_summe.text() == "Summe Positionen 400,00 − Abzug 12,00 + Zuschlag 0,00 = Netto 388,00"
    d.close()
