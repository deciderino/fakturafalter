# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Adapter CSV / Festbreite: Datei + Profil -> Rechnungen."""

from __future__ import annotations

import fnmatch
import logging
import re
from collections import OrderedDict
from pathlib import Path

from .aufbau import Roh, rechnung_bauen
from .konfig import Konfig
from .modell import Herkunft, Hinweis, Rechnung
from .tabellen import TabellenFehler, als_csv_text, ist_tabelle
from .werte import (
    WertFehler,
    betrag_zerlegen,
    csv_lesen,
    datum,
    dekodieren,
    doppelte_namen,
    eindeutige_namen,
    ist_summenzeile,
    trennzeichen_erkennen,
    zahl,
)

log = logging.getLogger("fakturafalter")


class ProfilFehler(Exception):
    pass


def datei_text(pfad: Path, profil: dict) -> tuple[str, str]:
    """Inhalt als Text -> (Text, Kodierung). Excel/ODS (ab rc2): das Blatt des Profils ab seiner Startzeile,
    Zahlen mit dem Dezimalzeichen des Profils, Datumszellen im Datumsformat des Profils, Trennzeichen „;“."""
    dat = profil.get("datei", {}) or {}
    if ist_tabelle(pfad):
        text = als_csv_text(
            Path(pfad),
            dat.get("blatt") or None,
            int(dat.get("startzeile") or 1),
            (profil.get("zahlen") or {}).get("dezimal", ","),
            (profil.get("datum") or {}).get("format", "%d.%m.%Y"),
        )
        return text, Path(pfad).suffix.lower().lstrip(".")
    return dekodieren(Path(pfad).read_bytes(), dat.get("kodierung", "auto"))


class Zweifel(WertFehler):
    """Wert lesbar, aber nicht eindeutig (z. B. „2.5“ in einem Profil mit Dezimalkomma) -> „prüfen“."""


class Pruefen(str):
    """Hinweistext der Stufe „prüfen“ (statt „fehler“) in der Fehlerliste einer Rechnung."""


class Info(str):
    """Hinweistext der Stufe „info“ in der Fehlerliste einer Rechnung (ab rc3, S3.2)."""


class Unvollstaendig(Info):
    """Eine übersprungene Zeile trug Zahlen (ab rc4, Summenregel): die Einlesung gilt nicht als vollständig, die App
    berechnet dann keine fehlende Umsatzsteuer."""


def _trennzeichen_zweifel(roh: str, dezimal: str, tausender: str) -> bool:
    """Steht das „andere“ Trennzeichen im Wert, ohne dass es eine gültige Tausendergruppe bildet?
    Beispiel Profil „,“/„.“: „1.234,50“ ist eindeutig, „2.5“ nicht (2,5 oder 25?)."""
    if dezimal not in (",", "."):
        return False
    andere = "." if dezimal == "," else ","
    if andere not in roh:
        return False
    if andere != tausender:
        return True
    t, d = re.escape(tausender), re.escape(dezimal)
    return not re.fullmatch(rf"[+-]?\d{{1,3}}(?:{t}\d{{3}})+(?:{d}\d+)?-?", roh.replace(" ", ""))


def _rechnungswaehrung(profil: dict, row: dict | None = None) -> str:
    """Währung der Rechnung laut Profil: Spalte der Zeile, fester Wert oder EUR."""
    w = ((profil.get("felder") or {}).get("kopf") or {}).get("BT-5") or {}
    if isinstance(w, dict):
        wert = (row.get(w["spalte"]) or "").strip().upper() if w.get("spalte") and row is not None else ""
        if re.fullmatch(r"[A-Z]{3}", wert):
            return wert
        if w.get("fest"):
            return str(w["fest"]).strip().upper()
    return "EUR"


def _typisieren(roh: str, d: dict, profil: dict, waehrung: str | None = None):
    """``waehrung``: Währung der Rechnung (ab rc3, A9); sonst aus dem Profil, zuletzt EUR."""
    typ = d.get("typ", "text")
    zs = profil.get("zahlen", {})
    if d.get("trim", True):
        roh = roh.strip()
    if roh == "":
        return None
    if typ == "prozent":  # „10“, „10 %“, „10,5%“
        roh, typ = roh.replace("%", "").strip(), "zahl"
        if roh == "":
            return None
    if typ == "zahl":
        dez, tau = zs.get("dezimal", ","), zs.get("tausender", ".")
        implizit = int(d.get("implizite_nachkommastellen", 0))
        kern, zeichen = betrag_zerlegen(roh)
        if not implizit and _trennzeichen_zweifel(kern, dez, tau):
            raise Zweifel(
                f"„{roh}“ passt nicht zum Dezimalzeichen „{dez}“ des Profils – Wert nicht übernommen, "
                "bitte prüfen"
            )
        if zeichen and zeichen != (waehrung or _rechnungswaehrung(profil)):
            raise Zweifel(
                f"„{roh}“ ist in {zeichen}, die Rechnung in {waehrung or _rechnungswaehrung(profil)} – "
                "Wert nicht übernommen, bitte prüfen"
            )
        return zahl(roh, dez, tau, implizit)
    if typ == "ganzzahl":
        try:
            return str(int(roh))
        except ValueError:
            raise WertFehler(f"„{roh}“ ist keine ganze Zahl") from None
    if typ == "tage":  # „10 Tage“, „10“, „10 Tagen“
        m = re.search(r"(\d{1,3})", roh)
        if not m:
            raise WertFehler(f"„{roh}“ ist keine Tagesangabe")
        return int(m.group(1))
    if typ == "datum":
        return datum(roh, d.get("format") or profil.get("datum", {}).get("format", "%d.%m.%Y"))
    return roh


def profil_passt(pfad: Path, profil: dict) -> bool:
    muster = profil.get("datei", {}).get("muster", "*.csv")
    if not fnmatch.fnmatch(pfad.name.lower(), muster.lower()):
        return False
    art = profil.get("aufbau", {}).get("art")
    if art == "feste_breite":
        return _feste_breite_passt(pfad, profil)
    if art == "bloecke":
        ok, _g = profil_passt_grund(pfad, profil)
        return ok
    # Kopfzeile muss alle benötigten Spalten enthalten
    try:
        text, _ = datei_text(pfad, profil)
    except (UnicodeDecodeError, TabellenFehler):
        return False
    fehlt = pflichtspalten_fehlen(pfad, profil, text)
    return fehlt is not None and not fehlt


