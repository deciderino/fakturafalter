# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc4: Gruppe „Weitere Felder“ (Feldkatalog) in den Assistenten – eingeklappt, per Klick aufklappbar, kein neues Fenster.
Fiktive Daten."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

pytest.importorskip("PySide6")
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QComboBox  # noqa: E402

from fakturafalter import csv_einrichtung as ce
from fakturafalter import feldkatalog as fk
from fakturafalter.gui import datenassistent as da
from fakturafalter.gui.feldsuche import WEITERE_KOPF, FeldSuche


from .test_gui import fenster, konfig_datei, qapp  # noqa: E402,F401 – Fixtures
from .test_rc3_gui_steuerpflicht import _bis_zuordnung  # noqa: E402


def _liste(f: FeldSuche):
    return [(f.liste.item(i).text(), f.liste.item(i).data(Qt.ItemDataRole.UserRole)) for i in range(f.liste.count())]


def test_feldsuche_gruppe_eingeklappt_und_aufklappbar(qapp):
    f = FeldSuche(wiederholend=True)
    z = _liste(f)
    n = len(ce.weitere_felder(True))
    assert z[-1] == (f"▸ Weitere Felder ({n})", WEITERE_KOPF)
    assert not {k.bt for k in fk.KATALOG} & {d for _t, d in z}
    f.liste.setCurrentRow(f.liste.count() - 1)  # Klick auf den Kopf: aufklappen, Zuordnung bleibt leer
    z = _liste(f)
    assert {k.bt for k in fk.KATALOG if k.csv} <= {d for _t, d in z}
    assert (f"▾ Weitere Felder ({n})", WEITERE_KOPF) in z
    assert f.feld() in ("", WEITERE_KOPF) or f.feld() == ""  # der Kopf ist nie ein Feld
    f.liste.setCurrentRow(next(i for i, (_t, d) in enumerate(z) if d == WEITERE_KOPF))  # wieder zuklappen
    assert _liste(f)[-1][1] == WEITERE_KOPF and "BT-9" not in {d for _t, d in _liste(f)}


def test_feldsuche_emittiert_beim_kopf_nichts(qapp):
    f = FeldSuche(wiederholend=True)
    erhalten = []
    f.geaendert.connect(erhalten.append)
    f.liste.setCurrentRow(f.liste.count() - 1)
    assert erhalten == []


def test_feldsuche_findet_katalogfeld_ohne_aufklappen(qapp):
    f = FeldSuche(wiederholend=True)
    f.suche.setText("Rundung")
    assert "BT-114" in {d for _t, d in _liste(f)}
    assert WEITERE_KOPF not in {d for _t, d in _liste(f)}  # bei einer Suche kein Kopf, nur Treffer


def test_feldsuche_gesetztes_katalogfeld_ist_sichtbar(qapp):
    f = FeldSuche(wiederholend=True)
    f.set_feld("BT-45")
    assert f.feld() == "BT-45"
    assert "BT-45" in {d for _t, d in _liste(f)}


def test_feldsuche_ohne_positionen_nur_kopffelder(qapp):
    f = FeldSuche(wiederholend=False)
    f.liste.setCurrentRow(f.liste.count() - 1)
    ids = {d for _t, d in _liste(f)}
    assert "BT-9" in ids and "BT-140" not in ids


def _combo():
    b = QComboBox()
    b.addItem("– nicht verwenden –", "")
    da._feldliste_gruppiert(b)
    return b


def test_combo_gruppe_eingeklappt_und_umschaltbar(qapp):
    b = _combo()
    kopf = b.property("weitere_kopf")
    assert b.itemData(kopf) == WEITERE_KOPF and b.itemText(kopf).startswith("▸ Weitere Felder (")
    assert b.view().isRowHidden(kopf + 1) and b.view().isRowHidden(b.count() - 1)
    da._weitere_umschalten(b)
    assert not b.view().isRowHidden(kopf + 1) and b.itemText(kopf).startswith("▾")
    da._weitere_umschalten(b)
    assert b.view().isRowHidden(kopf + 1)


def test_combo_gewaehltes_katalogfeld_oeffnet_die_gruppe(qapp):
    b = _combo()
    b.setCurrentIndex(b.findData("BT-9"))
    assert b.currentData() == "BT-9" and not b.view().isRowHidden(b.currentIndex())
    assert b.property("weitere_offen")


def test_combo_ohne_katalogwahl_bleibt_zu_und_kopf_ist_kein_feld(qapp):
    b = _combo()
    b.setCurrentIndex(b.findData("BT-1"))
    assert not b.property("weitere_offen")
    assert b.findData(WEITERE_KOPF) == b.property("weitere_kopf")


