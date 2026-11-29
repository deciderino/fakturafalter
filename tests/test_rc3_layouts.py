# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S3 (Paket B): Layouts aus Excel/Buchhaltung. Fiktive Daten."""

import copy
from decimal import Decimal

import pytest

from fakturafalter import adapter_csv, werte
from fakturafalter import csv_einrichtung as ce

from .test_rc3_csv_still import KOPF, ZEILE, _assistent, _lesen, _schreiben, _texte


# ------------------------------------------------------------------ S3.1 Titelzeilen und sep=
@pytest.mark.parametrize("vorspann, trenn", [("sep=;\n", ";"), ('"sep=;"\n', ";"), ("SEP=;\r\n", ";")])
def test_s31_sep_zeile(tmp_path, konfig, vorspann, trenn):
    # vor rc3: „sep=;“ wurde zur Kopfzeile, nichts passte (KeyError im Assistenten)
    pfad = _schreiben(tmp_path, vorspann + KOPF + "\n" + ZEILE + "\n")
    fmt, z, p = _assistent(pfad)
    assert fmt.trennzeichen == trenn and fmt.kopf[0] == "Rechnungsnummer"
    assert adapter_csv.profil_passt(pfad, p)
    (r,) = _lesen(pfad, p, konfig)
    assert not _texte(r, "fehler"), _texte(r)


def test_s31_sep_komma_ueberstimmt_erkennung(tmp_path, konfig):
    kopf = KOPF.replace(";", ",")
    zeile = ZEILE.replace("1,50", "1.50").replace("2,85", "2.85").replace(";", ",")
    pfad = _schreiben(tmp_path, "sep=,\n" + kopf + "\n" + zeile + "\n")
    fmt, z, p = _assistent(pfad)
    assert fmt.trennzeichen == "," and fmt.dezimal == "."
    (r,) = _lesen(pfad, p, konfig)
    assert not _texte(r, "fehler"), _texte(r)


def test_s31_titelzeilen_werden_vorgeschlagen_und_uebersprungen(tmp_path, konfig):
    # vor rc3: Titel wurde Kopfzeile; ein Profil mit zeilen_ueberspringen passte nie (profil_passt las Zeile 1)
    pfad = _schreiben(tmp_path, "Rechnungsexport Oktober 2026\nErstellt am 02.10.2026\n\n" + KOPF + "\n" + ZEILE + "\n")
    fmt, z, p = _assistent(pfad)
    assert fmt.startzeile == 4 and fmt.kopf[0] == "Rechnungsnummer"
    assert p["datei"]["zeilen_ueberspringen"] == 3
    assert adapter_csv.profil_passt(pfad, p)
    (r,) = _lesen(pfad, p, konfig)
    assert r.nummer == "RE-2026-8001" and not _texte(r, "fehler"), _texte(r)


def test_s31_startzeile_vorgeben(tmp_path):
    pfad = _schreiben(tmp_path, "Export;Oktober\n" + KOPF + "\n" + ZEILE + "\n")
    fmt = ce.format_erkennen(pfad, startzeile=2)
    assert fmt.kopf[0] == "Rechnungsnummer" and fmt.startzeile == 2


def test_s31_ohne_titel_bleibt_zeile_1(tmp_path):
    pfad = _schreiben(tmp_path, KOPF + "\n" + ZEILE + "\n")
    fmt, z, p = _assistent(pfad)
    assert fmt.startzeile == 1 and "zeilen_ueberspringen" not in p["datei"]


def test_s31_blockdatei_mit_markern_bleibt_zeile_1(tmp_path):
    text = "Kopf\nRechnungsnummer;Datum\nRE-1;02.10.2026\nPositionen\nBezeichnung;Menge\nSchraube;10\n"
    pfad = _schreiben(tmp_path, text)
    assert ce.format_erkennen(pfad).startzeile == 1
    pfad = _schreiben(tmp_path, "#KOPF\n" + KOPF + "\n" + ZEILE + "\n", "m.csv")
    assert ce.format_erkennen(pfad).startzeile == 1


