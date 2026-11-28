# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S1.3/S1.4: Preise und Mengen genau wie geliefert (nie gerundet), höchstens 4 Nachkommastellen, Profil
„Nachkommastellen bei Preisen“. Alle Werte fiktiv."""
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pdfplumber
import pytest
from lxml import etree

from fakturafalter import aufbau, cii, pipeline, sicht, validierung
from fakturafalter.modell import Anschrift, Partei, Position, Rechnung, Steuer
from fakturafalter.rechnen import berechnen

NS = {"ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"}
KOPF = "Rechnungsnummer;Rechnungsdatum;Leistungsdatum;Kundenname;Bezeichnung;Menge;Einheit;Einzelpreis;Steuersatz;" \
       "Straße;PLZ;Ort\n"


def _zeile(nr, bez, menge, preis, satz="19 %"):
    return f"{nr};02.11.2026;31.10.2026;Beispiel Handel GmbH;{bez};{menge};Stück;{preis};{satz};Beispielweg 5;" \
           "12345;Musterstadt\n"


def _r(*pos, kontrolle=None, gesamt=None):
    r = Rechnung(nummer="T-1", datum=date(2026, 10, 1), verkaeufer=Partei("V", Anschrift("s", "1", "o")),
                 kaeufer=Partei("K", Anschrift("s", "1", "o")))
    for i, (m, p) in enumerate(pos, 1):
        r.positionen.append(Position(nr=str(i), bezeichnung="x", menge=D(m), einheit="C62", einzelpreis=D(p),
                                     steuer=Steuer("S", D("19"))))
    for p, g in zip(r.positionen, gesamt or []):
        p.kontrolle_gesamt = None if g is None else D(g)
    r.kontrolle.update({k: D(v) for k, v in (kontrolle or {}).items()})
    return r


def _texte(r, stufe="pruefen"):
    return [h.text for h in r.hinweise if h.stufe == stufe]


# ------------------------------------------------------------------ Ausgabe genau
@pytest.mark.parametrize(("wert", "mind", "text"), [
    ("12.230000", 2, "12.23"), ("1.549", 2, "1.549"), ("40", 2, "40.00"), ("40.00", 0, "40"),
    ("0.1234", 2, "0.1234"), ("-1.5", 2, "-1.50"), ("1234.5", 0, "1234.5"), ("0", 2, "0.00"),
])
def test_genau_xml(wert, mind, text):
    assert cii.genau(D(wert), mind) == text


@pytest.mark.parametrize(("wert", "text"), [
    ("12.2300", "12,23"), ("1.549", "1,549"), ("1234.5", "1.234,50"), ("-0.1234", "-0,1234"), ("7", "7,00"),
])
def test_zahl_genau_sicht(wert, text):
    assert sicht.zahl_genau(D(wert)) == text


def test_preis_text_genau_und_preiseinheit():
    assert sicht.zahl_genau(None) == ""
    assert sicht.preis_text(D("1.549"), None, "LTR").startswith("1,549 €")
    assert sicht.preis_text(D("12.5"), D("100"), "C62").startswith("12,50 € / 100")
    assert sicht.eur(D("0.125")) == "0,13"  # Beträge: kaufmännisch (nie Banker's Rounding)


def test_xml_preise_und_menge_genau():
    r = _r(("3", "1.549"), ("2.125", "12.2345"), ("1", "10"))
    berechnen(r)
    assert r.status == "ok", r.hinweise
    x = etree.fromstring(cii.erzeugen(r))
    assert x.xpath("//ram:NetPriceProductTradePrice/ram:ChargeAmount/text()", namespaces=NS) == \
        ["1.549", "12.2345", "10.00"]
    assert x.xpath("//ram:BilledQuantity/text()", namespaces=NS) == ["3", "2.125", "1"]
    # 3 × 1,549 = 4,647 → 4,65; 2,125 × 12,2345 = 25,9983… → 26,00
    assert x.xpath("//ram:SpecifiedLineTradeSettlement//ram:LineTotalAmount/text()", namespaces=NS) == \
        ["4.65", "26.00", "10.00"]


# ------------------------------------------------------------------ mehr als 4 Stellen
def test_mehr_als_vier_stellen_prueft():
    r = _r(("1", "12.2299999"))
    berechnen(r)
    assert r.status == "pruefen"
    assert any("mehr als 4 Nachkommastellen" in t and "Nachkommastellen bei Preisen" in t for t in _texte(r))


def test_vier_stellen_und_nullen_am_ende_ok():
    r = _r(("1", "12.2345"), ("1", "12.230000"))
    berechnen(r)
    assert r.status == "ok", r.hinweise


# ------------------------------------------------------------------ Profil „Nachkommastellen bei Preisen“
@pytest.mark.parametrize(("roh", "n"), [(None, None), ("quelle", None), (2, 2), ("3", 3), (4, 4), ("Quelle", None)])
def test_preis_stellen_lesen(roh, n):
    d = {} if roh is None else {"zahlen": {"preis_stellen": roh}}
    assert aufbau.preis_stellen(d) == n


def test_preis_stellen_rundet_und_summe_passt():
    r = _r(("1000", "12.2299999"), kontrolle={"BT-109": "12230.00"})
    aufbau._preis_stellen_anwenden(r, {"zahlen": {"preis_stellen": 2}})
    assert r.positionen[0].einzelpreis == D("12.23")
    assert any("12.2299999 → 12.23" in t for t in _texte(r, "info"))
    berechnen(r)
    assert r.status == "ok", r.hinweise


def test_preis_stellen_summe_passt_nicht_mehr_prueft():
    # 10.000 × 0,123449 = 1.234,49 laut Quelle; auf 4 Stellen 0,1234 → 1.234,00
    r = _r(("10000", "0.123449"), gesamt=["1234.49"])
    aufbau._preis_stellen_anwenden(r, {"zahlen": {"preis_stellen": 4}})
    berechnen(r)
    assert r.status == "pruefen"


def test_preis_stellen_ohne_gegenpruefung_prueft():
    r = _r(("3", "1.23456"))
    aufbau._preis_stellen_anwenden(r, {"zahlen": {"preis_stellen": 3}})
    assert r.positionen[0].einzelpreis == D("1.235")  # kaufmännisch
    assert any("keine Gegenprüfung möglich" in t for t in _texte(r))


def test_preis_stellen_nullen_am_ende_kein_runden():
    r = _r(("1", "12.230000"))
    aufbau._preis_stellen_anwenden(r, {"zahlen": {"preis_stellen": 2}})
    assert not r.hinweise and r.positionen[0].einzelpreis == D("12.230000")


def test_preis_stellen_ungueltig_klare_meldung():
    r = _r(("1", "1.5"))
    aufbau._preis_stellen_anwenden(r, {"zahlen": {"preis_stellen": 6}})
    assert any("ungültigen Wert „6“" in t for t in _texte(r))


def test_preis_stellen_bruttopreis_und_nachlass():
    r = _r(("1", "9"), kontrolle={"BT-109": "9.00"})
    p = r.positionen[0]
    p.bruttopreis, p.preisrabatt, p.einzelpreis = D("10.00004"), D("1.00004"), D("9")
    aufbau._preis_stellen_anwenden(r, {"zahlen": {"preis_stellen": 4}})
    assert (p.bruttopreis, p.preisrabatt) == (D("10.0000"), D("1.0000"))
    berechnen(r)
    assert r.status == "ok", r.hinweise


# ------------------------------------------------------------------ Ende zu Ende (Standardformat)
def _lauf(konfig, inhalt: str):
    ziel = konfig.eingang / "genau.csv"
    ziel.write_text(KOPF + inhalt, encoding="utf-8")
    lauf = pipeline.verarbeiten([ziel], konfig)
    assert not lauf.datei_fehler, lauf.datei_fehler
    return lauf


def _xml_aus_pdf(pdf: Path):
    import pikepdf

    with pikepdf.open(pdf) as doc:
        return etree.fromstring(next(iter(doc.attachments.values())).get_file().read_bytes())


def test_e2e_mehr_als_vier_stellen_zu_pruefen(konfig):
    lauf = _lauf(konfig, _zeile("RE-2026-5001", "Kraftstoff", "10", "1,549999"))
    assert [e.status for e in lauf.ergebnisse] == ["pruefen"]


@pytest.mark.validierung
@pytest.mark.skipif(not all(validierung.verfuegbar().values()), reason="Mustang/KoSIT nicht vorhanden")
def test_e2e_vier_stellen_kosit_und_mustang(konfig):
    """Die Grenze von 4 Nachkommastellen beim Preis: KoSIT und Mustang nehmen sie an (offline). Ab rc3 liefert die
    Quelle die Umsatzsteuer: 58,09 + 0,37 + 65,00 = 123,46 × 19 % = 23,46 (je Zeile gerundet ebenfalls 23,46)."""
    ziel = konfig.eingang / "genau.csv"
    kopf = KOPF.replace("\n", ";Summe USt\n")
    zeilen = (_zeile("RE-2026-5002", "Kraftstoff", "37,5", "1,549")
              + _zeile("RE-2026-5002", "Schrauben", "3", "0,1234")
              + _zeile("RE-2026-5002", "Montage", "1", "65"))
    ziel.write_text(kopf + zeilen.replace("\n", ";23,46\n"), encoding="utf-8")
    lauf = pipeline.verarbeiten([ziel], konfig)
    assert not lauf.datei_fehler, lauf.datei_fehler
    assert [e.status for e in lauf.ergebnisse] == ["ok"], [e.hinweise for e in lauf.ergebnisse]
    pdf = next(konfig.ausgang.glob("*_zugferd.pdf"))
    x = _xml_aus_pdf(pdf)
    assert x.xpath("//ram:NetPriceProductTradePrice/ram:ChargeAmount/text()", namespaces=NS) == \
        ["1.549", "0.1234", "65.00"]
    with pdfplumber.open(pdf) as doc:
        text = "\n".join(s.extract_text() or "" for s in doc.pages)
    assert "1,549 €" in text and "0,1234 €" in text and "65,00 €" in text
    erg = validierung.pruefen([pdf])
    assert erg and all(e.gueltig and not e.fehler for e in erg), [e.zeile() for e in erg]
    assert {"KoSIT"} <= {("KoSIT" if "KoSIT" in e.werkzeug else e.werkzeug) for e in erg}
