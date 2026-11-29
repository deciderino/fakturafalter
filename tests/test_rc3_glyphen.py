# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""1.0.0-rc3: Zeichen, die gedruckt werden und in der Schrift fehlen, schicken die Rechnung nach „Zu prüfen“.

Bis rc3-Stand davor druckte ReportLab für ein fehlendes Zeichen (z. B. ², ×, → in einer eigenen Schrift) still ein
Platzhalterkästchen. Jetzt nennt der Prüfgrund das Zeichen und die Schrift (Deutsch, in der Oberfläche auch
Englisch). Keine neue Option. Nur fiktive Daten; Testschriften mit fontTools erzeugt."""

import copy
import itertools
import re
import shutil
from pathlib import Path

import yaml

from fakturafalter import beispielrechnung, layout, pipeline, schriften, sicht
from fakturafalter.gui import texte

from .schrift_bau import bauen

ROOT = Path(__file__).resolve().parents[1]
BSP = ROOT / "beispiele"


def _roh() -> dict:
    return yaml.safe_load((BSP / "layout" / "layout-beispiel.yaml").read_text(encoding="utf-8"))["layout"]


_ZAEHLER = itertools.count(1)


def _mit_schrift(tmp_path, ohne="²×→", **kw):
    """Layout mit eigener Schrift „Haus Grotesk <n>“, der die Zeichen ``ohne`` fehlen (Pflichtzeichen sind da).
    Der Name ist je Aufruf neu: ReportLab ordnet eine zweite Schrift mit gleichem PostScript-Namen in derselben
    Sitzung still der ersten zu."""
    k = tmp_path / "konf"
    name = f"Haus Grotesk {next(_ZAEHLER)}"
    e = schriften.hinzufuegen(bauen(tmp_path / "h.ttf", familie=name, ohne=ohne), k, probe=False)
    roh = _roh()
    roh["schriftart"] = e.familie
    roh["schriften"] = {e.familie: e.eintrag}
    roh.update(kw)
    shutil.copytree(BSP / "layout", k / "layout", dirs_exist_ok=True)
    return k, roh


def _rechnung(text="Platte 2 m² × 3 → fertig"):
    r = beispielrechnung.rechnung()
    r.positionen[0].bezeichnung = text
    return r


def test_s4g_fehlende_zeichen_werden_gefunden(tmp_path):
    k, roh = _mit_schrift(tmp_path)
    v = layout.laden(roh, k)
    fehlt = sicht.fehlende_zeichen(_rechnung(), vorlage=v)
    assert fehlt == {roh["schriftart"]: {"²", "×", "→"}}


def test_s4g_ohne_fehlende_zeichen_leer(tmp_path):
    k, roh = _mit_schrift(tmp_path, ohne="")
    assert sicht.fehlende_zeichen(_rechnung(), vorlage=layout.laden(roh, k)) == {}
    assert sicht.fehlende_zeichen(_rechnung("Platte 2 m²")) == {}  # Standardlayout, Liberation Sans hat ²


def test_s4g_nur_was_gedruckt_wird(tmp_path):
    k, roh = _mit_schrift(tmp_path)
    r = beispielrechnung.rechnung()
    assert sicht.fehlende_zeichen(r, vorlage=layout.laden(roh, k)) == {}  # Beispielrechnung ohne die Zeichen
    # Zeichen im Textfeld, das ausgeblendet ist: wird nicht gedruckt -> nicht gemeldet
    roh2 = copy.deepcopy(roh)
    roh2["seite1"].setdefault("felder", []).append(
        {"art": "text", "kennung": "versteckt", "x": 20, "y": 250, "breite": 80, "hoehe": 10, "text": "→ ²",
         "sichtbar": False})
    assert sicht.fehlende_zeichen(r, vorlage=layout.laden(roh2, k)) == {}
    roh2["seite1"]["felder"][-1]["sichtbar"] = True
    assert sicht.fehlende_zeichen(r, vorlage=layout.laden(roh2, k)) == {roh["schriftart"]: {"²", "→"}}


def test_s4g_zweite_schrift_im_textfeld(tmp_path):
    """Das Textfeld hat eine andere Schrift als das Layout: gemeldet wird die Schrift, in der gedruckt wird."""
    k, roh = _mit_schrift(tmp_path)
    roh["seite1"].setdefault("felder", []).append(
        {"art": "text", "kennung": "gruss", "x": 20, "y": 250, "breite": 80, "hoehe": 10, "text": "Größe 3 ×",
         "schriftart": "Noto Serif"})
    assert sicht.fehlende_zeichen(beispielrechnung.rechnung(), vorlage=layout.laden(roh, k)) == {}


def test_s4g_nicht_druckbare_zeichen_zaehlen_nicht(tmp_path):
    k, roh = _mit_schrift(tmp_path)
    r = _rechnung("Zeile\u200bmit\u00a0unsichtbaren\tZeichen")  # Nullbreite, NBSP, Tab
    assert sicht.fehlende_zeichen(r, vorlage=layout.laden(roh, k)) == {}


def test_s4g_mitgelieferte_schrift_ohne_glyphe(tmp_path):
    # kein Emoji in Liberation Sans: Kästchen -> wird auch dort gemeldet (kein Sonderweg für eigene Schriften)
    assert sicht.fehlende_zeichen(_rechnung("Danke 😀")) == {"Liberation Sans": {"😀"}}


def _konfig(konfig, k, roh):
    konfig.basis = k
    konfig.roh = {**konfig.roh, "layout": roh}
    return konfig


def test_s4g_pruefgrund_nennt_zeichen_und_schrift(konfig, tmp_path):
    k, roh = _mit_schrift(tmp_path)
    r = _rechnung()
    pipeline.layout_vorpruefen(r, _konfig(konfig, k, roh))
    assert r.status == "pruefen"
    h = [x for x in r.hinweise if x.stufe == "pruefen"]
    assert len(h) == 1
    t = h[0].text
    assert "„²“ (U+00B2)" in t and "„×“ (U+00D7)" in t and "„→“ (U+2192)" in t
    assert f"„{roh['schriftart']}“" in t and "Platzhalter" in t


def test_s4g_ohne_fehlende_zeichen_bleibt_ok(konfig, tmp_path):
    k, roh = _mit_schrift(tmp_path, ohne="")
    r = _rechnung()
    pipeline.layout_vorpruefen(r, _konfig(konfig, k, roh))
    assert r.status == "ok", r.hinweise


def test_s4g_standardlayout_ohne_layout_wird_auch_geprueft(konfig):
    r = _rechnung("Danke 😀")
    konfig.roh = {k: v for k, v in konfig.roh.items() if k != "layout"}
    pipeline.layout_vorpruefen(r, konfig)
    assert r.status == "pruefen" and "„😀“" in r.hinweise[-1].text


def test_s4g_original_druck_wird_nicht_neu_gesetzt(konfig, tmp_path):
    k, roh = _mit_schrift(tmp_path)
    kf = _konfig(konfig, k, roh)
    kf.sichtteil = "original"
    r = _rechnung()
    r.sicht_pdf = b"%PDF-1.7"  # Original-Druck bleibt, nichts wird neu gedruckt
    pipeline.layout_vorpruefen(r, kf)
    assert r.status == "ok"


def test_s4g_englisch_in_der_oberflaeche(konfig, tmp_path):
    k, roh = _mit_schrift(tmp_path)
    r = _rechnung()
    pipeline.layout_vorpruefen(r, _konfig(konfig, k, roh))
    de = [x.text for x in r.hinweise if x.stufe == "pruefen"][0]
    texte.sprache_setzen("en")
    try:
        en = texte.hinweis_text(de)
    finally:
        texte.sprache_setzen("de")
    assert en != de
    assert "²" in en and "×" in en and "→" in en and roh["schriftart"] in en
    assert "placeholder" in en.lower() and not re.search(r"[Ss]chrift|Zeichen", en)


def test_s4g_lauf_csv_landet_in_zu_pruefen(konfig, tmp_path):
    """Ende zu Ende: CSV mit „m²“, eigene Schrift ohne ² -> Quelle und Grund im Ordner „Zu prüfen“, nichts im Ausgang."""
    k, roh = _mit_schrift(tmp_path)
    _konfig(konfig, k, roh)
    quelle = (BSP / "variante-a_positionen_utf8.csv").read_text(encoding="utf-8")
    quelle = quelle.replace("Schraube M8 verzinkt", "Blech 2 m² verzinkt")
    ziel = konfig.eingang / "variante-a_positionen_utf8.csv"
    ziel.write_text(quelle, encoding="utf-8")
    lauf = pipeline.verarbeiten([ziel], konfig)
    assert lauf.ergebnisse
    e = [x for x in lauf.ergebnisse if x.nummer == "RE-2026-0101"][0]
    assert e.status == "pruefen", e
    assert any("„²“" in h and roh["schriftart"] in h for h in e.hinweise), e.hinweise
    assert not [p for p in konfig.ausgang.rglob("*") if p.is_file() and "0101" in p.name]  # nichts im Ausgang
    assert list(konfig.pruefen.glob("*.csv"))
    assert (konfig.pruefen / f"{pipeline.sicherer_name(e.nummer)}.json").exists()
