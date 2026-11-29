# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc3 S1.5: neue Quellfelder Zahlbetrag (BT-115) und USt-Betrag je Zeile, Steuerbetrag Pflicht aus der Quelle.
Eine Steuerquelle genügt: Summe USt, USt je Zeile, Rechnungsbetrag brutto oder Zahlbetrag. Alle Werte fiktiv."""
import json
from datetime import date
from decimal import Decimal as D

import pytest

from fakturafalter import aufbau, csv_standard, pipeline, rechnen
from fakturafalter import csv_einrichtung as ce
from fakturafalter.adapter_csv import lesen
from fakturafalter.modell import Herkunft

from .conftest import BEISPIELE

H = Herkunft("test", 1.0)
DEF = {"mappings": {"steuer": {"unbekannt": "satz"}}}
KOPF_BASIS = {"BT-1": "RE-1", "BT-2": date(2026, 11, 20), "BT-44": "Beispiel Handel GmbH", "BT-50": "Weg 1",
              "BT-53": "12345", "BT-52": "Musterstadt"}
# 10,00 × 19 % = 1,90; 20,00 × 7 % = 1,40 → Netto 30,00, USt 3,30, Brutto 33,30
POS = [("10", "19"), ("20", "7")]


def _bauen(konfig, kopf=None, pos=POS, ust=None, csv=False):
    k = {f: (v, H) for f, v in {**KOPF_BASIS, **(kopf or {})}.items()}
    p = []
    for i, (preis, satz) in enumerate(pos):
        z = {"BT-153": "Ware", "BT-129": D("1"), "BT-146": D(preis), "steuer": satz}
        if ust and ust[i] is not None:
            z["ust_position"] = D(ust[i])
        p.append({f: (v, H) for f, v in z.items()})
    r = aufbau.rechnung_bauen(k, p, DEF, konfig, "t")
    r.steuer_berechnen = csv  # rc4: nur bei CSV/Excel darf die App fehlende Steuer berechnen
    rechnen.berechnen(r)
    return r


def _pruefen(r):
    return [h.text for h in r.hinweise if h.stufe == "pruefen"]


# ------------------------------------------------------------------ eine Steuerquelle genügt
@pytest.mark.parametrize("kopf", [
    {"BT-110": D("3.30")},
    {"BT-112": D("33.30")},
    {"BT-115": D("33.30")},
    {"BT-109": D("30.00"), "BT-110": D("3.30"), "BT-112": D("33.30"), "BT-115": D("33.30")},
])
def test_eine_steuerquelle_genuegt_zwei_saetze(konfig, kopf):
    r = _bauen(konfig, kopf)
    assert r.status == "ok", _pruefen(r)
    assert r.summen.ust == D("3.30") and r.summen.zahlbar == D("33.30")


def test_ein_satz_nur_summe_ust(konfig):
    r = _bauen(konfig, {"BT-110": D("1.90")}, pos=[("10", "19")])
    assert r.status == "ok", _pruefen(r)
    assert r.rechenweg == "A"


def test_ust_je_zeile_allein_reicht(konfig):
    r = _bauen(konfig, ust=["1.90", "1.40"])
    assert r.status == "ok", _pruefen(r)
    assert r.rechenweg == "C" and r.summen.ust == D("3.30")


def test_ust_je_zeile_vertauscht_prueft(konfig):
    r = _bauen(konfig, ust=["1.40", "1.90"])
    assert r.status == "pruefen"
    assert any("USt-Betrag einer Zeile" in t for t in _pruefen(r))


def test_ust_je_zeile_teilweise_leer_mit_summe_ust(konfig):
    r = _bauen(konfig, {"BT-110": D("3.30")}, ust=["1.90", None])
    assert r.status == "ok", _pruefen(r)
    assert any("geprüft wird gegen die Summe der Quelle" in h.text for h in r.hinweise if h.stufe == "info")


def test_ust_je_zeile_teilweise_leer_ohne_summe_prueft(konfig):
    r = _bauen(konfig, ust=["1.90", None])
    assert r.status == "pruefen"
    assert any("fehlt in 1 Zeile" in t for t in _pruefen(r))


def test_ust_je_zeile_widerspricht_summe_ust(konfig):
    r = _bauen(konfig, {"BT-110": D("3.30")}, ust=["1.91", None])
    assert r.status == "pruefen"


# ------------------------------------------------------------------ Zahlbetrag
def test_zahlbetrag_falsch_prueft(konfig):
    r = _bauen(konfig, {"BT-110": D("3.30"), "BT-115": D("33.31")})
    assert r.status == "pruefen"
    assert any("Kontrollwert der Quelle 33.31" in t for t in _pruefen(r))


def test_zahlbetrag_mit_anzahlung(konfig):
    r = _bauen(konfig, {"BT-113": D("10.00"), "BT-115": D("23.30")})
    assert r.status == "ok", _pruefen(r)
    assert r.summen.ust == D("3.30") and r.summen.zahlbar == D("23.30")


def test_zahlbetrag_negativ_gutschrift_wird_betrag(konfig):
    r = _bauen(konfig, {"BT-3": "381", "BT-110": D("-1.90"), "BT-115": D("-11.90")}, pos=[("-10", "19")])
    assert r.status == "ok", _pruefen(r)
    assert r.kontrolle["BT-115"] == D("11.90")


# ------------------------------------------------------------------ Steuer fehlt
def test_ohne_steuerbetrag_ohne_csv_bleibt_zu_pruefen_mit_klarem_grund(konfig):
    # rc4 (Summenregel Q3): außerhalb von CSV/Excel (z. B. PDF) bleibt es streng; der Text nennt den Grund
    # (rc3 nannte die Spalten „Summe USt“/„Zahlbetrag“, die es im PDF nicht gibt)
    r = _bauen(konfig)
    assert r.status == "pruefen"
    (t,) = [t for t in _pruefen(r) if "Steuerbetrag fehlt" in t]
    assert "PDF" in t and "Rahmen für die Umsatzsteuer" in t


def test_ohne_steuerbetrag_csv_wird_berechnet_und_gekennzeichnet(konfig):
    # rc4 (Summenregel Q1/Q2): CSV/Excel ohne Steuerquelle: die App rechnet je Steuersatz (Weg A) und sagt es
    r = _bauen(konfig, csv=True)
    assert r.status == "ok", _pruefen(r)
    assert r.summen.ust == D("3.30") and r.summen.zahlbar == D("33.30")
    assert r.rechenweg == "A" and r.steuer_berechnen and r.steuer_berechnet
    (h,) = [h for h in r.hinweise if h.stufe == "warnung" and "berechnet" in h.text]
    assert "keine Steuer in der Quelle" in h.text and h.feld == "BT-110"


def test_leere_werte_zaehlen_als_nicht_geliefert(konfig):
    r = _bauen(konfig, {"BT-110": "", "BT-112": None})
    assert r.status == "pruefen" and any("Steuerbetrag fehlt" in t for t in _pruefen(r))
    r = _bauen(konfig, {"BT-110": "", "BT-112": None}, csv=True)  # rc4: bei CSV gilt „leer“ als „nicht geliefert“ → berechnet
    assert r.status == "ok" and r.steuer_berechnet


def test_nur_null_prozent_braucht_keinen_steuerbetrag(konfig):
    k = {f: (v, H) for f, v in KOPF_BASIS.items()}
    p = [{"BT-153": ("Fachbuch", H), "BT-129": (D("1"), H), "BT-146": (D("20"), H), "steuer": ("0", H)}]
    d = {"mappings": {"steuer": {"0": {"BT-151": "Z", "BT-152": 0}, "unbekannt": "pruefen"}}}
    r = aufbau.rechnung_bauen(k, p, d, konfig, "t")
    rechnen.berechnen(r)
    assert not any("Steuerbetrag fehlt" in t for t in _pruefen(r)), _pruefen(r)
    assert r.status == "ok", _pruefen(r)


# ------------------------------------------------------------------ alte Profile
def _alte_variante_a(tmp_path):
    """profil-variante-a wie bis rc2 (ohne Summe USt) und die CSV ohne die Spalte ust_summe."""
    prof = json.loads((BEISPIELE / "profil-variante-a.json").read_text(encoding="utf-8"))
    del prof["felder"]["kopf"]["BT-110"]
    prof["_basis"] = BEISPIELE
    zeilen = (BEISPIELE / "variante-a_positionen_utf8.csv").read_text(encoding="utf-8").splitlines()
    csv = tmp_path / "variante-a_alt.csv"
    csv.write_text("\n".join(z.rsplit(",", 1)[0] for z in zeilen) + "\n", encoding="utf-8")
    return csv, prof


def test_altes_profil_laeuft_weiter_steuer_wird_berechnet(konfig, tmp_path):
    # rc4 (Summenregel): rc3 schickte Rechnungen ohne Steuerquelle nach „Zu prüfen“; jetzt rechnet die App je Steuersatz
    # (vollständig gelesene CSV) und kennzeichnet das als Warnung im Protokoll
    csv, prof = _alte_variante_a(tmp_path)
    rs = lesen(csv, prof, konfig)
    assert len(rs) == 3
    for r in rs:
        rechnen.berechnen(r)
        assert r.status == "ok", _pruefen(r)
        assert r.steuer_berechnet and r.rechenweg == "A"
        assert any(h.stufe == "warnung" and "von Fakturafalter berechnet" in h.text for h in r.hinweise)


def test_neues_beispielprofil_mit_summe_ust_ok(konfig):
    prof = json.loads((BEISPIELE / "profil-variante-a.json").read_text(encoding="utf-8"))
    prof["_basis"] = BEISPIELE
    rs = lesen(BEISPIELE / "variante-a_positionen_utf8.csv", prof, konfig)
    for r in rs:
        rechnen.berechnen(r)
        assert r.status == "ok", (r.nummer, _pruefen(r))
    assert [str(r.summen.ust) for r in rs] == ["57.42", "33.16", "27.55"]


# ------------------------------------------------------------------ Standardformat
@pytest.mark.parametrize("vorlage", ["vorlage_minimal", "vorlage_voll"])
def test_standardvorlagen_liefern_steuer_und_laufen_ok(konfig, vorlage):
    ziel = konfig.eingang / f"{vorlage}.csv"
    ziel.write_bytes(getattr(csv_standard, vorlage)())
    _art, rs = pipeline.einlesen(ziel, konfig)
    assert rs
    for r in rs:
        rechnen.berechnen(r)
        assert r.status == "ok", (r.nummer, _pruefen(r))


def test_standardformat_kennt_zahlbetrag_und_ust_betrag():
    namen = {f: n for f, n, _t, _p in csv_standard._SPALTEN}
    assert namen["BT-115"] == "Zahlbetrag" and namen["ust_position"] == "USt-Betrag"
    pflicht = {f for f, _n, _t, p in csv_standard._SPALTEN if p}
    assert not {"BT-110", "BT-112", "BT-115", "ust_position"} & pflicht  # eine Steuerquelle genügt


# ------------------------------------------------------------------ Assistent: Pflicht-Hinweis
def test_fehlende_steuer_eine_quelle_genuegt():
    basis = {"BT-1": "a", "BT-2": "b", "BT-44": "c", "BT-153": "d", "BT-129": "e", "BT-146": "f", "steuer": "g"}
    # rc4: kein Pflichtfeld mehr – fehlende_steuer ist immer leer, der Assistent zeigt stattdessen einen Hinweis
    assert ce.fehlende_steuer(basis) == []
    assert ce.steuer_hinweis(basis) == ce.STEUER_BERECHNET_HINWEIS
    for f in ("BT-110", "ust_position", "BT-112", "BT-115"):
        assert ce.fehlende_steuer({**basis, f: "x"}) == []
        assert ce.steuer_hinweis({**basis, f: "x"}) == ""
    assert ce.steuer_hinweis(basis, ohne_steuer=True) == ""


@pytest.mark.parametrize(("werte", "erwartet"), [
    (["0", "0 %", "0,00"], True), (["0", "19"], False), ([], False), (["", " "], False), (["7%"], False),
])
def test_nur_ohne_steuer(werte, erwartet):
    assert ce.nur_ohne_steuer(werte) is erwartet


def test_tooltips_kurz_und_ohne_fachbegriffe():
    for f in ("BT-115", "ust_position", "BT-110"):
        t = ce.FELD_TOOLTIP[f]
        assert len(t) <= 160 and "BT-" not in t and "Kontrolle" not in t
    assert ce.FELD["BT-115"][1] == "Zahlbetrag" and ce.FELD["ust_position"][1] == "USt-Betrag je Zeile"


def test_spaltenvorschlag_erkennt_neue_felder():
    z = ce.spalten_vorschlagen(["Rechnungsnummer", "Zahlbetrag", "USt-Betrag"])
    assert z.get("BT-115") == "Zahlbetrag" and z.get("ust_position") == "USt-Betrag"


# ------------------------------------------------------------------ PDF-Anlernen: Umsatzsteuer Pflicht
def test_pdf_anlernen_umsatzsteuer_pflicht():
    from fakturafalter import anlernen

    assert "BT-110" in anlernen.PFLICHT
    assert anlernen.FELDER["BT-110"][2] is True
