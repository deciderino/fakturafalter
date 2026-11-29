# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc4, kleine Feldlücken (FELDABDECKUNG L03, L04, Q-C, Q-D): Überschriften BT-3/BT-120, Belegart 389/875–877,
Schema der Artikelkennung (BT-157-1) nur für GTIN, Warnung für 386 bei XRechnung. Fiktive Daten."""

from datetime import date
from decimal import Decimal as D

import pytest

from fakturafalter import aufbau, cii, pipeline, rechnen
from fakturafalter import csv_einrichtung as ce
from fakturafalter.modell import Herkunft

H = Herkunft("test", 1.0)
DEF = {"mappings": {"steuer": {"unbekannt": "satz"}}}
KOPF = {"BT-1": "RE-1", "BT-2": date(2026, 11, 20), "BT-44": "Beispiel Handel GmbH", "BT-50": "Weg 1",
        "BT-53": "12345", "BT-52": "Musterstadt", "BT-110": D("1.90")}


def _bauen(konfig, kopf=None, pos=None):
    k = {f: (v, H) for f, v in {**KOPF, **(kopf or {})}.items()}
    z = {"BT-153": "Ware", "BT-129": D("1"), "BT-146": D("10"), "steuer": "19", **(pos or {})}
    r = aufbau.rechnung_bauen(k, [{f: (v, H) for f, v in z.items()}], DEF, konfig, "t")
    rechnen.berechnen(r)
    return r


# ---------------------------------------------------------------- L03
@pytest.mark.parametrize("kopf, feld", [("BT-3", "belegart"), ("bt3", "belegart"), ("Belegart (BT-3)", "belegart"),
                                        ("BT-120", "steuerhinweis"), ("BT 120", "steuerhinweis"),
                                        ("Grund der Steuerbefreiung (BT-120)", "steuerhinweis")])
def test_ueberschrift_mit_bt_nummer_wird_erkannt(kopf, feld):
    assert ce.bt_feld(kopf) == feld
    assert ce.spalten_vorschlagen(["Rechnungsnummer", kopf])[feld] == kopf


def test_bt3_und_bt120_nicht_mit_anderen_nummern_verwechselt():
    assert ce.bt_feld("BT-30") is None or ce.bt_feld("BT-30") != "belegart"
    assert ce.bt_feld("BT-1200") is None
    assert ce.bt_feld("BT-12") != "steuerhinweis"


@pytest.mark.parametrize("eingabe, code", [("389", "389"), ("Gutschriftverfahren", "389"), ("875", "875"),
                                           ("876", "876"), ("877", "877"), ("Gutschrift", "381"),
                                           ("380", "380"), ("Rechnung", "380"), ("751", "380")])
def test_belegart_codes(konfig, eingabe, code):
    r = _bauen(konfig, {"belegart": eingabe})
    assert r.art == code
    assert (eingabe == "751") == any("nicht zugeordnet" in h.text for h in r.hinweise)  # unbekannt: Hinweis, nie still
    assert f"<ram:TypeCode>{code}</ram:TypeCode>" in cii.erzeugen(r).decode()


# ---------------------------------------------------------------- L04, Q-E
@pytest.mark.parametrize("kennung", ["4000000000013", "40000000", "400000000001", "40000000000008"])
def test_gtin_format_bekommt_schema_0160(konfig, kennung):
    r = _bauen(konfig, pos={"BT-157": kennung})
    (p,) = r.positionen
    assert (p.standard_id, p.standard_schema) == (kennung, "0160")


@pytest.mark.parametrize("kennung", ["ABC-123", "12345", "4000000000013X", "123456789"])
def test_keine_gtin_ohne_schema_geht_nach_zu_pruefen(konfig, kennung):
    r = _bauen(konfig, pos={"BT-157": kennung})
    (p,) = r.positionen
    assert p.standard_id == "" and p.standard_schema == ""
    assert r.status == "pruefen"
    assert any(f"„{kennung}“ ist keine GTIN" in h.text and h.feld == "Pos 1 BT-157" for h in r.hinweise)
    assert "StandardItemIdentification" not in cii.erzeugen(r).decode().replace("GlobalID", "")  # nichts mit Schema


def test_eigenes_schema_bt157_1_gilt(konfig):
    r = _bauen(konfig, pos={"BT-157": "ABC-123", "BT-157-1": "0088"})
    (p,) = r.positionen
    assert (p.standard_id, p.standard_schema) == ("ABC-123", "0088") and r.status == "ok"


# ---------------------------------------------------------------- Q-D
def test_386_bei_xrechnung_warnt_aber_blockiert_nicht(konfig):
    konfig.xrechnung_zusatz = True
    r = _bauen(konfig, {"belegart": "386"})
    r.ausgabeformat = "XRECHNUNG"
    r.kaeufer.elektronische_adresse = "k@example.invalid"
    r.leitweg_id = "04011000-12345-34"
    pipeline.xrechnung_vorpruefen(r, konfig)
    pipeline.xrechnung_vorpruefen(r, konfig)  # mehrfach aufrufbar: genau eine Warnung
    w = [h for h in r.hinweise if h.stufe == "warnung" and h.feld == "BT-3"]
    assert len(w) == 1 and "BR-DE-17" in w[0].text and r.status == "ok"


def test_386_ohne_xrechnung_keine_warnung(konfig):
    r = _bauen(konfig, {"belegart": "386"})
    pipeline.xrechnung_vorpruefen(r, konfig)
    assert not [h for h in r.hinweise if h.stufe == "warnung" and h.feld == "BT-3"]


@pytest.mark.parametrize("art", ["380", "381", "384", "389", "875"])
def test_andere_belegarten_bei_xrechnung_ohne_warnung(konfig, art):
    konfig.xrechnung_zusatz = True
    r = _bauen(konfig, {"belegart": art})
    r.ausgabeformat = "XRECHNUNG"
    pipeline.xrechnung_vorpruefen(r, konfig)
    assert not [h for h in r.hinweise if h.stufe == "warnung" and h.feld == "BT-3"]


# ---------------------------------------------------------------- rc4 Block 4: Kennungen der Position sauber übernehmen
def test_gtin_mit_leerzeichen_wird_ohne_leerzeichen_geschrieben(konfig):
    r = _bauen(konfig, pos={"BT-157": "4006 3813 3393 1"})
    (p,) = r.positionen
    assert (p.standard_id, p.standard_schema) == ("4006381333931", "0160")


@pytest.mark.parametrize("eingabe, code", [("DE", "DE"), ("at", "AT"), ("Deutschland", "DE"), ("Tschechien", "CZ")])
def test_herkunftsland_wird_iso_code(konfig, eingabe, code):
    r = _bauen(konfig, pos={"BT-159": eingabe})
    assert r.positionen[0].ursprungsland == code
    assert r.status == "ok", [str(h) for h in r.hinweise]


def test_unbekanntes_herkunftsland_geht_nach_zu_pruefen(konfig):
    r = _bauen(konfig, pos={"BT-159": "Atlantis"})
    assert r.positionen[0].ursprungsland == ""
    assert r.status == "pruefen" and any("Herkunftsland" in h.text and "Atlantis" in h.text for h in r.hinweise)


def test_feste_rc4_hinweise_haben_englischen_text():
    """Die festen (nicht zusammengesetzten) Hinweise aus rc4 sind übersetzt; die Texte werden aus dem Quelltext gelesen."""
    import re
    from pathlib import Path

    from fakturafalter.gui import texte

    src = Path(aufbau.__file__).parent
    roh = "\n".join((src / f).read_text(encoding="utf-8") for f in ("aufbau.py", "pipeline.py", "rechnen.py"))
    fest = [eval("(" + m.group(1) + ")") for m in re.finditer(  # noqa: S307 – nur Literale aus dem eigenen Quelltext
        r'(?:hinweis|melden)\(\s*"\w+",\s*((?:"(?:[^"\\]|\\.)*"\s*)+)[,)]', roh)]
    marken = ("(BT-49-1) ohne", "(BT-60/BT-61) ohne", "(BT-122/BT-123) ohne", "(BT-21) ohne", "Belegart 386 (",
              "Beim Lesen eines PDF ohne CSV kann")
    neu = [t for t in fest if any(m in t for m in marken)]
    assert len(neu) == len(marken), neu
    for t in neu:
        assert texte.EN.get(t, t) != t, t
