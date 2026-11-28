# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""1.0.0-rc3 Block 1: Prüfwerkzeug technisch ausgefallen -> „Zu prüfen“, nie ungeprüft in den Ausgang.

rc2 legte die Rechnung bei fehlenden Werkzeugen, Java-Fehler, Zeitlimit, Absturz oder fehlendem Bericht als
„nicht geprüft“ in den Ausgang. Jetzt: Status „pruefen“, Grund im Prüffall, Eingangsdateien nach „Zu prüfen“.
Ausdrücklich ausgeschaltete Prüfung (Einstellungen → Prüfung) bleibt wie bisher. Nur fiktive Daten."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from fakturafalter import anlernen, konfig as konfig_mod, pipeline, validierung

BSP = Path(__file__).resolve().parent.parent / "beispiele"
IND = BSP / "industrie"


@pytest.fixture
def scharf(monkeypatch):
    """Verhalten wie im ausgelieferten Programm (conftest schaltet es für Tests ohne Java ab)."""
    monkeypatch.setattr(pipeline, "OHNE_WERKZEUGE_PRUEFEN", True)


def _gueltig(d, werkzeug):
    return validierung.Pruefergebnis(str(d), werkzeug, True)


def _beide_gueltig(ds):
    return [_gueltig(d, w) for d in ds for w in pipeline._erwartete_werkzeuge(Path(d))]


def _nichts_im_ausgang(k):
    return not [p for p in k.ausgang.rglob("*") if p.is_file()] if k.ausgang.exists() else True


def _pruef_lage(k, lauf, teil):
    assert lauf.ergebnisse
    for e in lauf.ergebnisse:
        assert e.status == "pruefen" and e.pruefung == "nicht geprüft", e
        assert e.nicht_pruefbar and teil in e.nicht_pruefbar
        assert f"PRUEFEN: {e.nicht_pruefbar}" in e.hinweise
        assert e.dateien == [k.pruefen / f"{pipeline.sicherer_name(e.nummer)}.json"]
        fall = (k.pruefen / f"{pipeline.sicherer_name(e.nummer)}.json").read_text(encoding="utf-8")
        assert "konnte nicht laufen" in fall
    assert _nichts_im_ausgang(k)
    assert not list(k.eingang.iterdir())
    assert list(k.pruefen.glob("*.csv"))                 # Quelle liegt beim Prüffall
    assert not list(k.erledigt.glob("*")) if k.erledigt.exists() else True


def test_werkzeuge_fehlen_geht_nach_pruefen(konfig, eingang, scharf):
    eingang("variante-a_positionen_utf8.csv")
    lauf = pipeline.verarbeiten(sorted(konfig.eingang.iterdir()), konfig)
    _pruef_lage(konfig, lauf, "Prüfwerkzeuge nicht gefunden")


def test_pruefung_wirft_ausnahme(konfig, eingang, monkeypatch):
    monkeypatch.setattr(validierung, "bereit", lambda: True)

    def kaputt(ds, **kw):
        raise subprocess.TimeoutExpired("java", 900)

    monkeypatch.setattr(validierung, "pruefen", kaputt)
    eingang("variante-a_positionen_utf8.csv")
    lauf = pipeline.verarbeiten(sorted(konfig.eingang.iterdir()), konfig)
    _pruef_lage(konfig, lauf, "TimeoutExpired")


def test_kein_bericht(konfig, eingang, monkeypatch):
    monkeypatch.setattr(validierung, "bereit", lambda: True)
    monkeypatch.setattr(validierung, "pruefen", lambda ds, **kw: [])
    eingang("variante-a_positionen_utf8.csv")
    lauf = pipeline.verarbeiten(sorted(konfig.eingang.iterdir()), konfig)
    _pruef_lage(konfig, lauf, "kein Ergebnis")


def test_ein_werkzeug_fehlt_im_ergebnis(konfig, eingang, monkeypatch):
    """Mustang sagt gültig, von KoSIT kommt nichts: keine Freigabe (beide müssen bestehen)."""
    monkeypatch.setattr(validierung, "bereit", lambda: True)
    monkeypatch.setattr(validierung, "pruefen", lambda ds, **kw: [_gueltig(d, "Mustang") for d in ds])
    eingang("variante-a_positionen_utf8.csv")
    lauf = pipeline.verarbeiten(sorted(konfig.eingang.iterdir()), konfig)
    _pruef_lage(konfig, lauf, "kein Ergebnis von KoSIT")


