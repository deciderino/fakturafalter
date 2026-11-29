# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Fiktive Rechnungs-PDFs für die rc5-Tests: gemischte Steuersätze mit USt-Zeilen je Satz im Summenblock, Abzug und
Zuschlag auf die ganze Rechnung, Skonto. Alle Namen, Anschriften, Kennungen und Zahlen sind erfunden."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from .pdfbau_rc4 import _gen, de

D = Decimal
C2 = D("0.01")

# Bezeichnung, Menge, Preis, Satz
POS_GEMISCHT = [
    ("Fachbuch Zerspanungstechnik", D("4"), D("50.00"), D("7")),
    ("Messschieber digital 150 mm", D("2"), D("100.00"), D("19")),
    ("Schulung Messtechnik vor Ort", D("1"), D("100.00"), D("19")),
]
POS_EIN_SATZ = [
    ("Messschieber digital 150 mm", D("2"), D("100.00"), D("19")),
    ("Bügelmessschraube 0-25 mm", D("4"), D("50.00"), D("19")),
]


def _r(x: D) -> D:
    return x.quantize(C2, ROUND_HALF_UP)


def rechnung_pdf(ziel: Path, nr: str, *, positionen=None, abzuege=(), zuschlaege=(), steuerzeilen=True,
                 steuerzeile_falsch: D | None = None, skonto: str = "", netto_je_satz: bool = True) -> tuple[Path, dict]:
    """``abzuege``/``zuschlaege``: [(Text im Druck, Betrag, Satz für die Rechnung)]. ``steuerzeilen``: USt je Satz im
    Summenblock („USt 19 % auf 300,00“ + Betrag). ``steuerzeile_falsch``: so viel mehr USt in der ersten Steuerzeile
    gedruckt (Summen bleiben richtig). -> (Pfad, Sollwerte)."""
    g = _gen()
    pos = positionen or POS_GEMISCHT
    pfad = ziel / f"{nr}.pdf"
    b = g.Blatt(pfad)
    b.t(50, 36, "LEHMKUHL", 22, fett=True)
    b.t(545, 40, "Messtechnik Lehmkuhl GmbH", 9, fett=True, rechts=True)
    for j, z in enumerate(["Uhrmacherweg 7", "78050 Villingen-Schwenningen", "Tel. 07721 990310",
                           "rechnung@messtechnik-lehmkuhl.invalid"]):
        b.t(545, 52 + j * 11, z, 8, rechts=True)
    b.linie(50, 112, 545, 0.8)
    b.t(50, 128, "Messtechnik Lehmkuhl GmbH · Uhrmacherweg 7 · 78050 Villingen-Schwenningen", 6)
    for j, z in enumerate(["Werkzeugbau Sonnleitner GmbH", "Kesselbergstraße 12", "82431 Kochel"]):
        b.t(50, 142 + j * 13, z, 10)
    for j, (lab, w) in enumerate([("Rechnung Nr.:", nr), ("Rechnungsdatum:", "05.11.2026"),
                                  ("Lieferdatum:", "04.11.2026")]):
        b.t(350, 132 + j * 14, lab, 9)
        b.t(545, 132 + j * 14, w, 9, rechts=True)
    b.t(50, 222, "RECHNUNG", 15, fett=True)
    top = 266
    b.flaeche(48, top - 4, 499, 17, 0.88)
    for x, t, rechts in [(52, "Pos", False), (80, "Bezeichnung", False), (330, "Menge", True),
                         (400, "Preis €", True), (450, "USt", True), (545, "Betrag €", True)]:
        b.t(x, top, t, 8, fett=True, rechts=rechts)
    top += 22
    basis: dict[D, D] = {}
    summe = D("0")
    for n, (text, menge, preis, satz) in enumerate(pos, 1):
        gesamt = _r(menge * preis)
        summe += gesamt
        basis[satz] = basis.get(satz, D("0")) + gesamt
        for x, t, rechts in [(52, str(n), False), (80, text, False), (330, g.menge_de(menge), True),
                             (400, de(preis), True), (450, f"{satz:g} %", True), (545, de(gesamt), True)]:
            b.t(x, top, t, 8, rechts=rechts)
        top += 16
    b.linie(48, top, 547, 0.5)
    top += 10
    zeilen = [("Warenwert netto", de(summe), False)]
    for text, betrag, satz in abzuege:
        zeilen.append((text, "-" + de(betrag), False))
        basis[satz] -= betrag
    for text, betrag, satz in zuschlaege:
        zeilen.append((text, de(betrag), False))
        basis[satz] += betrag
    netto = sum(basis.values(), D("0"))
    ust = {s: _r(bb * s / 100) for s, bb in basis.items()}
    ust_summe = sum(ust.values(), D("0"))
    if abzuege or zuschlaege:
        zeilen.append(("Nettobetrag", de(netto), False))
    if steuerzeilen:
        for i, s in enumerate(sorted(basis, reverse=True)):
            gedruckt = ust[s] + (steuerzeile_falsch if (i == 0 and steuerzeile_falsch) else D("0"))
            lab = f"USt {s:g} % auf {de(basis[s])}" if netto_je_satz else f"USt {s:g} %"
            zeilen.append((lab, de(gedruckt), False))
    zeilen.append(("Summe USt", de(ust_summe), False))
    zeilen.append(("Rechnungsbetrag EUR", de(netto + ust_summe), True))
    for lab, w, fett in zeilen:
        b.t(330, top, lab, 9, fett=fett)
        b.t(545, top, w, 9, fett=fett, rechts=True)
        top += 14
    b.t(50, top + 20, skonto or "Zahlbar innerhalb 30 Tagen ohne Abzug.", 9)
    b.linie(50, 772, 545, 0.4)
    b.t(50, 778, "Messtechnik Lehmkuhl GmbH · Uhrmacherweg 7 · 78050 Villingen-Schwenningen · Amtsgericht Freiburg "
        "HRB 990077", 6.5)
    b.t(50, 788, "USt-IdNr. DE290319664 · St.-Nr. 22/146/09931 · IBAN DE34 0000 0000 0071 1008 42 · Musterbank "
        "Villingen", 6.5)
    b.fertig()
    return pfad, {"positionen": summe, "netto": netto, "ust": ust_summe, "brutto": netto + ust_summe,
                  "ust_je_satz": ust, "basis_je_satz": basis}
