# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Summen und Umsatzsteuer nach EN 16931 rechnen, Kontrollwerte vergleichen."""
from __future__ import annotations

import logging
from collections import OrderedDict
from dataclasses import replace
from decimal import ROUND_HALF_UP, Decimal

from . import sicht
from .modell import Rechnung, Steuer, SteuerZeile, Summen, ZuAbschlag

# Ab 1.0.0-rc3 gibt es für Geldbeträge keine Toleranz mehr: Die Quelle führt, die App vergleicht exakt auf den Cent.
CENT = Decimal("0.01")                  # Rundung auf ganze Cent (nur dort, wo ein Rechenweg sie vorsieht)
log = logging.getLogger(__name__)


def runden(d: Decimal) -> Decimal:
    return d.quantize(CENT, rounding=ROUND_HALF_UP)


def positionsbetrag(menge: Decimal | None, preis: Decimal | None, preiseinheit: Decimal | None) -> Decimal:
    """BT-131 = BT-129 × BT-146 ÷ BT-149 (gerundet). Fehlende Menge/Preis zählen als 0, Preiseinheit ≤ 0 als 1 –
    dieselbe Rechnung für Vorschau und Speichern."""
    basis = preiseinheit if preiseinheit and preiseinheit > 0 else Decimal("1")
    return runden((menge or Decimal("0")) * (preis or Decimal("0")) / basis)


def betrag_passt(berechnet: Decimal, quelle: Decimal | None) -> bool:
    """Gelieferter Betrag gleich dem gerechneten – exakt (ab rc3 keine Toleranz)."""
    return quelle is None or Decimal(str(quelle)) == berechnet


def _za_rechnen(za: ZuAbschlag, basis_standard: Decimal) -> Decimal:
    """Betrag eines Zu-/Abschlags (BT-92/99, BT-136/141): angegeben oder Basis × Prozent ÷ 100 (EN 16931
    lässt beides zu; die Basis fehlt oft und ist dann der Zeilen- bzw. Gruppenbetrag)."""
    za.ist_basis = za.basis
    if za.betrag is not None:
        za.ist_betrag = runden(za.betrag)
    elif za.prozent is not None:
        za.ist_basis = za.basis if za.basis is not None else runden(basis_standard)
        za.ist_betrag = runden(za.ist_basis * za.prozent / Decimal(100))
    else:
        za.ist_betrag = Decimal("0")
    return za.ist_betrag * za.vorzeichen


def _preis_ergaenzen(r: Rechnung, p) -> None:
    """BT-146 = BT-148 − BT-147 (EN 16931, Preisnachlass): fehlende Seite ergänzen, Widerspruch melden."""
    if p.bruttopreis is None:
        return
    rabatt = p.preisrabatt or Decimal("0")
    if p.einzelpreis is None:
        p.einzelpreis = p.bruttopreis - rabatt
    elif p.preisrabatt is None:
        if p.bruttopreis >= p.einzelpreis:
            p.preisrabatt = p.bruttopreis - p.einzelpreis
    elif p.bruttopreis - rabatt != p.einzelpreis:
        r.hinweis("pruefen", f"Brutto-Einzelpreis {p.bruttopreis} − Preisnachlass {rabatt} ≠ Einzelpreis "
                  f"{p.einzelpreis}", f"Pos {p.nr} BT-146")


MAX_PREIS_STELLEN = 4  # KoSIT und Mustang bestätigt (tests/test_rc3_genauigkeit.py)


def _preis_stellen_pruefen(r: Rechnung, p) -> None:
    """Einzelpreise behalten ihre gelieferten Stellen (ab rc3, nie gerundet). Mehr als 4 Nachkommastellen (nach
    Kürzen der Nullen) gibt keine sinnvolle Rechnung – dann „prüfen“ mit dem Weg zur Einstellung im Profil."""
    for attr, was, bt in (("einzelpreis", "Preis", "BT-146"), ("bruttopreis", "Bruttopreis", "BT-148"),
                          ("preisrabatt", "Preisnachlass", "BT-147")):
        v = getattr(p, attr)
        if v is not None and stellen(v) > MAX_PREIS_STELLEN:
            r.hinweis("pruefen", f"{was} {v} hat mehr als {MAX_PREIS_STELLEN} Nachkommastellen. Wählen Sie im Profil "
                      "unter „Nachkommastellen bei Preisen“ eine feste Zahl.", f"Pos {p.nr} {bt}")


