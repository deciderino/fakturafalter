# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S2 (Paket A): stille CSV-Fehler. Je Punkt erst der rote Fall (vor dem Fix belegt), dann das richtige
Verhalten. Echter Weg: format_erkennen -> spalten_vorschlagen -> profil_bauen -> adapter_csv.lesen. Alle Daten
fiktiv."""

from decimal import Decimal as D
from pathlib import Path

import pytest

from fakturafalter import adapter_csv, rechnen
from fakturafalter import csv_einrichtung as ce

KOPF = "Rechnungsnummer;Rechnungsdatum;Leistungsdatum;Kundenname;Straße;PLZ;Ort;Bezeichnung;Menge;Einheit;Einzelpreis;Steuersatz;Summe USt"
ZEILE = "RE-2026-8001;02.10.2026;01.10.2026;Beispiel Handel GmbH;Beispielweg 5;12345;Musterstadt;Schraube M6;10;Stück;1,50;19 %;2,85"


def _schreiben(tmp_path: Path, text: str, name: str = "a.csv", kodierung: str = "utf-8") -> Path:
    p = tmp_path / name
    p.write_bytes(text.encode(kodierung))
    return p


def _assistent(pfad: Path, **kw):
    """Wie der Assistent: Format erkennen, Spalten vorschlagen, Profil bauen."""
    fmt = ce.format_erkennen(pfad, **kw)
    z = ce.spalten_vorschlagen(fmt.kopf, fmt.zeilen)
    st = ce.steuer_vorschlag(ce.spalte(fmt, z["steuer"])) if z.get("steuer") else {}
    eh = ce.einheiten_vorschlag(ce.spalte(fmt, z["BT-130"])) if z.get("BT-130") else {}
    return fmt, z, ce.profil_bauen("t", pfad, fmt, z, st, eh)


def _lesen(pfad: Path, profil: dict, konfig):
    rs = adapter_csv.lesen(pfad, profil, konfig)
    for r in rs:
        rechnen.berechnen(r)
    return rs


def _texte(r, stufe=None):
    return [h.text for h in r.hinweise if stufe is None or h.stufe == stufe]


# ------------------------------------------------------------------ A1 Bruttopreis als Netto
@pytest.mark.parametrize("name", ["Preis brutto", "Einzelpreis brutto", "Einzelpreis (brutto)", "Preis inkl. MwSt",
                                  "Einzelpreis inkl. USt", "Price incl. VAT", "Positionsbetrag brutto"])
def test_a1_brutto_spalte_nie_als_nettofeld_vorgeschlagen(name):
    # vor rc3: „Preis brutto“ -> BT-146 (Einzelpreis netto), still falsche Beträge
    z = ce.spalten_vorschlagen(["Rechnungsnummer", "Bezeichnung", name])
    assert not {f for f in ce.NETTOFELDER if z.get(f) == name}, z


def test_a1_nettospalte_gewinnt_neben_bruttospalte():
    z = ce.spalten_vorschlagen(["Rechnungsnummer", "Preis brutto", "Preis netto"])
    assert z["BT-146"] == "Preis netto"


def test_a1_bt_nummer_im_kopf_bleibt_wille_des_nutzers():
    assert ce.spalten_vorschlagen(["Einzelpreis brutto (BT-146)"])["BT-146"] == "Einzelpreis brutto (BT-146)"


def test_a1_warnung_bei_bruttospalte_auf_nettofeld():
    assert ce.brutto_spalten({"BT-146": "Preis inkl. MwSt"}) == ["Preis inkl. MwSt"]
    assert ce.brutto_spalten({"gesamtpreis_position": "Betrag brutto"}) == ["Betrag brutto"]
    assert ce.brutto_spalten({"BT-146": "Einzelpreis", "BT-148": "Bruttopreis"}) == []  # Listenpreis neben Netto
    assert ce.brutto_spalten({"BT-148": "Bruttopreis"}) == ["Bruttopreis"]  # einziger Preis
    assert ce.brutto_spalten({"BT-146": "Einzelpreis", "BT-112": "Summe brutto"}) == []
    assert "Umsatzsteuer" in ce.BRUTTO_WARNUNG.format(spalte="Preis brutto")


def test_a1_ust_aus_der_quelle_faengt_bruttopreis_ab(tmp_path, konfig):
    """Wird eine Bruttospalte trotzdem als Netto zugeordnet, passt die Umsatzsteuer der Quelle nicht: Prüfen."""
    text = KOPF.replace("Einzelpreis", "Preis brutto") + "\n" + ZEILE.replace(";1,50;", ";1,79;") + "\n"
    pfad = _schreiben(tmp_path, text.replace(";2,85", ";2,85"))
    fmt, z, _p = _assistent(pfad)
    assert "BT-146" not in z
    z["BT-146"] = "Preis brutto"
    p = ce.profil_bauen("t", pfad, fmt, z, ce.steuer_vorschlag(ce.spalte(fmt, z["steuer"])), {"Stück": "H87"})
    (r,) = _lesen(pfad, p, konfig)
    assert r.status == "pruefen", r.hinweise
