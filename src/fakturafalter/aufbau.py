# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Gemeinsamer Schritt aller Adapter: Rohfelder -> Rechnung (EN-16931-Modell) + Stammdaten."""

from __future__ import annotations

import calendar
import copy
import re
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from . import feldkatalog, sicht, steuerfaelle, zahlungsziel
from .konfig import (
    Konfig,
    bemerkungen_aus,
    kunden_namen,
    partei_aus,
    xrechnung_treffer,
    zahlung_aus,
)
from .modell import (
    Anhang,
    Herkunft,
    Klassifizierung,
    Merkmal,
    Partei,
    Position,
    Rechnung,
    Rechnungsbezug,
    Steuer,
    SteuerQuelle,
    Zahlungsempfaenger,
    ZuAbschlag,
)

# Rohfeld: (wert, Herkunft) – wert bereits typisiert (str/Decimal/date)
Roh = dict[str, tuple[object, Herkunft]]

# Käuferfelder, die ein Profil direkt aus der Quelle liefern darf.
# Schlüssel = Feldname im Profil, Wert = Attributpfad in Partei.
KAEUFER_FELDER = {
    "BT-44": "name",
    "BT-50": "anschrift.strasse",
    "BT-51": "anschrift.zusatz",
    "BT-163": "anschrift.zeile3",
    "BT-53": "anschrift.plz",
    "BT-52": "anschrift.ort",
    "BT-55": "anschrift.land",
    "BT-48": "ust_id",
    "BT-47": "register",  # ab 0.9.7: Registerkennung des Käufers (Reverse Charge ohne USt-IdNr.)
    "BT-49": "elektronische_adresse",
    "BT-56": "kontakt_name",
    "BT-57": "kontakt_telefon",
    "BT-58": "kontakt_email",
}
AUSGABEFORMATE = ("ZUGFERD_EN16931", "XRECHNUNG_CII", "XRECHNUNG_UBL")

# Belegart in der Quelle -> BT-3 (UNTDID 1001). Ein Profil kann unter ``mappings.belegart`` ergänzen.
BELEGART = {
    "re": "380",
    "rg": "380",
    "rechnung": "380",
    "invoice": "380",
    "380": "380",
    "gs": "381",
    "gutschrift": "381",
    "creditnote": "381",
    "credit note": "381",
    "381": "381",
    "ko": "384",
    "korrektur": "384",
    "rechnungskorrektur": "384",
    "korrekturrechnung": "384",
    "384": "384",
    "ar": "386",
    "anzahlung": "386",
    "anzahlungsrechnung": "386",
    "386": "386",
    "tr": "326",
    "teilrechnung": "326",
    "326": "326",
    "schlussrechnung": "380",
    # ab rc4 (L03): weitere Codes der UNTDID 1001, die XRechnung zulässt (BR-DE-17). „Gutschrift“ bleibt 381 (Q-C):
    # wer das Gutschriftverfahren (389) meint, trägt „389“ oder „Gutschriftverfahren“ ein.
    "389": "389",
    "gutschriftverfahren": "389",
    "selbstfakturierung": "389",
    "self-billing": "389",
    "875": "875",
    "876": "876",
    "877": "877",
}
# Zahlungsart in der Quelle -> BT-81 (UNTDID 4461)
ZAHLUNGSART = {
    "ue": "58",
    "überweisung": "58",
    "ueberweisung": "58",
    "sepa-überweisung": "58",
    "58": "58",
    "30": "30",
    "ls": "59",
    "lastschrift": "59",
    "sepa-lastschrift": "59",
    "sepa lastschrift": "59",
    "einzug": "59",
    "bankeinzug": "59",
    "59": "59",
    "49": "49",
    "bar": "10",
    "barzahlung": "10",
    "10": "10",
    "karte": "48",
    "kartenzahlung": "48",
    "ec": "48",
    "48": "48",
    "kreditkarte": "54",
    "54": "54",
    "paypal": "68",
    "68": "68",
    "verrechnung": "97",
    "97": "97",
}
# Zeilenart einer Position: Rabatt-/Zuschlagszeilen werden zu Nachlässen/Zuschlägen auf Belegebene (BG-20/21)
ZEILENART = {
    "rabatt": "rabatt",
    "nachlass": "rabatt",
    "abschlag": "rabatt",
    "r": "rabatt",
    "discount": "rabatt",
    "zuschlag": "zuschlag",
    "z": "zuschlag",
    "fracht": "zuschlag",
    "versand": "zuschlag",
    "porto": "zuschlag",
    "verpackung": "zuschlag",
    "charge": "zuschlag",
    "p": "",
    "position": "",
    "artikel": "",
    "": "",
}
FRACHT = ("fracht", "versand", "porto", "lieferung")


def _code(
    mapping: dict | None, eingebaut: dict[str, str], wert, was: str, r: Rechnung, feld: str
) -> str | None:
    """Text aus der Quelle -> Code (Profil-Mapping vor eingebauter Liste); unbekannt -> „prüfen“, None."""
    t = str(wert).strip()
    for k, v in (mapping or {}).items():
        if str(k).strip().lower() == t.lower():
            return str(v)
    if t.lower() in eingebaut:
        return eingebaut[t.lower()]
    r.hinweis("pruefen", f"{was} „{t}“ ist nicht zugeordnet", feld)
    return None


def _de(d: Decimal) -> str:
    """−5,00 (deutsche Schreibweise, Minuszeichen) – für Hinweistexte."""
    t = f"{abs(d):.2f}".replace(".", ",")
    return ("−" if d < 0 else "") + t


def _vorzeichen_info(r: Rechnung, art: str, wert, feld: str, ist_betrag: bool = True) -> None:
    """Ab rc4 (Fall D, Q14): Rabatt/Zuschlag werden als Betrag gelesen, das Vorzeichen der Quelle zählt nicht. Ein negativer
    Wert ist üblich („Rabatt −5,00“) und bleibt – wird aber gemeldet, damit nichts still umgedreht wird."""
    if wert is None or wert >= 0:
        return
    einheit = "" if ist_betrag else " %"
    r.hinweis("info", f"{art} {_de(wert)}{einheit} in der Quelle: als {art} von {_de(abs(wert))}{einheit} gelesen "
              "(das Vorzeichen der Quelle zählt nicht)", feld)


def _katalog_code(r: Rechnung, roh, bt: str, pos=None) -> str:
    """Code aus dem Feldkatalog (z. B. Grund-Code BT-98): Großbuchstaben/Ziffern, höchstens 4 Zeichen. Ob der Code in
    der Liste des Standards steht, prüft der KoSIT-Validator am Ende; leer = nichts gesetzt."""
    if roh is None or str(roh).strip() == "":
        return ""
    v = str(roh).strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{1,4}", v):
        r.hinweis("pruefen", f"Code „{roh}“ ({bt}) ist kein gültiger Code – nicht übernommen",
                  f"Pos {pos} {bt}" if pos else bt)
        return ""
    return v