def test_s31_zeilen_ueberspringen_im_profil(tmp_path, konfig):
    pfad0 = _schreiben(tmp_path, KOPF + "\n" + ZEILE + "\n", "ohne.csv")
    _f, _z, p = _assistent(pfad0)
    pfad = _schreiben(tmp_path, "Titel\nnoch ein Titel\n" + KOPF + "\n" + ZEILE + "\n", "mit.csv")
    assert not adapter_csv.profil_passt(pfad, p)  # ohne Angabe passt es nicht (keine stille Zuordnung)
    p2 = copy.deepcopy(p)
    p2["datei"]["zeilen_ueberspringen"] = 2
    assert adapter_csv.profil_passt(pfad, p2)
    (r,) = _lesen(pfad, p2, konfig)
    assert r.nummer == "RE-2026-8001"


def test_s31_sep_hilfsfunktionen():
    assert werte.sep_zeile("sep=|\nA|B") == "|" and werte.sep_zeile("A;B\nsep=;") is None
    assert werte.csv_lesen("sep=;\nA;B\n", ";") == [["A", "B"]]
    assert werte.trennzeichen_erkennen("sep=\t\nA,B,C\n1,2,3\n") == "\t"


# ------------------------------------------------------------------ S3.2 Fill-down und K/P ohne Nummer
Z2_LEER = ";;;;;;;Mutter M6;2;Stück;1,50;19 %;"   # Folgezeile: nur Positionswerte


def _a32(tmp_path, *zeilen, name="f.csv"):
    return _schreiben(tmp_path, KOPF + "\n" + "\n".join(zeilen) + "\n", name)


def test_s32_kopfwerte_nur_in_erster_zeile(tmp_path, konfig):
    # vor rc3: Folgezeile wurde eine zweite Rechnung ohne Nummer, die erste Rechnung verlor die Position
    z1 = ZEILE.replace("2,85", "3,42")
    pfad = _a32(tmp_path, z1, Z2_LEER)
    fmt, z, p = _assistent(pfad)
    assert p["aufbau"].get("auffuellen") is True
    (r,) = _lesen(pfad, p, konfig)
    assert r.nummer == "RE-2026-8001" and len(r.positionen) == 2
    assert not _texte(r, "fehler") and not _texte(r, "pruefen"), _texte(r)
    assert any("ohne Rechnungsnummer" in t and "Zeile 3" in t for t in _texte(r, "info"))


def test_s32_betrag_wird_nie_aufgefuellt(tmp_path, konfig):
    # Einzelpreis in der Folgezeile leer: nicht aus der Zeile darüber nehmen
    pfad = _a32(tmp_path, ZEILE.replace("2,85", "3,42"), Z2_LEER.replace(";1,50;", ";;"))
    fmt, z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert r.positionen[1].einzelpreis is None or r.positionen[1].einzelpreis != r.positionen[0].einzelpreis
    assert _texte(r, "fehler") or _texte(r, "pruefen")


def test_s32_menge_wird_nie_aufgefuellt(tmp_path, konfig):
    pfad = _a32(tmp_path, ZEILE.replace("2,85", "3,42"), Z2_LEER.replace(";2;", ";;"))
    fmt, z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert _texte(r, "fehler") or _texte(r, "pruefen")


def test_s32_mehrere_rechnungen_mit_folgezeilen(tmp_path, konfig):
    z_b = ZEILE.replace("RE-2026-8001", "RE-2026-8002").replace("2,85", "3,42")
    pfad = _a32(tmp_path, ZEILE.replace("2,85", "3,42"), Z2_LEER, z_b, Z2_LEER)
    fmt, z, p = _assistent(pfad)
    rs = _lesen(pfad, p, konfig)
    assert [(r.nummer, len(r.positionen)) for r in rs] == [("RE-2026-8001", 2), ("RE-2026-8002", 2)]
    assert not [t for r in rs for t in _texte(r, "fehler") + _texte(r, "pruefen")]


