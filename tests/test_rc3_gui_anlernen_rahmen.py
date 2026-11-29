# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S6: PDF-Anlernen in der Oberfläche (offscreen) – Zusatzfelder, Feldrahmen anfassen, Überlappung.
Mausbedienung mit echten Qt-Ereignissen (QTest). Fiktive Belege aus ``beispiele/industrie``."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
pytest.importorskip("pypdfium2")

from fakturafalter import anlernen  # noqa: E402
from fakturafalter.gui import texte  # noqa: E402

from .test_gui_anlernen import IND, fenster, nur_pdf, qapp  # noqa: E402,F401
from .test_rc3_anlernen_rahmen import R_BEMERKUNG, R_BESTELLNR, R_BESTELLZEILE  # noqa: E402


def _assistent(qapp, fenster, nr="NB-26-1001"):
    from fakturafalter.gui.anlernen import AnlernAssistent

    pdfs = anlernen.in_warteschlange(fenster.k, [IND / "eingang" / f"{nr}.pdf"])
    d = AnlernAssistent(fenster, fenster.k, fenster.konfig_pfad, pdfs, fenster.c)
    d.show()
    d.resize(1280, 900)
    d.schritt_setzen(2)
    qapp.processEvents()
    return d


def _waehlen(d, feld):
    w = d.zusatz_wahl
    i = w.findData(feld)
    assert i > 0, feld
    w.setCurrentIndex(i)
    w.activated.emit(i)


# ---------------------------------------------------------------- S6.1 Zusatzfelder
@pytest.mark.parametrize("sprache", ["de", "en"])
def test_s61_weiteres_feld_hinzufuegen_und_entfernen(qapp, fenster, sprache):
    texte.sprache_setzen(sprache)
    try:
        d = _assistent(qapp, fenster)
        w = d.zusatz_wahl
        assert w.itemText(0) == ("Weiteres Feld hinzufügen …" if sprache == "de" else "Add another field …")
        texte_liste = [w.itemText(i).strip() for i in range(w.count())]
        assert ("Bezüge" if sprache == "de" else "References") in texte_liste
        assert ("Bemerkung zur Rechnung" if sprache == "de" else "Invoice note") in texte_liste
        kopf = w.model().item(texte_liste.index("Bezüge" if sprache == "de" else "References"))
        assert not kopf.isEnabled()  # Gruppentitel nicht wählbar
        assert not d.l_zusatz.isVisible()
        _waehlen(d, "BT-22")
        qapp.processEvents()
        z = d.zeilen["BT-22"]
        assert z.isVisible() and d.l_zusatz.isVisible() and z.b_entfernen.isVisible()
        assert d.ziel == ("bereich", "BT-22") and d.pdf.seite.modus == "rahmen"  # wartet gleich auf den Rahmen
        assert w.findData("BT-22") < 0  # gewählt: nicht mehr in der Liste
        d.pdf.seite.rahmen_gezogen.emit(*R_BEMERKUNG)
        qapp.processEvents()
        assert z.e.text() == "Wir liefern Ihnen zu unseren Verkaufs- und Lieferbedingungen"
        assert d.ziel is None and d.s.werte["BT-22"].bereich
        z.b_entfernen.click()
        qapp.processEvents()
        assert "BT-22" not in d.zeilen and "BT-22" not in d.s.zusatz and w.findData("BT-22") > 0
        d.reject()
    finally:
        texte.sprache_setzen("de")


# ---------------------------------------------------------------- S6.2 Feldrahmen sichtbar und anfassbar
def _px(seite, x, y):
    from PySide6.QtCore import QPoint

    return QPoint(round(x * seite.zoom + 1), round(y * seite.zoom + 1))


def _klick(seite, x, y):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    QTest.mouseClick(seite, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, _px(seite, x, y))


def _doppelklick(seite, x, y):
    """Wie echtes Qt: Klick, dann Doppelklick-Ereignis und Loslassen (QTest.mouseDClick schickt offscreen nur das Doppelklick-Ereignis)."""
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    _klick(seite, x, y)
    QTest.mouseDClick(seite, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, _px(seite, x, y))
    QTest.mouseRelease(seite, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, _px(seite, x, y))


def _zug(seite, a, b):
    """Echter Zug mit Qt-Testereignissen: drücken, in Schritten bewegen, loslassen (Punkte in pt)."""
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    QTest.mousePress(seite, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, _px(seite, *a))
    for i in range(1, 5):
        QTest.mouseMove(seite, _px(seite, a[0] + (b[0] - a[0]) * i / 4, a[1] + (b[1] - a[1]) * i / 4))
    QTest.mouseRelease(seite, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, _px(seite, *b))


