# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Schriften für den Sichtteil (ab 1.0.0-rc3, S4).

Mitgeliefert (statische TTF der Hersteller, SIL OFL 1.1, siehe ``ressourcen/schriften/QUELLEN.txt``):
Liberation Sans (Standard), Source Sans 3, Noto Serif – je Normal und Fett.
"""

from __future__ import annotations

import hashlib
import logging
import threading
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

STANDARD = "Liberation Sans"
MITGELIEFERT: dict[str, tuple[str, str]] = {
    "Liberation Sans": ("LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"),
    "Source Sans 3": ("SourceSans3-Regular.ttf", "SourceSans3-Bold.ttf"),
    "Noto Serif": ("NotoSerif-Regular.ttf", "NotoSerif-Bold.ttf"),
}
# Zeichen, die eine Rechnungsschrift können muss (auch für eigene Schriften geprüft)
PFLICHTZEICHEN = "€äöüÄÖÜß0123456789.,;:!?-()/%+&'\"–·…„“"


def ressourcen_ordner():
    return resources.files("fakturafalter") / "ressourcen" / "schriften"


def mitgeliefert_pfade(familie: str) -> tuple:
    normal, fett = MITGELIEFERT[familie]
    d = ressourcen_ordner()
    return d / normal, d / fett


# ---------------------------------------------------------------- Schriftsatz für den Sichtteil (S4.2)
log = logging.getLogger(__name__)
ORDNER = "schriften"  # eigene Schriften: <Konfigurationsordner>/schriften/ (portabel, neben „layout/“)
ERSATZ_TEXT = "Schrift „{familie}“ fehlt ({datei}) – Ersatzschrift Liberation Sans verwendet"


@dataclass(frozen=True)
class Satz:
    """Schriftsatz eines Layouts: ReportLab-Namen für Normal und Fett. ``fehlt``: Ersatz-Grund (sonst leer)."""

    familie: str
    normal: str
    fett: str
    fehlt: str = ""


_lock = threading.Lock()
_registriert: dict[str, str] = {}  # SHA-256 der Datei -> ReportLab-Name


_sha_cache: dict[tuple, str] = {}
_ANZEIGE: dict[str, str] = {"ER-Sans": STANDARD, "ER-Sans-Bold": STANDARD}  # ReportLab-Name -> Familienname (für den Prüfgrund bei fehlenden Zeichen)


def anzeigename(rl_name: str) -> str:
    """Familienname zu einem ReportLab-Schriftnamen (für Meldungen); unbekannt: der Name selbst."""
    return _ANZEIGE.get(rl_name) or rl_name


def _satz(familie: str, normal: str, fett: str) -> Satz:
    _ANZEIGE[normal] = _ANZEIGE[fett] = familie
    return Satz(familie, normal, fett)


def sha256_datei(pfad: Path) -> str:
    st = Path(pfad).stat()  # OSError, wenn die Datei fehlt
    schl = (str(pfad), st.st_mtime_ns, st.st_size)
    if schl not in _sha_cache:
        _sha_cache[schl] = hashlib.sha256(Path(pfad).read_bytes()).hexdigest()
    return _sha_cache[schl]


def registrieren(pfad, sha: str | None = None) -> str:
    """TTF bei ReportLab anmelden (je Dateiinhalt einmal) -> Schriftname für ``setFont``."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont as RLFont

    daten = Path(str(pfad)).read_bytes()
    h = sha or hashlib.sha256(daten).hexdigest()
    with _lock:
        if h not in _registriert:
            name = f"FF-{h[:16]}"
            pdfmetrics.registerFont(RLFont(name, str(pfad)))
            _registriert[h] = name
        return _registriert[h]


def standard_satz() -> Satz:
    return mitgeliefert_satz(STANDARD)


def mitgeliefert_satz(familie: str) -> Satz:
    if familie == STANDARD:  # wie bis rc2 („ER-Sans“), damit Layouts ohne Schriftart unverändert bleiben
        from .sicht import _schriften

        _schriften()
        return _satz(STANDARD, "ER-Sans", "ER-Sans-Bold")
    n, f = mitgeliefert_pfade(familie)
    return _satz(familie, registrieren(n), registrieren(f))


def _eigene_datei(eintrag: dict, teil: str, basis: Path | None) -> tuple[Path | None, str]:
    datei = str((eintrag or {}).get(teil) or "")
    if not datei:
        return None, ""
    p = Path(datei).expanduser()
    if not p.is_absolute() and basis is not None:
        p = Path(basis) / p
    return p, datei