def _text_abgleichen(r: Rechnung, erste: Steuer, st: Steuer) -> None:
    """Eine Gruppe je Kategorie: weicht der Befreiungstext einer weiteren Position ab, gilt der erste (Hinweis)."""
    if erste is st or erste.kategorie not in EINE_GRUPPE:
        return
    a, b = (erste.befreiungsgrund or "").strip(), (st.befreiungsgrund or "").strip()
    if a and b and a != b and not any(h.feld == "BT-120" and b in h.text for h in r.hinweise):
        r.hinweis("warnung", f"Kategorie {st.kategorie}: abweichender Befreiungsgrund „{b}“ – in der "
                  f"Steueraufschlüsselung gilt „{a}“ (eine Gruppe je Kategorie, EN 16931)", "BT-120")


def _steuerwaehrung(r: Rechnung, s: Summen) -> None:
    """Fremdwährung: USt zusätzlich in EUR (BT-6/BT-111, Art. 230 MwStSystRL, Umrechnung § 16 Abs. 6 UStG).
    Kurs „1 EUR = x BT-5“ und/oder BT-111 kommen aus den Daten; ohne beides hält die Pflichtprüfung an."""
    r.steuerwaehrung = ""
    s.ust_steuerwaehrung = None
    if (r.waehrung or "EUR").strip().upper() == "EUR":
        return
    warn = []
    if r.zahlung.art in ("58", "59") or r.zahlung.mandat:
        warn.append((f"Rechnung in {r.waehrung}, Zahlungsart SEPA (Überweisung/Lastschrift) läuft in EUR – "
                     "Zahlungsart bzw. Bankverbindung prüfen.", "BT-81"))
    if r.kursdatum and r.datum and (r.datum - r.kursdatum).days > 62:
        warn.append((f"Kursdatum {r.kursdatum:%d.%m.%Y} ist älter als zwei Monate (§ 16 Abs. 6 UStG: Kurs des "
                     "Leistungsmonats).", "kurs"))
    for text, feld in warn:
        if not any(h.text == text for h in r.hinweise):
            r.hinweis("warnung", text, feld)
    if s.ust == 0:
        return
    berechnet = runden(s.ust / r.kurs) if r.kurs and r.kurs > 0 else None
    quelle = r.ust_eur_quelle
    if berechnet is None and quelle is None:
        return
    r.steuerwaehrung = "EUR"
    if quelle is not None and berechnet is not None:
        if abs(quelle) != berechnet:
            r.hinweis("pruefen", f"USt in EUR laut Quelle {quelle} ≠ USt {s.ust} {r.waehrung} ÷ Kurs {r.kurs} = "
                      f"{berechnet} EUR", "BT-111")
        s.ust_steuerwaehrung = runden(abs(quelle))
    else:
        s.ust_steuerwaehrung = berechnet if berechnet is not None else runden(abs(quelle))


