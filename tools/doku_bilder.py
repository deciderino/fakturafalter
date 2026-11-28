#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Oberflächen-Screenshots und GIFs für README und Handbuch. Nur erfundene Beispieldaten.

    PYTHONPATH=src QT_QPA_PLATFORM=offscreen python tools/doku_bilder.py
    xvfb-run -a -s '-screen 0 1600x1100x24' env PYTHONPATH=src QT_QPA_PLATFORM=xcb python tools/doku_bilder.py

Schreibt nach docs/bilder/ (Standard) oder --ziel. Keine echten Mandantendaten.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
import time
from datetime import date, datetime
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_LOGGING_RULES", "qt.qpa.*=false")

REPO = Path(__file__).resolve().parent.parent
BEISPIELE = REPO / "beispiele"
ZIEL_STD = REPO / "docs" / "bilder"
WERKZEUGE = REPO / "dist" / "Fakturafalter" / "werkzeuge"


def log(msg: str) -> None:
    print(msg, flush=True)


def warten(app, sek=0.25) -> None:
    ende = time.time() + sek
    while time.time() < ende:
        app.processEvents()
        time.sleep(0.02)


def speichern(w, pfad: Path, groesse: tuple[int, int] | None = None) -> Path:
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if groesse:
        w.resize(*groesse)
    w.show()
    w.raise_()
    w.activateWindow()
    warten(app, 0.35)
    if hasattr(w, "adjustSize") and groesse is None:
        pass
    pix = w.grab()
    pfad.parent.mkdir(parents=True, exist_ok=True)
    if not pix.save(str(pfad)):
        raise RuntimeError(f"Konnte {pfad} nicht speichern")
    log(f"  {pfad.name} {pix.width()}x{pix.height()} ({pfad.stat().st_size} B)")
    return pfad


def menue_darauf(fenster, menue, knopf, pfad: Path) -> Path:
    """Hauptfenster plus offenes Menü in ein Bild setzen."""
    from PySide6.QtCore import QPoint
    from PySide6.QtGui import QPainter, QPixmap
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    menue.popup(knopf.mapToGlobal(knopf.rect().bottomLeft()))
    warten(app, 0.3)
    grund = fenster.grab()
    mp = menue.grab()
    # Position des Knopfs relativ zum Fenster
    origin = fenster.mapToGlobal(QPoint(0, 0))
    kp = knopf.mapToGlobal(knopf.rect().bottomLeft())
    x, y = kp.x() - origin.x(), kp.y() - origin.y()
    aus = QPixmap(grund.size())
    aus.fill(grund.toImage().pixel(0, 0))
    p = QPainter(aus)
    p.drawPixmap(0, 0, grund)
    p.drawPixmap(max(0, x), max(0, y), mp)
    p.end()
    menue.hide()
    warten(app, 0.1)
    aus.save(str(pfad))
    log(f"  {pfad.name} (mit Menü) {aus.width()}x{aus.height()}")
    return pfad


def gif_bauen(frames: list[tuple[Path, int]], ziel: Path, breite: int = 1000) -> Path:
    from PIL import Image

    if not frames:
        raise ValueError("keine Frames")
    bilder = []
    dauern = []
    for pfad, ms in frames:
        im = Image.open(pfad).convert("RGB")
        if im.width != breite:
            h = max(1, round(im.height * breite / im.width))
            im = im.resize((breite, h), Image.Resampling.LANCZOS)
        bilder.append(im)
        dauern.append(ms)
    # gemeinsame Palette
    basis = bilder[0].convert("P", palette=Image.Palette.ADAPTIVE, colors=128)
    rest = [b.convert("P", palette=Image.Palette.ADAPTIVE, colors=128) for b in bilder[1:]]
    ziel.parent.mkdir(parents=True, exist_ok=True)
    basis.save(
        ziel,
        save_all=True,
        append_images=rest,
        duration=dauern,
        loop=0,
        optimize=True,
        disposal=2,
    )
    kb = ziel.stat().st_size
    log(f"GIF {ziel.name}: {len(frames)} Bilder, {kb} B ({kb/1024:.0f} KB)")
    if kb > 2_500_000:
        log(f"  WARNUNG: {ziel.name} über 2,5 MB")
    return ziel