def _katalog_anwenden(r: Rechnung, wert) -> None:
    """Ab rc4: die Felder des Feldkatalogs mit einem Attributpfad (``feldkatalog.KATALOG``) setzen – ein Setter für alle,
    Typ und Code werden geprüft. Felder mit eigener Logik (BT-9, BT-20/21/22, BT-98/105, BT-122/123, BT-140/145,
    BT-157-1, BT-158-1/2) stehen an ihrer Stelle in ``rechnung_bauen``."""
    for k in feldkatalog.KATALOG:
        if not k.ziel or k.ebene != "kopf":
            continue
        roh = wert(k.bt)
        if roh is None or str(roh).strip() == "":
            continue
        if k.typ == "zahl":
            v = _dez(roh)
            if v is None:
                r.hinweis("pruefen", f"{k.name}: „{roh}“ ist keine Zahl – nicht übernommen", k.bt)
                continue
        elif k.typ == "code":
            v = _katalog_code(r, roh, k.bt)
            if not v:
                continue
        else:
            v = str(roh).strip()
        feldkatalog.attribut_setzen(r, k.ziel, v)
    if wert("BT-49-1") is not None and not (r.kaeufer.elektronische_adresse or "").strip():
        r.hinweis("pruefen", "Schema der E-Rechnungsadresse (BT-49-1) ohne E-Rechnungsadresse (BT-49): nicht übernommen",
                  "BT-49")
        r.kaeufer.elektronische_adresse_schema = ""
    kennung, register = str(wert("BT-60", "") or "").strip(), str(wert("BT-61", "") or "").strip()
    if kennung or register:
        if r.zahlungsempfaenger is None:
            r.hinweis("pruefen", "Kennung oder Registernummer des Zahlungsempfängers (BT-60/BT-61) ohne dessen Namen "
                      "(BT-59): nicht übernommen. Bitte „Zahlungsempfänger“ zuordnen", "BT-59")
        else:
            r.zahlungsempfaenger.kennung = kennung or r.zahlungsempfaenger.kennung
            r.zahlungsempfaenger.register = register or r.zahlungsempfaenger.register


def _faelligkeit(r: Rechnung, wert, kopf: dict, faellig_druck) -> date | None:
    """Ab rc4 (Fall E, Q13): festes Fälligkeitsdatum (BT-9) aus der Quelle. Es hat Vorrang vor dem Zahlungsziel des
    Profils. Liefert die Quelle zusätzlich Tage (oder der Zahlungstext ein Datum) und die passen nicht zusammen,
    geht die Rechnung nach „Zu prüfen“. Nur das Datum geliefert: die Tage werden daraus abgeleitet."""
    roh = wert("BT-9")
    if roh is None:
        return None
    if not isinstance(roh, date):
        r.hinweis("pruefen", f"Fälligkeitsdatum „{roh}“ nicht lesbar", "BT-9")
        return None
    r.herkunft["BT-9"] = kopf["BT-9"][1]
    tage = wert("zahlungsziel_tage")
    if r.datum and roh < r.datum:
        r.hinweis("pruefen", f"Fälligkeitsdatum {roh:%d.%m.%Y} liegt vor dem Rechnungsdatum {r.datum:%d.%m.%Y}", "BT-9")
    if tage is not None and r.datum:
        erwartet = r.datum + timedelta(days=int(Decimal(str(tage))))
        if erwartet != roh:
            r.hinweis("pruefen", f"Fälligkeitsdatum {roh:%d.%m.%Y} und Zahlungsziel {int(Decimal(str(tage)))} Tage "
                      f"(= {erwartet:%d.%m.%Y}) passen nicht zusammen – bitte in der Quelle klären", "BT-9")
    if faellig_druck and faellig_druck != roh:
        r.hinweis("pruefen", f"Fälligkeitsdatum {roh:%d.%m.%Y} und das Datum im Zahlungstext "
                  f"{faellig_druck:%d.%m.%Y} weichen ab – bitte klären", "BT-9")
    elif tage is None and r.zahlung.ziel_tage is not None and r.datum \
            and r.datum + timedelta(days=int(r.zahlung.ziel_tage)) != roh:
        r.hinweis("info", f"Fälligkeitsdatum {roh:%d.%m.%Y} aus der Quelle gilt (Vorrang vor dem Zahlungsziel "
                  f"{r.zahlung.ziel_tage} Tage aus dem Profil)", "BT-9")
    if tage is None and r.datum and roh >= r.datum:
        r.zahlung.ziel_tage = (roh - r.datum).days
    if "{zahlungsziel_tage}" in r.zahlung.bedingungen and "BT-20" not in kopf:
        r.zahlung.bedingungen = f"Zahlbar bis {roh:%d.%m.%Y} ohne Abzug."
    return roh


def _dez(v) -> Decimal | None:
    if v is None or v == "":
        return None
    try:
        return Decimal(str(v).replace("%", "").replace(",", ".").strip())
    except ArithmeticError:
        return None


def _setzen(p: Partei, pfad: str, wert: str) -> None:
    ziel, _, attr = pfad.rpartition(".")
    setattr(getattr(p, ziel) if ziel else p, attr, wert)


def stammdaten_aus_definition(
    definition: dict, konfig: Konfig
) -> tuple[Partei, object, list[tuple[str, str]], bool]:
    """Verkäufer, Zahlung, Bemerkungen: Konfiguration, überschrieben durch die Blöcke ``verkaeufer``,
    ``zahlung`` und ``bemerkungen`` im Profil bzw. in der Vorlage (falls vorhanden).
    -> (verkaeufer, zahlung, bemerkungen, aus_profil)"""
    vk = definition.get("verkaeufer")
    zb = definition.get("zahlung")
    verkaeufer = partei_aus(vk, konfig.absender) if vk else copy.deepcopy(konfig.absender)
    basis = copy.deepcopy(konfig.zahlung)
    if vk and not (zb or {}).get("kontoinhaber"):
        basis.kontoinhaber = ""  # anderer Verkäufer -> Kontoinhaber = dessen Name (siehe unten)
    zahlung = zahlung_aus(zb, basis) if zb else basis
    bem = (
        bemerkungen_aus(definition["bemerkungen"])
        if definition.get("bemerkungen") is not None
        else list(konfig.bemerkungen)
    )
    return verkaeufer, zahlung, bem, bool(vk or zb)


def _map(mapping: dict, wert: str, was: str, r: Rechnung, feld: str):
    m = mapping or {}
    if wert in m:
        return m[wert], True
    # tolerant: ohne Punkt / Groß-Klein
    for k, v in m.items():
        if str(k).rstrip(".").lower() == str(wert).rstrip(".").lower():
            return v, True
    aktion = m.get("unbekannt", "pruefen")
    if aktion == "allgemein":  # Einheit: allgemeine Liste („Stk.“ -> H87), sonst prüfen
        from .pdferkennung import einheit_code

        if code := einheit_code(str(wert)):
            return code, True
        aktion = "pruefen"
    if aktion == "satz":  # Steuer: Spalte enthält den Satz („19“, „7,00 %“) -> Kategorie S
        try:
            n = Decimal(str(wert).replace("%", "").replace(",", ".").strip())
        except ArithmeticError:
            n = Decimal(0)
        if n > 0:
            return {"BT-151": "S", "BT-152": n.normalize()}, True
        aktion = "pruefen"
    if aktion in ("pruefen", "fehler"):
        r.hinweis(
            "pruefen" if aktion == "pruefen" else "fehler",
            f"{was} „{wert}“ ist nicht zugeordnet",
            feld,
        )
        return None, False
    return aktion, True  # fester Ersatzwert, z.B. C62


def _monat(v) -> tuple[date, date] | None:
    """Leistungsmonat (§ 31 Abs. 4 UStDV) -> (erster, letzter Tag). Akzeptiert date/datetime (beliebiger Tag
    im Monat) oder Text „2026-10“, „10/2026“, „10.2026“, „102026“."""
    if isinstance(v, datetime):
        v = v.date()
    if isinstance(v, date):
        j, m = v.year, v.month
    else:
        t = str(v).strip()
        a = re.fullmatch(r"(\d{4})-(\d{1,2})", t)
        b = re.fullmatch(r"(\d{1,2})[./]?(\d{4})", t)
        if a:
            j, m = int(a[1]), int(a[2])
        elif b:
            j, m = int(b[2]), int(b[1])
        else:
            return None
        if not 1 <= m <= 12:
            return None
    return date(j, m, 1), date(j, m, calendar.monthrange(j, m)[1])


