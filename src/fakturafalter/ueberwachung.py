# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Eingangsordner überwachen (watchdog), Dateien erst verarbeiten, wenn sie fertig geschrieben sind.

- Datei gilt als stabil, wenn Größe und Änderungszeit ``stabil_sekunden`` lang gleich bleiben und sie
  sich zum Lesen öffnen lässt (unter Windows schlägt das fehl, solange der Drucker/Export schreibt).
- Verarbeitet wird stapelweise, wenn ``paarung_sekunden`` lang keine neue Datei kam – so landen
  PDF und CSV derselben Rechnung im selben Lauf und werden gepaart.
- PDF + CSV/XML: eine Datei wartet, bis ihr Gegenstück mit gleichem Namen da ist (R-123.pdf + R-123.csv);
  erst nach ``gegenstueck_minuten`` geht sie allein in den Lauf (dort Paarung über die Rechnungsnummer).
- ``polling=True`` nutzt den PollingObserver (Netzlaufwerke/SMB, wo Dateisystem-Ereignisse fehlen).
- Ab 1.0.0-rc3: Eine leere (0 Byte) oder dauerhaft unlesbare Datei hält die übrigen Dateien höchstens
  ``frist_defekt`` Sekunden auf. Danach geht eine leere Datei mit Grund nach „Fehler“; eine unlesbare
  (gesperrt, keine Berechtigung) bleibt im Eingang, bekommt einen Fehlerbericht und wird verarbeitet, sobald
  sie lesbar ist. Vorher hat eine solche Datei die Überwachung ohne Meldung dauerhaft angehalten.
