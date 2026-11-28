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
    # eine gemeinsame Palette über alle Frames (weniger Flackern, kleinere Datei)
    w0, h0 = bilder[0].size
    proben = [im.resize((max(1, w0 // 4), max(1, h0 // 4)), Image.Resampling.BOX) for im in bilder]
    mosaik = Image.new("RGB", (proben[0].width, sum(s.height for s in proben)))
    y = 0
    for s in proben:
        mosaik.paste(s, (0, y))
        y += s.height
    pal = mosaik.quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    basis = bilder[0].quantize(palette=pal, dither=Image.Dither.NONE)
    rest = [b.quantize(palette=pal, dither=Image.Dither.NONE) for b in bilder[1:]]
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
    log(f"GIF {ziel.name}: {len(frames)} Bilder, {kb} B ({kb/1024:.0f} KB) vor Optimierung")
    gifsicle = shutil.which("gifsicle")
    if gifsicle:
        import subprocess
        tmp = ziel.with_name(ziel.stem + "-opt.gif")
        r = subprocess.run(
            [gifsicle, "-O3", "--no-extensions", "--colors", "128", "-o", str(tmp), str(ziel)],
            capture_output=True,
            text=True,
        )
        if r.returncode == 0 and tmp.exists():
            tmp.replace(ziel)
            kb = ziel.stat().st_size
            log(f"GIF {ziel.name}: nach gifsicle {kb} B ({kb/1024:.0f} KB)")
        else:
            log(f"  gifsicle: {r.returncode} {r.stderr[-200:] if r.stderr else ''}")
            if tmp.exists():
                tmp.unlink()
    if kb > 2_500_000:
        log(f"  WARNUNG: {ziel.name} über 2,5 MB")
    return ziel


def tween(a: float, b: float, n: int) -> list[float]:
    if n <= 1:
        return [b]
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def zeiger_auf(pix, x: int, y: int, form: str = "pfeil"):
    """Klassischen Mauszeiger auf ein gegriffenes Fensterbild malen."""
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtGui import QBrush, QColor, QPainter, QPen, QPolygon, QPixmap

    aus = QPixmap(pix)
    dpr = aus.devicePixelRatio() or 1.0
    p = QPainter(aus)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.translate(float(x) * dpr, float(y) * dpr)
    p.scale(dpr, dpr)

    def pfeil(dx: int, dy: int, fill: str, rand: str, alpha: int = 255) -> None:
        p.save()
        p.translate(dx, dy)
        c_fill = QColor(fill)
        c_fill.setAlpha(alpha)
        c_rand = QColor(rand)
        c_rand.setAlpha(alpha)
        p.setPen(QPen(c_rand, 1.4))
        p.setBrush(QBrush(c_fill))
        if form in ("pfeil", "hand"):
            poly = QPolygon(
                [
                    QPoint(0, 0),
                    QPoint(0, 22),
                    QPoint(6, 17),
                    QPoint(10, 28),
                    QPoint(14, 26),
                    QPoint(9, 16),
                    QPoint(18, 16),
                ]
            )
            p.drawPolygon(poly)
        elif form == "sizeall":
            # Vier-Wege-Pfeil, Hotspot in der Mitte
            p.translate(-11, -11)
            p.drawPolygon(
                QPolygon(
                    [
                        QPoint(11, 0),
                        QPoint(15, 5),
                        QPoint(13, 5),
                        QPoint(13, 8),
                        QPoint(16, 8),
                        QPoint(16, 6),
                        QPoint(21, 11),
                        QPoint(16, 16),
                        QPoint(16, 14),
                        QPoint(13, 14),
                        QPoint(13, 17),
                        QPoint(15, 17),
                        QPoint(11, 22),
                        QPoint(7, 17),
                        QPoint(9, 17),
                        QPoint(9, 14),
                        QPoint(6, 14),
                        QPoint(6, 16),
                        QPoint(1, 11),
                        QPoint(6, 6),
                        QPoint(6, 8),
                        QPoint(9, 8),
                        QPoint(9, 5),
                        QPoint(7, 5),
                    ]
                )
            )
        elif form == "sizefdiag":
            p.translate(-10, -10)
            p.drawPolygon(
                QPolygon(
                    [
                        QPoint(0, 0),
                        QPoint(8, 0),
                        QPoint(6, 2),
                        QPoint(17, 13),
                        QPoint(19, 11),
                        QPoint(19, 19),
                        QPoint(11, 19),
                        QPoint(13, 17),
                        QPoint(2, 6),
                        QPoint(0, 8),
                    ]
                )
            )
        else:
            poly = QPolygon(
                [
                    QPoint(0, 0),
                    QPoint(0, 22),
                    QPoint(6, 17),
                    QPoint(10, 28),
                    QPoint(14, 26),
                    QPoint(9, 16),
                    QPoint(18, 16),
                ]
            )
            p.drawPolygon(poly)
        p.restore()

    # leichter Schatten, dann weißer Zeiger mit dunklem Rand
    if form == "sizeall":
        pfeil(2, 3, "#000000", "#000000", 80)
        pfeil(0, 0, "#ffffff", "#111111")
    elif form == "sizefdiag":
        pfeil(2, 3, "#000000", "#000000", 80)
        pfeil(0, 0, "#ffffff", "#111111")
    else:
        pfeil(2, 3, "#000000", "#000000", 80)
        pfeil(0, 0, "#ffffff", "#111111")
    p.end()
    return aus


def greifen(w, pfad: Path, zeiger: tuple[int, int] | None = None, form: str = "pfeil") -> Path:
    """Fenster greifen, optional mit gezeichnetem Mauszeiger, ohne langes Warten."""
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app:
        app.processEvents()
    pix = w.grab()
    if zeiger is not None:
        pix = zeiger_auf(pix, int(zeiger[0]), int(zeiger[1]), form)
    pfad.parent.mkdir(parents=True, exist_ok=True)
    if not pix.save(str(pfad)):
        raise RuntimeError(f"Konnte {pfad} nicht speichern")
    return pfad


def fenster_punkt(fenster, widget, x=None, y=None):
    from PySide6.QtCore import QPoint

    if x is None:
        pt = widget.rect().center()
    else:
        pt = QPoint(int(x), int(y))
    return widget.mapTo(fenster, pt)


def item_punkt(editor, item, lx=None, ly=None):
    from PySide6.QtCore import QPointF

    r = item.rect()
    local = r.center() if lx is None else QPointF(float(lx), float(ly))
    sc = item.mapToScene(local)
    vp = editor.ansicht.mapFromScene(sc)
    return editor.ansicht.mapTo(editor, vp)


def zeile_punkt(dlg, tabelle, nr: int, spalte: int = 1):
    """1-basierte Zeilennummer → Punkt im Dialog."""
    idx = tabelle.model().index(max(0, nr - 1), spalte)
    tabelle.scrollTo(idx)
    r = tabelle.visualRect(idx)
    return tabelle.viewport().mapTo(dlg, r.center())


def markieren_zeilen(tabelle, anfang: int, ende: int) -> None:
    from PySide6.QtCore import QItemSelectionModel, Qt
    from PySide6.QtWidgets import QAbstractItemView, QTableWidgetItem

    if tabelle.columnCount() <= 0 or tabelle.rowCount() <= 0:
        return
    # MultiSelection + selectRow macht den aufgezogenen Bereich sichtbar
    tabelle.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
    tabelle.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    tabelle.clearSelection()
    for r in range(anfang - 1, ende):
        tabelle.selectRow(r)
        # zusätzlich die Zeilennummer-Zelle betonen
        it = tabelle.item(r, 0)
        if it is not None:
            it.setSelected(True)
    tabelle.setCurrentCell(ende - 1, min(1, tabelle.columnCount() - 1))
    tabelle.scrollTo(tabelle.model().index(ende - 1, 1))


def legend_kasten(legende, typ: str):
    from PySide6.QtWidgets import QLabel

    such = {"kopf": "Kopf", "positionen": "Positionen", "summen": "Summen"}.get(typ, typ)
    for lab in legende.findChildren(QLabel):
        if such in (lab.text() or ""):
            return lab.parent() or lab
    return legende


def frames_layout_bewegen(app, ed, roh: Path) -> list[tuple[Path, int]]:
    """Nur Textfeld verschieben und in der Größe anpassen, mit Zwischenframes und Zeiger."""
    from fakturafalter.gui.layouteditor import BlockItem, S

    items = [
        it
        for it in ed.szene.items()
        if isinstance(it, BlockItem) and getattr(it.e, "art", "") == "text"
    ]
    if not items:
        ed.feld_hinzufuegen("text")
        warten(app, 0.35)
        try:
            ed.neu_zeichnen()
        except Exception:
            pass
        items = [
            it
            for it in ed.szene.items()
            if isinstance(it, BlockItem) and getattr(it.e, "art", "") == "text"
        ]
    if not items:
        raise RuntimeError("kein Textfeld im Layout-Editor")
    item = items[0]
    for it in items:
        if (it.e.text or "").startswith("Vielen Dank"):
            item = it
            break
    ed.szene.clearSelection()
    item.setSelected(True)
    try:
        item.setFocus()
    except Exception:
        pass
    try:
        ed.auswahl_geaendert()
        ed.werte_zeigen(live=True)
    except Exception:
        pass
    warten(app, 0.25)
    # Ziel: deutlich nach rechts unten, dann größer
    from fakturafalter import layout as laymod

    x0, y0 = float(item.e.x), float(item.e.y)
    b0, h0 = float(item.e.breite), float(item.e.hoehe)
    b1, h1 = max(b0 + 45.0, 125.0), max(h0 + 14.0, 28.0)
    # Nach rechts und nach oben, damit der Zug auf der Seite bleibt und gut sichtbar ist
    x1 = min(laymod.SEITE_B - b1 - 4.0, x0 + 40.0)
    y1 = max(20.0, y0 - 50.0)
    if y1 + h1 > laymod.SEITE_H - 6.0:
        y1 = max(8.0, laymod.SEITE_H - 6.0 - h1)
    log(f"  Textfeld von ({x0:.1f},{y0:.1f} {b0:.1f}x{h0:.1f}) nach ({x1:.1f},{y1:.1f} {b1:.1f}x{h1:.1f})")

    frames: list[tuple[Path, int]] = []
    n = 0

    def frame(name: str, z, form: str, ms: int) -> None:
        nonlocal n
        n += 1
        pfad = roh / f"ly-{n:02d}-{name}.png"
        greifen(ed, pfad, z, form)
        frames.append((pfad, ms))

    def zentrum():
        p = item_punkt(ed, item)
        return (p.x(), p.y())

    def ecke_ru():
        r = item.rect()
        p = item_punkt(ed, item, r.right(), r.bottom())
        return (p.x(), p.y())

    z0 = zentrum()
    # Zeiger läuft auf das Feld zu
    ax, ay = z0[0] - 90, z0[1] - 50
    for i, (x, y) in enumerate(zip(tween(ax, z0[0], 8), tween(ay, z0[1], 8))):
        ms = 900 if i == 0 else (80 if i < 7 else 400)
        frame("anfahrt", (int(x), int(y)), "pfeil", ms)

    # Verschieben nach rechts unten
    schritte = 12
    for i, (x, y) in enumerate(zip(tween(x0, x1, schritte), tween(y0, y1, schritte))):
        ed._laden = True
        item.e.x, item.e.y = x, y
        item.aus_element()
        ed._laden = False
        try:
            ed.werte_zeigen(live=True)
        except Exception:
            pass
        if i == 0 or i == schritte - 1 or i % 2 == 0:
            try:
                ed.neu_zeichnen()
            except Exception:
                pass
        z = zentrum()
        ms = 80 if i < schritte - 1 else 700
        frame("zug", z, "sizeall", ms)

    # Zeiger zur unteren rechten Ecke
    zc = zentrum()
    zr = ecke_ru()
    for i, (x, y) in enumerate(zip(tween(zc[0], zr[0], 6), tween(zc[1], zr[1], 6))):
        frame("zur-ecke", (int(x), int(y)), "pfeil" if i < 3 else "sizefdiag", 80 if i < 5 else 350)

    # Größe anpassen
    schritte = 10
    for i, (b, h) in enumerate(zip(tween(b0, b1, schritte), tween(h0, h1, schritte))):
        item.prepareGeometryChange()
        item.e.breite, item.e.hoehe = b, h
        item.aus_element()
        try:
            ed.werte_zeigen(live=True)
        except Exception:
            pass
        if i == 0 or i == schritte - 1 or i % 2 == 0:
            try:
                ed.neu_zeichnen()
            except Exception:
                pass
        z = ecke_ru()
        ms = 80 if i < schritte - 1 else 1100
        frame("groesse", z, "sizefdiag", ms)

    log(f"  Layout-GIF: {len(frames)} Frames")
    return frames


def frames_csv_bloecke(app, ass, roh: Path) -> list[tuple[Path, int]]:
    """Zeilen als Blöcke markieren und den Blockarten zuordnen."""
    from PySide6.QtWidgets import QComboBox

    csv = BEISPIELE / "beispiel-bloecke-frei.csv"
    ass.resize(1100, 780)
    ass.show()
    warten(app, 0.3)
    ass.datei_setzen(csv)
    warten(app, 0.45)
    # Aufbau auf Blöcke, falls nicht schon erkannt
    if getattr(ass, "f_art", None) is not None and ass.art != "bloecke":
        box: QComboBox = ass.f_art
        for i in range(box.count()):
            if box.itemData(i) == "bloecke":
                box.setCurrentIndex(i)
                break
        ass.art = "bloecke"
        try:
            ass._schritte_anpassen()
        except Exception:
            pass
    # Format kurz betreten, dann Blöcke festlegen (Schrittindex 2 in der Folge)
    try:
        ass.gehe(1)
        warten(app, 0.25)
    except Exception as e:
        log(f"  CSV Format: {e}")
    ass.gehe(2)
    warten(app, 0.5)
    t = ass.t_block
    # Vorgeschlagene Schnitte behalten, Typen leeren, damit das Zuordnen sichtbar wird
    for b in t.bloecke:
        b["typ"] = ""
        b["name"] = "Block"
        b["wiederholend"] = False
    t._zeichnen()
    if getattr(ass, "karten", None):
        ass.karten.setzen(t.bloecke, -1)
    if getattr(ass, "l_block_warn", None):
        ass.l_block_warn.setVisible(False)
        ass.l_block_warn.setText("")
    warten(app, 0.2)
    spannen = [t._span(b) for b in t.bloecke]
    log("  Blöcke untypisiert: " + str(spannen))

    def plan_zuordnung() -> list[tuple[int, int, str]]:
        plan: list[tuple[int, int, str]] = []
        for a, b in spannen:
            if a < 1 or a > len(t.zeilen):
                continue
            kopfz = " ".join(str(c) for c in t.zeilen[a - 1]).lower()
            if any(w in kopfz for w in ("artikel", "bezeichnung", "menge")):
                plan.append((a, b, "positionen"))
            elif any(w in kopfz for w in ("gesamt", "brutto", "summe")):
                plan.append((a, b, "summen"))
            elif any(w in kopfz for w in ("rechnungs", "kunde", "datum")):
                plan.append((a, b, "kopf"))
        return plan

    frames: list[tuple[Path, int]] = []
    n = 0

    def frame(name: str, z, form: str, ms: int) -> None:
        nonlocal n
        n += 1
        pfad = roh / f"csv-{n:02d}-{name}.png"
        greifen(ass, pfad, z, form)
        frames.append((pfad, ms))

    # Ausgang: Seite „Blöcke festlegen“, Zeiger oben in der Tabelle
    z_start = zeile_punkt(ass, t, 1, 1)
    frame("start", (z_start.x(), z_start.y() - 8), "pfeil", 1100)

    def zuordnen(anfang: int, ende: int, typ: str, kurz: str) -> None:
        # Markierung Zeile für Zeile aufziehen
        z_prev = zeile_punkt(ass, t, anfang, 1)
        # Anfahrt zur ersten Zeile
        px, py = z_prev.x(), z_prev.y()
        # falls der Zeiger woanders steht, kurz hinlaufen – Start ist nah genug
        for ende_i in range(anfang, ende + 1):
            markieren_zeilen(t, anfang, ende_i)
            warten(app, 0.02)
            z = zeile_punkt(ass, t, ende_i, 1)
            # Zwischenpunkte, wenn die Zeile weiter unten liegt
            frame(f"mark-{kurz}", (z.x(), z.y()), "pfeil", 140 if ende_i == anfang else 70)
            px, py = z.x(), z.y()
        frame(f"mark-{kurz}-halt", (px, py), "pfeil", 450)

        kasten = legend_kasten(ass.legende, typ)
        zk = fenster_punkt(ass, kasten)
        # Zeiger zur Legende
        for i, (x, y) in enumerate(zip(tween(px, zk.x(), 5), tween(py, zk.y(), 5))):
            ms = 80 if i < 4 else 280
            frame(f"legende-{kurz}", (int(x), int(y)), "hand", ms)
        # Typ fest über den Zeilenbereich setzen (nicht nur über die aktuelle Auswahl)
        t.zuweisen(typ, list(range(anfang, ende + 1)))
        if hasattr(ass, "_bloecke_geaendert"):
            ass._bloecke_geaendert()
        warten(app, 0.15)
        if getattr(ass, "l_block_warn", None):
            ass.l_block_warn.setVisible(False)
            ass.l_block_warn.setText("")
        zk = fenster_punkt(ass, kasten)
        frame(f"zu-{kurz}", (zk.x(), zk.y()), "hand", 900)

    plan = plan_zuordnung()
    if not plan:
        plan = [(1, 2, "kopf"), (5, 9, "positionen"), (10, 11, "summen")]
    log("  Zuordnungsplan: " + str(plan))
    for a, b, typ in plan:
        zuordnen(a, b, typ, typ[:3])

    # Abschluss: Markierung lösen, Ergebnis halten
    t.clearSelection()
    warten(app, 0.1)
    frame("ende", None, "pfeil", 1300)
    log(f"  CSV-Blöcke-GIF: {len(frames)} Frames")
    return frames


def _span_safe(tabelle, bl) -> int:
    try:
        return tabelle._span(bl)[1]
    except Exception:
        return int(bl.get("start") or 0)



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


def laufen(ziel: Path, nur: set[str] | None = None) -> None:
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
    nur = nur or set()

    def ja(*keys: str) -> bool:
        return not nur or any(k in nur for k in keys)

    konfig_pfad = konfig_bauen(tmp, "hell")
    k = lade_konfig(konfig_pfad)
    k.ordner_anlegen()
    protokoll_legen(k, date.today())
    prueffall_legen(k)

    # ------------------------------------------------------------------ Stills hell
    w = haupt_machen(app, konfig_pfad, "hell")
    frames_status: list[tuple[Path, int]] = []
    frames_layout: list[tuple[Path, int]] = []
    frames_csv: list[tuple[Path, int]] = []
    frames_pdf: list[tuple[Path, int]] = []
    if ja("stills", "status"):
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
    if ja("layout", "stills"):
        import yaml

        layout_datei = BEISPIELE / "layout" / "layout-beispiel.yaml"
        roh_layout = yaml.safe_load(layout_datei.read_text(encoding="utf-8"))["layout"]
        # basis = beispiele/, damit layout/logo.png und Briefpapier gelten
        basis = BEISPIELE
        v = partei_aus(k.roh.get("absender") or {})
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
                    if hasattr(lst, "itemClicked"):
                        lst.itemClicked.emit(lst.item(i))
                    break
        warten(app, 0.4)
        try:
            ed.neu_zeichnen()
        except Exception:
            pass
        warten(app, 0.4)
        speichern(ed, roh / "layouteditor.png", (1100, 750))
        if ja("layout"):
            try:
                frames_layout = frames_layout_bewegen(app, ed, roh)
            except Exception as e:  # noqa: BLE001
                log(f"  Layout-GIF: {e}")
                import traceback
                traceback.print_exc()
        ed.close()

    # ------------------------------------------------------------------ CSV-Assistent
    if ja("csv"):
        ass = CsvAssistent(w, w)
        try:
            frames_csv = frames_csv_bloecke(app, ass, roh)
        except Exception as e:  # noqa: BLE001
            log(f"  CSV-Blöcke-GIF: {e}")
            import traceback
            traceback.print_exc()
        ass.close()

    # ------------------------------------------------------------------ PDF-Anlernen
    if ja("pdf", "stills"):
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
    if ja("stills"):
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
    if ja("stills"):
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
    ap.add_argument(
        "--nur",
        default="",
        help="Komma-Liste: stills,status,layout,csv,pdf (leer = alles)",
    )
    args = ap.parse_args()
    nur = {x.strip() for x in (args.nur or "").split(",") if x.strip()}
    try:
        laufen(args.ziel, nur)
    except Exception:
        import traceback
        traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