def _einheit_annehmen(pos: Position, definition: dict, r: Rechnung) -> None:
    """Leere Einheit bei Menge und Preis optional durch Stück (H87) ersetzen.

    Nur wenn ``aufbau.einheit_fehlt_stueck`` gesetzt ist. Kein Prüffall, nur ein
    Hinweis. Kommentarzeilen kommen hier nicht an (keine Position).
    """
    if (pos.einheit or "").strip():
        return
    if not (definition.get("aufbau") or {}).get("einheit_fehlt_stueck"):
        return
    if pos.menge in (None, 0) or pos.einzelpreis is None:
        return
    pos.einheit = "H87"
    if not str(pos.einheit_roh or "").strip():
        pos.einheit_roh = "Stück"
    pos.einheit_angenommen = True
    r.hinweis("warnung", "Einheit fehlte, Stück angenommen", f"Pos {pos.nr} BT-130")


def sicht_konfig(definition: dict) -> dict:
    """Darstellung auf der Sichtseite aus dem Profil; fehlende Schlüssel = Defaults."""
    s = dict(definition.get("sicht") or {})
    s.setdefault("positionsnummer", True)
    s.setdefault("einheit", "kurz")  # kurz | csv
    s.setdefault("menge_exakt", True)
    s.setdefault("kommentar_ohne_bezeichnungen", False)
    s.setdefault("felder", {})
    return s


