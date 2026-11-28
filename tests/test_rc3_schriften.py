# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S4: Schriften (mitgeliefert und eigene). Testschriften werden mit fontTools erzeugt; fiktive Daten."""

from pathlib import Path

import pytest
from fontTools.ttLib import TTFont

from fakturafalter import schriften

ROOT = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ S4.1 mitgelieferte Schriften
@pytest.mark.parametrize("familie", list(schriften.MITGELIEFERT))
def test_s41_mitgeliefert_statisch_einbettbar(familie):
    for pfad, stil in zip(schriften.mitgeliefert_pfade(familie), ("Regular", "Bold")):
        tt = TTFont(str(pfad))
        assert tt["name"].getDebugName(1) == familie
        assert tt["name"].getDebugName(2) == stil
        assert "fvar" not in tt and "glyf" in tt  # statisch, TrueType-Konturen
        assert tt["OS/2"].fsType & 0x0302 == 0  # einbetten und Teilmenge erlaubt
        cmap = tt.getBestCmap()
        assert [z for z in schriften.PFLICHTZEICHEN if ord(z) not in cmap] == []
        assert "Open Font License" in (tt["name"].getDebugName(13) or "")


def test_s41_lizenzen_und_notice():
    d = Path(str(schriften.ressourcen_ordner()))
    for datei in ("LIZENZ-Liberation.txt", "LIZENZ-SourceSans3.txt", "LIZENZ-NotoSerif.txt", "QUELLEN.txt"):
        assert (d / datei).is_file()
    for datei in ("LIZENZ-SourceSans3.txt", "LIZENZ-NotoSerif.txt"):
        assert "SIL OPEN FONT LICENSE VERSION 1.1" in " ".join((d / datei).read_text(encoding="utf-8").upper().split())
    notice = (ROOT / "NOTICE").read_text(encoding="utf-8")
    assert "Source Sans 3" in notice and "Noto Serif" in notice


# ------------------------------------------------------------------ S4.2 Layoutschlüssel „schriftart“
import copy  # noqa: E402
import io  # noqa: E402
import shutil  # noqa: E402

import pikepdf  # noqa: E402
import yaml  # noqa: E402

from fakturafalter import beispielrechnung, cii, layout, pdfa, pipeline, sicht, sicht_layout, validierung  # noqa: E402

BSP = ROOT / "beispiele"
werkzeuge = validierung.verfuegbar()


def _roh() -> dict:
    return yaml.safe_load((BSP / "layout" / "layout-beispiel.yaml").read_text(encoding="utf-8"))["layout"]


def _schriftnamen(pdf: bytes) -> set[str]:
    out = set()
    with pikepdf.open(io.BytesIO(pdf)) as d:
        for s in d.pages:
            for f in (s.Resources.get("/Font") or {}).values():
                out.add(str(f.get("/BaseFont")).split("+", 1)[-1])
    out.discard("/Helvetica")  # ReportLab-Grundzustand (ungenutzt; pdfa ersetzt ihn ohnehin)
    return out


def _vorlage(tmp_path, **kw):
    shutil.copytree(BSP / "layout", tmp_path / "layout", dirs_exist_ok=True)
    roh = _roh()
    roh.update(kw)
    return roh, layout.laden(roh, tmp_path)


def test_s42_vor_rc3_kein_schluessel():
    # vor rc3: „schriftart“ war ein unbekannter Schlüssel -> Layout ungültig
    assert "schriftart" in layout._SCHLUESSEL_LAYOUT


@pytest.mark.parametrize("familie, erwartet", [
    ("Liberation Sans", {"LiberationSans", "LiberationSans-Bold"}),
    ("Source Sans 3", {"SourceSans3-Regular", "SourceSans3-Bold"}),
    ("Noto Serif", {"NotoSerif-Regular", "NotoSerif-Bold"}),
])
def test_s42_layout_schriftart(tmp_path, familie, erwartet):
    roh, v = _vorlage(tmp_path, schriftart=familie)
    pdf = sicht.erzeugen(beispielrechnung.rechnung(positionen=40), vorlage=v)
    assert _schriftnamen(pdf) == erwartet
    assert layout.aus_dict(v.als_dict(), tmp_path).schriftart == familie  # bleibt beim Speichern


