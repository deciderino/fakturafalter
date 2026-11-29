# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc4, Befund 2: Windows-1252 oder DOS (cp850)? cp850 nur bei eindeutiger DOS-Evidenz, im Zweifel Windows-1252 + Hinweis."""

import pytest

from fakturafalter import werte

# ohne deutsche Umlaute/ß: nur akzentuierte Zeichen anderer Sprachen (rc3: „Novák“ wurde „Novßk“)
WIN = ["Novák GmbH", "Café á", "Žižka a Šmíd", "Bílá Hora s.r.o.", "Garcia Sánchez S.L.", "René Dupré SARL",
       "Peña Hnos.", "Škoda Auto a.s.", "Sørensen & Søn A/S", "Ångström AB", "Cédric Brûlé", "Mañana Ltda.",
       "Kovács Kft.", "Müller & Söhne GmbH", "Weiß Bäckerei", "Preis 12,50 € netto", "Don’t stop", "20 °C „Test“"]
DOS = ["Müller GmbH", "Käserei Böhm", "Hauptstraße 5", "Großhandel Fuß & Söhne", "Österreich Straße 3",
       "Weiß GmbH", "Fußball Köln", "Mühlenweg 12 – Maß", "Gärtnerei Schön"]


@pytest.mark.parametrize("text", WIN)
def test_windows1252_bleibt_windows1252(text):
    t, kod = werte.dekodieren(text.encode("cp1252"))
    assert (t, kod) == (text, "cp1252")


@pytest.mark.parametrize("text", [x for x in DOS if "–" not in x])
def test_dos_deutsch_wird_cp850(text):
    t, kod = werte.dekodieren(text.encode("cp850"))
    assert (t, kod) == (text, "cp850")


def test_dos_mit_langem_gedankenstrich_gibt_es_nicht_in_cp850():
    # „–“ gibt es in cp850 nicht; der Fall zeigt nur, dass echte DOS-Dateien ASCII-Striche nutzen
    t, kod = werte.dekodieren("Mühlenweg 12 - Maß".encode("cp850"))
    assert kod == "cp850" and t == "Mühlenweg 12 - Maß"


@pytest.mark.parametrize("text", ["Novák GmbH", "Café á", "Šmíd s.r.o.", "Škoda Auto a.s."])
def test_im_zweifel_unsicher_gemeldet(text):
    assert werte.kodierung_unsicher(text.encode("cp1252")) is True


@pytest.mark.parametrize("text", ["Müller GmbH", "Hauptstraße 5", "Sørensen & Søn A/S", "Weiß Bäckerei", "Rechnung 1"])
def test_eindeutige_faelle_sind_nicht_unsicher(text):
    for kod in ("cp1252", "cp850", "utf-8"):
        try:
            roh = text.encode(kod)
        except UnicodeEncodeError:
            continue
        assert werte.kodierung_unsicher(roh) is False, (text, kod)


def test_utf8_bleibt_utf8():
    assert werte.dekodieren("Novák Müller".encode("utf-8")) == ("Novák Müller", "utf-8")


def test_ende_zu_ende_kundenname_novak(tmp_path, konfig):
    from .test_rc3_csv_still import KOPF, ZEILE, _assistent, _lesen

    pfad = tmp_path / "n.csv"
    text = (KOPF + "\n" + ZEILE.replace("Beispiel Handel GmbH", "Novák GmbH") + "\n").replace("Stück", "Stk")
    pfad.write_bytes(text.replace("Straße", "Strasse").encode("cp1252"))
    fmt, _z, p = _assistent(pfad)
    assert fmt.kodierung_unsicher is True
    (r,) = _lesen(pfad, p, konfig)
    assert r.kaeufer.name == "Novák GmbH" and r.status == "ok"