def rechnung_bauen(
    kopf: Roh, positionen: list[Roh], definition: dict, konfig: Konfig, quelle: str
) -> Rechnung:
    r = Rechnung(quelle=quelle)
    # ab rc3: CSV/Excel und PDF (alle Wege laufen hier durch) müssen die Umsatzsteuer liefern – Summe USt, USt je
    # Zeile, Steuerblock oder Brutto/Zahlbetrag; nur 0-%-Rechnungen brauchen keine (rechnen._steuer_ermitteln)
    r.steuer_pflicht = True
    r.sicht = sicht_konfig(definition)
    mappings = definition.get("mappings", {})
    stamm = stammdaten_aus_definition(definition, konfig)
    ku = stamm[0].kleinunternehmer  # § 19 UStG: alle Positionen E/0 mit Hinweistext

    def wert(feld, default=None):
        v = kopf.get(feld)
        if v is None or v[0] in (None, ""):
            return default
        r.herkunft[feld] = v[1]
        return v[0]

    r.nummer = str(wert("BT-1", ""))
    r.datum = wert("BT-2")
    r.art = str(wert("BT-3", "380"))
    r.waehrung = waehrung_code(wert("BT-5", "EUR"))
    r.steuerhinweis = " ".join(str(wert("steuerhinweis", "") or "").split())
    _kurs_setzen(r, wert)
    r.leistungsdatum = wert("BT-72")
    r.leistung_von = wert("BT-73")  # BG-14 Rechnungszeitraum
    r.leistung_bis = wert("BT-74")
    lm = wert("leistungsmonat")  # § 31 Abs. 4 UStDV: Kalendermonat genügt
    if lm is not None:
        monat = _monat(lm)
        if monat:
            r.leistung_von = r.leistung_von or monat[0]
            r.leistung_bis = r.leistung_bis or monat[1]
        else:
            r.hinweis(
                "pruefen", f"Leistungsmonat „{lm}“ nicht lesbar (erwartet z. B. 10/2026)", "BG-14"
            )
    r.bestellnummer = str(wert("BT-13", "") or "")
    r.kundennummer = str(wert("kundennummer", "") or "")
    if wert("belegart") is not None:  # „GS“/„Gutschrift“ -> 381 usw.
        r.art = (
            _code(mappings.get("belegart"), BELEGART, wert("belegart"), "Belegart", r, "BT-3")
            or r.art
        )
    if wert("BT-25") is not None:  # BG-3 Rechnungsbezug (Gutschrift/Korrektur)
        r.bezuege.append(Rechnungsbezug(str(wert("BT-25")).strip(), wert("BT-26")))
    ref = r.referenzen
    for k, attr in (
        ("BT-11", "projekt"),
        ("BT-12", "vertrag"),
        ("BT-14", "auftrag"),
        ("BT-15", "wareneingang"),
        ("BT-16", "lieferschein"),
        ("BT-17", "ausschreibung"),
        ("BT-18", "objekt"),
        ("BT-19", "buchung"),
    ):
        if wert(k) is not None:
            setattr(ref, attr, str(wert(k)).strip())
    lf = r.lieferung
    for k, attr in (("BT-70", "name"), ("BT-71", "ort_id")):
        if wert(k) is not None:
            setattr(lf, attr, str(wert(k)).strip())
    for k, attr in (
        ("BT-75", "strasse"),
        ("BT-76", "zusatz"),
        ("BT-78", "plz"),
        ("BT-77", "ort"),
        ("BT-80", "land"),
    ):
        if wert(k) is not None:
            setattr(lf.anschrift, attr, str(wert(k)).strip())
    if lf.anschrift and not lf.anschrift.land:
        lf.anschrift.land = "DE"
    r_bemerkung = str(wert("BT-22", "") or "").strip()
    if wert("BT-124") is not None:  # BG-24: Link auf eine Unterlage (ab rc4 mit Kennung BT-122, Beschreibung BT-123)
        r.anhaenge.append(
            Anhang(kennung=str(wert("BT-122", "") or "").strip() or "Anlage",
                   beschreibung=str(wert("BT-123", "") or "").strip() or "Unterlage",
                   uri=str(wert("BT-124")).strip())
        )
    elif wert("BT-122") is not None or wert("BT-123") is not None:
        r.hinweis("pruefen", "Kennung oder Beschreibung der Unterlage (BT-122/BT-123) ohne Link auf die Unterlage "
                  "(BT-124): nicht übernommen. Bitte den Link zuordnen", "BT-124")
    if wert("BT-113") is not None:  # ab rc4 (Fall D, Q11): nie still umdrehen – negativ ist unklar
        r.vorausbezahlt = Decimal(str(wert("BT-113")))
        if r.vorausbezahlt < 0:
            r.hinweis("pruefen", f"Anzahlung {_de(r.vorausbezahlt)}: Vorzeichen unklar (Abzug oder Rückzahlung?) – "
                      "bitte in der Quelle klären", "BT-113")
    for zu, k_proz, k_betrag, k_grund in (
        (False, "BT-94", "BT-92", "BT-97"),
        (True, "BT-101", "BT-99", "BT-104"),
    ):
        proz, betrag = _dez(wert(k_proz)), _dez(wert(k_betrag))
        if proz or betrag:
            _vorzeichen_info(r, "Zuschlag" if zu else "Rabatt", betrag if betrag else proz, k_betrag if betrag else k_proz,
                             bool(betrag))
            grund = str(wert(k_grund, "") or "") or ("Zuschlag" if zu else "Rabatt")
            bt_code = "BT-105" if zu else "BT-98"  # ab rc4: Grund-Code aus der Quelle (Feldkatalog)
            code = _katalog_code(r, wert(bt_code), bt_code)
            r.zu_abschlaege.append(
                ZuAbschlag(
                    zuschlag=zu,
                    betrag=abs(betrag) if betrag else None,
                    prozent=abs(proz) if proz and not betrag else None,
                    grund=grund,
                    grund_code=code or ("" if zu else "95"),
                )
            )
    for k in KONTROLL_FELDER:
        if k in kopf and kopf[k][0] not in (None, ""):
            r.kontrolle[k] = kopf[k][0]
    _steuerblock_uebernehmen(r, kopf)

    for nr, p in enumerate(positionen, 1):
        pos = Position()
        g = lambda f, d=None: p.get(f, (d,))[0] if p.get(f, (None,))[0] not in (None, "") else d  # noqa: E731
        za_art = ZEILENART.get(str(g("zeilenart", "") or "").strip().lower())
        if za_art is None:
            za_art = (
                _code(mappings.get("zeilenart"), {}, g("zeilenart"), "Zeilenart", r, f"Pos {nr}")
                or ""
            )
        if za_art:  # Rabatt-/Zuschlagszeile -> BG-20/BG-21
            _zeile_als_zu_abschlag(r, g, za_art, mappings, nr)
            continue
        if g("BT-126") not in (None, ""):
            pos.nr = str(g("BT-126")).strip()
        else:
            pos.nr = str(len(r.positionen) + 1)
        pos.artikelnummer = str(g("BT-155", "") or "")
        pos.bezeichnung = str(g("BT-153", "") or "")
        pos.menge = g("BT-129")  # None = fehlt -> Pflichtprüfung (keine stille 0)
        pos.einzelpreis = g("BT-146")
        roh_m = p.get("_menge_roh")
        pos.menge_roh = str(roh_m[0] if isinstance(roh_m, tuple) else (roh_m or ""))
        roh_e = p.get("_einheit_roh")
        pos.einheit_roh = str(roh_e[0] if isinstance(roh_e, tuple) else (roh_e or ""))
        if p.get("_menge_eins"):
            if (pos.menge is None or pos.menge == 0) and pos.einzelpreis is not None:
                pos.menge = Decimal(1)
                from .csv_zeilen import wert_ist_leer

                if not str(pos.menge_roh).strip() or wert_ist_leer(pos.menge_roh):
                    pos.menge_roh = "1"
        elif pos.einzelpreis is not None and (pos.menge is None or pos.menge == 0):
            from .csv_zeilen import wert_ist_leer as _leer

            if _leer(pos.menge_roh) or pos.menge is None:
                r.hinweis(
                    "pruefen",
                    "Menge fehlt oder ist 0, obwohl ein Preis steht",
                    f"Pos {pos.nr} BT-129",
                )
        pe = g("BT-149")  # Preiseinheit (optional, Standard 1)
        if pe is not None:
            try:
                pos.preiseinheit = Decimal(str(pe))
            except ArithmeticError:
                r.hinweis("pruefen", f"Preiseinheit „{pe}“ ist keine Zahl", f"Pos {pos.nr} BT-149")
        pos.kontrolle_gesamt = g("gesamtpreis_position")
        pos.ust_quelle = _dez(g("ust_position"))  # ab rc3: USt-Betrag je Zeile laut Quelle (Weg C)
        eh = g("BT-130", "")
        if eh and str(eh).strip():
            code, ok = _map(
                mappings.get("einheiten", {}), str(eh), "Einheit", r, f"Pos {pos.nr} BT-130"
            )
            pos.einheit = code or ""  # nicht zugeordnet -> bereits als Prüffall markiert
        _einheit_annehmen(pos, definition, r)
        st = g("steuer", "")
        if ku:
            pos.steuer = _ku_steuer(r, stamm[0], st, mappings, pos.nr)
        else:
            code, ok = _map(
                mappings.get("steuer", {}), str(st), "Steuerschlüssel", r, f"Pos {pos.nr} BT-151"
            )
            neu = steuer_aus_code(code, r.steuerhinweis)
            if neu is not None:
                pos.steuer = neu
            elif isinstance(code, dict):
                r.hinweis(
                    "pruefen",
                    "Steuerfall nicht bestimmbar: kein Steuerhinweis im Druck und kein Steuersatz",
                    f"Pos {pos.nr} BT-151",
                )
        _position_ergaenzen(pos, g, r)
        davor = p.get("_zeilen_davor")
        if isinstance(davor, tuple):
            davor = davor[0]
        if davor:
            pos.zeilen_davor = ["" if x is None else str(x) for x in davor]
        unten = p.get("_kommentar_unten")
        if isinstance(unten, tuple):
            unten = unten[0]
        if unten:
            pos.kommentar_unten = ["" if x is None else str(x) for x in unten]
        if not pos.bezeichnung:
            r.hinweis("pruefen", "Bezeichnung fehlt", f"Pos {pos.nr} BT-153")
        r.positionen.append(pos)
    _vorzeichen(r)
    _preis_stellen_anwenden(r, definition)

    # --- Stammdaten (Absender aus Profil/Konfig, Käufer aus der Quelle) --------
    r.verkaeufer, r.zahlung, r.bemerkungen, aus_profil = stamm
    r.herkunft["verkaeufer"] = Herkunft("profil" if aus_profil else "konfig", 1.0)
    r.herkunft["kaeufer"] = Herkunft("quelle", 1.0)
    aus_quelle = [f for f in KAEUFER_FELDER if wert(f) is not None]
    for f in aus_quelle:
        _setzen(r.kaeufer, KAEUFER_FELDER[f], str(wert(f)).strip())
    _namenszeilen(r, wert)
    for a in (r.kaeufer.anschrift, r.lieferung.anschrift):  # „Österreich“ -> AT
        if a.land and not re.fullmatch(r"[A-Z]{2}", a.land):
            a.land = steuerfaelle.land_code(a.land) or a.land
    _plz_auffuellen(r)
    _hausnummer_anhaengen(r, wert)
    la = r.lieferung.anschrift
    if la.land and not (r.lieferung.name or la.strasse or la.plz or la.ort or la.zusatz):
        # nur „Lieferland“ (BT-80) ohne Anschrift: gleiches Land wie der Käufer -> Käuferanschrift gilt (die
        # E-Rechnung übernimmt sie bei innergemeinschaftlicher Lieferung als Lieferanschrift)
        if la.land == (r.kaeufer.anschrift.land or "DE"):
            la.land = ""
        else:
            r.hinweis(
                "pruefen",
                (
                    f"Lieferland {la.land} weicht vom Land des Käufers ab – bitte die vollständige "
                    "Lieferanschrift (Name, Straße, PLZ, Ort) angeben."
                ),
                "BT-80",
            )
    if aus_quelle and not r.kaeufer.kennung:
        r.kaeufer.kennung = r.kundennummer  # BT-46
    if wert("BT-10") is not None:
        r.leitweg_id = str(wert("BT-10")).strip()
    faellig_druck = None
    if "BT-20" in kopf:  # Zahlungsbedingung aus der Quelle/dem Druck: gilt statt des Profils
        roh_bt20 = str(kopf["BT-20"][0] or "")
        stufen_q, klar_q, probleme_q = zahlungsziel.bt20_zerlegen(roh_bt20)
        for p_ in probleme_q:
            r.hinweis("pruefen", p_, "BT-20")
        zz = zahlungsziel.lesen(klar_q or roh_bt20)
        r.herkunft["BT-20"] = kopf["BT-20"][1]
        r.zahlung.bedingungen = (
            klar_q if (stufen_q or roh_bt20.lstrip().startswith("#")) else zz.text
        )
        r.zahlung.skonto = stufen_q
        r.zahlung.ziel_tage = zz.tage  # kein Zahlungsziel aus dem Profil, wenn der Druck eins trägt
        faellig_druck = zz.faellig
    else:
        r.herkunft["BT-20"] = Herkunft("profil", 1.0)  # Standardtext des Profils
    if wert("zahlungsziel_tage") is not None:
        r.zahlung.ziel_tage = int(Decimal(str(wert("zahlungsziel_tage"))))
    faellig_quelle = _faelligkeit(r, wert, kopf, faellig_druck)  # ab rc4 (Fall E): BT-9 vor Skonto/Text
    csv_skonto = any(
        wert(f) is not None
        for f in (
            "skonto_satz",
            "skonto_tage",
            "skonto_basisbetrag",
            "skonto_satz_2",
            "skonto_tage_2",
            "skonto_basisbetrag_2",
        )
    )
    stufen = _skonto_stufen(wert, r.zahlung.skonto, aus_csv=csv_skonto)
    if csv_skonto or (stufen and "BT-20" not in kopf):
        r.zahlung.skonto = stufen
        r.zahlung.bedingungen = zahlungsziel.aus_stufen(r.datum, stufen, r.zahlung.ziel_tage)
        if csv_skonto:
            r.herkunft["BT-20"] = Herkunft("csv:skonto", 1.0)
        else:
            r.herkunft["BT-20"] = Herkunft("profil", 1.0)
    bt44_offen = any(h.feld == "BT-44" for h in r.hinweise)  # z. B. Kundenname Zeile 1 fehlt
    if not bt44_offen and not r.kaeufer.name:
        r.hinweis("pruefen", "Name des Käufers fehlt", "BT-44")
    # Ausgabeformat fest im Profil? Standard ZUGFeRD EN 16931. Alter Schlüssel „aus_kundenstamm“ gilt als dieser Standard.
    fmt = str((definition.get("ausgabe") or {}).get("format") or "ZUGFERD_EN16931")
    if fmt == "aus_kundenstamm":
        fmt = "ZUGFERD_EN16931"
    if fmt in AUSGABEFORMATE:
        r.ausgabeformat = fmt
    elif fmt:
        r.hinweis("pruefen", f"Ausgabeformat „{fmt}“ im Profil unbekannt", "ausgabe.format")
    _xrechnung_aus_liste(r, konfig)

    if faellig_quelle:
        r.zahlung.faellig = faellig_quelle
    elif faellig_druck:
        r.zahlung.faellig = faellig_druck
    elif r.datum and r.zahlung.ziel_tage is not None:
        r.zahlung.faellig = r.datum + timedelta(days=int(r.zahlung.ziel_tage))
    if "{zahlungsziel_tage}" in r.zahlung.bedingungen:
        # ohne Zahlungsziel keine halbe Textvorlage („zahlbar innerhalb  Tagen“) – dann fehlt BT-20 sichtbar
        r.zahlung.bedingungen = (
            ""
            if r.zahlung.ziel_tage is None
            else r.zahlung.bedingungen.replace("{zahlungsziel_tage}", str(r.zahlung.ziel_tage))
        )
    if not r.zahlung.kontoinhaber:
        r.zahlung.kontoinhaber = r.verkaeufer.name
    bt21 = _katalog_code(r, wert("BT-21"), "BT-21")  # ab rc4: Betreff-Code der Bemerkung
    if r_bemerkung:
        r.bemerkungen = [*r.bemerkungen, (r_bemerkung, bt21)]
    elif bt21:
        r.hinweis("pruefen", "Betreff-Code der Bemerkung (BT-21) ohne Bemerkung (BT-22): nicht übernommen", "BT-21")
    _zahlung_aus_quelle(r, wert, mappings)
    _katalog_anwenden(r, wert)

    # --- Pflichtfelder / Sicherheit -------------------------------------------
    pflicht = {"BT-1": r.nummer, "BT-2": r.datum}
    for f, v in pflicht.items():
        if not v:
            r.hinweis("pruefen", "Pflichtfeld fehlt", f)
    # Leistungsdatum, Anschriften, Steuer, Zahlung usw.: siehe pflichtpruefung.py (läuft nach dem Rechnen)
    if not r.positionen:
        r.hinweis("pruefen", "keine Positionen gefunden", "BG-25")
    schwelle = konfig.schwelle
    for f, h in r.herkunft.items():
        if h.sicherheit < schwelle:
            r.hinweis(
                "pruefen", f"unsicher erkannt ({h.sicherheit:.2f} < {schwelle}) aus {h.quelle}", f
            )
    sicht.gutschrift_zahlung_setzen(r)
    return r