def _pflichtspalten(profil: dict) -> list[str]:
    aus: list[str] = []
    for teil in ("kopf", "position"):
        for d in (profil.get("felder", {}).get(teil) or {}).values():
            if isinstance(d, dict) and "spalte" in d and not d.get("optional") and d["spalte"] not in aus:
                aus.append(d["spalte"])
    return aus


def _profilspalten(profil: dict) -> set[str]:
    """Alle Spaltennamen, die das Profil nennt (Felder, Schlüssel, Satzart, Gleichheitsliste …)."""
    aus: set[str] = set()

    def lauf(x) -> None:
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("spalte", "rechnung_schluessel", "satzart_spalte") and isinstance(v, str):
                    aus.add(v.strip())
                elif k in ("gleich", "spalten") and isinstance(v, list):
                    aus.update(str(e).strip() for e in v if isinstance(e, str))
                else:
                    lauf(v)
        elif isinstance(x, list):
            for e in x:
                lauf(e)

    lauf({k: v for k, v in profil.items() if k in ("felder", "aufbau", "datei", "textzeilen")})
    return {n for n in aus if n}


def _kopfschluessel(n: str) -> str:
    return n.lower().replace("ß", "ss")


def kopf_angleichen(kopf: list[str], profil: dict) -> list[str]:
    """Ab rc3 (S3.5): Kopfvergleich ohne Groß/Klein. „RECHNUNGSNUMMER“ in der Datei gilt als die Profilspalte
    „Rechnungsnummer“ („STRASSE“ = „Straße“). Nur eindeutige Treffer; ein exakt gleicher Name geht immer vor."""
    bekannt = _profilspalten(profil)
    _k = _kopfschluessel
    vorhanden = set(kopf)
    je_klein: dict[str, list[str]] = {}
    for n in bekannt:
        je_klein.setdefault(_k(n), []).append(n)
    datei_klein: dict[str, int] = {}
    for n in kopf:
        datei_klein[_k(n)] = datei_klein.get(_k(n), 0) + 1
    aus = []
    for n in kopf:
        ziel = je_klein.get(_k(n), [])
        if n and n not in bekannt and len(ziel) == 1 and ziel[0] not in vorhanden and datei_klein[_k(n)] == 1:
            aus.append(ziel[0])
        else:
            aus.append(n)
    return aus


def _profilkopf(text: str, profil: dict) -> list[str]:
    dat = profil.get("datei", {})
    trenn = dat.get("trennzeichen", "auto")
    trenn = trennzeichen_erkennen(text) if trenn in (None, "auto") else trenn
    # ab rc3 (S3.1): Kopfzeile nach „sep=“ und übersprungenen Titelzeilen (vorher immer die erste Zeile)
    rest = csv_lesen(text, trenn, dat.get("textbegrenzer", '"'))
    rest = rest[int(dat.get("zeilen_ueberspringen", 0)) :]
    return kopf_angleichen(eindeutige_namen(rest[0] if rest else []), profil)


def pflichtspalten_fehlen(pfad: Path, profil: dict, text: str | None = None) -> list[str] | None:
    """Pflichtspalten des Profils, die in der Kopfzeile fehlen (None: Datei nicht lesbar)."""
    if text is None:
        try:
            text, _ = datei_text(pfad, profil)
        except (OSError, UnicodeDecodeError, TabellenFehler):
            return None
    kopf = set(_profilkopf(text, profil))
    return [s for s in _pflichtspalten(profil) if s not in kopf]


def naechstes_profil(pfad: Path, profile: list) -> str:
    """Ab rc3 (S3.5): Für „Kein passendes CSV-Profil“: das Profil, dem am wenigsten Spalten fehlen, und welche.
    Nur Profile mit passendem Dateinamen, die wenigstens eine Pflichtspalte finden."""
    best: tuple[int, int, str, list[str]] | None = None
    for i, prof in enumerate(profile):
        if not isinstance(prof, dict) or not profil_aktiv(prof):
            continue
        if (prof.get("aufbau") or {}).get("art") in ("feste_breite", "bloecke"):
            continue
        muster = prof.get("datei", {}).get("muster", "*.csv")
        if not fnmatch.fnmatch(pfad.name.lower(), muster.lower()):
            continue
        fehlt = pflichtspalten_fehlen(pfad, prof)
        pflicht = _pflichtspalten(prof)
        if not fehlt or len(fehlt) == len(pflicht):
            continue
        if best is None or (len(fehlt), i) < (best[0], best[1]):
            best = (len(fehlt), i, profil_name(prof), fehlt)
    if best is None:
        return ""
    fehlt = best[3]
    namen = ", ".join(f"„{s}“" for s in fehlt[:3]) + (f" und {len(fehlt) - 3} weitere" if len(fehlt) > 3 else "")
    wort = "fehlt die Spalte" if len(fehlt) == 1 else "fehlen die Spalten"
    return f"Am nächsten: Profil „{best[2]}“ – in der Datei {wort} {namen}."


def _feste_breite_passt(pfad: Path, profil: dict) -> bool:
    """Das Dateimuster allein (z. B. „*.txt“) passt auch auf Textdrucke. Deshalb muss die erste belegte Zeile
    ein Kopfsatz des Profils sein und jede belegte Zeile eine bekannte Satzart tragen."""
    try:
        text, _ = datei_text(pfad, profil)
    except (OSError, UnicodeDecodeError, TabellenFehler):
        return False
    aufbau = profil.get("aufbau", {})
    sa_def = aufbau.get("satzart", {"von": 1, "bis": 1})
    saetze = profil.get("saetze", {})
    zeilen = [z for z in text.replace("\f", "\n").splitlines() if z.strip()]
    if not zeilen:
        return False
    arten = [z[sa_def["von"] - 1 : sa_def["bis"]] for z in zeilen]
    return arten[0] == aufbau.get("kopf", "K") and all(a in saetze for a in arten)


