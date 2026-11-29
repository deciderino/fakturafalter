# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Zahlen, Daten, Kodierungen lesen."""

from __future__ import annotations

import csv
import io
import re
import unicodedata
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
    """Bytes -> Text (siehe ``_dekodieren``). Ab rc3 (A11): Zeilenenden nur mit CR (alter Mac) werden zu LF,
    sonst bricht das Lesen mit „new-line character seen in unquoted field“ ab."""
    text, kod = _dekodieren(raw, kodierung)
    if "\r" in text and "\n" not in text:
        text = text.replace("\r", "\n")
    return text, kod


def _utf16_ohne_bom(raw: bytes) -> str | None:
    """UTF-16 ohne BOM erkennen: jedes zweite Byte NUL (Text mit lateinischer Schrift)."""
    probe = raw[:4000]
    if len(probe) < 8 or probe.count(0) < len(probe) // 3:
        return None
    gerade, ungerade = probe[0::2].count(0), probe[1::2].count(0)
    if ungerade > 0.8 * len(probe[1::2]) and gerade < 0.2 * len(probe[0::2]):
        return "utf-16-le"
    if gerade > 0.8 * len(probe[0::2]) and ungerade < 0.2 * len(probe[1::2]):
        return "utf-16-be"
    return None


# ab rc4 (Befund 2): Windows-1252 oder DOS (cp850)? Früher genügte ein einziges „á“ (0xE1 = ß in DOS) für cp850 –
# „Novák“ wurde „Novßk“. Jetzt wird beides gelesen und verglichen: Welche Lesart erzeugt Zeichen, die in einem Wort nichts
# zu suchen haben (Rahmenlinien, Anführungszeichen mitten im Wort, nicht darstellbare Bytes)? Bei Gleichstand gilt
# Windows-1252 – nur „ß nach Vokal“ (Straße, weiß, Fuß) reicht als DOS-Beleg – und der Assistent warnt.
_AUSNAHMEN = frozenset("\u2019\u2018\u00b7\u00b0\u20ac\u2122\u2013\u2014\u2026\u2022\u00a0\u00ad\u00b1\u00b5\u00b6"
                       "\u00bc\u00bd\u00be\u00aa\u00ba\u00bb\u00ab\u00a1\u00bf\u00a7\u00a2\u00a3\u00a5\u00a4\u00a8"
                       "\u00b4\u00b8\u00b2\u00b3\u00b9\u00ac\u00af\u00a9\u00ae\u00a6\u2020\u2021\u2030\u02c6\u02dc")
_WIN_UMLAUTE = frozenset(b"\xe4\xf6\xfc\xc4\xd6\xdc\xdf")  # in cp850 õ ÷ ³ ─ ╓ ▄ ▀ – kein Text
_VOKALE = frozenset(b"aeiouAEIOU\x81\x84\x94")  # a e i o u ü ä ö (cp850)


def _unplausibel(text: str) -> int:
    """Zeichen, die in dieser Lesart nach Fehlgriff aussehen."""
    n = 0
    for i, c in enumerate(text):
        if ord(c) < 128 or c in "\u2019\u2018\u00b7":  # Apostroph (l’homme), Mittelpunkt (col·lecte) stehen im Wort
            continue
        davor = text[i - 1] if i else " "
        danach = text[i + 1] if i + 1 < len(text) else " "
        im_wort = davor.isascii() and davor.isalpha() and danach.isascii() and danach.isalpha()
        if c in _AUSNAHMEN and not im_wort:
            continue
        kat = unicodedata.category(c)
        if kat.startswith("L") and c != "\ufffd":
            continue
        if kat in ("So", "Cc", "Cs", "Co", "Cn") or c == "\ufffd" or "\u2500" <= c <= "\u259f":
            n += 1
            continue
        if im_wort:
            n += 1  # „ ” ‚ ° mitten im Wort: in DOS ä ö é ø
    return n


def _ss_nach_vokal(raw: bytes) -> bool:
    return any(b == 0xE1 and i and raw[i - 1] in _VOKALE for i, b in enumerate(raw))


def _kodierung_wahl(raw: bytes) -> tuple[str, bool]:
    """(„cp850“ | „cp1252“, unsicher) für Bytes, die kein UTF-8 sind."""
    win = _unplausibel(raw.decode("cp1252", errors="replace"))
    dos = _unplausibel(raw.decode("cp850", errors="replace"))
    if dos < win:
        return "cp850", False
    if win < dos or any(b in _WIN_UMLAUTE for b in raw):
        return "cp1252", False
    if _ss_nach_vokal(raw):
        return "cp850", False
    return "cp1252", any(b > 127 for b in raw)