def test_s32_abweichender_kopfwert_in_folgezeile_bleibt_pruefen(tmp_path, konfig):
    pfad = _a32(tmp_path, ZEILE.replace("2,85", "3,42"), Z2_LEER.replace(";;;;;;;", ";;;Andere GmbH;;;;"))
    fmt, z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert any("Kundenname" in t for t in _texte(r, "pruefen")), _texte(r)


def test_s32_ohne_auffuellen_wie_bisher(tmp_path, konfig):
    pfad = _a32(tmp_path, ZEILE, ZEILE.replace("Schraube M6", "Mutter M6"))
    fmt, z, p = _assistent(pfad)
    assert "auffuellen" not in p["aufbau"]


def test_s32_erste_zeile_ohne_nummer_wird_nicht_zugeordnet(tmp_path, konfig):
    pfad = _a32(tmp_path, Z2_LEER, ZEILE)
    fmt, z, p = _assistent(pfad)
    rs = _lesen(pfad, p, konfig)
    assert len(rs) == 2 and any(_texte(r, "pruefen") or _texte(r, "fehler") for r in rs if not r.nummer)


_KP_PROFIL = {
    "profil": "kp", "version": 2,
    "datei": {"muster": "*.csv", "kodierung": "auto", "trennzeichen": ";", "kopfzeile": True},
    "zahlen": {"dezimal": ",", "tausender": "."}, "datum": {"format": "%d.%m.%Y"},
    "aufbau": {"art": "satzart", "satzart_spalte": "Satzart", "kopf": "K", "position": "P",
               "rechnung_schluessel": "fortlaufend"},
    "felder": {
        "kopf": {"BT-1": {"spalte": "Belegnr"}, "BT-2": {"spalte": "Datum", "typ": "datum"},
                 "BT-44": {"spalte": "Kunde"}, "BT-50": {"spalte": "Straße"}, "BT-53": {"spalte": "PLZ"},
                 "BT-52": {"spalte": "Ort"}, "BT-110": {"spalte": "USt", "typ": "zahl"}},
        "position": {"BT-153": {"spalte": "Bezeichnung"}, "BT-129": {"spalte": "Menge", "typ": "zahl"},
                     "BT-146": {"spalte": "Preis", "typ": "zahl"}, "steuer": {"spalte": "Satz", "mapping": "steuer"}},
    },
    "mappings": {"steuer": {"19": "S19", "unbekannt": "satz"}},
}
_KP_KOPF = "Satzart;Belegnr;Datum;Kunde;Straße;PLZ;Ort;USt;Bezeichnung;Menge;Preis;Satz"


def test_s32_satzart_kp_ohne_nummer_in_p(tmp_path, konfig):
    text = "\n".join([
        _KP_KOPF,
        "K;RE-2026-8101;02.10.2026;Beispiel Handel GmbH;Beispielweg 5;12345;Musterstadt;3,42;;;;",
        "P;;;;;;;;Schraube;10;1,50;19",
        "P;;;;;;;;Mutter;2;1,50;19",
        "K;RE-2026-8102;03.10.2026;Muster AG;Musterweg 1;54321;Beispielstadt;0,29;;;;",
        "P;;;;;;;;Scheibe;1;1,50;19",
    ]) + "\n"
    pfad = _schreiben(tmp_path, text, "kp.csv")
    rs = _lesen(pfad, copy.deepcopy(_KP_PROFIL), konfig)
    assert [(r.nummer, len(r.positionen)) for r in rs] == [("RE-2026-8101", 2), ("RE-2026-8102", 1)]
    assert not [t for r in rs for t in _texte(r, "fehler")], [_texte(r) for r in rs]