def test_s42_ohne_schluessel_wie_bisher(tmp_path):
    roh, v = _vorlage(tmp_path)
    assert v.schriftart == "" and "schriftart" not in v.als_dict()
    r = beispielrechnung.rechnung()
    pdf = sicht.erzeugen(r, vorlage=v)
    assert _schriftnamen(pdf) == {"LiberationSans", "LiberationSans-Bold"}
    _roh2, v2 = _vorlage(tmp_path, schriftart="Liberation Sans")
    pdf2 = sicht.erzeugen(r, vorlage=v2)  # Standardname = dieselben Schriften und dieselbe Seite
    import pdfplumber

    def woerter(b):
        with pdfplumber.open(io.BytesIO(b)) as d:
            return [(w["text"], round(w["x0"], 2), round(w["top"], 2)) for p in d.pages for w in p.extract_words()]

    assert _schriftnamen(pdf2) == _schriftnamen(pdf) and woerter(pdf2) == woerter(pdf)


def test_s42_textfeld_eigene_schrift(tmp_path):
    roh = _roh()
    roh["seite1"].setdefault("felder", []).append(
        {"art": "text", "kennung": "gruss", "x": 20, "y": 250, "breite": 80, "hoehe": 10, "text": "Danke",
         "schriftart": "Noto Serif"}
    )
    shutil.copytree(BSP / "layout", tmp_path / "layout", dirs_exist_ok=True)
    v = layout.laden(roh, tmp_path)
    assert v.schriftarten() == ["", "Noto Serif"]
    namen = _schriftnamen(sicht.erzeugen(beispielrechnung.rechnung(), vorlage=v))
    assert "NotoSerif-Regular" in namen and any(n.startswith("LiberationSans") for n in namen)
    assert layout.aus_dict(v.als_dict(), tmp_path).seite1.felder[-1].schriftart == "Noto Serif"


def test_s42_schriftart_nur_fuer_textfelder():
    roh = _roh()
    roh["seite1"]["bausteine"]["absender"]["schriftart"] = "Noto Serif"
    with pytest.raises(layout.LayoutFehler, match="nur für Textfelder"):
        layout.aus_dict(roh)


def test_s42_fehlende_schrift_ersatz_und_warnung(konfig, tmp_path):
    roh, _v = _vorlage(tmp_path)
    roh["schriftart"] = "Hausschrift"
    roh["schriften"] = {"Hausschrift": {"normal": "schriften/hausschrift-normal-0123456789.ttf"}}
    v = layout.laden(roh, tmp_path)
    bericht: list[str] = []
    pdf = sicht.erzeugen(beispielrechnung.rechnung(), vorlage=v, bericht=bericht)
    assert all(n.startswith("LiberationSans") for n in _schriftnamen(pdf))
    assert any("Hausschrift" in b and "Liberation Sans" in b for b in bericht), bericht
    konfig.basis = tmp_path
    konfig.roh = {**konfig.roh, "layout": roh}
    r = beispielrechnung.rechnung()
    r.verkaeufer = copy.deepcopy(r.verkaeufer)
    pipeline.layout_vorpruefen(r, konfig)
    w = [h for h in r.hinweise if "Hausschrift" in h.text]
    assert w and w[0].stufe == "warnung"
    assert not [h for h in r.hinweise if h.stufe in ("pruefen", "fehler")], r.hinweise


def test_s42_unbekannter_name_ohne_eintrag(tmp_path):
    _roh0, v = _vorlage(tmp_path, schriftart="Gibtsnicht Grotesk")
    assert sicht_layout.schrift_warnungen(v)


@pytest.mark.validierung
@pytest.mark.skipif(not all(werkzeuge.values()), reason="Java/KoSIT/Mustang nicht vorhanden")
def test_s42_pdfa3_alle_mitgelieferten(tmp_path):
    out = tmp_path / "pruef"
    out.mkdir()
    for fam in schriften.MITGELIEFERT:
        _r, v = _vorlage(tmp_path, schriftart=fam)
        r = beispielrechnung.rechnung(positionen=30)
        (out / f"{fam.replace(' ', '_')}.pdf").write_bytes(
            pdfa.zugferd_pdf(sicht.erzeugen(r, vorlage=v), cii.erzeugen(r, "EN16931"), titel="t", autor=r.verkaeufer.name)
        )
    erg = validierung.pruefen(sorted(out.glob("*.pdf")))
    assert erg and all(e.gueltig and not e.fehler for e in erg), [e.zeile() + str(e.fehler[:3]) for e in erg]
    assert all("konform=true" in e.info for e in erg if e.werkzeug == "Mustang"), [e.info for e in erg]


