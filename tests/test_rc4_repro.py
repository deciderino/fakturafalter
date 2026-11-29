# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc4-Reproduktionen (Befunde 1-3). Nur Ist-Zustand rc3, fiktive Daten. Der Test dokumentiert den Fehler (Ist);
nach dem Fix kippt er (dann umdrehen)."""

from decimal import Decimal as D

from fakturafalter import rechnen

from .test_rc3_csv_still import KOPF, ZEILE, _assistent, _lesen, _schreiben, _texte

FOLGE_UEBERTRAG = ";;;;;;;Übertrag;2;Stück;0,01;19 %;"


def test_b1_uebertrag_mit_menge_und_preis_wird_summenzeile(tmp_path, konfig):
    pfad = _schreiben(tmp_path, KOPF + "\n" + ZEILE + "\n" + FOLGE_UEBERTRAG + "\n")
    _f, _z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    print(len(r.positionen), r.nummer, [(h.stufe, h.text) for h in r.hinweise])
    assert len(r.positionen) == 1  # IST rc3 (Soll: 2 Positionen)
    assert not _texte(r, "pruefen") and not _texte(r, "fehler")  # IST: still ok
    assert any("Summen- oder Seitenzeile" in t for t in _texte(r, "info"))


# ---- Befund 3: vollständiger Steuerblock + eine USt je Zeile
def _b3(konfig, tmp_path, zeilen_ust):
    import yaml
    from fakturafalter import adapter_csv
    from .conftest import BEISPIELE
    text = (BEISPIELE / "beispiel-satzart-steuerblock.csv").read_text(encoding="utf-8")
    text = text.split("\n#Summen")[0] + "\n"
    text = text.replace("Satzart;Artikel;Menge;Einheit;Einzelpreis;USt-Satz", "Satzart;Artikel;Menge;Einheit;Einzelpreis;USt-Satz;USt-Zeile")
    for zeile, u in zip(("129,00;19", "49,00;19", "24,90;7"), zeilen_ust):
        text = text.replace(zeile + "\n", f"{zeile};{u}\n")
    pfad = tmp_path / "beispiel-satzart-steuerblock.csv"
    pfad.write_text(text, encoding="utf-8")
    p = yaml.safe_load((BEISPIELE / "profil-beispiel-satzart-steuerblock.yaml").read_text(encoding="utf-8"))
    p["_basis"] = BEISPIELE
    pos = p["bloecke"][1]
    pos["kopfzeile"] = pos["kopfzeile"] + ["USt-Zeile"]
    pos["felder"]["ust_position"] = {"spalte": "USt-Zeile", "typ": "zahl", "optional": True, "position": 7}
    (r,) = adapter_csv.lesen(pfad, p, konfig)
    rechnen.berechnen(r)
    return r


def test_b3_block_plus_eine_zeilensteuer(konfig, tmp_path):
    r = _b3(konfig, tmp_path, ("24,51", "", ""))
    print(r.status, r.rechenweg, [(h.stufe, h.text) for h in r.hinweise if h.stufe in ("pruefen", "fehler")])
    assert r.status == "pruefen"  # IST rc3; Soll: ok (Block genuegt)
    assert any("USt-Betrag je Zeile fehlt in 1 Zeile(n) mit 19 %" in h.text for h in r.hinweise)


def test_b3_vergleich_nur_block_ok(konfig, tmp_path):
    r = _b3(konfig, tmp_path, ("", "", ""))
    assert r.status == "ok" and r.rechenweg == "block"


def test_b3_alle_zeilensteuern_plus_block_ok(konfig, tmp_path):
    r = _b3(konfig, tmp_path, ("24,51", "9,31", "3,49"))
    print(r.status, r.rechenweg, [(h.stufe, h.text) for h in r.hinweise if h.stufe in ("pruefen", "fehler")])


# ---- Befund 1, Varianten: was mit Summen/Kontrollwerten passiert und weitere stille Verluste
K2 = KOPF + ";Positionsbetrag"


def test_b1_mit_netto_und_brutto_der_quelle_schlaegt_die_pruefung_an(tmp_path, konfig):
    # Wären „Summe netto/brutto“ geliefert worden, hätte die exakte Gegenprüfung angeschlagen (Zu prüfen).
    # Der gemeldete Export lieferte nur „Summe USt“ – 15,02 × 19 % = 2,8538 → 2,85 passt auch ohne die zweite Position.
    pfad = _schreiben(tmp_path, KOPF + ";Summe netto;Summe brutto\n" + ZEILE + ";15,02;17,87\n" + FOLGE_UEBERTRAG + ";;\n")
    _f, _z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert len(r.positionen) == 1 and r.status == "pruefen"
    assert any("15.02 ≠ 15.00" in t for t in _texte(r, "pruefen"))


def test_b1_nur_ust_geliefert_bleibt_ok_obwohl_position_fehlt(tmp_path, konfig):
    pfad = _schreiben(tmp_path, KOPF + "\n" + ZEILE + "\n" + FOLGE_UEBERTRAG + "\n")
    _f, _z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert r.summen.brutto == D("17.85") and r.status == "ok"  # Soll mit 2 Positionen: 17,87


def test_b1_betragszeile_ohne_menge_und_preis_verschwindet_still(tmp_path, konfig):
    # Zeile (nur Satz/Betrag, kein Text) mit Positionsbetrag 5,00, aber ohne Menge/Preis:
    # wird Kommentar bzw. (ohne Text) übersprungen; der Betrag geht verloren, höchstens ein Info. Die gelieferte USt (3,42) passt zu den Restpositionen.
    for mitte in (";;;;;;;;;;;19 %;;5,00", ";;;;;;;;;;;;;5,00"):
        pfad = _schreiben(tmp_path, K2 + "\n" + ZEILE.replace("2,85", "3,42") + ";15,00\n" + mitte
                          + "\n;;;;;;;Mutter M6;2;Stück;1,50;19 %;;3,00\n", name=f"b{len(mitte)}.csv")
        _f, _z, p = _assistent(pfad)
        (r,) = _lesen(pfad, p, konfig)
        assert len(r.positionen) == 2 and r.summen.netto == D("18.00") and r.status == "ok", (mitte, _texte(r))


# ---- Befund 2: Kodierung
def test_b2_a_akut_in_windows1252_wird_als_cp850_gelesen():
    from fakturafalter import werte
    t, kod = werte.dekodieren("Novák GmbH".encode("cp1252"))
    assert (t, kod) == ("Novßk GmbH", "cp850")  # IST rc3
    t, kod = werte.dekodieren("Café á".encode("cp1252"))
    assert kod == "cp850"  # IST rc3 (é + á)
    t, kod = werte.dekodieren("Žižka a Šmíd".encode("cp1252"))
    assert kod == "cp850"  # IST rc3 (Ž = 0x8E gilt als DOS-Ä)


def test_b2_ende_zu_ende_kundenname_novßk_status_ok(tmp_path, konfig):
    pfad = tmp_path / "n.csv"
    pfad.write_bytes((KOPF + "\n" + ZEILE.replace("Beispiel Handel GmbH", "Novák GmbH").replace("Stück", "Stk") + "\n").replace("Straße", "Strasse").encode("cp1252"))
    _f, _z, p = _assistent(pfad)
    (r,) = _lesen(pfad, p, konfig)
    assert r.kaeufer.name == "Novßk GmbH" and r.status == "ok"