def satz_fuer(familie: str, eigene: dict | None, basis: Path | None) -> Satz:
    """Schriftsatz für einen Familiennamen. Mitgelieferte direkt; eigene über den Layout-Eintrag
    ``schriften: {Familie: {normal, fett, normal_sha256, fett_sha256}}``. Fehlt die Datei (Konfigordner ohne
    ``schriften/`` kopiert) oder passt die Prüfsumme nicht -> Liberation Sans mit Grund in ``fehlt``."""
    familie = (familie or "").strip() or STANDARD
    if familie in MITGELIEFERT:
        return mitgeliefert_satz(familie)
    eintrag = (eigene or {}).get(familie)
    if not isinstance(eintrag, dict):
        std = standard_satz()
        return Satz(std.familie, std.normal, std.fett, ERSATZ_TEXT.format(familie=familie, datei="nicht eingetragen"))
    namen = {}
    for teil in ("normal", "fett"):
        p, datei = _eigene_datei(eintrag, teil, basis)
        if p is None:
            continue
        soll = str(eintrag.get(f"{teil}_sha256") or "")
        try:
            ist = sha256_datei(p)
        except OSError:
            std = standard_satz()
            return Satz(std.familie, std.normal, std.fett, ERSATZ_TEXT.format(familie=familie, datei=datei))
        if soll and soll != ist:
            std = standard_satz()
            return Satz(
                std.familie, std.normal, std.fett,
                ERSATZ_TEXT.format(familie=familie, datei=f"{datei} wurde verändert"),
            )
        namen[teil] = registrieren(p, ist)
    if "normal" not in namen:
        std = standard_satz()
        return Satz(std.familie, std.normal, std.fett, ERSATZ_TEXT.format(familie=familie, datei="keine Datei"))
    # ohne Fett-Datei: Fett = Normal (keine künstlich verdickte Schrift)
    return _satz(familie, namen["normal"], namen.get("fett", namen["normal"]))


# ---------------------------------------------------------------- Eigene Schrift hinzufügen (S4.3)
INDEX = "schriften.yaml"  # Verzeichnis der eigenen Schriften im Ordner „schriften/“
NUR_STATISCH = "Bitte eine einzelne TTF- oder OTF-Datei verwenden (keine Schriftsammlung, keine Web-Schrift)."
GESPERRT = (
    "Die Schrift „{familie}“ darf laut Hersteller nicht in PDF-Dateien eingebettet werden. Eine E-Rechnung "
    "(PDF/A-3) muss alle Schriften enthalten. Bitte eine andere Schrift wählen."
)
KEINE_SCHRIFT = "„{datei}“ ist keine lesbare Schrift ({art})."
NICHT_PDF = "Die Schrift lässt sich nicht für PDF verwenden ({grund})."
VARIABEL_NORMAL = "Variable Schrift: Normal wurde daraus erzeugt (Gewicht {gewicht})."
VARIABEL_FETT = "Variable Schrift: Fett wurde daraus erzeugt (Gewicht {gewicht})."
UMGEWANDELT = "Die Schrift wurde umgewandelt (OTF → TTF, ohne Hinting)."
ZEICHEN_FEHLEN = "In der Schrift „{familie}“ fehlen Zeichen, die eine Rechnung braucht: {zeichen}"
OHNE_FETT = "Ohne Fett-Datei wird auch für Fettes die normale Schrift verwendet."
OHNE_PROBE = "PDF/A-Probe nicht gelaufen (Prüfwerkzeuge fehlen)."
KEIN_PDFA = "Mit dieser Schrift entsteht keine gültige PDF/A-3-Datei: {gruende}"
ERSETZT = "Die eigene Schrift „{familie}“ wurde ersetzt."
# Für die Übersetzung der Oberfläche (gui/texte.py)
MELDUNGEN = (NUR_STATISCH, GESPERRT, KEINE_SCHRIFT, NICHT_PDF, VARIABEL_NORMAL, VARIABEL_FETT, UMGEWANDELT,
             ZEICHEN_FEHLEN, OHNE_FETT, OHNE_PROBE, KEIN_PDFA, ERSETZT)