# ------------------------------------------------------------------ S4.3 Eigene Schrift hinzufügen
from .schrift_bau import bauen  # noqa: E402


@pytest.mark.parametrize("fstype, erlaubt", [
    (0, True), (0x0004, True), (0x0008, True), (0x000A, True),  # installierbar, Vorschau, bearbeitbar
    (0x0002, False), (0x0100, False), (0x0200, False), (0x0104, False),
])
def test_s43_fstype(tmp_path, fstype, erlaubt):
    p = bauen(tmp_path / "f.ttf", fstype=fstype)
    if erlaubt:
        e = schriften.hinzufuegen(p, tmp_path / "konf", probe=False)
        assert (tmp_path / "konf" / e.eintrag["normal"]).is_file()
    else:
        with pytest.raises(schriften.SchriftFehler, match="darf laut Hersteller nicht in PDF-Dateien eingebettet"):
            schriften.hinzufuegen(p, tmp_path / "konf", probe=False)
        assert not (tmp_path / "konf" / "schriften").exists()


def test_s43_cff_wird_ttf(tmp_path):
    e = schriften.hinzufuegen(bauen(tmp_path / "c.otf", cff=True), tmp_path / "konf", probe=False)
    tt = TTFont(str(tmp_path / "konf" / e.eintrag["normal"]))
    assert "glyf" in tt and "CFF " not in tt
    assert any("umgewandelt" in h for h in e.hinweise)


def test_s43_variable_schrift_normal_und_fett(tmp_path):
    e = schriften.hinzufuegen(bauen(tmp_path / "v.ttf", variabel=True), tmp_path / "konf", probe=False)
    n = TTFont(str(tmp_path / "konf" / e.eintrag["normal"]))
    f = TTFont(str(tmp_path / "konf" / e.eintrag["fett"]))
    assert "fvar" not in n and "fvar" not in f and "gvar" not in n
    assert n["hmtx"]["uni0041"][0] == 500 and f["hmtx"]["uni0041"][0] == 560  # 400 bzw. 700 auf der Achse
    assert sum("Variable Schrift" in h for h in e.hinweise) == 2


def test_s43_fett_datei_und_ohne_fett(tmp_path):
    k = tmp_path / "konf"
    e = schriften.hinzufuegen(bauen(tmp_path / "n.ttf"), k, fett=bauen(tmp_path / "b.ttf", stil="Bold", bold=True),
                              probe=False)
    assert set(e.eintrag) == {"normal", "normal_sha256", "fett", "fett_sha256"}
    e2 = schriften.hinzufuegen(bauen(tmp_path / "x.ttf", familie="Nur Normal"), k, probe=False)
    assert "fett" not in e2.eintrag and any("normale Schrift" in h for h in e2.hinweise)
    s = schriften.satz_fuer("Nur Normal", {"Nur Normal": e2.eintrag}, k)
    assert s.fett == s.normal and not s.fehlt


@pytest.mark.parametrize("name, kopf", [("a.ttc", b"ttcf"), ("a.woff", b"wOFF"), ("a.woff2", b"wOF2"), ("a.ttf", b"ttcf")])
def test_s43_sammlung_und_webschrift_abgelehnt(tmp_path, name, kopf):
    (tmp_path / name).write_bytes(kopf + bytes(200))
    with pytest.raises(schriften.SchriftFehler, match="einzelne TTF- oder OTF-Datei"):
        schriften.hinzufuegen(tmp_path / name, tmp_path / "konf", probe=False)


def test_s43_kaputte_datei(tmp_path):
    (tmp_path / "k.ttf").write_bytes(b"\x00\x01\x00\x00" + bytes(50))
    with pytest.raises(schriften.SchriftFehler, match="keine lesbare Schrift"):
        schriften.hinzufuegen(tmp_path / "k.ttf", tmp_path / "konf", probe=False)