def test_gemischt_gueltige_in_den_ausgang(konfig, eingang, monkeypatch):
    """Nur die Rechnung mit Werkzeugausfall geht nach „Zu prüfen“; geprüfte gültige gehen in den Ausgang."""
    monkeypatch.setattr(validierung, "bereit", lambda: True)

    def gemischt(ds, **kw):
        aus = []
        for d in ds:
            if "0102" in Path(d).name:
                aus.append(validierung.Pruefergebnis(str(d), "Mustang", False, ["Absturz"], technisch=True))
                aus.append(_gueltig(d, "KoSIT"))
            else:
                aus += [_gueltig(d, w) for w in pipeline._erwartete_werkzeuge(Path(d))]
        return aus

    monkeypatch.setattr(validierung, "pruefen", gemischt)
    eingang("variante-a_positionen_utf8.csv")
    lauf = pipeline.verarbeiten(sorted(konfig.eingang.iterdir()), konfig)
    st = {e.nummer: (e.status, e.pruefung) for e in lauf.ergebnisse}
    assert st.pop("RE-2026-0102") == ("pruefen", "nicht geprüft")
    assert st and set(st.values()) == {("ok", "gültig")}
    im_ausgang = sorted(p.name for p in konfig.ausgang.glob("*.pdf"))
    assert im_ausgang and not any("0102" in n for n in im_ausgang)
    assert (konfig.pruefen / "RE-2026-0102.json").exists()


def test_pruefung_aus_bleibt_wie_bisher(konfig, eingang, monkeypatch, scharf):
    """Ausdrücklich ausgeschaltet (Einstellungen → Prüfung): Ausgang ohne Prüfung, wie bis rc2."""
    monkeypatch.setattr(validierung, "bereit", lambda: True)
    monkeypatch.setattr(validierung, "pruefen", lambda *a, **kw: pytest.fail("darf nicht laufen"))
    konfig.nachpruefen = False
    eingang("variante-a_positionen_utf8.csv")
    lauf = pipeline.verarbeiten(sorted(konfig.eingang.iterdir()), konfig)
    assert lauf.ergebnisse and all(e.status == "ok" and e.pruefung == "" for e in lauf.ergebnisse)
    assert list(konfig.ausgang.glob("*.pdf"))


def test_freigeben_bei_ausfall_bleibt_prueffall(konfig, eingang, scharf, monkeypatch):
    eingang("variante-a_positionen_utf8.csv")
    lauf = pipeline.verarbeiten(sorted(konfig.eingang.iterdir()), konfig)
    nr = lauf.ergebnisse[0].nummer
    fall = konfig.pruefen / f"{pipeline.sicherer_name(nr)}.json"
    erg = pipeline.prueffall_freigeben(fall, konfig)                     # Werkzeuge fehlen weiter
    assert erg.status == "pruefen" and erg.dateien == [] and "konnte nicht laufen" in erg.nicht_pruefbar
    assert fall.exists() and _nichts_im_ausgang(konfig)
    monkeypatch.setattr(validierung, "bereit", lambda: True)               # Werkzeuge wieder da
    monkeypatch.setattr(validierung, "pruefen", lambda ds, **kw: _beide_gueltig(ds))
    erg = pipeline.prueffall_freigeben(fall, konfig)
    assert erg.status == "ok" and erg.pruefung == "gültig", erg.hinweise
    assert not fall.exists() and all(Path(d).parent == konfig.ausgang for d in erg.dateien)


def _nur_pdf_konfig(tmp_path):
    roh = yaml.safe_load((IND / "konfiguration-nur-pdf.yaml").read_text(encoding="utf-8"))
    roh["arbeitsordner"] = str(tmp_path / "lauf")
    pfad = tmp_path / "konfiguration.yaml"
    pfad.write_text(yaml.safe_dump(roh, allow_unicode=True), encoding="utf-8")
    k = konfig_mod.lade_konfig(pfad)
    k.ordner_anlegen()
    k.pfad_datei = pfad
    return k