def waehrung_code(v) -> str:
    """„EUR“, „EURO“, „Euro“, „€“, „usd“, „$“, „US$“ -> ISO-4217-Code; Unbekanntes bleibt.

    Die Schreibweisen EURO, Euro, € und EUR werden einheitlich zu EUR (dokumentiert ab 0.9.11.2).
    """
    t = " ".join(str(v or "").split())
    n = t.replace(" ", "").casefold().replace("€", "eur").replace("euro", "eur")
    if n == "eur":
        return "EUR"
    if re.fullmatch(r"[A-Za-z]{3}", t):
        return t.upper()
    gef = steuerfaelle.waehrungen_im_text(t)
    return gef[0] if len(gef) == 1 else (t or "EUR")


def _kurs_setzen(r: Rechnung, wert) -> None:
    """Fremdwährung (ab 0.9.7): Kurs „1 EUR = x BT-5“ (Zahl oder Kurszeile), Kursdatum, USt in EUR (BT-111)."""
    k = wert("kurs")
    if k is not None:
        if isinstance(k, Decimal):
            r.kurs = k
        else:
            kurs, fw = steuerfaelle.kurs_lesen(str(k), r.waehrung)
            if kurs is None:
                kurs = steuerfaelle.dezimal(str(k))
            r.kurs = kurs
            if fw and fw != r.waehrung and r.waehrung == "EUR":
                r.waehrung = fw  # Kurszeile nennt die Rechnungswährung, die Quelle hatte keine
            if kurs is None:
                r.hinweis(
                    "pruefen", f"Umrechnungskurs „{k}“ nicht lesbar (erwartet z. B. 1,0850)", "kurs"
                )
    kd = wert("kursdatum")
    if kd is not None:
        r.kursdatum = kd if isinstance(kd, date) else None
    u = wert("BT-111")
    if u is not None:
        r.ust_eur_quelle = u if isinstance(u, Decimal) else steuerfaelle.dezimal(str(u))


def steuer_aus_code(code, hinweis: str = "") -> Steuer | None:
    """Steuer-Mapping eines Profils -> Steuer. Werte: {BT-151, BT-152, BT-120, BT-121}, ein Steuerfall („AE“,
    „K“, „G“, „O“, „KU“) oder {fall: AE, BT-120: Text}. Mit ``fall: hinweis`` entscheidet der Hinweistext der
    Rechnung (Druck), sonst gilt das Mapping selbst (Regelbesteuerung)."""
    if isinstance(code, str) and code in steuerfaelle.FAELLE:
        return steuerfaelle.steuer(code, hinweis if steuerfaelle.erkennen(hinweis) == code else "")
    if not isinstance(code, dict):
        return None
    fall = str(code.get("fall") or "")
    if fall == "hinweis":
        erkannt = steuerfaelle.erkennen(hinweis)
        if erkannt:
            return steuerfaelle.steuer(erkannt, hinweis)
        if "BT-152" not in code:
            return None  # kein Hinweis im Druck und kein Satz: nicht raten
    elif fall in steuerfaelle.FAELLE:
        passt = hinweis if steuerfaelle.erkennen(hinweis) == fall else ""
        return steuerfaelle.steuer(fall, str(code.get("BT-120") or "") or passt)
    return Steuer(
        str(code.get("BT-151", "S")),
        Decimal(str(code.get("BT-152", 0))),
        str(code.get("BT-120", "") or ""),
        str(code.get("BT-121", "") or ""),
    )


