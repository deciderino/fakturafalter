# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Text-/Leerzeilen und leere Mengen/Preise im Aufbau „eine Zeile je Position“.

Ab 0.9.9 gilt 0 / 0,00 auch im Blockmodus als leer; unzugeordnete Spalten zählen
dort nicht mehr für die Kopfzeilen-Schwelle.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from . import csv_bloecke as cb


def wert_ist_leer(val) -> bool:
    """Leer, nur Leerzeichen, 0, 0,00, 0.0 – keine Positionsware."""
    s = str(val or "").strip()
    if s == "":
        return True
    t = s.replace("\u00a0", "").replace(" ", "").replace("%", "")
    try:
        return Decimal(t.replace(",", ".")) == 0
    except (InvalidOperation, ValueError, ArithmeticError):
        return False


BETRAGSFELDER = ("gesamtpreis_position", "ust_position")


def betrag_belegt(row: dict, felder_pos: dict) -> bool:
    """Positionsbetrag oder USt je Zeile ist zugeordnet und ≠ 0 (rc4)."""
    return any(not wert_ist_leer(_zahl_zelle(row, felder_pos, n)) for n in BETRAGSFELDER)


def position_hat_zahlen(row: dict, felder_pos: dict) -> bool:
    """Menge, Einzelpreis, Positionsbetrag oder USt je Zeile ist zugeordnet und belegt (rc4, Summenregel): eine solche
    Zeile darf nicht still übersprungen werden, sonst fehlt vielleicht eine Position."""
    return any(not wert_ist_leer(_zahl_zelle(row, felder_pos, n)) for n in ("BT-129", "BT-146", *BETRAGSFELDER))


def _einheit_zugeordnet(row: dict, felder_pos: dict) -> bool:
    d = felder_pos.get("BT-130") or {}
    return isinstance(d, dict) and bool(d.get("spalte")) and d.get("spalte") in row


def summenzeile_art(row: dict, felder_pos: dict) -> tuple[str, dict]:
    """Eine Zeile, die ``werte.ist_summenzeile`` als Summen-/Seitenzeile ansieht, mit dem Blick auf ihre
    Positionsfelder (rc4, Befund 1):

    * ``("position", {})`` – Menge und Einzelpreis belegt (≠ 0), Einheit belegt oder nicht zugeordnet: trotz Summenwort
      eine Position („Übertrag 2 Stück 0,01“); nie überspringen.
    * ``("unsicher", {})`` – Menge und Einzelpreis belegt, aber die zugeordnete Einheit ist leer: sieht wie eine
      Excel-Summenzeile aus; als Position lesen und nach „Zu prüfen“.
    * ``("summe", {feld: text})`` – Zahlen nur in anderen Positionsfeldern (Menge, Betrag, USt …): echte Summenzeile,
      aber ihre Zahlen werden gegen die laufende Summe der Positionen geprüft.
    * ``("leer", {})`` – keine Zahlen in zugeordneten Positionsfeldern: Seiten-/Summenzeile ohne Betrag (Info)."""
    menge = _zahl_zelle(row, felder_pos, "BT-129")
    preis = _zahl_zelle(row, felder_pos, "BT-146")
    if not wert_ist_leer(menge) and not wert_ist_leer(preis):
        if not _einheit_zugeordnet(row, felder_pos) or _zahl_zelle(row, felder_pos, "BT-130"):
            return "position", {}
        return "unsicher", {}
    zahlen = {
        n: _zahl_zelle(row, felder_pos, n)
        for n in ("BT-129", "BT-146", "gesamtpreis_position", "ust_position")
        if not wert_ist_leer(_zahl_zelle(row, felder_pos, n))
    }
    return ("summe", zahlen) if zahlen else ("leer", {})