def konfig_bauen(tmp: Path, thema: str) -> Path:
    import yaml

    cfg_dir = tmp / "cfg"
    if cfg_dir.exists():
        shutil.rmtree(cfg_dir)
    shutil.copytree(BEISPIELE, cfg_dir, ignore=shutil.ignore_patterns("laufzeit", "__pycache__"))
    lauf = tmp / "laufzeit"
    for n in ("eingang", "ausgang", "erledigt", "fehler", "pruefen", "Protokoll"):
        (lauf / n).mkdir(parents=True, exist_ok=True)
    p = cfg_dir / "konfiguration.yaml"
    d = yaml.safe_load(p.read_text(encoding="utf-8"))
    d["ordner"] = {
        n: str(lauf / n) for n in ("eingang", "ausgang", "erledigt", "fehler", "pruefen")
    }
    d["protokoll_ordner"] = str(lauf / "Protokoll")
    d.setdefault("optionen", {})["updatepruefung"] = False
    d["oberflaeche"] = {
        "sprache": "de",
        "thema": thema,
        "starthinweis_aus": True,
        "eingerichtet": True,
    }
    p.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return p


def protokoll_legen(k, heute: date) -> None:
    k.protokoll.mkdir(parents=True, exist_ok=True)
    zeilen = []
    for i, nr in enumerate(("RE-2026-0199", "RE-2026-0200", "RE-2026-0201"), start=1):
        zeit = datetime(heute.year, heute.month, heute.day, 11, 9).strftime("%Y-%m-%d %H:%M:%S")
        if i < 3:
            zeit = datetime(heute.year, heute.month, heute.day, 10, 15 + i).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        zeilen.append(
            "\t".join(
                [
                    zeit,
                    "ok",
                    nr,
                    f"{nr}_zugferd.pdf",
                    "",
                    "Beispiel Handel GmbH",
                    "218.25",
                    "gültig",
                    "",
                ]
            )
        )
    (k.protokoll / "protokoll.tsv").write_text("\n".join(zeilen) + "\n", encoding="utf-8")


def prueffall_legen(k) -> None:
    ziel = k.pruefen
    ziel.mkdir(parents=True, exist_ok=True)
    csv = Path(shutil.copy(BEISPIELE / "variante-b_wawi_cp1252.csv", ziel))
    pdf = Path(shutil.copy(BEISPIELE / "druckauftrag-wawi.pdf", ziel))
    d = {
        "nummer": "RE-2026-0102",
        "kaeufer": {"name": "Stadtverwaltung Musterhausen"},
        "summen": {"brutto": "218.25"},
        "hinweise": [
            {"stufe": "pruefen", "text": "CSV und Druck weichen ab: Nettosumme 183.40 ≠ 174.50"},
            {"stufe": "pruefen", "text": "CSV und Druck weichen ab: Umsatzsteuer 34.85 ≠ 33.16"},
            {"stufe": "pruefen", "text": "CSV und Druck weichen ab: Bruttosumme 218.25 ≠ 207.66"},
        ],
        "quelle": str(csv),
        "sicht_pdf": [str(pdf)],
    }
    (ziel / "RE-2026-0102.json").write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def haupt_machen(app, konfig_pfad, thema: str):
    from fakturafalter.gui import orte, texte, thema as thema_mod
    from fakturafalter.gui.hauptfenster import Hauptfenster
    from fakturafalter.konfig import lade_konfig
    from PySide6.QtWidgets import QApplication

    texte.sprache_setzen("de")
    thema_mod.anwenden(QApplication.instance(), thema)
    w = Hauptfenster(konfig_pfad, tray_erlaubt=False, auto_start=False)
    w._starthinweis_zu = True
    hinweis = getattr(w, "starthinweis", None)
    if hinweis is not None:
        hinweis.hide()
    # Start-Hinweis-Karte ausblenden, falls noch sichtbar
    for fr in w.findChildren(__import__("PySide6.QtWidgets", fromlist=["QFrame"]).QFrame):
        if fr.objectName() == "starthinweis":
            fr.hide()
    w._zustand("aktiv")
    w.aktualisieren()
    w.resize(1100, 620)
    w.show()
    warten(app, 0.4)
    return w


