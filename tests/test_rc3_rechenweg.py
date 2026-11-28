# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S1: Die Quelle führt, die App rechnet exakt gegen (keine Toleranz). Alle Werte fiktiv."""
from datetime import date
from decimal import Decimal as D

import pytest

from fakturafalter.modell import (
    Anschrift,
    Partei,
    Position,
    Rechnung,
    Steuer,
    SteuerQuelle,
    ZuAbschlag,
)
from fakturafalter.rechnen import berechnen, stellen


def _r(*pos, kontrolle=None, pflicht=True, ust=None, gesamt=None):
    r = Rechnung(nummer="T-1", datum=date(2026, 10, 1), verkaeufer=Partei("V", Anschrift("s", "1", "o")),
                 kaeufer=Partei("K", Anschrift("s", "1", "o")))
    r.steuer_pflicht = pflicht
    for i, (m, p, satz) in enumerate(pos, 1):
        kat = "S" if D(satz) else "E"
        r.positionen.append(Position(nr=str(i), bezeichnung="x", menge=D(m), einheit="C62", einzelpreis=D(p),
                                     steuer=Steuer(kat, D(satz), "befreit" if not D(satz) else "")))
    for p, u in zip(r.positionen, ust or []):
        p.ust_quelle = None if u is None else D(u)
    for p, g in zip(r.positionen, gesamt or []):
        p.kontrolle_gesamt = None if g is None else D(g)
    r.kontrolle.update({k: D(v) for k, v in (kontrolle or {}).items()})
    return r


def _texte(r, stufe="pruefen"):
    return [h.text for h in r.hinweise if h.stufe == stufe]


ZEHN = [("1", "0.99", "19")] * 10  # je Satz: 9,90 × 19 % = 1,88; je Zeile: 10 × 0,19 = 1,90


def test_weg_a_je_satz_trifft_summe_ust():
    r = _r(*ZEHN, kontrolle={"BT-110": "1.88"})
    s = berechnen(r)
    assert s.ust == D("1.88") and r.rechenweg == "A" and r.status == "ok"


def test_weg_b_je_zeile_gerundet_trifft_summe_ust():
    r = _r(*ZEHN, kontrolle={"BT-110": "1.90"})
    s = berechnen(r)
    assert s.ust == D("1.90") and s.brutto == D("11.80") and r.rechenweg == "B" and r.status == "ok"
    assert any("je Zeile gerundet" in t for t in _texte(r, "info"))


def test_weg_c_ust_je_zeile_geliefert():
    r = _r(*ZEHN, ust=["0.19"] * 10)
    s = berechnen(r)
    assert s.ust == D("1.90") and r.rechenweg == "C" and r.status == "ok"


def test_weg_c_falsche_zeilensteuer_prueft():
    r = _r(("1", "10", "7"), ("1", "10", "19"), ust=["1.90", "0.70"])  # Sätze vertauscht
    berechnen(r)
    assert r.status == "pruefen"
    assert any("USt-Betrag einer Zeile" in t for t in _texte(r))


def test_weg_c_teilweise_leer_prueft():
    r = _r(("1", "10", "19"), ("1", "20", "19"), ust=["1.90", None])
    berechnen(r)
    assert r.status == "pruefen" and any("fehlt in 1 Zeile" in t for t in _texte(r))


def test_weg_c_steuerfrei_leere_zelle_zaehlt_als_null():
    r = _r(("1", "10", "19"), ("1", "20", "0"), ust=["1.90", None])
    s = berechnen(r)
    assert r.status == "ok" and s.ust == D("1.90")


def test_keine_toleranz_ein_cent_prueft():
    r = _r(("1", "10", "19"), kontrolle={"BT-110": "1.90", "BT-112": "11.91"})
    berechnen(r)
    assert r.status == "pruefen"
    r = _r(("1", "10", "19"), kontrolle={"BT-110": "1.91"})
    berechnen(r)
    assert r.status == "pruefen"


def test_ein_satz_nur_summe_ust_geht():
    r = _r(("3", "12.2300", "19"), kontrolle={"BT-110": "6.97"})
    s = berechnen(r)
    assert r.status == "ok" and s.netto == D("36.69") and s.ust == D("6.97")


def test_zwei_saetze_nur_eine_summe_aufteilung_vom_treffenden_weg():
    pos = [("1", "0.99", "19")] * 10 + [("1", "10.00", "7")]
    r = _r(*pos, kontrolle={"BT-110": "2.60"})  # B: 1,90 + 0,70
    s = berechnen(r)
    assert r.status == "ok" and r.rechenweg == "B"
    assert {z.steuer.satz: z.betrag for z in s.steuerzeilen} == {D("19"): D("1.90"), D("7"): D("0.70")}