def _beleg_steuer_zuordnen(r: Rechnung, gruppen: "OrderedDict[tuple, list]") -> None:
    """Belegebene ohne Steuersatz: bei nur einem Satz diesen nehmen; Prozent-Nachlässe bei mehreren Sätzen je
    Satz aufteilen (Basis = Gruppenbetrag); feste Beträge bei mehreren Sätzen nicht still verteilen."""
    neu: list[ZuAbschlag] = []
    offen = _steuerblock_netto_offen(r, gruppen)
    for za in r.zu_abschlaege:  # Einträge mit Satz zuerst abziehen
        if za.steuer is not None and za.betrag is not None and gruppe(za.steuer) in offen:
            offen[gruppe(za.steuer)] -= Decimal(str(za.betrag)) * za.vorzeichen
    for za in r.zu_abschlaege:
        g_block = _za_aus_steuerblock(za, offen) if za.steuer is None and len(gruppen) > 1 else None
        if za.steuer is not None:
            neu.append(za)
        elif g_block is not None:  # ab rc5: das Netto je Satz laut Quelle löst den Satz eindeutig auf
            za.steuer = gruppen[g_block][0]
            offen[g_block] -= za.betrag * za.vorzeichen
            neu.append(za)
            was = "Zuschlag" if za.zuschlag else "Nachlass"
            r.hinweis("info", f"{was} „{za.grund or za.grund_code}“: Steuersatz {_satz_text(za.steuer)} aus dem "
                      "Netto je Steuersatz der Quelle (eindeutig)", "BT-95" if not za.zuschlag else "BT-102")
        elif len(gruppen) <= 1:
            za.steuer = next(iter(gruppen.values()))[0] if gruppen else Steuer()
            neu.append(za)
        elif za.betrag is None and za.prozent is not None and za.basis is None:
            neu.extend(replace(za, steuer=st) for st, *_ in gruppen.values())
        else:
            st = max(gruppen.values(), key=lambda g: g[1])[0]
            za.steuer = st
            neu.append(za)
            was = "Zuschlag" if za.zuschlag else "Nachlass"
            r.hinweis("pruefen", f"{was} „{za.grund or za.grund_code}“ ohne Steuersatz bei mehreren Steuersätzen – "
                      f"vorläufig {st.kategorie} {st.satz:g} % zugeordnet. Fakturafalter verteilt Beträge nicht "
                      "anteilig: bitte den Steuersatz angeben (in der Zeile oder über die USt-Zeilen je Steuersatz)",
                      "BT-95" if not za.zuschlag else "BT-102")
    r.zu_abschlaege = neu


def _steuerblock_netto_offen(r: Rechnung, gruppen: "OrderedDict[tuple, list]") -> dict[tuple, Decimal]:
    """Ab rc5: je Steuergruppe Netto laut Steuerblock der Quelle − Summe der Positionen (nur eindeutig zugeordnete
    Zeilen mit Netto). Bleibt eine Differenz, gehört dort ein Belegrabatt/-zuschlag ohne Satz hin."""
    offen: dict[tuple, Decimal] = {}
    for sq in r.steuer_quelle:
        if sq.basis is None:
            continue
        kat = (sq.kategorie or "").strip().upper()
        kand = [g for g, (st, _b, _z) in gruppen.items()
                if st.satz == sq.satz and (st.kategorie == kat if kat else (st.kategorie == "S" or sq.satz == 0))]
        if len(kand) == 1:
            offen[kand[0]] = Decimal(str(sq.basis)) - runden(gruppen[kand[0]][1])
    return offen


def _za_aus_steuerblock(za: ZuAbschlag, offen: dict[tuple, Decimal]) -> tuple | None:
    """Genau eine Gruppe, deren Netto laut Quelle um genau diesen Betrag abweicht? -> Gruppe, sonst None."""
    if za.betrag is None:
        return None
    soll = Decimal(str(za.betrag)) * za.vorzeichen
    kand = [g for g, d in offen.items() if d == soll]
    return kand[0] if len(kand) == 1 else None


# Kategorien, die in BG-23 genau eine Gruppe bilden (BR-AE-01, BR-IC-01, BR-G-01, BR-O-01, BR-E-01): gruppiert
# wird nur nach der Kategorie, nicht nach dem Befreiungstext.
EINE_GRUPPE = ("AE", "K", "G", "O", "E")


def gruppe(st: Steuer) -> tuple:
    return (st.kategorie,) if st.kategorie in EINE_GRUPPE else (st.kategorie, st.satz)


def stellen(d) -> int:
    """Nachkommastellen eines Werts ohne Nullen am Ende (10,500 -> 1, 10,005 -> 3, 12 -> 0)."""
    exp = Decimal(str(d)).normalize().as_tuple().exponent
    return -exp if isinstance(exp, int) and exp < 0 else 0


def _cent_genau(r: Rechnung, d, was: str, feld: str) -> bool:
    """Gelieferter Rechnungsbetrag hat höchstens 2 Nachkommastellen (EN 16931, BR-DEC)? Sonst „prüfen“ – die
    App rundet keinen gelieferten Betrag."""
    if d is None or stellen(d) <= 2:
        return True
    r.hinweis("pruefen", f"Betrag mit mehr als 2 Nachkommastellen: {was} {d} (Quelle) – bitte in der Quelle "
              "korrigieren, Fakturafalter rundet keine gelieferten Beträge", feld)
    return False


def _satz_text(st: Steuer) -> str:
    return f"{st.kategorie} {st.satz:g} %" if st.kategorie != "S" else f"{st.satz:g} %"


