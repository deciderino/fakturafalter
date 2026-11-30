# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc6: Fälle a–e der Analyse „Unterzeilen ohne Vorsatz“, je ohne und mit Haken, über den echten Assistenten und die
echte Verarbeitung (Sichtseite + XML). Dazu: alte rc5-Block-Profile ohne ``sicht`` sehen aus wie bisher, und die
erzeugten Rechnungen bestehen KoSIT und Mustang/veraPDF (offline). Fiktive Daten (tests/daten_rc6)."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import shutil
from pathlib import Path

import pdfplumber
import pikepdf
import pytest
import yaml
from lxml import etree

pytest.importorskip("PySide6")

from fakturafalter import pipeline, validierung
from fakturafalter.konfig import lade_konfig

from .test_gui import BEISPIELE, fenster, konfig_datei, qapp  # noqa: F401 – Fixtures
from .test_rc6_vorsatz import DATEN, assistent

NS = {"ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"}
FAELLE = {
    # Fall: (Datei, Aufbau, Vorsatz ohne Haken sichtbar?)
    "a": ("a_normal_textzeile.csv", "zeile_je_position", False),  # Textzeile: nie mit Vorsatz
    "b": ("b_normal_beschreibungsspalte.csv", "zeile_je_position", True),
    "c": (
        "c_block_textzeile.csv",
        "bloecke",
        True,
    ),  # Block-Textzeilen gehen nach BT-154 (Entscheidung: bleibt)
    "d": ("d_block_beschreibungsspalte.csv", "bloecke", True),
    "e": ("e_excel_textzeile.xlsx", "zeile_je_position", False),
}
XML_SOLL = [("Schutzblech hinten", "Farbe schwarz, Lieferung KW 48"), ("Montage vor Ort", None)]


def _lauf(datei: Path, profil: dict, ziel: Path) -> tuple[str, list, Path]:
    """Echte Verarbeitung -> (Sichtseite als Text, [(BT-153, BT-154)], PDF)."""
    k = lade_konfig(BEISPIELE / "konfiguration.yaml")
    for n in ("eingang", "ausgang", "erledigt", "fehler", "pruefen"):
        setattr(k, n, ziel / n)
    k.eingang.mkdir(parents=True)
    k.csv_profile = [profil]
    lauf = pipeline.verarbeiten([Path(shutil.copy(datei, k.eingang / datei.name))], k)
    assert not lauf.datei_fehler, lauf.datei_fehler
    (e,) = lauf.ergebnisse
    assert e.status == "ok", e.hinweise
    pdf = next(Path(p) for p in e.dateien if str(p).endswith(".pdf"))
    with pdfplumber.open(pdf) as d:
        text = "\n".join(s.extract_text() or "" for s in d.pages)
    with pikepdf.open(pdf) as d:
        xml = next(iter(d.attachments.values())).get_file().read_bytes()
    baum = etree.fromstring(xml)
    prod = [
        (x.findtext("ram:Name", namespaces=NS), x.findtext("ram:Description", namespaces=NS))
        for x in baum.iterfind(
            ".//ram:IncludedSupplyChainTradeLineItem/ram:SpecifiedTradeProduct", NS
        )
    ]
    return text, prod, pdf


def _unterzeile(text: str) -> str:
    return next(z.strip() for z in text.splitlines() if "Farbe schwarz" in z)


@pytest.mark.parametrize("haken", [False, True], ids=["ohne", "mit"])
@pytest.mark.parametrize("fall", sorted(FAELLE))
def test_fall(fenster, qapp, tmp_path, fall, haken):
    name, art, vorsatz = FAELLE[fall]
    a = assistent(fenster, qapp, DATEN / name, haken=haken)
    assert a.art == art
    p = a.profil()
    a.reject()
    assert p["sicht"]["kommentar_ohne_bezeichnungen"] is haken
    text, prod, _pdf = _lauf(DATEN / name, p, tmp_path / "lauf")
    erwartet = (
        "Beschreibung: Farbe schwarz, Lieferung KW 48"
        if vorsatz and not haken
        else "Farbe schwarz, Lieferung KW 48"
    )
    assert _unterzeile(text) == erwartet
    assert prod == XML_SOLL  # die XML bleibt gleich, mit und ohne Haken


@pytest.mark.parametrize("fall", ["c", "d"])
def test_rc5_blockprofil_ohne_sicht_sieht_aus_wie_bisher(fenster, qapp, tmp_path, fall):
    """Ein mit rc5 gespeichertes Block-Profil (ohne ``sicht``) und ein neues ohne Haken ergeben dieselbe Sichtseite."""
    name = FAELLE[fall][0]
    alt = yaml.safe_load((DATEN / f"profil-rc5-block-{fall}.yaml").read_text(encoding="utf-8"))
    assert "sicht" not in alt
    t_alt, x_alt, _p = _lauf(DATEN / name, alt, tmp_path / "alt")
    a = assistent(fenster, qapp, DATEN / name, haken=False)
    neu = a.profil()
    a.reject()
    t_neu, x_neu, _p = _lauf(DATEN / name, neu, tmp_path / "neu")
    zeilen = [z for z in t_alt.splitlines() if "Schutzblech" in z or "Farbe" in z or "Montage" in z]
    assert zeilen == [
        z for z in t_neu.splitlines() if "Schutzblech" in z or "Farbe" in z or "Montage" in z
    ]
    assert _unterzeile(t_alt) == "Beschreibung: Farbe schwarz, Lieferung KW 48"
    assert x_alt == x_neu == XML_SOLL


