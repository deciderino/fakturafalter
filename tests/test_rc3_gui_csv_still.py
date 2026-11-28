# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S2 (Paket A) im Assistenten: Warnungen und Auswahl bei stillen CSV-Fehlern. Fiktive Daten."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6")

from .test_gui import BEISPIELE, fenster, konfig_datei, qapp, warten  # noqa: F401 – Fixtures
from .test_rc3_csv_still import KOPF, ZEILE


def _bis_zuordnung(d, qapp, datei):
    d.datei_setzen(datei)
    d.name.setText("Still")
    d.b_weiter.click()
    qapp.processEvents()
    d.b_weiter.click()
    qapp.processEvents()
    assert d.i == 2


def test_a1_warnung_wenn_bruttospalte_als_einzelpreis(fenster, qapp, tmp_path):
    from fakturafalter.gui.datenassistent import CsvAssistent

    datei = tmp_path / "brutto.csv"
    datei.write_text(KOPF.replace("Einzelpreis", "Preis brutto") + "\n" + ZEILE + "\n", encoding="utf-8")
    d = CsvAssistent(fenster, fenster)
    _bis_zuordnung(d, qapp, datei)
    assert "BT-146" not in d.zuordnung()  # nicht still vorgeschlagen
    assert not d.l_warnung.isVisibleTo(d)
    i = d.fmt.kopf.index("Preis brutto")
    d.spalten[i].setCurrentIndex(d.spalten[i].findData("BT-146"))
    qapp.processEvents()
    assert d.zuordnung()["BT-146"] == "Preis brutto"
    assert d.l_warnung.isVisibleTo(d) and "„Preis brutto“" in d.l_warnung.text()
    assert "Umsatzsteuer" in d.l_warnung.text()
    d.reject()


def test_a3_datum_mit_monatsnamen_und_warnung(fenster, qapp, tmp_path):
    from fakturafalter.gui.datenassistent import CsvAssistent

    datei = tmp_path / "us.csv"
    datei.write_text(KOPF + "\n" + ZEILE.replace("02.10.2026;01.10.2026", "10/02/2026;10/01/2026") + "\n",
                     encoding="utf-8")
    d = CsvAssistent(fenster, fenster)
    d.datei_setzen(datei)
    d.name.setText("US")
    d.b_weiter.click()
    qapp.processEvents()
    assert "„10/02/2026“ = 10. Februar 2026" in d.l_datum.text()
    assert "Achtung" in d.l_datum.text() and d.l_datum.objectName() == "warn"
    d.f_datum.setCurrentIndex(d.f_datum.findData("%m/%d/%Y"))
    qapp.processEvents()
    assert "= 2. Oktober 2026" in d.l_datum.text()
    d.reject()


def test_a5_unsichere_vorschlaege_gelb(fenster, qapp, tmp_path):
    from fakturafalter.gui.datenassistent import CsvAssistent

    datei = tmp_path / "kurz.csv"
    datei.write_text(KOPF.replace("Rechnungsnummer", "Nr") + "\n" + ZEILE + "\n", encoding="utf-8")
    d = CsvAssistent(fenster, fenster)
    _bis_zuordnung(d, qapp, datei)
    i = d.fmt.kopf.index("Nr")
    assert d.zuordnung()["BT-1"] == "Nr"
    assert d.spalten[i].property("unsicher") and d.spalten[i].toolTip()
    assert not d.spalten[d.fmt.kopf.index("Kundenname")].property("unsicher")
    assert d.l_warnung.isVisibleTo(d) and "„Nr“" in d.l_warnung.text()
    d.spalten[i].setCurrentIndex(d.spalten[i].findData("BT-1"))  # gleiche Wahl: bleibt gelb
    d.spalten[i].setCurrentIndex(0)
    d.spalten[i].setCurrentIndex(d.spalten[i].findData("BT-1"))  # selbst bestätigt
    qapp.processEvents()
    assert not d.spalten[i].property("unsicher") and not d.l_warnung.isVisibleTo(d)
    d.reject()


def test_a11_dos_datei_mit_hinweis_und_auswahl(fenster, qapp, tmp_path):
    from fakturafalter.gui.datenassistent import CsvAssistent

    datei = tmp_path / "dos.csv"
    datei.write_bytes((KOPF + "\n" + ZEILE.replace("Beispiel Handel GmbH", "Müller GmbH") + "\n").encode("cp850"))
    d = CsvAssistent(fenster, fenster)
    d.datei_setzen(datei)
    d.name.setText("DOS")
    d.b_weiter.click()
    qapp.processEvents()
    assert d.fmt.kodierung == "cp850" and d.f_kod.currentData() == "cp850"
    assert d.l_kod.isVisibleTo(d) and "DOS" in d.l_kod.text()
    d.f_kod.setCurrentIndex(d.f_kod.findData("utf-8"))  # nicht lesbar: Meldung, keine Ausnahme
    qapp.processEvents()
    assert d.fmt.kodierung == "cp850"
    d.reject()


def test_a11_mac_datei_stuerzt_nicht_ab(fenster, qapp, tmp_path):
    from fakturafalter.gui.datenassistent import CsvAssistent

    datei = tmp_path / "mac.csv"
    datei.write_bytes((KOPF + "\r" + ZEILE + "\r").encode("utf-8"))
    d = CsvAssistent(fenster, fenster)
    d.datei_setzen(datei)
    assert d.fmt and len(d.fmt.kopf) == len(KOPF.split(";")) and not d.l_kod.isVisibleTo(d)
    d.reject()


def test_s31_kopfzeile_in_zeile_auch_fuer_csv(fenster, qapp, tmp_path):
    from fakturafalter.gui.datenassistent import CsvAssistent

    datei = tmp_path / "titel.csv"
    datei.write_text("Rechnungsexport Oktober 2026\n" + KOPF + "\n" + ZEILE + "\n", encoding="utf-8")
    d = CsvAssistent(fenster, fenster)
    d.datei_setzen(datei)
    d.name.setText("Titel")
    d.b_weiter.click()
    qapp.processEvents()
    assert d.box_tabelle.isVisibleTo(d) and not d.f_blatt.isVisibleTo(d)
    assert d.f_start.value() == 2 and d.fmt.kopf[0] == "Rechnungsnummer"
    d.f_start.setValue(1)
    qapp.processEvents()
    assert d.fmt.kopf[0] == "Rechnungsexport Oktober 2026"
    d.f_start.setValue(2)
    qapp.processEvents()
    assert d.fmt.kopf[0] == "Rechnungsnummer"
    d.reject()


def test_s32_uebernommene_nummer_grau(fenster, qapp, tmp_path):
    from fakturafalter import csv_einrichtung as ce
    from fakturafalter.gui.datenassistent import CsvAssistent

    datei = tmp_path / "fill.csv"
    datei.write_text(KOPF + "\n" + ZEILE + "\n;;;;;;;Mutter M6;2;Stück;1,50;19 %;\n", encoding="utf-8")
    d = CsvAssistent(fenster, fenster)
    _bis_zuordnung(d, qapp, datei)
    it = d.t_map.item(2, 0)
    assert it.text() == "RE-2026-8001" and it.font().italic() and it.toolTip()
    assert d.l_warnung.isVisibleTo(d) and _texts_in(d.l_warnung.text(), ce.AUFFUELLEN_HINWEIS)
    d.reject()


def _texts_in(text, hinweis):
    return hinweis.split(" (")[0] in text