def _farbe(seite, x, y):
    """Kräftigste Farbe (am weitesten von Weiß) rund um den Punkt – Kanten sind geglättet."""
    img, p = seite.grab().toImage(), _px(seite, x, y)
    kand = [img.pixelColor(p.x() + dx, p.y() + dy) for dx in (-1, 0, 1) for dy in (-2, -1, 0, 1, 2)]
    return min(kand, key=lambda q: q.red() + q.green() + q.blue()).name()


def test_s62_rahmen_sichtbar_waehlen_verschieben_groesse_loeschen(qapp, fenster):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    from fakturafalter.gui.thema import AUSWAHL_PAPIER

    d = _assistent(qapp, fenster)
    s, seite = d.s, d.pdf.seite
    _waehlen(d, "BT-22")
    seite.rahmen_gezogen.emit(*R_BEMERKUNG)
    qapp.processEvents()
    # sichtbar: als Rahmen mit Feldname (nicht mehr nur als Wortmarke)
    assert [(f, et, r) for f, et, _s, r, _z in seite.feldrahmen] == [
        ("BT-22", "Bemerkung zur Rechnung", R_BEMERKUNG)
    ]
    assert seite.modus == "" and seite.gewaehlt is None
    assert _nah(_farbe(seite, 100, R_BEMERKUNG[1]), d.c["ok"], 60)  # erkannt: grün
    # anklicken wählt ihn; die Feldzeile rechts wird hervorgehoben
    _klick(seite, 150, 246)
    qapp.processEvents()
    assert seite.gewaehlt == "BT-22" and d._rahmen_feld == "BT-22"
    assert _nah(_farbe(seite, 100, R_BEMERKUNG[1]), AUSWAHL_PAPIER)  # obere Kante in der Auswahlfarbe
    # verschieben (Mitte ziehen): neu gelesen, Text bleibt im Rahmen
    _zug(seite, (150, 246), (130, 247))
    qapp.processEvents()
    assert s.werte["BT-22"].bereich == (0, (28.0, 241.0, 260.0, 253.0))
    assert d.zeilen["BT-22"].e.text() == "Wir liefern Ihnen zu unseren Verkaufs- und Lieferbedingungen"
    # Größe ändern am rechten Rand: nur noch „Wir liefern Ihnen“
    ihnen, zu = (next(w for w in s.woerter(0) if w.t == t and 240 < w.top < 252) for t in ("Ihnen", "zu"))
    rand = (ihnen.x1 + (zu.x0 + zu.x1) / 2) / 2  # zwischen „Ihnen“ und der Mitte von „zu“
    _zug(seite, (260, 247), (rand, 247))
    qapp.processEvents()
    x0, top, x1, bottom = s.werte["BT-22"].bereich[1]
    assert (x0, top, bottom) == (28.0, 241.0, 253.0) and abs(x1 - rand) < 1.5
    assert d.zeilen["BT-22"].e.text() == "Wir liefern Ihnen"
    # zu weit weg (kein Text darin): Rahmen bleibt, Hinweis
    _zug(seite, (60, 247), (60, 600))
    qapp.processEvents()
    assert s.werte["BT-22"].bereich[1][1] == 241.0
    # Entf löscht ihn: Wert leer, kein Rahmen mehr
    _klick(seite, 60, 247)
    QTest.keyClick(seite, Qt.Key.Key_Delete)
    qapp.processEvents()
    assert not seite.feldrahmen and seite.gewaehlt is None
    assert s.werte["BT-22"].status == "fehlt" and d.zeilen["BT-22"].e.text() == ""
    # Klick daneben wählt ab; Doppelklick auf einen Rahmen passt die Seite nicht ein
    d.zeilen["BT-22"].b_bereich.click()  # Rahmen über „Bereich ziehen“ neu
    seite.rahmen_gezogen.emit(*R_BEMERKUNG)
    qapp.processEvents()
    _klick(seite, 150, 246)
    assert seite.gewaehlt == "BT-22"
    _klick(seite, 150, 600)
    assert seite.gewaehlt is None
    eingepasst = []
    seite.einpassen_gewuenscht.connect(lambda: eingepasst.append(1))
    _doppelklick(seite, 150, 246)
    assert not eingepasst and seite.gewaehlt == "BT-22"
    _doppelklick(seite, 300, 650)
    assert eingepasst
    d.reject()


def _nah(a, b, tol=24):
    from PySide6.QtGui import QColor

    qa, qb = QColor(a), QColor(b)
    return all(abs(x - y) <= tol for x, y in zip(qa.getRgb()[:3], qb.getRgb()[:3]))


