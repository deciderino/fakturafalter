# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc7: Ordnet das Profil keine Rechnungsnummer (BT-1) zu, gilt der Dateiname ohne Endung als Nummer.
Eine Datei = eine Rechnung; mehrere Rechnungen ohne Nummernspalte sind ein harter Fehler. PDF/XML bleiben streng.
Fiktive Daten (tests/daten_rc6 und tmp), offline."""

from __future__ import annotations

import copy
import shutil
from pathlib import Path

import pytest
import yaml

from fakturafalter import adapter_csv, csv_einrichtung as ce, pflichtpruefung, pipeline, rechnen
from fakturafalter.nummernkreis import Kreis

DATEN = Path(__file__).resolve().parent / "daten_rc6"
CSV = DATEN / "a_normal_textzeile.csv"
XLSX = DATEN / "e_excel_textzeile.xlsx"
BLOCK = DATEN / "c_block_textzeile.csv"
TZ = {"ziel": "BT-154", "verwaist": "BT-22", "zwischen": "vorher", "trenner": "\n", "platzhalter": "#LEER"}


def _texte(r, stufe=None):
    return [h.text for h in r.hinweise if stufe is None or h.stufe == stufe]


def _profil(datei: Path, mit_nummer: bool = False) -> dict:
    fmt = ce.format_erkennen(datei)
    z = ce.spalten_vorschlagen(fmt.kopf, fmt.zeilen)
    if not mit_nummer:
        z.pop("BT-1", None)
    return ce.profil_bauen(
        "rc7-ohne-nummer", datei, fmt, z,
        ce.steuer_vorschlag(ce.spalte(fmt, z["steuer"])),
        ce.einheiten_vorschlag(ce.spalte(fmt, z["BT-130"])), dict(TZ),
    )


def _kopie(tmp_path: Path, quelle: Path, name: str, ersetzen: tuple[str, str] | None = None) -> Path:
    ziel = tmp_path / name
    if ersetzen:
        ziel.write_text(quelle.read_text(encoding="utf-8").replace(*ersetzen), encoding="utf-8")
    else:
        shutil.copy(quelle, ziel)
    return ziel


def _eine(pfad: Path, profil: dict, konfig):
    (r,) = adapter_csv.lesen(pfad, profil, konfig)
    rechnen.berechnen(r)
    pflichtpruefung.pruefen(r, pipeline.pflicht_kontext(konfig))
    return r


# ---------------------------------------------------------------- Profil
def test_profil_ohne_nummer_hat_keinen_schluessel():
    p = _profil(CSV)
    assert "rechnung_schluessel" not in p["aufbau"] and "BT-1" not in p["felder"]["kopf"]
    assert adapter_csv.nummer_aus_dateiname(p)
    mit = _profil(CSV, mit_nummer=True)
    assert mit["aufbau"]["rechnung_schluessel"] == "Rechnungsnr"
    assert not adapter_csv.nummer_aus_dateiname(mit)


def test_nummer_aus_dateiname_erkennt_alle_aufbauten():
    assert adapter_csv.nummer_aus_dateiname({"aufbau": {"rechnung_schluessel": "fortlaufend"}, "felder": {}})
    assert not adapter_csv.nummer_aus_dateiname({"aufbau": {"rechnung_schluessel": "Nr"}, "felder": {}})
    assert not adapter_csv.nummer_aus_dateiname({"aufbau": {}, "felder": {"kopf": {"BT-1": {"fest": "X"}}}})
    blk = yaml.safe_load((DATEN / "profil-rc5-block-c.yaml").read_text(encoding="utf-8"))
    assert not adapter_csv.nummer_aus_dateiname(blk)
    assert adapter_csv.nummer_aus_dateiname(_ohne_bt1(blk))


def _ohne_bt1(p: dict) -> dict:
    p = copy.deepcopy(p)
    for b in p.get("bloecke") or []:
        (b.get("felder") or {}).pop("BT-1", None)
    return p


# ---------------------------------------------------------------- Normal, Block, Excel
def test_normal_dateiname_wird_nummer(tmp_path, konfig):
    pfad = _kopie(tmp_path, CSV, "RE-2026-0042.csv")
    r = _eine(pfad, _profil(CSV), konfig)
    assert r.nummer == "RE-2026-0042"
    assert r.herkunft["BT-1"].quelle == "dateiname:RE-2026-0042.csv"
    assert any("aus dem Dateinamen übernommen" in t for t in _texte(r, "info"))
    assert r.status == "ok", _texte(r)
    assert len(r.positionen) == 2


def test_block_dateiname_wird_nummer(tmp_path, konfig):
    blk = _ohne_bt1(yaml.safe_load((DATEN / "profil-rc5-block-c.yaml").read_text(encoding="utf-8")))
    pfad = _kopie(tmp_path, BLOCK, "RE-2026-9003.csv")
    r = _eine(pfad, blk, konfig)
    assert r.nummer == "RE-2026-9003"
    assert any("aus dem Dateinamen übernommen" in t for t in _texte(r, "info"))
    assert not _texte(r, "fehler"), _texte(r)


def test_excel_dateiname_wird_nummer(tmp_path, konfig):
    pfad = _kopie(tmp_path, XLSX, "RE-2026-0077.xlsx")
    r = _eine(pfad, _profil(XLSX), konfig)
    assert r.nummer == "RE-2026-0077"
    assert r.status == "ok", _texte(r)


def test_dateiname_nfc_getrimmt_sonst_unveraendert(tmp_path, konfig):
    import unicodedata

    name = unicodedata.normalize("NFD", "  Rechnung März Müller 0042 ") + ".csv"
    pfad = _kopie(tmp_path, CSV, name)
    r = _eine(pfad, _profil(CSV), konfig)
    assert r.nummer == "Rechnung März Müller 0042"
    assert unicodedata.is_normalized("NFC", r.nummer)
    assert pipeline.ausgabe_namen(r.nummer, r, konfig)[0] == "Rechnung_Maerz_Mueller_0042_zugferd.pdf"


def test_spalte_zugeordnet_aber_leer_bleibt_fehlt(tmp_path, konfig):
    pfad = _kopie(tmp_path, CSV, "RE-2026-0050.csv", ("RE-2026-9001", ""))
    r = _eine(pfad, _profil(CSV, mit_nummer=True), konfig)
    assert r.nummer == ""
    assert any(h.feld == "BT-1" and h.stufe == "pruefen" for h in r.hinweise), _texte(r)
    assert r.status != "ok" and not any("Dateinamen" in t for t in _texte(r))


def test_kopfwert_abweichung_mit_zusatz(tmp_path, konfig):
    t = CSV.read_text(encoding="utf-8").replace(
        "RE-2026-9001;12.11.2026;11.11.2026;Beispiel Technik GmbH;Musterweg 4;38100;Braunschweig;Montage",
        "RE-2026-9002;13.11.2026;11.11.2026;Muster AG;Musterweg 4;38100;Braunschweig;Montage",
    )
    pfad = tmp_path / "sammel.csv"
    pfad.write_text(t, encoding="utf-8")
    r = _eine(pfad, _profil(CSV), konfig)
    pr = _texte(r, "pruefen")
    assert any("weicht innerhalb der Rechnung ab" in x and "eine Datei = eine Rechnung" in x for x in pr), pr
    assert r.status == "pruefen"


_KP_PROFIL = {
    "profil": "kp", "version": 2,
    "datei": {"muster": "*.csv", "kodierung": "auto", "trennzeichen": ";", "kopfzeile": True},
    "zahlen": {"dezimal": ",", "tausender": "."}, "datum": {"format": "%d.%m.%Y"},
    "aufbau": {"art": "satzart", "satzart_spalte": "Satzart", "kopf": "K", "position": "P",
               "rechnung_schluessel": "fortlaufend"},
    "felder": {
        "kopf": {"BT-2": {"spalte": "Datum", "typ": "datum"},
                 "BT-44": {"spalte": "Kunde"}, "BT-50": {"spalte": "Straße"}, "BT-53": {"spalte": "PLZ"},
                 "BT-52": {"spalte": "Ort"}},
        "position": {"BT-153": {"spalte": "Bezeichnung"}, "BT-129": {"spalte": "Menge", "typ": "zahl"},
                     "BT-146": {"spalte": "Preis", "typ": "zahl"}, "steuer": {"spalte": "Satz", "mapping": "steuer"}},
    },
    "mappings": {"steuer": {"19": "S19", "unbekannt": "satz"}},
}
_KP = "\n".join([
    "Satzart;Datum;Kunde;Straße;PLZ;Ort;Bezeichnung;Menge;Preis;Satz",
    "K;02.10.2026;Beispiel Handel GmbH;Beispielweg 5;12345;Musterstadt;;;;",
    "P;;;;;;Schraube;10;1,50;19",
    "K;03.10.2026;Muster AG;Musterweg 1;54321;Beispielstadt;;;;",
    "P;;;;;;Scheibe;1;1,50;19",
]) + "\n"


def test_mehrere_rechnungen_ohne_nummer_harter_fehler(tmp_path, konfig):
    pfad = tmp_path / "export.csv"
    pfad.write_text(_KP, encoding="utf-8")
    with pytest.raises(adapter_csv.ProfilFehler) as e:
        adapter_csv.lesen(pfad, copy.deepcopy(_KP_PROFIL), konfig)
    assert "export.csv enthält 2 Rechnungen" in str(e.value)
    assert "Rechnungsnummer zuordnen" in str(e.value)


def test_eine_satzart_rechnung_ohne_nummer(tmp_path, konfig):
    pfad = tmp_path / "GS-2026-0003.csv"
    pfad.write_text("\n".join(_KP.splitlines()[:3]) + "\n", encoding="utf-8")
    (r,) = adapter_csv.lesen(pfad, copy.deepcopy(_KP_PROFIL), konfig)
    assert r.nummer == "GS-2026-0003"


# ---------------------------------------------------------------- Verarbeitung (Doppelte, Nummernkreis)
def _lauf(k, *dateien: Path):
    return pipeline.verarbeiten([Path(shutil.copy(d, k.eingang / d.name)) for d in dateien], k)


@pytest.fixture
def k_ohne(konfig):
    konfig.csv_profile = [_profil(CSV)]
    konfig.nachpruefen = False
    return konfig


def test_export_csv_zweiter_lauf_zu_pruefen(tmp_path, k_ohne):
    pfad = _kopie(tmp_path, CSV, "export.csv")
    l1 = _lauf(k_ohne, pfad)
    assert not l1.datei_fehler and [e.status for e in l1.ergebnisse] == ["ok"], [e.hinweise for e in l1.ergebnisse]
    assert (k_ohne.ausgang / "export_zugferd.pdf").exists()
    l2 = _lauf(k_ohne, pfad)
    (e,) = l2.ergebnisse
    assert e.status == "pruefen"
    assert any("schon einmal erzeugt" in h or "existiert bereits" in h for h in e.hinweise), e.hinweise


def test_gleicher_stamm_im_selben_lauf_fehler(tmp_path, k_ohne):
    k_ohne.csv_profile = [_profil(CSV), _profil(XLSX)]
    a = _kopie(tmp_path, CSV, "RE-2026-0060.csv")
    b = _kopie(tmp_path, XLSX, "RE-2026-0060.xlsx")
    lauf = _lauf(k_ohne, a, b)
    alle = [h for e in lauf.ergebnisse for h in e.hinweise]
    assert any("kommt im Eingang mehrfach vor" in h for h in alle), alle


def test_mehrere_rechnungen_im_lauf_dateifehler(tmp_path, k_ohne):
    k_ohne.csv_profile = [copy.deepcopy(_KP_PROFIL)]
    pfad = tmp_path / "export.csv"
    pfad.write_text(_KP, encoding="utf-8")
    lauf = _lauf(k_ohne, pfad)
    assert not lauf.ergebnisse
    (grund,) = lauf.datei_fehler.values()
    assert "enthält 2 Rechnungen" in grund


@pytest.mark.parametrize("muster,status", [("RE-JJJJ-####", "ok"), ("JJJJ######", "pruefen")])
def test_pruefmuster_gilt_fuer_dateinamen(tmp_path, k_ohne, muster, status):
    k_ohne.nummernkreise = {"rechnung": Kreis(pruefmuster=muster)}
    lauf = _lauf(k_ohne, _kopie(tmp_path, CSV, "RE-2026-0042.csv"))
    (e,) = lauf.ergebnisse
    assert e.status == status, e.hinweise


# ---------------------------------------------------------------- Dateiname der Ausgabe
@pytest.mark.parametrize("nr,soll", [
    ("Rechnung März Müller & Söhne", "Rechnung_Maerz_Mueller_Soehne"),
    ("Straße Café", "Strasse_Cafe"),
    ("ÄÖÜ äöü ß", "AeOeUe_aeoeue_ss"),
    ("RE-2026-0042", "RE-2026-0042"),
    ("", "ohne_nummer"),
])
def test_sicherer_name_umlaute_wie_muster(nr, soll):
    assert pipeline.sicherer_name(nr) == soll