@pytest.mark.validierung
@pytest.mark.skipif(
    not all(validierung.verfuegbar().values()), reason="Prüfwerkzeuge nicht vorhanden"
)
def test_kosit_und_mustang(fenster, qapp, tmp_path, monkeypatch):
    """Alle neuen Fälle (a–e mit Haken, Textziel BT-153 mit Leerzeile) einmal gesammelt prüfen: 0 Fehler."""
    from .test_rc6_textziel import _profil

    # Erzeugen ohne Nachprüfung je Datei, danach ein gemeinsamer Lauf der Werkzeuge (pruefen braucht „bereit“ nicht)
    monkeypatch.setattr(validierung, "bereit", lambda: False)
    monkeypatch.setattr(pipeline, "OHNE_WERKZEUGE_PRUEFEN", False)
    pdfs = []
    for fall in sorted(FAELLE):
        a = assistent(fenster, qapp, DATEN / FAELLE[fall][0], haken=True)
        p = a.profil()
        a.reject()
        pdfs.append(_lauf(DATEN / FAELLE[fall][0], p, tmp_path / fall)[2])
    t = (DATEN / "a_normal_textzeile.csv").read_text(encoding="utf-8").rstrip("\n").split("\n")
    kopf = ";".join(t[2].split(";")[:7])
    t.insert(3, kopf + ";#LEER;;;;")
    leer = tmp_path / "a_leer.csv"
    leer.write_text("\n".join(t) + "\n", encoding="utf-8")
    for ziel in ("BT-153", "BT-154"):
        pdfs.append(_lauf(leer, _profil(leer, ziel=ziel), tmp_path / ziel)[2])
    erg = validierung.pruefen(pdfs)
    assert len(erg) == 2 * len(pdfs)  # je PDF Mustang/veraPDF und KoSIT
    for e in erg:
        assert e.gueltig and not e.fehler and not e.technisch, e
        assert not [w for w in e.warnungen if "R008" in w], e  # keine leeren Elemente
        print("PRUEFUNG", Path(e.datei).name, e.werkzeug, "gültig", "Warnungen:", e.warnungen)


@pytest.mark.parametrize("fall", ["a", "c", "e"])
def test_text_zur_folgenden_position(fenster, qapp, tmp_path, fall):
    """„Text zwischen zwei Positionen: zur folgenden Position“ (Handbuch, ab rc6 dokumentiert): im normalen Aufbau
    (CSV und Excel) steht der Text auf der Sichtseite über der folgenden Position, in der XML aber nur als Hinweis
    zur Rechnung (BT-22), nicht bei der Position. Im Blockaufbau hängt er als Beschreibung (BT-154) an der
    folgenden Position."""
    name, art, _v = FAELLE[fall]
    a = assistent(fenster, qapp, DATEN / name, f_zwischen="nachher")
    p = a.profil()
    a.reject()
    assert p["aufbau"]["textzeile"]["zwischen"] == "nachher"
    k = lade_konfig(BEISPIELE / "konfiguration.yaml")
    for n in ("eingang", "ausgang", "erledigt", "fehler", "pruefen"):
        setattr(k, n, tmp_path / "lauf" / n)
    k.eingang.mkdir(parents=True)
    k.csv_profile = [p]
    lauf = pipeline.verarbeiten([Path(shutil.copy(DATEN / name, k.eingang / name))], k)
    (e,) = lauf.ergebnisse
    assert e.status == "ok", e.hinweise
    pdf = next(Path(x) for x in e.dateien if str(x).endswith(".pdf"))
    with pdfplumber.open(pdf) as d:
        zeilen = [z.strip() for s in d.pages for z in (s.extract_text() or "").splitlines()]
    with pikepdf.open(pdf) as d:
        baum = etree.fromstring(next(iter(d.attachments.values())).get_file().read_bytes())
    prod = [
        (x.findtext("ram:Name", namespaces=NS), x.findtext("ram:Description", namespaces=NS))
        for x in baum.iterfind(".//ram:IncludedSupplyChainTradeLineItem/ram:SpecifiedTradeProduct", NS)
    ]
    hinweise = [x.text for x in baum.iterfind(".//ram:IncludedNote/ram:Content", NS)]
    text = "Farbe schwarz, Lieferung KW 48"
    if art == "bloecke":
        assert prod == [("Schutzblech hinten", None), ("Montage vor Ort", text)]
        assert text not in hinweise
    else:
        assert prod == [("Schutzblech hinten", None), ("Montage vor Ort", None)]
        assert text in hinweise
        # Sichtseite: der Text steht vor der folgenden Position
        i = next(n for n, z in enumerate(zeilen) if z.endswith(text))
        assert "Montage vor Ort" in zeilen[i + 1]


def test_darstellung_an_der_profilkarte_zurueck_zu_textzeilen(fenster, qapp):
    """Handbuch: „Darstellung…“ an der Profilkarte öffnet den Schritt „Darstellung“; „Zurück“ führt zu den
    Textzeilen mit dem Vorsatz-Schalter (Haken aus dem Profil übernommen)."""
    from fakturafalter.gui.datenassistent import CsvAssistent

    a = assistent(fenster, qapp, DATEN / "a_normal_textzeile.csv", haken=True)
    p = a.profil()
    a.reject()
    d = CsvAssistent(fenster, fenster, p, start="darstellung")  # wie Hauptfenster.datenassistent_oeffnen
    d.show()
    qapp.processEvents()
    assert d.stapel.currentIndex() == 4
    d.b_zurueck.click()
    qapp.processEvents()
    assert d.stapel.currentIndex() == 3
    assert d.c_kommentar_ohne.isVisible() and d.c_kommentar_ohne.isChecked()
    d.reject()
