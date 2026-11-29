# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Fiktive Rechnungs-PDFs mit weiteren Positionsspalten für die rc4-Tests (Rabatt, Zuschlag, Referenzen, Kennungen).
Alle Namen, Anschriften, Kennungen und Zahlen sind erfunden."""
from __future__ import annotations

import importlib.util
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

D = Decimal
C2 = D("0.01")
IND = Path(__file__).resolve().parents[1] / "beispiele" / "industrie"


def _gen():
    if "ind_erzeuge" in sys.modules:
        return sys.modules["ind_erzeuge"]
    spec = importlib.util.spec_from_file_location("ind_erzeuge", IND / "erzeuge_beispiele.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    sys.path.insert(0, str(IND.parent / "pdf-erkennung"))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.pop(0)
    return mod


def de(x: Decimal) -> str:
    return _gen().de(x)


def netto(menge: D, preis: D, rabatt_pct: D | None = None, rabatt_betrag: D | None = None,
          zuschlag_betrag: D | None = None, zuschlag_pct: D | None = None) -> D:
    b = (menge * preis).quantize(C2, ROUND_HALF_UP)
    if rabatt_pct:
        b -= (b * rabatt_pct / 100).quantize(C2, ROUND_HALF_UP)
    if rabatt_betrag:
        b -= rabatt_betrag
    if zuschlag_pct:
        b += (b * zuschlag_pct / 100).quantize(C2, ROUND_HALF_UP)
    if zuschlag_betrag:
        b += zuschlag_betrag
    return b


# je Position: Art.-Nr., Bezeichnung, Menge, Preis, Rabatt %, Rabatt Betrag, Zuschlag Betrag, Bestellpos., Ihre Art.-Nr., GTIN, Land
POS = [
    dict(art="A-100", text="Sechskantschraube M8x30", menge=D("100"), preis=D("0.50"), rp=D("10"), rb=None, zb=None,
         bp="10", kart="KD-4711", gtin="4006381333931", land="DE"),
    dict(art="A-200", text="Scheibe 8,4 verzinkt", menge=D("200"), preis=D("0.10"), rp=None, rb=D("2.00"), zb=None,
         bp="20", kart="KD-0815", gtin="4006381333948", land="CZ"),
    dict(art="A-300", text="Sondermutter M8", menge=D("10"), preis=D("1.20"), rp=None, rb=None, zb=D("3.00"),
         bp="30", kart="KD-1234", gtin="4006381333955", land="PL"),
]


def rechnung_pdf(ziel: Path, nr: str = "NB-26-7001", *, spalten: str = "rabatt", positionen=None) -> tuple[Path, dict]:
    """``spalten``: "rabatt" (Rabatt %, Rabatt Betrag, Zuschlag Betrag) oder "refs" (Bestellpos., Ihre Art.-Nr., GTIN,
    Herkunft). -> (Pfad, Summen)."""
    g = _gen()
    pos = positionen or POS
    pfad = ziel / f"{nr}.pdf"
    b = g.Blatt(pfad)
    b.t(50, 36, "BRÜCKNER", 22, fett=True)
    b.t(545, 40, "Normteile Brückner GmbH", 9, fett=True, rechts=True)
    for j, z in enumerate(["Gewerbering 14", "42897 Remscheid", "Tel. 02191 990420", "rechnung@normteile-brueckner.invalid"]):
        b.t(545, 52 + j * 11, z, 8, rechts=True)
    b.linie(50, 112, 545, 0.8)
    b.t(50, 128, "Normteile Brückner GmbH · Gewerbering 14 · 42897 Remscheid", 6)
    for j, z in enumerate(["Maschinenbau Halder KG", "Talsperrenweg 3", "58511 Lüdenscheid"]):
        b.t(50, 142 + j * 13, z, 10)
    for j, (lab, w) in enumerate([("Rechnung Nr.:", nr), ("Rechnungsdatum:", "05.10.2026"), ("Lieferdatum:", "04.10.2026"),
                                  ("Ihre Bestellung:", "B-4500")]):
        b.t(350, 132 + j * 14, lab, 9)
        b.t(545, 132 + j * 14, w, 9, rechts=True)
    b.t(50, 222, "RECHNUNG", 15, fett=True)
    top = 266
    b.flaeche(48, top - 4, 499, 17, 0.88)
    if spalten == "rabatt":
        kopf = [(52, "Pos", False), (78, "Art.-Nr.", False), (130, "Bezeichnung", False), (300, "Menge", True),
                (330, "Preis €", True), (376, "Rabatt %", True), (430, "Rabatt €", True), (484, "Zuschlag €", True),
                (545, "Betrag €", True)]
    else:
        kopf = [(48, "Pos", False), (70, "Best.-Pos.", False), (125, "Ihre Art.-Nr.", False), (205, "GTIN", False),
                (272, "Bezeichnung", False), (400, "Menge", True), (410, "Herkunft", False), (500, "Preis €", True),
                (545, "Betrag €", True)]
    for x, t, rechts in kopf:
        b.t(x, top, t, 8, fett=True, rechts=rechts)
    top += 22
    summe = D("0")
    for n, p in enumerate(pos, 1):
        gesamt = netto(p["menge"], p["preis"], p.get("rp"), p.get("rb"), p.get("zb"))
        summe += gesamt
        if spalten == "rabatt":
            werte = [(52, str(n * 10), False), (78, p["art"], False), (130, p["text"], False),
                     (300, g.menge_de(p["menge"]), True), (330, de(p["preis"]), True),
                     (376, (de(p["rp"]) + " %") if p["rp"] else "", True), (430, de(p["rb"]) if p["rb"] else "", True),
                     (484, de(p["zb"]) if p["zb"] else "", True), (545, de(gesamt), True)]
        else:
            werte = [(48, str(n * 10), False), (70, p["bp"], False), (125, p["kart"], False), (205, p["gtin"], False),
                     (272, p["text"], False), (400, g.menge_de(p["menge"]), True), (410, p["land"], False),
                     (500, de(p["preis"]), True), (545, de(netto(p["menge"], p["preis"])), True)]
            summe += netto(p["menge"], p["preis"]) - gesamt
        for x, t, rechts in werte:
            if t:
                b.t(x, top, t, 8, rechts=rechts)
        top += 16
    b.linie(48, top, 547, 0.5)
    top += 10
    ust = (summe * 19 / 100).quantize(C2, ROUND_HALF_UP)
    for lab, w, fett in [("Warenwert netto", de(summe), False), ("zzgl. 19 % USt", de(ust), False),
                         ("Rechnungsbetrag EUR", de(summe + ust), True)]:
        b.t(380, top, lab, 9, fett=fett)
        b.t(545, top, w, 9, fett=fett, rechts=True)
        top += 14
    b.t(50, top + 20, "Zahlbar innerhalb 30 Tagen ohne Abzug.", 9)
    b.linie(50, 772, 545, 0.4)
    b.t(50, 778, "Normteile Brückner GmbH · Gewerbering 14 · 42897 Remscheid · Amtsgericht Wuppertal HRB 990042", 6.5)
    b.t(50, 788, "USt-IdNr. DE290319664 · St.-Nr. 126/5743/0815 · IBAN DE34 0000 0000 0071 1008 42 · Musterbank Remscheid", 6.5)
    b.fertig()
    return pfad, {"netto": summe, "ust": ust, "brutto": summe + ust}
