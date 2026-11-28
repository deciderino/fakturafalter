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
