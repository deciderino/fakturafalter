# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S2 (Paket A): stille CSV-Fehler. Je Punkt erst der rote Fall (vor dem Fix belegt), dann das richtige
Verhalten. Echter Weg: format_erkennen -> spalten_vorschlagen -> profil_bauen -> adapter_csv.lesen. Alle Daten
fiktiv."""

from decimal import Decimal as D
from pathlib import Path

import pytest

from fakturafalter import adapter_csv, rechnen, werte
from fakturafalter import csv_einrichtung as ce

KOPF = "Rechnungsnummer;Rechnungsdatum;Leistungsdatum;Kundenname;Straße;PLZ;Ort;Bezeichnung;Menge;Einheit;Einzelpreis;Steuersatz;Summe USt"
ZEILE = "RE-2026-8001;02.10.2026;01.10.2026;Beispiel Handel GmbH;Beispielweg 5;12345;Musterstadt;Schraube M6;10;Stück;1,50;19 %;2,85"


def _schreiben(tmp_path: Path, text: str, name: str = "a.csv", kodierung: str = "utf-8") -> Path:
    p = tmp_path / name
    p.write_bytes(text.encode(kodierung))
    return p


def _assistent(pfad: Path, **kw):
    """Wie der Assistent: Format erkennen, Spalten vorschlagen, Profil bauen."""
    fmt = ce.format_erkennen(pfad, **kw)
    z = ce.spalten_vorschlagen(fmt.kopf, fmt.zeilen)
    st = ce.steuer_vorschlag(ce.spalte(fmt, z["steuer"])) if z.get("steuer") else {}
    eh = ce.einheiten_vorschlag(ce.spalte(fmt, z["BT-130"])) if z.get("BT-130") else {}
    return fmt, z, ce.profil_bauen("t", pfad, fmt, z, st, eh)


def _lesen(pfad: Path, profil: dict, konfig):
    rs = adapter_csv.lesen(pfad, profil, konfig)
    for r in rs:
        rechnen.berechnen(r)
    return rs


def _texte(r, stufe=None):
    return [h.text for h in r.hinweise if stufe is None or h.stufe == stufe]


# ------------------------------------------------------------------ A1 Bruttopreis als Netto
@pytest.mark.parametrize("name", ["Preis brutto", "Einzelpreis brutto", "Einzelpreis (brutto)", "Preis inkl. MwSt",
                                  "Einzelpreis inkl. USt", "Price incl. VAT", "Positionsbetrag brutto"])
def test_a1_brutto_spalte_nie_als_nettofeld_vorgeschlagen(name):
    # vor rc3: „Preis brutto“ -> BT-146 (Einzelpreis netto), still falsche Beträge
    z = ce.spalten_vorschlagen(["Rechnungsnummer", "Bezeichnung", name])
    assert not {f for f in ce.NETTOFELDER if z.get(f) == name}, z


def test_a1_nettospalte_gewinnt_neben_bruttospalte():
    z = ce.spalten_vorschlagen(["Rechnungsnummer", "Preis brutto", "Preis netto"])
    assert z["BT-146"] == "Preis netto"


def test_a1_bt_nummer_im_kopf_bleibt_wille_des_nutzers():
    assert ce.spalten_vorschlagen(["Einzelpreis brutto (BT-146)"])["BT-146"] == "Einzelpreis brutto (BT-146)"


def test_a1_warnung_bei_bruttospalte_auf_nettofeld():
    assert ce.brutto_spalten({"BT-146": "Preis inkl. MwSt"}) == ["Preis inkl. MwSt"]
    assert ce.brutto_spalten({"gesamtpreis_position": "Betrag brutto"}) == ["Betrag brutto"]
    assert ce.brutto_spalten({"BT-146": "Einzelpreis", "BT-148": "Bruttopreis"}) == []  # Listenpreis neben Netto
    assert ce.brutto_spalten({"BT-148": "Bruttopreis"}) == ["Bruttopreis"]  # einziger Preis
    assert ce.brutto_spalten({"BT-146": "Einzelpreis", "BT-112": "Summe brutto"}) == []
    assert "Umsatzsteuer" in ce.BRUTTO_WARNUNG.format(spalte="Preis brutto")


def test_a1_ust_aus_der_quelle_faengt_bruttopreis_ab(tmp_path, konfig):
    """Wird eine Bruttospalte trotzdem als Netto zugeordnet, passt die Umsatzsteuer der Quelle nicht: Prüfen."""
    text = KOPF.replace("Einzelpreis", "Preis brutto") + "\n" + ZEILE.replace(";1,50;", ";1,79;") + "\n"
    pfad = _schreiben(tmp_path, text.replace(";2,85", ";2,85"))
    fmt, z, _p = _assistent(pfad)
    assert "BT-146" not in z
    z["BT-146"] = "Preis brutto"
    p = ce.profil_bauen("t", pfad, fmt, z, ce.steuer_vorschlag(ce.spalte(fmt, z["steuer"])), {"Stück": "H87"})
    (r,) = _lesen(pfad, p, konfig)
    assert r.status == "pruefen", r.hinweise


# ------------------------------------------------------------------ A2 Doppelte Spaltennamen
DOPPELT_KOPF = KOPF + ";Einzelpreis"
DOPPELT_ZEILE = ZEILE + ";99,99"


def test_a2_eindeutige_namen():
    from fakturafalter.werte import doppelte_namen, eindeutige_namen

    assert eindeutige_namen(["Preis", " Preis ", "", "", "Preis"]) == ["Preis", "Preis (2)", "", "", "Preis (3)"]
    assert eindeutige_namen(["Preis", "Preis (2)", "Preis"]) == ["Preis", "Preis (2)", "Preis (3)"]
    assert doppelte_namen(["A", "B", "A", "", ""]) == ["A"]


def test_a2_assistent_und_reader_meinen_dieselbe_spalte(tmp_path, konfig):
    # vor rc3: Vorschau zeigte 1,50 (erste Spalte), gerechnet wurde mit 99,99 (letzte Spalte) – still
    pfad = _schreiben(tmp_path, DOPPELT_KOPF + "\n" + DOPPELT_ZEILE + "\n")
    fmt, z, p = _assistent(pfad)
    assert fmt.kopf[-1] == "Einzelpreis (2)"
    assert z["BT-146"] == "Einzelpreis" and ce.spalte(fmt, "Einzelpreis") == ["1,50"]
    (r,) = _lesen(pfad, p, konfig)
    assert r.positionen[0].einzelpreis == D("1.50")
    assert r.status == "ok", r.hinweise


def test_a2_zweite_spalte_waehlbar(tmp_path, konfig):
    pfad = _schreiben(tmp_path, DOPPELT_KOPF + "\n" + DOPPELT_ZEILE.replace(";2,85;", ";189,98;") + "\n")
    fmt, z, _p = _assistent(pfad)
    z["BT-146"] = "Einzelpreis (2)"
    p = ce.profil_bauen("t", pfad, fmt, z, ce.steuer_vorschlag(ce.spalte(fmt, z["steuer"])), {"Stück": "H87"})
    assert adapter_csv.profil_passt(pfad, p)
    (r,) = _lesen(pfad, p, konfig)
    assert r.positionen[0].einzelpreis == D("99.99") and r.status == "ok", r.hinweise


def test_a2_altes_profil_mit_doppeltem_namen_prueft(tmp_path, konfig):
    """Ein Profil aus rc2 kennt „Einzelpreis (2)“ nicht: damals las der Reader die letzte Spalte. Jetzt nicht still
    die erste, sondern Prüfen mit klarer Meldung."""
    pfad = _schreiben(tmp_path, DOPPELT_KOPF + "\n" + DOPPELT_ZEILE + "\n")
    _fmt, _z, p = _assistent(pfad)
    p["datei"].pop("spalten")
    (r,) = _lesen(pfad, p, konfig)
    assert r.status == "pruefen"
    assert any("„Einzelpreis“ kommt in der Datei mehrfach vor" in t for t in _texte(r, "pruefen"))


def test_a2_doppelte_unbenutzte_spalte_stoert_nicht(tmp_path, konfig):
    pfad = _schreiben(tmp_path, KOPF + ";Intern;Intern\n" + ZEILE + ";a;b\n")
    _fmt, _z, p = _assistent(pfad)
    p["datei"].pop("spalten")
    (r,) = _lesen(pfad, p, konfig)
    assert r.status == "ok", r.hinweise


def test_a2_blockmodus_doppelter_name_nur_ueber_spaltennummer():
    from fakturafalter.csv_bloecke import _feld_aus_zeile, zeile_zu_row

    row = zeile_zu_row(["Schraube", "1,50", "99,99"], ["Bezeichnung", "Preis", "Preis"])
    assert "Preis" not in row  # vor rc3: „Preis“ = 99,99 (letzte Spalte), auch wenn Spalte 2 gewählt war
    assert _feld_aus_zeile(row, {"spalte": "Preis", "position": 2}) == (2, "1,50")
    assert _feld_aus_zeile(row, {"spalte": "Preis", "position": 3}) == (3, "99,99")
    assert _feld_aus_zeile(row, {"spalte": "Preis"}) == ("Preis", None)  # ohne Nummer: „Spalte fehlt“
    assert zeile_zu_row(["a"], ["Bezeichnung"])["Bezeichnung"] == "a"


# ------------------------------------------------------------------ Standardformat: „Zuschlag Prozent“ zweimal
STD_KOPF = (KOPF + ";Zuschlag Prozent;Zuschlaggrund Position;Fracht;Zuschlag Prozent;Zuschlaggrund")


@pytest.mark.parametrize(("pos", "beleg", "netto", "ust"), [
    ("10 %", "", "110.00", "20,90"),    # vor rc3: Positionszuschlag still verloren (beide lasen die letzte Spalte)
    ("", "5 %", "105.00", "19,95"),     # Belegzuschlag
    ("10 %", "5 %", "115.50", "21,95"),  # beide: 110,00 + 5 % = 115,50
])
def test_standardformat_zuschlag_position_und_beleg_getrennt(tmp_path, konfig, pos, beleg, netto, ust):
    from fakturafalter import csv_standard

    zeile = (ZEILE.replace(";10;Stück;1,50;19 %;2,85", f";1;Stück;100,00;19 %;{ust}")
             + f";{pos};Eilzuschlag;;{beleg};{'Mindermenge' if beleg else ''}")
    pfad = _schreiben(tmp_path, STD_KOPF + "\n" + zeile + "\n")
    (r,) = _lesen(pfad, csv_standard.profil(), konfig)
    assert r.summen.netto == D(netto), r.hinweise
    assert r.status == "ok", r.hinweise
    assert not any("mehrfach" in t for t in _texte(r))


# ------------------------------------------------------------------ A3 US-Datum
def _datei_datum(tmp_path, *daten):
    zeilen = [ZEILE.replace("02.10.2026;01.10.2026", f"{d};{d}").replace("8001", f"80{i:02d}")
              for i, d in enumerate(daten)]
    return _schreiben(tmp_path, KOPF + "\n" + "\n".join(zeilen) + "\n")


def test_a3_schraegstrich_ohne_klaerenden_wert_ist_mehrdeutig(tmp_path):
    # vor rc3: still 10.02.2026, obwohl 02.10.2026 gemeint sein kann; kein Hinweis
    fmt = ce.format_erkennen(_datei_datum(tmp_path, "10/02/2026"))
    assert fmt.datum == "%d/%m/%Y"
    assert ce.datum_mehrdeutig(fmt)
    roh, d = ce.datum_beispiel(fmt)
    assert (roh, d.day, d.month) == ("10/02/2026", 10, 2)


def test_a3_us_datum_erkannt_wenn_tag_ueber_12(tmp_path, konfig):
    pfad = _datei_datum(tmp_path, "10/02/2026", "02/25/2026")
    fmt, _z, p = _assistent(pfad)
    assert fmt.datum == "%m/%d/%Y" and not ce.datum_mehrdeutig(fmt)
    r1, r2 = _lesen(pfad, p, konfig)
    assert (r1.datum.day, r1.datum.month, r2.datum.day, r2.datum.month) == (2, 10, 25, 2)


def test_a3_europaeisch_eindeutig_kein_hinweis(tmp_path):
    fmt = ce.format_erkennen(_datei_datum(tmp_path, "25/02/2026", "10/02/2026"))
    assert fmt.datum == "%d/%m/%Y" and not ce.datum_mehrdeutig(fmt)
    assert not ce.datum_mehrdeutig(ce.format_erkennen(_datei_datum(tmp_path, "05/05/2026")))  # Tag = Monat
    assert not ce.datum_mehrdeutig(ce.format_erkennen(_datei_datum(tmp_path, "02.10.2026")))


# ------------------------------------------------------------------ A4 PLZ ohne führende Null
def _plz_xlsx(tmp_path, plz, zahlformat=None):
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(KOPF.split(";"))
    werte = ZEILE.split(";")
    werte[5] = plz
    ws.append(werte)
    if zahlformat:
        ws["F2"].number_format = zahlformat
    p = tmp_path / "plz.xlsx"
    wb.save(p)
    return p


def test_a4_xlsx_format_00000_behaelt_null(tmp_path, konfig):
    # vor rc3: Zelle 1067 mit Format „00000“ (angezeigt 01067) wurde still „1067“
    pfad = _plz_xlsx(tmp_path, 1067, "00000")
    fmt, _z, p = _assistent(pfad)
    assert ce.spalte(fmt, "PLZ") == ["01067"]
    (r,) = _lesen(pfad, p, konfig)
    assert r.kaeufer.anschrift.plz == "01067"
    assert not any("führender Null" in t for t in _texte(r))  # Datei war schon richtig


def test_a4_vierstellige_plz_in_de_ergaenzt_mit_hinweis(tmp_path, konfig):
    pfad = _plz_xlsx(tmp_path, 1067)  # Zahl ohne Format
    _fmt, _z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert r.kaeufer.anschrift.plz == "01067" and r.status == "ok", r.hinweise
    assert any("PLZ „1067“ mit führender Null ergänzt: 01067" in t for t in _texte(r, "info"))


@pytest.mark.parametrize(("land", "plz", "soll"), [("DE", "1067", "01067"), ("AT", "1010", "1010"),
                                                   ("CH", "8001", "8001"), ("DE", "12345", "12345")])
def test_a4_nur_deutschland_wird_aufgefuellt(tmp_path, konfig, land, plz, soll):
    text = KOPF + ";Land\n" + ZEILE.replace(";12345;", f";{plz};") + f";{land}\n"
    pfad = _schreiben(tmp_path, text)
    _fmt, _z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert r.kaeufer.anschrift.plz == soll


def test_a4_ods_angezeigte_nullen_bleiben():
    from lxml import etree

    from fakturafalter import tabellen

    ns = ('xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
          'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
          'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"')
    zelle = etree.fromstring(f'<table:table-cell {ns} office:value-type="float" office:value="1067">'
                             "<text:p>01067</text:p></table:table-cell>")
    assert tabellen._ods_zelle(zelle).wert == "01067"
    zahl = etree.fromstring(f'<table:table-cell {ns} office:value-type="float" office:value="10.5">'
                            "<text:p>10,50</text:p></table:table-cell>")
    assert tabellen._ods_zelle(zahl).wert == D("10.5")


# ------------------------------------------------------------------ A5 Fehlvorschläge und fehlende Synonyme
@pytest.mark.parametrize("name, feld", [
    # vor rc3 falsch: Artikelname -> Artikelnummer, Leistung -> Lieferdatum, Rechnungsempfänger -> Rechnungsnummer
    ("Artikelname", "BT-153"), ("Artikeltext", "BT-153"), ("Leistung", "BT-153"),
    ("Leistungsbeschreibung", "BT-153"), ("Rechnungsempfänger", "BT-44"), ("Rechnung an", "BT-44"),
    ("Debitor Name", "BT-44"), ("Rechnungsbetrag", "BT-112"),
    # vor rc3 gar nicht erkannt
    ("Stückpreis", "BT-146"), ("VK-Preis", "BT-146"), ("Netto-Einzelpreis", "BT-146"), ("Stundensatz", "BT-146"),
    ("E-Preis", "BT-146"), ("Produkt", "BT-153"), ("Produktname", "BT-153"), ("Ware", "BT-153"),
    ("Item", "BT-153"), ("Fakturadatum", "BT-2"), ("Ausstellungsdatum", "BT-2"), ("USt-Schlüssel", "steuer"),
    ("Tax rate", "steuer"), ("Einh.", "BT-130"), ("Stückzahl", "BT-129"), ("Billing Name", "BT-44"),
    ("Auftraggeber", "BT-44"), ("Faktura-Nr", "BT-1"), ("Re-Nummer", "BT-1"), ("Endbetrag", "BT-112"),
    ("Zahlbetrag", "BT-115"), ("USt-Betrag", "ust_position"),
])
def test_a5_vorschlag(name, feld):
    z = ce.spalten_vorschlagen([name])
    assert z == {feld: name}


@pytest.mark.parametrize("name", ["Netto", "Gesamt", "Rechnungstext", "Artikelbezeichnung"])
def test_a5_kein_falscher_wortanfang(name):
    z = ce.spalten_vorschlagen([name])
    assert z.get("BT-1") != name and z.get("BT-155") != name and z.get("BT-72") != name


def test_a5_bisherige_namen_bleiben():
    kopf = KOPF.split(";")
    z = ce.spalten_vorschlagen(kopf)
    assert z["BT-1"] == "Rechnungsnummer" and z["BT-72"] == "Leistungsdatum" and z["BT-153"] == "Bezeichnung"
    assert z["BT-44"] == "Kundenname" and z["BT-146"] == "Einzelpreis" and z["steuer"] == "Steuersatz"
    unsicher: set[str] = set()
    ce.spalten_vorschlagen(kopf, unsicher=unsicher)
    assert not unsicher  # eindeutige Namen: nichts gelb


def test_a5_unsicher_bei_wortanfang_und_mehrdeutigem_namen():
    unsicher: set[str] = set()
    z = ce.spalten_vorschlagen(["Nr", "Kunde", "Bezeichnung", "Preis netto", "Menge"], unsicher=unsicher)
    assert z["BT-1"] == "Nr" and z["BT-146"] == "Preis netto"
    assert unsicher == {"Nr", "Kunde", "Preis netto"}


def test_a5_umsatzsteuer_mit_betraegen_ist_steuerbetrag(tmp_path, konfig):
    # „Umsatzsteuer“ mit 2,85 ist der Betrag der Zeile; mit 19 der Satz
    unsicher: set[str] = set()
    z = ce.spalten_vorschlagen(["Umsatzsteuer"], [["2,85"], ["0,70"]], unsicher=unsicher)
    assert z == {"ust_position": "Umsatzsteuer"} and unsicher == {"Umsatzsteuer"}
    assert ce.spalten_vorschlagen(["Umsatzsteuer"], [["19"], ["7"]]) == {"steuer": "Umsatzsteuer"}
    assert ce.spalten_vorschlagen(["USt"], [["1"], ["2"]]) == {"steuer": "USt"}  # Schlüssel bleiben Satz
    kopf = KOPF.replace("Summe USt", "Umsatzsteuer")
    pfad = _schreiben(tmp_path, kopf + "\n" + ZEILE + "\n")
    fmt, z, p = _assistent(pfad)
    assert z["steuer"] == "Steuersatz" and z["ust_position"] == "Umsatzsteuer"
    (r,) = _lesen(pfad, p, konfig)
    assert not _texte(r, "fehler"), _texte(r)


def test_a5_ende_zu_ende_mit_ungewohnten_namen(tmp_path, konfig):
    kopf = ("Faktura-Nr;Fakturadatum;Leistungsdatum;Rechnungsempfänger;Straße;PLZ;Ort;Artikelname;Stückzahl;Einh.;"
            "Stückpreis;Steuersatz;USt-Betrag")
    pfad = _schreiben(tmp_path, kopf + "\n" + ZEILE + "\n")
    fmt, z, p = _assistent(pfad)
    assert z["BT-1"] == "Faktura-Nr" and z["BT-44"] == "Rechnungsempfänger" and z["BT-153"] == "Artikelname"
    assert "BT-155" not in z
    (r,) = _lesen(pfad, p, konfig)
    assert r.kaeufer.name == "Beispiel Handel GmbH" and r.positionen[0].bezeichnung == "Schraube M6"
    assert not _texte(r, "fehler"), _texte(r)


# ------------------------------------------------------------------ A6 zweite Währung in einer Rechnung
_K6 = KOPF + ";Währung"


def _a6_datei(tmp_path, w1="EUR", w2="USD"):
    z2 = ZEILE.replace("Schraube M6", "Mutter M6")
    return _schreiben(tmp_path, _K6 + "\n" + ZEILE + ";" + w1 + "\n" + z2 + ";" + w2 + "\n")


def test_a6_andere_waehrung_in_derselben_rechnung_pruefen(tmp_path, konfig):
    # vor rc3: zweite Zeile mit USD still als EUR gerechnet
    pfad = _a6_datei(tmp_path)
    fmt, z, p = _assistent(pfad)
    assert "Währung" in p["aufbau"]["kopf_muss_gleich_sein"]
    (r,) = _lesen(pfad, p, konfig)
    assert any("Währung" in t and "„USD“ statt „EUR“" in t for t in _texte(r, "pruefen")), _texte(r)


def test_a6_gleiche_waehrung_kein_hinweis(tmp_path, konfig):
    pfad = _a6_datei(tmp_path, "EUR", "EUR")
    fmt, z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert not [t for t in _texte(r) if "weicht" in t]


def test_a6_altes_profil_ohne_eintrag_prueft_waehrung(tmp_path, konfig):
    pfad = _a6_datei(tmp_path)
    fmt, z, p = _assistent(pfad)
    p["aufbau"]["kopf_muss_gleich_sein"] = ["Rechnungsdatum", "Kundenname"]  # wie vor rc3 gespeichert
    (r,) = _lesen(pfad, p, konfig)
    assert any("Währung" in t for t in _texte(r, "pruefen")), _texte(r)


def test_a6_zwei_rechnungen_mit_verschiedenen_waehrungen_ok(tmp_path, konfig):
    z2 = ZEILE.replace("RE-2026-8001", "RE-2026-8002")
    pfad = _schreiben(tmp_path, _K6 + "\n" + ZEILE + ";EUR\n" + z2 + ";USD\n")
    fmt, z, p = _assistent(pfad)
    rs = _lesen(pfad, p, konfig)
    assert len(rs) == 2 and not [t for r in rs for t in _texte(r) if "weicht" in t]


def _a6_leistung_je_position(tmp_path):
    z2 = ZEILE.replace("01.10.2026", "15.09.2026").replace("Schraube M6", "Mutter M6")
    return _schreiben(tmp_path, KOPF + "\n" + ZEILE + "\n" + z2 + "\n")


def test_a6_leistungsdatum_je_position_ist_erlaubt(tmp_path, konfig):
    # Leistungsdatum wechselt je Zeile: Datum der Position (BT-134), kein „prüfen“
    pfad = _a6_leistung_je_position(tmp_path)
    unsicher: set[str] = set()
    fmt = ce.format_erkennen(pfad)
    z = ce.spalten_vorschlagen(fmt.kopf, fmt.zeilen, unsicher=unsicher)
    assert z.get("BT-134") == "Leistungsdatum" and "BT-72" not in z and "Leistungsdatum" in unsicher
    fmt, z, p = _assistent(pfad)
    assert "Leistungsdatum" not in p["aufbau"]["kopf_muss_gleich_sein"]
    (r,) = _lesen(pfad, p, konfig)
    assert not [t for t in _texte(r) if "weicht" in t], _texte(r)
    assert [x.leistung_von.isoformat() for x in r.positionen] == ["2026-10-01", "2026-09-15"]


def test_a6_gleiches_leistungsdatum_bleibt_kopf():
    z = ce.spalten_vorschlagen(KOPF.split(";"), [ZEILE.split(";"), ZEILE.split(";")])
    assert z.get("BT-72") == "Leistungsdatum" and "BT-134" not in z


def test_a6_spalte_in_kopf_und_position_darf_wechseln(tmp_path, konfig):
    # Handprofil: dieselbe Spalte füllt BT-72 und BT-134 – je Zeile verschieden ist erlaubt
    pfad = _a6_leistung_je_position(tmp_path)
    fmt, z, p = _assistent(pfad)
    p["felder"]["kopf"]["BT-72"] = {"spalte": "Leistungsdatum", "typ": "datum"}
    p["aufbau"]["kopf_muss_gleich_sein"].append("Leistungsdatum")
    (r,) = _lesen(pfad, p, konfig)
    assert not [t for t in _texte(r) if "weicht" in t], _texte(r)


def test_a6_reines_kopf_leistungsdatum_weicht_ab_pruefen(tmp_path, konfig):
    # nur als Kopffeld zugeordnet (BT-72) und je Zeile verschieden: nicht still den ersten Wert nehmen
    pfad = _a6_leistung_je_position(tmp_path)
    fmt = ce.format_erkennen(pfad)
    z = ce.spalten_vorschlagen(fmt.kopf, fmt.zeilen)
    z["BT-72"] = z.pop("BT-134")
    st = ce.steuer_vorschlag(ce.spalte(fmt, z["steuer"]))
    eh = ce.einheiten_vorschlag(ce.spalte(fmt, z["BT-130"]))
    p = ce.profil_bauen("t", pfad, fmt, z, st, eh)
    (r,) = _lesen(pfad, p, konfig)
    assert any("Leistungsdatum" in t for t in _texte(r, "pruefen")), _texte(r)


# ------------------------------------------------------------------ A7 Windows-1252 und BOM
def _a7_standard(tmp_path, data: bytes, kodierung: str | None = None):
    from fakturafalter import csv_standard

    p = tmp_path / "standard.csv"
    p.write_bytes(data)
    profil = csv_standard.profil()
    if kodierung:
        profil["datei"]["kodierung"] = kodierung
    return p, profil


def test_a7_standardformat_in_windows_1252(tmp_path, konfig):
    # vor rc3: Excel-Export in Windows-1252 -> UnicodeDecodeError / „Kein passendes CSV-Profil“
    from fakturafalter import csv_standard

    text = csv_standard.vorlage_minimal().decode("utf-8-sig")
    assert "ß" in text or "ä" in text
    p, profil = _a7_standard(tmp_path, text.encode("cp1252"))
    assert profil["datei"]["kodierung"] == "auto"
    assert adapter_csv.profil_passt(p, profil)
    rs = _lesen(p, profil, konfig)
    assert rs and not [t for r in rs for t in _texte(r, "fehler")]


@pytest.mark.parametrize("kodierung", ["utf-8", "UTF8", "cp1252", "utf-8-sig", None])
def test_a7_bom_wird_immer_abgeschnitten(tmp_path, konfig, kodierung):
    # vor rc3: Profil mit „utf-8“ -> erste Spalte „\ufeffRechnungsnummer“, Rechnungsnummer „fehlt“
    from fakturafalter import csv_standard

    text = csv_standard.vorlage_minimal().decode("utf-8-sig")
    p, profil = _a7_standard(tmp_path, b"\xef\xbb\xbf" + text.encode("utf-8"), kodierung)
    rs = _lesen(p, profil, konfig)
    assert rs and not [t for r in rs for t in _texte(r, "fehler")], [_texte(r) for r in rs]


def test_a7_dekodieren_bom_und_umlaute():
    assert werte.dekodieren("Straße".encode("cp1252"), "auto") == ("Straße", "cp1252")
    assert werte.dekodieren(b"\xef\xbb\xbfA;B", "utf-8") == ("A;B", "utf-8-sig")
    assert werte.dekodieren("Straße".encode("utf-8"), "cp1252") == ("Straße", "utf-8")


# ------------------------------------------------------------------ A8 Datum mit Uhrzeit
@pytest.mark.parametrize("roh, fmt", [
    ("02.10.2026 14:30", "%d.%m.%Y"), ("02.10.2026 14:30:15", "%d.%m.%Y"), ("02.10.2026 14:30 Uhr", "%d.%m.%Y"),
    ("2026-10-02T14:30:00", "%Y-%m-%d"), ("2026-10-02T14:30:00.123", "%Y-%m-%d"), ("2026-10-02T23:30:00Z", "%Y-%m-%d"),
    ("2026-10-02T14:30:00+02:00", "%Y-%m-%d"), ("2026-10-02 00:00:00", "%Y-%m-%d"),
])
def test_a8_datum_mit_uhrzeit(tmp_path, konfig, roh, fmt):
    # vor rc3: „kein Datum“, Rechnung abgelehnt
    pfad = _schreiben(tmp_path, KOPF + "\n" + ZEILE.replace("02.10.2026;01.10.2026", f"{roh};{roh}") + "\n")
    f, z, p = _assistent(pfad)
    assert f.datum == fmt
    (r,) = _lesen(pfad, p, konfig)
    assert r.datum.isoformat() == "2026-10-02"  # Datum wie in der Quelle, keine Zeitzonen-Umrechnung
    assert not _texte(r, "fehler"), _texte(r)


@pytest.mark.parametrize("roh", ["02.10.2026 25:00", "02.10.2026 abends", "2026-10-02X14:30", "14:30"])
def test_a8_kein_datum_bleibt_fehler(roh):
    with pytest.raises(werte.WertFehler):
        werte.datum(roh, "%d.%m.%Y")


def test_a8_eigenes_format_mit_uhrzeit_bleibt():
    assert werte.datum("02.10.2026 14:30", "%d.%m.%Y %H:%M").isoformat() == "2026-10-02"


def test_a8_xlsx_datum_mit_uhrzeit(tmp_path, konfig):
    from datetime import datetime

    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(KOPF.split(";"))
    werte_ = ZEILE.split(";")
    werte_[1] = datetime(2026, 10, 2, 14, 30)
    werte_[2] = datetime(2026, 10, 1, 9, 0)
    ws.append(werte_)
    p = tmp_path / "zeit.xlsx"
    wb.save(p)
    fmt, z, pr = _assistent(p)
    (r,) = _lesen(p, pr, konfig)
    assert r.datum.isoformat() == "2026-10-02" and not _texte(r, "fehler"), _texte(r)


# ------------------------------------------------------------------ A9 Währungszeichen, Klammer-Minus, „−“
@pytest.mark.parametrize("roh, wert", [
    ("1,50 €", "1.50"), ("€ 1,50", "1.50"), ("1,50€", "1.50"), ("EUR 1,50", "1.50"), ("1,50 eur", "1.50"),
    ("(1,50)", "-1.50"), ("(1,50 €)", "-1.50"), ("−1,50", "-1.50"), ("€ −1,50", "-1.50"),
    ("1\u00a0234,50 €", "1234.50"), ("1\u202f234,50", "1234.50"), ("1,50-", "-1.50"),
])
def test_a9_zahl_eindeutige_faelle(roh, wert):
    # vor rc3: „keine Zahl“
    assert werte.zahl(roh, ",", ".") == D(wert)


@pytest.mark.parametrize("roh", ["-(1,50)", "(−1,50)", "(1,50)-", "€$1", "1,50 € €", "1,50EURO", "€", "(1,50", "1,5 Mio"])
def test_a9_unklare_faelle_bleiben_fehler(roh):
    with pytest.raises(werte.WertFehler):
        werte.zahl(roh, ",", ".")


def _a9_datei(tmp_path, preis, w=None):
    kopf = KOPF + (";Währung" if w else "")
    z = ZEILE.replace(";1,50;", f";{preis};") + (f";{w}" if w else "")
    return _schreiben(tmp_path, kopf + "\n" + z + "\n")


@pytest.mark.parametrize("preis", ["1,50 €", "EUR 1,50", "€1,50"])
def test_a9_preis_mit_euro_wird_gelesen(tmp_path, konfig, preis):
    pfad = _a9_datei(tmp_path, preis)
    fmt, z, p = _assistent(pfad)
    assert fmt.dezimal == ","
    (r,) = _lesen(pfad, p, konfig)
    assert r.positionen[0].einzelpreis == D("1.50") and not _texte(r, "fehler"), _texte(r)


def test_a9_fremde_waehrung_am_betrag_pruefen(tmp_path, konfig):
    # „$1,50“ in einer EUR-Rechnung nicht still als Euro übernehmen
    pfad = _a9_datei(tmp_path, "$1,50")
    fmt, z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert any("USD" in t and "EUR" in t for t in _texte(r, "pruefen")), _texte(r)


def test_a9_waehrung_passt_zur_spalte(tmp_path, konfig):
    pfad = _a9_datei(tmp_path, "CHF 1,50", "CHF")
    fmt, z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert not [t for t in _texte(r, "pruefen") if "CHF" in t], _texte(r)
    assert r.positionen[0].einzelpreis == D("1.50")


# ------------------------------------------------------------------ A10 Trennzeichen über mehrere Zeilen
def test_a10_komma_im_kopf_einer_semikolon_datei(tmp_path, konfig):
    # vor rc3: nur die erste Zeile zählte -> „Kunde, Name“ machte die Datei zur Komma-Datei, Spalten zerfielen
    kopf = KOPF.replace("Kundenname", "Kunde, Name").replace("Straße", "Straße, Hausnr.")
    pfad = _schreiben(tmp_path, kopf + "\n" + ZEILE + "\n" + ZEILE.replace("Schraube M6", "Mutter M6") + "\n")
    fmt, z, p = _assistent(pfad)
    assert fmt.trennzeichen == ";" and "Kunde, Name" in fmt.kopf
    assert z["BT-44"] == "Kunde, Name"
    (r,) = _lesen(pfad, p, konfig)
    assert len(r.positionen) == 2 and not _texte(r, "fehler"), _texte(r)


@pytest.mark.parametrize("text, t", [
    ("A,B,C\n1,x; y,3\n4,5,6\n", ","),          # Semikolon im Text einer Komma-Datei
    ("A;B;C\n1;2,5;3\n4;5,5;6\n", ";"),         # Dezimalkomma
    ('A,B,C\n1,"x;y;z",3\n', ","),              # Semikolons in Anführungszeichen
    ("A\tB\tC\n1\t2\t3\n", "\t"),
    ("A|B\n1|2\n", "|"),
    ("Rechnungsnummer\nRE-1\n", ";"),           # eine Spalte: wie bisher
    ("", ";"),
])
def test_a10_trennzeichen(text, t):
    assert werte.trennzeichen_erkennen(text) == t


# ------------------------------------------------------------------ A11 Mac-CR, UTF-16, cp850
_TEXT11 = KOPF + "\n" + ZEILE.replace("Beispiel Handel GmbH", "Müller Straße GmbH") + "\n"


@pytest.mark.parametrize("name, data, kod", [
    # vor rc3: Mac-CR -> csv.Error (Assistent stürzte ab), UTF-16 -> still NUL-Zeichen in allen Werten,
    # cp850 -> „Zeichen nicht lesbar“ bzw. falsche Umlaute
    ("mac", _TEXT11.replace("\n", "\r").encode("utf-8"), "utf-8"),
    ("utf16", _TEXT11.encode("utf-16"), "utf-16"),
    ("utf16le", _TEXT11.encode("utf-16-le"), "utf-16-le"),
    ("utf16be", _TEXT11.encode("utf-16-be"), "utf-16-be"),
    ("dos", _TEXT11.encode("cp850"), "cp850"),
])
def test_a11_dateien_werden_richtig_gelesen(tmp_path, konfig, name, data, kod):
    p = tmp_path / f"{name}.csv"
    p.write_bytes(data)
    fmt, z, pr = _assistent(p)
    assert fmt.kodierung == kod and fmt.kopf[0] == "Rechnungsnummer"
    (r,) = _lesen(p, pr, konfig)
    assert r.kaeufer.name == "Müller Straße GmbH" and not _texte(r, "fehler"), _texte(r)


def test_a11_windows_1252_mit_anfuehrungszeichen_bleibt():
    raw = "„Größe“;Maß;Stück\n".encode("cp1252")
    assert werte.dekodieren(raw) == ("„Größe“;Maß;Stück\n", "cp1252")


def test_a11_crlf_und_cr_im_feld():
    assert werte.dekodieren(b"A;B\r\n1;2\r\n")[0] == "A;B\r\n1;2\r\n"  # Windows unverändert
    text, _k = werte.dekodieren(b'A;B\r1;"x\ry"\r')
    assert werte.csv_lesen(text, ";") == [["A", "B"], ["1", "x\ny"]]