def test_s32_satzart_p_vor_erstem_k(tmp_path, konfig):
    text = _KP_KOPF + "\nP;;;;;;;;Schraube;10;1,50;19\n" \
        "K;RE-2026-8101;02.10.2026;Beispiel Handel GmbH;Beispielweg 5;12345;Musterstadt;0,29;;;;\nP;;;;;;;;Mutter;1;1,50;19\n"
    pfad = _schreiben(tmp_path, text, "kp.csv")
    rs = _lesen(pfad, copy.deepcopy(_KP_PROFIL), konfig)
    assert any(_texte(r, "fehler") for r in rs)  # verwaiste P-Zeile nicht still angehängt
    assert ("RE-2026-8101", 1) in [(r.nummer, len(r.positionen)) for r in rs]


def test_s32_fortlaufend_nur_mit_satzart(tmp_path, konfig):
    p = copy.deepcopy(_KP_PROFIL)
    p["aufbau"]["art"] = "zeile_je_position"
    pfad = _schreiben(tmp_path, _KP_KOPF + "\nK;RE-1;02.10.2026;A;B;1;C;0;;;;\n", "kp.csv")
    with pytest.raises(adapter_csv.ProfilFehler):
        adapter_csv.lesen(pfad, p, konfig)


# ------------------------------------------------------------------ S3.3 Fuß- und Summenzeilen
@pytest.mark.parametrize("fuss", [
    "Summe;;;;;;;;;;;;2,85", ";;;;;;;Gesamt;;;;;2,85", "Seite 1 von 1",
    "Total;;;;;;;;;;;;2,85", ";;;;;;;Summe netto;;;;;15,00",
])
def test_s33_summenzeile_am_ende_wird_uebersprungen(tmp_path, konfig, fuss):
    # vor rc3: „Summe“ wurde eine Rechnung „Summe“ ohne Käufer; mit Auffüllen hing „Gesamt“ still an der Position
    pfad = _schreiben(tmp_path, KOPF + "\n" + ZEILE + "\n" + fuss + "\n")
    fmt, z, p = _assistent(pfad)
    assert "auffuellen" not in p["aufbau"]
    (r,) = _lesen(pfad, p, konfig)
    assert r.nummer == "RE-2026-8001" and len(r.positionen) == 1
    assert r.positionen[0].bezeichnung == "Schraube M6" and not getattr(r.positionen[0], "beschreibung", None)
    assert not _texte(r, "fehler") and not _texte(r, "pruefen"), _texte(r)
    assert any("übersprungen" in t for t in _texte(r, "info"))


def test_s33_summenzeile_mit_menge_und_preis_ohne_einheit_wird_position_zu_pruefen(tmp_path, konfig):
    # rc4 (Q6, Befund 1): Menge und Preis belegt = Position, nie still überspringen. Fehlt die Einheit, sieht die Zeile wie
    # eine Excel-Summenzeile aus: sie wird als Position gelesen und geht nach „Zu prüfen“ (rc3 übersprang sie still).
    pfad = _schreiben(tmp_path, KOPF + "\n" + ZEILE + "\n;;;;;;;Gesamt:;10;;15,00;;2,85\n")
    fmt, z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert len(r.positionen) == 2 and r.status == "pruefen"
    assert any("sieht wie eine Summenzeile aus" in t for t in _texte(r, "pruefen"))


def test_s33_summenzeile_in_der_mitte(tmp_path, konfig):
    z2 = ZEILE.replace("RE-2026-8001", "RE-2026-8002")
    pfad = _schreiben(tmp_path, KOPF + "\n" + ZEILE + "\nZwischensumme;;;;;;;;;;;;2,85\n" + z2 + "\n")
    fmt, z, p = _assistent(pfad)
    rs = _lesen(pfad, p, konfig)
    assert [(r.nummer, len(r.positionen)) for r in rs] == [("RE-2026-8001", 1), ("RE-2026-8002", 1)]


def test_s33_position_namens_gesamt_bleibt(tmp_path, konfig):
    pfad = _schreiben(tmp_path, KOPF + "\n" + ZEILE.replace("Schraube M6", "Gesamt") + "\n")
    fmt, z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert len(r.positionen) == 1 and r.positionen[0].bezeichnung == "Gesamt"


