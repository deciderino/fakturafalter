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


def test_ohne_steuerspalte_weiter_mit_hinweis_steuer_wird_berechnet(fenster, qapp, tmp_path):
    from fakturafalter.gui.datenassistent import CsvAssistent

    zeilen = (BEISPIELE / "variante-a_positionen_utf8.csv").read_text(encoding="utf-8").splitlines()
    alt = tmp_path / "ohne_ust.csv"
    alt.write_text("\n".join(z.rsplit(",", 1)[0] for z in zeilen) + "\n", encoding="utf-8")
    d = CsvAssistent(fenster, fenster)
    _bis_zuordnung(d, qapp, alt)
    # rc4 (Summenregel): kein Pflichtfeld mehr – „Weiter“ geht, ein Hinweis sagt, dass die App die Steuer selbst rechnet
    assert d.b_weiter.isEnabled()
    assert "Steuerbetrag" not in d.l_fehlt.text()
    assert "rechnet Fakturafalter die Umsatzsteuer je Steuersatz selbst" in d.l_warnung.text()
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


def _spalten_je_block(qapp, steuer_feld):
    from fakturafalter.gui.blockassistent import SpaltenJeBlock

    zeilen = [
        ["Satzart", "Rechnungsnr", "Datum", "Kunde"], ["K", "RE-2026-2205", "18.11.2026", "Beispiel Elektro KG"],
        ["Satzart", "Artikel", "Menge", "Einzelpreis", "USt-Satz"], ["P", "Schaltaktor", "1", "129,00", "19"],
        ["Satzart", "Steuersatz", "Netto", "USt"], ["T", "19", "129,00", "24,51"],
    ]
    bloecke = [
        {"typ": "kopf", "start": 1, "kopf": zeilen[0], "daten": [(2, zeilen[1])]},
        {"typ": "positionen", "wiederholend": True, "start": 3, "kopf": zeilen[2], "daten": [(4, zeilen[3])]},
        {"typ": "summen", "start": 5, "kopf": zeilen[4], "daten": [(6, zeilen[5])]},
    ]
    felder = {0: {1: "BT-1", 2: "BT-2", 3: "BT-44"}, 1: {1: "BT-153", 2: "BT-129", 3: "BT-146", 4: "steuer"},
              2: {1: "steuerblock_satz", 2: "steuerblock_netto"}}
    if steuer_feld:
        felder[2][3] = steuer_feld
    s = SpaltenJeBlock()
    s.setzen(zeilen, bloecke, felder)
    qapp.processEvents()
    return s


def test_block_assistent_steuerblock_erfuellt_pflicht(qapp):
    s = _spalten_je_block(qapp, "steuerblock_ust")
    # ab rc6: Pflichtspalte mit Markierung je Zeile
    assert ("ok", "Steuerbetrag", "Summen · Sp. 4 USt") in s.pflicht_zeilen()
    assert s.l_pflicht_status.text() == "✓  Alle Pflichtangaben zugeordnet"
    s.close()


def test_block_assistent_ohne_steuerbetrag_hinweis(qapp):
    s = _spalten_je_block(qapp, None)
    # rc4: Steuerbetrag ist optional (rc3: Pflicht, „eins davon genügt“)
    assert (
        "optional", "Steuerbetrag (optional)", "fehlt er, rechnet Fakturafalter die Umsatzsteuer selbst"
    ) in s.pflicht_zeilen()
    assert s.l_pflicht_status.text() == "✓  Alle Pflichtangaben zugeordnet"
    s.close()


def test_englische_texte_fuer_steuerquellen_und_gruppen():
    """S1.8: Feldnamen, Gruppen, Pflichthinweis „Steuerbetrag“ und die Preis-Stellen-Einstellung haben eine
    englische Fassung (Feld-Tooltips bleiben wie bisher deutsch)."""
    from fakturafalter import csv_einrichtung as ce
    from fakturafalter.gui import datenassistent, texte

    namen = [f[1] for f in ce.FELDER] + list(ce.GRUPPE_TITEL.values())
    namen += [ce.STEUER_FEHLT, datenassistent.PREIS_STELLEN_TIPP]
    namen += [t for _c, t in datenassistent.PREIS_STELLEN]
    fehlt = [n for n in namen if n not in texte.EN and not n.isdigit()]
    assert not fehlt, fehlt
    texte.sprache_setzen("en")
    try:
        assert texte._(ce.FELD["ust_position"][1]) == "VAT amount per line"
        assert texte._(ce.FELD["BT-115"][1]) == "Amount due"
        assert texte._(ce.GRUPPE_TITEL["summen"]) == "Totals and VAT"
        assert "one of them is enough" in texte._(ce.STEUER_FEHLT)
    finally:
        texte.sprache_setzen("de")


def test_rc4_hinweis_steuer_wird_berechnet_hat_englische_fassung():
    from fakturafalter import csv_einrichtung as ce
    from fakturafalter.gui import texte

    texte.sprache_setzen("en")
    try:
        t = texte._(ce.STEUER_BERECHNET_HINWEIS)
        assert t != ce.STEUER_BERECHNET_HINWEIS and "calculates the VAT per tax rate itself" in t
        assert "optional" in texte._("optional – fehlt er, rechnet Fakturafalter die Umsatzsteuer selbst")
    finally:
        texte.sprache_setzen("de")