def test_s62_wartendes_feld_klick_geht_an_den_wert(qapp, fenster):
    """Wartet ein Feld auf einen Klick, nimmt ein Klick in einen Rahmen den Wert darunter (wie bisher); ziehen
    verschiebt trotzdem den Rahmen."""
    d = _assistent(qapp, fenster)
    s, seite = d.s, d.pdf.seite
    d.zeilen["BT-13"].b_bereich.click()
    seite.rahmen_gezogen.emit(*R_BESTELLNR)
    qapp.processEvents()
    d._ziel_setzen("feld", "kundennummer")
    assert seite.modus == "wort"
    _klick(seite, 530, 178)  # „B-4500“ im Rahmen von BT-13
    qapp.processEvents()
    assert s.werte["kundennummer"].wert == "B-4500" and seite.gewaehlt is None
    d._ziel_setzen("feld", "kundennummer")
    _zug(seite, (530, 178), (524, 178))
    qapp.processEvents()
    assert s.werte["BT-13"].bereich[1] == (499.0, 170.0, 544.0, 186.0)
    d.reject()


def test_s62_rahmen_aus_der_vorlage_sichtbar(qapp, fenster):
    from .test_rc3_anlernen_rahmen import _mit_zusatz

    s = _mit_zusatz(anlernen.Sitzung(anlernen.in_warteschlange(fenster.k, [IND / "eingang" / "NB-26-1001.pdf"])[0],
                                     fenster.k))
    erg, _v = s.speichern(fenster.konfig_pfad)
    assert erg.status == "ok", erg.hinweise
    d = _assistent(qapp, fenster, "NB-26-1003")
    felder = {f for f, *_r in d.pdf.seite.feldrahmen}
    assert {"BT-22", "BT-14", "BT-115"} <= felder
    assert d.zeilen["BT-14"].e.text() == "B-4534"
    d.reject()


# ---------------------------------------------------------------- S6.3 überlappende Rahmen
def _zwei_ueberlappende(qapp, fenster):
    """Auftragszeile (BT-14) und darin der kleinere Rahmen um die Nummer (BT-12, fiktiv): beide lesen „B-4500“."""
    d = _assistent(qapp, fenster)
    for f, r in (("BT-14", R_BESTELLZEILE), ("BT-12", R_BESTELLNR)):
        _waehlen(d, f)
        d.pdf.seite.rahmen_gezogen.emit(*r)
        qapp.processEvents()
    d.pdf.seite.repaint()
    return d


def test_s63_naechster_rahmen():
    assert anlernen.naechster_rahmen([], None, False) is None
    assert anlernen.naechster_rahmen(["a", "b"], None, True) == "a"
    assert anlernen.naechster_rahmen(["a", "b"], "a", True) == "b"
    assert anlernen.naechster_rahmen(["a", "b"], "b", True) == "a"  # reihum
    assert anlernen.naechster_rahmen(["a", "b"], "b", False) == "a"  # andere Stelle: wieder der kleinste
    assert anlernen.naechster_rahmen(["a", "b"], "c", True) == "a"


def test_s63_ueberlappend_klick_reihum(qapp, fenster):
    d = _zwei_ueberlappende(qapp, fenster)
    s, seite = d.s, d.pdf.seite
    # beide lesen denselben Text, unabhängig voneinander
    assert "B-4500" in s.werte["BT-14"].wert and s.werte["BT-12"].wert == "B-4500"
    assert seite.rahmen_treffer(_px(seite, 530, 178)) == ["BT-12", "BT-14"]
    _klick(seite, 530, 178)
    assert seite.gewaehlt == "BT-12"  # kleinster zuerst
    _klick(seite, 530, 178)
    assert seite.gewaehlt == "BT-14"  # gleiche Stelle: der darunter
    _klick(seite, 530, 178)
    assert seite.gewaehlt == "BT-12"  # reihum
    _klick(seite, 400, 177)
    assert seite.gewaehlt == "BT-14"  # nur dieser liegt dort
    _klick(seite, 530, 178)
    assert seite.gewaehlt == "BT-12"  # neue Stelle: wieder der kleinste
    # Doppelklick zählt als zweiter Klick und passt die Seite nicht ein
    eingepasst = []
    seite.einpassen_gewuenscht.connect(lambda: eingepasst.append(1))
    _doppelklick(seite, 530, 178)
    assert seite.gewaehlt == "BT-12" and not eingepasst  # Klick: BT-14, Doppelklick: wieder BT-12
    # Ziehen am gewählten (unteren) Rahmen bewegt diesen, nicht den kleineren obenauf
    _klick(seite, 530, 178)
    assert seite.gewaehlt == "BT-14"
    alt12 = s.werte["BT-12"].bereich
    _zug(seite, (530, 177), (530, 179))
    _zug(seite, (450, 177), (446, 177))
    assert s.werte["BT-12"].bereich == alt12 and s.werte["BT-14"].bereich[1][0] == R_BESTELLZEILE[0] - 4
    d.reject()