def test_anlernen_speichert_bei_ausfall_nichts(tmp_path, scharf):
    """Anlernen: Prüfung fällt aus -> nichts in den Ausgang, Vorlage nicht gespeichert, Meldung nennt den Grund."""
    k = _nur_pdf_konfig(tmp_path)
    s = anlernen.Sitzung(shutil.copy(IND / "eingang" / "NB-26-1001.pdf", k.eingang), k)
    for f in s.fehlende():
        s.bestaetigen(f)
    assert s.fertig()
    erg, v = s.speichern(k.pfad_datei)
    assert v is None and erg.status == "pruefen"
    assert "konnte nicht laufen" in anlernen.erste_meldung(erg.hinweise)
    assert _nichts_im_ausgang(k) and (k.eingang / "NB-26-1001.pdf").exists()
    assert not k.pdf_profile or not any(p.get("vorlagen") for p in k.pdf_profile)


# ------------------------------------------------------------------ echte Werkzeuge, echter Ausfall
braucht_werkzeuge = pytest.mark.skipif(
    not all(validierung.verfuegbar().values()), reason="Prüfwerkzeuge (Java, Mustang, KoSIT) nicht gefunden"
)


@pytest.mark.validierung
@braucht_werkzeuge
def test_echt_java_startet_nicht(konfig, eingang, monkeypatch):
    """Java-Fehler: FAKTURAFALTER_JAVA zeigt auf ein Programm, das sofort mit Fehler endet."""
    monkeypatch.setenv("FAKTURAFALTER_JAVA", "/bin/false" if os.name != "nt" else "cmd /c exit 1")
    eingang("variante-a_positionen_utf8.csv")
    lauf = pipeline.verarbeiten(sorted(konfig.eingang.iterdir()), konfig)
    _pruef_lage(konfig, lauf, "konnte nicht laufen")


@pytest.mark.validierung
@braucht_werkzeuge
def test_echt_zeitlimit(konfig, eingang, monkeypatch):
    monkeypatch.setattr(validierung, "ZEITLIMIT", 0.01)
    eingang("variante-a_positionen_utf8.csv")
    lauf = pipeline.verarbeiten(sorted(konfig.eingang.iterdir()), konfig)
    _pruef_lage(konfig, lauf, "konnte nicht laufen")


# ------------------------------------------------------------------ Einstellungen ohne Werkzeuge
def test_einstellung_ohne_werkzeuge_ausschaltbar(tmp_path, monkeypatch):
    """Ohne Werkzeuge war der Haken bis rc2 gesperrt – jetzt lässt er sich bewusst ausschalten."""
    from PySide6.QtWidgets import QCheckBox, QLabel

    from fakturafalter.gui import texte
    from fakturafalter.gui.app import anwendung
    from fakturafalter.gui.einstellungen import Einstellungen
    from fakturafalter.gui.hauptfenster import Hauptfenster

    qapp = anwendung()
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    texte.sprache_setzen("de")
    cfg = Path(shutil.copytree(BSP, tmp_path / "cfg"))
    d = yaml.safe_load((cfg / "konfiguration.yaml").read_text(encoding="utf-8"))
    d["ordner"] = {n: str(tmp_path / n) for n in ("eingang", "ausgang", "erledigt", "fehler", "pruefen")}
    (cfg / "konfiguration.yaml").write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
    fenster = Hauptfenster(cfg / "konfiguration.yaml", tray_erlaubt=False)
    try:
        assert fenster.l_pruefmodul.text() == "Prüfung: Werkzeuge fehlen"
        dlg = Einstellungen(fenster)
        np = dlg.findChild(QCheckBox, "nach_erstellung_pruefen")
        assert np.isEnabled() and np.isChecked()
        assert any("statt ungeprüft in den Ausgang" in lb.text() for lb in dlg.findChildren(QLabel))
        np.setChecked(False)
        assert dlg.ergebnis()["optionen"]["nach_erstellung_pruefen"] is False
        dlg.reject()
        dlg.deleteLater()
    finally:
        fenster.beenden()
        qapp.processEvents()
