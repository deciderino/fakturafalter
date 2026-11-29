# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc4 (L05): Steuerspalte „0 %“ plus eigene Spalte „Steuerhinweis“ ergibt je Rechnung den richtigen Steuerfall
(Reverse Charge usw.) – ohne erkennbaren Grund bleibt es „Zu prüfen“, nie geraten. Fiktive Daten."""
import pytest

from fakturafalter import cii, validierung
from fakturafalter import csv_einrichtung as ce
from fakturafalter.konfig import lade_konfig

from .conftest import BEISPIELE
from .test_rc3_csv_still import _lesen, _schreiben, _texte

pytestmark = pytest.mark.filterwarnings("ignore")

KOPF = ("Rechnungsnummer;Rechnungsdatum;Kundenname;Straße;PLZ;Ort;Kunde-USt-IdNr.;Bezeichnung;Menge;Einheit;"
        "Einzelpreis;Steuersatz;Steuerhinweis;Summe USt")
RC = "Steuerschuldnerschaft des Leistungsempfängers (Reverse Charge, § 13b UStG)"


def _zeile(satz, hinweis, nr="RE-1", ust="0,00"):
    return (f"{nr};02.11.2026;Beispiel Bau GmbH;Weg 1;12345;Musterstadt;DE123456788;Bauleistung;1;Stück;100,00;"
            f"{satz};{hinweis};{ust}")


def _lauf(tmp_path, zeilen, name="rc.csv", kopf=KOPF):
    """Wie der Assistent: Spalten vorschlagen, Steuerwerte mit Kenntnis der Hinweisspalte vorschlagen, Profil bauen."""
    pfad = _schreiben(tmp_path, kopf + "\n" + "\n".join(zeilen) + "\n", name)
    fmt = ce.format_erkennen(pfad)
    z = ce.spalten_vorschlagen(fmt.kopf, fmt.zeilen)
    st = ce.steuer_vorschlag(ce.spalte(fmt, z["steuer"]), mit_hinweis=bool(z.get("steuerhinweis")))
    eh = ce.einheiten_vorschlag(ce.spalte(fmt, z["BT-130"])) if z.get("BT-130") else {}
    prof = ce.profil_bauen("t", pfad, fmt, z, st, eh)
    rs = _lesen(pfad, prof, lade_konfig(BEISPIELE / "konfiguration.yaml"))
    return rs, z, st, prof


def test_null_prozent_mit_hinweisspalte_wird_vorgeschlagen(tmp_path):
    _rs, z, st, prof = _lauf(tmp_path, [_zeile("0 %", RC)])
    assert z["steuerhinweis"] == "Steuerhinweis" and st == {"0 %": ce.HINWEIS_WAHL}
    assert prof["mappings"]["steuer"]["0 %"] == {"fall": "hinweis"}


def test_ohne_hinweisspalte_bleibt_null_prozent_unklar(tmp_path):
    kopf = KOPF.replace(";Steuerhinweis", "")
    z0 = _zeile("0 %", "").replace(";;", ";")
    _rs, _z, st, _p = _lauf(tmp_path, [z0], "ohne.csv", kopf)
    assert st == {"0 %": "prüfen"}  # wie bisher: nichts raten


@pytest.mark.parametrize("hinweis, kategorie", [
    (RC, "AE"),
    ("Reverse Charge", "AE"),
    ("Steuerfreie innergemeinschaftliche Lieferung (§ 4 Nr. 1b UStG)", "K"),
    ("Steuerfreie Ausfuhrlieferung (§ 4 Nr. 1a UStG)", "G"),
])
def test_hinweistext_entscheidet_den_steuerfall(tmp_path, hinweis, kategorie):
    (r,), _z, _st, _p = _lauf(tmp_path, [_zeile("0 %", hinweis)], f"{kategorie}.csv")
    assert {p.steuer.kategorie for p in r.positionen} == {kategorie}, _texte(r)
    assert r.steuerhinweis == hinweis and r.summen.ust == 0
    assert r.status == "ok", _texte(r)


def test_je_rechnung_entscheidet_der_text_und_19_prozent_bleibt_regelbesteuert(tmp_path):
    rs, _z, st, _p = _lauf(tmp_path, [_zeile("0 %", RC, "RE-1"), _zeile("19 %", "", "RE-2", "19,00")], "mix.csv")
    assert st == {"0 %": ce.HINWEIS_WAHL, "19 %": "19 %"}
    assert [rs[0].positionen[0].steuer.kategorie, rs[1].positionen[0].steuer.kategorie] == ["AE", "S"]
    assert [r.status for r in rs] == ["ok", "ok"], [_texte(r) for r in rs]


def test_null_prozent_ohne_erkennbaren_hinweis_geht_nach_zu_pruefen(tmp_path):
    for hinweis, name in (("", "leer.csv"), ("bitte beachten", "text.csv")):
        (r,), _z, _st, _p = _lauf(tmp_path, [_zeile("0 %", hinweis)], name)
        assert r.status == "pruefen", (hinweis, _texte(r))  # nie still als Regelbesteuerung oder Befreiung


@pytest.mark.validierung
@pytest.mark.skipif(not all(validierung.verfuegbar().values()), reason="KoSIT nicht vorhanden")
def test_reverse_charge_aus_hinweisspalte_ist_kosit_gueltig(tmp_path):
    (r,), _z, _st, _p = _lauf(tmp_path, [_zeile("0 %", RC)])
    x = tmp_path / "rc.xml"
    x.write_bytes(cii.erzeugen(r))
    assert "<ram:CategoryCode>AE</ram:CategoryCode>" in x.read_text(encoding="utf-8")
    (erg,) = validierung.kosit([x])
    assert erg.gueltig, erg


@pytest.mark.parametrize("kopf", ["Kunde-USt-IdNr.", "Kunden USt-IdNr", "Käufer-USt-IdNr.", "USt-IdNr. Kunde"])
def test_kunden_ust_id_spalte_wird_erkannt(kopf):
    """Für Reverse Charge nötig (BR-AE-02); die Spalte „Kunde-USt-IdNr.“ blieb vor rc4 unzugeordnet."""
    assert ce.spalten_vorschlagen(["Rechnungsnummer", kopf]).get("BT-48") == kopf

