# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Beispiel rc7 (Testdaten, Test 31): CSV in Blöcken ohne Rechnungsnummer – Nummer aus dem Dateinamen,
Text vor der ersten Position als Bemerkung (BT-22) in der XML und sichtbar über der Positionstabelle."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import yaml

from fakturafalter import adapter_csv, cii, rechnen, sicht

from .test_rc7_bemerkung_sicht import _seiten

RC7 = Path(__file__).resolve().parent.parent / "beispiele" / "rc7"
BEMERKUNG = "Lieferung laut Lieferschein LS-2026-0701 vom 30.10.2026. Bei Rückfragen bitte die Rechnungsnummer angeben."


def _rechnung(konfig):
    profil = yaml.safe_load((RC7 / "profil-rc7-nummer-aus-dateiname.yaml").read_text(encoding="utf-8"))
    assert adapter_csv.nummer_aus_dateiname(profil)
    (r,) = adapter_csv.lesen(RC7 / "RE-2026-0701.csv", profil, konfig)
    rechnen.berechnen(r)
    return r


def test_beispiel_rc7_nummer_summen_bemerkung(konfig):
    r = _rechnung(konfig)
    assert r.nummer == "RE-2026-0701"
    assert r.herkunft["BT-1"].quelle == "dateiname:RE-2026-0701.csv"
    assert len(r.positionen) == 3
    assert (r.summen.netto, r.summen.brutto) == (Decimal("114.80"), Decimal("128.84"))
    assert not [h for h in r.hinweise if h.stufe in ("fehler", "pruefen")], [h.text for h in r.hinweise]
    assert any(t == BEMERKUNG for t, _c in r.bemerkungen)
    assert BEMERKUNG.encode() in cii.erzeugen(r)
    assert sicht.bemerkungen_fuer_sicht(r) == [BEMERKUNG]
    t = _seiten(sicht.erzeugen(r, "de"))[0]
    assert t.count("LS-2026-0701") == 1 and t.index("LS-2026-0701") < t.index("Bezeichnung")