def _steuer_je_zeile(betraege: list[Decimal], satz: Decimal) -> Decimal:
    return sum((runden(b * satz / Decimal(100)) for b in betraege), Decimal("0"))


def _steuerblock_zuordnen(r: Rechnung, gruppen: "OrderedDict[tuple, list]") -> dict[tuple, object]:
    """Steuerblock der Quelle (je Satz) den Steuergruppen der Positionen zuordnen. Passt eine Zeile zu keiner
    Gruppe oder fehlt eine Gruppe mit Satz > 0 im Block -> „prüfen“. -> {Gruppe: SteuerQuelle}"""
    zu: dict[tuple, object] = {}
    for sq in r.steuer_quelle:
        kat = (sq.kategorie or "").strip().upper()
        kandidaten = [
            g for g, (st, _b, _z) in gruppen.items()
            if st.satz == sq.satz and (st.kategorie == kat if kat else (st.kategorie == "S" or sq.satz == 0))
        ]
        if len(kandidaten) != 1 or kandidaten[0] in zu:
            r.hinweis("pruefen", f"Steuerblock der Quelle: Zeile {sq.satz:g} % ({sq.betrag}) passt zu keiner "
                      "Positionsgruppe (bzw. nicht eindeutig)", "BG-23")
            continue
        zu[kandidaten[0]] = sq
    for g, (st, _b, _z) in gruppen.items():
        if g not in zu and st.satz != 0:
            r.hinweis("pruefen", f"Steuerblock der Quelle nennt den Satz {_satz_text(st)} nicht", "BG-23")
    return zu