class Meldung(str):
    """Deutscher Text mit Vorlage und Werten, damit die Oberfläche ihn übersetzen kann (ab rc3)."""

    vorlage: str
    werte: dict

    def __new__(cls, vorlage: str, **werte):
        m = super().__new__(cls, vorlage.format(**werte))
        m.vorlage, m.werte = vorlage, werte
        return m


class SchriftFehler(ValueError):
    """Schrift kann nicht übernommen werden. ``meldung`` lässt sich übersetzen."""

    def __init__(self, vorlage: str, **werte):
        self.meldung = Meldung(vorlage, **werte)
        super().__init__(str(self.meldung))


@dataclass
class Ergebnis:
    familie: str
    eintrag: dict  # {normal, normal_sha256, fett?, fett_sha256?} – relativ zum Konfigurationsordner
    hinweise: list


def familienname(tt) -> str:
    n = tt["name"]
    return str(n.getDebugName(16) or n.getDebugName(1) or "").strip()


def _laden(pfad: Path):
    from fontTools.ttLib import TTFont as FTFont

    roh = Path(pfad).read_bytes()[:4]
    if roh in (b"ttcf", b"wOFF", b"wOF2") or Path(pfad).suffix.lower() not in (".ttf", ".otf"):
        raise SchriftFehler(NUR_STATISCH)
    try:
        tt = FTFont(str(pfad), lazy=False)
        tt.getGlyphOrder()
        tt["cmap"], tt["head"], tt["hmtx"]
    except Exception as e:  # noqa: BLE001
        raise SchriftFehler(KEINE_SCHRIFT, datei=Path(pfad).name, art=type(e).__name__) from None
    return tt


def gesperrt(tt) -> bool:
    """fsType: 0x0002 (eingeschränkt, ohne erlaubendes Bit), 0x0100 (keine Teilmenge), 0x0200 (nur Bitmap)."""
    fs = int(getattr(tt.get("OS/2"), "fsType", 0) or 0) if "OS/2" in tt else 0
    return (fs & 0x000F) == 0x0002 or bool(fs & 0x0300)


def cff_zu_ttf(tt) -> None:
    """OTF mit CFF-Konturen -> TrueType-Konturen (wie fontTools-Snippet ``otf2ttf``, cu2qu, Hinting entfällt)."""
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import newTable

    reihe = tt.getGlyphOrder()
    gs = tt.getGlyphSet()
    glyphen = {}
    for name in reihe:
        pen = TTGlyphPen(gs)
        gs[name].draw(Cu2QuPen(pen, 1.0, reverse_direction=True))
        glyphen[name] = pen.glyph()
    tt["loca"] = newTable("loca")
    tt["glyf"] = glyf = newTable("glyf")
    glyf.glyphOrder = reihe
    glyf.glyphs = glyphen
    for t in ("CFF ", "CFF2", "VORG"):
        if t in tt:
            del tt[t]
    glyf.compile(tt)
    hmtx = tt["hmtx"]
    for name, g in glyf.glyphs.items():
        if hasattr(g, "xMin"):
            hmtx[name] = (hmtx[name][0], g.xMin)
    tt["maxp"] = maxp = newTable("maxp")
    maxp.tableVersion = 0x00010000
    maxp.maxZones = 1
    for feld in ("maxTwilightPoints", "maxStorage", "maxFunctionDefs", "maxInstructionDefs", "maxStackElements",
                 "maxSizeOfInstructions"):
        setattr(maxp, feld, 0)
    maxp.maxComponentElements = max((len(getattr(g, "components", []) or []) for g in glyphen.values()), default=0)
    maxp.compile(tt)
    post = tt["post"]
    post.formatType = 2.0
    post.extraNames = []
    post.mapping = {}
    post.glyphOrder = reihe
    try:
        post.compile(tt)
    except OverflowError:
        post.formatType = 3.0
    tt.sfntVersion = "\x00\x01\x00\x00"


def _instanz(tt, gewicht: int):
    """Statische Instanz einer variablen Schrift (Gewicht ``gewicht``, andere Achsen Standard)."""
    from fontTools.varLib import instancer

    achsen = {a.axisTag: a for a in tt["fvar"].axes}
    grenzen = {}
    for tag, a in achsen.items():
        if tag == "wght":
            grenzen[tag] = max(a.minValue, min(a.maxValue, gewicht))
        else:
            grenzen[tag] = a.defaultValue
    cff2 = "CFF2" in tt
    try:
        neu = instancer.instantiateVariableFont(tt, grenzen, inplace=False, updateFontNames="STAT" in tt,
                                                downgradeCFF2=cff2, static=True)
    except ValueError:  # Namen lassen sich nicht anpassen (STAT unvollständig) – Inhalt zählt
        neu = instancer.instantiateVariableFont(tt, grenzen, inplace=False, updateFontNames=False,
                                                downgradeCFF2=cff2, static=True)
    return neu, grenzen.get("wght")