def _dateikopf(pfad: Path, profil: dict) -> list[str]:
    """Erste Kopfzeile der CSV, für Hinweise zu unbekannten Spalten."""
    dat = profil.get("datei", {})
    try:
        text, _ = datei_text(pfad, profil)
    except (OSError, UnicodeDecodeError, TabellenFehler):
        return []
    trenn = dat.get("trennzeichen", "auto")
    trenn = trennzeichen_erkennen(text) if trenn in (None, "auto") else trenn
    return _profilkopf(text, profil)


def lesen(pfad: Path, profil: dict, konfig: Konfig) -> list[Rechnung]:
    text, kod = datei_text(pfad, profil)
    art = profil.get("aufbau", {}).get("art", "zeile_je_position")
    if art == "feste_breite":
        gruppen = _feste_breite(text, profil, pfad)
    elif art == "bloecke":
        gruppen = _bloecke(text, profil, pfad)
    else:
        gruppen = _csv(text, profil, pfad)
    rechnungen = []
    spalten = getattr(gruppen, "spalten", None) or {}
    pos_spalten = _positionsspalten(profil)
    ohne_nr = nummer_aus_dateiname(profil)
    if ohne_nr and len(gruppen) > 1:
        raise ProfilFehler(MEHRERE_OHNE_NUMMER.format(datei=pfad.name, n=len(gruppen)))
    for nr, (kopf, pos, fehler) in gruppen.items():
        aus_datei = ""
        if ohne_nr:
            fehler = [_mit_zusatz(f) for f in fehler]
            aus_datei = _nummer_in_kopf(kopf, pfad)
        r = rechnung_bauen(kopf, pos, profil, konfig, quelle=str(pfad))
        r.spalten = {  # Platzhalter im Layout (rc2): nur Kopfwerte, keine Positionsspalten
            k: v for k, v in (spalten.get(nr) or {}).items() if k not in pos_spalten
        }
        r.steuer_berechnen = True  # ab rc4: CSV/Excel – fehlt die Steuer in der Quelle, darf die App sie berechnen
        for f in fehler:
            r.hinweis("pruefen" if isinstance(f, Pruefen) else "info" if isinstance(f, Info) else "fehler", f)
            if isinstance(f, Unvollstaendig):
                r.einlesung_luecken.append(str(f))
        r.herkunft.setdefault("_kodierung", Herkunft(f"erkannt: {kod}", 1.0))
        r.profil = str(
            profil.get("profil") or profil.get("name") or Path(profil.get("_datei", "profil")).stem
        )
        if aus_datei:
            r.hinweis("info", NUMMER_AUS_DATEINAME.format(nummer=aus_datei), "BT-1")
        rechnungen.append(r)
    from . import csv_standard

    if csv_standard.ist_standard(profil) and rechnungen:
        for r in rechnungen:
            csv_standard.hinweise_unbekannt(r, _dateikopf(pfad, profil), profil)
    return rechnungen


# ab 1.0.0-rc7: Ordnet das Profil keine Rechnungsnummer (BT-1) zu, gilt der Dateiname ohne Endung als Nummer.
# Dann gilt: eine Datei = eine Rechnung. Eine zugeordnete, aber leere Spalte bleibt ein Datenfehler („fehlt“).
MEHRERE_OHNE_NUMMER = (
    "{datei} enthält {n} Rechnungen, aber das Profil hat keine Spalte für die Rechnungsnummer. Der Dateiname passt "
    "nur für eine Rechnung. Bitte im Assistenten die Rechnungsnummer zuordnen oder je Rechnung eine Datei exportieren."
)
NUMMER_AUS_DATEINAME = (
    "Rechnungsnummer {nummer} aus dem Dateinamen übernommen (im Profil ist keine Spalte dafür zugeordnet)."
)
ZUSATZ_OHNE_NUMMER = (
    " – stehen mehrere Rechnungen in der Datei? Ohne Spalte für die Rechnungsnummer gilt: eine Datei = eine Rechnung."
)
_ABWEICHUNG = ("weicht innerhalb der Rechnung ab", "weicht zwischen Block")


def _hat_bt1(d) -> bool:
    if isinstance(d, dict):
        return any(k == "BT-1" or _hat_bt1(v) for k, v in d.items())
    if isinstance(d, list):
        return any(_hat_bt1(x) for x in d)
    return False


def nummer_aus_dateiname(profil: dict) -> bool:
    """True, wenn das Profil kein Feld für die Rechnungsnummer (BT-1) hat – weder als Feld noch als Schlüsselspalte."""
    schl = str((profil.get("aufbau") or {}).get("rechnung_schluessel") or "").strip()
    if schl and schl.lower() != "fortlaufend":
        return False
    return not any(_hat_bt1(profil.get(t)) for t in ("felder", "bloecke", "saetze"))


def nummer_von_datei(pfad: Path | str) -> str:
    """Dateiname ohne Endung, Unicode NFC, außen getrimmt; sonst unverändert (BT-1 ist frei)."""
    import unicodedata

    return unicodedata.normalize("NFC", Path(pfad).stem).strip()


def _nummer_in_kopf(kopf: dict, pfad: Path) -> str:
    """Dateinamen als BT-1 in den Kopf setzen (vor ``rechnung_bauen``) -> gesetzte Nummer oder ""."""
    if kopf is None or str((kopf.get("BT-1") or ("",))[0] or "").strip():
        return ""
    nr = nummer_von_datei(pfad)
    if nr:  # leer -> Pflichtregel meldet „fehlt“
        kopf["BT-1"] = (nr, Herkunft(f"dateiname:{pfad.name}", 1.0))
    return nr


def _mit_zusatz(f):
    if isinstance(f, Pruefen) and any(a in f for a in _ABWEICHUNG) and ZUSATZ_OHNE_NUMMER not in f:
        return Pruefen(str(f) + ZUSATZ_OHNE_NUMMER)
    return f


def _positionsspalten(profil: dict) -> set[str]:
    """Spalten, die Positionsfeldern zugeordnet sind (nicht zugleich einem Kopffeld) – keine Kopfwerte."""
    def namen(defs) -> set[str]:
        return {str(d.get("spalte")).strip() for d in (defs or {}).values() if isinstance(d, dict) and d.get("spalte")}

    felder = profil.get("felder") or {}
    pos, kopf = namen(felder.get("position")), namen(felder.get("kopf"))
    for b in profil.get("bloecke") or []:
        if not isinstance(b, dict):
            continue
        from .csv_bloecke import block_wiederholend

        if block_wiederholend(b):
            pos |= namen(b.get("felder"))
        else:
            kopf |= namen(b.get("felder"))
    return pos - kopf


