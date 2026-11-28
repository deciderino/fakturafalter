#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Schematisches README-GIF für Fakturafalter: eine Datei wandert Eingang -> Fakturafalter -> Ausgang.

    python tools/readme_gif.py                         # docs/bilder/ablauf.gif
    python tools/readme_gif.py --storyboard x.png      # zusätzlich Schlüsselbilder (zum Abstimmen)
    python tools/readme_gif.py --preview-dir ORDNER    # Schlüsselbilder als einzelne PNGs

Schrift: Liberation Sans aus src/fakturafalter/ressourcen/schriften (SIL Open Font License, siehe NOTICE).

Drei Durchläufe nacheinander, jeweils genau eine Eingabedatei (CSV, dann XML, dann PDF).
Jede Runde beginnt mit dem Dateisymbol groß und mittig (deutliches Etikett CSV / XML / PDF);
danach wandert es in den Eingangsordner und weiter zur Prüfung und in den Ausgang.
Dazwischen ein kurzes „oder“ – eine Datei reicht. Design und Farben der Einleitung bleiben.

Rein schematisch, fiktiv, flach. Anpassen: Farben (FARBEN), Zeiten (PHASEN, ODER_SEK),
Eingabedateien (EINGABEN). Gezeichnet wird in doppelter Größe und verkleinert (glatte Kanten),
danach auf eine feste Palette reduziert. Haltephasen sind wenige Bilder mit langer Dauer
(ruhiger, Dateigröße im Rahmen).
"""
from __future__ import annotations

import math
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parent.parent
SCHRIFTEN = REPO / "src" / "fakturafalter" / "ressourcen" / "schriften"
S = 2                                   # Überabtastung
B, H = 800, 260                         # Endgröße
FPS = 12
FARBEN = {
    "grund": (255, 255, 255),
    "linie": (74, 85, 104),             # Schiefergrau
    "text": (45, 55, 72),
    "leise": (113, 128, 150),
    "ordner": (226, 232, 240),
    "ordner_dunkel": (203, 213, 224),
    "akzent": (43, 108, 176),           # Blau (Fakturafalter)
    "akzent_hell": (235, 244, 255),
    "gruen": (47, 133, 90),
    "gruen_hell": (230, 245, 236),
    "papier": (255, 255, 255),
    # Etikett-Grün/Rot etwas dunkler, damit weiße Schrift kontrastreich bleibt
    "etikett_gruen": (36, 122, 78),
    "etikett_rot": (168, 32, 32),
}
# Eingabedatei je Durchlauf: (Dateiname, Kennfarbe des Etiketts) – immer nur eine davon
EINGABEN = [("rechnung.csv", (56, 161, 105)), ("rechnung.xml", (214, 158, 46)), ("rechnung.pdf", (197, 48, 48))]
# Phasen eines Durchlaufs in Sekunden. Start: Typ groß mittig, dann in den Eingang, dann Prüfung → Ausgang.
PHASEN = [
    ("zeigen", 1.2),
    ("einlegen", 1.2),
    ("warten", 0.6),
    ("hinein", 1.5),
    ("arbeiten", 1.1),
    ("geprueft", 1.4),
    ("hinaus", 1.5),
    ("ruhe", 1.6),
]
ODER_SEK = 1.4                          # Pause mit „oder“ zwischen den Durchläufen (auch vor dem Loop)
ZEIGEN_SKALA = 2.15                     # Dateisymbol zu Beginn, relativ zum normalen Symbol
ZEIGEN_Y = 122

SCHRIFT = SCHRIFTEN / "LiberationSans-Regular.ttf"
SCHRIFT_FETT = SCHRIFTEN / "LiberationSans-Bold.ttf"

# Lage (Endpixel)
EIN_X, AUS_X, MITTE_X = 120, 680, 400
ORDNER_Y = 148
BOX = (300, 70, 500, 206)               # Fakturafalter-Box
ORDNER_B, ORDNER_H = 108, 76            # etwas kleiner als die erste Fassung (130×92)
ORDNER_RAND = ORDNER_B / 2 + 8          # Pfeil beginnt/endet neben dem Ordner


def f(groesse: int, fett: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(SCHRIFT_FETT if fett else SCHRIFT), groesse * S)


def sanft(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def _etikett(farbe) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    """Hintergrund und Schrift für ein kontrastreiches Typ-Etikett (CSV grün, XML gold, PDF rot)."""
    r, g, b = farbe
    if r > 180 and g > 130 and b < 90:          # Gold: zu hell für weiße Schrift
        return farbe, FARBEN["text"]
    if g > r and g > b:                         # Grün
        return FARBEN["etikett_gruen"], FARBEN["papier"]
    return FARBEN["etikett_rot"], FARBEN["papier"]


def ordner(d: ImageDraw.ImageDraw, cx: float, titel: str, voll: float = 0.0, inhalt=None) -> None:
    """Flaches Ordnersymbol mit Beschriftung darunter. ``inhalt``: zeichnet eine Datei zwischen Rückwand und
    Vorderseite (sie schaut oben heraus)."""
    w, h = ORDNER_B, ORDNER_H
    x0, y0 = cx - w / 2, ORDNER_Y - h / 2
    c = FARBEN
    d.rounded_rectangle(_s(x0, y0 - 10, x0 + 44, y0 + 5), 5 * S, fill=c["ordner_dunkel"], outline=c["linie"], width=2 * S)
    d.rounded_rectangle(_s(x0, y0, x0 + w, y0 + h), 7 * S, fill=c["ordner_dunkel"], outline=c["linie"], width=2 * S)
    if inhalt is not None:
        inhalt()
    d.rounded_rectangle(_s(x0, y0 + 15, x0 + w, y0 + h), 7 * S, fill=c["ordner"], outline=c["linie"], width=2 * S)
    _text(d, cx, y0 + h + 18, titel, f(16, True), c["text"])


def datei(d: ImageDraw.ImageDraw, cx: float, cy: float, name: str, farbe, ausgabe: bool = False,
          beschriftung: bool = True, skala: float = 1.0) -> None:
    """Datei-Symbol (Blatt mit Eselsohr), Etikett unten. Ausgabe: PDF/A-3 mit angedeuteter eingebetteter XML.
    ``skala`` > 1 vergrößert das Symbol; ab etwa 1,5 wird das Typ-Etikett ausdrücklich groß gesetzt."""
    c = FARBEN
    k = skala
    w, h = ((62 * k), (78 * k)) if ausgabe else ((54 * k), (68 * k))
    x0, y0 = cx - w / 2, cy - h / 2
    ohr = 14 * k
    pts = [(x0, y0), (x0 + w - ohr, y0), (x0 + w, y0 + ohr), (x0 + w, y0 + h), (x0, y0 + h)]
    d.polygon([(px * S, py * S) for px, py in pts], fill=c["papier"], outline=c["linie"], width=max(2, round(2 * k)) * S)
    d.polygon(_sp([(x0 + w - ohr, y0), (x0 + w - ohr, y0 + ohr), (x0 + w, y0 + ohr)]), fill=c["ordner"], outline=c["linie"], width=max(2, round(2 * k)) * S)
    if k < 1.5:
        for i in range(3):                                     # Textzeilen andeuten
            y = y0 + 16 * k + i * 9 * k
            d.line(_s(x0 + 9 * k, y, x0 + w - (18 if i == 0 else 10) * k, y), fill=c["ordner_dunkel"], width=max(2, round(3 * k)) * S)
    if ausgabe:                                                # eingebettete XML als kleines Blatt
        d.rounded_rectangle(_s(x0 + w - 26, y0 + h - 36, x0 + w - 6, y0 + h - 18), 3 * S, fill=c["akzent_hell"], outline=c["akzent"], width=S)
        _text(d, x0 + w - 16, y0 + h - 27, "XML", f(7, True), c["akzent"])
        d.rounded_rectangle(_s(x0 - 4, y0 + h - 14, x0 + w + 4, y0 + h + 4), 4 * S, fill=c["akzent"])
        _text(d, cx, y0 + h - 5, "PDF/A-3", f(10, True), c["papier"])
    else:
        typ = name.rsplit(".", 1)[1].upper()
        bg, fg = _etikett(farbe)
        if k >= 1.5:
            # Großes, kontrastreiches Etikett – der Typ soll sofort lesbar sein
            by0 = y0 + h * 0.56
            d.rounded_rectangle(_s(x0 + 7, by0, x0 + w - 7, y0 + h - 9), 8 * S, fill=bg)
            _text(d, cx, (by0 + y0 + h - 9) / 2, typ, f(26, True), fg)
        else:
            d.rounded_rectangle(_s(x0 - 4, y0 + h - 18, x0 + w - 10, y0 + h - 4), 4 * S, fill=bg if k > 1.05 else farbe)
            _text(d, x0 - 4 + (w - 6) / 2, y0 + h - 11, typ, f(10, True), fg if k > 1.05 else c["papier"])
    if beschriftung and k < 1.5:
        _text(d, cx, y0 + h + 14, name, f(12), c["leise"])


def fakturafalter(d: ImageDraw.ImageDraw, zahnrad: float, haken: float, aktiv: float) -> None:
    """Mittlere Box: Name, Zahnrad (dreht beim Arbeiten), Haken „geprüft“."""
    c = FARBEN
    rand = c["akzent"] if aktiv else c["linie"]
    d.rounded_rectangle(_s(*BOX), 16 * S, fill=c["akzent_hell"], outline=rand, width=(3 if aktiv else 2) * S)
    _text(d, MITTE_X, BOX[1] + 24, "Fakturafalter", f(19, True), c["akzent"])
    # gefaltete Ecke als Logo-Andeutung
    x1, y0 = BOX[2], BOX[1]
    d.polygon(_sp([(x1 - 30, y0), (x1, y0 + 30), (x1 - 30, y0 + 30)]), fill=c["ordner"], outline=c["akzent"], width=S)
    cx, cy = MITTE_X, BOX[1] + 82
    if haken <= 0:
        _zahnrad(d, cx, cy, 24, zahnrad, c["akzent"] if aktiv else c["leise"])
        _text(d, MITTE_X, BOX[3] - 14, "prüft …" if aktiv else "bereit", f(12), c["leise"])
    else:
        r = 25
        d.ellipse(_s(cx - r, cy - r, cx + r, cy + r), fill=c["gruen_hell"], outline=c["gruen"], width=3 * S)
        k = sanft(haken)                                     # Haken zeichnet sich
        p1, p2, p3 = (cx - 12, cy + 1), (cx - 3, cy + 10), (cx + 13, cy - 9)
        if k < 0.4:
            q = k / 0.4
            d.line(_sp([p1, (p1[0] + (p2[0] - p1[0]) * q, p1[1] + (p2[1] - p1[1]) * q)]), fill=c["gruen"], width=5 * S, joint="curve")
        else:
            q = (k - 0.4) / 0.6
            d.line(_sp([p1, p2, (p2[0] + (p3[0] - p2[0]) * q, p2[1] + (p3[1] - p2[1]) * q)]), fill=c["gruen"], width=5 * S, joint="curve")
        _text(d, MITTE_X, BOX[3] - 14, "geprüft · EN 16931", f(12, True), c["gruen"])


def _zahnrad(d, cx, cy, r, winkel, farbe) -> None:
    zaehne = 8
    pts = []
    for i in range(zaehne * 2):
        a0 = winkel + i * math.pi / zaehne
        rr = r if i % 2 == 0 else r * 0.74
        for da in (-0.17, 0.17):
            pts.append((cx + rr * math.cos(a0 + da), cy + rr * math.sin(a0 + da)))
    d.polygon(_sp(pts), fill=farbe)
    d.ellipse(_s(cx - r * 0.33, cy - r * 0.33, cx + r * 0.33, cy + r * 0.33), fill=FARBEN["akzent_hell"])


def pfeil(d, x0, x1, y, staerke: float) -> None:
    farbe = _misch(FARBEN["ordner_dunkel"], FARBEN["akzent"], staerke)
    for x in range(int(x0), int(x1) - 10, 12):              # gestrichelt
        d.line(_s(x, y, min(x + 6, x1 - 10), y), fill=farbe, width=2 * S)
    d.polygon(_sp([(x1, y), (x1 - 10, y - 6), (x1 - 10, y + 6)]), fill=farbe)


def _misch(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _s(*xy):
    return tuple(v * S for v in xy)


def _sp(pts):
    return [(x * S, y * S) for x, y in pts]


def _text(d, cx, cy, text, schrift, farbe) -> None:
    d.text((cx * S, cy * S), text, font=schrift, fill=farbe, anchor="mm")


def _ziel_im_ordner() -> tuple[float, float]:
    y_ordner = ORDNER_Y - 18
    return EIN_X, y_ordner - 12


def bild(eingabe: int, phase: str, t: float) -> Image.Image:
    """Ein Bild: ``eingabe`` = Index in EINGABEN, ``phase`` aus PHASEN oder „oder“, ``t`` 0..1 innerhalb der Phase."""
    im = Image.new("RGB", (B * S, H * S), FARBEN["grund"])
    d = ImageDraw.Draw(im)
    name, farbe = EINGABEN[eingabe]
    y_ordner, y_box = ORDNER_Y - 18, BOX[1] + 82
    z_x, z_y = _ziel_im_ordner()
    if phase not in ("zeigen",):
        pfeil(d, EIN_X + ORDNER_RAND, BOX[0] - 8, ORDNER_Y - 10, 1.0 if phase == "hinein" else 0.0)
        pfeil(d, BOX[2] + 8, AUS_X - ORDNER_RAND, ORDNER_Y - 10, 1.0 if phase == "hinaus" else 0.0)
    k_ein = sanft(t) if phase == "einlegen" else 0.0
    im_ordner = phase == "warten" or (phase == "einlegen" and k_ein >= 0.86)
    ein = (lambda: datei(d, z_x, z_y, name, farbe, beschriftung=False)) if im_ordner else None
    aus = (lambda: datei(d, AUS_X, y_ordner - 16, "", None, ausgabe=True, beschriftung=False)) \
        if phase == "ruhe" else None
    ordner(d, EIN_X, "Eingang", inhalt=ein)
    ordner(d, AUS_X, "Ausgang", inhalt=aus)
    if phase == "warten":
        _text(d, EIN_X, ORDNER_Y - 74, name, f(12), FARBEN["leise"])
    if phase == "ruhe":
        _text(d, AUS_X, ORDNER_Y - 74, "rechnung_zugferd.pdf", f(12), FARBEN["leise"])
    if phase == "oder":
        _text(d, MITTE_X, BOX[3] + 22, "oder", f(16, True), FARBEN["text"])
    arbeit = phase in ("arbeiten", "geprueft")
    winkel = (t * math.pi / 2) if phase == "arbeiten" else 0.0
    if phase != "zeigen":
        fakturafalter(d, winkel, t if phase == "geprueft" else 0.0, arbeit)
    if phase == "zeigen":
        datei(d, MITTE_X, ZEIGEN_Y, name, farbe, beschriftung=False, skala=ZEIGEN_SKALA)
    if phase == "einlegen" and k_ein < 0.86:
        x = MITTE_X + (z_x - MITTE_X) * k_ein
        y = ZEIGEN_Y + (z_y - ZEIGEN_Y) * k_ein
        sk = ZEIGEN_SKALA + (1.0 - ZEIGEN_SKALA) * k_ein
        datei(d, x, y, name, farbe, beschriftung=False, skala=sk)
    if phase == "hinein":                                     # gleitet hinter die Box (wird „aufgenommen“)
        k = sanft(t)
        x = EIN_X + (MITTE_X - EIN_X) * k
        y = (y_ordner - 8) + (y_box - (y_ordner - 8)) * k - 12 * math.sin(math.pi * k)
        datei(d, x, y, name, farbe, beschriftung=k < 0.55)
    if phase == "hinaus":                                     # kommt vor der Box heraus
        k = sanft(t)
        x = MITTE_X + (AUS_X - MITTE_X) * k
        y = y_box + (y_ordner - 8 - y_box) * k - 12 * math.sin(math.pi * k)
        datei(d, x, y, "rechnung_zugferd.pdf", None, ausgabe=True, beschriftung=k > 0.4)
    # Immer sichtbar: eine Datei reicht (nicht alle drei Formate auf einmal)
    _text(d, MITTE_X, H - 14, "eine Datei reicht", f(13), FARBEN["leise"])
    return im.resize((B, H), Image.LANCZOS)


def auf_palette(im: Image.Image, pal: Image.Image) -> Image.Image:
    """Exakt nächstgelegene Palettenfarbe (Pillows quantize rundet grob und trifft Weiß nicht sicher)."""
    farben = pal.getpalette()[: 3 * _N_FARBEN]
    tab = [tuple(farben[i : i + 3]) for i in range(0, len(farben), 3)]
    cache: dict[tuple, int] = {}

    def index(c):
        i = cache.get(c)
        if i is None:
            i = min(range(len(tab)), key=lambda j: sum((c[k] - tab[j][k]) ** 2 for k in range(3)))
            cache[c] = i
        return i

    roh = im.getcolors(1 << 20)
    lut = {c: index(c) for _n, c in roh}
    out = Image.new("P", im.size)
    out.putpalette(pal.getpalette())
    out.putdata([lut[c] for c in (im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())])
    return out


_N_FARBEN = 0


def palette() -> Image.Image:
    p = Image.new("P", (1, 1))
    farben = list(FARBEN.values()) + [c for _n, c in EINGABEN]
    # Zwischentöne für glatte Kanten: jede Farbe mit Weiß gemischt
    misch = [_misch(c, (255, 255, 255), t) for c in farben for t in (0.25, 0.5, 0.75)]
    global _N_FARBEN
    alle = list(dict.fromkeys(farben + misch))[:256]
    _N_FARBEN = len(alle)
    flach = [v for c in alle for v in c]
    p.putpalette(flach + [0] * (768 - len(flach)))
    return p


def _phase_bilder(e: int, phase: str, sek: float) -> list[tuple[Image.Image, int]]:
    """Bewegung in FPS-Schritten, Halte als wenige Bilder mit langer Dauer."""
    if phase in ("zeigen", "warten", "ruhe", "oder"):
        return [(bild(e, phase, 1.0), max(200, round(sek * 1000)))]
    if phase == "geprueft":
        anim = min(0.6, sek * 0.45)
        n = max(3, round(anim * FPS))
        schritt = round(1000 / FPS)
        out = [(bild(e, phase, i / max(n - 1, 1)), schritt) for i in range(n)]
        rest = round(sek * 1000) - n * schritt
        if rest > 80:
            out.append((bild(e, phase, 1.0), rest))
        return out
    n = max(2, round(sek * FPS))
    return [(bild(e, phase, i / max(n - 1, 1)), round(1000 / FPS)) for i in range(n)]


def _gifsicle(ziel: Path) -> None:
    exe = shutil.which("gifsicle")
    if not exe:
        return
    tmp = ziel.with_name(ziel.stem + "-opt.gif")
    r = subprocess.run([exe, "-O3", "--no-extensions", "-o", str(tmp), str(ziel)], capture_output=True, text=True)
    if r.returncode == 0 and tmp.exists():
        tmp.replace(ziel)
    else:
        print(f"gifsicle: {r.returncode} {r.stderr[-200:] if r.stderr else ''}", file=sys.stderr)
        if tmp.exists():
            tmp.unlink()


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    storyboard = Path(argv[argv.index("--storyboard") + 1]) if "--storyboard" in argv else None
    preview = Path(argv[argv.index("--preview-dir") + 1]) if "--preview-dir" in argv else None
    pal = palette()
    bilder, dauer = [], []
    for e in range(len(EINGABEN)):
        for phase, sek in PHASEN:
            for im, ms in _phase_bilder(e, phase, sek):
                bilder.append(auf_palette(im, pal))
                dauer.append(ms)
        for im, ms in _phase_bilder(e, "oder", ODER_SEK):
            bilder.append(auf_palette(im, pal))
            dauer.append(ms)
    ziel = REPO / "docs" / "bilder" / "ablauf.gif"
    bilder[0].save(ziel, save_all=True, append_images=bilder[1:], duration=dauer, loop=0, optimize=True, disposal=1)
    _gifsicle(ziel)
    gesamt = sum(dauer) / 1000
    print(f"{ziel.name}: {len(bilder)} Bilder, {gesamt:.1f} s, {ziel.stat().st_size} Bytes")
    if preview is not None:
        preview.mkdir(parents=True, exist_ok=True)
        szenen = [
            ("01-csv-typ.png", 0, "zeigen", 1.0),
            ("02-csv-einlegen.png", 0, "einlegen", 0.45),
            ("03-zugferd-im-ausgang.png", 0, "ruhe", 1.0),
            ("04-oder.png", 0, "oder", 1.0),
        ]
        for name, e, ph, t in szenen:
            p = preview / name
            bild(e, ph, t).save(p, optimize=True)
            print(f"  {name}")
    if storyboard is None:
        return
    szenen = [
        (0, "zeigen", 1.0, "1  Der Dateityp steht groß in der Mitte (hier CSV)"),
        (0, "einlegen", 0.5, "2  Das Symbol wandert in den Eingangsordner"),
        (0, "warten", 1.0, "3  Eine Datei liegt im Eingang"),
        (0, "hinein", 0.5, "4  Fakturafalter holt sie ab"),
        (0, "geprueft", 1.0, "5  Rechnung wird erzeugt und lokal geprüft (EN 16931, PDF/A-3)"),
        (0, "hinaus", 0.5, "6  Eine ZUGFeRD-PDF wandert in den Ausgang"),
        (0, "oder", 1.0, "7  „oder“ – danach derselbe Weg mit XML, dann mit PDF"),
    ]
    rand, kopf = 16, 34
    sb = Image.new("RGB", (B + 2 * rand, len(szenen) * (H + kopf) + rand), (247, 250, 252))
    d = ImageDraw.Draw(sb)
    for i, (e, ph, t, titel) in enumerate(szenen):
        y = rand + i * (H + kopf)
        d.text((rand, y + 6), titel, font=ImageFont.truetype(str(SCHRIFT_FETT), 17), fill=FARBEN["text"])
        sb.paste(bild(e, ph, t), (rand, y + kopf - 4))
        d.rectangle((rand, y + kopf - 4, rand + B - 1, y + kopf - 4 + H - 1), outline=FARBEN["ordner_dunkel"])
    sb.save(storyboard, optimize=True)


if __name__ == "__main__":
    main()