"""
from __future__ import annotations

import logging
import shutil
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer
from watchdog.observers.polling import PollingObserver

from .konfig import Konfig
from .pipeline import Lauf, verarbeiten

log = logging.getLogger("fakturafalter")


def relevant(p: Path) -> bool:
    n = p.name
    return p.is_file() and not (n.startswith((".", "~")) or n.endswith((".tmp", ".part", ".crdownload")))


DATEN_ENDUNGEN = {".csv", ".txt", ".tsv", ".xml"}
# Tabellen (ab 1.0.0-rc2) laufen wie eine CSV durch Assistent und Profil
TABELLEN_ENDUNGEN = {".xlsx", ".ods"}
NICHT_UNTERSTUETZT = {".docx", ".doc", ".odt", ".rtf", ".xls"}


@dataclass
class Auswahl:
    """Ergebnis von ``manuell_sammeln``: was umgewandelt wird und was übersprungen wurde (mit Grund)."""

    dateien: list[Path] = field(default_factory=list)
    uebersprungen: list[tuple[Path, str]] = field(default_factory=list)


def passende_endungen(k: Konfig) -> set[str]:
    """Dateiarten, die der eingestellte Eingang verarbeitet (wie im Eingangsordner)."""
    if not k.ist_daten():
        return {".pdf"}
    e = DATEN_ENDUNGEN | TABELLEN_ENDUNGEN
    if k.pdf_als_gegenstueck():
        e = e | {".pdf"}
    return e


def manuell_sammeln(pfade: list[Path], k: Konfig) -> Auswahl:
    """„Umwandeln …“ / Ziehen ins Fenster: Ordner (nur oberste Ebene) aufklappen, unpassende Dateien
    überspringen, bei PDF + CSV/XML das gleichnamige Gegenstück aus demselben Ordner dazunehmen."""
    aus = Auswahl()
    endungen = passende_endungen(k)
    gesehen: set[Path] = set()
    kandidaten: list[Path] = []
    for p in pfade:
        p = Path(p)
        if p.is_dir():
            kandidaten.extend(sorted(q for q in p.iterdir() if relevant(q)))
        elif p.is_file():
            kandidaten.append(p)
        else:
            aus.uebersprungen.append((p, "nicht gefunden"))
    zusatz: list[Path] = []
    if k.pdf_als_gegenstueck():
        for p in kandidaten:
            if p.suffix.lower() not in endungen:
                continue
            for q in p.parent.iterdir() if p.parent.is_dir() else ():
                if q != p and q.stem.lower() == p.stem.lower() and q.suffix.lower() in endungen and relevant(q):
                    if (q.suffix.lower() == ".pdf") != (p.suffix.lower() == ".pdf"):
                        zusatz.append(q)
    for p in kandidaten + zusatz:
        try:
            schl = p.resolve()
        except OSError:
            schl = p
        if schl in gesehen:
            continue
        gesehen.add(schl)
        suf = p.suffix.lower()
        if suf in NICHT_UNTERSTUETZT:
            aus.uebersprungen.append((p, "nicht unterstützt (Textdokument oder altes Excel .xls)"))
        elif suf not in endungen:
            aus.uebersprungen.append((p, "passt nicht zum eingestellten Eingang"))
        elif not relevant(p) or not lesbar(p):
            aus.uebersprungen.append((p, "nicht lesbar"))
        else:
            aus.dateien.append(p)
    return aus


def mehrfach_eingabe(k: Konfig) -> bool:
    """PDF + CSV oder PDF + XML: zu jedem Druck gehört eine Datendatei."""
    return k.pdf_als_gegenstueck() and k.gegenstueck_minuten > 0


def nach_gegenstueck(dateien: list[Path], k: Konfig, seit: dict[Path, float], jetzt: float
                     ) -> tuple[list[Path], list[Path]]:
    """-> (bereit, wartend). Bereit: Paare mit gleichem Namen (PDF + Daten) und alles, was schon länger als
    ``gegenstueck_minuten`` allein liegt. Ohne Mehrfach-Eingabe ist alles bereit."""
    if not mehrfach_eingabe(k):
        return list(dateien), []
    arten: dict[str, set[str]] = {}
    for p in dateien:
        suf = p.suffix.lower()
        art = "pdf" if suf == ".pdf" else "daten" if suf in DATEN_ENDUNGEN | TABELLEN_ENDUNGEN else "sonst"
        arten.setdefault(p.stem.lower(), set()).add(art)
    bereit, wartend = [], []
    for p in dateien:
        a = arten[p.stem.lower()]
        if {"pdf", "daten"} <= a or "sonst" in a or jetzt - seit.get(p, jetzt) >= k.gegenstueck_minuten * 60:
            bereit.append(p)
        else:
            wartend.append(p)
    return bereit, wartend


def frist_defekt(k: Konfig) -> float:
    """Sekunden, die eine leere/unlesbare, sonst unveränderte Datei als „wird noch geschrieben“ gilt
    (ab 1.0.0-rc3). Danach hält sie die übrigen Dateien nicht mehr auf."""
    return max(FRIST_DEFEKT_MIN, 10 * k.stabil_sekunden)


FRIST_DEFEKT_MIN = 60.0
UNLESBAR_BERICHT = "_unlesbar_fehler.txt"


def lesbar(p: Path) -> bool:
    try:
        with open(p, "rb") as f:
            f.read(1)
        return True
    except OSError:
        return False


class _Sammler(FileSystemEventHandler):
    def __init__(self):
        self.lock = threading.Lock()
        self.letztes = time.monotonic()
        self.neu = threading.Event()

    def on_any_event(self, event: FileSystemEvent) -> None:
        # nur Schreib-Ereignisse zählen; "opened"/"closed_no_write" entstehen auch durch unsere eigene Lesbarkeitsprüfung
        if event.is_directory or event.event_type not in ("created", "modified", "moved", "deleted", "closed"):
            return
        with self.lock:
            self.letztes = time.monotonic()
        self.neu.set()


class Waechter:
    def __init__(self, k: Konfig, polling: bool = False, bei_lauf=None, bei_fortschritt=None):
        self.k = k
        self.polling = polling
        self.bei_lauf = bei_lauf or (lambda lauf: None)
        self.bei_fortschritt = bei_fortschritt          # pipeline.Stand je Schritt (Fortschrittsanzeige)
        self.stopp = threading.Event()
        self._sperre = threading.Lock()        # Ein Lauf zur Zeit (Überwachung und „Jetzt einlesen“)
        self._stand: dict[Path, tuple[int, float, float]] = {}   # pfad -> (größe, mtime, seit)
        self.wartend: list[Path] = []          # warten auf ihr Gegenstück (PDF + CSV/XML)
        self.unlesbar: dict[Path, Path] = {}   # dauerhaft unlesbar -> Fehlerbericht (ab 1.0.0-rc3)
        self._leer_gemeldet: set[Path] = set()

    def _stabile_dateien(self) -> tuple[list[Path], bool]:
        """-> (stabile Dateien, alle_stabil).

        Leere oder unlesbare Dateien gelten bis ``frist_defekt`` als „wird noch geschrieben“ (halten den Stapel
        an). Danach: leer -> mit in den Lauf (Pipeline legt sie mit Grund nach „Fehler“); unlesbar -> bleibt
        liegen, Fehlerbericht, hält nichts mehr auf."""
        jetzt = time.monotonic()
        stabil, alle = [], True
        vorhanden = [p for p in self.k.eingang.iterdir() if relevant(p)]
        frist = frist_defekt(self.k)
        for p in vorhanden:
            try:
                st = p.stat()
            except OSError:
                continue
            alt = self._stand.get(p)
            if not alt or alt[:2] != (st.st_size, st.st_mtime):
                self._stand[p] = (st.st_size, st.st_mtime, jetzt)
                alle = False
                continue
            ruhe = jetzt - alt[2]
            if ruhe < self.k.stabil_sekunden:
                alle = False
                continue
            ok_lesbar = lesbar(p)
            if ok_lesbar:
                self._unlesbar_erledigt(p)
            if st.st_size > 0 and ok_lesbar:
                stabil.append(p)
            elif ruhe < frist:
                alle = False                      # vielleicht noch im Schreiben: kurz warten
            elif ok_lesbar:                       # leer (0 Byte) und seit der Frist unverändert
                if p not in self._leer_gemeldet:
                    self._leer_gemeldet.add(p)
                    log.warning("%s ist leer (0 Byte) – wird als fehlerhaft gemeldet, die übrigen Dateien "
                                "laufen weiter", p.name)
                stabil.append(p)
            else:
                self._unlesbar_melden(p, ruhe)
        for p in list(self._stand):
            if p not in vorhanden:
                del self._stand[p]
        for p in list(self.unlesbar):
            if p not in vorhanden:
                self._unlesbar_erledigt(p)
        self._leer_gemeldet &= set(vorhanden)
        return stabil, alle

    def _unlesbar_melden(self, p: Path, ruhe: float) -> None:
        """Einmal je Datei: Log-Warnung + Fehlerbericht im Fehlerordner (Prüfansicht/Statusleiste zählen ihn)."""
        if p in self.unlesbar:
            return
        grund = (f"{p.name} im Eingang lässt sich seit {int(ruhe)} Sekunden nicht lesen (gesperrt, noch geöffnet "
                 "oder keine Berechtigung). Die Datei bleibt im Eingang und wird verarbeitet, sobald sie lesbar "
                 "ist. Die übrigen Dateien laufen weiter.")
        log.warning("%s", grund)
        bericht = self.k.fehler / f"{p.name}{UNLESBAR_BERICHT}"
        try:
            self.k.fehler.mkdir(parents=True, exist_ok=True)
            bericht.write_text(f"{p.name}\n{grund}\n", encoding="utf-8")
        except OSError:
            log.exception("Fehlerbericht für %s nicht schreibbar", p.name)
        self.unlesbar[p] = bericht
        # Meldung wie nach einem Lauf (Toast bzw. CLI-Zeile) – nur wenn gerade kein Lauf die Anzeige nutzt;
        # der Fehlerbericht zählt ohnehin in Statusleiste und Prüfansicht
        if self._sperre.acquire(blocking=False):
            try:
                self.bei_lauf(Lauf(datei_fehler={str(p): grund}))
            except Exception:  # noqa: BLE001 – Anzeige darf die Überwachung nicht stoppen
                log.exception("Meldung für %s fehlgeschlagen", p.name)
            finally:
                self._sperre.release()

    def _unlesbar_erledigt(self, p: Path) -> None:
        """Wieder lesbar oder weg: der eigene Bericht ist überholt."""
        bericht = self.unlesbar.pop(p, None)
        if bericht is not None:
            bericht.unlink(missing_ok=True)

    def _bereit(self, stabil: list[Path]) -> list[Path]:
        seit = {p: v[2] for p, v in self._stand.items()}
        bereit, wartend = nach_gegenstueck(stabil, self.k, seit, time.monotonic())
        for p in wartend:
            if p not in self.wartend:
                log.info("%s wartet auf die Datei mit gleichem Namen (PDF bzw. CSV/XML), höchstens %g Minuten",
                         p.name, self.k.gegenstueck_minuten)
        for p in bereit:
            if p in self.wartend:
                log.info("%s: kein Gegenstück nach %g Minuten – wird allein verarbeitet (Paarung über die "
                         "Rechnungsnummer)", p.name, self.k.gegenstueck_minuten)
        self.wartend = wartend
        return bereit

    def einmal(self) -> Lauf | None:
        stabil, _ = self._stabile_dateien()
        return self._lauf(self._bereit(stabil))

    def jetzt(self) -> Lauf | None:
        """Alles, was im Eingang liegt und lesbar ist, sofort verarbeiten (ohne Ruhezeit abzuwarten)."""
        self.k.eingang.mkdir(parents=True, exist_ok=True)
        return self._lauf([p for p in self.k.eingang.iterdir() if relevant(p) and lesbar(p)])

    def manuell(self, dateien: list[Path]) -> Lauf | None:
        """Gewählte Dateien umwandeln (ab 1.0.0-rc2), auch bei ausgeschalteter Überwachung.

        Gleiche Strecke wie der Eingang (Profil, Pflicht- und Validierungsprüfung, Prüfansicht, Ausgang). Die
        Originale bleiben unangetastet: verarbeitet wird eine Kopie in einem Arbeitsordner im System-Temp, die
        wie eine Datei aus dem Eingang nach Erledigt/Zu prüfen/Fehler wandert. Dateien, die schon im Eingang
        liegen, werden wie bei „Jetzt einlesen“ direkt verarbeitet."""
        self.k.ordner_anlegen()
        try:
            eingang = self.k.eingang.resolve()
        except OSError:
            eingang = self.k.eingang
        arbeit = Path(tempfile.mkdtemp(prefix="fakturafalter-umwandeln-"))
        try:
            kopien: list[Path] = []
            ordner_nr: dict[Path, Path] = {}
            for p in dateien:
                p = Path(p)
                if p.resolve().parent == eingang:
                    kopien.append(p)
                    continue
                # je Herkunftsordner ein Unterordner: gleichnamige Dateien aus verschiedenen Ordnern stoßen
                # nicht zusammen, PDF und CSV/XML desselben Ordners bleiben beieinander (Paarung über den Namen)
                ziel_ordner = ordner_nr.setdefault(p.resolve().parent, arbeit / str(len(ordner_nr) + 1))
                ziel_ordner.mkdir(parents=True, exist_ok=True)
                ziel = ziel_ordner / p.name
                shutil.copy2(p, ziel)
                kopien.append(ziel)
            log.info("Umwandeln von Hand: %d Datei(en): %s", len(kopien), ", ".join(p.name for p in kopien))
            return self._lauf(kopien)
        finally:
            shutil.rmtree(arbeit, ignore_errors=True)

    def _lauf(self, dateien: list[Path]) -> Lauf | None:
        with self._sperre:
            dateien = [p for p in dateien if p.exists()]
            if not dateien:
                return None
            log.info("Verarbeite %d Datei(en): %s", len(dateien), ", ".join(p.name for p in dateien))
            if self.bei_fortschritt is None:
                lauf = verarbeiten(dateien, self.k)
            else:
                try:
                    lauf = verarbeiten(dateien, self.k, fortschritt=self.bei_fortschritt)
                except Exception:
                    self.bei_fortschritt(None)          # Anzeige beenden, Fehler geht wie bisher weiter
                    raise
            for p in dateien:
                self._stand.pop(p, None)
        self.bei_lauf(lauf)
        return lauf

    def starten(self) -> None:
        self.k.ordner_anlegen()
        sammler = _Sammler()
        obs = (PollingObserver(timeout=2) if self.polling else Observer())
        obs.schedule(sammler, str(self.k.eingang), recursive=False)
        obs.start()
        log.info("Überwache %s (Ausgang %s)", self.k.eingang, self.k.ausgang)
        try:
            while not self.stopp.is_set():
                sammler.neu.wait(timeout=1.0)
                sammler.neu.clear()
                stabil, alle = self._stabile_dateien()
                with sammler.lock:
                    ruhig = time.monotonic() - sammler.letztes >= self.k.paarung_sekunden
                bereit = self._bereit(stabil) if alle and ruhig else []
                if bereit:
                    try:
                        self._lauf(bereit)
                    except Exception:  # noqa: BLE001 – Dienst darf nicht sterben
                        log.exception("Lauf fehlgeschlagen")
        finally:
            obs.stop()
            obs.join()

    def anhalten(self) -> None:
        self.stopp.set()
