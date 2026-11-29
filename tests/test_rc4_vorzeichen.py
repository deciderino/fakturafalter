# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc4, Fall D (Q11, Q14): negative Anzahlung -> Zu prüfen; negativer Rabatt/Zuschlag bleibt, aber mit Info."""

from datetime import date
from decimal import Decimal as D

import pytest

from fakturafalter import aufbau, rechnen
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


def _texte(r, stufe):
    return [h.text for h in r.hinweise if h.stufe == stufe]


def test_negative_anzahlung_geht_nach_zu_pruefen(konfig):
    r = _bauen(konfig, {"BT-113": D("-5.00")})
    assert r.status == "pruefen"
    assert any("Anzahlung −5,00: Vorzeichen unklar" in t for t in _texte(r, "pruefen"))


def test_positive_anzahlung_und_null_bleiben_ok(konfig):
    r = _bauen(konfig, {"BT-113": D("5.00")})
    assert r.status == "ok" and r.summen.zahlbar == D("6.90")
    r = _bauen(konfig, {"BT-113": D("0")})
    assert r.status == "ok" and r.summen.zahlbar == D("11.90")


def test_negativer_rabatt_wird_als_rabatt_gelesen_mit_info(konfig):
    r = _bauen(konfig, {"BT-110": D("1.71")}, {"BT-136": D("-1.00")})
    assert r.status == "ok" and r.summen.netto == D("9.00")
    assert any("Rabatt −1,00" in t and "als Rabatt von 1,00 gelesen" in t for t in _texte(r, "info")), _texte(r, "info")


def test_positiver_rabatt_ohne_info(konfig):
    r = _bauen(konfig, {"BT-110": D("1.71")}, {"BT-136": D("1.00")})
    assert not [t for t in _texte(r, "info") if "als Rabatt" in t]


def test_negativer_belegrabatt_mit_info(konfig):
    r = _bauen(konfig, {"BT-110": D("1.81"), "BT-92": D("-0.50")})
    assert r.summen.netto == D("9.50") and r.status == "ok", _texte(r, "pruefen")
    assert any("Rabatt −0,50" in t for t in _texte(r, "info"))


def test_negativer_zuschlag_mit_info(konfig):
    r = _bauen(konfig, {"BT-110": D("2.09")}, {"BT-141": D("-1.00")})
    assert r.summen.netto == D("11.00") and r.status == "ok", _texte(r, "pruefen")
    assert any("Zuschlag −1,00" in t and "als Zuschlag von 1,00 gelesen" in t for t in _texte(r, "info"))


@pytest.mark.parametrize("art", ["380", "384"])
def test_kontrollwerte_negativ_nicht_auf_nicht_gutschrift_umgebogen(konfig, art):
    # abs() auf Kontrollwerte gilt nur für Gutschriften (381): hier bleibt −11,90 ≠ 11,90 -> Zu prüfen
    r = _bauen(konfig, {"BT-3": art, "BT-112": D("-11.90")})
    assert r.status == "pruefen"
