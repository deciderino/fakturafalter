# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc7 (PF-45): Bemerkung zur Rechnung (BT-22) sichtbar im PDF – über der Positionstabelle, Wortlaut wie in der
XML. Standardansicht und eigenes Layout, Filter, Umbruch, Seitenumbruch, Platzhalter. Fiktive Daten, offline."""

from __future__ import annotations

import copy
import io
from decimal import Decimal
from pathlib import Path

import pdfplumber
import pytest
import yaml
from reportlab.lib.units import mm

from fakturafalter import adapter_csv, beispielrechnung, cii, layout, rechnen, sicht, sicht_layout
from fakturafalter import csv_einrichtung as ce

BSP = Path(__file__).resolve().parent.parent / "beispiele"
D = Decimal
KURZ = "Lieferung gemäß Ihrer Bestellung vom 20.11.2026. Vielen Dank für Ihren Auftrag."
LANG = (
    "Bauvorhaben: Neubau Lagerhalle, Gewerbegebiet Nord, Bauabschnitt 2 – Außenanlagen und Zufahrt. Die Arbeiten "
    "wurden gemäß Angebot AN-2026-0417 vom 12.10.2026 und Ihrem Auftrag vom 15.10.2026 ausgeführt. Mehrmengen "
    "wurden mit Ihrer Bauleitung am 18.11.2026 vor Ort abgestimmt."
)


def _r(n: int = 3, bem=()) -> object:
    r = beispielrechnung.rechnung(positionen=n)
    r.bemerkungen = list(bem)
    return r


def _seiten(pdf: bytes) -> list[str]:
    with pdfplumber.open(io.BytesIO(pdf)) as d:
        return [p.extract_text() or "" for p in d.pages]


def _woerter(pdf: bytes, seite: int = 0) -> list[dict]:
    with pdfplumber.open(io.BytesIO(pdf)) as d:
        return d.pages[seite].extract_words()


def _top(ws: list[dict], text: str) -> float:
    return min(w["top"] for w in ws if w["text"] == text)


def _ohne_leer(s: str) -> str:
    return "".join(s.split())


# ------------------------------------------------------------------ Filter
def test_filter_reg_maschinenzeilen_reihenfolge_doppelt():
    r = _r(bem=[
        ("Muster GmbH · Amtsgericht Musterstadt HRB 00000", "REG"),
        ("Erste Bemerkung", "AAI"),
        ("#SKONTO#TAGE=10#PROZENT=2.00#", ""),
        ("\n\nZweite Zeile A\n\nZweite Zeile B\n\n", ""),
        ("Erste Bemerkung", ""),
        ("  ", ""),
        ("#ADU#nur maschinenlesbar\nKlartext bleibt", "SUR"),
    ])
    assert sicht.bemerkungen_fuer_sicht(r) == [
        "Erste Bemerkung",
        "Zweite Zeile A\n\nZweite Zeile B",
        "Klartext bleibt",
    ]


def test_filter_schon_gedruckte_texte():
    r = _r(bem=[(r_bed := "Zahlbar innerhalb von 14 Tagen ohne Abzug.", ""), ("Bleibt", "")])
    assert r.zahlung.bedingungen == r_bed
    assert sicht.bemerkungen_fuer_sicht(r) == ["Bleibt"]
    # Steuerhinweis (Befreiungsgrund) steht unter den Summen
    r = _r(bem=[("Steuerschuldnerschaft des Leistungsempfängers", ""), ("Bleibt", "")])
    for p in r.positionen:
        p.steuer = copy.copy(p.steuer)
        p.steuer.kategorie, p.steuer.satz = "AE", D("0")
        p.steuer.befreiungsgrund = "Steuerschuldnerschaft des Leistungsempfängers"
    rechnen.berechnen(r)
    assert "Steuerschuldnerschaft des Leistungsempfängers" in sicht.steuer_texte(r)
    assert sicht.bemerkungen_fuer_sicht(r) == ["Bleibt"]


def test_filter_kurstext_nur_wenn_unter_den_summen():
    r = _r(bem=[("Umrechnungskurs: 1 EUR = 1,0850 USD", ""), ("Bleibt", "")])
    assert sicht.bemerkungen_fuer_sicht(r) == ["Umrechnungskurs: 1 EUR = 1,0850 USD", "Bleibt"]  # EUR: kein Kurs
    r.waehrung, r.kurs = "USD", D("1.0850")
    assert sicht.bemerkungen_fuer_sicht(r) == ["Bleibt"]
    # die XML trägt den Kurstext weiterhin (unverändert)
    assert any(t.startswith("Umrechnungskurs") for t, _c in cii.bemerkungen_fuer_xml(r))


def test_filter_zeilen_davor_keine_doppelung():
    r = _r(bem=[("Unser Lieferschein B-2026-1650:\nNachtrag", "")])
    r.positionen[0].zeilen_davor = ["Unser Lieferschein B-2026-1650:", ""]
    assert sicht.bemerkungen_fuer_sicht(r) == ["Nachtrag"]
    r.bemerkungen = [("Unser Lieferschein B-2026-1650:", "")]
    assert sicht.bemerkungen_fuer_sicht(r) == []


def test_xml_unveraendert():
    bem = [("Muster GmbH HRB 00000", "REG"), (KURZ, "AAI")]
    r = _r(bem=bem)
    x = cii.erzeugen(r)
    assert x.count(b"<ram:IncludedNote>") == 2
    assert KURZ.encode() in x and b"<ram:SubjectCode>REG</ram:SubjectCode>" in x


# ------------------------------------------------------------------ Standardansicht
def test_standard_kurz_zwischen_titel_und_tabellenkopf():
    pdf = sicht.erzeugen(_r(bem=[(KURZ, ""), ("Muster GmbH HRB 00000", "REG")]), "de")
    t = _seiten(pdf)
    assert len(t) == 1 and t[0].count(KURZ) == 1
    assert "HRB 00000" not in t[0].split("Bezeichnung")[0]
    ws = _woerter(pdf)
    assert _top(ws, "Rechnung") < _top(ws, "Lieferung") < _top(ws, "Bezeichnung")
    links = min(w["x0"] for w in ws if w["text"] == "Lieferung")
    assert abs(links - 20 * mm) < 1  # linker Rand wie die Tabelle (volle Breite)


def test_standard_ohne_bemerkung_unveraendert():
    """Ohne Bemerkung steht der Tabellenkopf wie bisher 9 mm unter dem Titel."""
    ws = _woerter(sicht.erzeugen(_r(), "de"))
    abstand = _top(ws, "Bezeichnung") - _top(ws, "Rechnung")
    ws2 = _woerter(sicht.erzeugen(_r(bem=[("x", "REG")]), "de"))
    assert _top(ws2, "Bezeichnung") - _top(ws2, "Rechnung") == pytest.approx(abstand, abs=0.01)


def test_standard_lang_mehrere_absaetze_umbruch():
    r = _r(bem=[(LANG, ""), ("Abnahme erfolgte am 25.11.2026 ohne Mängel.", "AAI")])
    pdf = sicht.erzeugen(r, "de")
    t = _seiten(pdf)[0]
    kopf = t.split("Pos Bezeichnung")[0]
    assert _ohne_leer(LANG) in _ohne_leer(kopf)  # vollständig, nur umbrochen
    assert kopf.index("Bauvorhaben") < kopf.index("Abnahme erfolgte")
    ws = _woerter(pdf)
    rechts = max(w["x1"] for w in ws if w["top"] < _top(ws, "Bezeichnung") and w["top"] > _top(ws, "Rechnung") + 5)
    assert rechts <= (210 - 20) * mm + 0.5  # nicht über den rechten Rand


def test_standard_seitenumbruch_nichts_abgeschnitten():
    zeilen = [f"Zeile {i:02d} der langen Bemerkung zur Rechnung" for i in range(1, 61)]
    r = _r(n=5, bem=[("\n".join(zeilen), "")])
    t = _seiten(sicht.erzeugen(r, "de"))
    assert len(t) >= 2
    alles = "\n".join(t)
    for z in zeilen:
        assert alles.count(z) == 1, z
    assert "Bezeichnung" not in t[0]  # Tabellenkopf erst nach der Bemerkung
    assert t[1].index("Zeile 60") < t[1].index("Bezeichnung")
    assert alles.count("Konferenztisch") == 1 and alles.count("Gesamtbetrag") == 1


def test_standard_en_ohne_vorsatz():
    t = _seiten(sicht.erzeugen(_r(bem=[(KURZ, "")]), "en"))[0]
    zeile = next(z for z in t.splitlines() if "Lieferung" in z)
    assert zeile.strip() == KURZ  # kein „Note:“/„Bemerkung:“


# ------------------------------------------------------------------ eigenes Layout
def test_layout_oben_im_tabellenrahmen():
    v = layout.standard()
    tab = v.seite1.bausteine["positionen"]
    pdf = sicht.erzeugen(_r(bem=[(KURZ, "")]), "de", v)
    t = _seiten(pdf)
    assert len(t) == 1 and t[0].count(KURZ) == 1
    ws = _woerter(pdf)
    lief = next(w for w in ws if w["text"] == "Lieferung")
    assert abs(lief["x0"] - tab.x * mm) < 1
    assert tab.y * mm - 0.5 <= lief["top"] < _top(ws, "Bezeichnung")
    assert all(w["bottom"] <= (tab.y + tab.hoehe) * mm + 1 for w in ws if w["text"].startswith("ART-"))


def test_layout_tabelle_rueckt_nach_unten_und_bricht_um():
    v = layout.standard()
    ohne = sicht_layout.seiten_aufteilen(_r(n=30), v)
    mit = sicht_layout.seiten_aufteilen(_r(n=30, bem=[(LANG, ""), (KURZ, "")]), v)
    assert sum(map(len, ohne)) == sum(map(len, mit)) == 30
    assert len(mit[0]) < len(ohne[0])


def test_layout_sehr_lang_eigene_seite_ohne_kopf_und_uebertrag():
    v = layout.standard()
    zeilen = [f"Zeile {i:02d} der langen Bemerkung zur Rechnung" for i in range(1, 46)]
    r = _r(n=3, bem=[("\n".join(zeilen), "")])
    pdf = sicht.erzeugen(r, "de", v)
    t = _seiten(pdf)
    assert len(t) == 2
    alles = "\n".join(t)
    for z in zeilen:
        assert alles.count(z) == 1, z
    assert "Bezeichnung" not in t[0] and "Übertrag" not in t[0]
    assert "Übertrag" not in t[1] and "Gesamtbetrag" in t[1]
    assert t[1].index("Zeile 45") < t[1].index("Bezeichnung")
    assert "1 von 2" in t[0] and "2 von 2" in t[1]
    teile = sicht_layout.seiten_aufteilen(r, v)
    assert [len(x) for x in teile] == [0, 3]
    tab = v.folgeseite.bausteine["positionen"]
    ws = _woerter(pdf, 1)
    assert all(w["bottom"] <= (tab.y + tab.hoehe) * mm + 1 for w in ws if w["text"].startswith("Zeile"))


def test_layout_folgeseite_schmaler_wird_neu_umbrochen():
    v = layout.standard()
    v.folgeseite.bausteine["positionen"].breite = 100
    r = _r(n=2, bem=[(" ".join(["Wort"] * 1500), "")])
    pdf = sicht.erzeugen(r, "de", v)
    tab = v.folgeseite.bausteine["positionen"]
    ws = _woerter(pdf, 1)
    assert max(w["x1"] for w in ws if w["text"] == "Wort") <= (tab.x + tab.breite) * mm + 0.5
    assert sum(s.split().count("Wort") for s in _seiten(pdf)) == 1500


def test_layout_platzhalter_blendet_bereich_aus():
    v = layout.standard()
    feld = layout.Element("text", 20, 230, 85, 10, text="Hinweis: {Bemerkung}", kennung="t1")
    v.seite1.felder.append(feld)
    r = _r(bem=[(KURZ, "")])
    r.spalten = {"Bemerkung": KURZ}
    t = _seiten(sicht.erzeugen(r, "de", v))[0]
    assert t.count("Lieferung gemäß") == 1  # nur im Textfeld
    assert sicht_layout.bemerkung_im_textfeld(r, v)
    # Platzhalter ohne Wert (keine solche Spalte): Bereich bleibt
    r.spalten = {}
    assert not sicht_layout.bemerkung_im_textfeld(r, v)
    assert _seiten(sicht.erzeugen(r, "de", v))[0].count("Lieferung gemäß") == 1
    # ausgeblendetes Textfeld zählt nicht, ein Feld nur auf der Folgeseite auch nicht
    r.spalten = {"Bemerkung": KURZ}
    feld.sichtbar = False
    assert not sicht_layout.bemerkung_im_textfeld(r, v)
    v.seite1.felder.remove(feld)
    feld.sichtbar = True
    v.folgeseite.felder.append(feld)
    assert not sicht_layout.bemerkung_im_textfeld(r, v)


# ------------------------------------------------------------------ echte CSV-Wege
def _blo_profil() -> dict:
    return yaml.safe_load((BSP / "profil-variante-blo.yaml").read_text(encoding="utf-8"))


def test_block_csv_textzeile_vor_erster_position_sichtbar(konfig, tmp_path):
    p = tmp_path / "v.csv"
    p.write_text(
        "Rechnungsnr;Datum;Kunde\nSK-2026-0416;06.10.2026;Hotel Beispiel GmbH\n\n"
        "Artikel;Menge;Einheit;Einzelpreis;USt-Satz\n"
        f"{KURZ};;;\nRoggenmischbrot 1000 g;12;Stk;3,40;7\n",
        encoding="utf-8",
    )
    (r,) = adapter_csv.lesen(p, _blo_profil(), konfig)
    rechnen.berechnen(r)
    assert any(t == KURZ for t, _c in r.bemerkungen) and KURZ.encode() in cii.erzeugen(r)
    for v in (None, layout.standard()):
        t = _seiten(sicht.erzeugen(r, "de", v))[0]
        assert t.count(KURZ) == 1
        assert t.index(KURZ) < t.index("Bezeichnung")
        assert "HRB 00000" not in t.split("Bezeichnung")[0]  # REG-Notiz der Konfiguration nicht über der Tabelle


def test_normaler_aufbau_bleibt_wie_heute(konfig):
    """Text vor der 1. Position steht im normalen Aufbau weiter in der Tabelle über Pos. 1 – nicht doppelt."""
    from .test_csv_zjp_textzeilen_0981 import CSV, _profil

    (r,) = adapter_csv.lesen(CSV, _profil(), konfig)
    rechnen.berechnen(r)
    assert any("Unser Lieferschein B-2026-1650:" in t for t, _c in r.bemerkungen)
    assert sicht.bemerkungen_fuer_sicht(r) == []
    for v in (None, layout.standard()):
        t = _seiten(sicht.erzeugen(r, "de", v))[0]
        assert t.count("Unser Lieferschein B-2026-1650:") == 1
        assert t.index("Bezeichnung") < t.index("Unser Lieferschein")


def test_normaler_aufbau_spalte_bemerkung_und_platzhalter(konfig, tmp_path):
    csv = tmp_path / "bem.csv"
    csv.write_text(
        "Rechnungsnr;Datum;Kunde;Strasse;PLZ;Ort;Artikel;Menge;Einheit;Einzelpreis;USt-Satz;Bemerkung\n"
        f"RE-9301;03.11.2026;Beispiel Handel GmbH;Beispielweg 1;10115;Berlin;Schraube;10;Stück;1,50;19;{KURZ}\n",
        encoding="utf-8",
    )
    fmt = ce.format_erkennen(csv)
    z = ce.spalten_vorschlagen(fmt.kopf, fmt.zeilen)
    assert z.get("BT-22") == "Bemerkung"
    p = ce.profil_bauen("BEM", csv, fmt, z, ce.steuer_vorschlag(ce.spalte(fmt, z["steuer"])),
                        ce.einheiten_vorschlag(ce.spalte(fmt, z["BT-130"])))
    (r,) = adapter_csv.lesen(csv, p, konfig)
    rechnen.berechnen(r)
    assert sicht.bemerkungen_fuer_sicht(r) == [KURZ]
    t = _seiten(sicht.erzeugen(r, "de"))[0]
    assert t.count(KURZ) == 1 and t.index(KURZ) < t.index("Bezeichnung")
    v = layout.standard()
    v.seite1.felder.append(layout.Element("text", 20, 230, 85, 10, text="{Bemerkung}", kennung="t1"))
    assert sicht_layout.bemerkung_im_textfeld(r, v)
    assert _seiten(sicht.erzeugen(r, "de", v))[0].count("Lieferung gemäß") == 1
