# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc4, Fälle C und F (Skizze §13): Layout-Kontrolle beim Lesen von „Nur PDF“. Titel, Abzugswörter ohne Rahmen und
gedruckte Beträge, die nicht zur Rechnung passen, gehen nach „Zu prüfen“. Fiktive Daten (beispiele/industrie)."""

from decimal import Decimal as D
from pathlib import Path

import pytest

from fakturafalter import adapter_pdf, pdferkennung

from .test_rc4_repro import POS1, _de, _summen_normal, _texte, k, lernen, nur_pdf, zeichnen  # noqa: F401

BEISPIELE = Path(__file__).resolve().parents[1] / "beispiele"


@pytest.fixture
def prof(k):
    return lernen(k)


def _kontrolle(r):
    return [t for t in _texte(r, "pruefen") if t.startswith("Layout-Kontrolle")]


def _summen_mit(*zusatz):
    def f(r, b):
        return _summen_normal(r, b) + [(lab, w, False) for lab, w in zusatz]
    return f


def test_lernen_schreibt_titel_und_woerter_in_die_vorlage(prof):
    v = pdferkennung.vorlagen_laden(prof)[0]
    lk = v["layout_kontrolle"]
    assert lk["titel"] == ["rechnung"] and lk["woerter"] == []


def test_normale_rechnung_bekommt_keinen_hinweis(prof, k, tmp_path):
    pdf = tmp_path / "n.pdf"
    zeichnen(pdf, POS1, _summen_normal)
    r = nur_pdf(k, prof, pdf)
    assert r.status == "ok" and not _kontrolle(r)


@pytest.mark.parametrize("titel, begriff", [
    ("RECHNUNGSKORREKTUR", "korrektur"), ("KORREKTURRECHNUNG", "korrektur"), ("STORNORECHNUNG", "storno"),
    ("STORNO", "storno"), ("BERICHTIGUNG", "berichtigung"), ("ABSCHLAGSRECHNUNG", "abschlag"),
    ("TEILRECHNUNG", "teilrechnung"), ("SCHLUSSRECHNUNG", "schlussrechnung"), ("PROFORMA RECHNUNG", "proforma"),
    ("PRO-FORMA-RECHNUNG", "proforma"), ("GUTSCHRIFT", "gutschrift"), ("ANGEBOT", "angebot"),
    ("LIEFERSCHEIN", "lieferschein"),
])
def test_anderer_titel_geht_nach_zu_pruefen(prof, k, tmp_path, titel, begriff):
    pdf = tmp_path / "t.pdf"
    zeichnen(pdf, POS1, _summen_normal, titel=titel)
    r = nur_pdf(k, prof, pdf)
    assert r.status == "pruefen"
    (t,) = _kontrolle(r)
    assert begriff in t and "Layout im Anlernen neu lernen oder Beleg prüfen" in t
    assert any(h.feld == "BT-3" for h in r.hinweise if h.stufe == "pruefen")


@pytest.mark.parametrize("titel", ["RECHNUNG", "Rechnung", "RECHNUNG ZUR LIEFERUNG", "RECHNUNGSNUMMER"])
def test_gewoehnliche_titel_bleiben_ok(prof, k, tmp_path, titel):
    pdf = tmp_path / "t.pdf"
    zeichnen(pdf, POS1, _summen_normal, titel=titel)
    assert nur_pdf(k, prof, pdf).status == "ok"


@pytest.mark.parametrize("zusatz, wort", [
    ([("Anzahlung EUR", "100,00")], "anzahlung"), ([("Vorauszahlung", "50,00")], "anzahlung"),
    ([("Abschlagszahlung EUR", "10,00")], "anzahlung"), ([("bereits gezahlt", "20,00")], "anzahlung"),
    ([("Mindermengenzuschlag", "15,00")], "zuschlag"), ([("Rundung", "0,01")], "rundung"),
])
def test_abzug_im_druck_ohne_rahmen_geht_nach_zu_pruefen(prof, k, tmp_path, zusatz, wort):
    pdf = tmp_path / "a.pdf"
    zeichnen(pdf, POS1, _summen_mit(*zusatz))
    r = nur_pdf(k, prof, pdf)
    assert r.status == "pruefen"
    (t,) = _kontrolle(r)
    assert zusatz[0][0].split()[0] in t and zusatz[0][1] in t and "kein Rahmen" in t


@pytest.mark.parametrize("zusatz", [
    [("Skonto 2 % bei Zahlung bis 20.10.2026", "10,32")], [("Zwischensumme", "433,50")], [("Übertrag", "433,50")],
    [("Abzug 0 Anzahlung", "0,00")], [("Rundung", "0,00")],
])
def test_skonto_zwischensumme_uebertrag_und_nullbetrag_loesen_nichts_aus(prof, k, tmp_path, zusatz):
    pdf = tmp_path / "s.pdf"
    zeichnen(pdf, POS1, _summen_mit(*zusatz))
    r = nur_pdf(k, prof, pdf)
    assert not _kontrolle(r), _kontrolle(r)


def test_betragswort_gleich_der_rechnung_ist_in_ordnung(prof, k, tmp_path):
    pdf = tmp_path / "b.pdf"
    zeichnen(pdf, POS1, _summen_mit(("Zahlbetrag EUR", "515,87"), ("Gesamtbetrag EUR", "515,87"),
                                    ("Bruttosumme", "515,87")))
    assert not _kontrolle(nur_pdf(k, prof, pdf))


def test_betragswort_abweichend_geht_nach_zu_pruefen_mit_beiden_werten(prof, k, tmp_path):
    pdf = tmp_path / "b.pdf"
    zeichnen(pdf, POS1, _summen_mit(("Offener Zahlbetrag EUR", "415,87")))
    r = nur_pdf(k, prof, pdf)
    (t,) = _kontrolle(r)
    assert "Offener Zahlbetrag EUR 415,87" in t and "Brutto 515,87" in t and "Zahlbetrag 515,87" in t


def test_gelernte_woerter_loesen_nichts_aus():
    """Steht das Wort schon im gelernten Druck ohne Rahmen (z. B. „Zuschlag“ im Fließtext), ist es kein Auslöser."""
    from fakturafalter.modell import Rechnung
    z = pdferkennung.zeilen_aus([adapter_pdf.Seite(0, [
        {"text": "Mindermengenzuschlag", "x0": 50, "x1": 150, "top": 400, "bottom": 410},
        {"text": "15,00", "x0": 400, "x1": 430, "top": 400, "bottom": 410}], "", 595, 842)])
    prot = [(z[0], "Tabellenende – Summenzeile")]
    prot[0][0].top = 0  # Tabellenende davor
    r = Rechnung()
    ohne = pdferkennung.layout_kontrolle_pruefen({}, r, z, prot)
    mit = pdferkennung.layout_kontrolle_pruefen({"layout_kontrolle": {"titel": [], "woerter": ["zuschlag"]}}, r, z, prot)
    assert len(ohne) == 1 and ohne[0][2] == "BT-99" and not mit


def test_alle_beispiel_pdfs_bekommen_keinen_neuen_hinweis():
    """Abnahme (Skizze §13): In den 169 Beispiel-PDFs steht kein Titelwort und kein Abzugswort ohne Rahmen;
    gedruckte Betragswörter (Gesamtbetrag, Zahlbetrag …) werden nur verglichen. Skonto, Zwischensumme und Übertrag
    sind keine Auslöser."""
    pdfs = sorted(BEISPIELE.rglob("*.pdf"))
    assert len(pdfs) >= 169
    for f in pdfs:
        zs = pdferkennung.zeilen_aus(adapter_pdf.seiten_lesen(f))
        assert not pdferkennung.titel_begriffe(zs, None), f.name
        abzug = [w for w in pdferkennung._zahlungswoerter(zs, (-1, 0)) if w["art"] == "abzug"]
        assert not abzug, (f.name, abzug)
