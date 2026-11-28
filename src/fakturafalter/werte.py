# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Zahlen, Daten, Kodierungen lesen."""

from __future__ import annotations

import csv
import io
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation


class WertFehler(ValueError):
    pass


# Steuerzeichen (Code 0–31, z. B. ein Zeilenumbruch 0x0A im Textstring einer PDF), denen die Schrift kein
# Unicode-Zeichen zuordnet, gibt pdfminer als Platzhalter „(cid:10)“ aus – angeklebt an das Wort davor.
# Unsichtbar im Druck, gehören nie zum Wert. Groß/klein egal: im Assistenten wurde IBAN/USt-IdNr. großgeschrieben.
_CID_STEUER = re.compile(r"\(cid:(?:[0-9]|[12][0-9]|3[01])\)", re.IGNORECASE)


def ohne_steuerzeichen(text: str) -> str:
    return _CID_STEUER.sub("", text)


_STEUER = re.compile(r"[\x00-\x1f\x7f]+")
_STEUER_MEHRZEILIG = re.compile(r"[\x00-\x09\x0b-\x1f\x7f]+")  # Zeilenumbruch bleibt


def bereinigt(text: str, mehrzeilig: bool = False) -> str:
    """Gespeicherter Wert ohne „(cid:10)“-Platzhalter und ohne echte Steuerzeichen (-> Leerzeichen).

    ``mehrzeilig``: Zeilenumbrüche bleiben (z. B. Zahlungsbedingung)."""
    t = (_STEUER_MEHRZEILIG if mehrzeilig else _STEUER).sub(" ", ohne_steuerzeichen(text))
    return re.sub(r" {2,}", " ", t).strip() if t != text else text


def bloecke_bereinigen(d: dict, schluessel=("verkaeufer", "zahlung", "absender")) -> list[str]:
    """Strings in den genannten Blöcken von ``d`` bereinigen (verschachtelt); -> geänderte Pfade."""
    geaendert: list[str] = []

    def rein(x, pfad):
        if isinstance(x, str):
            neu = bereinigt(x, mehrzeilig="bedingung" in pfad or "text" in pfad)
            if neu != x:
                geaendert.append(pfad)
            return neu
        if isinstance(x, dict):
            for k2 in list(x):
                x[k2] = rein(x[k2], f"{pfad}.{k2}")
            return x
        if isinstance(x, list):
            return [rein(v, f"{pfad}[{i}]") for i, v in enumerate(x)]
        return x

    for s in schluessel:
        if isinstance(d.get(s), dict):
            rein(d[s], s)
    return geaendert


# ab rc3 (A9): Währungszeichen am Betrag, Klammer-Minus „(1,50)“, Minuszeichen „−“, schmale Leerzeichen
_WAEHRUNG = {"€": "EUR", "$": "USD", "£": "GBP", "EUR": "EUR", "USD": "USD", "CHF": "CHF", "GBP": "GBP"}
_WAEHRUNG_RE = "|".join(re.escape(k) for k in _WAEHRUNG)
_VORN = re.compile(rf"({_WAEHRUNG_RE})(.+)", re.IGNORECASE)
_HINTEN = re.compile(rf"(.+?)({_WAEHRUNG_RE})", re.IGNORECASE)


def betrag_zerlegen(text: str) -> tuple[str, str | None]:
    """„1.234,50 €“ -> („1.234,50“, „EUR“); „(1,50)“ -> („-1,50“, None); „−1,50“ -> („-1,50“, None).
    Nur eindeutige Fälle: ein Währungszeichen vorn oder hinten, Klammer um den ganzen Betrag ohne
    weiteres Vorzeichen. Alles andere bleibt, wie es ist (und ist dann keine Zahl)."""
    t = (text or "").strip()
    for z in ("\u00a0", "\u202f", "\u2009", " "):
        t = t.replace(z, "")
    t = t.replace("\u2212", "-")
    waehrung = None
    for muster, kern, code in ((_VORN, 2, 1), (_HINTEN, 1, 2)):
        m = muster.fullmatch(t)
        if m:
            waehrung, t = _WAEHRUNG[m.group(code).upper() if m.group(code).isalpha() else m.group(code)], m.group(kern)
            break
    m = re.fullmatch(r"\(([^()+-]+)\)", t)
    if m:
        t = "-" + m.group(1)
        if waehrung is None:  # „(1,50 €)“
            for muster, kern, code in ((_VORN, 2, 1), (_HINTEN, 1, 2)):
                m2 = muster.fullmatch(t[1:])
                if m2:
                    waehrung = _WAEHRUNG[m2.group(code).upper() if m2.group(code).isalpha() else m2.group(code)]
                    t = "-" + m2.group(kern)
                    break
    return t, waehrung


def zahl(text: str, dezimal: str = ",", tausender: str = ".", implizit: int = 0) -> Decimal:
    t, _w = betrag_zerlegen(text)
    if not t:
        raise WertFehler("leere Zahl")
    neg = False
    if t.endswith("-"):
        neg, t = True, t[:-1]
    if tausender:
        t = t.replace(tausender, "")
    if dezimal and dezimal != ".":
        t = t.replace(dezimal, ".")
    if not re.fullmatch(r"[+-]?\d+(\.\d+)?", t):
        raise WertFehler(f"keine Zahl: {text!r}")
    try:
        d = Decimal(t)
    except InvalidOperation as e:  # pragma: no cover
        raise WertFehler(f"keine Zahl: {text!r}") from e
    if implizit:
        d = d.scaleb(-implizit)
    return -d if neg else d


