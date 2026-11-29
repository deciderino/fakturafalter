# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc4 (Skizze Fall E, Q4, Q13): Fälligkeitsdatum (BT-9) und Rundungsbetrag (BT-114) aus der CSV. Fiktive Daten."""
from datetime import date
from decimal import Decimal as D

import pytest

from fakturafalter import cii
from fakturafalter.konfig import lade_konfig

from .conftest import BEISPIELE
from .test_rc3_csv_still import _assistent, _lesen, _schreiben, _texte

pytestmark = pytest.mark.filterwarnings("ignore")

KOPF = ["Rechnungsnummer", "Rechnungsdatum", "Kundenname", "Straße", "PLZ", "Ort", "Bezeichnung", "Menge", "Einheit",
        "Einzelpreis", "Steuersatz"]
ZEILE = ["RE-2026-9600", "02.11.2026", "Beispiel Handel GmbH", "Weg 1", "12345", "Musterstadt", "Ware", "1", "Stück",
         "100,00", "19 %"]


def _lauf(tmp_path, extra: dict, name="x.csv"):
    konfig = lade_konfig(BEISPIELE / "konfiguration.yaml")
    pfad = _schreiben(tmp_path, ";".join(KOPF + list(extra)) + "\n" + ";".join(ZEILE + list(extra.values())) + "\n", name)
    _fmt, z, prof = _assistent(pfad)
    (r,) = _lesen(pfad, prof, konfig)
    return r, z


# ---------------------------------------------------------------- BT-9
def test_datum_allein_leitet_die_tage_ab(tmp_path):
    r, z = _lauf(tmp_path, {"Fälligkeitsdatum": "18.12.2026"})
    assert z["BT-9"] == "Fälligkeitsdatum"
    assert r.zahlung.faellig == date(2026, 12, 18) and r.zahlung.ziel_tage == 46
    assert "18.12.2026" in r.zahlung.bedingungen and r.status == "ok"


def test_datum_und_passende_tage_sind_in_ordnung(tmp_path):
    r, _z = _lauf(tmp_path, {"Fälligkeitsdatum": "16.11.2026", "Zahlungsziel": "14"})
    assert r.zahlung.faellig == date(2026, 11, 16) and r.status == "ok", _texte(r)


def test_datum_und_widerspruechliche_tage_gehen_nach_zu_pruefen(tmp_path):
    """Q13: nie raten, welcher Wert gilt."""
    r, _z = _lauf(tmp_path, {"Fälligkeitsdatum": "18.12.2026", "Zahlungsziel": "14"})
    assert r.status == "pruefen"
    assert any("passen nicht zusammen" in t for t in _texte(r, "pruefen"))
    assert r.zahlung.faellig == date(2026, 12, 18)  # das gelieferte Datum bleibt der Zielwert (Q1)


def test_datum_vor_dem_rechnungsdatum_geht_nach_zu_pruefen(tmp_path):
    r, _z = _lauf(tmp_path, {"Fälligkeitsdatum": "01.11.2026"})
    assert r.status == "pruefen" and any("vor dem Rechnungsdatum" in t for t in _texte(r, "pruefen"))


def test_unlesbares_datum_ist_ein_fehler_wie_bei_jedem_datumsfeld(tmp_path):
    r, _z = _lauf(tmp_path, {"Fälligkeitsdatum": "bald"})
    assert r.status == "fehler" and any("BT-9: kein Datum" in t for t in _texte(r, "fehler"))


def test_zahlungstext_bt20_aus_der_quelle_bleibt(tmp_path):
    r, _z = _lauf(tmp_path, {"Fälligkeitsdatum": "18.12.2026", "BT-20": "Zahlbar nach Vereinbarung"})
    assert r.zahlung.bedingungen == "Zahlbar nach Vereinbarung" and r.zahlung.faellig == date(2026, 12, 18)


def test_ohne_spalte_gilt_weiter_das_profil(tmp_path):
    r, z = _lauf(tmp_path, {})
    assert "BT-9" not in z and r.zahlung.faellig is not None and r.status == "ok"


# ---------------------------------------------------------------- BT-114
def test_gelieferter_rundungsbetrag_geht_in_den_zahlbetrag(tmp_path):
    r, z = _lauf(tmp_path, {"Rundungsbetrag": "-0,02"})
    assert z["BT-114"] == "Rundungsbetrag"
    assert r.rundung == D("-0.02") and r.summen.rundung == D("-0.02")
    assert r.summen.zahlbar == r.summen.brutto - D("0.02") and r.status == "ok"
    assert "<ram:RoundingAmount>-0.02</ram:RoundingAmount>" in cii.erzeugen(r).decode()


def test_ohne_rundungsspalte_wird_nie_gerundet(tmp_path):
    r, _z = _lauf(tmp_path, {})
    assert r.rundung is None and r.summen.rundung == D("0.00")
    assert "RoundingAmount" not in cii.erzeugen(r).decode()


def test_rundungsbetrag_mit_zahlbetrag_aus_der_quelle_muss_stimmen(tmp_path):
    """BT-115 = Brutto − Anzahlung + Rundung; passt der gelieferte Zahlbetrag nicht, steht es unter „Zu prüfen“ (Q4)."""
    r, _z = _lauf(tmp_path, {"Rundungsbetrag": "-0,02", "Zahlbetrag": "119,00"})
    assert r.status == "pruefen" and r.summen.rundung == D("-0.02")
    r2, _z = _lauf(tmp_path, {"Rundungsbetrag": "-0,02", "Zahlbetrag": "118,98"}, "y.csv")
    assert r2.status == "ok" and r2.summen.zahlbar == D("118.98"), _texte(r2)
