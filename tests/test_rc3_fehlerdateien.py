# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""1.0.0-rc3 Block 1: leere/unlesbare/beschädigte Eingangsdateien.

- Eine leere (0 Byte) oder dauerhaft unlesbare Datei hält die Überwachung nicht mehr dauerhaft an (rc2: Stopp
  ohne Meldung, solange die Datei im Eingang lag).
- Leere Datei: klare Meldung „Die Datei ist leer (0 Byte)“, Datei nach „Fehler“ – die übrigen laufen weiter.
- Beschädigte .xlsx/.ods: „Tabelle nicht lesbar …“ statt „Kein passendes CSV-Profil gefunden“.
Nur fiktive Daten."""

import shutil
import threading
import time
from pathlib import Path

import yaml

from fakturafalter import pipeline, ueberwachung
from fakturafalter.ueberwachung import Waechter

BEISPIELE = Path(__file__).resolve().parent.parent / "beispiele"
GUT = BEISPIELE / "fakturafalter-standard-minimal.csv"
XLSX = BEISPIELE / "rc2" / "rechnungen-export-fiktiv.xlsx"


class Uhr:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def _mit_excel(k):
    k.csv_profile.append(yaml.safe_load((BEISPIELE / "rc2" / "profil-rc2-excel.yaml").read_text(encoding="utf-8")))
    k.nachpruefen = False
    return k


# ------------------------------------------------------------------ Pipeline: klare Meldungen
def test_leere_dateien_klare_meldung(konfig):
    _mit_excel(konfig)
    shutil.copy(GUT, konfig.eingang / "gut.csv")
    for n in ("leer.csv", "leer.xlsx", "leer.ods", "leer.xml", "leer.txt"):
        (konfig.eingang / n).write_bytes(b"")
    lauf = pipeline.verarbeiten(sorted(konfig.eingang.iterdir()), konfig)
    assert {Path(d).name: g for d, g in lauf.datei_fehler.items()} == {
        n: pipeline.LEER_TEXT for n in ("leer.csv", "leer.xlsx", "leer.ods", "leer.xml", "leer.txt")
    }
    assert [e.status for e in lauf.ergebnisse] == ["ok", "ok"]          # gute Datei unberührt
    assert not list(konfig.eingang.iterdir())
    assert "leer (0 Byte)" in (konfig.fehler / "leer.csv_fehler.txt").read_text(encoding="utf-8")


def test_leere_pdf_klare_meldung(konfig):
    konfig.modus = "nur_pdf"
    (konfig.eingang / "leer.pdf").write_bytes(b"")
    lauf = pipeline.verarbeiten(sorted(konfig.eingang.iterdir()), konfig)
    assert [g for g in lauf.datei_fehler.values()] == [pipeline.LEER_TEXT]


def test_kaputte_tabelle_klare_meldung(konfig):
    _mit_excel(konfig)
    x = XLSX.read_bytes()
    (konfig.eingang / "defekt.xlsx").write_bytes(b"das ist keine xlsx-datei")
    (konfig.eingang / "abgeschnitten.xlsx").write_bytes(x[: len(x) // 2])
    (konfig.eingang / "kaputt.ods").write_bytes(b"PK\x03\x04kaputt")
    lauf = pipeline.verarbeiten(sorted(konfig.eingang.iterdir()), konfig)
    gruende = {Path(d).name: g for d, g in lauf.datei_fehler.items()}
    assert set(gruende) == {"defekt.xlsx", "abgeschnitten.xlsx", "kaputt.ods"}
    for n, g in gruende.items():
        assert g.startswith("Tabelle nicht lesbar: "), (n, g)
        assert "Kein passendes CSV-Profil" not in g
        assert "neu speichern" in g


def test_lesbare_tabelle_ohne_profil_bleibt_kein_profil(konfig):
    """Eine heile Mappe ohne passendes Profil meldet weiterhin „Kein passendes CSV-Profil gefunden“."""
    konfig.nachpruefen = False
    shutil.copy(XLSX, konfig.eingang / "fremd.xlsx")
    lauf = pipeline.verarbeiten(sorted(konfig.eingang.iterdir()), konfig)
    assert list(lauf.datei_fehler.values()) == ["Kein passendes CSV-Profil gefunden"]


# ------------------------------------------------------------------ Überwachung
def _waechter(k, monkeypatch, uhr):
    monkeypatch.setattr(ueberwachung.time, "monotonic", uhr)
    k.stabil_sekunden, k.paarung_sekunden, k.gegenstueck_minuten = 2.0, 0.0, 0
    k.nachpruefen = False
    gemeldet = []
    return Waechter(k, bei_lauf=gemeldet.append), gemeldet


def test_frist_begrenzt():
    k = type("K", (), {"stabil_sekunden": 2.0})()
    assert ueberwachung.frist_defekt(k) == ueberwachung.FRIST_DEFEKT_MIN == 60.0
    k.stabil_sekunden = 30.0
    assert ueberwachung.frist_defekt(k) == 300.0


def test_leere_datei_haelt_nur_bis_zur_frist(konfig, monkeypatch):
    uhr = Uhr()
    w, gemeldet = _waechter(konfig, monkeypatch, uhr)
    shutil.copy(GUT, konfig.eingang / "gut.csv")
    (konfig.eingang / "leer.csv").write_bytes(b"")
    assert w._stabile_dateien() == ([], False)                 # erster Blick
    uhr.t += 3
    stabil, alle = w._stabile_dateien()                       # leer: könnte noch geschrieben werden
    assert [p.name for p in stabil] == ["gut.csv"] and alle is False
    uhr.t += ueberwachung.FRIST_DEFEKT_MIN
    stabil, alle = w._stabile_dateien()                       # Frist vorbei: hält nichts mehr auf
    assert sorted(p.name for p in stabil) == ["gut.csv", "leer.csv"] and alle is True
    lauf = w._lauf(w._bereit(stabil))
    assert [e.status for e in lauf.ergebnisse] == ["ok", "ok"]
    assert [Path(d).name for d in lauf.datei_fehler] == ["leer.csv"]
    assert (konfig.fehler / "leer.csv").exists() and not list(konfig.eingang.iterdir())
    assert gemeldet == [lauf]


def test_leere_datei_die_noch_waechst_wird_normal_verarbeitet(konfig, monkeypatch):
    """Export legt erst eine 0-Byte-Datei an und schreibt dann: kein Fehler, normale Verarbeitung."""
    uhr = Uhr()
    w, _ = _waechter(konfig, monkeypatch, uhr)
    ziel = konfig.eingang / "spaet.csv"
    ziel.write_bytes(b"")
    w._stabile_dateien()
    uhr.t += 30
    assert w._stabile_dateien() == ([], False)
    ziel.write_bytes(GUT.read_bytes())
    w._stabile_dateien()                                      # Änderung gesehen: Uhr beginnt neu
    uhr.t += 3
    stabil, alle = w._stabile_dateien()
    assert [p.name for p in stabil] == ["spaet.csv"] and alle
    lauf = w._lauf(w._bereit(stabil))
    assert [e.status for e in lauf.ergebnisse] == ["ok", "ok"] and not lauf.datei_fehler


def test_unlesbare_datei_bericht_und_rest_laeuft(konfig, monkeypatch):
    uhr = Uhr()
    w, gemeldet = _waechter(konfig, monkeypatch, uhr)
    shutil.copy(GUT, konfig.eingang / "gut.csv")
    gesperrt = konfig.eingang / "gesperrt.csv"
    gesperrt.write_bytes(GUT.read_bytes().replace(b"RE-2026-100", b"RE-2026-900"))
    zu = {gesperrt}
    echt = ueberwachung.lesbar
    monkeypatch.setattr(ueberwachung, "lesbar", lambda p: p not in zu and echt(p))
    w._stabile_dateien()
    uhr.t += 3
    assert [p.name for p in w._stabile_dateien()[0]] == ["gut.csv"]
    uhr.t += ueberwachung.FRIST_DEFEKT_MIN
    stabil, alle = w._stabile_dateien()
    assert [p.name for p in stabil] == ["gut.csv"] and alle is True   # hält nicht mehr auf
    bericht = konfig.fehler / f"gesperrt.csv{ueberwachung.UNLESBAR_BERICHT}"
    assert "nicht lesen" in bericht.read_text(encoding="utf-8")
    assert len(gemeldet) == 1 and [Path(d).name for d in gemeldet[0].datei_fehler] == ["gesperrt.csv"]
    w._lauf(w._bereit(stabil))
    assert [p.name for p in konfig.eingang.iterdir()] == ["gesperrt.csv"]   # bleibt liegen
    uhr.t += 5
    w._stabile_dateien()
    assert len(gemeldet) == 2                                  # nur einmal gemeldet (2. = der Lauf)
    zu.clear()                                                 # wieder lesbar: Bericht weg, wird verarbeitet
    stabil, alle = w._stabile_dateien()
    assert [p.name for p in stabil] == ["gesperrt.csv"] and alle and not bericht.exists()
    lauf = w._lauf(w._bereit(stabil))
    assert [e.status for e in lauf.ergebnisse] == ["ok", "ok"]


def test_unlesbare_datei_entfernt_bericht_weg(konfig, monkeypatch):
    uhr = Uhr()
    w, _ = _waechter(konfig, monkeypatch, uhr)
    p = konfig.eingang / "gesperrt.csv"
    p.write_bytes(b"x")
    monkeypatch.setattr(ueberwachung, "lesbar", lambda q: False)
    w._stabile_dateien()
    uhr.t += ueberwachung.FRIST_DEFEKT_MIN + 1
    w._stabile_dateien()
    bericht = konfig.fehler / f"gesperrt.csv{ueberwachung.UNLESBAR_BERICHT}"
    assert bericht.exists()
    p.unlink()
    w._stabile_dateien()
    assert not bericht.exists() and not w.unlesbar


def test_ueberwachung_echt_leere_datei_blockiert_nicht(konfig, monkeypatch):
    """Wie im rc2-Befund (Thread, echte Zeit): gute Datei wird verarbeitet, leere landet in „Fehler“."""
    monkeypatch.setattr(ueberwachung, "FRIST_DEFEKT_MIN", 1.0)
    konfig.stabil_sekunden, konfig.paarung_sekunden, konfig.gegenstueck_minuten = 0.1, 0.2, 0
    konfig.nachpruefen = False
    shutil.copy(GUT, konfig.eingang / "gut.csv")
    (konfig.eingang / "leer.csv").write_bytes(b"")
    laeufe = []
    w = Waechter(konfig, polling=True, bei_lauf=laeufe.append)
    t = threading.Thread(target=w.starten, daemon=True)
    t.start()
    try:
        ende = time.monotonic() + 20
        while time.monotonic() < ende and list(konfig.eingang.iterdir()):
            time.sleep(0.2)
    finally:
        w.anhalten()
        t.join(timeout=10)
    assert not list(konfig.eingang.iterdir())
    assert (konfig.fehler / "leer.csv").exists()
    assert sorted(p.name for p in konfig.erledigt.iterdir()) == ["gut.csv"]
    alle = [e.status for lauf in laeufe for e in lauf.ergebnisse]
    assert alle == ["ok", "ok"]
