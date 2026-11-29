# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc4 (L08, Q-B): weitere Positionsspalten im PDF – Rabatt/Zuschlag (BT-136/138/141/143, Gründe BT-139/144),
Bestellposition (BT-132), Käufer-Artikelnummer (BT-156), Artikelkennung/GTIN (BT-157), Herkunftsland (BT-159).
Fiktive Belege (tests/pdfbau_rc4.py)."""
import re
from decimal import Decimal as D

import pytest
import yaml

from fakturafalter import adapter_pdf, anlernen, cii, konfig, pdferkennung, rechnen, validierung

from .pdfbau_rc4 import IND, POS, rechnung_pdf


@pytest.fixture
def k(tmp_path):
    roh = yaml.safe_load((IND / "konfiguration-nur-pdf.yaml").read_text(encoding="utf-8"))
    roh["arbeitsordner"] = str(tmp_path / "lauf")
    pfad = tmp_path / "konfiguration.yaml"
    pfad.write_text(yaml.safe_dump(roh, allow_unicode=True), encoding="utf-8")
    k = konfig.lade_konfig(pfad)
    k.ordner_anlegen()
    k.pfad_datei = pfad
    return k


def _sitzung(k, spalten="rabatt", nr="NB-26-7001", **kw):
    pdf, summen = rechnung_pdf(k.eingang, nr, spalten=spalten, **kw)
    s = anlernen.Sitzung(pdf, k)
    for f in s.fehlende():
        s.bestaetigen(f)
    return s, summen


# ---------------------------------------------------------------- Rabatt / Zuschlag
def test_kopfzeilen_ordnen_die_neuen_spalten_zu():
    f = anlernen._spalte_fuer
    assert [f(t) for t in ("Rabatt %", "Rabatt €", "Zuschlag", "Zuschlag %", "Rabattgrund", "Nachlass")] == [
        "BT-138", "BT-136", "BT-141", "BT-143", "BT-139", "BT-136"]
    assert [f(t) for t in ("Best.-Pos.", "Bestellpos.", "Ihre Art.-Nr.", "GTIN", "EAN", "Herkunft", "Ursprungsland")] == [
        "BT-132", "BT-132", "BT-156", "BT-157", "BT-157", "BT-159", "BT-159"]
    assert [f(t) for t in ("Art.-Nr.", "Pos", "Betrag", "Menge")] == ["BT-155", "BT-126", "gesamt", "BT-129"]  # wie bisher


def test_rabatt_und_zuschlag_aus_dem_druck_stimmen_mit_der_rechnung(k):
    s, summen = _sitzung(k)
    assert {"BT-138", "BT-136", "BT-141"} <= set(s.tabelle.spalten)
    r = s.rechnung()
    assert r.status == "ok", [str(h) for h in r.hinweise]
    p1, p2, p3 = r.positionen
    assert [(z.prozent, z.zuschlag) for z in p1.zu_abschlaege] == [(D("10.00"), False)]
    assert [(z.betrag, z.zuschlag) for z in p2.zu_abschlaege] == [(D("2.00"), False)]
    assert [(z.betrag, z.zuschlag) for z in p3.zu_abschlaege] == [(D("3.00"), True)]
    assert (p1.netto, p2.netto, p3.netto) == (D("45.00"), D("18.00"), D("15.00"))
    assert r.summen.netto == summen["netto"] and r.summen.brutto == summen["brutto"]
    x = cii.erzeugen(r).decode()
    assert x.count("<ram:SpecifiedTradeAllowanceCharge>") >= 3 and "<ram:CalculationPercent>10.00<" in x


@pytest.mark.validierung
@pytest.mark.skipif(not all(validierung.verfuegbar().values()), reason="KoSIT nicht vorhanden")
def test_rabatt_und_refs_xml_ist_kosit_gueltig(k, tmp_path):
    xmls = []
    for art, nr in (("rabatt", "NB-26-7011"), ("refs", "NB-26-7012")):
        s, _ = _sitzung(k, art, nr)
        r = s.rechnung()
        assert r.status == "ok", [str(h) for h in r.hinweise]
        x = tmp_path / f"{nr}.xml"
        x.write_bytes(cii.erzeugen(r))
        xmls.append(x)
    for erg in validierung.kosit(xmls):
        assert erg.gueltig, erg


def test_ohne_gelernte_rabattspalte_bleibt_das_sicherheitsnetz(k):
    """Rabatt im Druck, aber die Vorlage kennt die Spalte nicht: Menge × Preis ≠ Betrag -> Zu prüfen, nie still falsch."""
    s, _ = _sitzung(k)
    pv = s.pv()
    for sp in ("BT-138", "BT-136", "BT-141"):
        pv["spalten"].pop(sp)
    pos = pdferkennung.positionen_auslesen(pv, s.zeilen)
    assert all(p.rabatt_prozent is None and p.rabatt_betrag is None for p in pos)
    # Zeilen mit Rabattzahlen werden entweder abgelehnt oder gelesen, ohne dass Menge × Preis = Betrag aufgeht:
    # in beiden Fällen kann die Rechnung nicht still „ok“ werden (Positionszahl bzw. Summenprüfung schlägt an)
    assert len(pos) < 3 or any(p.menge * p.einzelpreis != p.gesamt for p in pos)


# ---------------------------------------------------------------- Referenzen und Kennungen
def test_referenzen_und_kennungen_aus_dem_druck_landen_im_xml(k):
    s, _ = _sitzung(k, "refs", "NB-26-7002")
    assert {"BT-132", "BT-156", "BT-157", "BT-159"} <= set(s.tabelle.spalten)
    r = s.rechnung()
    assert r.status == "ok", [str(h) for h in r.hinweise]
    p = r.positionen[0]
    assert (p.bestellposition, p.kaeufer_artikelnummer, p.standard_id, p.standard_schema, p.ursprungsland) == (
        "10", "KD-4711", "4006381333931", "0160", "DE")
    x = cii.erzeugen(r).decode()
    assert "<ram:BuyerAssignedID>KD-4711</ram:BuyerAssignedID>" in x
    assert '<ram:GlobalID schemeID="0160">4006381333931</ram:GlobalID>' in x
    assert "<ram:OriginTradeCountry>" in x and "<ram:ID>DE</ram:ID>" in x
    assert re.search(r"<ram:BuyerOrderReferencedDocument>\s*<ram:LineID>10</ram:LineID>", x)


def test_kennung_ohne_gtin_format_geht_nach_zu_pruefen(k):
    pos = [dict(POS[0], gtin="ABC-123"), POS[1], POS[2]]
    s, _ = _sitzung(k, "refs", "NB-26-7003", positionen=pos)
    r = s.rechnung()
    assert r.status == "pruefen" and any("keine GTIN" in h.text for h in r.hinweise)  # Q-E
    assert r.positionen[0].standard_id == ""


# ---------------------------------------------------------------- Vorlage und Nur-PDF
@pytest.mark.parametrize("art, felder", [
    ("rabatt", ("BT-138", "BT-136", "BT-141")),
    ("refs", ("BT-132", "BT-156", "BT-157", "BT-159")),
])
def test_vorlage_lernt_die_spalten_und_nur_pdf_liest_sie(k, art, felder):
    s, _ = _sitzung(k, art, "NB-26-7021")
    erg, v = s.speichern(k.pfad_datei)
    assert erg.status == "ok", erg.hinweise
    assert set(felder) <= set(v["positionen"]["spalten"])
    v["statistik"]["folge_treffer"] = 1
    pdferkennung.vorlage_speichern(v, s.profil)
    s.profil["pdf_erkennung"] = {"nur_pdf": True, "nur_pdf_ab": 1}
    neue = [dict(POS[0], menge=D("50"), rp=D("5"), bp="40", kart="KD-9999", gtin="4006381333962", land="AT"),
            dict(POS[1], menge=D("100"), rb=D("1.00"), bp="50", kart="KD-8888", gtin="4006381333979", land="HU"),
            dict(POS[2], menge=D("20"), zb=D("1.50"), bp="60", kart="KD-7777", gtin="4006381333986", land="SK")]
    pdf, summen = rechnung_pdf(k.eingang, "NB-26-7022", spalten=art, positionen=neue)
    r, grund = pdferkennung.nur_pdf(pdf, pdferkennung.zeilen_aus(adapter_pdf.seiten_lesen(pdf)), [s.profil], k)
    assert r is not None, grund
    rechnen.berechnen(r)
    assert r.status == "ok", [str(h) for h in r.hinweise]
    assert r.summen.netto == summen["netto"]
    if art == "rabatt":
        assert [z.prozent for z in r.positionen[0].zu_abschlaege] == [D("5.00")]
        assert [z.betrag for z in r.positionen[1].zu_abschlaege] == [D("1.00")]
    else:
        assert (r.positionen[0].bestellposition, r.positionen[0].kaeufer_artikelnummer, r.positionen[0].ursprungsland) == (
            "40", "KD-9999", "AT")
        assert r.positionen[1].standard_id == "4006381333979"


def test_csv_plus_pdf_lernt_rabatt_und_refs_aus_der_csv_position(k):
    """Weg CSV + PDF: ``positionen_lernen`` findet die Zahlen und Kennungen der CSV-Position im Druck wieder."""
    for art, felder in (("rabatt", {"BT-138", "BT-136", "BT-141"}), ("refs", {"BT-132", "BT-156", "BT-157", "BT-159"})):
        s, _ = _sitzung(k, art, f"NB-26-73{len(art)}")
        r = s.rechnung()
        pv = pdferkennung.positionen_lernen(r, s.zeilen, D("0.01"))
        assert pv is not None, art
        assert felder <= set(pv["spalten"]), (art, pv["spalten"])
        ex = pdferkennung.positionen_auslesen(pv, s.zeilen)
        assert all(pdferkennung._pos_gleich(pv, e, p, D("0.01")) for e, p in zip(ex, r.positionen))


def test_csv_position_ohne_rabattangabe_wird_nicht_still_gelernt(k):
    s, _ = _sitzung(k)
    r = s.rechnung()
    for p in r.positionen:
        p.zu_abschlaege = []  # die CSV kennt den Rabatt nicht, der Druck zeigt ihn
    assert pdferkennung.positionen_lernen(r, s.zeilen, D("0.01")) is None or "BT-138" not in (
        pdferkennung.positionen_lernen(r, s.zeilen, D("0.01")) or {}).get("spalten", {})


def test_spaltenfarben_haben_ausreichend_kontrast():
    from fakturafalter.gui.anlernen import SPALTEN_FARBE, SPALTEN_RAHMEN

    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    for code in SPALTEN_RAHMEN:
        assert 1.05 / (lum(SPALTEN_FARBE[code]) + 0.05) >= 4.5, code  # weiße Schrift auf der Farbe: AA
    assert set(SPALTEN_RAHMEN) <= set(anlernen.SPALTEN)


def test_nur_pdf_ohne_rabattspalte_in_der_vorlage_geht_nach_zu_pruefen(k):
    """Ende zu Ende: Die Vorlage kennt die Rabatt-/Zuschlagsspalten nicht (altes Anlernen), der Druck zeigt Rabatte.
    Ein ungelesener Rabatt darf nie still als „ok“ ohne Rabatt rausgehen."""
    s, _ = _sitzung(k, "rabatt", "NB-26-7031")
    erg, v = s.speichern(k.pfad_datei)
    assert erg.status == "ok", erg.hinweise
    for sp in ("BT-138", "BT-136", "BT-141"):
        v["positionen"]["spalten"].pop(sp)
    v["statistik"]["folge_treffer"] = 1
    pdferkennung.vorlage_speichern(v, s.profil)
    s.profil["pdf_erkennung"] = {"nur_pdf": True, "nur_pdf_ab": 1}
    pdf, summen = rechnung_pdf(k.eingang, "NB-26-7032", spalten="rabatt")
    r, grund = pdferkennung.nur_pdf(pdf, pdferkennung.zeilen_aus(adapter_pdf.seiten_lesen(pdf)), [s.profil], k)
    if r is None:  # Vorlage passt nicht mehr -> Zu prüfen mit Grund
        assert grund
        return
    rechnen.berechnen(r)
    assert r.status == "pruefen", [str(h) for h in r.hinweise]
    assert any(h.stufe == "pruefen" and h.feld in ("BT-109", "BT-110", "BT-112") for h in r.hinweise)


def test_neue_spalten_haben_tooltip_auf_deutsch_und_englisch():
    from fakturafalter.gui import texte
    from fakturafalter.gui.anlernen import SPALTEN_RAHMEN, SPALTEN_TIPP

    neu = set(pdferkennung.POS_ZUSATZ_SPALTEN)
    assert set(SPALTEN_TIPP) == neu and neu <= set(SPALTEN_RAHMEN)
    for code, tipp in SPALTEN_TIPP.items():
        assert code in tipp, code  # nennt das Feld des Standards
        assert tipp in texte.EN and texte.EN[tipp] != tipp and code in texte.EN[tipp], code
        assert anlernen.SPALTEN[code] in texte.EN, code


def test_auswahllisten_im_anlernen_folgen_dem_design():
    """rc4: Spalten- und Feldauswahl im PDF-Anlernen zeichnen ihre Liste mit dem Design (dunkel: dunkle Liste),
    nicht als Menü in der Systempalette (im dunklen Design hell, Gruppentitel unter AA)."""
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QStyledItemDelegate

    from fakturafalter.gui.anlernen import Auswahl
    from fakturafalter.gui.app import anwendung

    anwendung()
    b = Auswahl()
    assert type(b.itemDelegate()) is QStyledItemDelegate