def _ku_steuer(r: Rechnung, vk, st, mappings: dict, nr: str) -> Steuer:
    """Kleinunternehmer: jede Position E/0 mit Hinweistext. Liefert die Quelle trotzdem einen Satz > 0, hält die
    Rechnung an (nicht still überschreiben)."""
    if st not in (None, ""):
        code = (mappings.get("steuer") or {}).get(str(st))
        if code is None and str(st).replace(",", ".").replace("%", "").strip() not in (
            "0",
            "0.0",
            "0.00",
        ):
            try:
                satz = Decimal(str(st).replace("%", "").replace(",", ".").strip())
            except ArithmeticError:
                satz = None
            if satz:
                code = {"BT-151": "S", "BT-152": satz}
        alt = steuer_aus_code(code, r.steuerhinweis) if code is not None else None
        if alt is not None and alt.kategorie == "S" and alt.satz > 0:
            r.hinweis(
                "pruefen",
                (
                    f"Absender ist Kleinunternehmer (§ 19 UStG), die Quelle nennt für Position {nr} "
                    f"aber {alt.satz:g} % Umsatzsteuer – Einstellung oder Quelle prüfen."
                ),
                f"Pos {nr} BT-152",
            )
    return steuerfaelle.steuer("KU", vk.kleinunternehmer_text or "")


def _zelle(v) -> str:
    """Zelle für eine Namenszeile: Rand-Leerraum weg, innere Leerräume und Umbrüche -> ein Leerzeichen."""
    return " ".join(str(v or "").split())


def _namenszeilen(r: Rechnung, wert) -> None:
    """Kundenname 1–3: BT-44 ist Zeile 1 (auch die bisherige Einzelspalte „Kunde“),
    ``kunden_name_2``/``_3`` sind optional. In der XML steht in BT-44 alles mit je einem Leerzeichen verbunden,
    die Sichtseite zeigt jede belegte Zeile einzeln. Ohne Zeile 2/3 bleibt alles wie bisher.
    Zeile 2/3 ohne Zeile 1 rückt nicht nach oben: Hinweis „prüfen“ (BT-44)."""
    z2, z3 = _zelle(wert("kunden_name_2")), _zelle(wert("kunden_name_3"))
    if not (z2 or z3):
        return
    z1 = _zelle(wert("BT-44"))
    if not z1:
        r.hinweis(
            "pruefen",
            "Name des Käufers (Zeile 1) fehlt, obwohl Zeile 2 oder 3 belegt ist "
            "(Zeile 1 ist Pflicht; Zeile 2/3 rückt nicht nach oben)",
            "BT-44",
        )
        r.kaeufer.name, r.kaeufer.name_zeilen = "", []
        return
    zeilen = [z for z in (z1, z2, z3) if z]
    r.kaeufer.name_zeilen = zeilen
    r.kaeufer.name = " ".join(zeilen)


# Artikelmerkmale (BG-32) mit fester Bedeutung aus eigenen CSV-Spalten (ab 0.9.5)
MERKMAL_ZEICHNUNG = "Zeichnungsnummer"
MERKMAL_INDEX = "Index"


def _position_ergaenzen(pos: Position, g, r: Rechnung) -> None:
    """Freiwillige Positionsfelder (BT-127 … BT-161, BG-27/28) aus der Quelle."""
    pos.notiz = str(g("BT-127", "") or "")
    pos.beschreibung = str(g("BT-154", "") or "")
    pos.kaeufer_artikelnummer = str(g("BT-156", "") or "")
    if g("BT-157"):
        # ab rc4 (L04, Q-E): Das Schema 0160 (GTIN) gilt nur für eine Kennung im GTIN-Format (8/12/13/14 Ziffern); die
        # Prüfziffer meldet die Pflichtprüfung als Warnung. Alles andere ohne Schema (BT-157-1) geht nach „Zu prüfen“.
        kennung = str(g("BT-157")).strip()
        schema = str(g("BT-157-1", "") or "").strip()
        if not schema and re.fullmatch(r"\d{8}|\d{12,14}", re.sub(r"\s", "", kennung)):
            schema, kennung = "0160", re.sub(r"\s", "", kennung)  # GTIN, gedruckt oft in Blöcken („4006 3813 …“)
        if schema:
            pos.standard_id, pos.standard_schema = kennung, schema
        else:
            r.hinweis("pruefen", f"Position {pos.nr}: „{kennung}“ ist keine GTIN (8, 12, 13 oder 14 Ziffern) – ohne "
                      "Schema (BT-157-1) nicht übernommen. Bitte als Artikelnummer (BT-155) zuordnen oder eine gültige "
                      "GTIN liefern", f"Pos {pos.nr} BT-157")
    land = str(g("BT-159", "") or "").strip()
    pos.ursprungsland = steuerfaelle.land_code(land) if land else ""  # ab rc4: „Deutschland“ -> DE (ISO 3166-1)
    if land and not pos.ursprungsland:
        r.hinweis("pruefen", f"Position {pos.nr}: Herkunftsland „{land}“ (BT-159) ist kein Ländercode – nicht "
                  "übernommen. Bitte einen zweistelligen Code wie DE liefern", f"Pos {pos.nr} BT-159")
    pos.bestellposition = str(g("BT-132", "") or "")
    pos.objektkennung = str(g("BT-128", "") or "")
    pos.buchungsreferenz = str(g("BT-133", "") or "")
    pos.leistung_von, pos.leistung_bis = g("BT-134"), g("BT-135")
    if g("BT-158"):
        pos.klassifizierungen.append(
            Klassifizierung(str(g("BT-158")).strip(), str(g("BT-158-1", "ZZZ")).strip() or "ZZZ",
                            str(g("BT-158-2", "") or "").strip())
        )
    elif g("BT-158-1") is not None or g("BT-158-2") is not None:
        r.hinweis("pruefen", f"Position {pos.nr}: Schema oder Version der Klassifizierung (BT-158-1/-2) ohne "
                  "Klassifizierung (BT-158): nicht übernommen", f"Pos {pos.nr} BT-158")
    if g("BT-161"):
        pos.merkmale.append(Merkmal(str(g("BT-160", "Merkmal")), str(g("BT-161"))))
    for feld, name in (("zeichnungsnummer", MERKMAL_ZEICHNUNG), ("index", MERKMAL_INDEX)):
        w = " ".join(str(g(feld, "") or "").split())
        if w:  # optional: leer = kein Merkmal, keine Zeile
            pos.merkmale.append(Merkmal(name, w))
    if g("BT-148") is not None:
        pos.bruttopreis = Decimal(str(g("BT-148")))
    if g("BT-147") is not None:
        pos.preisrabatt = abs(Decimal(str(g("BT-147"))))
    proz, betrag = _dez(g("BT-138")), _dez(g("BT-136"))
    if proz or betrag:
        _vorzeichen_info(r, "Rabatt", betrag if betrag else proz, f"Pos {pos.nr} BT-136" if betrag else f"Pos {pos.nr} BT-138",
                         bool(betrag))
        pos.zu_abschlaege.append(
            ZuAbschlag(
                betrag=abs(betrag) if betrag else None,
                prozent=abs(proz) if proz and not betrag else None,
                grund=str(g("BT-139", "") or "Rabatt"),
                grund_code=_katalog_code(r, g("BT-140"), "BT-140", pos.nr) or "95",
            )
        )
    zb, zp = _dez(g("BT-141")), _dez(g("BT-143"))
    if zb or zp:
        _vorzeichen_info(r, "Zuschlag", zb if zb else zp, f"Pos {pos.nr} BT-141" if zb else f"Pos {pos.nr} BT-143",
                         bool(zb))
        pos.zu_abschlaege.append(
            ZuAbschlag(
                zuschlag=True,
                betrag=abs(zb) if zb else None,
                prozent=abs(zp) if zp and not zb else None,
                grund=str(g("BT-144", "") or "Zuschlag"),
                grund_code=_katalog_code(r, g("BT-145"), "BT-145", pos.nr),
            )
        )


