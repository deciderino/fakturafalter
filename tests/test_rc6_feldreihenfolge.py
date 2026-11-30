# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc6 (t278u): Reihenfolge der Feldliste in der Spaltenzuordnung – zuerst die Pflichtangaben, dann die übrigen Felder
in Gruppen, je Gruppe aufsteigend nach BT-Nummer; eigene Zusatzfelder direkt hinter ihrem BT-Feld."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from fakturafalter import csv_einrichtung as ce

PFLICHT_ZEILE = ["BT-153", "BT-129", "BT-146", "steuer", "BT-1", "BT-2", "BT-44"]


def _bt(fid: str) -> tuple:
    return ce.feld_sortierung(fid)


def test_pflichtangaben_zuerst_und_vollstaendig():
    assert ce.GRUPPE_REIHENFOLGE[0] == "pflicht"
    assert ce.felder_in_gruppe("pflicht", wiederholend=True) == PFLICHT_ZEILE
    assert ce.felder_in_gruppe("pflicht", wiederholend=False) == ["BT-1", "BT-2", "BT-44"]
    pflicht = {f[0] for f in ce.FELDER if f[4]}
    assert pflicht == set(PFLICHT_ZEILE)
    # jede Pflichtangabe steht genau einmal in der Liste, nicht noch einmal in ihrer Gruppe
    alle = ce.suche_felder("", wiederholend=True, weitere=True)
    assert alle[: len(PFLICHT_ZEILE)] == PFLICHT_ZEILE
    assert len(alle) == len(set(alle))
    kopf = ce.suche_felder("", wiederholend=False, weitere=True)
    assert {f[0] for f in ce.FELDER} == set(alle) | set(kopf)  # Steuerblock je Satz nur in Kopfblöcken


@pytest.mark.parametrize("gruppe", [g for g in ce.GRUPPE_REIHENFOLGE if g != "pflicht"])
@pytest.mark.parametrize("wiederholend", [True, False])
def test_je_gruppe_aufsteigend_nach_bt(gruppe, wiederholend):
    ids = ce.felder_in_gruppe(gruppe, wiederholend=wiederholend)
    schluessel = [_bt(f) for f in ids]
    assert schluessel == sorted(schluessel), (gruppe, ids)
    echte = [f for f in ids if f.startswith("BT-")]
    zahlen = [(ce._bt_zahl(f), f) for f in echte]
    assert zahlen == sorted(zahlen, key=lambda x: _bt(x[1]))


def test_eigene_zusatzfelder_direkt_hinter_ihrem_bt_feld():
    kunde = ce.felder_in_gruppe("kunde", wiederholend=False)
    # BT-44 steht oben bei den Pflichtangaben; seine Namenszeilen eröffnen die Gruppe „Käufer“
    assert kunde[:2] == ["kunden_name_2", "kunden_name_3"]
    assert kunde[2] == "kundennummer"  # Käuferkennung BT-46
    assert kunde.index("hausnummer") == kunde.index("BT-50") + 1
    lief = ce.felder_in_gruppe("lieferung", wiederholend=False)
    assert lief.index("liefer_hausnummer") == lief.index("BT-75") + 1
    pos = ce.felder_in_gruppe("position", wiederholend=True)
    assert pos.index("ust_position") == pos.index("gesamtpreis_position") + 1
    assert pos.index("gesamtpreis_position") == pos.index("BT-130") + 1  # BT-131 zwischen BT-130 und BT-132
    assert pos.index("zeilenart") == pos.index("BT-136") - 1
    assert pos[-2:] == ["zeichnungsnummer", "index"]  # Artikelmerkmale BT-160/161
    beleg = ce.felder_in_gruppe("beleg", wiederholend=False)
    assert beleg[beleg.index("BT-5") + 1: beleg.index("BT-5") + 3] == ["kurs", "kursdatum"]
    weitere = ce.weitere_felder(True)
    assert weitere.index("BT-18-1") < weitere.index("BT-20")
    assert weitere.index("BT-49-1") == weitere.index("BT-45") + 1


def test_feldsuche_zeigt_pflichtgruppe_oben(qapp):
    from PySide6.QtCore import Qt

    from fakturafalter.gui.feldsuche import FeldSuche

    fs = FeldSuche(wiederholend=True)
    texte = [fs.liste.item(i).text() for i in range(fs.liste.count())]
    ids = [fs.liste.item(i).data(Qt.ItemDataRole.UserRole) for i in range(fs.liste.count())]
    assert texte[0] == "– nicht verwenden –"
    assert texte[1] == "Pflichtangaben"
    assert ids[2:9] == PFLICHT_ZEILE
    assert all(t.endswith(" *") for t in texte[2:9])
    assert texte[9] == "Position"
    fs_kopf = FeldSuche(wiederholend=False)
    ids_k = [fs_kopf.liste.item(i).data(Qt.ItemDataRole.UserRole) for i in range(fs_kopf.liste.count())]
    assert ids_k[2:5] == ["BT-1", "BT-2", "BT-44"]


def test_auswahlliste_normaler_aufbau_gleiche_reihenfolge(qapp):
    from PySide6.QtWidgets import QComboBox

    from fakturafalter.gui import datenassistent as da

    b = QComboBox()
    da._feldliste_gruppiert(b)
    daten = [b.itemData(i) for i in range(b.count())]
    texte = [b.itemText(i) for i in range(b.count())]
    assert texte[0] == "Pflichtangaben"
    assert daten[1:8] == PFLICHT_ZEILE


from .test_gui import qapp  # noqa: E402,F401 – Fixture