def _hat_spalte_fehlt(rechnungen: list) -> bool:
    for r in rechnungen:
        for h in r.hinweise:
            t = str(h.text if hasattr(h, "text") else h)
            if "Spalte" in t and "fehlt" in t:
                return True
    return False


def _praefix_spalte_fehlt(rechnungen: list, name: str) -> None:
    for r in rechnungen:
        ersatz = []
        for h in r.hinweise:
            txt = str(h.text if hasattr(h, "text") else h)
            if "Spalte" in txt and "fehlt" in txt and f"Profil „{name}“" not in txt:
                stufe = getattr(h, "stufe", "fehler") or "fehler"
                feld = getattr(h, "feld", None)
                ersatz.append(Hinweis(stufe, f"Profil „{name}“: {txt}", feld))
            else:
                ersatz.append(h)
        r.hinweise[:] = ersatz


def lesen_mit_auswahl(pfad: Path, profile: list, konfig: Konfig) -> tuple[dict | None, list]:
    """Gleiche Erkennung und denselben Lesepfad wie der Eingang; bei „Spalte fehlt“ nächstes Profil."""
    kandidaten = passende_profile(pfad, profile)
    if not kandidaten:
        return None, []
    letzter: tuple[dict, list] | None = None
    for prof, _g, _s in kandidaten:
        rs = lesen(pfad, prof, konfig)
        letzter = (prof, rs)
        if not _hat_spalte_fehlt(rs):
            if prof is not kandidaten[0][0]:
                log.info(
                    "%s: Profil „%s“ wegen fehlender Spalten übersprungen, „%s“ verwendet",
                    pfad.name,
                    profil_name(kandidaten[0][0]),
                    profil_name(prof),
                )
            else:
                weitere = [profil_name(p) for p, _g, _s in kandidaten[1:]]
                name = profil_name(prof)
                if weitere:
                    log.info(
                        "%s: CSV-Profil „%s“ (%s); weitere passende: %s",
                        pfad.name,
                        name,
                        kandidaten[0][1],
                        ", ".join(weitere),
                    )
                else:
                    log.info("%s: CSV-Profil „%s“", pfad.name, name)
            return prof, rs
    assert letzter is not None
    prof, rs = letzter
    _praefix_spalte_fehlt(rs, profil_name(prof))
    return prof, rs


