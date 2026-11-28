# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Alle in README und Handbuch genannten Bilder existieren; GIFs bleiben unter dem Größenbudget."""

from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BILDER = REPO / "docs" / "bilder"
GIF_BUDGET = 2_500_000

_MD = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
_IMG = re.compile(r"""<img\b[^>]*\bsrc=["']([^"']+)["']""", re.IGNORECASE)


def _refs(text: str) -> list[str]:
    return [m.group(1) for m in _MD.finditer(text)] + [m.group(1) for m in _IMG.finditer(text)]


def test_readme_und_handbuch_bilder_existieren():
    fehlend = []
    for md, basis in (
        (REPO / "README.md", REPO),
        (REPO / "docs" / "handbuch.md", REPO / "docs"),
    ):
        for ref in _refs(md.read_text(encoding="utf-8")):
            if ref.startswith(("http://", "https://", "data:")):
                continue
            pfad = (basis / ref.split()[0]).resolve()
            if not pfad.is_file():
                fehlend.append(f"{md.name}: {ref} -> {pfad}")
    assert not fehlend, "fehlende Bilder:\n" + "\n".join(fehlend)


def test_readme_gifs_im_budget():
    zu_gross = []
    for name in (
        "ablauf.gif",
        "statusleiste.gif",
        "layouteditor.gif",
        "assistent-csv.gif",
        "assistent-pdf.gif",
    ):
        p = BILDER / name
        assert p.is_file(), name
        if p.stat().st_size > GIF_BUDGET:
            zu_gross.append(f"{name}: {p.stat().st_size} B")
    assert not zu_gross, "GIFs über 2,5 MB:\n" + "\n".join(zu_gross)


def test_genau_ein_dunkles_standbild():
    dunkel = sorted(p.name for p in BILDER.glob("*dunkel*"))
    assert dunkel == ["hauptfenster-dunkel.png"]
