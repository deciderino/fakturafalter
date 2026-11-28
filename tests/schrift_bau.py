# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Testschriften mit fontTools erzeugen (rc3 S4): TTF, OTF/CFF, variabel, beliebiger fsType, fehlende Zeichen."""

from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.TupleVariation import TupleVariation

from fakturafalter.schriften import PFLICHTZEICHEN

ZEICHEN = sorted(set(PFLICHTZEICHEN + " ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz#[]<>_$@§*=²³×→−·"))


def _rechteck(pen, breite=500, hoehe=700):
    pen.moveTo((50, 0))
    pen.lineTo((50, hoehe))
    pen.lineTo((breite - 50, hoehe))
    pen.lineTo((breite - 50, 0))
    pen.closePath()


def bauen(pfad: Path, familie="Probe Grotesk", stil="Regular", fstype=0, cff=False, variabel=False,
          ohne: str = "", bold=False) -> Path:
    zeichen = [z for z in ZEICHEN if z not in ohne]
    namen = [".notdef", "space"] + [f"uni{ord(z):04X}" for z in zeichen if z != " "]
    cmap = {ord(z): (f"uni{ord(z):04X}" if z != " " else "space") for z in zeichen}
    fb = FontBuilder(1000, isTTF=not cff)
    fb.setupGlyphOrder(namen)
    fb.setupCharacterMap(cmap)
    breite = 600 if bold else 500
    if cff:
        cs = {}
        for n in namen:
            pen = T2CharStringPen(breite, None)
            if n != "space":
                _rechteck(pen, breite)
            cs[n] = pen.getCharString()
        fb.setupCFF(familie.replace(" ", "") + "-" + stil, {"FullName": f"{familie} {stil}"}, cs, {})
    else:
        gl = {}
        for n in namen:
            pen = TTGlyphPen(None)
            if n != "space":
                _rechteck(pen, breite)
            gl[n] = pen.glyph()
        fb.setupGlyf(gl)
    lsb = {n: 50 for n in namen}
    fb.setupHorizontalMetrics({n: (breite, lsb[n]) for n in namen})
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable({"familyName": familie, "styleName": stil,
                       "psName": familie.replace(" ", "") + "-" + stil})
    fb.setupOS2(sTypoAscender=800, usWinAscent=800, usWinDescent=200, fsType=fstype,
                usWeightClass=700 if bold else 400)
    fb.setupPost()
    if variabel:
        fb.setupFvar([("wght", 100, 400, 900, "Weight")], [])
        if not cff:
            var = {}
            for n in namen:
                if n == "space":
                    var[n] = [TupleVariation({"wght": (0, 1, 1)}, [(0, 0)] * 4)]
                else:  # rechte Kante wandert nach außen (fetter)
                    d = [(0, 0), (0, 0), (100, 0), (100, 0)]
                    var[n] = [TupleVariation({"wght": (0, 1, 1)}, d + [(0, 0), (100, 0), (0, 0), (0, 0)])]
            fb.setupGvar(var)
    fb.save(str(pfad))
    return pfad
