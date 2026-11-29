# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc4: Feldkatalog beim PDF-Anlernen – „Weiteres Feld hinzufügen …“ bietet Fälligkeitsdatum (BT-9) und Rundungsbetrag
(BT-114) an; die Vorlage lernt die Rahmen, ein Nur-PDF-Lauf liest sie. Fiktive Belege (Normteile Brückner GmbH, erzeugt
mit dem Beispielgenerator, plus zwei zusätzliche Zeilen)."""

import importlib.util
import shutil
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
import yaml

from fakturafalter import adapter_pdf, anlernen, cii, feldkatalog, konfig, pdferkennung, rechnen

IND = Path(__file__).resolve().parents[1] / "beispiele" / "industrie"


@pytest.fixture(scope="module")
def generator():
    spec = importlib.util.spec_from_file_location("ind_erzeuge", IND / "erzeuge_beispiele.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    sys.path.insert(0, str(IND.parent / "pdf-erkennung"))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.pop(0)
    return mod


def _pdf(generator, ziel: Path, index: int, faellig: str, rundung: str | None = None) -> Path:
    """Rechnung ``index`` des Generators mit „Fällig am“ (und optional Rundung/Zu zahlen) unter dem Summenblock."""
    r = generator.rechnungen()[index]
    basis = generator.Blatt

    class Blatt(basis):
        def fertig(self):
            self.t(50, 600, "Fällig am:", 9)
            self.t(120, 600, faellig, 9)
            if rundung:
                brutto = r.netto + r.ust
                self.t(380, 620, "Rundung", 9)
                self.t(545, 620, rundung, 9, rechts=True)
                zahl = brutto + Decimal(rundung.replace(",", "."))
                self.t(380, 634, "Zu zahlen EUR", 9, fett=True)
                self.t(545, 634, generator.de(zahl), 9, fett=True, rechts=True)
            return super().fertig()

    generator.Blatt = Blatt
    try:
        pfad = ziel / f"{r.nr}.pdf"
        generator.zeichnen(r, pfad)
    finally:
        generator.Blatt = basis
    return pfad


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


def _klick(s, wert: str, feld: str):
    (w,) = [w for w in s.woerter(0) if w.t == wert]
    text, ws = s.wort_an(0, (w.x0 + w.x1) / 2, w.top + 2)
    return s.setzen(feld, text, ws)


def test_katalogfelder_im_pdf_assistenten_angeboten():
    ids = {f for _g, fs in anlernen.ZUSATZ_GRUPPEN for f in fs}
    assert {"BT-9", "BT-114", "BT-45", "BT-54", "BT-57", "BT-58", "BT-71", "BT-76", "BT-165", "BT-79", "BT-82"} <= ids
    assert pdferkennung.feldtyp("BT-9") == "datum" and pdferkennung.feldtyp("BT-114") == "betrag"
    assert {f for f in feldkatalog.pdf_felder()} <= set(anlernen.ZUSATZFELDER)
    assert all(not p for _n, _t, p in anlernen.ZUSATZFELDER.values())  # alle freiwillig


def test_faelligkeitsdatum_aus_dem_pdf_in_die_xml(k, generator):
    pdf = _pdf(generator, k.eingang, 0, "18.12.2026")
    s = anlernen.Sitzung(pdf, k)
    s.zusatzfeld_hinzufuegen("BT-9")
    vs = _klick(s, "18.12.2026", "BT-9")
    assert vs.status == "erkannt" and vs.bereich is not None
    for f in s.fehlende():
        s.bestaetigen(f)
    r = s.rechnung()
    assert r.zahlung.faellig == date(2026, 12, 18)  # Datum aus dem Druck, nicht Rechnungsdatum + 30 Tage
    assert not [h for h in r.hinweise if h.stufe in ("pruefen", "fehler")], [str(h) for h in r.hinweise]
    assert 'format="102">20261218<' in cii.erzeugen(r).decode()


def test_vorlage_lernt_faelligkeitsdatum_und_nur_pdf_liest_es(k, generator):
    s = anlernen.Sitzung(_pdf(generator, k.eingang, 0, "18.12.2026"), k)
    s.zusatzfeld_hinzufuegen("BT-9")
    _klick(s, "18.12.2026", "BT-9")
    for f in s.fehlende():
        s.bestaetigen(f)
    erg, v = s.speichern(k.pfad_datei)
    assert erg.status == "ok", erg.hinweise
    assert v["felder"]["BT-9"]["typ"] == "datum" and v["felder"]["BT-9"]["lage"] == "bereich"
    v["statistik"]["folge_treffer"] = 1
    pdferkennung.vorlage_speichern(v, s.profil)
    s.profil["pdf_erkennung"] = {"nur_pdf": True, "nur_pdf_ab": 1}
    zweite = _pdf(generator, k.eingang, 1, "30.12.2026")
    r, grund = pdferkennung.nur_pdf(zweite, pdferkennung.zeilen_aus(adapter_pdf.seiten_lesen(zweite)), [s.profil], k)
    assert r is not None, grund
    assert r.zahlung.faellig == date(2026, 12, 30)
    rechnen.berechnen(r)
    assert r.status == "ok", [str(h) for h in r.hinweise]


def test_rundungsbetrag_aus_dem_pdf_geht_in_den_zahlbetrag(k, generator):
    pdf = _pdf(generator, k.eingang, 0, "18.12.2026", rundung="-0,02")
    s = anlernen.Sitzung(pdf, k)
    s.zusatzfeld_hinzufuegen("BT-114")
    vs = _klick(s, "-0,02", "BT-114")
    assert vs.status == "erkannt"
    s.zusatzfeld_hinzufuegen("BT-115")
    _klick(s, [w.t for w in s.woerter(0) if w.t.startswith("1.0") and w.top > 600][0], "BT-115")
    for f in s.fehlende():
        s.bestaetigen(f)
    r = s.rechnung()
    assert r.rundung == Decimal("-0.02")
    rechnen.berechnen(r)
    assert r.summen.rundung == Decimal("-0.02") and r.summen.zahlbar == r.summen.brutto + Decimal("-0.02")
    assert r.kontrolle["BT-115"] == r.summen.zahlbar
    assert r.status == "ok", [str(h) for h in r.hinweise]
    assert "<ram:RoundingAmount>-0.02</ram:RoundingAmount>" in cii.erzeugen(r).decode()
