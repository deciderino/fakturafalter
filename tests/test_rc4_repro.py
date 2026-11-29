# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc4-Reproduktionen (Befunde 1-3). Nur Ist-Zustand rc3, fiktive Daten. Der Test dokumentiert den Fehler (Ist);
nach dem Fix kippt er (dann umdrehen)."""

from decimal import Decimal as D

from fakturafalter import rechnen

from .test_rc3_csv_still import KOPF, ZEILE, _assistent, _lesen, _schreiben, _texte

FOLGE_UEBERTRAG = ";;;;;;;Übertrag;2;Stück;0,01;19 %;"


def test_b1_uebertrag_mit_menge_und_preis_ist_position(tmp_path, konfig):
    pfad = _schreiben(tmp_path, KOPF + "\n" + ZEILE + "\n" + FOLGE_UEBERTRAG + "\n")
    _f, _z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert len(r.positionen) == 2  # rc4: Befund 1 behoben (rc3: 1 Position, still 17,85 €)
    assert r.summen.brutto == D("17.87")
    assert not _texte(r, "fehler")


# ---- Befund 3: vollständiger Steuerblock + eine USt je Zeile
def _b3(konfig, tmp_path, zeilen_ust):
    import yaml
    from fakturafalter import adapter_csv
    from .conftest import BEISPIELE
    text = (BEISPIELE / "beispiel-satzart-steuerblock.csv").read_text(encoding="utf-8")
    text = text.split("\n#Summen")[0] + "\n"
    text = text.replace("Satzart;Artikel;Menge;Einheit;Einzelpreis;USt-Satz", "Satzart;Artikel;Menge;Einheit;Einzelpreis;USt-Satz;USt-Zeile")
    for zeile, u in zip(("129,00;19", "49,00;19", "24,90;7"), zeilen_ust):
        text = text.replace(zeile + "\n", f"{zeile};{u}\n")
    pfad = tmp_path / "beispiel-satzart-steuerblock.csv"
    pfad.write_text(text, encoding="utf-8")
    p = yaml.safe_load((BEISPIELE / "profil-beispiel-satzart-steuerblock.yaml").read_text(encoding="utf-8"))
    p["_basis"] = BEISPIELE
    pos = p["bloecke"][1]
    pos["kopfzeile"] = pos["kopfzeile"] + ["USt-Zeile"]
    pos["felder"]["ust_position"] = {"spalte": "USt-Zeile", "typ": "zahl", "optional": True, "position": 7}
    (r,) = adapter_csv.lesen(pfad, p, konfig)
    rechnen.berechnen(r)
    return r


def test_b3_block_plus_eine_zeilensteuer(konfig, tmp_path):
    r = _b3(konfig, tmp_path, ("24,51", "", ""))
    assert r.status == "ok" and r.rechenweg == "block", [(h.stufe, h.text) for h in r.hinweise]
    assert any("geprüft wird gegen den Steuerblock" in h.text for h in r.hinweise)
    assert r.summen.ust == D("37.31")


def test_b3_vergleich_nur_block_ok(konfig, tmp_path):
    r = _b3(konfig, tmp_path, ("", "", ""))
    assert r.status == "ok" and r.rechenweg == "block"


def test_b3_alle_zeilensteuern_plus_block_ok(konfig, tmp_path):
    r = _b3(konfig, tmp_path, ("24,51", "9,31", "3,49"))
    assert r.status == "ok" and r.rechenweg == "block", [(h.stufe, h.text) for h in r.hinweise]


def test_b3_block_plus_falsche_zeilensteuer_geht_nach_zu_pruefen(konfig, tmp_path):
    r = _b3(konfig, tmp_path, ("24,50", "", ""))  # 129,00 x 19 % = 24,51
    assert r.status == "pruefen"
    assert any("USt-Betrag einer Zeile laut Quelle 24.50" in h.text for h in r.hinweise), _texte(r)


def test_b3_zeilensteuer_kleiner_als_block_aber_summe_zu_gross(konfig, tmp_path):
    # drei Zeilen liefern zusammen mehr als der Block: Zu prüfen
    r = _b3(konfig, tmp_path, ("24,51", "9,31", "9,99"))
    assert r.status == "pruefen"


# ---- Befund 1, Varianten: was mit Summen/Kontrollwerten passiert und weitere stille Verluste
K2 = KOPF + ";Positionsbetrag"


def test_b1_mit_netto_und_brutto_der_quelle_passt_jetzt(tmp_path, konfig):
    # Mit Übertrag als Position stimmen Netto 15,02 und Brutto 17,87 der Quelle (rc3: Zu prüfen wegen 15,02 ≠ 15,00).
    pfad = _schreiben(tmp_path, KOPF + ";Summe netto;Summe brutto\n" + ZEILE + ";15,02;17,87\n" + FOLGE_UEBERTRAG + ";;\n")
    _f, _z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert len(r.positionen) == 2 and r.status == "ok"


def test_b1_betragszeile_ohne_menge_und_preis_geht_nach_zu_pruefen(tmp_path, konfig):
    # Zeile (nur Satz/Betrag, mit oder ohne Text) mit Positionsbetrag 5,00, aber ohne Menge/Preis: bleibt Position und
    # geht nach „Zu prüfen“ (rc3: still verloren, Status ok).
    for mitte in (";;;;;;;;;;;19 %;;5,00", ";;;;;;;;;;;;;5,00"):
        pfad = _schreiben(tmp_path, K2 + "\n" + ZEILE.replace("2,85", "3,42") + ";15,00\n" + mitte
                          + "\n;;;;;;;Mutter M6;2;Stück;1,50;19 %;;3,00\n", name=f"b{len(mitte)}.csv")
        _f, _z, p = _assistent(pfad)
        (r,) = _lesen(pfad, p, konfig)
        assert len(r.positionen) == 3 and r.status == "pruefen", (mitte, _texte(r))


# ---- Befund 2: Kodierung (rc4 behoben; ausführlich in test_rc4_kodierung.py)
def test_b2_a_akut_in_windows1252_bleibt_windows1252():
    from fakturafalter import werte
    assert werte.dekodieren("Novák GmbH".encode("cp1252")) == ("Novák GmbH", "cp1252")
    assert werte.dekodieren("Café á".encode("cp1252"))[1] == "cp1252"
    assert werte.dekodieren("Žižka a Šmíd".encode("cp1252"))[1] == "cp1252"


def test_b2_ende_zu_ende_kundenname_novak_status_ok(tmp_path, konfig):
    pfad = tmp_path / "n.csv"
    pfad.write_bytes((KOPF + "\n" + ZEILE.replace("Beispiel Handel GmbH", "Novák GmbH").replace("Stück", "Stk") + "\n").replace("Straße", "Strasse").encode("cp1252"))
    _f, _z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert r.kaeufer.name == "Novák GmbH" and r.status == "ok"


# =====================================================================================================
# Zweite Runde (t260u): Fälle A–G aus dem Review. Wieder nur Ist-Zustand rc3 (Tests grün = Fehler belegt);
# Soll-Tests stehen als xfail(strict). PDF-Fälle: Layout von beispiele/industrie, Summenblock/Titel austauschbar.
# =====================================================================================================
import importlib.util
import shutil
import sys
from pathlib import Path

import pytest
import yaml

from fakturafalter import adapter_csv, adapter_pdf, anlernen, cii, konfig as konfig_modul, pdferkennung
from fakturafalter import csv_einrichtung as ce

IND = Path(__file__).resolve().parents[1] / "beispiele" / "industrie"


@pytest.fixture
def k(tmp_path):
    roh = yaml.safe_load((IND / "konfiguration-nur-pdf.yaml").read_text(encoding="utf-8"))
    roh["arbeitsordner"] = str(tmp_path / "lauf")
    pfad = tmp_path / "konfiguration.yaml"
    pfad.write_text(yaml.safe_dump(roh, allow_unicode=True), encoding="utf-8")
    kf = konfig_modul.lade_konfig(pfad)
    kf.ordner_anlegen()
    kf.pfad_datei = pfad
    return kf


def _industrie_modul():
    """beispiele/industrie/erzeuge_beispiele.py mit austauschbarem Titel und Summenblock (Layout bleibt identisch)."""
    q = (IND / "erzeuge_beispiele.py").read_text(encoding="utf-8")
    q = q.replace('b.t(50, 222, "RECHNUNG", 15, fett=True)', "b.t(50, 222, TITEL, 15, fett=True)")
    i = q.index("    for lab, w, fett in [(\"Warenwert netto\"")
    j = q.index(":\n", i) + 2
    q = q[:i] + "    for lab, w, fett in SUMMEN(r, brutto):\n" + q[j:]
    assert "SUMMEN(r, brutto)" in q and "TITEL" in q
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader("eb_ind", loader=None))
    mod.__file__ = str(IND / "erzeuge_beispiele.py")
    sys.modules["eb_ind"] = mod
    exec(compile(q, mod.__file__, "exec"), mod.__dict__)
    return mod

EBI = _industrie_modul()

def zeichnen(pfad, pos, summen, titel="RECHNUNG"):
    """pos: [(Artikelnr, Text, Menge, Preis)], summen: Funktion (r, brutto) -> [(Etikett, Wert, fett)]."""
    from datetime import date
    EBI.TITEL, EBI.SUMMEN = titel, summen
    ps = [EBI.Pos(nr, t, D(m), "Stk", D(pr), 1) for nr, t, m, pr in pos]
    r = EBI.Rechnung("NB-26-1001", date(2026, 10, 5), date(2026, 10, 4), EBI.KUNDEN[0], "B-4500", ps)
    EBI.zeichnen(r, pfad)
    return r


def _de(d):
    return EBI.de(d)


def _summen_normal(r, b):
    return [("Warenwert netto", _de(r.netto), False), ("zzgl. 19 % USt", _de(r.ust), False),
            ("Rechnungsbetrag EUR", _de(b), True)]


def lernen(k):
    s = anlernen.Sitzung(shutil.copy(IND / "eingang" / "NB-26-1001.pdf", k.eingang), k)
    for f in s.fehlende():
        s.bestaetigen(f)
    erg, v = s.speichern(k.pfad_datei)
    v["statistik"]["folge_treffer"] = 1
    pdferkennung.vorlage_speichern(v, s.profil)
    s.profil["pdf_erkennung"] = {"nur_pdf": True, "nur_pdf_ab": 1}
    return s.profil


def nur_pdf(k, prof, pdf):
    r, grund = pdferkennung.nur_pdf(pdf, pdferkennung.zeilen_aus(adapter_pdf.seiten_lesen(pdf)), [prof], k)
    assert r is not None, grund
    rechnen.berechnen(r)
    return r


def nur_pdf(k, prof, pdf):
    r, grund = pdferkennung.nur_pdf(pdf, pdferkennung.zeilen_aus(adapter_pdf.seiten_lesen(pdf)), [prof], k)
    assert r is not None, grund
    rechnen.berechnen(r)
    return r


POS1 = [("100-0830", "Sechskantschraube", 1, "433.50")]  # 433,50 netto + 82,37 USt = 515,87 brutto


# ---- B: CSV, Anzahlung nur in der zweiten Zeile
KB = ("Rechnungsnummer;Rechnungsdatum;Leistungsdatum;Kundenname;Straße;PLZ;Ort;Bezeichnung;Menge;Einheit;Einzelpreis;"
      "Steuersatz;Summe USt;Anzahlung")
ZB1 = "RE-2026-9001;02.10.2026;01.10.2026;Beispiel Handel GmbH;Beispielweg 5;12345;Musterstadt;Schraube M6;10;Stück;6,00;19 %;19,00;{a}"
ZB2 = "RE-2026-9001;02.10.2026;01.10.2026;Beispiel Handel GmbH;Beispielweg 5;12345;Musterstadt;Mutter M6;10;Stück;4,00;19 %;19,00;{a}"


def _csv(tmp_path, konfig, kopf, *zeilen, name="x.csv"):
    pfad = _schreiben(tmp_path, kopf + "\n" + "\n".join(zeilen) + "\n", name)
    _f, z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    return r, z


def test_b_anzahlung_in_zweiter_zeile_zaehlt(tmp_path, konfig):
    r, z = _csv(tmp_path, konfig, KB, ZB1.format(a=""), ZB2.format(a="50,00"))
    assert z["BT-113"] == "Anzahlung"
    s = r.summen
    assert (s.netto, s.ust, s.brutto) == (D("100.00"), D("19.00"), D("119.00"))
    assert s.vorausbezahlt == D("50.00") and s.zahlbar == D("69.00") and r.status == "ok"  # rc4 (Fall B)
    assert 'DuePayableAmount>69.00' in cii.erzeugen(r).decode()
    assert any("Kopfwert „Anzahlung“ steht erst in Zeile 3" in h.text for h in r.hinweise if h.stufe == "info")


def test_b_widerspruechliche_anzahlung_je_zeile_geht_nach_zu_pruefen(tmp_path, konfig):
    r, _z = _csv(tmp_path, konfig, KB, ZB1.format(a="30,00"), ZB2.format(a="50,00"))
    assert r.status == "pruefen"  # rc4: zwei verschiedene Werte -> Zu prüfen (rc3: still die erste)
    assert any("Kopfwert „Anzahlung“ weicht innerhalb der Rechnung ab (50.00 statt 30.00)" in h.text for h in r.hinweise)


def test_b_gleiche_anzahlung_in_jeder_zeile_zaehlt_einmal(tmp_path, konfig):
    r, _z = _csv(tmp_path, konfig, KB, ZB1.format(a="50,00"), ZB2.format(a="50,00"))
    assert r.summen.vorausbezahlt == D("50.00") and r.summen.zahlbar == D("69.00") and r.status == "ok"


# ---- D: Vorzeichen der Anzahlung
@pytest.mark.parametrize("wert", ["-10,00", "10,00"])
def test_d_negative_anzahlung_geht_nach_zu_pruefen(tmp_path, konfig, wert):
    r, _z = _csv(tmp_path, konfig, KB, ZB1.format(a=wert), ZB2.format(a=wert), name=f"d{wert}.csv")
    if wert.startswith("-"):  # rc4 (Fall D, Q11): nie still umdrehen
        assert r.status == "pruefen" and any("Vorzeichen unklar" in h.text for h in r.hinweise)
    else:
        assert r.summen.vorausbezahlt == D("10.00") and r.summen.zahlbar == D("109.00") and r.status == "ok"


# ---- E: Fälligkeitsdatum als Spalte
def test_e_faelligkeitsdatum_spalte_hat_ein_ziel(tmp_path, konfig):
    """rc4 (Fall E, Skizze 5/Q13): „Fälligkeitsdatum“ ist ein Feld des Katalogs (BT-9), wird vorgeschlagen und hat
    Vorrang vor den Profil-Tagen (rc3: kein Feld, die Spalte blieb ohne Hinweis unzugeordnet, es galten 14 Tage)."""
    kopf = KB + ";Fälligkeitsdatum"
    r, z = _csv(tmp_path, konfig, kopf, ZB1.format(a="") + ";18.12.2026", ZB2.format(a="") + ";18.12.2026")
    assert z.get("BT-9") == "Fälligkeitsdatum"
    assert [f for f, *_r in ce.FELDER if f == "BT-9"]
    assert str(r.zahlung.faellig) == "2026-12-18" and r.status == "ok"
    assert any("Vorrang vor dem Zahlungsziel" in h.text for h in r.hinweise if h.stufe == "info")


# ---- G: Zuordnungsvorschlag netto/brutto (rc4 behoben, siehe unten)
_G_PAARE = [("Rechnungsbetrag netto", "Rechnungsbetrag brutto"), ("Gesamtbetrag netto", "Gesamtbetrag brutto"),
            ("Rechnungsbetrag (netto)", "Rechnungsbetrag (brutto)"), ("Nettobetrag", "Bruttobetrag"),
            ("Betrag netto", "Betrag brutto"), ("Rechnungssumme netto", "Rechnungssumme brutto"),
            ("Summe netto", "Summe brutto")]


@pytest.mark.parametrize("netto, brutto", [
    (n, b) for n, b in _G_PAARE])  # rc4: Fall G behoben (vorher xfail(strict) für alle außer „Summe netto“)
def test_g_soll_netto_ist_bt109_brutto_ist_bt112(netto, brutto):
    for kopf in (["Rechnungsnummer", netto, brutto], ["Rechnungsnummer", brutto, netto]):
        z = ce.spalten_vorschlagen(kopf)
        assert (z.get("BT-109"), z.get("BT-112")) == (netto, brutto), (kopf, z)


def test_f_pdf_titel_im_rahmen_korrektur_wird_380(k, tmp_path):
    s = anlernen.Sitzung(shutil.copy(IND / "eingang" / "NB-26-1001.pdf", k.eingang), k)
    s.bereich_setzen("BT-3", 0, 48, 220, 200, 242)  # Titel „RECHNUNG“ als freiwilliger Rahmen
    for f in s.fehlende():
        s.bestaetigen(f)
    erg, v = s.speichern(k.pfad_datei)
    assert "BT-3" in v["felder"]
    v["statistik"]["folge_treffer"] = 1
    pdferkennung.vorlage_speichern(v, s.profil)
    s.profil["pdf_erkennung"] = {"nur_pdf": True, "nur_pdf_ab": 1}
    pdf = tmp_path / "f2.pdf"
    zeichnen(pdf, POS1, _summen_normal, titel="RECHNUNGSKORREKTUR")
    r = nur_pdf(k, s.profil, pdf)
    assert pdferkennung.belegart_code("RECHNUNGSKORREKTUR") == "unklar"  # rc4 (Fall F): 380/381 oder „unklar“
    assert r.status == "pruefen" and any("Belegart unklar" in t for t in _texte(r, "pruefen"))  # rc3: still 380


# ---- Die Fälle des Reviews mit den mitgelieferten (minimierten, fiktiven) Dateien aus tests/daten_rc4
DATEN = Path(__file__).parent / "daten_rc4"


def _csv_review(nr, konfig):
    prof = yaml.safe_load((DATEN / "csv" / f"test-RE-2026-{nr}.yaml").read_text(encoding="utf-8"))
    prof["_basis"] = DATEN / "csv"
    (r,) = adapter_csv.lesen(DATEN / "csv" / f"RE-2026-{nr}.csv", prof, konfig)
    rechnen.berechnen(r)
    return r


def test_z_b_csv_9011_anzahlung_zweite_zeile(konfig):
    r = _csv_review(9011, konfig)
    s = r.summen
    assert (s.netto, s.ust, s.brutto) == (D("100.00"), D("19.00"), D("119.00"))
    assert s.vorausbezahlt == D("50.00") and s.zahlbar == D("69.00") and r.status == "ok"  # rc4 (Fall B)
    # Ursache war: „Anzahlung“ steht nicht in kopf_muss_gleich_sein, Folgezeilen wurden für sie nie gelesen
    prof = yaml.safe_load((DATEN / "csv" / "test-RE-2026-9011.yaml").read_text(encoding="utf-8"))
    assert "Anzahlung" not in prof["aufbau"]["kopf_muss_gleich_sein"]


def test_z_d_csv_9012_vorzeichen_der_anzahlung(konfig):
    r = _csv_review(9012, konfig)
    assert "BT-115" not in r.kontrolle  # keine Zahlbetrag-Quelle
    assert r.status == "pruefen" and any("Anzahlung −10,00: Vorzeichen unklar" in h.text for h in r.hinweise)  # rc4 (Fall D)


def test_z_e_csv_9013_altes_profil_ohne_zuordnung_bleibt_unveraendert(konfig):
    """Ein vor rc4 angelegtes Profil kennt BT-9 nicht: die Spalte bleibt ungenutzt, es gelten die Profil-Tage."""
    r = _csv_review(9013, konfig)
    assert str(r.zahlung.faellig) == "2026-11-16" and r.zahlung.ziel_tage == 14 and r.status == "ok"


def test_z_e_csv_9013_mit_zuordnung_gilt_das_datum_der_quelle(konfig):
    prof = yaml.safe_load((DATEN / "csv" / "test-RE-2026-9013.yaml").read_text(encoding="utf-8"))
    prof["_basis"] = DATEN / "csv"
    prof["felder"]["kopf"]["BT-9"] = {"spalte": "Fälligkeitsdatum", "typ": "datum", "optional": True}
    (r,) = adapter_csv.lesen(DATEN / "csv" / "RE-2026-9013.csv", prof, konfig)
    rechnen.berechnen(r)
    assert str(r.zahlung.faellig) == "2026-12-18" and r.zahlung.ziel_tage == 46 and r.status == "ok"
    assert "18.12.2026" in r.zahlung.bedingungen  # Zahlungstext aus dem Datum statt „14 Tagen“
    assert 'format="102">20261218<' in cii.erzeugen(r).decode()


def _pdf_review(datei, tmp_path, caplog=None):
    ziel = tmp_path / "arbeit"
    shutil.copytree(DATEN / "pdf", ziel)
    shutil.copytree(DATEN / "pdf" / "vorlage", tmp_path / "angelernt")  # conftest legt die Ablage dorthin
    kf = konfig_modul.lade_konfig(ziel / "konfiguration.yaml")
    kf.ordner_anlegen()
    prof = yaml.safe_load((ziel / "profil-normteile.yaml").read_text(encoding="utf-8"))
    prof["_basis"] = ziel
    pdf = ziel / datei
    r, grund = pdferkennung.nur_pdf(pdf, pdferkennung.zeilen_aus(adapter_pdf.seiten_lesen(pdf)), [prof], kf)
    assert r is not None, grund
    rechnen.berechnen(r)
    return r


def test_z_a_pdf_summe_516_87_bleibt_stehen_und_geht_nach_zu_pruefen(tmp_path, caplog):
    """Fall A (rc4): Der Rahmen hat 516,87 richtig gelesen. Der Schiedsrichter darf den gelesenen Wert nicht mehr durch eine
    Summenzeile ersetzen; er bleibt Sollwert, die Positionen ergeben 515,87 -> Zu prüfen mit beiden Werten und dem Gegenkandidaten."""
    with caplog.at_level("INFO"):
        r = _pdf_review("summe.pdf", tmp_path)
    assert not any("rechnerisch gewählt" in m for m in caplog.messages)
    assert r.kontrolle["BT-112"] == D("516.87")  # gelesen, nicht ersetzt
    assert r.summen.brutto == D("515.87")  # die Positionen
    assert r.status == "pruefen"
    pruef = " ".join(_texte(r, "pruefen"))
    assert "516" in pruef and "515" in pruef
    assert not any("rechnerisch gewählt" in t for t in _texte(r, "info"))


def test_z_c_pdf_anzahlung_ohne_rahmen(tmp_path):
    r = _pdf_review("anzahlung.pdf", tmp_path)
    # rc4 (Fall C): „Anzahlung EUR 100,00“ und „Offener Zahlbetrag EUR 415,87“ stehen im Druck, kein Rahmen liest sie
    assert r.summen.vorausbezahlt == 0 and r.summen.zahlbar == D("515.87") and r.status == "pruefen"
    pruef = _texte(r, "pruefen")
    assert any("Anzahlung EUR 100,00" in t and "Layout-Kontrolle" in t for t in pruef), pruef
    assert any("Offener Zahlbetrag EUR 415,87" in t and "Zahlbetrag 515,87" in t for t in pruef), pruef


def test_z_f_pdf_rechnungskorrektur(tmp_path):
    r = _pdf_review("korrektur.pdf", tmp_path)
    # rc4 (Fall F, Q8): kein Rahmen für den Titel in der Vorlage, aber die Layout-Kontrolle sieht „Rechnungskorrektur“
    assert "BT-3" not in pdferkennung.vorlagen_laden({"profil": "normteile"})[0]["felder"]
    assert r.status == "pruefen"
    assert any("Layout-Kontrolle" in t and "korrektur" in t.lower() for t in _texte(r, "pruefen")), _texte(r, "pruefen")


@pytest.mark.parametrize("name", ["Rechnungsbetrag netto", "Gesamtbetrag (netto)", "Betrag netto", "Zahlbetrag netto"])
def test_g_nettospalte_allein_nie_brutto_oder_zahlbetrag(name):
    z = ce.spalten_vorschlagen(["Rechnungsnummer", name])
    assert z.get("BT-112") != name and z.get("BT-115") != name
