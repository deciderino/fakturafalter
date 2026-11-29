# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc5: Summenblock im PDF-Anlernen – USt-Zeilen je Steuersatz (BG-23), Abzug (BG-20) und Zuschlag (BG-21) auf die
ganze Rechnung. Streng: exakt geprüft, alles Unklare -> „Zu prüfen“, nie anteilig verteilt. Fiktive Belege
(tests/pdfbau_rc5.py)."""
from decimal import Decimal as D
from pathlib import Path

import pytest
import yaml

from fakturafalter import adapter_pdf, anlernen, cii, konfig, pdferkennung, rechnen, validierung
from fakturafalter.modell import SkontoStufe

from .pdfbau_rc4 import IND
from .pdfbau_rc5 import POS_EIN_SATZ, POS_GEMISCHT, rechnung_pdf

KOSIT_DA = all(validierung.verfuegbar().values())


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


def _rahmen(s, *praefixe):
    zs = [z for z in s.zeilen if any(z.text.startswith(p) for p in praefixe)]
    assert zs, praefixe
    ws = [w for z in zs for w in z.woerter]
    return (ws[0].seite, min(w.x0 for w in ws) - 1, min(w.top for w in ws) - 1, max(w.x1 for w in ws) + 1,
            max(w.bottom for w in ws) + 1)


def _sitzung(k, nr, *, bg23=True, bg20=(), bg21=(), **kw):
    """Sitzung wie im Assistenten: Pflichtfelder bestätigen, Netto/USt/Brutto an der Summenzeile anklicken,
    Summenblock-Felder mit Rahmen um die Zeilen."""
    pdf, soll = rechnung_pdf(k.eingang, nr, **kw)
    s = anlernen.Sitzung(pdf, k)
    for f in s.fehlende():
        s.bestaetigen(f)
    if s.werte["BT-20"].status != "erkannt":
        s.bestaetigen("BT-20")
    for f, w in (("BT-109", soll["netto"]), ("BT-110", soll["ust"]), ("BT-112", soll["brutto"])):
        t = anlernen._de(w)
        s.setzen(f, t, s.fundstelle(t, f))
    if bg23:
        s.zusatzfeld_hinzufuegen("BG-23")
        s.bereich_setzen("BG-23", *_rahmen(s, "USt "))
    for f, praefixe in (("BG-20", bg20), ("BG-21", bg21)):
        if praefixe:
            s.zusatzfeld_hinzufuegen(f)
            s.bereich_setzen(f, *_rahmen(s, *praefixe))
    return s, soll


def _texte(r, art=None):
    return [h.text for h in r.hinweise if art is None or h.stufe == art]


# ---------------------------------------------------------------- Lesen (ohne PDF)
@pytest.mark.parametrize("text, erwartet", [
    ("USt 19 % auf 280,00 53,20 USt 7 % auf 200,00 14,00",
     [(D("19"), D("280.00"), D("53.20")), (D("7"), D("200.00"), D("14.00"))]),
    ("zzgl. 19% MwSt. 53,20 € zzgl. 7% MwSt. 14,00 €", [(D("19"), None, D("53.20")), (D("7"), None, D("14.00"))]),
    ("19,00 % 280,00 53,20 333,20", [(D("19.00"), D("280.00"), D("53.20"))]),
    ("MwSt 7 %: 1.000,00 70,00", [(D("7"), D("1000.00"), D("70.00"))]),
])
def test_steuerzeilen_lesen(text, erwartet):
    zs, fehler = pdferkennung.steuerzeilen_lesen(text)
    assert fehler == ""
    assert [(z["satz"], z["netto"], z["ust"]) for z in zs] == erwartet


@pytest.mark.parametrize("text, teil", [
    ("Summe USt 67,20", "kein Steuersatz"),
    ("280,00 USt 19 % 53,20", "vor dem ersten Steuersatz"),
    ("USt 19 % 53,20 USt 19 % 10,00", "doppelt"),
    ("USt 19 % auf 280,00 53,20 333,30", "ergibt nicht"),
    ("USt 19 %", "0 Beträge"),
])
def test_steuerzeilen_unlesbar(text, teil):
    zs, fehler = pdferkennung.steuerzeilen_lesen(text)
    assert zs == [] and teil in fehler


def test_rabattprozent_ist_kein_steuersatz_und_steuerwort_nennt_den_satz():
    zas, fehler = pdferkennung.zu_abschlaege_lesen("abzgl. 3 % Rabatt −12,00 Treuerabatt (7 % USt) 5,00", False)
    assert fehler == ""
    assert [(z.betrag, z.grund, z.steuer and z.steuer.satz, z.zuschlag) for z in zas] == [
        (D("12.00"), "abzgl. 3 % Rabatt", None, False), (D("5.00"), "Treuerabatt (7 % USt)", D("7"), False)]
    assert zas[0].grund_code == "95"
    zas, fehler = pdferkennung.zu_abschlaege_lesen("Fracht +8,50 zzgl. 19 % USt", True)
    assert fehler == "" and [(z.betrag, z.steuer.satz, z.grund_code) for z in zas] == [(D("8.50"), D("19"), "FC")]
    assert pdferkennung.zu_abschlaege_lesen("Mindermengenzuschlag", True)[1]  # ohne Betrag: nicht lesbar
    assert pdferkennung.zu_abschlaege_lesen("Rabatt 19 % USt 7 % MwSt 5,00", False)[1]  # zwei Sätze


# ---------------------------------------------------------------- 1. USt-Zeilen je Steuersatz
def test_gemischte_saetze_mit_ust_zeilen_je_satz_sind_ok(k):
    s, soll = _sitzung(k, "ML-26-5001")
    assert s.werte["BG-23"].status == "erkannt"
    r = s.rechnung()
    assert r.status == "ok", _texte(r)
    assert [(q.satz, q.basis, q.betrag) for q in r.steuer_quelle] == [
        (D("19"), D("300.00"), D("57.00")), (D("7"), D("200.00"), D("14.00"))]
    assert r.rechenweg == "block"
    assert {z.steuer.satz: z.betrag for z in r.summen.steuerzeilen} == soll["ust_je_satz"]


def test_abweichende_ust_zeile_geht_nach_zu_pruefen(k):
    s, _ = _sitzung(k, "ML-26-5002", steuerzeile_falsch=D("0.01"))
    r = s.rechnung()
    assert r.status == "pruefen"
    assert any("USt 19 %" in t and "57.01" in t for t in _texte(r, "pruefen")), _texte(r)


def test_netto_je_satz_falsch_geht_nach_zu_pruefen(k):
    """Netto der USt-Zeile ≠ Summe der Positionen dieses Satzes -> Zu prüfen (BT-116)."""
    pdf, soll = rechnung_pdf(k.eingang, "ML-26-5003")
    s = anlernen.Sitzung(pdf, k)
    s.zusatzfeld_hinzufuegen("BG-23")
    s.setzen("BG-23", "USt 19 % auf 290,00 57,00 USt 7 % auf 210,00 14,00")
    r = s.rechnung()
    assert any("Netto 19 % 290.00" in t for t in _texte(r, "pruefen")), _texte(r)


def test_unlesbare_ust_zeilen_bleiben_offen_und_gehen_nach_zu_pruefen(k):
    pdf, _ = rechnung_pdf(k.eingang, "ML-26-5004")
    s = anlernen.Sitzung(pdf, k)
    s.zusatzfeld_hinzufuegen("BG-23")
    vs = s.setzen("BG-23", "Summe USt 71,00")
    assert vs.status == "pruefen" and "19 %" in vs.hinweis
    kopf = {"BG-23": ("Summe USt 71,00", None)}
    zas, meld = pdferkennung.summenblock_felder(kopf, None)
    assert zas == [] and "_steuerblock" not in kopf
    assert meld[0][0] == "pruefen" and "USt-Zeilen je Steuersatz im Summenblock nicht lesbar" in meld[0][1]


def test_ohne_markierte_zeilen_bleibt_alles_wie_bisher(k):
    s, _ = _sitzung(k, "ML-26-5005", bg23=False)
    r = s.rechnung()
    assert r.status == "ok", _texte(r)
    assert r.steuer_quelle == [] and r.rechenweg != "block"


# ---------------------------------------------------------------- 2. Abzug und Zuschlag auf Belegebene
def test_rabatt_bei_einem_satz(k):
    s, soll = _sitzung(k, "ML-26-5011", positionen=POS_EIN_SATZ, bg23=False,
                       abzuege=[("abzgl. 3 % Rabatt", D("12.00"), D("19"))], bg20=("abzgl.",))
    assert s.summenpruefung() == (soll["netto"], soll["netto"], True) and s.fertig()
    r = s.rechnung()
    assert r.status == "ok", _texte(r)
    assert (r.summen.positionen_netto, r.summen.abschlaege, r.summen.netto, r.summen.brutto) == (
        D("400.00"), D("12.00"), soll["netto"], soll["brutto"])
    za = r.zu_abschlaege[0]
    assert (za.grund, za.grund_code, za.steuer.satz, za.zuschlag) == ("abzgl. 3 % Rabatt", "95", D("19.00"), False)
    x = cii.erzeugen(r).decode()
    assert "<ram:AllowanceTotalAmount>12.00</ram:AllowanceTotalAmount>" in x
    assert "<ram:Reason>abzgl. 3 % Rabatt</ram:Reason>" in x
    assert "<ram:CalculationPercent>" not in x  # BT-94 wird nicht geschrieben (nur der Betrag)


def test_fracht_als_zuschlag(k):
    s, soll = _sitzung(k, "ML-26-5012", positionen=POS_EIN_SATZ, bg23=False,
                       zuschlaege=[("Fracht", D("8.50"), D("19"))], bg21=("Fracht",))
    r = s.rechnung()
    assert r.status == "ok", _texte(r)
    assert (r.summen.zuschlaege, r.summen.netto, r.summen.brutto) == (D("8.50"), soll["netto"], soll["brutto"])
    x = cii.erzeugen(r).decode()
    assert "<ram:ChargeTotalAmount>8.50</ram:ChargeTotalAmount>" in x and "<ram:ReasonCode>FC</ram:ReasonCode>" in x


def test_rabatt_mit_satz_in_der_zeile_bei_gemischten_saetzen(k):
    s, soll = _sitzung(k, "ML-26-5013", abzuege=[("abzgl. Rabatt (19 % USt)", D("20.00"), D("19"))],
                       bg20=("abzgl.",))
    r = s.rechnung()
    assert r.status == "ok", _texte(r)
    assert r.zu_abschlaege[0].steuer.satz == D("19")
    assert {z.steuer.satz: (z.basis, z.betrag) for z in r.summen.steuerzeilen} == {
        D("7"): (D("200.00"), D("14.00")), D("19"): (D("280.00"), D("53.20"))}


def test_mehrdeutiger_rabatt_bei_gemischten_saetzen_geht_nach_zu_pruefen(k):
    """Kein Satz in der Zeile, keine USt-Zeilen je Satz: nicht anteilig verteilen, sondern Zu prüfen."""
    s, _ = _sitzung(k, "ML-26-5014", bg23=False, abzuege=[("abzgl. Rabatt", D("20.00"), D("19"))],
                    bg20=("abzgl.",))
    r = s.rechnung()
    assert r.status == "pruefen"
    assert any("verteilt Beträge nicht anteilig" in t for t in _texte(r, "pruefen")), _texte(r)


def test_ust_zeilen_je_satz_loesen_den_rabatt_eindeutig_auf(k):
    s, soll = _sitzung(k, "ML-26-5015", abzuege=[("abzgl. Rabatt", D("20.00"), D("19"))], bg20=("abzgl.",))
    r = s.rechnung()
    assert r.status == "ok", _texte(r)
    assert r.zu_abschlaege[0].steuer.satz == D("19")
    assert any("aus dem Netto je Steuersatz der Quelle" in t for t in _texte(r, "info"))
    assert r.summen.brutto == soll["brutto"]


def test_rabatt_mit_fremdem_steuersatz_geht_nach_zu_pruefen(k):
    s, _ = _sitzung(k, "ML-26-5016", positionen=POS_EIN_SATZ, bg23=False,
                    abzuege=[("Rabatt (7 % USt)", D("10.00"), D("19"))], bg20=("Rabatt",))
    r = s.rechnung()
    assert r.status == "pruefen"
    assert any("keine Position hat diesen Steuersatz" in t for t in _texte(r, "pruefen")), _texte(r)


def test_rabatt_ohne_markiertes_feld_bleibt_zu_pruefen(k):
    """Sicherheitsnetz wie bisher: Rabatt im Druck, aber nicht markiert -> Summe der Positionen ≠ Netto."""
    s, _ = _sitzung(k, "ML-26-5017", positionen=POS_EIN_SATZ, bg23=False,
                    abzuege=[("abzgl. 3 % Rabatt", D("12.00"), D("19"))])
    assert not s.summenpruefung()[2] and not s.fertig()
    assert s.rechnung().status == "pruefen"


def test_skonto_mit_rabatt_rechnet_vom_brutto_nach_abzug(k):
    # Brutto nach Abzug: 388,00 + 73,72 = 461,72; 2 % Skonto = 9,23
    s, soll = _sitzung(k, "ML-26-5018", positionen=POS_EIN_SATZ, bg23=False,
                       abzuege=[("abzgl. 3 % Rabatt", D("12.00"), D("19"))], bg20=("abzgl.",),
                       skonto="Zahlbar bis 19.11.2026 mit 2 % Skonto (EUR 9,23), bis 05.12.2026 ohne Abzug.")
    assert soll["brutto"] == D("461.72")
    r = s.rechnung()
    assert r.status == "ok", _texte(r)
    assert not any("Skonto" in t and "passt nicht" in t for t in _texte(r))
    # maschinenlesbares Skonto (Profil/CSV): Basis ist der ganze Rechnungsbetrag nach dem Abzug
    r.zahlung.skonto = [SkontoStufe(14, D("2.00"))]
    x = cii.erzeugen(r).decode()
    assert "#SKONTO#TAGE=14#PROZENT=2.00#" in x and "BASISBETRAG" not in x
    assert "<ram:DuePayableAmount>461.72</ram:DuePayableAmount>" in x


def test_skonto_vom_brutto_vor_abzug_wird_gemeldet(k):
    s, _ = _sitzung(k, "ML-26-5019", positionen=POS_EIN_SATZ, bg23=False,
                    abzuege=[("abzgl. 3 % Rabatt", D("12.00"), D("19"))], bg20=("abzgl.",),
                    skonto="Zahlbar bis 19.11.2026 mit 2 % Skonto (EUR 9,52), bis 05.12.2026 ohne Abzug.")
    r = s.rechnung()
    assert any("Skonto 2 %" in t and "passt nicht" in t for t in _texte(r)), _texte(r)


# ---------------------------------------------------------------- Vorlage und Nur-PDF
def _nur_pdf(k, s, nr, **kw):
    pdf, soll = rechnung_pdf(k.eingang, nr, **kw)
    r, grund = pdferkennung.nur_pdf(pdf, pdferkennung.zeilen_aus(adapter_pdf.seiten_lesen(pdf)), [s.profil], k)
    assert r is not None, grund
    rechnen.berechnen(r)
    return r, soll


def _gelernt(k, nr, **kw):
    s, _ = _sitzung(k, nr, **kw)
    erg, v = s.speichern(k.pfad_datei)
    assert erg.status == "ok", erg.hinweise
    v["statistik"]["folge_treffer"] = 1
    pdferkennung.vorlage_speichern(v, s.profil)
    s.profil["pdf_erkennung"] = {"nur_pdf": True, "nur_pdf_ab": 1}
    return s, v


def test_vorlage_merkt_sich_die_summenblock_felder_und_nur_pdf_liest_sie(k):
    abz = [("abzgl. Rabatt (19 % USt)", D("20.00"), D("19"))]
    s, v = _gelernt(k, "ML-26-5021", abzuege=abz, bg20=("abzgl.",))
    assert v["felder"]["BG-23"]["typ"] == "steuerzeilen" and v["felder"]["BG-20"]["typ"] == "abschlag"
    pos = [("Fachbuch Zerspanungstechnik", D("2"), D("50.00"), D("7")),
           ("Messschieber digital 150 mm", D("3"), D("100.00"), D("19")),
           ("Schulung Messtechnik vor Ort", D("2"), D("100.00"), D("19"))]
    r, soll = _nur_pdf(k, s, "ML-26-5022", positionen=pos, abzuege=[("abzgl. Rabatt (19 % USt)", D("15.00"), D("19"))])
    assert r.status == "ok", _texte(r)
    assert (r.summen.abschlaege, r.summen.netto, r.summen.brutto) == (D("15.00"), soll["netto"], soll["brutto"])
    assert r.rechenweg == "block"
    # Bewertung: die Summenblock-Felder zählen als richtig gelesen (Zähler läuft weiter)
    _t, _n, je = pdferkennung.bewerten(v, r, pdferkennung.zeilen_aus(adapter_pdf.seiten_lesen(
        k.eingang / "ML-26-5022.pdf")), D(0))
    assert je["BG-23"] and je["BG-20"]


def test_nur_pdf_mit_falscher_ust_zeile_geht_nach_zu_pruefen(k):
    s, _ = _gelernt(k, "ML-26-5023")
    r, _ = _nur_pdf(k, s, "ML-26-5024", steuerzeile_falsch=D("-0.01"))
    assert r.status == "pruefen"
    assert any("USt 19 %" in t for t in _texte(r, "pruefen")), _texte(r)


def test_nur_pdf_mit_rabatt_ohne_satz_nur_durch_ust_zeilen_eindeutig(k):
    s, _ = _gelernt(k, "ML-26-5025", abzuege=[("abzgl. Rabatt", D("20.00"), D("19"))], bg20=("abzgl.",))
    r, soll = _nur_pdf(k, s, "ML-26-5026", abzuege=[("abzgl. Rabatt", D("30.00"), D("7"))])
    assert r.status == "ok", _texte(r)
    assert r.zu_abschlaege[0].steuer.satz == D("7") and r.summen.brutto == soll["brutto"]


# ---------------------------------------------------------------- Prüfwerkzeuge (offline)
@pytest.mark.validierung
@pytest.mark.skipif(not KOSIT_DA, reason="Prüfwerkzeuge nicht vorhanden")
def test_xml_mit_summenblock_ist_kosit_gueltig(k, tmp_path):
    faelle = [
        ("ML-26-5031", {}),
        ("ML-26-5032", dict(positionen=POS_EIN_SATZ, bg23=False, abzuege=[("abzgl. 3 % Rabatt", D("12.00"), D("19"))],
                            bg20=("abzgl.",))),
        ("ML-26-5033", dict(positionen=POS_EIN_SATZ, bg23=False, zuschlaege=[("Fracht", D("8.50"), D("19"))],
                            bg21=("Fracht",))),
        ("ML-26-5034", dict(abzuege=[("abzgl. Rabatt", D("20.00"), D("19"))], bg20=("abzgl.",),
                            zuschlaege=[("Fracht (7 % USt)", D("4.90"), D("7"))], bg21=("Fracht",))),
    ]
    xmls = []
    for nr, kw in faelle:
        s, _ = _sitzung(k, nr, **kw)
        r = s.rechnung()
        assert r.status == "ok", (nr, _texte(r))
        x = tmp_path / f"{nr}.xml"
        x.write_bytes(cii.erzeugen(r))
        xmls.append(x)
    for erg in validierung.kosit(xmls):
        assert erg.gueltig and not erg.fehler, erg
        assert all("CII-SR-475" in w for w in erg.warnungen), erg.warnungen


@pytest.mark.validierung
@pytest.mark.skipif(not KOSIT_DA, reason="Prüfwerkzeuge nicht vorhanden")
def test_erzeugte_pdf_besteht_mustang_verapdf_und_kosit(k):
    s, _ = _sitzung(k, "ML-26-5041", abzuege=[("abzgl. Rabatt (19 % USt)", D("20.00"), D("19"))], bg20=("abzgl.",),
                    zuschlaege=[("Fracht", D("6.00"), D("19"))], bg21=("Fracht",))
    erg, _v = s.speichern(k.pfad_datei)
    assert erg.status == "ok", erg.hinweise
    pdf = next(Path(d) for d in erg.dateien if str(d).endswith(".pdf"))
    for e in validierung.pruefen([pdf]):
        assert e.gueltig and not e.fehler, e
        assert all("CII-SR-475" in w for w in e.warnungen), e.warnungen
