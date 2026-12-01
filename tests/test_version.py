# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Versionsangabe (ab 1.0.0-rc3, angehoben auf 1.0.0-rc7): Quelltext, pyproject und Testdaten-Anleitung stimmen überein."""

import tomllib
from pathlib import Path

from fakturafalter import __version__, updatepruefung

ROOT = Path(__file__).resolve().parents[1]


def test_version_ueberall_gleich():
    assert __version__ == "1.0.0-rc7"
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == __version__
    anleitung = (ROOT / "packaging" / "testdaten" / "ANLEITUNG.txt").read_text(encoding="utf-8")
    assert anleitung.startswith(f"Fakturafalter {__version__} ")
    assert f"Fakturafalter-{__version__}-x86_64.AppImage" in anleitung
    for alt in ("1.0.0-rc2", "1.0.0-rc3", "1.0.0-rc5", "1.0.0-rc6"):
        assert f"Fakturafalter-{alt}-x86_64.AppImage" not in anleitung


def test_version_ist_vorabversion_vor_1_0_0():
    t = updatepruefung.version_tupel
    assert t("1.0.0-rc3") < t(__version__) < t("1.0.0")