def test_assistent_ordnet_faelligkeitsdatum_zu_und_klappt_auf(fenster, qapp, tmp_path):
    """Ende-zu-Ende im Assistenten: Spalte „Fälligkeitsdatum“ steht auf BT-9, die Gruppe ist dafür offen."""
    from fakturafalter.gui.datenassistent import CsvAssistent

    datei = tmp_path / "f.csv"
    datei.write_text(
        "Rechnungsnummer;Rechnungsdatum;Kundenname;Bezeichnung;Menge;Einzelpreis;Steuersatz;Fälligkeitsdatum;Summe USt\n"
        "RE-1;02.11.2026;Beispiel Handel GmbH;Ware;1;100,00;19 %;18.12.2026;19,00\n", encoding="utf-8")
    d = CsvAssistent(fenster, fenster)
    _bis_zuordnung(d, qapp, datei)
    assert d.zuordnung().get("BT-9") == "Fälligkeitsdatum"
    b = d.spalten[d._map_kopf.index("Fälligkeitsdatum")]
    assert b.currentData() == "BT-9" and b.property("weitere_offen")
    andere = d.spalten[d._map_kopf.index("Kundenname")]
    assert not andere.property("weitere_offen")
    d.reject()


def test_combo_klick_auf_den_kopf_klappt_auf_ohne_zuordnung_zu_aendern(qapp):
    from PySide6.QtTest import QTest

    b = _combo()
    b.setCurrentIndex(b.findData("BT-1"))
    gesehen = []
    b.currentIndexChanged.connect(gesehen.append)
    b.show()
    b.showPopup()
    v = b.view()
    kopf = b.property("weitere_kopf")
    ix = v.model().index(kopf, 0)
    v.scrollTo(ix)
    qapp.processEvents()
    QTest.mouseClick(v.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, v.visualRect(ix).center())
    qapp.processEvents()
    assert b.property("weitere_offen") and b.currentData() == "BT-1" and gesehen == []
    QTest.mouseClick(v.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, v.visualRect(ix).center())
    assert not b.property("weitere_offen") and gesehen == []
    b.hidePopup()
    b.close()


# ---------------------------------------------------------------- Q15: Hinweis auf nicht verwendete Spalten
def test_ungenutzte_spalte_mit_feldnamen_bekommt_einen_hinweis():
    zu = {"BT-1": "Rechnungsnummer"}
    assert ce.ungenutzte_spalten(["Rechnungsnummer", "Fälligkeitsdatum"], zu) == [("Fälligkeitsdatum", "Fälligkeitsdatum")]
    # zugeordnete Spalten, unbekannte Namen und zu kurze Namen: kein Hinweis
    zu2 = {"BT-1": "Rechnungsnummer", "BT-9": "Fälligkeitsdatum"}
    assert ce.ungenutzte_spalten(["Rechnungsnummer", "Fälligkeitsdatum", "Lagerplatz", "Nr"], zu2) == []


def test_hoechstens_vier_hinweise():
    kopf = ["Fälligkeitsdatum", "Rundungsbetrag", "Objektkennung", "Projektnummer", "Vertragsnummer", "Auftragsnummer"]
    assert len(ce.ungenutzte_spalten(kopf, {})) <= 4


def test_assistent_zeigt_hinweis_fuer_abgewaehlte_spalte(fenster, qapp, tmp_path):
    from fakturafalter.gui.datenassistent import CsvAssistent

    datei = tmp_path / "q15.csv"
    datei.write_text(
        "Rechnungsnummer;Rechnungsdatum;Kundenname;Bezeichnung;Menge;Einzelpreis;Steuersatz;Fälligkeitsdatum\n"
        "RE-1;02.11.2026;Beispiel Handel GmbH;Ware;1;100,00;19 %;18.12.2026\n", encoding="utf-8")
    d = CsvAssistent(fenster, fenster)
    _bis_zuordnung(d, qapp, datei)
    assert "klingt nach" not in d.l_warnung.text()  # zugeordnet: kein Hinweis
    j = d._map_kopf.index("Fälligkeitsdatum")
    d.spalten[j].setCurrentIndex(0)  # Nutzer wählt „nicht verwenden“
    qapp.processEvents()
    assert "„Fälligkeitsdatum“ klingt nach „Fälligkeitsdatum“" in d.l_warnung.text()
    d.reject()


def test_assistent_schlaegt_null_prozent_laut_steuerhinweis_vor(fenster, qapp, tmp_path):
    from fakturafalter import csv_einrichtung as ce
    from fakturafalter.gui.datenassistent import CsvAssistent

    datei = tmp_path / "rc.csv"
    datei.write_text(
        "Rechnungsnummer;Rechnungsdatum;Kundenname;Bezeichnung;Menge;Einzelpreis;Steuersatz;Steuerhinweis\n"
        "RE-1;02.11.2026;Beispiel Bau GmbH;Bau;1;100,00;0 %;Reverse Charge nach § 13b UStG\n", encoding="utf-8")
    d = CsvAssistent(fenster, fenster)
    _bis_zuordnung(d, qapp, datei)
    assert d.zuordnung().get("steuerhinweis") == "Steuerhinweis"
    assert d.steuer_wahl["0 %"].currentData() == ce.HINWEIS_WAHL
    d.reject()