def suche_setzen(dlg, text: str) -> None:
    from fakturafalter.gui.feldsuche import FeldSuche

    getroffen = False
    for s in dlg.findChildren(FeldSuche):
        if s.isVisible() or not getroffen:
            s.suche.setText(text)
            s.suche.textChanged.emit(text)
            getroffen = True
    if not getroffen:
        log("  Suchfeld nicht gefunden")


def laufen(ziel: Path) -> None:
    if WERKZEUGE.exists():
        os.environ.setdefault("FAKTURAFALTER_WERKZEUGE", str(WERKZEUGE))

    sys.path.insert(0, str(REPO / "src"))

    from PySide6.QtWidgets import QApplication
    from fakturafalter.gui.app import anwendung
    from fakturafalter.gui import texte
    from fakturafalter.konfig import lade_konfig
    from fakturafalter.pipeline import Stand
    from fakturafalter.gui.datenassistent import CsvAssistent
    from fakturafalter.gui.einrichtung import Einrichtung
    from fakturafalter.gui.layouteditor import LayoutEditor
    from fakturafalter.gui.anlernen import AnlernAssistent, S_BEREICHE, S_DATEN, S_ABSENDER
    from fakturafalter.gui.pruefansicht import Pruefansicht
    from fakturafalter.konfig import partei_aus, zahlung_aus
    import yaml

    texte.sprache_setzen("de")
    app = anwendung(["doku_bilder"])

    tmp = Path(tempfile.mkdtemp(prefix="fakturafalter-doku-"))
    roh = tmp / "roh"
    roh.mkdir()
    log(f"Arbeitsordner {tmp}")

    konfig_pfad = konfig_bauen(tmp, "hell")
    k = lade_konfig(konfig_pfad)
    k.ordner_anlegen()
    protokoll_legen(k, date.today())
    prueffall_legen(k)

    # ------------------------------------------------------------------ Stills hell
    w = haupt_machen(app, konfig_pfad, "hell")
    speichern(w, roh / "hauptfenster.png", (1100, 620))

    # Fortschritt
    w._laeuft = True
    w.l_status.setText("Verarbeitung läuft")
    w.l_bereit.setText("")
    stand = Stand(
        schritt=4,
        nr=3,
        gesamt=12,
        datei="RE-2026-0042.pdf",
        eingabe="csv",
        anteil=0.42,
        werkzeug="KoSIT",
    )
    w.fortschritt.setzen(stand)
    warten(app, 0.3)
    speichern(w, roh / "fortschritt.png", (1100, 700))
    w.fortschritt.zuruecksetzen()
    w._laeuft = False
    w.aktualisieren()

    # Statusleisten-GIF-Frames
    frames_status: list[tuple[Path, int]] = []
    w._zustand("pausiert")
    w.aktualisieren()
    speichern(w, roh / "st-1-aus.png", (1100, 620))
    frames_status.append((roh / "st-1-aus.png", 1200))

    w._zustand("aktiv")
    w.aktualisieren()
    speichern(w, roh / "st-2-an.png", (1100, 620))
    frames_status.append((roh / "st-2-an.png", 1200))

    menue_darauf(w, w.m_umwandeln, w.b_umwandeln, roh / "st-3-menue.png")
    frames_status.append((roh / "st-3-menue.png", 1500))

    w.l_ablage.setText("Loslassen zum Umwandeln: 3 Dateien/Ordner")
    w._ablage_zeigen(True)
    warten(app, 0.2)
    speichern(w, roh / "st-4-ziehen.png", (1100, 620))
    frames_status.append((roh / "st-4-ziehen.png", 1500))
    w._ablage_zeigen(False)

    w._laeuft = True
    w.l_status.setText("Umwandeln läuft: 3 Datei(en)")
    w.l_bereit.setText("")
    for i, (schritt, anteil, werk, datei) in enumerate(
        (
            (0, 0.08, "", "rechnung-fiktiv.csv"),
            (1, 0.22, "", "rechnung-fiktiv.csv"),
            (2, 0.35, "", "RE-2026-0201"),
            (3, 0.48, "", "RE-2026-0201.pdf"),
            (4, 0.72, "KoSIT", "RE-2026-0201.pdf"),
            (5, 0.95, "", "RE-2026-0201.pdf"),
        ),
        start=5,
    ):
        w.fortschritt.setzen(
            Stand(
                schritt=schritt,
                nr=1,
                gesamt=3,
                datei=datei,
                eingabe="csv",
                anteil=anteil,
                werkzeug=werk,
            )
        )
        warten(app, 0.15)
        p = roh / f"st-{i}-schritt.png"
        speichern(w, p, (1100, 720))
        frames_status.append((p, 700))

    w.fortschritt.zuruecksetzen()
    w._laeuft = False
    w.aktualisieren()
    speichern(w, roh / "st-ende.png", (1100, 620))
    frames_status.append((roh / "st-ende.png", 1600))

    # Prüfen
    from fakturafalter.gui.pruefansicht import Pruefansicht

    pv = Pruefansicht(w)
    pv.resize(1100, 520)
    pv.show()
    pv.aktualisieren()
    warten(app, 0.4)
    speichern(pv, roh / "pruefen.png", (1100, 520))
    pv.close()

    # Einrichtung (Anzeige pfad fiktiv, keine Temp-Pfade in den Docs)
    ein = Einrichtung(w)
    ein.gehe(0)
    ein.einzeln.setChecked(False)
    ein.arbeitsordner.setText("/home/Beispiel/Fakturafalter")
    warten(app, 0.2)
    # falls ein Signal den Pfad zurücksetzt
    ein.arbeitsordner.setText("/home/Beispiel/Fakturafalter")
    warten(app, 0.2)
    speichern(ein, roh / "einrichtung.png", (1100, 640))
    ein.close()

    # ------------------------------------------------------------------ Layout-Editor
    import yaml
    from fakturafalter import layout as laymod

    layout_datei = BEISPIELE / "layout" / "layout-beispiel.yaml"
    roh_layout = yaml.safe_load(layout_datei.read_text(encoding="utf-8"))["layout"]
    # basis = beispiele/, damit layout/logo.png und Briefpapier gelten
    basis = BEISPIELE
    v = partei_aus(k.roh.get("absender") or {})
    # Anzeigename wie in der Vorlage
    profilname = "Musterwerk GmbH"
    ed = LayoutEditor(
        w,
        w.c,
        roh_layout,
        basis,
        profil=profilname,
        verkaeufer=v,
        zahlung=zahlung_aus(k.roh.get("zahlung") or {}, kontoinhaber=v.name),
        spalten=["Bauleiter"],
    )
    ed.resize(1100, 750)
    ed.show()
    warten(app, 0.8)
    try:
        ed.neu_zeichnen()
    except Exception as e:  # noqa: BLE001
        log(f"  Vorschau: {e}")
    warten(app, 0.8)
    from PySide6.QtWidgets import QListWidget
    for lst in ed.findChildren(QListWidget):
        for i in range(lst.count()):
            if "Rechnungskopf" in (lst.item(i).text() or ""):
                lst.setCurrentRow(i)
                lst.itemClicked.emit(lst.item(i)) if hasattr(lst, "itemClicked") else None
                break
    warten(app, 0.4)
    try:
        ed.neu_zeichnen()
    except Exception:
        pass
    warten(app, 0.4)
    speichern(ed, roh / "layouteditor.png", (1100, 750))

    frames_layout: list[tuple[Path, int]] = [(roh / "layouteditor.png", 1400)]
    # Briefpapier-Dialog
    try:
        dlg_bp = ed.briefpapier_dialog("seite1")
        warten(app, 0.4)
        speichern(dlg_bp, roh / "ly-briefpapier.png")
        # Dialog über Editor: Editor + Dialog als separates Bild des Dialogs reicht als Frame
        frames_layout.append((roh / "ly-briefpapier.png", 1800))
        dlg_bp.close()
        warten(app, 0.2)
    except Exception as e:  # noqa: BLE001
        log(f"  Briefpapier-Dialog: {e}")

    # Textfeld + Platzhalter
    try:
        ed.feld_hinzufuegen("text")
        warten(app, 0.5)
        try:
            ed.neu_zeichnen()
        except Exception:
            pass
        warten(app, 0.4)
        speichern(ed, roh / "ly-textfeld.png", (1100, 750))
        frames_layout.append((roh / "ly-textfeld.png", 1200))
        menue_darauf(ed, ed.platzhalter_menue(), ed.b_platzhalter, roh / "ly-platzhalter.png")
        frames_layout.append((roh / "ly-platzhalter.png", 1200))
        # Menü zusätzlich allein, falls das Darüberlegen offscreen fehlschlägt
        m = ed.platzhalter_menue()
        m.popup(ed.b_platzhalter.mapToGlobal(ed.b_platzhalter.rect().bottomLeft()))
        warten(app, 0.3)
        mp = roh / "ly-platzhalter-menue.png"
        if m.grab().save(str(mp)) and mp.stat().st_size > 500:
            log(f"  {mp.name} {m.width()}x{m.height()}")
            frames_layout.append((mp, 1800))
        m.hide()
    except Exception as e:  # noqa: BLE001
        log(f"  Platzhalter: {e}")

    # Pflichtprüfung sichtbar lassen (Standbild reicht, Editor zeigt Kasten in der Fußzeile)
    speichern(ed, roh / "ly-ende.png", (1100, 750))
    frames_layout.append((roh / "ly-ende.png", 1400))
    ed.close()

    # ------------------------------------------------------------------ CSV-Assistent
    frames_csv: list[tuple[Path, int]] = []
    csv_bt = BEISPIELE / "rc2" / "rechnungen-bt-koepfe-fiktiv.csv"
    ass = CsvAssistent(w, w)
    ass.resize(1100, 720)
    ass.show()
    warten(app, 0.3)
    ass.datei_setzen(csv_bt)
    warten(app, 0.5)
    speichern(ass, roh / "csv-0-datei.png", (1100, 720))
    frames_csv.append((roh / "csv-0-datei.png", 1400))
    try:
        ass.gehe(1)
        warten(app, 0.4)
        speichern(ass, roh / "csv-1-format.png", (1100, 720))
        frames_csv.append((roh / "csv-1-format.png", 1400))
    except Exception as e:  # noqa: BLE001
        log(f"  CSV Format: {e}")
    # Vorschau / Zuordnung
    for i in range(2, 5):
        try:
            ass.gehe(i)
            warten(app, 0.45)
            p = roh / f"csv-{i}.png"
            speichern(ass, p, (1100, 720))
            frames_csv.append((p, 1200))
            if i == 2:
                suche_setzen(ass, "Käufer")
                warten(app, 0.3)
                speichern(ass, roh / "csv-suche.png", (1100, 720))
                frames_csv.append((roh / "csv-suche.png", 1600))
        except Exception as e:  # noqa: BLE001
            log(f"  CSV Schritt {i}: {e}")
            break
    # Excel-Datei
    try:
        xlsx = BEISPIELE / "rc2" / "rechnungen-export-fiktiv.xlsx"
        if xlsx.exists():
            ass.datei_setzen(xlsx)
            warten(app, 0.5)
            ass.gehe(1)
            warten(app, 0.4)
            speichern(ass, roh / "csv-excel.png", (1100, 720))
            frames_csv.append((roh / "csv-excel.png", 1600))
    except Exception as e:  # noqa: BLE001
        log(f"  CSV Excel: {e}")
    ass.close()

    # ------------------------------------------------------------------ PDF-Anlernen
    frames_pdf: list[tuple[Path, int]] = []
    # fiktive Industrie-PDF
    pdfs = sorted((BEISPIELE / "industrie" / "eingang").glob("*.pdf")) if (BEISPIELE / "industrie" / "eingang").exists() else []
    if not pdfs:
        pdfs = list(BEISPIELE.glob("**/NB-26-1001.pdf")) + list((BEISPIELE / "industrie").rglob("*.pdf"))
    if not pdfs:
        # Fallback: Druck-PDF
        pdfs = [BEISPIELE / "druckauftrag-wawi.pdf"]
    anlern_pdf = Path(shutil.copy(pdfs[0], tmp / pdfs[0].name))
    log(f"Anlernen mit {anlern_pdf.name}")
    try:
        an = AnlernAssistent(w, k, konfig_pfad, [anlern_pdf], w.c, bereiche_zuerst=True)
        an.resize(1100, 750)
        an.show()
        warten(app, 1.2)
        an.schritt_setzen(S_BEREICHE)
        warten(app, 0.6)
        speichern(an, roh / "pdf-bereiche.png", (1100, 750))
        frames_pdf.append((roh / "pdf-bereiche.png", 1400))
        try:
            an.schritt_setzen(S_ABSENDER)
            warten(app, 0.5)
            speichern(an, roh / "pdf-absender.png", (1100, 750))
            frames_pdf.append((roh / "pdf-absender.png", 1200))
        except Exception as e:
            log(f"  Anlernen Absender: {e}")
        an.schritt_setzen(S_DATEN)
        warten(app, 0.8)
        from PySide6.QtWidgets import QPushButton
        geklickt = 0
        for b in an.findChildren(QPushButton):
            if (b.text() or "") == "Passt" and b.isEnabled() and b.isVisible():
                b.click()
                geklickt += 1
                if geklickt >= 4:
                    break
        warten(app, 0.4)
        speichern(an, roh / "anlernen.png", (1100, 750))
        frames_pdf.append((roh / "anlernen.png", 1800))
        speichern(an, roh / "pdf-daten.png", (1100, 750))
        an.close()
    except Exception as e:  # noqa: BLE001
        log(f"  Anlern-Assistent fehlgeschlagen: {e}")
        import traceback
        traceback.print_exc()

    # ------------------------------------------------------------------ Dunkles Hauptfenster (genau eines)
    w.close()
    warten(app, 0.2)
    konfig_d = konfig_bauen(tmp / "dunkel", "dunkel")
    k_d = lade_konfig(konfig_d)
    k_d.ordner_anlegen()
    protokoll_legen(k_d, date.today())
    prueffall_legen(k_d)
    wd = haupt_machen(app, konfig_d, "dunkel")
    speichern(wd, roh / "hauptfenster-dunkel.png", (1100, 620))
    wd.close()

    # ------------------------------------------------------------------ nach docs/bilder kopieren + GIFs
    ziel.mkdir(parents=True, exist_ok=True)
    stills = [
        "hauptfenster.png",
        "hauptfenster-dunkel.png",
        "fortschritt.png",
        "pruefen.png",
        "einrichtung.png",
        "layouteditor.png",
        "anlernen.png",
    ]
    for n in stills:
        src = roh / n
        if src.exists():
            shutil.copy2(src, ziel / n)
            log(f"Still → {ziel / n}")
        else:
            log(f"FEHLT Still {n}")

    if frames_status:
        gif_bauen(frames_status, ziel / "statusleiste.gif")
    if frames_layout:
        gif_bauen(frames_layout, ziel / "layouteditor.gif")
    if frames_csv:
        gif_bauen(frames_csv, ziel / "assistent-csv.gif")
    if frames_pdf:
        gif_bauen(frames_pdf, ziel / "assistent-pdf.gif")

    log(f"Rohframes in {roh}")
    log("fertig")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ziel", type=Path, default=ZIEL_STD)
    args = ap.parse_args()
    try:
        laufen(args.ziel)
    except Exception:
        import traceback
        traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