def _csv(text: str, profil: dict, pfad: Path):
    dat = profil.get("datei", {})
    trenn = dat.get("trennzeichen", "auto")
    trenn = trennzeichen_erkennen(text) if trenn in (None, "auto") else trenn
    zeilen = csv_lesen(text, trenn, dat.get("textbegrenzer", '"'))
    zeilen = zeilen[int(dat.get("zeilen_ueberspringen", 0)) :]
    if not zeilen:
        raise ProfilFehler("Datei ist leer")
    kopfzeile = eindeutige_namen(zeilen[0])  # ab rc3 (A2): „Preis“, „Preis (2)“ – wie im Assistenten
    kopfzeile = kopf_angleichen(kopfzeile, profil)  # ab rc3 (S3.5): ohne Groß/Klein
    doppelt_hinweis = _doppelte_spalten_hinweis(zeilen[0], profil)
    daten = zeilen[1:] if dat.get("kopfzeile", True) else zeilen
    start = 2 if dat.get("kopfzeile", True) else 1
    aufbau = profil.get("aufbau", {})
    felder = profil.get("felder", {})
    schl = aufbau.get("rechnung_schluessel")
    gruppen: OrderedDict = OrderedDict()
    spalten: dict[str, dict[str, str]] = {}  # Rohwerte der Kopfzeile je Rechnung (Platzhalter, rc2)

    def feldsatz(row: dict, defs: dict, zeile: int, fehler: list) -> Roh:
        roh: Roh = {}
        for feld, d in defs.items():
            h = Herkunft(f"csv:{pfad.name} Zeile {zeile} Spalte {d.get('spalte', 'fest')}", 1.0)
            if "fest" in d:
                roh[feld] = (str(d["fest"]), Herkunft("profil:fest", 1.0))
                continue
            if d.get("spalte") not in row:
                if not d.get("optional"):
                    fehler.append(f"Spalte „{d.get('spalte')}“ fehlt")
                continue
            try:
                roh[feld] = (_typisieren(row[d["spalte"]], d, profil, _rechnungswaehrung(profil, row)), h)
            except Zweifel as e:
                fehler.append(Pruefen(f"Zeile {zeile}, {feld}: {e}"))
            except WertFehler as e:
                fehler.append(f"Zeile {zeile}, {feld}: {e}")
        return roh

    from . import csv_bloecke

    tz = csv_bloecke.textzeile_konfig(profil)
    # ab rc3 (A6): Die Währung muss je Rechnung gleich sein – auch bei älteren Profilen ohne diesen Eintrag
    gleich = list(aufbau.get("kopf_muss_gleich_sein", []))
    w = (felder.get("kopf") or {}).get("BT-5") or {}
    if isinstance(w, dict) and w.get("spalte") and w["spalte"] not in gleich:
        gleich.append(w["spalte"])
    # Eine Spalte, die auch ein Positionsfeld füllt (z. B. Leistungsdatum als BT-134 je Position), darf je Zeile
    # verschieden sein – gleich bleiben müssen nur reine Kopfspalten (rc3, A6-Nachtrag)
    pos_spalten = {
        str(d.get("spalte")).strip()
        for d in (felder.get("position") or {}).values()
        if isinstance(d, dict) and d.get("spalte")
    }
    gleich = [f for f in gleich if str(f).strip() not in pos_spalten]
    # ab rc3 (S3.2): Rechnungsnummer und Kopfwerte nur in der ersten Zeile einer Rechnung („auffuellen“), bzw.
    # Satzart K/P ohne Nummer in den P-Zeilen („rechnung_schluessel: fortlaufend“). Übernommen wird nur die
    # Zugehörigkeit zur Rechnung darüber – Beträge und andere Positionswerte werden nie aufgefüllt.
    satzart = aufbau.get("art") == "satzart"
    fortlaufend = str(schl or "").strip().lower() == "fortlaufend"
    if fortlaufend and not satzart:
        raise ProfilFehler("„rechnung_schluessel: fortlaufend“ geht nur mit Satzart (K/P)")
    auffuellen = bool(aufbau.get("auffuellen")) or fortlaufend
    letzter: str | None = None
    uebernommen: dict[str, list[int]] = {}

    def _satzart(row: dict) -> tuple[str, str | None]:
        sa = (row.get(aufbau.get("satzart_spalte", "Satzart")) or "").strip()
        kenn = {
            str(k): str(v)
            for k, v in (aufbau.get("satzarten") or aufbau.get("kennwerte") or {}).items()
        }
        art_sa = kenn.get(sa)
        if art_sa is None:
            if sa == aufbau.get("kopf", "K"):
                art_sa = "kopf"
            elif sa == aufbau.get("position", "P"):
                art_sa = "position"
            elif sa == aufbau.get("rabatt", "R"):
                art_sa = "rabatt"
            elif sa == aufbau.get("zuschlag", "Z"):
                art_sa = "zuschlag"
        return sa, art_sa

    # ab rc3 (S3.3): Fußzeilen = Textzeilen ohne Rechnungsnummer nach der letzten Zeile mit Nummer.
    # „pruefen“ (Standard): wie bisher an die letzte Position, dazu „prüfen“; „vorzeile“: ohne Hinweis;
    # „ignorieren“: weglassen (Info). Reine Summen-/Seitenzeilen werden immer übersprungen (Info).
    fussmodus = str(aufbau.get("fusszeilen") or "pruefen").strip().lower()
    letzte_mit_nummer = -1
    if not satzart and schl:
        for i, werte in enumerate(daten):
            r0 = dict(zip(kopfzeile, werte))
            if (r0.get(schl) or "").strip() and not ist_summenzeile(werte, r0.get(schl) or ""):
                letzte_mit_nummer = i
    vorab: list = []  # Hinweise vor der ersten Rechnung

    def _hinweis_an_letzte(h) -> None:
        if letzter is not None and letzter in gruppen:
            gruppen[letzter][2].append(h)
        else:
            vorab.append(h)

    for i, werte in enumerate(daten):
        zeile = start + i
        if csv_bloecke.zeile_ohne_inhalt(werte):
            continue
        row = dict(zip(kopfzeile, werte))
        sa, art_sa = _satzart(row) if satzart else ("", None)
        if (not satzart or art_sa is None) and ist_summenzeile(werte, "" if fortlaufend else row.get(schl) or ""):
            text = " ".join(w.strip() for w in werte if w.strip())
            from . import csv_zeilen

            art_s, zahlen = csv_zeilen.summenzeile_art(row, felder.get("position", {}))
            if art_s == "unsicher":
                _hinweis_an_letzte(
                    Pruefen(f"Zeile {zeile}: „{text[:60]}“ sieht wie eine Summenzeile aus, hat aber Menge und Preis "
                            "und keine Einheit – wurde als Position gelesen. Bitte prüfen (Summenzeile oder echte Position?)")
                )
            elif art_s == "summe":
                laufend = csv_zeilen.laufende_summen(gruppen[letzter][1] if letzter in gruppen else [])
                typ_roh = feldsatz(row, {n: felder["position"][n] for n in zahlen}, zeile, [])
                typ = {n: typ_roh[n][0] for n in zahlen if n in typ_roh}
                if len(typ) < len(zahlen):
                    _hinweis_an_letzte(Pruefen(f"Zeile {zeile}: Summenzeile „{text[:60]}“ mit nicht lesbaren Zahlen – "
                                               "nicht als Position gelesen. Bitte prüfen"))
                else:
                    ok, abw = csv_zeilen.summenzeile_bestaetigt(typ, laufend)
                    if ok:
                        _hinweis_an_letzte(Info(f"Zeile {zeile}: Summenzeile bestätigt („{text[:60]}“, "
                                                "Beträge entsprechen der laufenden Summe der Positionen)"))
                    else:
                        teile = "; ".join(
                            f"{n}: {w} statt {' bzw. '.join(map(str, m)) if m else 'keine Vergleichssumme'}"
                            for n, w, m in abw
                        )
                        _hinweis_an_letzte(Pruefen(
                            f"Zeile {zeile}: Summenzeile „{text[:60]}“ (nicht als Position gelesen) passt nicht zur "
                            f"laufenden Summe der Positionen ({teile}). Fehlt eine Position? Bitte prüfen"))
            if art_s in ("summe", "leer"):
                if art_s == "leer":
                    _hinweis_an_letzte(Info(f"Zeile {zeile}: Summen- oder Seitenzeile übersprungen („{text[:60]}“)"))
                continue
            # „position“/„unsicher“: weiter wie eine normale Zeile (nichts geht verloren)
        if not satzart and i > letzte_mit_nummer >= 0 and not (row.get(schl) or "").strip():
            from . import csv_zeilen

            art_z = csv_zeilen.erkennen(row, felder.get("position", {}), felder.get("kopf", {}), tz)
            if art_z is not None and art_z[0] == "text":
                if fussmodus == "ignorieren":
                    _hinweis_an_letzte(Info(f"Zeile {zeile}: Fußzeile weggelassen („{art_z[1][:60]}“)"))
                    continue
                if fussmodus != "vorzeile":
                    _hinweis_an_letzte(
                        Pruefen(f"Zeile {zeile}: Text nach der letzten Rechnungszeile an die letzte Position "
                                f"gehängt („{art_z[1][:60]}“) – Fußzeile? Bitte prüfen")
                    )
        key = "" if fortlaufend else (row.get(schl) or "").strip()
        if fortlaufend and art_sa == "kopf":
            key = f"\x00{zeile}"  # neue Rechnung je K-Zeile; die Nummer kommt aus dem Kopffeld BT-1
        elif not key and auffuellen and letzter is not None:
            key = letzter
            uebernommen.setdefault(key, []).append(zeile)
        letzter = key if key else letzter
        g = gruppen.setdefault(key, [None, [], []])
        sp = spalten.setdefault(key, {})
        if satzart:
            if art_sa == "kopf":
                _spalten_merken(sp, row)
                g[0] = feldsatz(row, felder.get("kopf", {}), zeile, g[2])
            elif art_sa == "position":
                g[1].append(feldsatz(row, felder.get("position", {}), zeile, g[2]))
            elif art_sa in ("rabatt", "zuschlag"):
                roh = feldsatz(
                    row,
                    {**felder.get("position", {}), **felder.get("zu_abschlag", {})},
                    zeile,
                    g[2],
                )
                roh["zeilenart"] = (
                    art_sa,
                    Herkunft(f"csv:{pfad.name} Zeile {zeile} Satzart {sa}", 1.0),
                )
                g[1].append(roh)
            elif art_sa in ("skip", "ignorieren", "leer"):
                from . import csv_zeilen as _cz

                if _cz.position_hat_zahlen(row, felder.get("position", {})):
                    g[2].append(Unvollstaendig(f"Zeile {zeile}: übersprungen (Satzart „{sa}“), enthält aber Zahlen "
                                               "in Menge, Preis oder Betrag"))
            else:
                g[2].append(f"Zeile {zeile}: unbekannte Satzart „{sa}“")
        else:  # zeile_je_position
            _spalten_merken(sp, row)
            k = feldsatz(row, felder.get("kopf", {}), zeile, g[2])
            if g[0] is None:
                g[0] = k
            else:
                for f in gleich:
                    erster = g[0].get("_roh_" + f, (row.get(f),))[0]
                    if auffuellen and key in uebernommen and not (row.get(f) or "").strip():
                        continue  # leer in der Folgezeile: gehört zur Rechnung darüber, kein Widerspruch
                    if row.get(f) != erster:
                        g[2].append(
                            Pruefen(
                                f"Zeile {zeile}: Kopfwert „{f}“ weicht innerhalb der Rechnung ab "
                                f"(„{row.get(f) or ''}“ statt „{erster or ''}“)"
                            )
                        )
            for f in gleich:
                g[0].setdefault("_roh_" + f, (row.get(f), None))
            _kopfwerte_nachtragen(g, k, felder, gleich, pos_spalten, zeile, pfad)
            _zeile_je_position(g, feldsatz, row, felder, zeile, pfad, tz)
    if vorab and gruppen:
        next(iter(gruppen.values()))[2].extend(vorab)
    for key, zeilen_nr in uebernommen.items():
        if key in gruppen:
            gruppen[key][2].append(
                Info(f"{len(zeilen_nr)} Zeile(n) ohne Rechnungsnummer der Rechnung darüber zugeordnet "
                     f"(Zeile {', '.join(map(str, zeilen_nr[:10]))}{' …' if len(zeilen_nr) > 10 else ''})")
            )
    from .csv_bloecke import Gruppen

    out = Gruppen()
    out.spalten = spalten
    for key, (kopf, pos, fehler) in gruppen.items():
        if kopf is None:
            kopf = {}
            fehler.append("Kopfsatz fehlt")
        davor = kopf.pop("_zeilen_davor", None) if kopf else None
        if davor and not pos:
            _verwaist_in_kopf(kopf, davor, tz, 0)
        elif davor and "_zeilen_davor" not in pos[0]:
            pos[0]["_zeilen_davor"] = list(davor)
            _verwaist_in_kopf(kopf, davor, tz, 0)
        elif davor:
            # Rest nach der letzten Position (zwischen=nachher) an diese anhängen
            from . import csv_zeilen

            for txt in davor:
                csv_zeilen.kommentar_an(pos[-1], txt, txt == "", tz, 0, pfad)
        kopf = {k: v for k, v in kopf.items() if not k.startswith("_roh_")}
        if doppelt_hinweis:
            fehler.append(Pruefen(doppelt_hinweis))
        out[key] = (kopf, pos, fehler)
    return out


