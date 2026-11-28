# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S3 (Paket B): Layouts aus Excel/Buchhaltung. Fiktive Daten."""

import copy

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
