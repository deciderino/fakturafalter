# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc4 Summenregel (Skizze §1, Q1–Q3, Q9): Entscheidungstabelle für Netto, USt, Brutto, Anzahlung und Zahlbetrag.
Die Quelle hat Vorrang, die App rechnet nur, was fehlt, und kennzeichnet das. Alle Daten fiktiv."""
import copy
from datetime import date
from decimal import Decimal as D

import pytest

from fakturafalter import adapter_csv, aufbau, rechnen
from fakturafalter.modell import Herkunft

from .test_rc3_csv_still import _schreiben, _texte
from .test_rc3_layouts import _KP_KOPF, _KP_PROFIL

H = Herkunft("test", 1.0)
DEF = {"mappings": {"steuer": {"unbekannt": "satz"}}}
KOPF = {"BT-1": "RE-1", "BT-2": date(2026, 11, 20), "BT-44": "Beispiel Handel GmbH", "BT-50": "Weg 1",
        "BT-53": "12345", "BT-52": "Musterstadt"}
ZEHN = [("0.99", "19")] * 10          # je Satz 1,88 · je Zeile gerundet 1,90


def _r(konfig, kopf=None, pos=ZEHN, csv=True, ust=None, d=DEF, **felder):
    k = {f: (v, H) for f, v in {**KOPF, **(kopf or {})}.items()}
    p = []
    for i, (preis, satz) in enumerate(pos):
        z = {"BT-153": "Ware", "BT-129": D("1"), "BT-146": D(preis), "steuer": satz}
        if ust and ust[i] is not None:
            z["ust_position"] = D(ust[i])
        p.append({f: (v, H) for f, v in z.items()})
    r = aufbau.rechnung_bauen(k, p, d, konfig, "t")
    r.steuer_berechnen = csv
    for f, v in felder.items():
        setattr(r, f, v)
    rechnen.berechnen(r)
    return r


def _pruefen(r):
    return [h.text for h in r.hinweise if h.stufe == "pruefen"]


def _warnung(r):
    return [h.text for h in r.hinweise if h.stufe == "warnung" and "berechnet" in h.text]


# ------------------------------------------------------------------ Q1: die gelieferte Steuer ist das Ziel
def test_geliefert_je_satz_exakt_ist_ok_ohne_berechnungswarnung(konfig):
    r = _r(konfig, {"BT-110": D("1.88")})
    assert r.status == "ok" and r.rechenweg == "A" and not r.steuer_berechnet and not _warnung(r)


def test_geliefert_je_zeile_gerundet_ist_ok_weg_b(konfig):
    r = _r(konfig, {"BT-110": D("1.90")})
    assert r.status == "ok" and r.rechenweg == "B" and r.summen.ust == D("1.90") and not r.steuer_berechnet


def test_geliefert_abweichend_zu_pruefen_nicht_als_rundung(konfig):
    r = _r(konfig, {"BT-110": D("1.89")})
    assert r.status == "pruefen" and any("1.89" in t for t in _pruefen(r))
    assert r.summen.rundung == D("0.00")  # Q4: nie als Rundungsbetrag (BT-114) gebucht


def test_brutto_oder_zahlbetrag_allein_liefert_die_steuer(konfig):
    for kopf in ({"BT-112": D("11.78")}, {"BT-115": D("11.78")}):
        r = _r(konfig, kopf)
        assert r.status == "ok" and r.summen.ust == D("1.88") and not r.steuer_berechnet


# ------------------------------------------------------------------ Q2/Q3: wann die App rechnet
def test_nichts_geliefert_csv_vollstaendig_berechnet_weg_a_mit_warnung(konfig):
    r = _r(konfig)
    assert r.status == "ok" and r.rechenweg == "A" and r.summen.ust == D("1.88") and r.steuer_berechnet
    (w,) = _warnung(r)
    assert "19 % von 9,90 = 1,88" in w


def test_nichts_geliefert_pdf_bleibt_streng(konfig):
    r = _r(konfig, csv=False)
    assert r.status == "pruefen" and not r.steuer_berechnet
    assert any("PDF" in t and "Steuerbetrag fehlt" in t for t in _pruefen(r))


def test_nichts_geliefert_csv_unvollstaendig_gelesen_zu_pruefen(konfig):
    r = _r(konfig, einlesung_luecken=["Zeile 7: übersprungen, enthält aber Zahlen"])
    assert r.status == "pruefen" and not r.steuer_berechnet
    assert any("nicht vollständig gelesen" in t and "Zeile 7" in t for t in _pruefen(r))


def test_nur_null_prozent_keine_berechnungswarnung(konfig):
    null = {"mappings": {"steuer": {"0": {"BT-151": "Z", "BT-152": 0}, "unbekannt": "pruefen"}}}
    r = _r(konfig, pos=[("20", "0")], d=null)
    assert not _warnung(r) and not r.steuer_berechnet


def test_zwei_saetze_je_satz_gerechnet(konfig):
    r = _r(konfig, pos=[("10", "19"), ("20", "7")])
    assert r.summen.ust == D("3.30") and r.summen.zahlbar == D("33.30") and r.status == "ok"
    (w,) = _warnung(r)
    assert "19 % von 10,00 = 1,90" in w and "7 % von 20,00 = 1,40" in w


# ------------------------------------------------------------------ Zeilen-USt teilweise + Weg A
def test_teilweise_zeilen_ust_ohne_summe_rest_wird_berechnet(konfig):
    r = _r(konfig, pos=[("10", "19"), ("10", "19")], ust=["1.90", None])
    assert r.status == "ok" and r.summen.ust == D("3.80") and r.steuer_berechnet
    assert any("der Rest wird je Steuersatz berechnet" in h.text for h in r.hinweise if h.stufe == "info")


def test_teilweise_zeilen_ust_falsch_zu_pruefen(konfig):
    r = _r(konfig, pos=[("10", "19"), ("10", "19")], ust=["1.91", None])
    assert r.status == "pruefen"


def test_teilweise_zeilen_ust_pdf_bleibt_streng(konfig):
    r = _r(konfig, pos=[("10", "19"), ("10", "19")], ust=["1.90", None], csv=False)
    assert r.status == "pruefen" and not r.steuer_berechnet


# ------------------------------------------------------------------ Q9: Anzahlung nie aus Differenz
def test_anzahlung_fehlt_ist_none_und_nicht_null(konfig):
    r = _r(konfig)
    assert r.vorausbezahlt is None and r.rundung is None
    assert r.summen.vorausbezahlt == D("0.00") and r.summen.zahlbar == r.summen.brutto
    r0 = _r(konfig, vorausbezahlt=D("0"))
    assert r0.vorausbezahlt == D("0") and r0.summen.zahlbar == r0.summen.brutto


def test_zahlbetrag_weicht_ab_anzahlung_wird_nicht_abgeleitet(konfig):
    r = _r(konfig, {"BT-110": D("1.88"), "BT-115": D("1.78")})
    assert r.status == "pruefen" and r.summen.vorausbezahlt == D("0.00")
    (t,) = [t for t in _pruefen(r) if "Kontrollwert" in t]
    assert "eine Anzahlung steht nicht in der Quelle" in t and "leitet sie nicht aus der Differenz ab" in t


def test_zahlbetrag_weicht_ab_anzahlung_in_quelle_genannt(konfig):
    r = _r(konfig, {"BT-110": D("1.88"), "BT-115": D("1.78")}, vorausbezahlt=D("5.00"))
    (t,) = [t for t in _pruefen(r) if "Kontrollwert" in t]
    assert "Anzahlung laut Quelle 5.00" in t


def test_zahlbetrag_mit_anzahlung_ok(konfig):
    r = _r(konfig, {"BT-115": D("6.78")}, vorausbezahlt=D("5.00"))
    assert r.status == "ok" and r.summen.ust == D("1.88") and r.summen.zahlbar == D("6.78")


# ------------------------------------------------------------------ Einlesung: übersprungene Zeilen mit Zahlen
_PROFIL = copy.deepcopy(_KP_PROFIL)
del _PROFIL["felder"]["kopf"]["BT-110"]
_PROFIL["aufbau"]["satzarten"] = {"X": "skip"}
_KOPFZ = "K;RE-2026-8101;02.10.2026;Beispiel Handel GmbH;Beispielweg 5;12345;Musterstadt;;;;;"


def _csv(tmp_path, konfig, *zeilen):
    pfad = _schreiben(tmp_path, "\n".join([_KP_KOPF, _KOPFZ, "P;;;;;;;;Schraube;10;1,50;19", *zeilen]) + "\n", "x.csv")
    (r,) = adapter_csv.lesen(pfad, copy.deepcopy(_PROFIL), konfig)
    rechnen.berechnen(r)
    return r


def test_csv_vollstaendig_gelesen_wird_berechnet(tmp_path, konfig):
    r = _csv(tmp_path, konfig, "X;;;;;;;;Kommentar;;;")
    assert r.steuer_berechnen and not r.einlesung_luecken
    assert r.status == "ok" and r.summen.ust == D("2.85") and r.steuer_berechnet


def test_csv_uebersprungene_zeile_mit_zahlen_keine_berechnung(tmp_path, konfig):
    r = _csv(tmp_path, konfig, "X;;;;;;;;Kommentar;5;1,50;19")
    assert len(r.einlesung_luecken) == 1 and "übersprungen" in r.einlesung_luecken[0]
    assert r.status == "pruefen" and not r.steuer_berechnet
    assert any("nicht vollständig gelesen" in t for t in _texte(r, "pruefen"))


def test_csv_zeile_ohne_menge_preis_betrag_zaehlt_nicht_als_luecke(tmp_path, konfig):
    r = _csv(tmp_path, konfig, "X;;;;;;;;Seite 1;;;")
    assert not r.einlesung_luecken and r.status == "ok"


@pytest.mark.parametrize("satz", ["Summe USt", "Zahlbetrag"])
def test_geliefert_kennzeichnung_fehlt(konfig, satz):
    kopf = {"BT-110": D("1.88")} if satz == "Summe USt" else {"BT-115": D("11.78")}
    assert not _warnung(_r(konfig, kopf))