def _fuss(tmp_path, konfig, modus=None):
    pfad = _schreiben(tmp_path, KOPF + "\n" + ZEILE + "\n;;;;;;;Erstellt mit Beispiel-WaWi;;;;;\n")
    fmt, z, p = _assistent(pfad)
    if modus:
        p["aufbau"]["fusszeilen"] = modus
    (r,) = _lesen(pfad, p, konfig)
    return r


def test_s33_fusszeile_standard_pruefen(tmp_path, konfig):
    r = _fuss(tmp_path, konfig)
    assert any("Fußzeile" in t for t in _texte(r, "pruefen")), _texte(r)


def test_s33_fusszeile_ignorieren(tmp_path, konfig):
    r = _fuss(tmp_path, konfig, "ignorieren")
    assert not _texte(r, "pruefen") and any("weggelassen" in t for t in _texte(r, "info"))
    assert "Erstellt" not in str(getattr(r.positionen[0], "beschreibung", "") or "")


def test_s33_fusszeile_zur_vorzeile(tmp_path, konfig):
    r = _fuss(tmp_path, konfig, "vorzeile")
    assert not [t for t in _texte(r, "pruefen") if "Fußzeile" in t]
    assert "Erstellt mit Beispiel-WaWi" in str(vars(r.positionen[0]))


def test_s33_textzeile_zwischen_positionen_unveraendert(tmp_path, konfig):
    z2 = ZEILE.replace("Schraube M6", "Mutter M6")
    pfad = _schreiben(tmp_path, KOPF + "\n" + ZEILE + "\n;;;;;;;verzinkt, DIN 933;;;;;\n" + z2 + "\n")
    fmt, z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert not [t for t in _texte(r, "pruefen") if "Fußzeile" in t]


def test_s33_summenzeile_erkennung():
    assert werte.ist_summenzeile(["Summe", "", "2,85"]) and werte.ist_summenzeile(["Seite 2 von 3"])
    assert not werte.ist_summenzeile(["RE-1", "Gesamt", "2,85"], "RE-1")
    assert not werte.ist_summenzeile(["", "Gesamtpaket", "1"]) and not werte.ist_summenzeile(["", "Seite 1 von 2", "x"])


# ------------------------------------------------------------------ S3.4 Hausnummer als eigene Spalte
_K34 = KOPF.replace("Straße;", "Straße;Hausnummer;")


def _a34(tmp_path, konfig, strasse, nr):
    z = ZEILE.replace("Beispielweg 5;", f"{strasse};{nr};")
    pfad = _schreiben(tmp_path, _K34 + "\n" + z + "\n")
    fmt, zu, p = _assistent(pfad)
    assert zu.get("hausnummer") == "Hausnummer"
    (r,) = _lesen(pfad, p, konfig)
    return r


@pytest.mark.parametrize("strasse, nr, soll", [
    ("Beispielweg", "5", "Beispielweg 5"),            # vor rc3: Hausnummer still verloren
    ("Beispielweg 5", "5", "Beispielweg 5"),          # nie doppelt
    ("Beispielweg 12a", "12 A", "Beispielweg 12a"),   # Groß/klein, Leerzeichen
    ("Beispielweg 12-14", "12 - 14", "Beispielweg 12-14"),
    ("Beispielweg 3/1", "3/1", "Beispielweg 3/1"),
    ("Beispielweg", "", "Beispielweg"),               # leer: wie bisher
    ("Straße des 17. Juni", "3", "Straße des 17. Juni 3"),
])
def test_s34_hausnummer(tmp_path, konfig, strasse, nr, soll):
    r = _a34(tmp_path, konfig, strasse, nr)
    assert r.kaeufer.anschrift.strasse == soll
    assert not _texte(r, "pruefen") and not _texte(r, "fehler"), _texte(r)


def test_s34_andere_nummer_in_der_strasse_pruefen(tmp_path, konfig):
    r = _a34(tmp_path, konfig, "Beispielweg 7", "5")
    assert r.kaeufer.anschrift.strasse == "Beispielweg 7"
    assert any("Hausnummer" in t for t in _texte(r, "pruefen"))


