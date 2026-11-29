# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc4, Befund 1: keine Zeile geht still verloren. Summenwort + Menge und Preis = Position; Zeile nur mit Betrag =
Position (Menge fehlt -> Zu prüfen); echte Summenzeilen werden gegen die laufende Summe bestätigt, sonst Zu prüfen.
Fiktive Daten."""

from decimal import Decimal as D

import pytest

from .test_rc3_csv_still import KOPF, ZEILE, _assistent, _lesen, _schreiben, _texte

K2 = KOPF + ";Positionsbetrag"
Z1 = ZEILE + ";15,00"  # Schraube M6: 10 x 1,50 = 15,00, USt 2,85
Z1B = ZEILE.replace("2,85", "3,42") + ";15,00"  # mit der zweiten Position (3,00): USt gesamt 3,42


def _r(tmp_path, konfig, *zeilen, kopf=K2, name="b.csv"):
    pfad = _schreiben(tmp_path, kopf + "\n" + "\n".join(zeilen) + "\n", name)
    _f, _z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    return r


def test_uebertrag_mit_menge_und_preis_ist_position(tmp_path, konfig):
    r = _r(tmp_path, konfig, ZEILE.replace("2,85", "2,85"), ";;;;;;;Übertrag;2;Stück;0,01;19 %;", kopf=KOPF)
    assert len(r.positionen) == 2
    assert r.summen.netto == D("15.02")
    assert not _texte(r, "fehler")


def test_summenwort_in_bezeichnung_mit_einheit_ist_position(tmp_path, konfig):
    r = _r(tmp_path, konfig, ZEILE, ";;;;;;;Zwischensumme Montage;1;Stück;100,00;19 %;", kopf=KOPF)
    assert len(r.positionen) == 2 and r.summen.netto == D("115.00")


def test_summenwort_mit_menge_und_preis_ohne_einheit_wird_position_mit_pruefen(tmp_path, konfig):
    # Einheit-Spalte ist zugeordnet, aber leer: Excel summiert Spalten -> unsicher
    r = _r(tmp_path, konfig, ZEILE, ";;;;;;;Summe;10;;1,50;19 %;", kopf=KOPF)
    assert len(r.positionen) == 2
    assert r.status == "pruefen"
    assert any("Summe" in t and ("Einheit" in t or "Summenzeile" in t) for t in _texte(r, "pruefen"))


def test_betragszeile_ohne_menge_und_preis_ist_position_und_geht_nach_zu_pruefen(tmp_path, konfig):
    for mitte in (";;;;;;;;;;;19 %;;5,00", ";;;;;;;;;;;;;5,00", ";;;;;;;Sonderposten;;;;19 %;;5,00"):
        r = _r(tmp_path, konfig, Z1.replace("2,85", "3,42"), mitte, ";;;;;;;Mutter M6;2;Stück;1,50;19 %;;3,00",
               name=f"b{len(mitte)}.csv")
        assert r.status == "pruefen", (mitte, _texte(r))
        assert len(r.positionen) == 3
        assert any("Menge" in t or "Preis" in t for t in _texte(r, "pruefen"))


def test_summenzeile_mit_passender_summe_wird_bestaetigt(tmp_path, konfig):
    r = _r(tmp_path, konfig, Z1B, ";;;;;;;Mutter M6;2;Stück;1,50;19 %;;3,00", ";;;;;;;Summe;;;;;;18,00")
    assert len(r.positionen) == 2
    assert r.status == "ok", _texte(r, "pruefen")
    assert any("bestätigt" in t for t in _texte(r, "info"))


def test_summenzeile_mit_falscher_summe_geht_nach_zu_pruefen(tmp_path, konfig):
    r = _r(tmp_path, konfig, Z1, ";;;;;;;Mutter M6;2;Stück;1,50;19 %;;3,00", ";;;;;;;Summe;;;;;;21,00")
    assert len(r.positionen) == 2
    assert r.status == "pruefen"
    assert any("21,00" in t or "21.00" in t for t in _texte(r, "pruefen"))


def test_excel_summenzeile_mit_summe_der_menge_und_des_betrags(tmp_path, konfig):
    r = _r(tmp_path, konfig, Z1B, ";;;;;;;Mutter M6;2;Stück;1,50;19 %;;3,00", ";;;;;;;Summe;12;;;;;18,00")
    assert len(r.positionen) == 2 and r.status == "ok", _texte(r, "pruefen")


def test_summenzeile_ohne_zahlen_und_seitenzeile_bleiben_info(tmp_path, konfig):
    r = _r(tmp_path, konfig, Z1, ";;;;;;;Summe", ";;;;;;;Seite 1 von 1")
    assert len(r.positionen) == 1 and r.status == "ok"
    assert any("übersprungen" in t for t in _texte(r, "info"))


def test_summenwort_in_jeder_zeile_mit_rechnungsnummer_bleibt_position(tmp_path, konfig):
    r = _r(tmp_path, konfig, Z1, ZEILE.replace("Schraube M6", "Gesamt").replace("2,85", "2,85") + ";15,00")
    assert len(r.positionen) == 2


def test_assistent_auffuellen_wertet_summenzeile_mit_positionsdaten_als_position():
    from fakturafalter import csv_einrichtung as ce
    class F:  # minimales Format
        kopf = ["Rechnungsnummer", "Bezeichnung", "Menge", "Einheit", "Einzelpreis"]
        zeilen = [["RE-1", "Schraube", "10", "Stück", "1,50"], ["", "Übertrag", "2", "Stück", "0,01"]]
    z = {"BT-129": "Menge", "BT-130": "Einheit", "BT-146": "Einzelpreis"}
    assert ce.auffuellen_zeilen(F, "Rechnungsnummer", z) == {1: "RE-1"}
    assert ce.auffuellen_zeilen(F, "Rechnungsnummer") == {}  # ohne Zuordnung wie bisher