def test_mehrdeutige_aufteilung_prueft():
    # A: 19 % 0,07+0,07 → je Satz runden(0,72×19%)=0,14; Zeilen 0,36×19%=0,0684→0,07 je Zeile → 0,14
    # Konstruiert: A und B gleiche Summe, aber andere Aufteilung
    pos = [("1", "0.03", "19")] * 3 + [("1", "0.07", "7")] * 3
    r = _r(*pos)
    from fakturafalter.rechnen import runden
    a19, a7 = runden(D("0.09") * D("0.19")), runden(D("0.21") * D("0.07"))
    b19, b7 = 3 * runden(D("0.03") * D("0.19")), 3 * runden(D("0.07") * D("0.07"))
    assert (a19 + a7 == b19 + b7) and (a19, a7) != (b19, b7)
    r.kontrolle["BT-110"] = a19 + a7
    berechnen(r)
    assert r.status == "pruefen" and any("mehrdeutig" in t for t in _texte(r))


def test_keiner_trifft_prueft_mit_beiden_werten():
    r = _r(*ZEHN, kontrolle={"BT-110": "1.89"})
    berechnen(r)
    t = " ".join(_texte(r))
    assert r.status == "pruefen" and "1.88" in t and "1.90" in t


def test_steuer_fehlt_streng_prueft():
    r = _r(("1", "10", "19"))
    berechnen(r)
    assert r.status == "pruefen" and any("Steuerbetrag fehlt" in t for t in _texte(r))


def test_steuer_fehlt_ohne_pflicht_rechnet_wie_bisher():
    r = _r(("1", "10", "19"), pflicht=False)
    assert berechnen(r).ust == D("1.90") and r.status == "ok"


def test_nur_null_prozent_braucht_keinen_steuerbetrag():
    r = _r(("2", "50", "0"))
    s = berechnen(r)
    assert r.status == "ok" and s.ust == 0


def test_brutto_liefert_die_steuer():
    r = _r(*ZEHN, kontrolle={"BT-112": "11.80"})
    s = berechnen(r)
    assert r.status == "ok" and s.ust == D("1.90") and r.rechenweg == "B"


def test_zahlbetrag_mit_anzahlung():
    r = _r(("1", "100", "19"), kontrolle={"BT-110": "19.00", "BT-115": "69.00"})
    r.vorausbezahlt = D("50.00")
    s = berechnen(r)
    assert r.status == "ok" and s.zahlbar == D("69.00") and s.brutto == D("119.00")
    r = _r(("1", "100", "19"), kontrolle={"BT-110": "19.00", "BT-115": "119.00"})
    r.vorausbezahlt = D("50.00")
    berechnen(r)
    assert r.status == "pruefen"


def test_zahlbetrag_allein_liefert_steuer():
    r = _r(("1", "100", "19"), kontrolle={"BT-115": "69.00"})
    r.vorausbezahlt = D("50.00")
    assert berechnen(r).ust == D("19.00") and r.status == "ok"


def test_positionsbetrag_wird_uebernommen_und_exakt_geprueft():
    r = _r(("3", "12.2300", "19"), gesamt=["36.69"], kontrolle={"BT-110": "6.97"})
    berechnen(r)
    assert r.status == "ok" and r.positionen[0].netto == D("36.69")
    r = _r(("3", "12.2300", "19"), gesamt=["36.70"], kontrolle={"BT-110": "6.97"})
    berechnen(r)
    t = " ".join(_texte(r))
    assert r.status == "pruefen" and "36.70" in t and "36.69" in t and "12.2300" in t
    assert r.positionen[0].netto == D("36.70")  # die Quelle führt


def test_tankstelle_drei_stellen():
    r = _r(("40", "1.549", "19"), gesamt=["61.96"], kontrolle={"BT-110": "11.77"})
    s = berechnen(r)
    assert r.status == "ok" and s.netto == D("61.96")


def test_preis_pro_100():
    r = _r(("500", "4.80", "19"), kontrolle={"BT-110": "4.56"})
    r.positionen[0].preiseinheit = D("100")
    s = berechnen(r)
    assert r.status == "ok" and s.netto == D("24.00")


def test_positionsrabatt():
    r = _r(("2", "50", "19"), gesamt=["90.00"], kontrolle={"BT-110": "17.10"})
    r.positionen[0].zu_abschlaege.append(ZuAbschlag(prozent=D("10"), grund="Rabatt", grund_code="95"))
    s = berechnen(r)
    assert r.status == "ok" and s.netto == D("90.00")