def test_s34_hausnummer_ohne_strasse_pruefen(tmp_path, konfig):
    r = _a34(tmp_path, konfig, "", "5")
    assert any("ohne Straße" in t for t in _texte(r, "pruefen"))


def test_s34_ohne_spalte_wie_bisher(tmp_path, konfig):
    pfad = _schreiben(tmp_path, KOPF + "\n" + ZEILE + "\n")
    fmt, z, p = _assistent(pfad)
    assert "hausnummer" not in z
    (r,) = _lesen(pfad, p, konfig)
    assert r.kaeufer.anschrift.strasse == "Beispielweg 5"


def test_s34_lieferanschrift(tmp_path, konfig):
    kopf = KOPF + ";Lieferstraße;Liefer-Hausnummer;Liefer-PLZ;Lieferort"
    pfad = _schreiben(tmp_path, kopf + "\n" + ZEILE + ";Lagerweg;9b;54321;Beispielstadt\n")
    fmt, z, p = _assistent(pfad)
    assert z.get("liefer_hausnummer") == "Liefer-Hausnummer"
    (r,) = _lesen(pfad, p, konfig)
    assert r.lieferung.anschrift.strasse == "Lagerweg 9b"


def test_s34_standardformat_hausnummer(tmp_path, konfig):
    from fakturafalter import csv_standard

    text = csv_standard.vorlage_minimal().decode("utf-8-sig")
    kopf, *rest = text.splitlines()
    spalten = kopf.split(";")
    i = spalten.index("Straße")
    zeilen = [z.split(";") for z in rest if z.strip()]
    spalten.insert(i + 1, "Hausnummer")
    for z in zeilen:
        z[i] = "Beispielallee"
        z.insert(i + 1, "99")
    pfad = _schreiben(tmp_path, "\n".join(";".join(z) for z in [spalten, *zeilen]) + "\n", "std.csv")
    rs = _lesen(pfad, csv_standard.profil(), konfig)
    assert rs[0].kaeufer.anschrift.strasse == "Beispielallee 99"
    assert "Hausnummer" in csv_standard.bekannte_spalten()
    assert not [t for r in rs for t in _texte(r) if "unbekannt" in t.lower() and "Hausnummer" in t]


# ------------------------------------------------------------------ S3.5 Kopfvergleich ohne Groß/Klein
def _profil35(tmp_path):
    fmt, z, p = _assistent(_schreiben(tmp_path, KOPF + "\n" + ZEILE + "\n", "vorlage.csv"))
    p["datei"]["muster"] = "*.csv"
    return p


@pytest.mark.parametrize("kopf", [KOPF.upper(), KOPF.lower(), KOPF.replace("Rechnungsnummer", "RechnungsNummer")])
def test_s35_kopf_ohne_gross_klein(tmp_path, konfig, kopf):
    # vor rc3: „RECHNUNGSNUMMER“ (Excel-Export in Großbuchstaben) -> „Kein passendes CSV-Profil“
    p = _profil35(tmp_path)
    pfad = _schreiben(tmp_path, kopf + "\n" + ZEILE + "\n")
    assert adapter_csv.profil_passt(pfad, p)
    (r,) = _lesen(pfad, p, konfig)
    assert r.nummer == "RE-2026-8001" and r.kaeufer.anschrift.strasse == "Beispielweg 5"
    assert r.positionen[0].menge == 10
    assert not _texte(r, "fehler") and not _texte(r, "pruefen"), _texte(r)


def test_s35_exakter_name_geht_vor(tmp_path, konfig):
    # Datei hat „Einzelpreis“ und „EINZELPREIS“: das Profil liest die exakt gleiche Spalte, nicht die andere
    p = _profil35(tmp_path)
    kopf = KOPF + ";EINZELPREIS"
    pfad = _schreiben(tmp_path, kopf + "\n" + ZEILE + ";9,99\n")
    (r,) = _lesen(pfad, p, konfig)
    assert r.positionen[0].einzelpreis == Decimal("1.50")