DOPPELTE_SPALTE = (
    "Die Spalte „{name}“ kommt in der Datei mehrfach vor. Fakturafalter liest die erste; die weiteren heißen "
    "„{name} (2)“ usw. Bitte die Zuordnung im Profil prüfen (Assistent: „Format und Spaltenzuordnung ändern“)."
)


def _doppelte_spalten_hinweis(kopf_roh: list[str], profil: dict) -> str:
    """Ab rc3 (A2): Bis rc2 nahm der Reader bei doppelten Namen die letzte Spalte, der Assistent die erste. Ein
    Profil, das einen doppelten Namen zuordnet und die eindeutigen Namen („Preis (2)“) noch nicht kennt, ist
    deshalb unklar -> Prüfen statt still eine andere Spalte zu lesen."""
    doppelt = doppelte_namen(kopf_roh)
    if not doppelt:
        return ""
    bekannt = {str(x).strip() for x in (profil.get("datei") or {}).get("spalten") or []}
    zugeordnet = {
        str(d.get("spalte")).strip()
        for teil in ("kopf", "position", "zu_abschlag")
        for d in ((profil.get("felder") or {}).get(teil) or {}).values()
        if isinstance(d, dict) and d.get("spalte")
    }
    for n in doppelt:
        if n in zugeordnet and f"{n} (2)" not in bekannt | zugeordnet:
            return DOPPELTE_SPALTE.format(name=n)
    return ""


def _spalten_merken(sp: dict, row: dict) -> None:
    """Erster nicht leerer Wert je Spalte (Kopfwerte einer Rechnung) – für Platzhalter wie {Bestellnummer}."""
    for k, v in row.items():
        if k and v is not None and str(v).strip():
            sp.setdefault(str(k).strip(), str(v).strip())


