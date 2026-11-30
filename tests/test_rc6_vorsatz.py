# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc6: „Vorsätze wie „Beschreibung:“ … weglassen“ – eine Stelle im Schritt „Textzeilen“, gespeichert für jeden
Aufbau (bis rc5 ging der Haken im Block-Modus beim Speichern verloren). Fiktive Daten (tests/daten_rc6), offline."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path

import pytest
import yaml

pytest.importorskip("PySide6")

from fakturafalter import csv_einrichtung as ce

from .test_gui import BEISPIELE, fenster, konfig_datei, qapp  # noqa: F401 – Fixtures

DATEN = Path(__file__).resolve().parent / "daten_rc6"
LABEL = "Vorsätze wie „Beschreibung:“ und „Art.-Nr.“ auf der Rechnung weglassen"


def assistent(
    fenster, qapp, datei: Path, haken: bool | None = None, profil: dict | None = None, **auswahl
):
    """Echter Assistent bis vor die Probe; ``haken`` setzt den Schalter im Schritt „Textzeilen“."""
    from fakturafalter.gui.datenassistent import CsvAssistent

    a = CsvAssistent(fenster, fenster, profil)
    a.show()
    a.datei_setzen(datei)
    if not profil:
        a.name.setText("rc6-" + datei.stem)
    qapp.processEvents()
    for i, (st, _n) in enumerate(a._folge()):
        if st == 5:
            break
        a.gehe(i)
        qapp.processEvents()
        if st == 3:
            for name, wert in auswahl.items():
                b = getattr(a, name)
                b.setCurrentIndex(b.findData(wert))
            if haken is not None:
                assert a.c_kommentar_ohne.isVisible()
                a.c_kommentar_ohne.setChecked(haken)
    return a


def test_schalter_nur_einmal_im_schritt_textzeilen(fenster, qapp):
    from PySide6.QtWidgets import QCheckBox

    for datei in ("a_normal_textzeile.csv", "c_block_textzeile.csv"):
        a = assistent(fenster, qapp, DATEN / datei)
        treffer = [
            c for c in a.findChildren(QCheckBox) if "Vorsatz" in c.text() or "Vorsätze" in c.text()
        ]
        assert treffer == [a.c_kommentar_ohne]
        assert a.c_kommentar_ohne.text() == LABEL
        tip = a.c_kommentar_ohne.toolTip()
        assert "„Farbe schwarz“ statt „Beschreibung: Farbe schwarz“" in tip and "XML" in tip
        # sitzt im Schritt „Textzeilen“ direkt unter „Text ohne Menge/Preis kommt nach“
        seite_textzeilen = a.stapel.widget(3)
        assert seite_textzeilen.isAncestorOf(a.c_kommentar_ohne)
        assert not a.stapel.widget(4).isAncestorOf(a.c_kommentar_ohne)
        lay = a.f_textziel.parentWidget().layout()
        assert lay.indexOf(a.c_kommentar_ohne) == lay.indexOf(a.f_textziel) + 1
        a.reject()


def test_englisch(fenster, qapp):
    from fakturafalter.gui import texte

    texte.sprache_setzen("en")
    try:
        a = assistent(fenster, qapp, DATEN / "c_block_textzeile.csv")
        assert (
            a.c_kommentar_ohne.text()
            == "Leave out prefixes such as “Description:” and “Item no.” on the invoice"
        )
        assert a.c_kommentar_ohne.toolTip().startswith("Below the line item only the text is shown")
        a.reject()
    finally:
        texte.sprache_setzen("de")


def test_alter_text_entfernt():
    from fakturafalter.gui import texte

    src = Path(texte.__file__).read_text(encoding="utf-8")
    assert "Bezeichnungen bei Kommentarzeilen ausblenden" not in src
    assert "Unterzeilen ohne Vorsatz anzeigen" not in src


@pytest.mark.parametrize("datei", ["c_block_textzeile.csv", "d_block_beschreibungsspalte.csv"])
def test_block_haken_wird_gespeichert(fenster, qapp, datei):
    """GUI: Haken im Block-Modus setzen, speichern, die Profildatei enthält sicht."""
    a = assistent(fenster, qapp, DATEN / datei, haken=True)
    assert a.art == "bloecke"
    folge = a._folge()
    a.gehe(next(i for i, (st, _n) in enumerate(folge) if st == 5))  # Probe
    qapp.processEvents()
    a.b_weiter.click()  # „Speichern“
    qapp.processEvents()
    assert a.gespeichert and a.gespeichert.exists()
    p = yaml.safe_load(a.gespeichert.read_text(encoding="utf-8"))
    assert p["aufbau"]["art"] == "bloecke"
    assert p["sicht"]["kommentar_ohne_bezeichnungen"] is True
    assert {"positionsnummer", "einheit", "menge_exakt", "felder"} <= set(p["sicht"])
    a.reject()


def test_block_ohne_haken_sicht_wie_standard(fenster, qapp):
    a = assistent(fenster, qapp, DATEN / "c_block_textzeile.csv", haken=False)
    p = a.profil()
    assert p["sicht"] == ce.sicht_standard()
    a.reject()


def test_satzart_speichert_sicht(fenster, qapp):
    a = assistent(fenster, qapp, BEISPIELE / "variante-b_wawi_cp1252.csv", haken=True)
    assert a.art == "satzart"
    assert a.profil()["sicht"]["kommentar_ohne_bezeichnungen"] is True
    a.reject()


def test_block_profil_aendern_behaelt_und_aendert_sicht(fenster, qapp):
    """Vorhandenes Block-Profil ändern: der gespeicherte Haken steht wieder im Assistenten und wird gespeichert."""
    alt = yaml.safe_load((DATEN / "profil-rc5-block-c.yaml").read_text(encoding="utf-8"))
    alt["sicht"] = dict(
        ce.sicht_standard(),
        kommentar_ohne_bezeichnungen=True,
        felder={"BT-153": {"titel": "Artikel"}},
    )
    a = assistent(fenster, qapp, DATEN / "c_block_textzeile.csv", profil=alt)
    assert a.c_kommentar_ohne.isChecked()
    p = a.profil()
    assert p["sicht"]["kommentar_ohne_bezeichnungen"] is True
    a.c_kommentar_ohne.setChecked(False)
    assert a.profil()["sicht"]["kommentar_ohne_bezeichnungen"] is False
    a.reject()


def test_profil_bauen_bloecke_standard_wie_profil_bauen():
    fmt = ce.format_erkennen(DATEN / "c_block_textzeile.csv")
    p = ce.profil_bauen_bloecke("x", DATEN / "c_block_textzeile.csv", fmt, [], {}, {}, {}, {})
    assert p["sicht"] == ce.sicht_standard()
    q = ce.profil_bauen_bloecke(
        "x",
        DATEN / "c_block_textzeile.csv",
        fmt,
        [],
        {},
        {},
        {},
        {},
        sicht={"kommentar_ohne_bezeichnungen": True},
    )
    assert q["sicht"] == {"kommentar_ohne_bezeichnungen": True}