def _steuer_ermitteln(r: Rechnung, s: Summen, gruppen: "OrderedDict[tuple, list]") -> dict[tuple, Decimal]:
    """Umsatzsteuer je Gruppe (BT-117): Die Quelle führt, die App rechnet nur gegen (ab rc3, keine Toleranz).

    Kandidaten je Gruppe: A = runden(Σ Netto × Satz) (EN 16931), B = Σ runden(Netto je Zeile × Satz) (viele
    Warenwirtschaften), C = Σ USt-Betrag je Zeile laut Quelle. Geliefert werden kann ein Steuerblock je Satz,
    die USt je Zeile, die Summe USt (BT-110) oder Brutto (BT-112/BT-115, dann USt = Brutto − Netto). Der Weg,
    der den gelieferten Wert exakt trifft, gilt; trifft keiner oder ist die Aufteilung mehrdeutig -> „prüfen“."""
    a = {g: runden(b * st.satz / Decimal(100)) for g, (st, b, _z) in gruppen.items()}
    b_ = {g: _steuer_je_zeile([x for x, _u in z], st.satz) for g, (st, _b, z) in gruppen.items()}
    # C: USt je Zeile aus der Quelle – jede Zeile wird exakt gegengeprüft (Netto der Zeile × Satz, gerundet)
    c: dict[tuple, Decimal] = {}
    teil: dict[tuple, Decimal] = {}  # ab rc4 (Befund 3): gelieferte Zeilen-USt je Gruppe, wenn nur ein Teil der Zeilen liefert
    zeilen_ust = any(u is not None for _st, _b, z in gruppen.values() for _x, u in z)
    if zeilen_ust:
        for g, (st, _b, z) in gruppen.items():
            if st.satz == 0:  # steuerfrei: leere USt-Zelle zählt als 0
                z = [(x, Decimal("0") if u is None else u) for x, u in z]
            for x, u in z:  # jede gelieferte Zeile exakt (fängt vertauschte Sätze)
                if u is None:
                    continue
                soll = runden(x * st.satz / Decimal(100))
                if _cent_genau(r, u, "USt-Betrag der Zeile", "BT-117") and u != soll:
                    r.hinweis("pruefen", f"USt-Betrag einer Zeile laut Quelle {u} ≠ Netto {x} × {_satz_text(st)} "
                              f"= {soll}", "BT-117")
            fehlt = [x for x, u in z if u is None]
            if fehlt:
                # z. B. Belegrabatt aus dem Kopf ohne eigene Zeilensteuer: liefert die Quelle eine Summe (USt oder
                # Brutto), entscheidet diese exakt (Weg A/B); sonst fehlt die Steuer -> „prüfen“
                if r.steuer_quelle:  # ab rc4 (Befund 3): der Steuerblock je Satz entscheidet und prüft exakt
                    r.hinweis("info", f"USt-Betrag je Zeile fehlt in {len(fehlt)} Zeile(n) mit {_satz_text(st)}: "
                              "geprüft wird gegen den Steuerblock der Quelle", "BT-117")
                    teil[g] = sum((u for _x, u in z if u is not None), Decimal("0"))
                elif _steuer_gesamt_quelle(r, s)[0] is None and _darf_berechnen(r):
                    # ab rc4 (Summenregel): nichts anderes geliefert – gelieferte Zeilen exakt geprüft, Rest nach Weg A
                    r.hinweis("info", f"USt-Betrag je Zeile fehlt in {len(fehlt)} Zeile(n) mit {_satz_text(st)}: die "
                              "gelieferten Zeilen sind geprüft, der Rest wird je Steuersatz berechnet", "BT-117")
                    teil[g] = sum((u for _x, u in z if u is not None), Decimal("0"))
                elif _steuer_gesamt_quelle(r, s)[0] is not None:
                    r.hinweis("info", f"USt-Betrag je Zeile fehlt in {len(fehlt)} Zeile(n) mit {_satz_text(st)}: "
                              "geprüft wird gegen die Summe der Quelle", "BT-117")
                else:
                    r.hinweis("pruefen", f"USt-Betrag je Zeile fehlt in {len(fehlt)} Zeile(n) mit "
                              f"{_satz_text(st)}", "BT-117")
                continue
            c[g] = sum((u for _x, u in z), Decimal("0"))
    mit_steuer = [g for g, (st, _b, _z) in gruppen.items() if st.satz != 0]
    quelle: dict[tuple, Decimal] = {}
    if r.steuer_quelle:
        for g, sq in _steuerblock_zuordnen(r, gruppen).items():
            st, basis, _z = gruppen[g]
            if not _cent_genau(r, sq.betrag, f"USt {_satz_text(st)}", "BT-117"):
                continue
            if sq.basis is not None and _cent_genau(r, sq.basis, f"Netto {_satz_text(st)}", "BT-116") \
                    and sq.basis != runden(basis):
                r.hinweis("pruefen", f"Steuerblock der Quelle: Netto {_satz_text(st)} {sq.basis} ≠ Summe der "
                          f"Positionen {runden(basis)}", "BT-116")
            quelle[g] = sq.betrag
            if g in teil and teil[g] > sq.betrag:
                r.hinweis("pruefen", f"USt {_satz_text(st)}: die gelieferten Zeilen-USt ergeben {teil[g]} und sind "
                          f"damit größer als der Steuerblock {sq.betrag}", "BT-117")
            if g in c and c[g] != sq.betrag:
                r.hinweis("pruefen", f"USt {_satz_text(st)}: Steuerblock {sq.betrag} ≠ Summe der USt je Zeile "
                          f"{c[g]}", "BT-117")
            elif g not in c and sq.betrag not in (a[g], b_[g]):
                r.hinweis("pruefen", f"USt {_satz_text(st)} laut Quelle {sq.betrag} ≠ je Satz gerechnet {a[g]} "
                          f"und ≠ je Zeile gerundet {b_[g]}", "BT-117")
        if quelle:
            r.rechenweg = "block"
            r.hinweis("info", "Umsatzsteuer je Steuersatz aus der Quelle übernommen und exakt gegengeprüft",
                      "BT-117")
    elif c and len(c) == len(gruppen):
        quelle = dict(c)
        r.rechenweg = "C"
        r.hinweis("info", "Umsatzsteuer je Zeile aus der Quelle übernommen und exakt gegengeprüft", "BT-117")
    if quelle:
        return {g: quelle.get(g, a[g]) for g in gruppen}
    if not mit_steuer:
        return a  # nur 0 %: es gibt keine Steuer zu liefern
    gesamt, woher = _steuer_gesamt_quelle(r, s)
    if gesamt is None:
        if r.steuer_pflicht:
            if _darf_berechnen(r):  # ab rc4 (Summenregel): fehlt die Steuer, rechnet die App – und sagt es
                return _steuer_berechnet(r, gruppen, a, c, teil)
            if r.steuer_berechnen:  # CSV/Excel, aber nicht vollständig gelesen (Q2)
                r.hinweis("pruefen", "Steuerbetrag fehlt in der Quelle, und die Datei ist nicht vollständig gelesen ("
                          + "; ".join(r.einlesung_luecken) + "). Fakturafalter berechnet die Umsatzsteuer nur bei "
                          "vollständiger Einlesung – bitte die Quelle prüfen oder „Summe USt“ zuordnen", "BT-110")
            else:  # PDF allein (Q3): bleibt streng
                r.hinweis("pruefen", "Steuerbetrag fehlt in der Quelle. Beim Lesen eines PDF ohne CSV kann "
                          "Fakturafalter nicht unterscheiden, ob die Steuer fehlt oder nicht gelesen wurde – bitte "
                          "den Rahmen für die Umsatzsteuer prüfen", "BT-110")
        return a
    if not _cent_genau(r, gesamt, woher, "BT-110"):
        return a
    wahl = _steuer_aus_summe(r, gesamt, woher, a, b_)
    for g, wert in c.items():  # teilweise gelieferte USt je Zeile muss zur gewählten Aufteilung passen
        if wert != wahl[g]:
            st = gruppen[g][0]
            r.hinweis("pruefen", f"USt {_satz_text(st)}: Summe der USt je Zeile {wert} ≠ {wahl[g]} aus der "
                      f"Umsatzsteuer laut Quelle ({woher})", "BT-117")
    return wahl