# ab rc3 (A8): Datum mit Uhrzeit („02.10.2026 14:30“, „2026-10-02T14:30:00Z“, Excel „… 00:00:00“)
_MIT_UHRZEIT = re.compile(
    r"(\d[\d./-]{4,9}\d)(?:T|\s+)(?:[01]?\d|2[0-3]):[0-5]\d(?::[0-5]\d(?:[.,]\d+)?)?(?:\s*Uhr)?\s*(?:Z|[+-]\d{2}:?\d{2})?",
    re.IGNORECASE,
)


def ohne_uhrzeit(text: str) -> str:
    """Uhrzeit und Zeitzone hinter einem Datum abschneiden; das Datum bleibt, wie es in der Quelle steht
    (keine Umrechnung der Zeitzone). Anderes bleibt unverändert."""
    t = (text or "").strip()
    m = _MIT_UHRZEIT.fullmatch(t)
    return m.group(1) if m else t


def datum(text: str, fmt: str = "%d.%m.%Y") -> date:
    t = (text or "").strip()
    try:
        return datetime.strptime(t, fmt).date()
    except ValueError as e:
        try:
            return datetime.strptime(ohne_uhrzeit(t), fmt).date()
        except ValueError:
            raise WertFehler(f"kein Datum ({fmt}): {text!r}") from e


def dekodieren(raw: bytes, kodierung: str = "auto") -> tuple[str, str]:
    """Bytes -> Text. ``auto``: BOM/UTF-8 strikt, sonst Windows-1252.

    Ist im Profil Windows-1252 oder Latin-1 fest eingetragen, die Datei aber gültiges
    UTF-8 mit Nicht-ASCII, wird UTF-8 verwendet (sonst zerfällt z. B. „Währung“).
    """
    gewollt = (kodierung or "auto").lower().replace("_", "-")
    # ab rc3 (A7): Ein UTF-8-BOM gehört nie zum Text – sonst heißt die erste Spalte „\ufeffRechnungsnummer“
    if raw.startswith(b"\xef\xbb\xbf") and gewollt in ("utf-8", "utf8", "utf-8-sig", "cp1252", "windows-1252",
                                                       "latin-1", "latin1", "iso-8859-1"):
        return raw[3:].decode("utf-8"), "utf-8-sig"
    if gewollt not in ("", "auto"):
        latin = gewollt in {"cp1252", "windows-1252", "latin-1", "latin1", "iso-8859-1"}
        if latin:
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                return raw.decode(kodierung), kodierung
            if any(ord(c) > 127 for c in text):
                return text, "utf-8"
            return text, kodierung
        return raw.decode(kodierung), kodierung
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8"), "utf-8-sig"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("cp1252"), "cp1252"


def _trennzeichen_erste_zeile(erste: str) -> str:
    try:
        return csv.Sniffer().sniff(erste, delimiters=";,\t|").delimiter
    except csv.Error:
        return max(";,\t|", key=erste.count)


def trennzeichen_erkennen(text: str) -> str:
    """Trennzeichen der Datei. Ab rc3 (A10) zählen die ersten 20 Zeilen: Gewinner ist das Zeichen, mit dem die
    meisten Zeilen gleich viele Spalten (mindestens zwei) haben – „Kunde, Name“ im Kopf einer Semikolon-Datei
    macht sie nicht mehr zur Komma-Datei. Bei Gleichstand zählt die größere Spaltenzahl, dann die erste Zeile."""
    zeilen = [z for z in (text or "").splitlines() if z.strip()][:20]
    erste_wahl = _trennzeichen_erste_zeile(zeilen[0] if zeilen else "")
    if len(zeilen) < 2:
        return erste_wahl
    wertung: dict[str, tuple[float, int]] = {}
    for t in ";,\t|":
        try:
            anzahl = [len(r) for r in csv.reader(zeilen, delimiter=t)]
        except csv.Error:
            continue
        haeufig, wie_oft = max(((n, anzahl.count(n)) for n in set(anzahl)), key=lambda x: (x[1], x[0]))
        if haeufig >= 2:
            wertung[t] = (wie_oft / len(anzahl), haeufig)
    if not wertung:
        return erste_wahl
    beste = max(wertung, key=lambda t: wertung[t])
    if erste_wahl in wertung and wertung[erste_wahl] >= wertung[beste]:
        return erste_wahl
    return beste


def eindeutige_namen(namen: list[str]) -> list[str]:
    """Spaltennamen eindeutig machen (ab rc3, A2): „Preis“, „Preis“ -> „Preis“, „Preis (2)“. Leere Namen bleiben
    leer. Reader und Assistent nutzen dieselbe Funktion, damit beide dieselbe Spalte meinen."""
    namen = [str(n or "").strip() for n in namen]
    belegt = set(namen)
    zaehler: dict[str, int] = {}
    aus: list[str] = []
    for n in namen:
        if not n:
            aus.append(n)
            continue
        zaehler[n] = zaehler.get(n, 0) + 1
        if zaehler[n] == 1:
            aus.append(n)
            continue
        k = zaehler[n]
        while f"{n} ({k})" in belegt:
            k += 1
        neu = f"{n} ({k})"
        belegt.add(neu)
        aus.append(neu)
    return aus


def doppelte_namen(namen: list[str]) -> list[str]:
    """Spaltennamen, die mehr als einmal vorkommen (ohne leere)."""
    from collections import Counter

    zahl_je = Counter(str(n or "").strip() for n in namen)
    return [n for n, k in zahl_je.items() if n and k > 1]


def csv_lesen(text: str, trenn: str, quote: str = '"') -> list[list[str]]:
    return list(csv.reader(io.StringIO(text), delimiter=trenn, quotechar=quote or '"'))
