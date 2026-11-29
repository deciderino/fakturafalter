# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S1.5: Steuerblock je Satz im Block-Modus (optional). Eine Zeile je Steuersatz mit Satz, Netto und USt;
Fakturafalter übernimmt die USt je Satz und prüft exakt. Alle Werte fiktiv."""
from datetime import date
from decimal import Decimal as D

import pytest
import yaml

from fakturafalter import aufbau, rechnen
from fakturafalter import csv_einrichtung as ce
from fakturafalter.adapter_csv import lesen
from fakturafalter.modell import Herkunft

from .conftest import BEISPIELE

CSV = BEISPIELE / "beispiel-satzart-steuerblock.csv"
PROFIL = BEISPIELE / "profil-beispiel-satzart-steuerblock.yaml"
H = Herkunft("test", 1.0)


def _profil(**aendern):
    p = yaml.safe_load(PROFIL.read_text(encoding="utf-8"))
    p["_basis"] = BEISPIELE
    p.update(aendern)
    return p


def _lesen(konfig, tmp_path, text=None, profil=None):
    pfad = CSV
    if text is not None:
        pfad = tmp_path / CSV.name
        pfad.write_text(text, encoding="utf-8")
    (r,) = lesen(pfad, profil or _profil(), konfig)
    rechnen.berechnen(r)
    return r


def _pruefen(r):
    return [h.text for h in r.hinweise if h.stufe == "pruefen"]


TEXT = CSV.read_text(encoding="utf-8")
OHNE_SUMMEN = TEXT.split("\n#Summen")[0] + "\n"


def test_beispiel_steuerblock_zwei_saetze_ok(konfig, tmp_path):
    r = _lesen(konfig, tmp_path)
    assert r.status == "ok", _pruefen(r)
    assert r.rechenweg == "block"
    assert [(z.steuer.satz, z.basis, z.betrag) for z in r.summen.steuerzeilen] == [
        (D("19"), D("178.00"), D("33.82")), (D("7"), D("49.80"), D("3.49"))]
    assert r.summen.ust == D("37.31") and r.summen.brutto == D("265.11")


def test_steuerblock_allein_genuegt(konfig, tmp_path):
    r = _lesen(konfig, tmp_path, OHNE_SUMMEN)
    assert r.status == "ok", _pruefen(r)
    assert r.rechenweg == "block" and r.summen.ust == D("37.31")


def test_steuerblock_ust_falsch_prueft(konfig, tmp_path):
    r = _lesen(konfig, tmp_path, OHNE_SUMMEN.replace("T;7;49,80;3,49", "T;7;49,80;3,50"))
    assert r.status == "pruefen"
    assert any("USt 7 % laut Quelle 3.50" in t for t in _pruefen(r)), _pruefen(r)


def test_steuerblock_netto_falsch_prueft(konfig, tmp_path):
    r = _lesen(konfig, tmp_path, OHNE_SUMMEN.replace("T;19;178,00;33,82", "T;19;178,01;33,82"))
    assert r.status == "pruefen"
    assert any("Netto 19 % 178.01" in t for t in _pruefen(r)), _pruefen(r)


def test_steuerblock_saetze_vertauscht_prueft(konfig, tmp_path):
    text = OHNE_SUMMEN.replace("T;19;178,00;33,82", "T;19;178,00;3,49").replace("T;7;49,80;3,49", "T;7;49,80;33,82")
    r = _lesen(konfig, tmp_path, text)
    assert r.status == "pruefen"


def test_steuerblock_satz_fehlt_im_block(konfig, tmp_path):
    r = _lesen(konfig, tmp_path, OHNE_SUMMEN.replace("T;7;49,80;3,49\n", ""))
    assert r.status == "pruefen"
    assert any("nennt den Satz 7 % nicht" in t for t in _pruefen(r)), _pruefen(r)


def test_steuerblock_unbekannter_satz(konfig, tmp_path):
    r = _lesen(konfig, tmp_path, OHNE_SUMMEN.replace("T;7;49,80;3,49", "T;16;49,80;3,49"))
    assert r.status == "pruefen"
    assert any("passt zu keiner" in t for t in _pruefen(r)), _pruefen(r)


@pytest.mark.parametrize(("zeile", "fehlt"), [("T;7;49,80;", "USt-Betrag"), ("T;;49,80;3,49", "Steuersatz")])
def test_steuerblock_leere_werte(konfig, tmp_path, zeile, fehlt):
    r = _lesen(konfig, tmp_path, OHNE_SUMMEN.replace("T;7;49,80;3,49", zeile))
    assert r.status == "pruefen"
    assert any(f"{fehlt} fehlt" in t for t in _pruefen(r)), _pruefen(r)


def test_steuerblock_netto_freiwillig(konfig, tmp_path):
    r = _lesen(konfig, tmp_path, OHNE_SUMMEN.replace("T;19;178,00;33,82", "T;19;;33,82"))
    assert r.status == "ok", _pruefen(r)


def test_leere_steuerzeile_wird_uebersprungen(konfig, tmp_path):
    r = _lesen(konfig, tmp_path, OHNE_SUMMEN.replace("T;7;49,80;3,49", "T;7;49,80;3,49\nT;;;"))
    assert r.status == "ok", _pruefen(r)
    assert len(r.steuer_quelle) == 2


def test_profil_mit_steuerblock_datei_ohne_block_und_summen(konfig, tmp_path):
    text = OHNE_SUMMEN.split("\n#Steuer")[0] + "\n"
    r = _lesen(konfig, tmp_path, text)
    # rc4 (Summenregel): Steuerblock fehlt in der Datei und Summen fehlen → die vollständig gelesene CSV wird je
    # Steuersatz berechnet (rc3: „Zu prüfen“), als Warnung gekennzeichnet
    assert r.status == "ok", _pruefen(r)
    assert r.steuer_berechnet and any(h.stufe == "warnung" and "berechnet" in h.text for h in r.hinweise)


def test_ein_satz_nur_summe_ust_ohne_steuerblock_bleibt(konfig):
    """Bestand: Block-Profil mit einem Satz und nur „Summe USt“ (kein Steuerblock) läuft wie bisher."""
    p = yaml.safe_load((BEISPIELE / "profil-beispiel-satzart-bloecke-marker.yaml").read_text(encoding="utf-8"))
    p["_basis"] = BEISPIELE
    (r,) = lesen(BEISPIELE / "beispiel-satzart-bloecke-marker.csv", p, konfig)
    rechnen.berechnen(r)
    assert r.status == "ok", _pruefen(r)
    assert r.rechenweg == "A" and not r.steuer_quelle


def test_gutschrift_mit_negativem_steuerblock(konfig):
    kopf = {f: (v, H) for f, v in {"BT-1": "GS-1", "BT-2": date(2026, 11, 20), "BT-3": "381", "BT-44": "Kunde",
                                     "BT-50": "Weg 1", "BT-53": "12345", "BT-52": "Ort"}.items()}
    kopf["_steuerblock"] = ([{"satz": D("19"), "netto": D("-10.00"), "ust": D("-1.90"), "zeile": 9}], H)
    pos = [{"BT-153": ("Rückgabe", H), "BT-129": (D("1"), H), "BT-146": (D("-10"), H), "steuer": ("19", H)}]
    r = aufbau.rechnung_bauen(kopf, pos, {"mappings": {"steuer": {"unbekannt": "satz"}}}, konfig, "t")
    rechnen.berechnen(r)
    assert r.status == "ok", _pruefen(r)
    assert r.summen.ust == D("1.90") and r.rechenweg == "block"


# ------------------------------------------------------------------ Einrichtung
def test_steuerblockfelder_nur_in_nicht_wiederholenden_bloecken():
    assert ce.felder_in_gruppe("steuerblock", wiederholend=True) == []
    assert set(ce.felder_in_gruppe("steuerblock", wiederholend=False)) == {
        "steuerblock_satz", "steuerblock_netto", "steuerblock_ust"}
    assert "steuerblock_ust" not in ce.suche_felder("", wiederholend=True)
    assert "steuerblock_ust" in ce.suche_felder("Steuersatz", wiederholend=False)


def test_steuerblock_zaehlt_als_steuerquelle():
    # rc4: kein Pflichtfeld mehr; der Hinweis erscheint nur, wenn keine Quelle zugeordnet ist
    assert ce.steuer_hinweis({"steuerblock_ust": "USt"}) == ""
    assert ce.steuer_hinweis({"steuerblock_satz": "Satz"}) == ce.STEUER_BERECHNET_HINWEIS
    assert ce.fehlende_steuer({"steuerblock_satz": "Satz"}) == []
    assert "„USt-Betrag je Steuersatz“" in ce.STEUER_FEHLT


def test_steuerblock_tooltips_und_standard():
    for f, bt in (("steuerblock_satz", "BT-119"), ("steuerblock_netto", "BT-116"), ("steuerblock_ust", "BT-117")):
        assert ce.standard_bts(f) == (bt,) and bt in ce.standard_zeile(f)
        assert len(ce.FELD_TOOLTIP[f]) <= 120 and "BT-" not in ce.FELD_TOOLTIP[f]


def test_keine_automatische_zuordnung_im_zeilenmodus():
    """Spalten wie „Steuersatz“ oder „USt“ werden nicht still als Steuerblock vorgeschlagen."""
    z = ce.spalten_vorschlagen(["Rechnungsnummer", "Steuersatz", "Netto", "USt"])
    assert not {"steuerblock_satz", "steuerblock_netto", "steuerblock_ust"} & set(z)


@pytest.mark.validierung
def test_e2e_steuerblock_kosit_und_mustang(konfig):
    """Steuerblock je Satz bis zur fertigen ZUGFeRD-Datei: BG-23 trägt die Werte der Quelle, KoSIT/Mustang offline."""
    import shutil

    from lxml import etree
    import pikepdf

    from fakturafalter import pipeline, validierung

    if not all(validierung.verfuegbar().values()):
        pytest.skip("Mustang/KoSIT nicht vorhanden")
    konfig.csv_profile = [_profil()]
    ziel = shutil.copy(CSV, konfig.eingang / CSV.name)
    lauf = pipeline.verarbeiten([ziel], konfig)
    assert not lauf.datei_fehler, lauf.datei_fehler
    assert [e.status for e in lauf.ergebnisse] == ["ok"], [e.hinweise for e in lauf.ergebnisse]
    pdf = next(konfig.ausgang.glob("*_zugferd.pdf"))
    with pikepdf.open(pdf) as d:
        x = etree.fromstring(d.attachments["factur-x.xml"].get_file().read_bytes())
    ns = {"ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"}
    zeilen = [(t.findtext("ram:RateApplicablePercent", namespaces=ns), t.findtext("ram:BasisAmount", namespaces=ns),
               t.findtext("ram:CalculatedAmount", namespaces=ns))
              for t in x.xpath("//ram:ApplicableHeaderTradeSettlement/ram:ApplicableTradeTax", namespaces=ns)]
    assert sorted(zeilen) == sorted([("19.00", "178.00", "33.82"), ("7.00", "49.80", "3.49")]), zeilen
    erg = validierung.pruefen([pdf])
    assert erg and all(e.gueltig and not e.fehler for e in erg), [e.zeile() for e in erg]