def _kopfwerte_nachtragen(g, k: dict, felder: dict, gleich: list, pos_spalten: set, zeile: int, pfad: Path) -> None:
    """Ab rc4 (Fall B): Kopfwerte stehen nicht immer in der ersten Zeile (Anzahlung nur in Zeile 2, Summen in der
    letzten Zeile). Für jede zugeordnete reine Kopfspalte gilt der erste nicht leere Wert (Info „aus Zeile n“);
    zwei verschiedene nicht leere Werte -> „prüfen“; derselbe Wert in jeder Zeile zählt einmal. Spalten in
    ``kopf_muss_gleich_sein`` prüft schon der Aufruf davor, Spalten, die auch ein Positionsfeld füllen, dürfen je Zeile
    verschieden sein."""
    erste = g[0]
    for f, d in (felder.get("kopf") or {}).items():
        if not isinstance(d, dict) or not d.get("spalte") or f not in k:
            continue
        sp = str(d["spalte"]).strip()
        if sp in pos_spalten or sp in {str(x).strip() for x in gleich}:
            continue
        neu, herkunft = k[f]
        if neu is None or neu == "":
            continue
        alt = erste.get(f, (None, None))[0]
        if alt is None or alt == "":
            erste[f] = (neu, Herkunft(f"csv:{pfad.name} Zeile {zeile} Spalte {sp}", 1.0))
            g[2].append(Info(f"Kopfwert „{sp}“ steht erst in Zeile {zeile}: {neu} – übernommen"))
        elif neu != alt:
            g[2].append(Pruefen(f"Zeile {zeile}: Kopfwert „{sp}“ weicht innerhalb der Rechnung ab "
                                f"({neu} statt {alt}) – bitte in der Quelle klären"))


def _zeile_je_position(g, feldsatz, row, felder, zeile, pfad, tz) -> None:
    """Standardaufbau: Position, Textzeile, gewollte Leerzeile oder überspringen."""
    from . import csv_bloecke, csv_zeilen

    pos_defs = felder.get("position", {}) if felder else {}
    kopf_defs = felder.get("kopf", {}) if felder else {}
    art = csv_zeilen.erkennen(row, pos_defs, kopf_defs, tz)
    if art and art[0] == "preis_ohne_menge":
        modus = str(tz.get("preis_ohne_menge") or "pruefen")
        if modus == "kommentar":
            art = ("text", art[1])
        else:
            art = None  # Position; „eins“ setzt die Menge später im Aufbau
            if modus == "eins":
                row = dict(row)
    if art is None:
        pos = feldsatz(row, pos_defs, zeile, g[2])
        pos["_menge_roh"] = (csv_bloecke._feld_wert(row, pos_defs, "BT-129") or "").strip()
        pos["_einheit_roh"] = (csv_bloecke._feld_wert(row, pos_defs, "BT-130") or "").strip()
        if str(tz.get("preis_ohne_menge") or "pruefen") == "eins":
            pos["_menge_eins"] = True
        davor = g[0].pop("_zeilen_davor", None) if g[0] is not None else None
        if davor:
            pos["_zeilen_davor"] = list(davor)
            _verwaist_in_kopf(g[0], davor, tz, zeile)
            if str(tz.get("verwaist") or "BT-22") == "naechste":
                for txt in davor:
                    csv_bloecke.text_an_roh(pos, txt, txt == "", tz, zeile, pfad)
        g[1].append(pos)
        return
    kind, text = art
    if kind == "skip":
        return
    leer = kind == "leer"
    zwischen = str(tz.get("zwischen") or "vorher")
    if g[1] and zwischen != "nachher":
        csv_zeilen.kommentar_an(g[1][-1], text, leer, tz, zeile, pfad)
        return
    if g[0] is None:
        g[0] = {}
    wartend = g[0].setdefault("_zeilen_davor", [])
    wartend.append("" if leer else text)
    if not g[1] and str(tz.get("verwaist") or "BT-22") == "pruefen":
        g[2].append(Pruefen(f"Textzeile vor der ersten Position (Zeile {zeile})"))


def _verwaist_in_kopf(kopf: dict, davor: list, tz: dict, zeile: int) -> None:
    """Text vor der ersten Position in die XML (Standard: BT-22). Sichtseite bleibt Vorspann."""
    from . import csv_bloecke

    if not kopf:
        return
    verw = str(tz.get("verwaist") or "BT-22")
    texte = [t for t in davor if (t or "").strip()]
    if not texte or verw != "BT-22":
        return
    alt = str((kopf.get("BT-22") or ("",))[0] or "")
    trenner = tz.get("trenner")
    trenner = "\n" if trenner is None else str(trenner)
    neu = "\n".join(texte)
    kopf["BT-22"] = (
        csv_bloecke._anhaengen(alt, neu, trenner),
        Herkunft(f"csv Textzeile vor erster Position (Zeile {zeile})", 1.0),
    )


def _feste_breite(text: str, profil: dict, pfad: Path):
    aufbau = profil["aufbau"]
    sa_def = aufbau.get("satzart", {"von": 1, "bis": 1})
    saetze = profil.get("saetze", {})
    fest = profil.get("fest", {})
    gruppen: OrderedDict = OrderedDict()
    for i, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        sa = line[sa_def["von"] - 1 : sa_def["bis"]]
        defs = saetze.get(sa)
        if defs is None:
            continue
        roh: Roh = {}
        fehler = []
        for feld, d in defs.items():
            stueck = line[d["von"] - 1 : d["bis"]]
            h = Herkunft(f"fest:{pfad.name} Zeile {i} Spalten {d['von']}-{d['bis']}", 1.0)
            try:
                v = _typisieren(stueck, d, profil)
            except Zweifel as e:
                fehler.append(Pruefen(f"Zeile {i}, {feld}: {e}"))
                continue
            except WertFehler as e:
                if not d.get("optional"):
                    fehler.append(f"Zeile {i}, {feld}: {e}")
                continue
            roh[feld] = (v, h)
        key = str(roh.get("BT-1", ("",))[0])
        g = gruppen.setdefault(key, [None, [], []])
        g[2].extend(fehler)
        if sa == aufbau.get("kopf", "K"):
            for f, v in fest.items():
                roh[f] = (str(v), Herkunft("profil:fest", 1.0))
            g[0] = roh
        else:
            if sa in (
                aufbau.get("rabatt"),
                aufbau.get("zuschlag"),
            ):  # Rabatt-/Zuschlagssatz (BG-20/21)
                roh["zeilenart"] = (
                    "rabatt" if sa == aufbau.get("rabatt") else "zuschlag",
                    Herkunft(f"fest:{pfad.name} Zeile {i} Satzart {sa}", 1.0),
                )
            g[1].append(roh)
    return OrderedDict(
        (k, (v[0] or {}, v[1], v[2] + ([] if v[0] else ["Kopfsatz fehlt"])))
        for k, v in gruppen.items()
    )