def _zeile_als_zu_abschlag(r: Rechnung, g, art: str, mappings: dict, nr: int) -> None:
    """Rabatt- oder Zuschlagszeile (eigene Satzart/Zeilenart) -> Nachlass/Zuschlag auf Belegebene.
    Betrag: Positionsbetrag, sonst Menge × Preis, sonst Preis; das Vorzeichen in der Quelle zählt nicht."""
    text = str(g("BT-153", "") or "")
    betrag = _dez(g("gesamtpreis_position"))
    if betrag is None and _dez(g("BT-146")) is not None:
        betrag = _dez(g("BT-146")) * (_dez(g("BT-129")) or Decimal(1))
    proz = _dez(g("BT-138")) if betrag is None else None
    steuer = None
    st = g("steuer", "")
    if st:
        code, _ok = _map(
            mappings.get("steuer", {}), str(st), "Steuerschlüssel", r, f"Pos {nr} BT-151"
        )
        if isinstance(code, dict):
            steuer = Steuer(
                str(code.get("BT-151", "S")),
                Decimal(str(code.get("BT-152", 0))),
                str(code.get("BT-120", "") or ""),
                str(code.get("BT-121", "") or ""),
            )
    if betrag is None and proz is None:
        r.hinweis(
            "pruefen",
            f"{'Zuschlag' if art == 'zuschlag' else 'Rabatt'}szeile ohne Betrag",
            f"Pos {nr}",
        )
        return
    zu = art == "zuschlag"
    _vorzeichen_info(r, "Zuschlag" if zu else "Rabatt", betrag if betrag is not None else proz, f"Pos {nr}",
                     betrag is not None)
    code = ("FC" if any(w in text.lower() for w in FRACHT) else "ABL") if zu else "95"
    ust = _dez(g("ust_position"))  # ab rc3: USt-Betrag der Zeile laut Quelle; Vorzeichen wie beim Betrag egal
    r.zu_abschlaege.append(
        ZuAbschlag(
            zuschlag=zu,
            betrag=abs(betrag) if betrag is not None else None,
            prozent=abs(proz) if proz is not None else None,
            grund=text or ("Zuschlag" if zu else "Rabatt"),
            grund_code=code,
            steuer=steuer,
            ust_quelle=abs(ust) if ust is not None else None,
        )
    )


# Summen der Quelle (Kopf), die exakt gegengeprüft werden; BT-115 Zahlbetrag ab rc3
KONTROLL_FELDER = ("BT-109", "BT-110", "BT-112", "BT-115")


def _steuerblock_uebernehmen(r: Rechnung, kopf: Roh) -> None:
    """Steuerblock je Satz aus dem Block-Modus (ab rc3, optional): jede Zeile mit Satz und USt-Betrag (Netto
    freiwillig) wird eine Steuerzeile der Quelle; ``rechnen`` ordnet sie den Sätzen der Positionen zu und prüft
    exakt. Fehlt in einer Zeile Satz oder USt-Betrag -> „prüfen“."""
    sb = kopf.get("_steuerblock")
    if not sb or not sb[0]:
        return
    for z in sb[0]:
        satz, ust, netto = _dez(z.get("satz")), _dez(z.get("ust")), _dez(z.get("netto"))
        if satz is None or ust is None:
            fehlt = "Steuersatz" if satz is None else "USt-Betrag"
            r.hinweis("pruefen", f"Steuerblock, Zeile {z.get('zeile')}: {fehlt} fehlt", "BG-23")
            continue
        r.steuer_quelle.append(SteuerQuelle(satz, ust, netto))


def _vorzeichen(r: Rechnung) -> None:
    """EN 16931: Preise (BT-146/148) sind nie negativ (BR-27/BR-28), Gutschriften (381) tragen positive Beträge –
    das Vorzeichen steckt in der Belegart. Negative Preise -> negative Menge; Gutschrift mit negativen Beträgen ->
    alle Beträge positiv. Summe und Steuer ändern sich dadurch nicht (bei 381 nur das Vorzeichen)."""

    def betrag(p: Position) -> Decimal:
        try:
            return Decimal(str(p.menge or 0)) * Decimal(str(p.einzelpreis or 0))
        except ArithmeticError:
            return Decimal(0)

    if r.art == "381" and sum((betrag(p) for p in r.positionen), Decimal(0)) < 0:
        for p in r.positionen:
            if p.menge is not None:
                p.menge = -Decimal(str(p.menge))
            if p.kontrolle_gesamt is not None:
                p.kontrolle_gesamt = -Decimal(str(p.kontrolle_gesamt))
            if p.ust_quelle is not None:
                p.ust_quelle = -Decimal(str(p.ust_quelle))
        for k in KONTROLL_FELDER:
            if k in r.kontrolle:
                r.kontrolle[k] = abs(Decimal(str(r.kontrolle[k])))
        for sq in r.steuer_quelle:  # Steuerblock je Satz (ab rc3)
            sq.betrag = abs(sq.betrag)
            sq.basis = abs(sq.basis) if sq.basis is not None else None
        r.hinweis(
            "info",
            "Gutschrift mit negativen Beträgen: als positive Beträge übernommen (Belegart 381)",
            "BT-3",
        )
    for p in r.positionen:
        if p.einzelpreis is not None and Decimal(str(p.einzelpreis)) < 0:
            p.einzelpreis = -Decimal(str(p.einzelpreis))
            if p.menge is not None:
                p.menge = -Decimal(str(p.menge))
            r.hinweis(
                "info",
                "negativer Preis als negative Menge übernommen (BR-27)",
                f"Pos {p.nr} BT-146",
            )



# Profil „Nachkommastellen bei Preisen“ (ab rc3, Schlüssel ``zahlen.preis_stellen``): „quelle“ (Standard) oder 2/3/4
PREIS_STELLEN = ("quelle", "2", "3", "4")
PREIS_FELDER = (("einzelpreis", "BT-146"), ("bruttopreis", "BT-148"), ("preisrabatt", "BT-147"))


def preis_stellen(definition: dict | None) -> int | None:
    """Feste Nachkommastellen für Einzelpreise laut Profil – None = „Wie in der Quelle“."""
    v = str(((definition or {}).get("zahlen") or {}).get("preis_stellen", "quelle")).strip().lower()
    return int(v) if v in PREIS_STELLEN[1:] else None


