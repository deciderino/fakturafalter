# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc5: Alle Tooltips gehen durch die Übersetzung und sind im englischen Modus englisch.

1. Statisch: jeder Text in ``setToolTip``, ``tip=`` und Tooltip-Rollen der Oberfläche steht in ``_()`` und hat eine
   englische Fassung.
2. Feld-Tooltips (Datenassistent, Feldsuche, „Weitere Felder“, PDF-Anlernen): jede deutsche Erklärung hat eine
   englische Fassung.
3. Laufzeit: Hauptfenster, Einstellungen, PDF-Anlernen, CSV-Assistent und Layout-Editor im englischen Modus –
   kein Tooltip darf deutsch bleiben."""
import ast
import os
import re
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from fakturafalter import anlernen, csv_einrichtung as ce, feldkatalog  # noqa: E402
from fakturafalter.gui import texte  # noqa: E402

GUI = Path(texte.__file__).parent
# Deutsch erkennen: Umlaute/ß oder typische Funktionswörter – in Anführungszeichen zitierte Druck- oder Exporttexte
# („Belegnummer“, “USt 19 % auf …”) und Beispiele nach „Example:“/„e.g.“ zählen nicht.
_DEUTSCH = re.compile(
    r"[äöüÄÖÜß]|\b(der|die|das|und|oder|nicht|ist|sind|eine?|einen|für|mit|wird|werden|bei|aus|auf|zum|zur|"
    r"Rechnung|Feld|Felder|Kunde|Betrag|Rahmen|Spalte|Zeile|ziehen|wählen|Seite)\b"
)
_ZITAT = re.compile(r"“[^”]*”|„[^“”]*[“”]|\"[^\"]*\"")
_BEISPIEL = re.compile(r"(Example:|e\.g\.|for example|In exports often|In some exports)[^.\n]*", re.I)


def deutsch(text: str) -> bool:
    t = _BEISPIEL.sub("", _ZITAT.sub("", text or ""))
    t = re.sub(r"\bIn the standard:.*", "", t)  # Name im Standard (englisch, ab rc2)
    t = re.sub(r"\(§[^)]*\)|§\s*\d+\w*(?:\s*Abs\.\s*\d+)?\s*UStG", "", t)  # Gesetzeszitate bleiben deutsch
    return bool(_DEUTSCH.search(t))


# ---------------------------------------------------------------- 1. statisch
def _tooltip_ausdruecke():
    for datei in sorted(GUI.glob("*.py")):
        baum = ast.parse(datei.read_text(encoding="utf-8"))
        for n in ast.walk(baum):
            if not isinstance(n, ast.Call):
                continue
            name = getattr(n.func, "attr", getattr(n.func, "id", ""))
            if name == "setToolTip" and n.args:
                yield datei.name, n.lineno, n.args[0]
            elif name == "setItemData" and len(n.args) >= 3 and "ToolTipRole" in ast.unparse(n.args[2]):
                yield datei.name, n.lineno, n.args[1]
            for kw in n.keywords:
                if kw.arg == "tip":
                    yield datei.name, n.lineno, kw.value


def _texte_ausserhalb_von_uebersetzung(ausdruck):
    """Wörtliche Texte im Ausdruck, die nicht in ``_()`` stehen (Trenner ohne Buchstaben zählen nicht)."""
    innen = set()
    for n in ast.walk(ausdruck):
        if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "_":
            innen |= {id(x) for x in ast.walk(n)}
    return [n.value for n in ast.walk(ausdruck) if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and id(n) not in innen and re.search(r"[^\W\d_]", n.value)]


def _schluessel(ausdruck):
    for n in ast.walk(ausdruck):
        if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "_" and n.args:
            try:
                yield ast.literal_eval(n.args[0])
            except ValueError:
                pass  # _(variable): siehe Teil 2 und 3


def test_jeder_tooltip_text_steht_in_der_uebersetzung():
    roh, ohne_en = [], []
    for datei, zeile, ausdruck in _tooltip_ausdruecke():
        roh += [f"{datei}:{zeile}: {t!r}" for t in _texte_ausserhalb_von_uebersetzung(ausdruck)]
        ohne_en += [f"{datei}:{zeile}: {k!r}" for k in _schluessel(ausdruck) if k not in texte.EN]
    assert not roh, "Tooltip-Text ohne _(): " + "; ".join(roh)
    assert not ohne_en, "Tooltip ohne englische Fassung: " + "; ".join(ohne_en)


# ---------------------------------------------------------------- 2. Feld-Tooltips
def _feld_ids():
    return sorted(set(ce.FELD) | set(ce.FELD_TOOLTIP) | {k.bt for k in feldkatalog.KATALOG})


def test_jede_feld_erklaerung_hat_eine_englische_fassung():
    fehlt = []
    for fid in _feld_ids():
        tip = ce.FELD_TOOLTIP.get(fid) or (ce.FELD[fid][1] if fid in ce.FELD else "")
        if tip and deutsch(tip) and texte.EN.get(tip, tip) == tip:
            fehlt.append(f"{fid}: {tip}")
    for f, tip in anlernen.ZUSATZ_TIPPS.items():
        if texte.EN.get(tip, tip) == tip:
            fehlt.append(f"{f}: {tip}")
    assert not fehlt, "\n".join(fehlt)


def test_feld_tooltips_sind_im_englischen_modus_englisch():
    from fakturafalter.gui.feldsuche import feld_tooltip

    texte.sprache_setzen("en")
    try:
        deutsch_ = [f"{fid}: {feld_tooltip(fid)}" for fid in _feld_ids() if deutsch(feld_tooltip(fid))]
    finally:
        texte.sprache_setzen("de")
    assert not deutsch_, "\n".join(deutsch_)


def test_erkennung_deutscher_texte():
    assert deutsch("Rahmen um die Zeile ziehen.")
    assert deutsch("Nettosumme der ganzen Rechnung.")
    assert not deutsch("Draw a frame around the line, e.g. “abzgl. 3 % Rabatt −12,00”.")
    assert not deutsch("Unique number of the document. In some exports “Belegname” or “Belegnr”.")


# ---------------------------------------------------------------- 3. Laufzeit
def _alle_tooltips(w):
    from PySide6.QtCore import QModelIndex, Qt
    from PySide6.QtWidgets import QAbstractItemView, QComboBox, QWidget

    out = []
    for c in [w, *w.findChildren(QWidget)]:
        if c.toolTip():
            out.append((type(c).__name__ + ":" + (c.objectName() or ""), c.toolTip()))
        modell = c.model() if isinstance(c, (QComboBox, QAbstractItemView)) else None
        if modell is not None:
            try:
                spalten = max(1, modell.columnCount(QModelIndex()))
            except TypeError:  # Listenmodelle: eine Spalte
                spalten = 1
            for i in range(modell.rowCount(QModelIndex())):
                for j in range(spalten):
                    t = modell.data(modell.index(i, j), Qt.ItemDataRole.ToolTipRole)
                    if t:
                        out.append((type(c).__name__ + f"[{i},{j}]", str(t)))
    return out


def _pruefen(w):
    alle = _alle_tooltips(w)
    assert len(alle) >= 3, alle  # die Prüfung sieht wirklich Tooltips
    deutsch_ = [f"{wo}: {t}" for wo, t in alle if deutsch(t)]
    assert not deutsch_, "\n".join(deutsch_)


@pytest.fixture
def englisch(qapp, nur_pdf, monkeypatch, tmp_path):
    from fakturafalter.gui.hauptfenster import Hauptfenster

    import yaml

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    roh = yaml.safe_load(nur_pdf.read_text(encoding="utf-8"))
    roh["oberflaeche"] = {"sprache": "en", "thema": "dunkel"}
    nur_pdf.write_text(yaml.safe_dump(roh, allow_unicode=True), encoding="utf-8")
    w = Hauptfenster(nur_pdf, tray_erlaubt=False, auto_start=False)
    assert texte.sprache() == "en"
    w.resize(900, 760)
    w.show()
    qapp.processEvents()
    yield w
    w.beenden()
    qapp.processEvents()
    texte.sprache_setzen("de")


from .test_gui_anlernen import IND, nur_pdf, qapp  # noqa: E402,F401


def test_hauptfenster_und_einstellungen_englisch(qapp, englisch):
    from fakturafalter.gui.einstellungen import Einstellungen

    _pruefen(englisch)
    d = Einstellungen(englisch)
    d.show()
    qapp.processEvents()
    _pruefen(d)
    d.close()


def test_pdf_anlernen_englisch(qapp, englisch, tmp_path):
    from fakturafalter.gui.anlernen import AnlernAssistent

    from .pdfbau_rc5 import rechnung_pdf

    pdf, _ = rechnung_pdf(tmp_path, "ML-26-5201")
    pdfs = anlernen.in_warteschlange(englisch.k, [pdf, IND / "eingang" / "NB-26-1001.pdf"])
    d = AnlernAssistent(englisch, englisch.k, englisch.konfig_pfad, pdfs, englisch.c)
    d.show()
    d.resize(1280, 900)
    for schritt in range(4):
        d.schritt_setzen(schritt)
        qapp.processEvents()
        _pruefen(d)
    for f in ("BG-23", "BG-20", "BT-22"):
        d.zusatzfeld_hinzufuegen(f)
    qapp.processEvents()
    _pruefen(d)
    d.close()


def test_csv_assistent_englisch(qapp, englisch):
    from fakturafalter.gui.datenassistent import CsvAssistent

    beispiele = Path(__file__).resolve().parent.parent / "beispiele"
    d = CsvAssistent(englisch, englisch)
    d.show()
    _pruefen(d)
    d.datei_setzen(beispiele / "variante-a_positionen_utf8.csv")
    d.name.setText("Testware")
    for _i in range(2):
        d.b_weiter.click()
        qapp.processEvents()
        _pruefen(d)
    d.close()


def test_layout_editor_englisch(qapp, tmp_path):
    from fakturafalter.gui import thema
    from fakturafalter.gui.layouteditor import LayoutEditor

    texte.sprache_setzen("en")
    try:
        c = thema.anwenden(qapp, "dunkel")
        w = LayoutEditor(None, c, None, tmp_path, profil="Musterwerk GmbH")
        w.resize(1400, 900)
        w.show()
        qapp.processEvents()
        _pruefen(w)
        w.close()
    finally:
        texte.sprache_setzen("de")