def _darf_berechnen(r: Rechnung) -> bool:
    """Ab rc4 (Summenregel, Q2/Q3): Die App berechnet die Umsatzsteuer nur bei CSV/Excel und nur, wenn die Datei
    vollständig gelesen wurde (keine übersprungene Zeile mit Zahlen, keine unsichere Zuordnung)."""
    return bool(r.steuer_berechnen and not r.einlesung_luecken)


def _de2(d: Decimal) -> str:
    return f"{d:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _steuer_berechnet(r: Rechnung, gruppen, a: dict, c: dict, teil: dict) -> dict:
    """Nichts geliefert: USt je Steuersatz nach EN 16931 (Weg A). Vollständig gelieferte Zeilen-USt einer Gruppe gilt
    für diese Gruppe (und wird exakt geprüft), bei teilweise gelieferten Zeilen darf die Summe den Wert nach Weg A
    nicht übersteigen."""
    erg = {g: c.get(g, a[g]) for g in gruppen}
    for g, wert in c.items():
        if wert != a[g]:
            r.hinweis("pruefen", f"USt {_satz_text(gruppen[g][0])}: Summe der USt je Zeile {wert} ≠ {a[g]} nach "
                      "EN 16931 (je Steuersatz gerechnet)", "BT-117")
    for g, wert in teil.items():
        if wert > a[g]:
            r.hinweis("pruefen", f"USt {_satz_text(gruppen[g][0])}: die gelieferten Zeilen-USt ergeben {wert} und sind "
                      f"damit größer als die ganze Steuer nach EN 16931 ({a[g]})", "BT-117")
    teile = "; ".join(f"{_satz_text(st)} von {_de2(runden(b))} = {_de2(erg[g])}"
                      for g, (st, b, _z) in gruppen.items() if st.satz != 0)
    r.rechenweg = "A"
    r.steuer_berechnet = True
    r.hinweis("warnung", f"Umsatzsteuer von Fakturafalter berechnet (keine Steuer in der Quelle): {teile} "
              "(EN 16931, je Steuersatz)", "BT-110")
    return erg


