# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S6: PDF-Anlernen – Zusatzfelder frei wählen, Feldrahmen, überlappende Rahmen (Kern, ohne Qt).

Fiktive Belege aus ``beispiele/industrie`` (Normteile Brückner GmbH, erzeugt mit erzeuge_beispiele.py)."""

import shutil
from decimal import Decimal
from pathlib import Path

import pytest
import yaml

from fakturafalter import adapter_pdf, anlernen, cii, konfig, pdferkennung, rechnen

IND = Path(__file__).resolve().parents[1] / "beispiele" / "industrie"

# Lage auf NB-26-1001 (pt): Vorbemerkung, „Ihre Bestellung: B-4500“, Rechnungsbetrag
R_BEMERKUNG = (48, 240, 280, 252)
R_BESTELLZEILE = (345, 170, 550, 184)
R_BESTELLNR = (505, 170, 550, 186)
R_ZAHLBETRAG = (505, 419, 550, 430)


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


def sitzung(k, nr="NB-26-1001"):
    return anlernen.Sitzung(shutil.copy(IND / "eingang" / f"{nr}.pdf", k.eingang), k)


def _mit_zusatz(s):
    s.zusatzfeld_hinzufuegen("BT-22")
    s.bereich_setzen("BT-22", 0, *R_BEMERKUNG)
    s.zusatzfeld_hinzufuegen("BT-14")
    s.bereich_setzen("BT-14", 0, *R_BESTELLZEILE)
    s.zusatzfeld_hinzufuegen("BT-115")
    s.bereich_setzen("BT-115", 0, *R_ZAHLBETRAG)
    for f in s.fehlende():
        s.bestaetigen(f)
    return s


# ---------------------------------------------------------------- S6.1 Zusatzfelder
def test_s61_vorher_kein_weg_fuer_zusatzfelder():
    """Beleg des Befunds: die festen Felder kennen weder Bemerkung noch Auftrags-/Zahlbetrag."""
    assert not {"BT-22", "BT-14", "BT-115"} & set(anlernen.FELDER)
    assert {"BT-22", "BT-14", "BT-115", "BT-113", "BT-11", "BT-12", "BT-75"} <= set(anlernen.ZUSATZFELDER)
    assert all(not p for _n, _t, p in anlernen.ZUSATZFELDER.values())  # alle freiwillig
    gruppiert = [f for _g, fs in anlernen.ZUSATZ_GRUPPEN for f in fs]
    assert sorted(gruppiert) == sorted(anlernen.ZUSATZFELDER)


def test_s61_zusatzfeld_bis_ins_xml(k):
    s = _mit_zusatz(sitzung(k))
    assert s.werte["BT-22"].wert == "Wir liefern Ihnen zu unseren Verkaufs- und Lieferbedingungen"
    assert s.werte["BT-115"].wert == "1.075,28" and s.werte["BT-115"].status == "erkannt"
    assert s.fertig()
    r = s.rechnung()
    assert r.bemerkungen == [("Wir liefern Ihnen zu unseren Verkaufs- und Lieferbedingungen", "")]
    assert r.referenzen.auftrag == "B-4500"
    assert r.kontrolle["BT-115"] == Decimal("1075.28")  # Zahlbetrag wird exakt gegengeprüft
    x = cii.erzeugen(r).decode()
    assert "Wir liefern Ihnen zu unseren Verkaufs- und Lieferbedingungen" in x
    assert "<ram:SellerOrderReferencedDocument>" in x and "B-4500</ram:IssuerAssignedID>" in x


def test_s61_vorlage_lernt_und_liest_zusatzfelder(k):
    s = _mit_zusatz(sitzung(k))
    erg, v = s.speichern(k.pfad_datei)
    assert erg.status == "ok", erg.hinweise
    for f, r in (("BT-22", R_BEMERKUNG), ("BT-14", R_BESTELLZEILE), ("BT-115", R_ZAHLBETRAG)):
        assert v["felder"][f]["lage"] == "bereich" and v["felder"][f]["rahmen"] == list(r)
    assert v["felder"]["BT-115"]["typ"] == "betrag"
    # nächste Rechnung im Assistenten: Zusatzfelder sind da, mit Rahmen (wandert mit der Beschriftung)
    s2 = sitzung(k, "NB-26-1003")
    assert s2.zusatz == ["BT-14", "BT-115", "BT-22"]
    assert s2.werte["BT-14"].wert == "B-4534"
    assert s2.werte["BT-115"].status == "erkannt" and s2.werte["BT-115"].bereich
    # ohne Assistent (Nur PDF)
    v["statistik"]["folge_treffer"] = 1
    pdferkennung.vorlage_speichern(v, s.profil)
    s.profil["pdf_erkennung"] = {"nur_pdf": True, "nur_pdf_ab": 1}
    pdf = IND / "eingang" / "NB-26-1002.pdf"
    r, grund = pdferkennung.nur_pdf(pdf, pdferkennung.zeilen_aus(adapter_pdf.seiten_lesen(pdf)), [s.profil], k)
    assert r is not None, grund
    assert r.status == "ok", [str(h) for h in r.hinweise]
    assert r.referenzen.auftrag == "B-4517" and r.bestellnummer == "B-4517"
    assert r.bemerkungen and r.bemerkungen[0][0].startswith("Wir liefern Ihnen")
    rechnen.berechnen(r)
    assert r.kontrolle["BT-115"] == r.summen.zahlbar == Decimal("676.52")
    assert r.status == "ok", [str(h) for h in r.hinweise]


def test_s61_klick_und_eingabe_ergeben_rahmen(k):
    s = sitzung(k)
    s.zusatzfeld_hinzufuegen("BT-16")
    (w,) = [w for w in s.woerter(0) if w.t == "B-4500"]
    text, ws = s.wort_an(0, (w.x0 + w.x1) / 2, w.top + 2)
    vs = s.setzen("BT-16", text, ws)
    assert vs.status == "erkannt" and vs.bereich[0] == 0
    x0, top, x1, bottom = vs.bereich[1]
    assert x0 < w.x0 and x1 > w.x1 and top < w.top and bottom > w.bottom
    vs = s.setzen("BT-16", "LS-irgendwas")  # nicht in der PDF: gilt nur hier, kein Rahmen
    assert vs.bereich is None and vs.hinweis == anlernen.ZUSATZ_NUR_HIER
    with pytest.raises(ValueError):
        s.zusatzfeld_hinzufuegen("BT-1")  # festes Feld ist kein Zusatzfeld


def test_s61_entfernen_und_pflicht_bleibt(k):
    s = _mit_zusatz(sitzung(k))
    erg, v = s.speichern(k.pfad_datei)
    assert "BT-22" in v["felder"]
    s2 = sitzung(k, "NB-26-1002")
    assert "BT-22" in s2.zusatz
    s2.zusatzfeld_entfernen("BT-22")
    assert "BT-22" not in s2.werte and "BT-22" not in s2.zusatz
    s2.rahmen_entfernen("BT-14")  # optional: leer, aus der Vorlage
    assert s2.werte["BT-14"].status == "fehlt" and s2.werte["BT-14"].bereich is None
    s2.rahmen_entfernen("BT-1")  # Pflicht bleibt Pflicht
    assert "BT-1" in s2.fehlende() and not s2.fertig()
    s2.bestaetigen("BT-1")
    s2.setzen("BT-1", "NB-26-1002")
    for f in s2.fehlende():
        s2.bestaetigen(f)
    erg, v2 = s2.speichern(k.pfad_datei)
    assert erg.status == "ok", erg.hinweise
    assert "BT-22" not in v2["felder"] and "BT-14" not in v2["felder"] and "BT-115" in v2["felder"]
    assert "BT-1" in v2["felder"]


# ---------------------------------------------------------------- S6.4 alte und beschädigte Vorlagen
KAPUTT = {
    "ohne_rahmen": {"lage": "bereich", "seite": 0},
    "rahmen_kurz": {"lage": "bereich", "seite": 0, "rahmen": [1, 2]},
    "rahmen_text": {"lage": "bereich", "seite": 0, "rahmen": "oben links"},
    "rahmen_verdreht": {"lage": "bereich", "seite": 0, "rahmen": [280, 240, 48, 252]},
    "anker_ohne_position": {"lage": "bereich", "seite": 0, "rahmen": list(R_BEMERKUNG), "anker": ["Wir"]},
    "keine_regel": "bereich",
    "seite_text": {"lage": "bereich", "seite": "eins", "rahmen": list(R_BEMERKUNG)},
    "unbekannte_lage": {"lage": "kreis", "seite": 0},
}


def test_s64_mitgelieferte_alte_vorlagen_gueltig():
    """Ältere Vorlagen (mitgeliefert, vor S6 angelernt) gelten unverändert: keine Regel wird beanstandet."""
    dateien = sorted((IND.parent / "steuerfaelle" / "angelernt").glob("*.yaml"))
    assert len(dateien) == 3
    for p in dateien:
        v = yaml.safe_load(p.read_text(encoding="utf-8"))
        assert v["felder"]
        assert {f: pdferkennung.regel_fehler(r) for f, r in v["felder"].items() if pdferkennung.regel_fehler(r)} == {}


@pytest.mark.parametrize("art", list(KAPUTT))
def test_s64_beschaedigte_regel_klarer_hinweis_statt_absturz(k, art):
    s = _mit_zusatz(sitzung(k))
    erg, v = s.speichern(k.pfad_datei)
    v["felder"]["BT-22"] = KAPUTT[art]
    v["statistik"]["folge_treffer"] = 1
    datei = pdferkennung.vorlage_speichern(v, s.profil)
    s.profil["pdf_erkennung"] = {"nur_pdf": True, "nur_pdf_ab": 1}
    # Assistent: kein Absturz; Feld steht da, mit klarem Hinweis; die übrigen Felder lesen weiter
    s2 = sitzung(k, "NB-26-1003")
    assert "BT-22" in s2.zusatz and s2.werte["BT-22"].wert == ""
    assert s2.werte["BT-22"].hinweis == anlernen.REGEL_NEU_SETZEN
    assert [f for f, _t in s2.vorlage_beschaedigt] == ["BT-22"]
    assert s2.werte["BT-14"].wert == "B-4534"
    # Nur PDF: kein Absturz, Rechnung zur Prüfung mit Hinweis auf das Feld
    pdf = IND / "eingang" / "NB-26-1002.pdf"
    r, grund = pdferkennung.nur_pdf(pdf, pdferkennung.zeilen_aus(adapter_pdf.seiten_lesen(pdf)), [s.profil], k)
    assert r is not None, grund
    h = [x for x in r.hinweise if x.feld == "BT-22"]
    assert len(h) == 1 and h[0].stufe == "pruefen" and "Bemerkung zur Rechnung" in h[0].text
    assert "neu setzen" in h[0].text and r.status == "pruefen"
    assert r.bestellnummer == "B-4517"
    # die Datei bleibt, wie sie war: erneutes Speichern schreibt die beschädigte Regel unverändert zurück
    (v2,) = pdferkennung.vorlagen_laden(s.profil)
    pdferkennung.vorlage_speichern(v2, s.profil)
    assert yaml.safe_load(datei.read_text(encoding="utf-8"))["felder"]["BT-22"] == KAPUTT[art]


def test_s64_neu_gesetzt_ersetzt_beschaedigte_regel(k):
    s = _mit_zusatz(sitzung(k))
    erg, v = s.speichern(k.pfad_datei)
    v["felder"]["BT-22"] = KAPUTT["rahmen_kurz"]
    datei = pdferkennung.vorlage_speichern(v, s.profil)
    s2 = sitzung(k, "NB-26-1003")
    s2.bereich_setzen("BT-22", 0, *R_BEMERKUNG)
    assert s2.werte["BT-22"].wert.startswith("Wir liefern Ihnen") and not s2.werte["BT-22"].hinweis
    for f in s2.fehlende():
        s2.bestaetigen(f)
    erg2, v2 = s2.speichern(k.pfad_datei)
    assert erg2.status == "ok", erg2.hinweise
    roh = yaml.safe_load(datei.read_text(encoding="utf-8"))["felder"]["BT-22"]
    assert roh["lage"] == "bereich" and pdferkennung.regel_fehler(roh) is None


# ---------------------------------------------------------------- S6-Nachtrag: Rahmen liest bei Wertfeldern nur den Wert
# Zeilen auf NB-26-1001 (pt), jeweils Beschriftung links und Wert rechts im selben Rahmen
R_NR_ZEILE = (345, 131, 550, 145)  # „Rechnung Nr.: NB-26-1001“
R_DATUM_ZEILE = (345, 145, 550, 159)  # „Rechnungsdatum: 05.10.2026“
R_LIEFER_ZEILE = (345, 159, 550, 173)  # „Lieferdatum: 04.10.2026“
R_BRUTTO_ZEILE = (375, 421, 550, 435)  # „Rechnungsbetrag EUR 1.075,28“
R_ZAHLBAR = (48, 469, 220, 483)  # „Zahlbar innerhalb 30 Tagen ohne Abzug.“


@pytest.mark.parametrize(
    "feld, rahmen, wert",
    [
        ("BT-1", R_NR_ZEILE, "NB-26-1001"),
        ("BT-2", R_DATUM_ZEILE, "05.10.2026"),
        ("leistung", R_LIEFER_ZEILE, "04.10.2026"),
        ("BT-112", R_BRUTTO_ZEILE, "1.075,28"),
        ("BT-13", R_BESTELLZEILE, "B-4500"),
        ("BT-14", R_BESTELLZEILE, "B-4500"),
        ("BT-115", R_BRUTTO_ZEILE, "1.075,28"),
        # Freitext behält den ganzen Text
        ("BT-22", R_BEMERKUNG, "Wir liefern Ihnen zu unseren Verkaufs- und Lieferbedingungen"),
        ("BT-20", R_ZAHLBAR, "Zahlbar innerhalb 30 Tagen ohne Abzug."),
    ],
)
def test_s6n_rahmen_liest_nur_den_wert(k, feld, rahmen, wert):
    s = sitzung(k)
    if feld in anlernen.ZUSATZFELDER:
        s.zusatzfeld_hinzufuegen(feld)
    vs = s.bereich_setzen(feld, 0, *rahmen)
    assert vs.wert == wert and vs.status == "erkannt"
    assert " ".join(w.t for w in vs.woerter).rstrip(":") == wert  # markiert nur den Wert
    assert vs.bereich == (0, rahmen)  # der Rahmen bleibt, wie gezogen


@pytest.mark.parametrize(
    "feld, text, wert",
    [
        ("BT-31", "USt-IdNr. DE290319664", "DE290319664"),
        ("BT-32", "St.-Nr. 126/5743/0815", "126/5743/0815"),
        ("BT-84", "IBAN DE34 0000 0000 0071 1008", "DE34 0000 0000 0071 1008"),
        ("kundennummer", "Kunden-Nr.: 10 442", "10 442"),
        ("BT-12", "Vertrag Nr. V-2026-07", "V-2026-07"),
        ("BT-18", "Objekt: Halle Nord", "Halle Nord"),  # ohne Ziffer: nur bis zum Doppelpunkt
        ("BT-2", "Datum 5. Oktober 2026", "5. Oktober 2026"),
        ("leistung", "Leistungszeitraum 01.10.2026 – 31.10.2026", "01.10.2026 – 31.10.2026"),
        ("leistung", "Oktober 2026", "Oktober 2026"),  # Monat gehört zum Wert
        ("BT-109", "Warenwert netto 903,60", "903,60"),
        ("BT-109", "903,60 EUR", "903,60 EUR"),  # nach dem Wert bleibt alles
        ("BT-22", "Hinweis: bitte Lieferschein 4711 beachten", "Hinweis: bitte Lieferschein 4711 beachten"),
        ("BT-47", "HRB 12345 Amtsgericht Wuppertal", "HRB 12345 Amtsgericht Wuppertal"),
        ("BT-1", "NB-26-1001", "NB-26-1001"),
    ],
)
def test_s6n_beschriftung_abtrennen_je_feldtyp(feld, text, wert):
    ws = [pdferkennung.Wort(t, 10.0 * i, 10.0 * i + 8, 0.0, 0, 9.0) for i, t in enumerate(text.split())]
    f = "BG-14" if feld == "leistung" else feld
    assert " ".join(w.t for w in pdferkennung.wert_ohne_beschriftung(f, ws)) == wert


def test_s6n_vorlage_liest_nur_den_wert(k):
    """Gelernt mit Rahmen um Beschriftung + Wert: die nächste Rechnung (Assistent und Nur PDF) liest nur den Wert."""
    s = sitzung(k)
    s.zusatzfeld_hinzufuegen("BT-14")
    s.bereich_setzen("BT-14", 0, *R_BESTELLZEILE)
    s.bereich_setzen("BT-13", 0, *R_BESTELLZEILE)
    for f in s.fehlende():
        s.bestaetigen(f)
    erg, v = s.speichern(k.pfad_datei)
    assert erg.status == "ok", erg.hinweise
    s2 = sitzung(k, "NB-26-1003")
    assert s2.werte["BT-14"].wert == "B-4534" and s2.werte["BT-13"].wert == "B-4534"
    v["statistik"]["folge_treffer"] = 1
    pdferkennung.vorlage_speichern(v, s.profil)
    s.profil["pdf_erkennung"] = {"nur_pdf": True, "nur_pdf_ab": 1}
    pdf = IND / "eingang" / "NB-26-1002.pdf"
    r, grund = pdferkennung.nur_pdf(pdf, pdferkennung.zeilen_aus(adapter_pdf.seiten_lesen(pdf)), [s.profil], k)
    assert r is not None, grund
    assert r.referenzen.auftrag == "B-4517" and r.bestellnummer == "B-4517"
