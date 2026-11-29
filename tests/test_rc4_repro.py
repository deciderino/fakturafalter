# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc4-Reproduktionen (Befunde 1-3). Nur Ist-Zustand rc3, fiktive Daten. Der Test dokumentiert den Fehler (Ist);
nach dem Fix kippt er (dann umdrehen)."""

from decimal import Decimal as D

from fakturafalter import rechnen

from .test_rc3_csv_still import KOPF, ZEILE, _assistent, _lesen, _schreiben, _texte

FOLGE_UEBERTRAG = ";;;;;;;Übertrag;2;Stück;0,01;19 %;"


def test_b1_uebertrag_mit_menge_und_preis_wird_summenzeile(tmp_path, konfig):
    pfad = _schreiben(tmp_path, KOPF + "\n" + ZEILE + "\n" + FOLGE_UEBERTRAG + "\n")
    _f, _z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    print(len(r.positionen), r.nummer, [(h.stufe, h.text) for h in r.hinweise])
    assert len(r.positionen) == 1  # IST rc3 (Soll: 2 Positionen)
    assert not _texte(r, "pruefen") and not _texte(r, "fehler")  # IST: still ok
    assert any("Summen- oder Seitenzeile" in t for t in _texte(r, "info"))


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
    print(r.status, r.rechenweg, [(h.stufe, h.text) for h in r.hinweise if h.stufe in ("pruefen", "fehler")])
    assert r.status == "pruefen"  # IST rc3; Soll: ok (Block genuegt)
    assert any("USt-Betrag je Zeile fehlt in 1 Zeile(n) mit 19 %" in h.text for h in r.hinweise)


def test_b3_vergleich_nur_block_ok(konfig, tmp_path):
    r = _b3(konfig, tmp_path, ("", "", ""))
    assert r.status == "ok" and r.rechenweg == "block"


def test_b3_alle_zeilensteuern_plus_block_ok(konfig, tmp_path):
    r = _b3(konfig, tmp_path, ("24,51", "9,31", "3,49"))
    print(r.status, r.rechenweg, [(h.stufe, h.text) for h in r.hinweise if h.stufe in ("pruefen", "fehler")])


# ---- Befund 1, Varianten: was mit Summen/Kontrollwerten passiert und weitere stille Verluste
K2 = KOPF + ";Positionsbetrag"


def test_b1_mit_netto_und_brutto_der_quelle_schlaegt_die_pruefung_an(tmp_path, konfig):
    # Wären „Summe netto/brutto“ geliefert worden, hätte die exakte Gegenprüfung angeschlagen (Zu prüfen).
    # Der gemeldete Export lieferte nur „Summe USt“ – 15,02 × 19 % = 2,8538 → 2,85 passt auch ohne die zweite Position.
    pfad = _schreiben(tmp_path, KOPF + ";Summe netto;Summe brutto\n" + ZEILE + ";15,02;17,87\n" + FOLGE_UEBERTRAG + ";;\n")
    _f, _z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert len(r.positionen) == 1 and r.status == "pruefen"
    assert any("15.02 ≠ 15.00" in t for t in _texte(r, "pruefen"))


def test_b1_nur_ust_geliefert_bleibt_ok_obwohl_position_fehlt(tmp_path, konfig):
    pfad = _schreiben(tmp_path, KOPF + "\n" + ZEILE + "\n" + FOLGE_UEBERTRAG + "\n")
    _f, _z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert r.summen.brutto == D("17.85") and r.status == "ok"  # Soll mit 2 Positionen: 17,87


def test_b1_betragszeile_ohne_menge_und_preis_verschwindet_still(tmp_path, konfig):
    # Zeile (nur Satz/Betrag, kein Text) mit Positionsbetrag 5,00, aber ohne Menge/Preis:
    # wird Kommentar bzw. (ohne Text) übersprungen; der Betrag geht verloren, höchstens ein Info. Die gelieferte USt (3,42) passt zu den Restpositionen.
    for mitte in (";;;;;;;;;;;19 %;;5,00", ";;;;;;;;;;;;;5,00"):
        pfad = _schreiben(tmp_path, K2 + "\n" + ZEILE.replace("2,85", "3,42") + ";15,00\n" + mitte
                          + "\n;;;;;;;Mutter M6;2;Stück;1,50;19 %;;3,00\n", name=f"b{len(mitte)}.csv")
        _f, _z, p = _assistent(pfad)
        (r,) = _lesen(pfad, p, konfig)
        assert len(r.positionen) == 2 and r.summen.netto == D("18.00") and r.status == "ok", (mitte, _texte(r))


# ---- Befund 2: Kodierung
def test_b2_a_akut_in_windows1252_wird_als_cp850_gelesen():
    from fakturafalter import werte
    t, kod = werte.dekodieren("Novák GmbH".encode("cp1252"))
    assert (t, kod) == ("Novßk GmbH", "cp850")  # IST rc3
    t, kod = werte.dekodieren("Café á".encode("cp1252"))
    assert kod == "cp850"  # IST rc3 (é + á)
    t, kod = werte.dekodieren("Žižka a Šmíd".encode("cp1252"))
    assert kod == "cp850"  # IST rc3 (Ž = 0x8E gilt als DOS-Ä)


def test_b2_ende_zu_ende_kundenname_novßk_status_ok(tmp_path, konfig):
    pfad = tmp_path / "n.csv"
    pfad.write_bytes((KOPF + "\n" + ZEILE.replace("Beispiel Handel GmbH", "Novák GmbH").replace("Stück", "Stk") + "\n").replace("Straße", "Strasse").encode("cp1252"))
    _f, _z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert r.kaeufer.name == "Novßk GmbH" and r.status == "ok"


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


def test_b_anzahlung_in_zweiter_zeile_geht_verloren(tmp_path, konfig):
    r, z = _csv(tmp_path, konfig, KB, ZB1.format(a=""), ZB2.format(a="50,00"))
    assert z["BT-113"] == "Anzahlung"
    s = r.summen
    assert (s.netto, s.ust, s.brutto) == (D("100.00"), D("19.00"), D("119.00"))
    assert s.vorausbezahlt == 0 and s.zahlbar == D("119.00") and r.status == "ok"  # IST rc3; Soll 69,00
    assert 'DuePayableAmount>119.00' in cii.erzeugen(r).decode()


def test_b_widerspruechliche_anzahlung_je_zeile_nimmt_die_erste(tmp_path, konfig):
    r, _z = _csv(tmp_path, konfig, KB, ZB1.format(a="30,00"), ZB2.format(a="50,00"))
    assert r.summen.vorausbezahlt == D("30.00") and r.status == "ok"  # IST: still die erste; Soll Zu prüfen


def test_b_gleiche_anzahlung_in_jeder_zeile_zaehlt_einmal(tmp_path, konfig):
    r, _z = _csv(tmp_path, konfig, KB, ZB1.format(a="50,00"), ZB2.format(a="50,00"))
    assert r.summen.vorausbezahlt == D("50.00") and r.summen.zahlbar == D("69.00") and r.status == "ok"


# ---- D: Vorzeichen der Anzahlung
@pytest.mark.parametrize("wert", ["-10,00", "10,00"])
def test_d_negative_anzahlung_wird_positiv(tmp_path, konfig, wert):
    r, _z = _csv(tmp_path, konfig, KB, ZB1.format(a=wert), ZB2.format(a=wert), name=f"d{wert}.csv")
    assert r.summen.vorausbezahlt == D("10.00") and r.summen.zahlbar == D("109.00") and r.status == "ok"  # IST


# ---- E: Fälligkeitsdatum als Spalte
def test_e_faelligkeitsdatum_spalte_hat_kein_ziel(tmp_path, konfig):
    kopf = KB + ";Fälligkeitsdatum"
    r, z = _csv(tmp_path, konfig, kopf, ZB1.format(a="") + ";18.12.2026", ZB2.format(a="") + ";18.12.2026")
    assert "Fälligkeitsdatum" not in z.values()  # kein Vorschlag
    assert not [f for f, *_r in ce.FELDER if f == "BT-9"]  # kein Feld BT-9 im Katalog (nur Zahlungsziel in Tagen)
    assert str(r.zahlung.faellig) == "2026-10-16" and r.zahlung.ziel_tage == 14 and r.status == "ok"  # IST (Profil: 14 Tage)


# ---- G: Zuordnungsvorschlag netto/brutto
@pytest.mark.parametrize("netto, brutto", [("Rechnungsbetrag netto", "Rechnungsbetrag brutto"),
                                           ("Gesamtbetrag netto", "Gesamtbetrag brutto"),
                                           ("Rechnungsbetrag (netto)", "Rechnungsbetrag (brutto)")])
def test_g_nettospalte_wird_als_brutto_vorgeschlagen(netto, brutto):
    z = ce.spalten_vorschlagen(["Rechnungsnummer", netto, brutto])
    assert z.get("BT-112") == netto and "BT-109" not in z  # IST rc3: Nettospalte als BT-112, BT-109 leer


_G_PAARE = [("Rechnungsbetrag netto", "Rechnungsbetrag brutto"), ("Gesamtbetrag netto", "Gesamtbetrag brutto"),
            ("Rechnungsbetrag (netto)", "Rechnungsbetrag (brutto)"), ("Nettobetrag", "Bruttobetrag"),
            ("Betrag netto", "Betrag brutto"), ("Rechnungssumme netto", "Rechnungssumme brutto"),
            ("Summe netto", "Summe brutto")]


@pytest.mark.parametrize("netto, brutto", [
    pytest.param(n, b, marks=pytest.mark.xfail(strict=True, reason="rc4: Spaltenvorschlag netto/brutto (Befund G)"))
    if n != "Summe netto" else (n, b) for n, b in _G_PAARE])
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
    assert pdferkennung.belegart_code("RECHNUNGSKORREKTUR") == "380"
    assert r.art == "380" and r.status == "ok"  # IST rc3: gelesen, aber „Korrektur“ wird nie erkannt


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
    assert s.vorausbezahlt == 0 and s.zahlbar == D("119.00") and r.status == "ok"  # IST rc3; Soll 69,00
    # Ursache: „Anzahlung“ steht nicht in kopf_muss_gleich_sein, Folgezeilen werden für sie nie gelesen
    prof = yaml.safe_load((DATEN / "csv" / "test-RE-2026-9011.yaml").read_text(encoding="utf-8"))
    assert "Anzahlung" not in prof["aufbau"]["kopf_muss_gleich_sein"]


def test_z_d_csv_9012_vorzeichen_der_anzahlung(konfig):
    r = _csv_review(9012, konfig)
    assert "BT-115" not in r.kontrolle  # keine Zahlbetrag-Quelle
    assert r.summen.vorausbezahlt == D("10.00") and r.summen.zahlbar == D("109.00") and r.status == "ok"  # IST


def test_z_e_csv_9013_faelligkeitsdatum(konfig):
    r = _csv_review(9013, konfig)
    assert str(r.zahlung.faellig) == "2026-11-16" and r.zahlung.ziel_tage == 14 and r.status == "ok"  # IST; Spalte: 18.12.2026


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


def test_z_a_pdf_summe_516_87_wird_515_87(tmp_path, caplog):
    with caplog.at_level("INFO"):
        r = _pdf_review("summe.pdf", tmp_path)
    # Ursache: pdferkennung.summen_schiedsrichter (~L4154) ersetzt den gelesenen Wert durch eine Summenzeile
    assert any("Bruttosumme rechnerisch gewählt: 515.87 statt 516.87" in m for m in caplog.messages)
    assert r.summen.brutto == D("515.87") and r.kontrolle["BT-112"] == D("515.87")
    assert r.status == "ok" and any("rechnerisch gewählt" in t for t in _texte(r, "info"))
    x = cii.erzeugen(r).decode()
    assert "GrandTotalAmount>515.87" in x and "516.87" not in x


def test_z_c_pdf_anzahlung_ohne_rahmen(tmp_path):
    r = _pdf_review("anzahlung.pdf", tmp_path)
    assert r.summen.vorausbezahlt == 0 and r.summen.zahlbar == D("515.87") and r.status == "ok"  # IST; gedruckt 415,87
    x = cii.erzeugen(r).decode()
    assert "DuePayableAmount>515.87" in x and "415.87" not in x


def test_z_f_pdf_rechnungskorrektur(tmp_path):
    r = _pdf_review("korrektur.pdf", tmp_path)
    assert r.art == "380" and r.status == "ok"  # IST rc3
    assert "BT-3" not in pdferkennung.vorlagen_laden({"profil": "normteile"})[0]["felder"]
    assert "TypeCode>380<" in cii.erzeugen(r).decode()