@pytest.mark.parametrize("sprache", ["de", "en"])
def test_s63_hinweis_gleicher_text_und_etiketten(qapp, fenster, sprache):
    texte.sprache_setzen(sprache)
    try:
        d = _zwei_ueberlappende(qapp, fenster)
        seite = d.pdf.seite
        h14, h12 = d.zeilen["BT-14"].l_hilfe, d.zeilen["BT-12"].l_hilfe
        name = texte._(anlernen.FELD_ALLE["BT-12"][0])
        vor = "Liest denselben Text wie: " if sprache == "de" else "Reads the same text as: "
        assert vor + name in h14.text() and h14.objectName() == "hinweis"  # Hinweis, kein Fehler
        assert h14.text().startswith(vor)  # Rahmen ist da: kein „gilt nur für diese Rechnung“ mehr
        assert vor + texte._(anlernen.FELD_ALLE["BT-14"][0]) in h12.text()
        # Etiketten beider Rahmen sichtbar und ohne Überlappung
        e = seite.etiketten
        assert {"BT-12", "BT-14"} <= set(e) and not e["BT-12"].intersects(e["BT-14"])
        assert all(0 <= t.left() and t.right() <= seite.width() for t in e.values())  # ganz auf der Seite
        # Tipp nennt das Weiterklicken nur, wo Rahmen übereinander liegen
        seite._rahmen_zeiger(_px(seite, 530, 178).toPointF())
        assert ("nochmal klicken" if sprache == "de" else "click again") in seite.toolTip()
        seite._rahmen_zeiger(_px(seite, 400, 177).toPointF())
        assert seite.toolTip() and ("nochmal" not in seite.toolTip() and "again" not in seite.toolTip())
        # kleiner Rahmen gelöscht: Hinweis beim anderen verschwindet
        _klick(seite, 530, 178)
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest

        QTest.keyClick(seite, Qt.Key.Key_Delete)
        qapp.processEvents()
        assert vor not in h14.text()
        d.reject()
    finally:
        texte.sprache_setzen("de")


# ---------------------------------------------------------------- S6.4 beschädigte Vorlage: Hinweis übersetzt
def test_s64_hinweis_beschaedigt_uebersetzt():
    assert anlernen.REGEL_NEU_SETZEN in texte.EN
    texte.sprache_setzen("en")
    try:
        assert texte._(anlernen.REGEL_NEU_SETZEN).startswith("The position saved in the template")
    finally:
        texte.sprache_setzen("de")


# ---------------------------------------------------------------- S6-Nachtrag: Etiketten lesbar (WCAG AA)
def _lum(h):
    def f(x):
        x /= 255
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4

    r, g, b = int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def _kontrast(a, b):
    x, y = sorted((_lum(a), _lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


@pytest.mark.parametrize("hell", [True, False])
def test_s6n_etikett_schrift_kontrast(hell):
    from fakturafalter.gui import thema

    c = thema.farben(hell)
    for hg in (c["ok"], c["busy"], c["acc"], thema.AUSWAHL_PAPIER):  # alle Etikettfarben auf der PDF-Seite
        assert _kontrast(hg, thema.schrift_auf(hg)) >= 4.5, hg  # vorher Weiß auf Grün: 3,3:1


def test_s6n_etikett_im_bild_dunkle_schrift_auf_gruen(qapp, fenster):
    from fakturafalter.gui import thema

    d = _assistent(qapp, fenster)
    seite = d.pdf.seite
    _waehlen(d, "BT-22")
    seite.rahmen_gezogen.emit(*R_BEMERKUNG)
    qapp.processEvents()
    img = seite.grab().toImage()
    t = seite.etiketten["BT-22"]
    farben = {
        img.pixelColor(round(x), round(y)).name()
        for x in range(int(t.left()) + 2, int(t.right()) - 2)
        for y in range(int(t.top()) + 2, int(t.bottom()) - 2)
    }
    dunkel = min(farben, key=_lum)
    assert _kontrast(dunkel, d.c["ok"]) >= 4.0 and thema.schrift_auf(d.c["ok"]) == "#1a202c"  # Kantenglättung
    d.reject()