def laufende_summen(positionen: list[dict]) -> dict[str, "Decimal"]:
    """Spaltensummen der bisher gelesenen Positionen (Rohsätze mit typisierten Werten) für den Vergleich mit einer
    Summenzeile: Menge, Positionsbetrag (gelesen), Nettosumme aus Menge × Preis, USt je Zeile."""
    from decimal import ROUND_HALF_UP

    def dec(roh, feld):
        w = (roh.get(feld) or (None,))[0]
        if w in (None, ""):
            return None
        try:
            return w if isinstance(w, Decimal) else Decimal(str(w).replace(",", "."))
        except (InvalidOperation, ValueError):
            return None

    out: dict[str, Decimal] = {}
    for feld, schl in (("BT-129", "BT-129"), ("gesamtpreis_position", "gesamtpreis_position"), ("ust_position", "ust_position")):
        werte = [dec(p, feld) for p in positionen]
        werte = [w for w in werte if w is not None]
        if werte:
            out[schl] = sum(werte, Decimal(0))
    netto = []
    for p in positionen:
        m, pr = dec(p, "BT-129"), dec(p, "BT-146")
        if m is None or pr is None:
            continue
        pe = dec(p, "BT-149") or Decimal(1)
        netto.append((m * pr / pe).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    if netto:
        out["netto"] = sum(netto, Decimal(0))
    return out


def summenzeile_bestaetigt(zahlen: dict[str, Decimal], laufend: dict[str, Decimal]) -> tuple[bool, list[str]]:
    """Jede Zahl der Summenzeile muss der laufenden Spaltensumme entsprechen (Betrag auch der Nettosumme aus
    Menge × Preis). -> (ok, Abweichungen als Text)."""
    abw = []
    for feld, w in zahlen.items():
        moegl = []
        if feld in laufend:
            moegl.append(laufend[feld])
        if feld == "gesamtpreis_position" and "netto" in laufend:
            moegl.append(laufend["netto"])
        if not moegl or w not in moegl:
            abw.append((feld, w, moegl))
    return not abw, abw


def zugeordnete_spalten(felder_kopf: dict, felder_pos: dict, tz: dict | None = None) -> set[str]:
    """Nur Spalten, die im Profil zugeordnet sind – „nicht verwenden“ zählt nicht."""
    aus: set[str] = set()
    for defs in (felder_kopf or {}, felder_pos or {}):
        for d in defs.values():
            if isinstance(d, dict) and isinstance(d.get("spalte"), str) and d["spalte"]:
                aus.add(d["spalte"])
    tz = tz or {}
    if isinstance(tz.get("text_spalte"), str) and tz["text_spalte"]:
        aus.add(tz["text_spalte"])
    return aus


def _zahl_zelle(row: dict, felder: dict, name: str) -> str:
    return (cb._feld_wert(row, felder, name) or "").strip()


def erkennen(
    row: dict,
    felder_pos: dict,
    felder_kopf: dict | None,
    tz: dict,
) -> tuple[str, str] | None:
    """None = normale Positionszeile.

    Sonst ('text', Inhalt), ('leer', ''), ('skip', ''),
    oder ('preis_ohne_menge', Inhalt) wenn der Aufrufer die Option selbst auswertet.
    """
    menge = _zahl_zelle(row, felder_pos, "BT-129")
    preis = _zahl_zelle(row, felder_pos, "BT-146")
    menge_leer, preis_leer = wert_ist_leer(menge), wert_ist_leer(preis)
    text = cb._text_aus_zeile(row, felder_pos, tz)
    modus = str(tz.get("leerzeile_modus") or "beides")
    platz = tz.get("platzhalter")
    platz = "#LEER" if platz is None else str(platz)

    if not menge_leer and not preis_leer:
        return None
    if not menge_leer and preis_leer:
        return None  # Menge ohne Preis = Position
    if menge_leer and not preis_leer:
        return ("preis_ohne_menge", text)

    # Menge und Preis leer/0 – aber ein belegter Positionsbetrag oder USt-Betrag je Zeile ist nie „nur Text“: Die Zeile
    # bleibt Position (Menge/Preis fehlen dann -> Zu prüfen), der Betrag geht nicht still verloren (rc4, Befund 1)
    if betrag_belegt(row, felder_pos):
        return None
    if text and platz and text == platz and modus in ("platzhalter", "beides"):
        return ("leer", "")
    if text:
        return ("text", text)
    if modus in ("kopffeldzeile", "beides") and _kopffeldzeile(
        row, felder_pos, felder_kopf or {}, tz
    ):
        return ("leer", "")
    return ("skip", "")


def _kopffeldzeile(row: dict, felder_pos: dict, felder_kopf: dict, tz: dict) -> bool:
    """Gewollte Leerzeile: zugeordnete Leer-Felder leer, mindestens ein anderes zugeordnetes Feld belegt."""
    leer_felder = tz.get("leer") or list(cb._LEER_STANDARD)
    spalten_leer: set[str] = set()
    for name in leer_felder:
        if name == "text":
            if cb._text_aus_zeile(row, felder_pos, tz):
                return False
            sp = tz.get("text_spalte") or (felder_pos.get("BT-153") or {}).get("spalte")
            if sp:
                spalten_leer.add(sp)
            continue
        d = felder_pos.get(name) or felder_kopf.get(name) or {}
        sp = d.get("spalte") if isinstance(d, dict) else None
        if sp:
            spalten_leer.add(sp)
            if not wert_ist_leer(row.get(sp)):
                return False
    erlaubt = zugeordnete_spalten(felder_kopf, felder_pos, tz)
    for sp, val in row.items():
        if sp not in erlaubt or sp in spalten_leer:
            continue
        if str(val or "").strip():
            return True
    return False


def kommentar_an(pos: dict, text: str, leerzeile: bool, tz: dict, zeile: int, pfad) -> None:
    """Kommentar-/Leerzeile unter der Position: Sichtseite ohne Vorsatz, XML über kommentar_unten → BT-154.

    Ab rc6 gilt das gewählte Textziel auch hier: „Bezeichnung (BT-153)“ hängt den Text an die Bezeichnung an
    (wie im Block-Modus); bis rc5 landete er trotzdem in der Beschreibung."""
    if str(tz.get("ziel") or "BT-154") == "BT-153":
        cb.text_an_roh(pos, text, leerzeile, tz, zeile, pfad)
        return
    lst = pos.setdefault("_kommentar_unten", [])
    if not isinstance(lst, list):
        lst = list(lst)
        pos["_kommentar_unten"] = lst
    lst.append("" if leerzeile else text)