def test_s35_mehrdeutig_wird_nicht_geraten(tmp_path):
    p = _profil35(tmp_path)
    kopf = KOPF.replace("Einzelpreis", "EINZELPREIS") + ";einzelpreis"
    pfad = _schreiben(tmp_path, kopf + "\n" + ZEILE + ";9,99\n")
    assert not adapter_csv.profil_passt(pfad, p)


def test_s35_kein_passendes_profil_nennt_naechstes(tmp_path):
    p = _profil35(tmp_path)
    p["profil"] = "Warenwirtschaft"
    pfad = _schreiben(tmp_path, KOPF.replace("Einzelpreis", "Preis") + "\n" + ZEILE + "\n")
    prof, grund = adapter_csv.profil_fuer_datei(pfad, [p])
    assert prof is None
    assert "Kein passendes CSV-Profil" in grund and "„Warenwirtschaft“" in grund and "„Einzelpreis“" in grund
    ok, g = adapter_csv.profil_passt_grund(pfad, p)
    assert not ok and "„Einzelpreis“" in g


def test_s35_fremde_datei_nennt_kein_profil(tmp_path):
    p = _profil35(tmp_path)
    pfad = _schreiben(tmp_path, "Artikel;Lager;Bestand\nA1;Nord;5\n")
    prof, grund = adapter_csv.profil_fuer_datei(pfad, [p])
    assert prof is None and grund == "Kein passendes CSV-Profil gefunden."


def test_s35_pipeline_meldung(tmp_path, konfig):
    from fakturafalter import pipeline

    p = _profil35(tmp_path)
    p["profil"] = "Warenwirtschaft"
    konfig.csv_profile = [p]
    pfad = _schreiben(tmp_path, KOPF.replace("Menge", "Anzahl") + "\n" + ZEILE + "\n")
    with pytest.raises(ValueError, match="Am nächsten: Profil „Warenwirtschaft“.*„Menge“"):
        pipeline.einlesen(pfad, konfig)


# ---------------------------------------------------- Nachtrag b: Spalte mit Straße und Hausnummer zusammen
@pytest.mark.parametrize("kopf", ["Straße und Hausnummer", "Straße + Nr.", "Anschrift", "Strasse/Hausnr.",
                                  "Straße u. Hausnr.", "Str. Nr."])
def test_s3b_strasse_mit_nummer_genau(tmp_path, konfig, kopf):
    pfad = _schreiben(tmp_path, KOPF.replace(";Straße;", f";{kopf};") + "\n" + ZEILE + "\n")
    fmt = ce.format_erkennen(pfad)
    unsicher: set[str] = set()
    z = ce.spalten_vorschlagen(fmt.kopf, fmt.zeilen, unsicher=unsicher)
    assert z.get("BT-50") == kopf and "hausnummer" not in z
    assert kopf not in unsicher  # genaues Synonym: kein „geraten“
    fmt, z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert r.kaeufer.anschrift.strasse == "Beispielweg 5"  # nicht aufgeteilt, nichts angehängt
    assert not _texte(r, "pruefen") and not _texte(r, "fehler"), _texte(r)


def test_s3b_nicht_genau_ist_geraten():
    unsicher: set[str] = set()
    z = ce.spalten_vorschlagen(["Rechnungsnummer", "Straße und Hausnummer Kunde", "PLZ"], unsicher=unsicher)
    assert z.get("BT-50") == "Straße und Hausnummer Kunde" and "Straße und Hausnummer Kunde" in unsicher


def test_s3b_hausnummer_spalte_bleibt_frei():
    z = ce.spalten_vorschlagen(["Rechnungsnummer", "Straße + Nr.", "Hausnummer", "Lieferstraße und Hausnummer"])
    assert z["BT-50"] == "Straße + Nr." and z["hausnummer"] == "Hausnummer"
    assert z["BT-75"] == "Lieferstraße und Hausnummer" and "liefer_hausnummer" not in z