@pytest.mark.parametrize("wert", ["10.005", "0.001"])
def test_betrag_mehr_als_zwei_stellen_prueft(wert):
    r = _r(("1", "10", "19"), kontrolle={"BT-110": "1.90", "BT-112": wert})
    berechnen(r)
    assert r.status == "pruefen" and any("mehr als 2 Nachkommastellen" in t for t in _texte(r))


def test_betrag_mit_nullen_am_ende_ist_ok():
    r = _r(("1", "10", "19"), kontrolle={"BT-110": "1.900", "BT-112": "11.9000"})
    berechnen(r)
    assert r.status == "ok"


def test_stellen():
    assert stellen(D("10.500")) == 1 and stellen(D("10.005")) == 3 and stellen(D("12")) == 0
    assert stellen(D("1E+1")) == 0


def test_steuerblock_je_satz():
    pos = [("1", "0.99", "19")] * 10 + [("1", "10.00", "7")]
    r = _r(*pos)
    r.steuer_quelle = [SteuerQuelle(D("19"), D("1.90"), D("9.90")), SteuerQuelle(D("7"), D("0.70"))]
    s = berechnen(r)
    assert r.status == "ok" and r.rechenweg == "block" and s.ust == D("2.60")


def test_steuerblock_falsch_oder_unvollstaendig_prueft():
    pos = [("1", "10", "19"), ("1", "10", "7")]
    r = _r(*pos)
    r.steuer_quelle = [SteuerQuelle(D("19"), D("1.91"))]
    berechnen(r)
    t = " ".join(_texte(r))
    assert r.status == "pruefen" and "nennt den Satz 7 %" in t and "1.91" in t
    r = _r(*pos)
    r.steuer_quelle = [SteuerQuelle(D("19"), D("1.90"), D("10.01")), SteuerQuelle(D("7"), D("0.70")),
                       SteuerQuelle(D("16"), D("0"))]
    berechnen(r)
    t = " ".join(_texte(r))
    assert "10.01" in t and "16 %" in t


def test_gutschrift_negative_betraege():
    from fakturafalter import aufbau
    r = _r(("-2", "10", "19"), kontrolle={"BT-110": "-3.80", "BT-112": "-23.80"})
    r.art = "381"
    aufbau._vorzeichen(r)
    s = berechnen(r)
    assert r.status == "ok" and s.brutto == D("23.80")


def test_belegrabatt_und_zeilensteuer():
    r = _r(("1", "100", "19"), ust=["19.00"], kontrolle={"BT-110": "17.10", "BT-112": "107.10"})
    za = ZuAbschlag(betrag=D("10"), grund="Rabatt", grund_code="95")
    za.ust_quelle = D("1.90")
    r.zu_abschlaege.append(za)
    s = berechnen(r)
    assert r.status == "ok" and s.ust == D("17.10")


def test_fuenfzig_zeilen():
    pos = [("1", f"{i}.37", "19") for i in range(1, 51)]
    netto = sum(D(f"{i}.37") for i in range(1, 51))
    from fakturafalter.rechnen import runden
    r = _r(*pos, kontrolle={"BT-110": str(runden(netto * D("0.19")))})
    berechnen(r)
    assert r.status == "ok" and r.rechenweg == "A"


# ------------------------------------------------------------------ XML: Steuerblock BG-23 der Quelle (rc3)
def _xml_zwei_saetze(konfig, tmp_path, aendern=None):
    from fakturafalter import adapter_xml, cii

    r = _r(("1", "10", "7"), ("1", "20", "19"), pflicht=False)
    r.verkaeufer, r.kaeufer = konfig.absender, konfig.absender
    berechnen(r)
    x = cii.erzeugen(r).decode()
    if aendern:
        x = aendern(x)
    (tmp_path / "e.xml").write_text(x, encoding="utf-8")
    (neu,) = adapter_xml.lesen(tmp_path / "e.xml", konfig)
    return neu


def test_xml_steuerblock_wird_uebernommen(konfig, tmp_path):
    r = _xml_zwei_saetze(konfig, tmp_path)
    assert sorted((q.satz, q.betrag, q.basis, q.kategorie) for q in r.steuer_quelle) == [
        (D("7.00"), D("0.70"), D("10.00"), "S"), (D("19.00"), D("3.80"), D("20.00"), "S")]
    berechnen(r)
    assert r.rechenweg == "block" and r.status == "ok", r.hinweise


def test_xml_steuerblock_falsch_prueft(konfig, tmp_path):
    r = _xml_zwei_saetze(konfig, tmp_path, lambda x: x.replace("<ram:CalculatedAmount>3.80<", "<ram:CalculatedAmount>3.81<"))
    berechnen(r)
    assert r.status == "pruefen", r.hinweise
