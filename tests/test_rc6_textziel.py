# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc6: Das Textziel „Bezeichnung (BT-153)“ wirkt auch im normalen Aufbau (eine Zeile je Position). Bis rc5 landete
der Text trotzdem in der Beschreibung (BT-154). Fiktive Daten (tests/daten_rc6), offline."""

from __future__ import annotations

from pathlib import Path

import pytest
from lxml import etree

from fakturafalter import adapter_csv, cii, rechnen
from fakturafalter import csv_einrichtung as ce

DATEN = Path(__file__).resolve().parent / "daten_rc6"
CSV = DATEN / "a_normal_textzeile.csv"
NS = {"ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"}


def _profil(datei: Path, **tz) -> dict:
    fmt = ce.format_erkennen(datei)
    z = ce.spalten_vorschlagen(fmt.kopf, fmt.zeilen)
    textzeile = {
        "ziel": "BT-154",
        "verwaist": "BT-22",
        "zwischen": "vorher",
        "trenner": "\n",
        "platzhalter": "#LEER",
    }
    textzeile.update(tz)
    return ce.profil_bauen(
        "rc6-textziel",
        datei,
        fmt,
        z,
        ce.steuer_vorschlag(ce.spalte(fmt, z["steuer"])),
        ce.einheiten_vorschlag(ce.spalte(fmt, z["BT-130"])),
        textzeile,
    )


def _lesen(datei: Path, profil: dict, konfig):
    (r,) = adapter_csv.lesen(datei, profil, konfig)
    rechnen.berechnen(r)
    return r


def test_ziel_beschreibung_wie_bisher(konfig):
    r = _lesen(CSV, _profil(CSV), konfig)
    p = r.positionen[0]
    assert p.bezeichnung == "Schutzblech hinten"
    assert p.kommentar_unten == ["Farbe schwarz, Lieferung KW 48"]
    assert r.status == "ok", [str(h) for h in r.hinweise]
    assert b"<ram:Description>Farbe schwarz, Lieferung KW 48</ram:Description>" in cii.erzeugen(r)


def test_ziel_bezeichnung_wirkt(konfig):
    r = _lesen(CSV, _profil(CSV, ziel="BT-153"), konfig)
    p, p2 = r.positionen
    assert p.bezeichnung == "Schutzblech hinten\nFarbe schwarz, Lieferung KW 48"
    assert not p.kommentar_unten and not p.beschreibung
    assert p2.bezeichnung == "Montage vor Ort"
    assert r.status == "ok", [str(h) for h in r.hinweise]
    baum = etree.fromstring(cii.erzeugen(r))
    prod = baum.findall(".//ram:IncludedSupplyChainTradeLineItem/ram:SpecifiedTradeProduct", NS)
    assert [x.findtext("ram:Name", namespaces=NS) for x in prod] == [
        "Schutzblech hinten\nFarbe schwarz, Lieferung KW 48",
        "Montage vor Ort",
    ]
    assert [x.findtext("ram:Description", namespaces=NS) for x in prod] == [None, None]


@pytest.mark.parametrize("ziel", ["BT-154", "BT-153"])
def test_leerzeile_und_text_nach_letzter_position(konfig, tmp_path, ziel):
    """Gewollte Leerzeile (#LEER) und Text nach der letzten Position folgen demselben Ziel."""
    t = CSV.read_text(encoding="utf-8").rstrip("\n").split("\n")
    kopf = ";".join(t[2].split(";")[:7])
    t.insert(3, kopf + ";#LEER;;;;")
    t.append(kopf + ";Montage am 13.11.2026;;;;")
    datei = tmp_path / "a_leer.csv"
    datei.write_text("\n".join(t) + "\n", encoding="utf-8")
    r = _lesen(datei, _profil(datei, ziel=ziel), konfig)
    p, p2 = r.positionen
    assert r.status == "ok", [str(h) for h in r.hinweise]
    if ziel == "BT-153":
        # wie im Block-Modus (csv_bloecke.text_an_roh): Leerzeile = Absatz in der Bezeichnung
        assert p.bezeichnung == "Schutzblech hinten\nFarbe schwarz, Lieferung KW 48\n\n"
        assert p2.bezeichnung == "Montage vor Ort\nMontage am 13.11.2026"
        assert not p.kommentar_unten and not p2.kommentar_unten
        # die Leerzeile ergibt kein leeres <ram:Description> (PEPPOL-EN16931-R008)
        baum = etree.fromstring(cii.erzeugen(r))
        prod = baum.findall(".//ram:IncludedSupplyChainTradeLineItem/ram:SpecifiedTradeProduct", NS)
        assert [x.find("ram:Description", NS) for x in prod] == [None, None]
    else:
        assert p.bezeichnung == "Schutzblech hinten"
        assert p.kommentar_unten == ["Farbe schwarz, Lieferung KW 48", ""]
        assert p2.kommentar_unten == ["Montage am 13.11.2026"]
