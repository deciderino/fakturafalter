"""rc6 Punkt 6 (t280u): Feldnamen nach den Begriffen der EN 16931 (Käufer/Verkäufer), Tooltips in einfachen
Worten, englische Texte vorhanden; Profil-Schlüssel und Dateiformate bleiben unverändert."""

from fakturafalter import csv_einrichtung as ce
from fakturafalter import csv_standard, feldkatalog, pdferkennung
from fakturafalter.gui import texte

ALTE_BEGRIFFE = ("Kundenname", "Kunde –", "des Kunden", "Kunde / Käufer", "E-Rechnungsadresse")


def _labels():
    return {fid: label for fid, label, *_ in ce.FELDER}


def test_keine_alten_begriffe_in_feldnamen():
    for fid, label in _labels().items():
        for alt in ALTE_BEGRIFFE:
            assert alt not in label, (fid, label)
    for titel in ce.GRUPPE_TITEL.values():
        assert "Kunde" not in titel


def test_standardbegriffe():
    l = _labels()
    assert l["BT-44"] == "Name des Käufers (Zeile 1)"
    assert l["kundennummer"] == "Kennung des Käufers (Kundennummer)"
    assert l["BT-52"] == "Käufer – Ort"
    assert l["BT-49"] == "Elektronische Adresse des Käufers"
    assert l["BT-155"] == "Artikelnummer des Verkäufers"
    assert l["BT-156"] == "Artikelnummer des Käufers"
    assert ce.GRUPPE_TITEL["kunde"] == "Käufer"


def test_profilschluessel_unveraendert():
    ids = set(_labels())
    for fid in ("BT-44", "kunden_name_2", "kunden_name_3", "kundennummer", "BT-49", "BT-155", "BT-156", "hausnummer"):
        assert fid in ids
    assert "kunde" in ce.GRUPPE_TITEL


def test_dateiformat_unveraendert():
    # Spaltennamen der Standard-CSV sind ein Dateiformat und bleiben, wie sie sind.
    quelle = open(csv_standard.__file__, encoding="utf-8").read()
    assert "Kundenname" in quelle


def test_suche_findet_alte_woerter():
    assert "BT-44" in ce.suche_felder("Kundenname", wiederholend=False)
    assert "BT-44" in ce.suche_felder("Käufer", wiederholend=False)


def test_tooltips_einfach_und_mit_standardname():
    for fid in ("BT-44", "kunden_name_2", "BT-155"):
        tip = ce.tooltip(fid)
        assert tip.startswith(ce.FELD_TOOLTIP[fid]), (fid, tip)
        assert ce.standard_zeile(fid) in tip, (fid, tip)
    assert "Verkäufer" in ce.FELD_TOOLTIP["BT-155"]
    assert "Kunde" in ce.FELD_TOOLTIP["BT-44"]  # Klartext: wer der Käufer ist


def test_englisch_vorhanden():
    for fid, label in _labels().items():
        assert label in texte.EN, label
    for fid in ("BT-44", "kunden_name_2", "kunden_name_3", "BT-155"):
        assert ce.FELD_TOOLTIP[fid] in texte.EN, fid
    for f in ("BT-44", "kaeufer_block", "BT-52", "kundennummer"):
        assert pdferkennung.feldname(f) in texte.EN, f
    for name in ("Kopf / Käufer / Beleg", "Käufer"):
        assert name in texte.EN
    texte.sprache_setzen("en")
    try:
        assert texte._("Name des Käufers (Zeile 1)") == "Buyer name (line 1)"
    finally:
        texte.sprache_setzen("de")


def test_feldkatalog_kaeufer():
    namen = " ".join(str(x) for x in feldkatalog.uebersetzungen())
    assert "Kunde –" not in namen


def test_pflichtspalte_heisst_wie_feldliste():
    # rc6: die Spalte „Pflichtangaben“ und die Feldliste nennen ein Feld gleich („Name des Käufers (Zeile 1)“)
    from fakturafalter.gui import blockassistent as ba

    for fid, label in ba.PFLICHT_SICHT:
        assert label == ce.FELD[fid][1], (fid, label)
        assert label in texte.EN, label