def test_s43_fehlende_zeichen(tmp_path):
    with pytest.raises(schriften.SchriftFehler, match="fehlen Zeichen.*€ ä ß"):
        schriften.hinzufuegen(bauen(tmp_path / "o.ttf", ohne="€äß"), tmp_path / "konf", probe=False)


def test_s43_name_wie_mitgelieferte(tmp_path):
    e = schriften.hinzufuegen(bauen(tmp_path / "l.ttf", familie="Noto Serif"), tmp_path / "konf", probe=False)
    assert e.familie == "Noto Serif (eigene)"


def _layout_mit_eigener(tmp_path, k):
    e = schriften.hinzufuegen(bauen(tmp_path / "h.ttf", familie="Haus Grotesk"), k, probe=False)
    roh = _roh()
    roh["schriftart"] = e.familie
    roh["schriften"] = {e.familie: e.eintrag}
    shutil.copytree(BSP / "layout", k / "layout", dirs_exist_ok=True)
    return roh


def test_s43_eigene_schrift_im_pdf_und_konfigordner_kopie(tmp_path):
    k = tmp_path / "konf"
    roh = _layout_mit_eigener(tmp_path, k)
    v = layout.laden(roh, k)
    assert not sicht_layout.schrift_warnungen(v)
    assert _schriftnamen(sicht.erzeugen(beispielrechnung.rechnung(), vorlage=v)) == {"HausGrotesk-Regular"}
    kopie = tmp_path / "anderer-rechner"
    shutil.copytree(k, kopie)  # portabler Ordner samt schriften/
    assert not sicht_layout.schrift_warnungen(layout.laden(roh, kopie))
    ohne = tmp_path / "ohne-schriften"
    shutil.copytree(k, ohne, ignore=shutil.ignore_patterns("schriften"))
    w = sicht_layout.schrift_warnungen(layout.laden(roh, ohne))
    assert w and "Haus Grotesk" in w[0] and "Liberation Sans" in w[0]


def test_s43_veraenderte_datei_ersatz(tmp_path):
    k = tmp_path / "konf"
    roh = _layout_mit_eigener(tmp_path, k)
    datei = k / roh["schriften"]["Haus Grotesk"]["normal"]
    datei.write_bytes(bauen(tmp_path / "anders.ttf", familie="Andere").read_bytes())
    w = sicht_layout.schrift_warnungen(layout.laden(roh, k))
    assert w and "verändert" in w[0]


def test_s43_verwalten_benutzt_von_und_entfernen(tmp_path):
    k = tmp_path / "konf"
    roh = _layout_mit_eigener(tmp_path, k)
    konf_roh = {"absender": {"name": "Muster GmbH"}, "layout": roh,
                "absender_profile": [{"absender": {"name": "Zweitfirma"}, "layout": {"schriftart": "Noto Serif"}}]}
    assert schriften.benutzt_von(konf_roh) == {"Haus Grotesk": ["Muster GmbH"], "Noto Serif": ["Zweitfirma"]}
    assert "Haus Grotesk" in schriften.index_laden(k)
    datei = k / roh["schriften"]["Haus Grotesk"]["normal"]
    schriften.entfernen(k, "Haus Grotesk")
    assert "Haus Grotesk" not in schriften.index_laden(k) and datei.exists()  # Layout nennt sie noch
    schriften.index_speichern(k, {"Haus Grotesk": roh["schriften"]["Haus Grotesk"]})
    schriften.entfernen(k, "Haus Grotesk", dateien_loeschen=True)
    assert not datei.exists()


@pytest.mark.validierung
@pytest.mark.skipif(not all(werkzeuge.values()), reason="Java/KoSIT/Mustang nicht vorhanden")
def test_s43_pdfa_probe_eigene_schriften(tmp_path):
    k = tmp_path / "konf"
    for name, kw in (("t.ttf", {}), ("c.otf", {"cff": True}), ("v.ttf", {"variabel": True})):
        e = schriften.hinzufuegen(bauen(tmp_path / name, familie=f"Probe {name}", **kw), k)
        assert not any("nicht gelaufen" in h for h in e.hinweise), e.hinweise
