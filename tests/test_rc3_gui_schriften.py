# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S4: Schriftauswahl im Layouteditor, eigene Schrift hinzufügen, Verwalten in den Einstellungen (offscreen)."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from fakturafalter import layout, schriften  # noqa: E402
from fakturafalter.gui import texte  # noqa: E402

from .schrift_bau import bauen  # noqa: E402
from .test_gui import fenster, konfig_datei  # noqa: E402,F401
from .test_gui_layout import editor, qapp  # noqa: E402,F401


def test_s44_schriftauswahl_layout(editor, qapp):
    w = editor
    cb = w.f_schrift
    daten = [cb.itemData(i) for i in range(cb.count())]
    assert daten[:3] == list(schriften.MITGELIEFERT) and daten[-1] == w.HINZU
    assert cb.currentData() == schriften.STANDARD and cb.height() >= 48
    cb.setCurrentIndex(cb.findData("Noto Serif"))
    cb.activated.emit(cb.currentIndex())
    qapp.processEvents()
    assert w.vorlage.schriftart == "Noto Serif"
    assert w.ergebnis()["schriftart"] == "Noto Serif"
    cb.setCurrentIndex(cb.findData(schriften.STANDARD))
    cb.activated.emit(cb.currentIndex())
    assert "schriftart" not in w.ergebnis()  # Standard = kein Schlüssel (alte Layouts gleich)


def test_s44_eigene_schrift_hinzufuegen_und_textfeld(editor, qapp, tmp_path):
    w = editor
    normal = bauen(tmp_path / "haus.ttf", familie="Haus Grotesk")
    fett = bauen(tmp_path / "haus-b.ttf", familie="Haus Grotesk", stil="Bold", bold=True)
    fam = w.schrift_hinzufuegen([fett, normal])  # Reihenfolge egal: das höhere Gewicht ist Fett
    assert fam == "Haus Grotesk"
    assert set(w.vorlage.schriften[fam]) == {"normal", "normal_sha256", "fett", "fett_sha256"}
    assert (w.basis / "schriften" / "schriften.yaml").is_file()
    assert w.f_schrift.findData(fam) >= 0
    w.feld_hinzufuegen("text")
    qapp.processEvents()
    e = w.element()
    assert e.art == "text" and w.e_schrift.isVisibleTo(w)
    w.e_schrift.setCurrentIndex(w.e_schrift.findData(fam))
    w.e_schrift.activated.emit(w.e_schrift.currentIndex())
    assert e.schriftart == fam
    erg = w.ergebnis()
    assert erg["schriften"][fam]["normal"].startswith("schriften/")
    assert layout.aus_dict(erg, w.basis).seite1.felder[-1].schriftart == fam


def test_s44_abgelehnte_schrift(editor, qapp, tmp_path, monkeypatch):
    w = editor
    gesehen = []
    monkeypatch.setattr(w, "toast", lambda art, titel, detail="": gesehen.append((art, titel, detail)))
    assert w.schrift_hinzufuegen([bauen(tmp_path / "g.ttf", fstype=2)]) is None
    assert gesehen and gesehen[0][0] == "fehler" and "nicht in PDF-Dateien eingebettet" in gesehen[0][2]
    assert w.schrift_hinzufuegen([]) is None  # Dialog abgebrochen


def test_s44_fehlende_schrift_gelber_hinweis(qapp, tmp_path):
    from fakturafalter.gui import thema
    from fakturafalter.gui.layouteditor import LayoutEditor

    texte.sprache_setzen("de")
    c = thema.anwenden(qapp, "dunkel")
    roh = layout.standard().als_dict()
    roh["schriftart"] = "Hausschrift"
    roh["schriften"] = {"Hausschrift": {"normal": "schriften/hausschrift-normal-0000000000.ttf"}}
    w = LayoutEditor(None, c, roh, tmp_path, profil="Musterwerk GmbH")
    w.show()
    qapp.processEvents()
    try:
        assert w.schrift_fehlt.isVisibleTo(w) and "Hausschrift" in w.schrift_fehlt.text()
        assert w.b_schrift_fehlt.isVisibleTo(w)
        assert w.f_schrift.currentText() == "Hausschrift (fehlt)"
        datei = bauen(tmp_path / "h.ttf", familie="Hausschrift")
        w.schrift_dialog = lambda: [datei]
        w.b_schrift_fehlt.click()  # Knopf im gelben Hinweis
        qapp.processEvents()
        assert w.vorlage.schriftart == "Hausschrift"
        qapp.processEvents()
        assert not w.schrift_fehlt.isVisibleTo(w)
    finally:
        w.close()
        w.deleteLater()
        qapp.processEvents()
        thema.anwenden(qapp, "hell")


def test_s44_einstellungen_eigene_schriften(fenster, qapp, tmp_path):  # noqa: F811
    from fakturafalter.gui.einstellungen import Einstellungen

    basis = fenster.k.basis
    e = schriften.hinzufuegen(bauen(tmp_path / "a.ttf", familie="Alpha Sans"), basis, probe=False)
    schriften.hinzufuegen(bauen(tmp_path / "b.ttf", familie="Beta Serif"), basis, probe=False)
    d = Einstellungen(fenster, "Absender")
    lay_roh = layout.standard().als_dict()
    lay_roh.update(schriftart="Alpha Sans", schriften={"Alpha Sans": e.eintrag})
    d.abs_slots[0]["layout"] = lay_roh
    d._schriften_liste()
    d.show()
    qapp.processEvents()
    from PySide6.QtWidgets import QPushButton

    alpha = d.findChild(QPushButton, "schrift_entfernen_Alpha Sans")
    beta = d.findChild(QPushButton, "schrift_entfernen_Beta Serif")
    assert alpha is not None and not alpha.isEnabled()  # benutzt
    assert beta is not None and beta.isEnabled()
    beta.click()
    qapp.processEvents()
    assert "Beta Serif" not in schriften.index_laden(basis)
    d.reject()
    d.deleteLater()
    qapp.processEvents()


# ------------------------------------------------------------------ Nachtrag: Meldungen auf Englisch
def test_s4a_meldungen_uebersetzt():
    import re

    for m in schriften.MELDUNGEN:
        assert m in texte.EN, m
        assert set(re.findall(r"\{(\w+)\}", m)) == set(re.findall(r"\{(\w+)\}", texte.EN[m]))


def test_s4a_ablehnung_englisch(editor, qapp, tmp_path, monkeypatch):
    w = editor
    gesehen = []
    monkeypatch.setattr(w, "toast", lambda art, titel, detail="": gesehen.append((art, titel, detail)))
    texte.sprache_setzen("en")
    try:
        assert w.schrift_hinzufuegen([bauen(tmp_path / "g.ttf", familie="Sperr Sans", fstype=2)]) is None
        assert w.schrift_hinzufuegen([bauen(tmp_path / "o.ttf", ohne="€ß")]) is None
        assert w.schrift_hinzufuegen([bauen(tmp_path / "v.ttf", variabel=True)]) == "Probe Grotesk"
    finally:
        texte.sprache_setzen("de")
    assert gesehen[0][1] == "Font not added" and "must not be embedded" in gesehen[0][2] and "Sperr Sans" in gesehen[0][2]
    assert "lacks characters an invoice needs: € ß" in gesehen[1][2]
    assert "Variable font: regular was created from it (weight 400)." in gesehen[2][2]
    assert "Variable font: bold" in gesehen[2][2] and "Variable Schrift" not in gesehen[2][2]