def _fehlende_zeichen(tt) -> str:
    cmap = tt.getBestCmap() or {}
    return "".join(z for z in PFLICHTZEICHEN if ord(z) not in cmap)


def _slug(text: str) -> str:
    import re

    return re.sub(r"[^a-z0-9]+", "-", text.casefold()).strip("-")[:40] or "schrift"


def _speichern(tt, ordner: Path, familie: str, teil: str) -> tuple[str, str]:
    import io

    buf = io.BytesIO()
    tt.save(buf)
    daten = buf.getvalue()
    h = hashlib.sha256(daten).hexdigest()
    ordner.mkdir(parents=True, exist_ok=True)
    ziel = ordner / f"{_slug(familie)}-{teil}-{h[:10]}.ttf"
    if not ziel.exists():
        ziel.write_bytes(daten)
    return f"{ORDNER}/{ziel.name}", h


def _reportlab_probe(pfad: Path) -> None:
    from reportlab.pdfbase.ttfonts import TTFont as RLFont

    try:
        RLFont("FF-Probe", str(pfad))
    except Exception as e:  # noqa: BLE001
        raise SchriftFehler(NICHT_PDF, grund=str(e)) from None


def _vorbereiten(pfad: Path, gewicht: int, hinweise: list, familie: str | None = None):
    """Datei laden und prüfen; variable Schrift -> Instanz, CFF -> TrueType. -> (TTFont, Familienname)."""
    tt = _laden(pfad)
    fam = familie or familienname(tt) or Path(pfad).stem
    if gesperrt(tt):
        raise SchriftFehler(GESPERRT, familie=fam)
    if "fvar" in tt:
        tt, w = _instanz(tt, gewicht)
        hinweise.append(Meldung(VARIABEL_FETT if gewicht >= 600 else VARIABEL_NORMAL,
                                gewicht=f"{w:g}" if w is not None else "–"))
    if "CFF " in tt or "CFF2" in tt:
        cff_zu_ttf(tt)
        if UMGEWANDELT not in hinweise:
            hinweise.append(Meldung(UMGEWANDELT))
    if "glyf" not in tt:
        raise SchriftFehler(NUR_STATISCH)
    fehlt = _fehlende_zeichen(tt)
    if fehlt:
        raise SchriftFehler(ZEICHEN_FEHLEN, familie=fam, zeichen=" ".join(fehlt))
    return tt, fam


def index_laden(basis: Path) -> dict:
    import yaml

    p = Path(basis) / ORDNER / INDEX
    try:
        d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {}
    return {str(k): dict(v) for k, v in d.items() if isinstance(v, dict) and v.get("normal")} if isinstance(d, dict) else {}


def index_speichern(basis: Path, index: dict) -> None:
    import yaml

    p = Path(basis) / ORDNER / INDEX
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(index, allow_unicode=True, sort_keys=True), encoding="utf-8")


