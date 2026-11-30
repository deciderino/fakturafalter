# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc6: Der Hinweis „Es gibt keinen Kundenstamm mehr“ erscheint genau einmal (fiktive Daten, offline)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from fakturafalter.konfig import KUNDENSTAMM_GESEHEN, KUNDENSTAMM_HINWEIS, lade_konfig

START = (
    Path(__file__).resolve().parent.parent
    / "src"
    / "fakturafalter"
    / "ressourcen"
    / "start"
    / "konfiguration.yaml"
)


def _konfig(tmp_path: Path, **optionen) -> Path:
    ziel = tmp_path / "konfiguration.yaml"
    shutil.copy(START, ziel)
    d = yaml.safe_load(ziel.read_text(encoding="utf-8"))
    d.setdefault("optionen", {}).update(optionen)
    ziel.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
    return ziel


def test_hinweis_ohne_merker(tmp_path):
    k = lade_konfig(_konfig(tmp_path, xrechnung_zusatz=True, xrechnung_liste=[]))
    assert k.konfig_hinweise == [KUNDENSTAMM_HINWEIS]
    assert k.xrechnung_zusatz is True


def test_kein_hinweis_mit_merker(tmp_path):
    k = lade_konfig(
        _konfig(tmp_path, xrechnung_zusatz=True, xrechnung_liste=[], **{KUNDENSTAMM_GESEHEN: True})
    )
    assert k.konfig_hinweise == []
    assert k.xrechnung_zusatz is True  # Schalter bleibt


def test_kein_hinweis_mit_liste(tmp_path):
    liste = [{"name": "Stadtverwaltung Musterhausen", "nummer": "K-1002"}]
    k = lade_konfig(_konfig(tmp_path, xrechnung_zusatz=True, xrechnung_liste=liste))
    assert k.konfig_hinweise == []


def test_oberflaeche_zeigt_einmal_und_merkt(tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    from PySide6.QtWidgets import QMessageBox

    from fakturafalter.gui.app import anwendung
    from fakturafalter.gui.hauptfenster import Hauptfenster

    app = anwendung()
    gezeigt: list[str] = []
    monkeypatch.setattr(
        QMessageBox, "information", staticmethod(lambda _e, _t, text, *a, **k: gezeigt.append(text))
    )
    pfad = _konfig(tmp_path, xrechnung_zusatz=True, xrechnung_liste=[])
    for _runde in range(
        2
    ):  # zweimal starten; die Hinweise kommen über den Start-Timer des Hauptfensters
        monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
        f = Hauptfenster(pfad, tray_erlaubt=False, auto_start=False)
        for _i in range(5):
            app.processEvents()
        f.beenden()
        f.deleteLater()
        app.processEvents()
    assert gezeigt.count(KUNDENSTAMM_HINWEIS) == 1
    d = yaml.safe_load(pfad.read_text(encoding="utf-8"))
    assert d["optionen"][KUNDENSTAMM_GESEHEN] is True
    assert d["optionen"]["xrechnung_zusatz"] is True  # nichts still umgestellt
    assert lade_konfig(pfad).konfig_hinweise == []