def kodierung_unsicher(raw: bytes, kodierung: str = "auto") -> bool:
    """True, wenn die Zeichensatz-Erkennung nur geraten hat (z. B. „Novák“: Windows-1252 oder DOS?). Der Assistent
    zeigt dann einen Hinweis; bei fest gewählter Kodierung, UTF-8, BOM oder UTF-16 gibt es nichts zu raten."""
    if (kodierung or "auto").lower() not in ("", "auto"):
        return False
    if raw.startswith((b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff")) or _utf16_ohne_bom(raw):
        return False
    try:
        raw.decode("utf-8")
        return False
    except UnicodeDecodeError:
        pass
    return _kodierung_wahl(raw)[1]


def _dekodieren(raw: bytes, kodierung: str = "auto") -> tuple[str, str]:
    """Bytes -> Text. ``auto``: BOM/UTF-8 strikt, sonst Windows-1252.

    Ist im Profil Windows-1252 oder Latin-1 fest eingetragen, die Datei aber gültiges
    UTF-8 mit Nicht-ASCII, wird UTF-8 verwendet (sonst zerfällt z. B. „Währung“).
    """
    gewollt = (kodierung or "auto").lower().replace("_", "-")
    # ab rc3 (A11): UTF-16 mit BOM (Excel „Unicode-Text“) ist eindeutig – sonst stünde vor jedem Zeichen ein NUL
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")) and gewollt in ("", "auto", "utf-16", "utf16", "utf-8",
                                                                   "utf8", "utf-8-sig", "cp1252", "windows-1252"):
        return raw.decode("utf-16"), "utf-16"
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
    utf16 = _utf16_ohne_bom(raw)  # vor UTF-8: NUL-Bytes sind auch gültiges UTF-8
    if utf16:
        try:
            return raw.decode(utf16), utf16
        except UnicodeDecodeError:
            pass
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        pass
    kod, _unsicher = _kodierung_wahl(raw)
    try:
        return raw.decode(kod), kod
    except UnicodeDecodeError:  # Bytes, die es in Windows-1252 nicht gibt (z. B. 0x81 = „ü“ in DOS)
        return raw.decode("cp850"), "cp850"


def _trennzeichen_erste_zeile(erste: str) -> str:
    try:
        return csv.Sniffer().sniff(erste, delimiters=";,\t|").delimiter
    except csv.Error:
        return max(";,\t|", key=erste.count)


def trennzeichen_erkennen(text: str) -> str:
    """Trennzeichen der Datei. Ab rc3 (A10) zählen die ersten 20 Zeilen: Gewinner ist das Zeichen, mit dem die
    meisten Zeilen gleich viele Spalten (mindestens zwei) haben – „Kunde, Name“ im Kopf einer Semikolon-Datei
    macht sie nicht mehr zur Komma-Datei. Bei Gleichstand zählt die größere Spaltenzahl, dann die erste Zeile."""
    sep = sep_zeile(text)
    if sep:
        return sep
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


# ab rc3 (S3.1): Excel schreibt „sep=;“ in die erste Zeile – sie legt das Trennzeichen fest und ist keine Kopfzeile
_SEP_ZEILE = re.compile(r'\ufeff?"?sep=(.)"?[ \t]*(?:\r\n|\n|\r|$)', re.IGNORECASE)


def sep_zeile(text: str) -> str | None:
    """Trennzeichen aus einer ersten Zeile „sep=;“ (auch „"sep=,"“), sonst None."""
    m = _SEP_ZEILE.match(text or "")
    return m.group(1) if m else None


def ohne_sep_zeile(text: str) -> str:
    m = _SEP_ZEILE.match(text or "")
    return text[m.end() :] if m else text


def csv_lesen(text: str, trenn: str, quote: str = '"') -> list[list[str]]:
    """CSV-Zeilen; eine erste Zeile „sep=x“ zählt nicht mit (ab rc3)."""
    return list(csv.reader(io.StringIO(ohne_sep_zeile(text)), delimiter=trenn, quotechar=quote or '"'))


# ab rc3 (S3.3): reine Summen- und Seitenzeilen aus Excel/Buchhaltung („Summe“, „Gesamt:“, „Seite 1 von 2“)
_SUMMENWORT = re.compile(
    r"(?:gesamt|gesamtsumme|summe|summen|endsumme|zwischensumme|total|totals?|grand ?total|sum|übertrag|uebertrag"
    r"|summe (?:netto|brutto|ust|mwst|gesamt)|gesamt(?:betrag)? (?:netto|brutto))\s*:?",
    re.IGNORECASE,
)
_SEITE = re.compile(r"(?:seite|page)\s*\d+\s*(?:von|/|of)\s*\d+", re.IGNORECASE)


def ist_summenzeile(werte: list[str], schluessel: str = "") -> bool:
    """Zeile nur aus Summenwort (+ Beträgen) oder „Seite x von y“. ``schluessel``: Wert der Rechnungsnummer-Spalte –
    steht dort eine echte Nummer, ist es nie eine Summenzeile (eine Position „Gesamt“ bleibt Position)."""
    zellen = [str(w or "").strip() for w in werte if str(w or "").strip()]
    if not zellen:
        return False
    s = str(schluessel or "").strip()
    if s and not (_SUMMENWORT.fullmatch(s) or _SEITE.fullmatch(s)):
        return False
    if len(zellen) == 1 and _SEITE.fullmatch(zellen[0]):
        return True
    return any(_SUMMENWORT.fullmatch(z) for z in zellen)