def _bloecke(text: str, profil: dict, pfad: Path):
    from . import csv_bloecke

    dat = profil.get("datei", {})
    trenn = dat.get("trennzeichen", "auto")
    trenn = trennzeichen_erkennen(text) if trenn in (None, "auto") else trenn
    zeilen = csv_lesen(text, trenn, dat.get("textbegrenzer", '"'))
    zeilen = zeilen[int(dat.get("zeilen_ueberspringen", 0)) :]
    if not zeilen:
        raise ProfilFehler("Datei ist leer")
    # Im Block-Modus ist die erste Zeile typischerweise schon eine Block-Kopfzeile
    start = 1 + int(dat.get("zeilen_ueberspringen", 0))
    return csv_bloecke.lesen(zeilen, profil, pfad, start)


def profil_passt_grund(pfad: Path, profil: dict) -> tuple[bool, str]:
    """Wie ``profil_passt``, dazu die Begründung (für „Profil testen“)."""
    muster = profil.get("datei", {}).get("muster", "*.csv")
    if not fnmatch.fnmatch(pfad.name.lower(), muster.lower()):
        return False, f"Dateiname passt nicht zum Muster „{muster}“"
    art = profil.get("aufbau", {}).get("art") or "zeile_je_position"
    if art == "bloecke":
        try:
            text, _ = datei_text(pfad, profil)
        except (OSError, UnicodeDecodeError, TabellenFehler) as e:
            return False, f"Datei nicht lesbar ({e})"
        dat = profil.get("datei", {})
        trenn = dat.get("trennzeichen", "auto")
        trenn = trennzeichen_erkennen(text) if trenn in (None, "auto") else trenn
        zeilen = csv_lesen(text, trenn, dat.get("textbegrenzer", '"'))
        zeilen = zeilen[int(dat.get("zeilen_ueberspringen", 0)) :]
        from . import csv_bloecke

        return csv_bloecke.passt(zeilen, profil)
    ok = profil_passt(pfad, profil)
    if ok:
        return True, f"Aufbau „{art}“, Pflichtspalten vorhanden"
    if art != "feste_breite":
        fehlt = pflichtspalten_fehlen(pfad, profil)
        if fehlt:
            return False, f"Aufbau „{art}“, es fehlt: " + ", ".join(f"„{x}“" for x in fehlt)
    return False, f"Aufbau „{art}“, Pflichtspalten fehlen oder Datei passt nicht"


def profil_aktiv(profil: dict) -> bool:
    """Fehlendes „aktiv“ gilt als an (rückwärtskompatibel)."""
    if "aktiv" not in profil:
        return True
    return bool(profil.get("aktiv"))


def profil_name(profil: dict) -> str:
    return str(
        profil.get("profil") or profil.get("name") or Path(profil.get("_datei", "profil")).stem
    )


def _zeilen_fuer_profil(pfad: Path, profil: dict) -> list[list[str]]:
    dat = profil.get("datei", {})
    try:
        text, _ = datei_text(pfad, profil)
    except (OSError, UnicodeDecodeError, TabellenFehler):
        return []
    trenn = dat.get("trennzeichen", "auto")
    trenn = trennzeichen_erkennen(text) if trenn in (None, "auto") else trenn
    zeilen = csv_lesen(text, trenn, dat.get("textbegrenzer", '"'))
    return zeilen[int(dat.get("zeilen_ueberspringen", 0)) :]


def _spezifitaet(pfad: Path, profil: dict) -> int:
    if (profil.get("aufbau") or {}).get("art") != "bloecke":
        return 0
    from . import csv_bloecke

    zeilen = _zeilen_fuer_profil(pfad, profil)
    if not zeilen:
        return 0
    return csv_bloecke.spezifitaet(profil, zeilen)


def passende_profile(pfad: Path, profile: list) -> list[tuple[dict, str, int]]:
    """Aktive passende Profile, spezifischste zuerst; bei Gleichstand die frühere Listenposition."""
    roh: list[tuple[int, dict, str, int]] = []
    for i, prof in enumerate(profile):
        if not profil_aktiv(prof):
            continue
        ok, grund = profil_passt_grund(pfad, prof)
        if not ok:
            continue
        roh.append((i, prof, grund, _spezifitaet(pfad, prof)))
    roh.sort(key=lambda x: (-x[3], x[0]))
    return [(p, g, s) for _i, p, g, s in roh]


def profil_fuer_datei(pfad: Path, profile: list) -> tuple[dict | None, str]:
    """Passendes Profil für den Eingang. Bei mehreren gewinnt das spezifischste, sonst das weiter vorne.

    Das Standardprofil gehört ans Ende der Liste. Weitere Treffer stehen in der Begründung.
    """
    treffer_l = passende_profile(pfad, profile)
    if not treffer_l:
        return None, " ".join(x for x in ("Kein passendes CSV-Profil gefunden.", naechstes_profil(pfad, profile)) if x)
    treffer, grund_t, _s = treffer_l[0]
    weitere = [profil_name(p) for p, _g, _s in treffer_l[1:]]
    name = profil_name(treffer)
    if weitere:
        log.info(
            "%s: CSV-Profil „%s“ (%s); weitere passende: %s",
            pfad.name,
            name,
            grund_t,
            ", ".join(weitere),
        )
        grund_t = f"{grund_t}; weitere passende Profile: {', '.join(weitere)}"
    else:
        log.info("%s: CSV-Profil „%s“", pfad.name, name)
    return treffer, grund_t


def _profil_ist(a: dict, b: dict) -> bool:
    if a is b:
        return True
    na, nb = a.get("profil") or a.get("name"), b.get("profil") or b.get("name")
    if na and nb:
        return na == nb
    da, db = a.get("_datei"), b.get("_datei")
    return bool(da) and bool(db) and str(da) == str(db)


def eingang_anderes_profil(datei: Path, dieses: dict, profile: list) -> str | None:
    """Name des Profils, das der Eingang wählen würde, falls es nicht ``dieses`` ist."""
    liste = list(profile)
    if not any(_profil_ist(p, dieses) for p in liste):
        liste = liste + [dieses]
    gewinner, _grund = profil_fuer_datei(datei, liste)
    if gewinner is None or _profil_ist(gewinner, dieses):
        return None
    return profil_name(gewinner)