def _steuer_aus_summe(r: Rechnung, gesamt: Decimal, woher: str, a: dict, b_: dict) -> dict:
    """Eine Steuersumme der Quelle: der Weg (A oder B), dessen Summe exakt trifft, liefert die Aufteilung."""
    sa, sb = sum(a.values(), Decimal("0")), sum(b_.values(), Decimal("0"))
    if gesamt == sa and gesamt == sb:
        if a != b_:
            r.hinweis("pruefen", f"Umsatzsteuer {gesamt} ist mehrdeutig: je Satz gerechnet und je Zeile gerundet "
                      "ergeben dieselbe Summe, teilen sie aber verschieden auf die Steuersätze auf", "BG-23")
        r.rechenweg = "A"
        r.hinweis("info", f"Umsatzsteuer {gesamt} laut Quelle ({woher}) stimmt exakt", "BT-110")
        return a
    if gesamt == sa:
        r.rechenweg = "A"
        r.hinweis("info", f"Umsatzsteuer {gesamt} laut Quelle ({woher}): je Steuersatz gerechnet (EN 16931)", "BT-110")
        return a
    if gesamt == sb:
        r.rechenweg = "B"
        r.hinweis("info", f"Umsatzsteuer {gesamt} laut Quelle ({woher}): je Zeile gerundet, wie in der Quelle",
                  "BT-110")
        return b_
    r.hinweis("pruefen", f"Umsatzsteuer laut Quelle {gesamt} ({woher}) ≠ je Steuersatz gerechnet {sa} und ≠ je "
              f"Zeile gerundet {sb}", "BT-110")
    return a


def _steuer_gesamt_quelle(r: Rechnung, s: Summen) -> tuple[Decimal | None, str]:
    """Gesamte Umsatzsteuer laut Quelle: Summe USt (BT-110), sonst Brutto − Netto (BT-112 bzw. Zahlbetrag BT-115
    + Anzahlung − Rundung). -> (Wert oder None, woher)."""
    k = r.kontrolle
    if k.get("BT-110") is not None:
        return Decimal(str(k["BT-110"])), "Summe USt"
    netto = Decimal(str(k["BT-109"])) if k.get("BT-109") is not None else s.netto
    if k.get("BT-112") is not None:
        return Decimal(str(k["BT-112"])) - netto, "Brutto − Netto"
    if k.get("BT-115") is not None:
        brutto = Decimal(str(k["BT-115"])) + runden(r.vorausbezahlt or Decimal("0")) - runden(r.rundung or Decimal("0"))
        return brutto - netto, "Zahlbetrag − Netto"
    return None, ""


