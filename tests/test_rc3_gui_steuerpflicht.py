# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S1.5: Der Datenassistent verlangt einen Steuerbetrag aus der Quelle (eine Spalte genügt). Fiktive Daten."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6")

from .test_gui import BEISPIELE, fenster, konfig_datei, qapp, warten  # noqa: F401 – Fixtures


def _bis_zuordnung(d, qapp, datei):
    d.datei_setzen(datei)
    d.name.setText("Steuer")
    d.b_weiter.click()
    qapp.processEvents()
    d.b_weiter.click()
    qapp.processEvents()
    assert d.i == 2


def test_ohne_steuerspalte_kein_weiter_mit_hinweis(fenster, qapp, tmp_path):
    from fakturafalter.gui.datenassistent import CsvAssistent

    zeilen = (BEISPIELE / "variante-a_positionen_utf8.csv").read_text(encoding="utf-8").splitlines()
    alt = tmp_path / "ohne_ust.csv"
    alt.write_text("\n".join(z.rsplit(",", 1)[0] for z in zeilen) + "\n", encoding="utf-8")
    d = CsvAssistent(fenster, fenster)
    _bis_zuordnung(d, qapp, alt)
    assert not d.b_weiter.isEnabled()
    assert "Steuerbetrag" in d.l_fehlt.text() and "eins davon genügt" in d.l_fehlt.text()
    d.reject()


def test_mit_summe_ust_weiter(fenster, qapp):
    from fakturafalter.gui.datenassistent import CsvAssistent

    d = CsvAssistent(fenster, fenster)
    _bis_zuordnung(d, qapp, BEISPIELE / "variante-a_positionen_utf8.csv")
    assert d.zuordnung().get("BT-110") == "ust_summe"
    assert d.b_weiter.isEnabled()
    assert "Steuerbetrag" not in d.l_fehlt.text()
    d.reject()


def test_nur_null_prozent_braucht_keine_steuerspalte(fenster, qapp, tmp_path):
    from fakturafalter.gui.datenassistent import CsvAssistent

    datei = tmp_path / "null.csv"
    datei.write_text(
        "Rechnungsnummer;Rechnungsdatum;Leistungsdatum;Kundenname;Bezeichnung;Menge;Einheit;Einzelpreis;Steuersatz;"
        "Straße;PLZ;Ort\n"
        "RE-2026-7001;02.11.2026;31.10.2026;Beispiel Handel GmbH;Fachbuch;1;Stück;20,00;0 %;Beispielweg 5;12345;"
        "Musterstadt\n", encoding="utf-8")
    d = CsvAssistent(fenster, fenster)
    _bis_zuordnung(d, qapp, datei)
    assert d.zuordnung().get("steuer") == "Steuersatz"
    assert "Steuerbetrag" not in d.l_fehlt.text()
    d.reject()
