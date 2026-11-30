# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc4 Feldkatalog (Feldabdeckung L01–L10): je Katalogfeld eine Spalte „BT-nn“ im CSV -> Assistent -> Lesen -> Rechnen ->
CII-XML -> KoSIT (ein Aufruf für alle). Alle Daten fiktiv."""
import re
from pathlib import Path

import pytest

from fakturafalter import cii, validierung
from fakturafalter import csv_einrichtung as ce
from fakturafalter import feldkatalog as fk
from fakturafalter.konfig import lade_konfig

from .conftest import BEISPIELE
from .test_rc3_csv_still import _assistent, _lesen, _schreiben

pytestmark = pytest.mark.filterwarnings("ignore")

BASIS_KOPF = ["Rechnungsnummer", "Rechnungsdatum", "Kundenname", "Straße", "PLZ", "Ort", "Bezeichnung", "Menge",
              "Einheit", "Einzelpreis", "Steuersatz"]
BASIS_ZEILE = ["RE-2026-9500", "02.11.2026", "Beispiel Handel GmbH", "Weg 1", "12345", "Musterstadt", "Ware", "1",
               "Stück", "100,00", "19 %"]

# BT -> (zusätzliche Spalten {BT: Wert} inkl. Begleitfelder, erwarteter Ausschnitt im XML als regulärer Ausdruck)
R = {
    "BT-9": ({"BT-9": "18.12.2026"}, r'<ram:DueDateDateTime>\s*<udt:DateTimeString format="102">20261218<'),
    "BT-20": ({"BT-20": "Zahlbar nach Vereinbarung"}, r"<ram:Description>Zahlbar nach Vereinbarung</ram:Description>"),
    "BT-114": ({"BT-114": "-0,02"}, r"<ram:RoundingAmount>-0\.02</ram:RoundingAmount>"),
    "BT-21": ({"BT-22": "Notiz-Sentinel", "BT-21": "AAI"},
              r"<ram:Content>Notiz-Sentinel</ram:Content>\s*<ram:SubjectCode>AAI</ram:SubjectCode>"),
    "BT-18-1": ({"BT-18": "OBJ-7", "BT-18-1": "AWV"}, r"<ram:ReferenceTypeCode>AWV</ram:ReferenceTypeCode>"),
    "BT-45": ({"BT-45": "Muster-Markt"}, r"<ram:TradingBusinessName>Muster-Markt</ram:TradingBusinessName>"),
    "BT-49-1": ({"BT-49": "einkauf@beispiel.example", "BT-49-1": "0204"},
                r'<ram:URIID schemeID="0204">einkauf@beispiel.example</ram:URIID>'),
    "BT-163": ({"BT-163": "Gebäude B"}, r"<ram:LineThree>Gebäude B</ram:LineThree>"),
    "BT-54": ({"BT-54": "Bayern"}, r"<ram:CountrySubDivisionName>Bayern</ram:CountrySubDivisionName>"),
    "BT-56": ({"BT-56": "Erika Muster"}, r"<ram:PersonName>Erika Muster</ram:PersonName>"),
    "BT-57": ({"BT-57": "+49 30 1234567"}, r"<ram:CompleteNumber>\+49 30 1234567</ram:CompleteNumber>"),
    "BT-58": ({"BT-58": "erika@beispiel.example"}, r"<ram:URIID>erika@beispiel\.example</ram:URIID>"),
    "BT-60": ({"BT-59": "Factoring AG", "BT-60": "PAYEE-1"},
              r"<ram:PayeeTradeParty>\s*<ram:ID>PAYEE-1</ram:ID>\s*<ram:Name>Factoring AG</ram:Name>"),
    "BT-61": ({"BT-59": "Factoring AG", "BT-61": "HRB 999"},
              r"<ram:SpecifiedLegalOrganization>\s*<ram:ID>HRB 999</ram:ID>"),
    "BT-71": ({"BT-71": "4012345000009"}, r"<ram:ShipToTradeParty>\s*<ram:ID>4012345000009</ram:ID>"),
    "BT-76": ({"BT-76": "Halle 3"}, r"<ram:LineTwo>Halle 3</ram:LineTwo>"),
    "BT-165": ({"BT-165": "Rampe 2"}, r"<ram:LineThree>Rampe 2</ram:LineThree>"),
    "BT-79": ({"BT-79": "Hessen"}, r"<ram:CountrySubDivisionName>Hessen</ram:CountrySubDivisionName>"),
    "BT-82": ({"BT-82": "Überweisung"}, r"<ram:Information>Überweisung</ram:Information>"),
    "BT-98": ({"BT-92": "1,00", "BT-98": "71"},
              r"<ram:ActualAmount>1\.00</ram:ActualAmount>\s*<ram:ReasonCode>71</ram:ReasonCode>"),
    "BT-105": ({"BT-99": "2,00", "BT-105": "FC"},
               r"<ram:ActualAmount>2\.00</ram:ActualAmount>\s*<ram:ReasonCode>FC</ram:ReasonCode>"),
    "BT-122": ({"BT-124": "https://beispiel.example/a.pdf", "BT-122": "LS-4711"},
               r"<ram:IssuerAssignedID>LS-4711</ram:IssuerAssignedID>\s*<ram:URIID>https://beispiel.example/a.pdf"),
    "BT-123": ({"BT-124": "https://beispiel.example/a.pdf", "BT-123": "Lieferschein"},
               r"<ram:Name>Lieferschein</ram:Name>"),
    "BT-140": ({"BT-136": "1,00", "BT-140": "64"},
               r"<ram:ActualAmount>1\.00</ram:ActualAmount>\s*<ram:ReasonCode>64</ram:ReasonCode>"),
    "BT-145": ({"BT-141": "2,00", "BT-145": "FC"},
               r"<ram:ActualAmount>2\.00</ram:ActualAmount>\s*<ram:ReasonCode>FC</ram:ReasonCode>"),
    "BT-157-1": ({"BT-157": "4012345678901", "BT-157-1": "0088"}, r'<ram:GlobalID schemeID="0088">4012345678901<'),
    "BT-158-1": ({"BT-158": "KL-1", "BT-158-1": "HS"}, r'<ram:ClassCode listID="HS">KL-1<'),
    "BT-158-2": ({"BT-158": "KL-1", "BT-158-2": "2026"}, r'<ram:ClassCode listID="ZZZ" listVersionID="2026">KL-1<'),
}
CSV_FELDER = [k.bt for k in fk.KATALOG if k.csv]


@pytest.fixture(scope="module")
def lauf(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("katalog")
    konfig = lade_konfig(BEISPIELE / "konfiguration.yaml")
    ergebnis, xmls = {}, []
    for bt, (extra, _rx) in R.items():
        kopf = BASIS_KOPF + list(extra)
        zeile = list(BASIS_ZEILE) + list(extra.values())
        pfad = _schreiben(tmp, ";".join(kopf) + "\n" + ";".join(zeile) + "\n", f"{bt}.csv")
        fmt, z, prof = _assistent(pfad)
        (r,) = _lesen(pfad, prof, konfig)
        xml = cii.erzeugen(r).decode("utf-8")
        x = tmp / f"{bt}.xml"
        x.write_text(xml, encoding="utf-8")
        xmls.append(x)
        ergebnis[bt] = (z, r, xml, x)
    kosit = validierung.kosit(xmls) if all(validierung.verfuegbar().values()) else None
    return ergebnis, kosit


def test_tabelle_deckt_den_katalog(lauf):
    assert set(R) == set(CSV_FELDER)


@pytest.mark.parametrize("bt", list(R))
def test_feld_spalte_wird_zugeordnet_gelesen_und_landet_im_xml(lauf, bt):
    ergebnis, _k = lauf
    z, r, xml, _x = ergebnis[bt]
    for sp in R[bt][0]:  # Begleitspalten und das Feld selbst: alle erkannt (Überschrift „BT-nn“)
        assert z.get(sp) == sp, (sp, z)
    assert re.search(R[bt][1], xml), (bt, "Ausschnitt fehlt im XML")
    assert not [h.text for h in r.hinweise if h.stufe in ("pruefen", "fehler")], [h.text for h in r.hinweise]
    assert r.status == "ok"


@pytest.mark.validierung
@pytest.mark.skipif(not all(validierung.verfuegbar().values()), reason="KoSIT nicht vorhanden")
@pytest.mark.parametrize("bt", list(R))
def test_feld_xml_ist_kosit_gueltig(lauf, bt):
    ergebnis, kosit = lauf
    x = ergebnis[bt][3]
    e = next(p for p in kosit if Path(p.datei).stem == x.stem)
    assert e.gueltig and not e.fehler, (bt, e.fehler[:4])


# ------------------------------------------------------------------ Katalog selbst
def test_katalog_ohne_doppelte_und_mit_texten():
    bts = [k.bt for k in fk.KATALOG]
    assert len(bts) == len(set(bts))
    for k in fk.KATALOG:
        assert k.name and k.en and k.tip and k.tip_en and k.std_de and k.std_en, k.bt
        assert k.ebene in ("kopf", "position") and k.typ in ("text", "datum", "zahl", "code")
        assert len(k.tip) <= 200 and len(k.tip_en) <= 200, k.bt


def test_katalog_felder_im_csv_assistenten():
    for k in fk.KATALOG:
        assert k.bt in ce.FELD and ce.FELD[k.bt][1] == k.name and not ce.FELD[k.bt][4]  # freiwillig
        assert ce.FELD_GRUPPE[k.bt] == fk.GRUPPE and ce.FELD_TOOLTIP[k.bt] == k.tip
        assert ce.STANDARD_NAME[k.bt] == (k.std_de, k.std_en)
        assert ce.standard_zeile(k.bt).startswith("Im Standard: " + k.bt)


def test_katalog_englische_texte():
    from fakturafalter.gui import texte

    for de, en in fk.uebersetzungen().items():
        assert texte.EN.get(de) == en
    texte.sprache_setzen("en")
    try:
        t = ce.tooltip("BT-9", "en", texte._(ce.FELD_TOOLTIP["BT-9"]))
        assert "Payment due date" in t and "Fixed date" in t
        assert texte._(fk.GRUPPE_TITEL) == "More fields"
    finally:
        texte.sprache_setzen("de")


def test_gruppe_weitere_felder_ist_eingeklappt_ohne_suche():
    ohne = ce.suche_felder("", wiederholend=True, weitere=False)
    mit = ce.suche_felder("", wiederholend=True)
    assert not set(fk_ids := [k.bt for k in fk.KATALOG]) & set(ohne), fk_ids
    assert set(fk_ids) <= set(mit)
    # ab rc6 (t278u): aufsteigend nach BT-Nummer wie die übrigen Gruppen
    assert ce.weitere_felder(True) == sorted((k.bt for k in fk.KATALOG if k.csv), key=ce.feld_sortierung)
    assert "BT-140" not in ce.weitere_felder(False)  # Positionsfelder nur im wiederholenden Block
    # eine Suche findet die Felder auch eingeklappt
    assert "BT-45" in ce.suche_felder("Handelsname", wiederholend=True, weitere=False)


@pytest.mark.parametrize("kopf, soll", [
    ("BT-49-1", "BT-49-1"), ("E-Adresse Schema (BT-49-1)", "BT-49-1"), ("BT-49", "BT-49"), ("BT-158-2", "BT-158-2"),
    ("bt 9", "BT-9"), ("Fälligkeit (BT-9)", "BT-9"), ("BT-9, BT-20", None), ("BT-49-1 und BT-158-1", None),
])
def test_bt_ueberschrift_mit_attribut(kopf, soll):
    assert ce.bt_feld(kopf) == soll


def test_nur_bt_nummer_oder_genauer_name_wird_vorgeschlagen():
    """Risiko Fehlzuordnung: Katalogfelder erscheinen nur bei „BT-nn“ oder genauem Namen (kein Wortanfang)."""
    z = ce.spalten_vorschlagen(["Rechnungsnummer", "Region", "Telefon", "Handelsname", "Version", "Schema", "Code"])
    assert not set(fk_b for fk_b in (k.bt for k in fk.KATALOG)) & set(z), z
    z = ce.spalten_vorschlagen(["Rechnungsnummer", "Fälligkeitsdatum", "Rundungsbetrag", "Zahlungsbedingungen"])
    assert (z["BT-9"], z["BT-114"], z["BT-20"]) == ("Fälligkeitsdatum", "Rundungsbetrag", "Zahlungsbedingungen")
    z = ce.spalten_vorschlagen(["Rechnungsnummer", "Fälligkeitsdatumx"])
    assert "BT-9" not in z  # kein Wortanfang für freiwillige Felder


# ---------------------------------------------------------------- Verkäuferzusätze nur im Profil (Skizze Q-F)
VERKAEUFER_BLOCK = {
    "handelsname": "Muster-Werkstatt", "kennung": "LIEF-4711", "rechtliche_angaben": "Muster GmbH, HRB 1",
    "elektronische_adresse_schema": "EM", "anschrift": {"region": "Bayern", "zeile3": "Gebäude C"},
}


def test_verkaeufer_zusaetze_aus_dem_profil_ins_xml_und_kosit(tmp_path):
    konfig = lade_konfig(BEISPIELE / "konfiguration.yaml")
    pfad = _schreiben(tmp_path, ";".join(BASIS_KOPF) + "\n" + ";".join(BASIS_ZEILE) + "\n", "vk.csv")
    _fmt, z, prof = _assistent(pfad)
    assert not (set(fk.VERKAEUFER_YAML) | {"BT-28", "BT-29", "BT-33", "BT-39", "BT-162"}) & set(z)  # nie als Spalte
    prof["verkaeufer"] = VERKAEUFER_BLOCK
    (r,) = _lesen(pfad, prof, konfig)
    xml = cii.erzeugen(r).decode()
    teil = xml[xml.index("<ram:SellerTradeParty>"):xml.index("</ram:SellerTradeParty>")]
    for erwartet in ("<ram:ID>LIEF-4711</ram:ID>", "<ram:Description>Muster GmbH, HRB 1</ram:Description>",
                     "<ram:TradingBusinessName>Muster-Werkstatt</ram:TradingBusinessName>",
                     "<ram:LineThree>Gebäude C</ram:LineThree>",
                     "<ram:CountrySubDivisionName>Bayern</ram:CountrySubDivisionName>", 'schemeID="EM"'):
        assert erwartet in teil, erwartet
    assert r.status == "ok"
    if all(validierung.verfuegbar().values()):
        x = tmp_path / "vk.xml"
        x.write_text(xml, encoding="utf-8")
        (erg,) = validierung.kosit([x])
        assert erg.gueltig, erg


def test_verkaeufer_zusaetze_ueberleben_das_neuschreiben_des_profils_durch_den_assistenten():
    from fakturafalter import anlernen

    neu = {"name": "Muster GmbH", "anschrift": {"strasse": "Musterstraße 1", "plz": "12345", "ort": "Musterstadt"}}
    out = anlernen._vk_mischen(VERKAEUFER_BLOCK, neu)
    assert out["handelsname"] == "Muster-Werkstatt" and out["kennung"] == "LIEF-4711"
    assert out["anschrift"]["region"] == "Bayern" and out["anschrift"]["zeile3"] == "Gebäude C"
    assert out["anschrift"]["strasse"] == "Musterstraße 1"
    assert anlernen._vk_mischen(None, neu)["anschrift"] == neu["anschrift"]