def berechnen(r: Rechnung) -> Summen:
    """Summen und Steuer bilden und gegen die Quelle prüfen. Ab rc3: gelieferte Beträge werden übernommen und
    exakt verglichen (keine Toleranz); gerechnet wird nur, was die Quelle nicht liefert."""
    r.rechenweg = ""
    gruppen: "OrderedDict[tuple, list]" = OrderedDict()  # Gruppe -> [Steuer, Basis, [(Netto, USt laut Quelle)]]
    for p in r.positionen:
        _preis_ergaenzen(r, p)
        _preis_stellen_pruefen(r, p)
        for za in p.zu_abschlaege:
            _cent_genau(r, za.betrag, "Zu-/Abschlag", f"Pos {p.nr} BT-136")
        # fehlende Menge/Preis (None) zählen hier als 0 – die Pflichtprüfung hält die Rechnung ohnehin an
        grund = positionsbetrag(p.menge, p.einzelpreis, p.preiseinheit)      # BT-129 x BT-146 / BT-149
        gebildet = grund + sum((_za_rechnen(za, grund) for za in p.zu_abschlaege), Decimal("0"))
        p.netto = gebildet                                                     # BT-131
        if p.kontrolle_gesamt is not None:
            quelle = Decimal(str(p.kontrolle_gesamt))
            if _cent_genau(r, quelle, "Positionsbetrag", f"Pos {p.nr} BT-131"):
                p.netto = quelle                                               # die Quelle führt
                if quelle != gebildet:
                    pe = f" ÷ Preiseinheit {p.preiseinheit:g}" if p.preiseinheit not in (None, 1) else ""
                    za = " ± Zu-/Abschläge" if p.zu_abschlaege else ""
                    log.info("Pos %s: Menge %s × Preis %s ÷ Preiseinheit %s ± Zu-/Abschläge = berechnet %s, Quelle %s",
                             p.nr, p.menge, p.einzelpreis, p.preiseinheit, gebildet, quelle)
                    r.hinweis("pruefen", f"Positionsbetrag laut Quelle {quelle} ≠ Menge {p.menge} × Preis "
                              f"{p.einzelpreis}{pe}{za} = {gebildet}", f"Pos {p.nr} BT-131")
        if p.ust_quelle is not None:
            p.ust_quelle = Decimal(str(p.ust_quelle))
        g = gruppen.setdefault(gruppe(p.steuer), [p.steuer, Decimal("0"), []])
        _text_abgleichen(r, g[0], p.steuer)
        g[1] += p.netto
        g[2].append((p.netto, p.ust_quelle))
    s = Summen()
    s.positionen_netto = sum((p.netto for p in r.positionen), Decimal("0"))   # BT-106
    _beleg_steuer_zuordnen(r, gruppen)
    for za in r.zu_abschlaege:                                                 # BG-20/BG-21
        _cent_genau(r, za.betrag, "Zu-/Abschlag", "BT-92" if not za.zuschlag else "BT-99")
        g = gruppen.setdefault(gruppe(za.steuer), [za.steuer, Decimal("0"), []])
        wert = _za_rechnen(za, g[1])
        g[1] += wert
        u = za.ust_quelle
        g[2].append((wert, None if u is None else Decimal(str(u)) * za.vorzeichen))
        if za.zuschlag:
            s.zuschlaege += za.ist_betrag                                      # BT-108
        else:
            s.abschlaege += za.ist_betrag                                      # BT-107
    s.netto = s.positionen_netto - s.abschlaege + s.zuschlaege                 # BT-109
    for feld, wert in r.kontrolle.items():
        _cent_genau(r, wert, "Kontrollwert", feld)
    steuer = _steuer_ermitteln(r, s, gruppen)
    for g, (st, basis, _z) in gruppen.items():
        s.steuerzeilen.append(SteuerZeile(st, runden(basis), steuer[g]))      # BT-116/BT-117 je Kategorie/Satz
    s.ust = sum((z.betrag for z in s.steuerzeilen), Decimal("0"))             # BT-110
    _steuerwaehrung(r, s)                                                      # BT-6 / BT-111
    s.brutto = s.netto + s.ust                                                 # BT-112
    _cent_genau(r, r.vorausbezahlt, "Anzahlung", "BT-113")
    _cent_genau(r, r.rundung, "Rundungsbetrag", "BT-114")
    s.vorausbezahlt = runden(r.vorausbezahlt or Decimal("0"))                  # BT-113
    s.rundung = runden(r.rundung or Decimal("0"))                              # BT-114
    s.zahlbar = s.brutto - s.vorausbezahlt + s.rundung                         # BT-115
    r.summen = s

    for feld, soll in (("BT-106", s.positionen_netto), ("BT-107", s.abschlaege), ("BT-108", s.zuschlaege),
                       ("BT-109", s.netto), ("BT-110", s.ust), ("BT-112", s.brutto), ("BT-115", s.zahlbar)):
        if r.kontrolle.get(feld) is not None:
            ist = Decimal(str(r.kontrolle[feld]))
            if ist != soll:
                zusatz = ""
                if feld == "BT-115":  # ab rc4 (Q9): die Anzahlung wird nie aus der Differenz abgeleitet
                    zusatz = (" – Zahlbetrag = Brutto − Anzahlung (BT-113) + Rundung (BT-114); "
                              + ("eine Anzahlung steht nicht in der Quelle (0,00 angenommen)"
                                 if r.vorausbezahlt is None else f"Anzahlung laut Quelle {r.vorausbezahlt}")
                              + ". Fakturafalter leitet sie nicht aus der Differenz ab")
                r.hinweis("pruefen", f"Kontrollwert der Quelle {ist} ≠ {soll} (aus den übernommenen Werten){zusatz}",
                          feld)
            else:
                r.hinweis("info", f"Kontrollwert {ist} stimmt", feld)
    for z in s.steuerzeilen:
        if z.steuer.kategorie in ("E", "AE", "K", "G", "O") and not (z.steuer.befreiungsgrund or z.steuer.befreiungscode):
            r.hinweis("pruefen", f"Steuerkategorie {z.steuer.kategorie} braucht Befreiungsgrund (BT-120/121)", "BG-23")
    if len(r.bezuege) > 1:
        r.hinweis("warnung", f"{len(r.bezuege)} Bezüge auf frühere Rechnungen – CII (EN 16931) nimmt nur einen auf, "
                  f"übernommen: {r.bezuege[0].nummer}", "BG-3")
    if s.brutto < 0 and r.art == "380":
        r.hinweis("pruefen", "negativer Rechnungsbetrag – Gutschrift/Korrektur (381/384)?", "BT-3")
    sicht.gutschrift_zahlung_setzen(r)
    return s
