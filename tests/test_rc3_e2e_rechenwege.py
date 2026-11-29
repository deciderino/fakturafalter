# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S1.7: Ende-zu-Ende mit echtem KoSIT und Mustang (offline). Jede Rechnung kommt als CSV im
Fakturafalter-Standardformat; die Sollwerte stehen vorher fest (aus der Quelle, nicht aus der App). Geprüft werden
die eingebettete XML (BG-23, Summen, Preise), der Sichtteil (PDF-Text) gegen dieselben Sollwerte und XML gegen PDF.
Ablehnungen landen unter „Zu prüfen“ und nie im Ausgang. Alle Werte fiktiv."""
import io
import re
import shutil
from decimal import Decimal as D

import pdfplumber
import pikepdf
import pytest
from lxml import etree

from fakturafalter import pipeline, validierung
from fakturafalter.konfig import lade_konfig

from .conftest import BEISPIELE

pytestmark = [
    pytest.mark.validierung,
    pytest.mark.skipif(not all(validierung.verfuegbar().values()), reason="Mustang/KoSIT nicht vorhanden"),
]

NS = {"ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100",
      "rsm": "urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100"}
KUNDE = {"Rechnungsdatum": "02.11.2026", "Leistungsdatum": "31.10.2026", "Kundenname": "Beispiel Handel GmbH",
         "Straße": "Beispielweg 5", "PLZ": "12345", "Ort": "Musterstadt"}


def _pos(bez, menge, preis, satz="19 %", **extra):
    return {"Bezeichnung": bez, "Menge": menge, "Einheit": "Stück", "Einzelpreis": preis, "Steuersatz": satz,
            **extra}


ZEHN = [_pos(f"Teil {i}", "1", "0,99") for i in range(1, 11)]  # je Satz 1,88 · je Zeile gerundet 1,90

# Nummer -> (Kopfwerte, Positionen, Sollwerte)
OK = {
    "RE-2026-7101": ({"Summe USt": "1,88"}, ZEHN,
                     {"weg": "A", "steuer": [("19", "9.90", "1.88")], "brutto": "11.78"}),
    "RE-2026-7102": ({"Summe USt": "1,90"}, ZEHN,
                     {"weg": "B", "steuer": [("19", "9.90", "1.90")], "brutto": "11.80"}),
    "RE-2026-7103": ({}, [{**p, "USt-Betrag": "0,19"} for p in ZEHN],
                     {"weg": "C", "steuer": [("19", "9.90", "1.90")], "brutto": "11.80"}),
    # zwei Sätze, nur eine Steuersumme: je Satz 1,88 + 0,21 = 2,09; je Zeile 1,90 + 0,21 = 2,11
    "RE-2026-7104": ({"Summe USt": "2,11"}, ZEHN + [_pos(f"Buch {i}", "1", "0,99", "7 %") for i in range(1, 4)],
                     {"weg": "B", "steuer": [("19", "9.90", "1.90"), ("7", "2.97", "0.21")], "brutto": "14.98"}),
    "RE-2026-7105": ({"Summe USt": "9,50"}, [_pos(f"Teil {i}", "1", "0,99") for i in range(1, 51)],
                     {"weg": "B", "steuer": [("19", "49.50", "9.50")], "brutto": "59.00", "zeilen": 50}),
    "RE-2026-7106": ({"Summe USt": "38,00", "Anzahlung": "100,00", "Zahlbetrag": "138,00"},
                     [_pos("Wartung", "2", "100,00")],
                     {"weg": None, "steuer": [("19", "200.00", "38.00")], "brutto": "238.00", "anzahlung": "100.00",
                      "zahlbar": "138.00"}),
    "RE-2026-7107": ({"Summe USt": "47,50", "Skonto": "2 %", "Zahlungsziel mit Skonto": "10", "Zahlungsziel": "30",
                      "Skonto-Basisbetrag": "297,50"}, [_pos("Schrank", "1", "250,00")],
                     {"weg": None, "steuer": [("19", "250.00", "47.50")], "brutto": "297.50",
                      "skonto": "#SKONTO#TAGE=10#PROZENT=2.00#BASISBETRAG=297.50#", "pdf": ["bezogen auf 297,50 EUR"]}),
    "RE-2026-7108": ({"Belegart": "Gutschrift", "Bezugsrechnung": "RE-2026-7001",
                      "Bezugsdatum": "15.10.2026", "Summe USt": "9,50"}, [_pos("Rückgabe", "1", "50,00")],
                     {"weg": None, "steuer": [("19", "50.00", "9.50")], "brutto": "59.50", "art": "381"}),
    # Preis pro 100 Stück, 3 Stellen und Nullen am Ende: 24,00 + 309,75 + 36,69 = 370,44; USt je Satz/Zeile 70,38
    "RE-2026-7109": ({"Summe USt": "70,38"},
                     [_pos("Schraube M8", "500", "4,80", Preiseinheit="100"), _pos("Kraftstoff", "250", "1,239"),
                      _pos("Dichtung", "3", "12,2300")],
                     {"weg": None, "steuer": [("19", "370.44", "70.38")], "brutto": "440.82",
                      "preise": ["4.80", "1.239", "12.23"], "basis": ["100", None, None],
                      "pdf": ["4,80 € / 100", "1,239 €", "12,23 €"]}),
    "RE-2026-7110": ({"Summe USt": "34,20"},
                     [_pos("Stuhl", "10", "20,00", **{"Rabatt Prozent": "10", "Positionsbetrag": "180,00"})],
                     {"weg": None, "steuer": [("19", "180.00", "34.20")], "brutto": "214.20", "rabatt": "20.00"}),
    # rc4 (Summenregel): keine Steuerquelle in der CSV → die App rechnet je Steuersatz (Weg A, 1,88) und vermerkt das als
    # Warnung; rc3 schickte diese Rechnung nach „Zu prüfen“ (früher ABGELEHNT „Steuerbetrag fehlt“)
    "RE-2026-7204": ({}, ZEHN, {"weg": None, "steuer": [("19", "9.90", "1.88")], "brutto": "11.78"}),
}

ZEHN_SIEBEN_FUENF = ZEHN + [_pos(f"Clip {i}", "1", "0,07", "7 %") for i in range(1, 6)]
# Nummer -> (Kopfwerte, Positionen, erwarteter Grund unter „Zu prüfen“)
ABGELEHNT = {
    "RE-2026-7201": ({"Summe USt": "1,89"}, ZEHN, "Umsatzsteuer laut Quelle 1.89"),            # 1 Cent daneben
    "RE-2026-7202": ({"Summe USt": "1,885"}, ZEHN, "mehr als 2 Nachkommastellen"),
    "RE-2026-7203": ({"Summe USt": "1,90"}, ZEHN_SIEBEN_FUENF, "mehrdeutig"),                 # A und B je 1,90
    "RE-2026-7205": ({"Summe USt": "1,88", "Zahlbetrag": "11,79"}, ZEHN, "Kontrollwert der Quelle 11.79"),
    "RE-2026-7206": ({}, [_pos("Buch", "1", "10,00", "7 %", **{"USt-Betrag": "1,90"}),          # Sätze vertauscht
                          _pos("Lampe", "1", "10,00", "19 %", **{"USt-Betrag": "0,70"})], "USt-Betrag einer Zeile"),
    "RE-2026-7207": ({"Summe USt": "34,20"},
                     [_pos("Stuhl", "10", "20,00", **{"Rabatt Prozent": "10", "Positionsbetrag": "180,01"})],
                     "Positionsbetrag laut Quelle 180.01"),
}


def _csv(nummer: str, kopf: dict, positionen: list[dict]) -> str:
    zeilen = [{"Rechnungsnummer": nummer, **KUNDE, **kopf, "Positionsnummer": str(i), **p}
              for i, p in enumerate(positionen, 1)]
    spalten: list[str] = []
    for z in zeilen:
        spalten += [s for s in z if s not in spalten]
    return "\n".join([";".join(spalten)] + [";".join(z.get(s, "") for s in spalten) for z in zeilen]) + "\n"


@pytest.fixture(scope="module")
def lauf(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("e2e")
    k = lade_konfig(BEISPIELE / "konfiguration.yaml")
    for n in ("eingang", "ausgang", "erledigt", "fehler", "pruefen"):
        setattr(k, n, tmp / n)
    k.eingang.mkdir()
    dateien = []
    for nummer, (kopf, pos, _soll) in {**OK, **{n: (k_, p, None) for n, (k_, p, _g) in ABGELEHNT.items()}}.items():
        d = k.eingang / f"{nummer}.csv"
        d.write_text(_csv(nummer, kopf, pos), encoding="utf-8")
        dateien.append(d)
    ergebnis = pipeline.verarbeiten(dateien, k)
    assert not ergebnis.datei_fehler, ergebnis.datei_fehler
    return k, {e.nummer: e for e in ergebnis.ergebnisse}


def _pdf(k, nummer):
    pdf = k.ausgang / f"{nummer}_zugferd.pdf"
    assert pdf.exists(), sorted(p.name for p in k.ausgang.iterdir())
    with pikepdf.open(pdf) as d:
        xml = etree.fromstring(d.attachments["factur-x.xml"].get_file().read_bytes())
    with pdfplumber.open(io.BytesIO(pdf.read_bytes())) as d:
        text = "\n".join(s.extract_text() or "" for s in d.pages)
    return pdf, xml, text


def _de(x: str) -> str:
    """1234.5 -> 1.234,50 (Sichtteil)."""
    return f"{D(x):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _x(xml, pfad):
    return xml.xpath(pfad, namespaces=NS)


@pytest.mark.parametrize("nummer", list(OK))
def test_rechnung_ok_xml_und_sichtteil_wie_quelle(lauf, nummer):
    k, erg = lauf
    _kopf, pos, soll = OK[nummer]
    e = erg[nummer]
    assert e.status == "ok", e.hinweise
    assert e.pruefung == "gültig", (e.pruefung, e.hinweise)
    weg = {"A": "je Steuersatz gerechnet", "B": "je Zeile gerundet", "C": "Umsatzsteuer je Zeile aus der Quelle"}
    if soll["weg"]:  # None: A und B liefern dasselbe, kein Rechenweg-Hinweis nötig
        assert any(weg[soll["weg"]] in h for h in e.hinweise), e.hinweise
    _pdf_pfad, xml, text = _pdf(k, nummer)

    # XML: Steueraufschlüsselung BG-23 und Summen genau wie in der Quelle
    steuer = [(D(t.findtext("ram:RateApplicablePercent", namespaces=NS)).normalize(),
               t.findtext("ram:BasisAmount", namespaces=NS), t.findtext("ram:CalculatedAmount", namespaces=NS))
              for t in _x(xml, "//ram:ApplicableHeaderTradeSettlement/ram:ApplicableTradeTax")]
    assert sorted(steuer) == sorted((D(s), b, u) for s, b, u in soll["steuer"])
    summe = _x(xml, "//ram:SpecifiedTradeSettlementHeaderMonetarySummation")[0]
    ust = sum(D(u) for _s, _b, u in soll["steuer"])
    assert summe.findtext("ram:TaxTotalAmount", namespaces=NS) == f"{ust:.2f}"
    assert summe.findtext("ram:GrandTotalAmount", namespaces=NS) == soll["brutto"]
    assert summe.findtext("ram:TotalPrepaidAmount", namespaces=NS) == soll.get("anzahlung", "0.00")
    assert summe.findtext("ram:DuePayableAmount", namespaces=NS) == soll.get("zahlbar", soll["brutto"])
    assert _x(xml, "//rsm:ExchangedDocument/ram:TypeCode/text()") == [soll.get("art", "380")]
    assert len(_x(xml, "//ram:IncludedSupplyChainTradeLineItem")) == soll.get("zeilen", len(pos))
    if "preise" in soll:
        assert _x(xml, "//ram:NetPriceProductTradePrice/ram:ChargeAmount/text()") == soll["preise"]
        basis = [p.findtext("ram:BasisQuantity", namespaces=NS) for p in _x(xml, "//ram:NetPriceProductTradePrice")]
        assert [None if b is None else str(D(b).quantize(D(1))) for b in basis] == soll["basis"]
    if "rabatt" in soll:
        za = _x(xml, "//ram:SpecifiedLineTradeSettlement/ram:SpecifiedTradeAllowanceCharge/ram:ActualAmount/text()")
        assert za == [soll["rabatt"]]
        assert _x(xml, "//ram:SpecifiedTradeSettlementLineMonetarySummation/ram:LineTotalAmount/text()") == ["180.00"]
    if "skonto" in soll:
        beschr = _x(xml, "//ram:SpecifiedTradePaymentTerms/ram:Description/text()")[0]
        assert beschr.splitlines()[0] == soll["skonto"]

    # Sichtteil: dieselben Sollwerte
    for s, b, u in soll["steuer"]:
        assert f"USt {s} % auf {_de(b)} {_de(u)} €" in text, text
    assert f"{_de(soll['brutto'])} €" in text
    for t in soll.get("pdf", []):
        assert t in text, (t, text)
    if soll.get("zeilen") == 50:
        assert "50 Teil 50" in text

    # XML gegen Sichtteil: jede gedruckte Steuerzeile steht genauso in BG-23 (fängt vertauschte Sätze)
    gedruckt = re.findall(r"USt (\d+(?:,\d+)?) % auf ([\d.,]+) ([\d.,]+) €", text)
    aus_pdf = sorted((D(s.replace(",", ".")).normalize(), b.replace(".", "").replace(",", "."),
                      u.replace(".", "").replace(",", ".")) for s, b, u in gedruckt)
    assert aus_pdf == sorted(steuer), (aus_pdf, steuer)


def test_validierung_kosit_und_mustang_alle_ok(lauf):
    k, _erg = lauf
    pdfs = sorted(k.ausgang.glob("*_zugferd.pdf"))
    assert len(pdfs) == len(OK)
    ergebnisse = validierung.pruefen(pdfs)
    assert ergebnisse and all(e.gueltig and not e.fehler for e in ergebnisse), [e.zeile() for e in ergebnisse]
    werkzeuge = {("KoSIT" if "KoSIT" in e.werkzeug else e.werkzeug) for e in ergebnisse}
    assert "KoSIT" in werkzeuge and len(werkzeuge) >= 2, werkzeuge


def test_steuer_von_der_app_berechnet_ist_im_protokoll(lauf):
    # rc4: die berechnete Steuer ist als Warnung gekennzeichnet (Protokoll), die Rechnung selbst ist „ok“
    _k, erg = lauf
    e = erg["RE-2026-7204"]
    assert any(h.startswith("WARNUNG: [BT-110] Umsatzsteuer von Fakturafalter berechnet") for h in e.hinweise)


@pytest.mark.parametrize("nummer", list(ABGELEHNT))
def test_ablehnung_zu_pruefen_nie_im_ausgang(lauf, nummer):
    k, erg = lauf
    grund = ABGELEHNT[nummer][2]
    e = erg[nummer]
    assert e.status == "pruefen", e.hinweise
    assert any(grund in h and h.startswith("PRUEFEN") for h in e.hinweise), e.hinweise
    assert not list(k.ausgang.glob(f"{nummer}*")), "Prüffall darf nicht im Ausgang liegen"
    assert list(k.pruefen.glob(f"{nummer}*"))


def test_rechenweg_steuerblock_xml_und_sichtteil(konfig):
    """Rechenweg „Steuerblock“ (eigene Steuerzeilen je Satz, Satzart-Beispiel): BG-23, Summen und Sichtteil zeigen
    genau die Werte der Quelle (19 %: 178,00/33,82 · 7 %: 49,80/3,49), KoSIT/Mustang gültig."""
    from .test_rc3_steuerblock import CSV, _profil

    konfig.csv_profile = [_profil()]
    ergebnis = pipeline.verarbeiten([shutil.copy(CSV, konfig.eingang / CSV.name)], konfig)
    assert [(e.status, e.pruefung) for e in ergebnis.ergebnisse] == [("ok", "gültig")], \
        [e.hinweise for e in ergebnis.ergebnisse]
    _pdf_pfad, xml, text = _pdf(konfig, ergebnis.ergebnisse[0].nummer)
    soll = [("19", "178.00", "33.82"), ("7", "49.80", "3.49")]
    steuer = [(str(D(t.findtext("ram:RateApplicablePercent", namespaces=NS)).quantize(D(1))),
               t.findtext("ram:BasisAmount", namespaces=NS), t.findtext("ram:CalculatedAmount", namespaces=NS))
              for t in _x(xml, "//ram:ApplicableHeaderTradeSettlement/ram:ApplicableTradeTax")]
    assert sorted(steuer) == sorted(soll)
    assert _x(xml, "//ram:TaxTotalAmount/text()") == ["37.31"]
    assert _x(xml, "//ram:GrandTotalAmount/text()") == ["265.11"]
    for s, b, u in soll:
        assert f"USt {s} % auf {_de(b)} {_de(u)} €" in text, text
    assert "265,11 €" in text


@pytest.mark.parametrize(("stellen", "menge", "roh", "preis", "netto", "ust"), [
    (2, "1000", "12,2299999", "12.23", "12.230,00", "2.323,70"),
    (3, "1000", "1,2349999", "1.235", "1.235,00", "234,65"),
    (4, "10000", "0,1234499", "0.1234", "1.234,00", "234,46"),
])
def test_einstellung_preis_stellen_2_3_4(konfig, stellen, menge, roh, preis, netto, ust):
    """Profil „Nachkommastellen bei Preisen“ 2/3/4: der Preis wird kaufmännisch gerundet, die Summe der Quelle
    bestätigt ihn; XML und Sichtteil tragen den gerundeten Preis, KoSIT/Mustang gültig."""
    from fakturafalter import csv_standard

    profil = csv_standard.profil()
    profil["zahlen"]["preis_stellen"] = stellen
    konfig.csv_profile = [profil]
    nummer = f"RE-2026-73{stellen:02d}"
    d = konfig.eingang / f"{nummer}.csv"
    d.write_text(_csv(nummer, {"Summe netto": netto, "Summe USt": ust}, [_pos("Granulat", menge, roh)]),
                 encoding="utf-8")
    ergebnis = pipeline.verarbeiten([d], konfig)
    assert not ergebnis.datei_fehler, ergebnis.datei_fehler
    assert [(e.status, e.pruefung) for e in ergebnis.ergebnisse] == [("ok", "gültig")], \
        [e.hinweise for e in ergebnis.ergebnisse]
    _pdf_pfad, xml, text = _pdf(konfig, nummer)
    assert _x(xml, "//ram:NetPriceProductTradePrice/ram:ChargeAmount/text()") == [preis]
    assert _x(xml, "//ram:TaxBasisTotalAmount/text()") == [netto.replace(".", "").replace(",", ".")]
    assert f"{preis.replace('.', ',')} €" in text and f"{netto} €" in text