def _preis_stellen_anwenden(r: Rechnung, definition: dict) -> None:
    """Feste Nachkommastellen: Preise mit mehr Stellen kaufmännisch runden (Nullen am Ende zählen nicht, 12,230000
    bleibt 12,23). Beträge, Steuer und Summen bleiben unberührt. Der gerundete Preis läuft durch die exakte
    Gegenprüfung (rechnen); gibt es nichts zum Gegenrechnen, kommt die Rechnung zur Prüfung."""
    roh = ((definition or {}).get("zahlen") or {}).get("preis_stellen")
    if roh is not None and str(roh).strip().lower() not in PREIS_STELLEN:
        r.hinweis("pruefen", f"Profil: „Nachkommastellen bei Preisen“ hat den ungültigen Wert „{roh}“ (erlaubt: "
                  "quelle, 2, 3, 4). Bitte das Profil im Assistenten öffnen und neu speichern.")
        return
    n = preis_stellen(definition)
    if n is None:
        return
    from .rechnen import stellen

    gerundet = []
    for p in r.positionen:
        for attr, bt in PREIS_FELDER:
            v = getattr(p, attr)
            if v is None:
                continue
            v = Decimal(str(v))
            if stellen(v) <= n:
                continue
            neu = v.quantize(Decimal(1).scaleb(-n), rounding=ROUND_HALF_UP)
            setattr(p, attr, neu)
            if not any(q is p for q in gerundet):
                gerundet.append(p)
            r.hinweis("info", f"Preis auf {n} Nachkommastellen gerundet: {v} → {neu} (Einstellung im Profil)",
                      f"Pos {p.nr} {bt}")
    summen = any(r.kontrolle.get(k) not in (None, "") for k in ("BT-106", "BT-109", "BT-112", "BT-115"))
    ohne = [p.nr for p in gerundet if p.kontrolle_gesamt is None]
    if ohne and not summen:
        r.hinweis("pruefen", "Preis gerundet, keine Gegenprüfung möglich: Die Quelle liefert weder den Positions"
                  f"betrag noch eine Netto- oder Bruttosumme (Position {', '.join(ohne)})", "BT-146")


_NUMMER_AM_ENDE = re.compile(r"\d+\s*[a-z]?(?:\s*[-/]\s*\d+\s*[a-z]?)?\.?$", re.IGNORECASE)


def _kompakt(t: str) -> str:
    return re.sub(r"[\s.]", "", t).casefold()


def _hausnummer_anhaengen(r: Rechnung, wert) -> None:
    """Ab rc3 (S3.4): Hausnummer aus eigener Spalte an die Straße hängen (BT-50/BT-75) – nie doppelt.
    Steht dieselbe Nummer schon am Ende der Straße („Musterweg 12a“), bleibt alles; steht dort eine andere,
    wird nichts angehängt und „prüfen“ gemeldet."""
    for feld, a, bt in (("hausnummer", r.kaeufer.anschrift, "BT-50"), ("liefer_hausnummer", r.lieferung.anschrift, "BT-75")):
        nr = str(wert(feld) or "").strip()
        if not nr:
            continue
        strasse = (a.strasse or "").strip()
        if not strasse:
            r.hinweis("pruefen", f"Hausnummer „{nr}“ ohne Straße – nicht übernommen", bt)
            continue
        m = _NUMMER_AM_ENDE.search(strasse)
        if m and _kompakt(m.group(0)) == _kompakt(nr):
            continue  # steht schon da
        if m and strasse[: m.start()].strip():
            r.hinweis(
                "pruefen",
                f"Straße „{strasse}“ hat schon eine Hausnummer, Spalte Hausnummer sagt „{nr}“ – nicht angehängt",
                bt,
            )
            continue
        a.strasse = f"{strasse} {nr}"


def _plz_auffuellen(r: Rechnung) -> None:
    """Ab rc3 (A4): Deutsche PLZ mit 4 Ziffern hat die führende Null verloren (Excel speichert „01067“ gern als
    Zahl 1067). Bei Land DE (oder ohne Land) wird sie ergänzt, mit Hinweis."""
    for a, bt in ((r.kaeufer.anschrift, "BT-53"), (r.lieferung.anschrift, "BT-78")):
        plz = (a.plz or "").strip()
        if re.fullmatch(r"\d{4}", plz) and (a.land or r.kaeufer.anschrift.land or "DE") == "DE":
            a.plz = "0" + plz
            r.hinweis("info", f"PLZ „{plz}“ mit führender Null ergänzt: {a.plz} (deutsche PLZ haben 5 Stellen)", bt)


def _xrechnung_aus_liste(r: Rechnung, konfig: Konfig) -> None:
    """Leitweg-ID aus der XRechnung-Liste ergänzen, wenn die Quelle keine mitbringt."""
    treffer = xrechnung_treffer(konfig, name=kunden_namen(r), nummer=r.kundennummer or r.kaeufer.kennung)
    if treffer and treffer.leitweg_id and not r.leitweg_id:
        r.leitweg_id = treffer.leitweg_id
        r.herkunft["BT-10"] = Herkunft("xrechnung_liste", 1.0)
    if treffer and not (r.kaeufer.elektronische_adresse or "").strip():
        # XRechnung 3.0 verlangt die elektronische Adresse des Käufers (PEPPOL-EN16931-R010)
        r.hinweis(
            "pruefen",
            "XRechnung vorgesehen (Käufer steht in der XRechnung-Liste), aber die "
            "elektronische Adresse des Käufers (BT-49) fehlt. Bitte in der Quelle ergänzen, "
            "z. B. Spalte „E-Rechnungsadresse“.",
            "BT-49",
        )

def _skonto_feld(wert, *namen):
    for n in namen:
        v = wert(n)
        if v is not None:
            return v
    return None


def _skonto_stufen(wert, profil_stufen: list, aus_csv: bool) -> list:
    """Stufen aus CSV (Vorrang) und Profil-Standard, höchstens zwei."""
    profil = list(profil_stufen or [])
    stufen = []
    paare = (
        (("skonto_satz", "skonto"), ("skonto_tage",), ("skonto_basisbetrag",), 0),
        (("skonto_satz_2", "skonto_2"), ("skonto_tage_2",), ("skonto_basisbetrag_2",), 1),
    )
    for satz_n, tage_n, basis_n, i in paare:
        satz = _skonto_feld(wert, *satz_n)
        tage = _skonto_feld(wert, *tage_n)
        basis = _skonto_feld(wert, *basis_n)
        if satz is None and i < len(profil):
            satz = profil[i].satz
        if tage is None and i < len(profil):
            tage = profil[i].tage
        if basis is None and i < len(profil):
            basis = profil[i].basisbetrag
        stufe = zahlungsziel.stufe_aus_werten(tage, satz, basis)
        if stufe:
            stufen.append(stufe)
    return stufen


def _zahlung_aus_quelle(r: Rechnung, wert, mappings: dict) -> None:
    """Zahlungsart, SEPA-Lastschrift (Mandat BT-89, Gläubiger-ID BT-90, IBAN des Zahlers BT-91), Verwendungszweck.
    Gläubiger-ID sonst aus dem Absenderprofil."""
    z = r.zahlung
    if wert("zahlungsart") is not None:
        z.art = (
            _code(
                mappings.get("zahlungsart"),
                ZAHLUNGSART,
                wert("zahlungsart"),
                "Zahlungsart",
                r,
                "BT-81",
            )
            or z.art
        )
    mandat = str(wert("BT-89", "") or "").strip()
    if mandat:
        z.mandat = mandat
        if wert("zahlungsart") is None and not z.lastschrift:
            z.art = "59"
            r.hinweis(
                "info", "Mandatsreferenz angegeben: Zahlungsart SEPA-Lastschrift (59)", "BT-81"
            )
    iban = str(wert("BT-91", "") or "").replace(" ", "").upper()
    if iban:
        z.lastschrift_iban = iban
    if wert("BT-90") is not None:
        z.glaeubiger_id = str(wert("BT-90")).replace(" ", "").upper()
    if wert("BT-83") is not None:
        z.verwendungszweck = str(wert("BT-83")).strip()
    if wert("BT-59") is not None:
        r.zahlungsempfaenger = Zahlungsempfaenger(name=str(wert("BT-59")).strip())