def hinzufuegen(normal: Path, basis: Path, fett: Path | None = None, probe: bool = True) -> Ergebnis:
    """Eigene Schrift prüfen und nach ``<basis>/schriften/`` übernehmen (immer als statische TTF).

    Abgelehnt: Schriftsammlungen/Web-Schriften, fsType „darf nicht eingebettet werden“, fehlende Rechnungszeichen,
    nicht PDF/A-taugliches Ergebnis. Automatisch: OTF/CFF -> TTF, variable Schrift -> Normal und Fett."""
    import tempfile

    hinweise: list[str] = []
    tt_n, familie = _vorbereiten(Path(normal), 400, hinweise)
    if familie in MITGELIEFERT:
        familie = f"{familie} (eigene)"
    if fett is not None:
        tt_f, _ = _vorbereiten(Path(fett), 700, hinweise, familie)
    elif "fvar" in _laden(Path(normal)) and any(a.axisTag == "wght" for a in _laden(Path(normal))["fvar"].axes):
        tt_f, _ = _vorbereiten(Path(normal), 700, hinweise, familie)
    else:
        tt_f = None
        hinweise.append(Meldung(OHNE_FETT))
    with tempfile.TemporaryDirectory() as tmp:
        teile = {"normal": tt_n, "fett": tt_f}
        probe_dir = Path(tmp)
        eintrag_probe = {}
        for teil, tt in teile.items():
            if tt is None:
                continue
            rel, h = _speichern(tt, probe_dir / ORDNER, familie, teil)
            _reportlab_probe(probe_dir / rel)
            eintrag_probe[teil], eintrag_probe[f"{teil}_sha256"] = rel, h
        if probe:
            fehler = pdfa_probe(familie, eintrag_probe, probe_dir)
            if fehler is None:
                hinweise.append(Meldung(OHNE_PROBE))
            elif fehler:
                raise SchriftFehler(KEIN_PDFA, gruende="; ".join(fehler[:3]))
    eintrag = {}
    for teil, tt in (("normal", tt_n), ("fett", tt_f)):
        if tt is None:
            continue
        rel, h = _speichern(tt, Path(basis) / ORDNER, familie, teil)
        eintrag[teil], eintrag[f"{teil}_sha256"] = rel, h
    index = index_laden(basis)
    if familie in index:
        hinweise.append(Meldung(ERSETZT, familie=familie))
    index[familie] = eintrag
    index_speichern(basis, index)
    return Ergebnis(familie, eintrag, hinweise)


def pdfa_probe(familie: str, eintrag: dict, basis: Path) -> list[str] | None:
    """Testrechnung mit der Schrift als PDF/A-3 erzeugen und mit Mustang (veraPDF) prüfen.
    -> None: Werkzeuge fehlen; [] gültig; sonst Gründe."""
    from . import beispielrechnung, cii, layout, pdfa, sicht, validierung

    if not validierung.bereit():
        return None
    v = layout.standard()
    v.basis = Path(basis)
    v.schriftart = familie
    v.schriften = {familie: eintrag}
    r = beispielrechnung.rechnung(positionen=3)
    r.positionen[0].bezeichnung = f"Probe {familie}: {PFLICHTZEICHEN}"
    pdf = pdfa.zugferd_pdf(sicht.erzeugen(r, vorlage=v), cii.erzeugen(r, "EN16931"), titel="Probe",
                           autor=r.verkaeufer.name)
    ziel = Path(basis) / "probe.pdf"
    ziel.write_bytes(pdf)
    e = validierung.mustang(ziel)
    if e.gueltig and not e.fehler:
        return []
    return list(e.fehler) or ["veraPDF/Mustang: ungültig"]


def benutzt_von(roh: dict) -> dict[str, list[str]]:
    """Eigene Schrift -> Absender-Profile, deren Layout sie nutzt (für „wird benutzt von …“)."""
    out: dict[str, list[str]] = {}

    def lauf(name: str, lay: dict | None) -> None:
        if not isinstance(lay, dict):
            return
        fams = {str(lay.get("schriftart") or "")}
        for seite in ("seite1", "folgeseite"):
            for f in ((lay.get(seite) or {}).get("felder") or []):
                if isinstance(f, dict) and f.get("schriftart"):
                    fams.add(str(f["schriftart"]))
        for fam in fams - {""}:
            out.setdefault(fam, [])
            if name not in out[fam]:
                out[fam].append(name)

    lauf(str((roh.get("absender") or {}).get("name") or "Absender"), roh.get("layout"))
    for p in roh.get("absender_profile") or []:
        if isinstance(p, dict):
            lauf(str((p.get("absender") or {}).get("name") or "Profil"), p.get("layout"))
    return out


def entfernen(basis: Path, familie: str, dateien_loeschen: bool = False) -> None:
    """Eigene Schrift aus dem Verzeichnis nehmen. Dateien nur löschen, wenn kein Layout sie mehr nennt
    (sonst bleibt die Rechnung gleich, statt still auf die Ersatzschrift zu wechseln)."""
    index = index_laden(basis)
    eintrag = index.pop(familie, None) or {}
    index_speichern(basis, index)
    if dateien_loeschen:
        for teil in ("normal", "fett"):
            p, _d = _eigene_datei(eintrag, teil, Path(basis))
            if p is not None and p.parent == Path(basis) / ORDNER:
                p.unlink(missing_ok=True)
