# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Feldkatalog (ab 1.0.0-rc4): die weiteren Felder der EN 16931, die CSV/Excel und Nur-PDF zusätzlich zu den
Standardfeldern annehmen. Eine Tabelle, ein Ort: Der CSV-Assistent (Gruppe „Weitere Felder“, Spaltenüberschrift
„BT-nn“), „Weiteres Feld hinzufügen …“ beim PDF-Anlernen, die Texte (deutsch/englisch), der Setter in ``aufbau`` und die
Tests lesen alle von hier. Ein neues Feld ist ein Eintrag in ``KATALOG`` – kein neuer Dialog.

Jedes Feld ist freiwillig. Die Summenregel (Netto, USt, Brutto, Zahlbetrag) berühren die Katalogfelder nicht, mit
Ausnahme des Rundungsbetrags (BT-114), der als gelieferter Wert in den Zahlbetrag eingeht."""

from __future__ import annotations

from dataclasses import dataclass

GRUPPE = "weitere"
GRUPPE_TITEL = "Weitere Felder"
GRUPPE_TITEL_EN = "More fields"


@dataclass(frozen=True)
class KFeld:
    bt: str  # Schlüssel = BT-Nummer des Standards (auch „BT-49-1“ für Attribute)
    name: str  # Anzeige (deutsch)
    en: str  # Anzeige (englisch)
    ebene: str  # "kopf" | "position"
    typ: str  # text | datum | zahl | code
    ziel: str  # Attributpfad an ``Rechnung`` ("" = eigene Logik in ``aufbau``)
    tip: str  # Erklärung mit Beispiel (deutsch)
    tip_en: str  # Erklärung mit Beispiel (englisch)
    std_de: str  # Name im Standard (deutsch)
    std_en: str  # Name im Standard (englisch)
    csv: bool = True  # im CSV-Assistenten
    pdf: bool = False  # bei „Weiteres Feld hinzufügen …“ im PDF-Anlernen
    pdf_typ: str = "text"  # Lesetyp im PDF: text | betrag | datum


def _k(*a, **kw) -> KFeld:
    return KFeld(*a, **kw)


KATALOG: tuple[KFeld, ...] = (
    _k("BT-9", "Fälligkeitsdatum", "Payment due date", "kopf", "datum", "",
       "Festes Datum, bis zu dem gezahlt werden soll, z. B. 18.12.2026. Hat Vorrang vor dem Zahlungsziel in Tagen.",
       "Fixed date by which payment is due, e.g. 18.12.2026. Takes precedence over the payment term in days.",
       "Fälligkeitsdatum der Zahlung", "Payment due date", pdf=True, pdf_typ="datum"),
    _k("BT-20", "Zahlungsbedingungen (Text)", "Payment terms (text)", "kopf", "text", "",
       "Zahlungsbedingung als Text, z. B. „Zahlbar bis 18.12.2026 ohne Abzug“. Ersetzt den Standardtext aus dem Profil.",
       "Payment terms as text, e.g. “Payable by 18.12.2026 without deduction”. Replaces the default text of the profile.",
       "Zahlungsbedingungen", "Payment terms"),
    _k("BT-114", "Rundungsbetrag", "Rounding amount", "kopf", "zahl", "rundung",
       "Betrag, der die Summe rundet, z. B. −0,02. Wird nur übernommen, wenn die Quelle ihn liefert – nie aus einer "
       "Abweichung abgeleitet.",
       "Amount that rounds the total, e.g. −0.02. Only taken if the source delivers it – never derived from a deviation.",
       "Rundungsbetrag", "Rounding amount", pdf=True, pdf_typ="betrag"),
    _k("BT-21", "Bemerkung – Betreff-Code", "Note – subject code", "kopf", "code", "",
       "Code für die Art der Bemerkung (BT-22), z. B. AAI für allgemeine Information. Nur mit einer Bemerkung.",
       "Code for the kind of note (BT-22), e.g. AAI for general information. Only together with a note.",
       "Betreff-Code der Rechnungsbemerkung", "Invoice note subject code"),
    _k("BT-18-1", "Objektkennung – Schema", "Object identifier – scheme", "kopf", "code", "referenzen.objekt_schema",
       "Schema-Code der Objektkennung (BT-18), z. B. AWV. Nur mit einer Objektkennung.",
       "Scheme code of the object identifier (BT-18), e.g. AWV. Only together with an object identifier.",
       "Schema der Objektkennung", "Invoiced object identifier scheme"),
    _k("BT-45", "Käufer – Handelsname", "Buyer – trading name", "kopf", "text", "kaeufer.handelsname",
       "Handelsname des Kunden, wenn er vom Firmennamen abweicht. Beispiel: Muster-Markt.",
       "Trading name of the customer if it differs from the company name. Example: Muster-Markt.",
       "Handelsname des Käufers", "Buyer trading name", pdf=True),
    _k("BT-49-1", "Elektronische Adresse des Käufers – Schema", "Buyer electronic address – scheme", "kopf", "code",
       "kaeufer.elektronische_adresse_schema",
       "Schema-Code der elektronischen Adresse des Käufers (BT-49), z. B. EM für E-Mail oder 0204 für eine Leitweg-ID. Leer = EM.",
       "Scheme code of the customer's e-invoice address (BT-49), e.g. EM for e-mail or 0204 for a Leitweg-ID. Empty = EM.",
       "Schema der elektronischen Adresse des Käufers", "Buyer electronic address scheme"),
    _k("BT-163", "Käufer – Adresszeile 3", "Buyer – address line 3", "kopf", "text", "kaeufer.anschrift.zeile3",
       "Dritte Adresszeile des Kunden, z. B. Gebäude oder Postfach. Nicht der Name.",
       "Third address line of the customer, e.g. building or P.O. box. Not the name.",
       "Adresszeile 3 des Käufers", "Buyer address line 3"),
    _k("BT-54", "Käufer – Bundesland / Region", "Buyer – region", "kopf", "text", "kaeufer.anschrift.region",
       "Bundesland oder Region des Kunden. Beispiel: Bayern.",
       "State or region of the customer. Example: Bavaria.",
       "Region des Käufers", "Buyer country subdivision", pdf=True),
    _k("BT-56", "Käufer – Ansprechpartner", "Buyer – contact person", "kopf", "text", "kaeufer.kontakt_name",
       "Name der Kontaktperson beim Kunden. Beispiel: Erika Muster.",
       "Name of the contact person at the customer. Example: Erika Muster.",
       "Kontaktstelle des Käufers", "Buyer contact point"),
    _k("BT-57", "Käufer – Telefon", "Buyer – phone", "kopf", "text", "kaeufer.kontakt_telefon",
       "Telefonnummer des Ansprechpartners beim Kunden. Beispiel: +49 30 1234567.",
       "Phone number of the customer's contact. Example: +49 30 1234567.",
       "Telefon des Käuferkontakts", "Buyer contact telephone number", pdf=True),
    _k("BT-58", "Käufer – E-Mail des Ansprechpartners", "Buyer – contact e-mail", "kopf", "text",
       "kaeufer.kontakt_email",
       "E-Mail-Adresse des Ansprechpartners beim Kunden. Nicht die E-Rechnungsadresse.",
       "E-mail address of the customer's contact. Not the e-invoice address.",
       "E-Mail des Käuferkontakts", "Buyer contact email address", pdf=True),
    _k("BT-60", "Zahlungsempfänger – Kennung", "Payee – identifier", "kopf", "text", "",
       "Kennung des Zahlungsempfängers, wenn er nicht der Verkäufer ist. Braucht den Namen des Zahlungsempfängers (BT-59).",
       "Identifier of the payee if it is not the seller. Needs the payee name (BT-59).",
       "Kennung des Zahlungsempfängers", "Payee identifier"),
    _k("BT-61", "Zahlungsempfänger – Registernummer", "Payee – registration number", "kopf", "text", "",
       "Registernummer des Zahlungsempfängers. Braucht den Namen des Zahlungsempfängers (BT-59).",
       "Registration number of the payee. Needs the payee name (BT-59).",
       "Registernummer des Zahlungsempfängers", "Payee legal registration identifier"),
    _k("BT-71", "Lieferort – Kennung", "Delivery location – identifier", "kopf", "text", "lieferung.ort_id",
       "Kennung des Lieferorts, z. B. eine GLN oder Filialnummer. Beispiel: 4012345000009.",
       "Identifier of the delivery location, e.g. a GLN or store number. Example: 4012345000009.",
       "Kennung des Lieferorts", "Deliver to location identifier", pdf=True),
    _k("BT-76", "Lieferanschrift – Adresszusatz", "Delivery address – line 2", "kopf", "text",
       "lieferung.anschrift.zusatz",
       "Zweite Adresszeile der Lieferanschrift, z. B. Halle 3 oder Rampe 2.",
       "Second address line of the delivery address, e.g. hall 3 or ramp 2.",
       "Adresszusatz der Lieferanschrift", "Deliver to address line 2", pdf=True),
    _k("BT-165", "Lieferanschrift – Adresszeile 3", "Delivery address – line 3", "kopf", "text",
       "lieferung.anschrift.zeile3",
       "Dritte Adresszeile der Lieferanschrift.",
       "Third address line of the delivery address.",
       "Adresszeile 3 der Lieferanschrift", "Deliver to address line 3", pdf=True),
    _k("BT-79", "Lieferanschrift – Bundesland / Region", "Delivery address – region", "kopf", "text",
       "lieferung.anschrift.region",
       "Bundesland oder Region der Lieferanschrift. Beispiel: Hessen.",
       "State or region of the delivery address. Example: Hesse.",
       "Region der Lieferanschrift", "Deliver to country subdivision", pdf=True),
    _k("BT-82", "Zahlungsart – Text", "Payment means – text", "kopf", "text", "zahlung.info",
       "Zahlungsart als Text, z. B. „Überweisung“ oder „Lastschrift“. Der Code kommt aus „Zahlungsart“.",
       "Payment means as text, e.g. “bank transfer” or “direct debit”. The code comes from “Zahlungsart”.",
       "Zahlungsart als Text", "Payment means text", pdf=True),
    _k("BT-98", "Rabatt der Rechnung – Grund-Code", "Invoice discount – reason code", "kopf", "code", "",
       "Code für den Grund des Rabatts auf die ganze Rechnung, z. B. 95 für Rabatt. Leer = 95.",
       "Code for the reason of the discount on the whole invoice, e.g. 95 for discount. Empty = 95.",
       "Grund-Code des Nachlasses", "Document level allowance reason code"),
    _k("BT-105", "Zuschlag der Rechnung – Grund-Code", "Invoice charge – reason code", "kopf", "code", "",
       "Code für den Grund des Zuschlags auf die ganze Rechnung, z. B. FC für Fracht.",
       "Code for the reason of the charge on the whole invoice, e.g. FC for freight.",
       "Grund-Code des Zuschlags", "Document level charge reason code"),
    _k("BT-122", "Unterlage – Kennung", "Supporting document – identifier", "kopf", "text", "",
       "Kennung der Unterlage, auf die der Link (BT-124) zeigt. Beispiel: Lieferschein 4711. Braucht „Link auf Unterlage“.",
       "Identifier of the document the link (BT-124) points to. Example: delivery note 4711. Needs “Link auf Unterlage”.",
       "Kennung der Unterlage", "Supporting document reference"),
    _k("BT-123", "Unterlage – Beschreibung", "Supporting document – description", "kopf", "text", "",
       "Beschreibung der Unterlage, auf die der Link (BT-124) zeigt. Braucht „Link auf Unterlage“.",
       "Description of the document the link (BT-124) points to. Needs “Link auf Unterlage”.",
       "Beschreibung der Unterlage", "Supporting document description"),
    _k("BT-140", "Rabatt (Position) – Grund-Code", "Line discount – reason code", "position", "code", "",
       "Code für den Grund des Rabatts der Zeile, z. B. 95 für Rabatt. Leer = 95.",
       "Code for the reason of the line discount, e.g. 95 for discount. Empty = 95.",
       "Grund-Code des Positionsnachlasses", "Invoice line allowance reason code"),
    _k("BT-145", "Zuschlag (Position) – Grund-Code", "Line charge – reason code", "position", "code", "",
       "Code für den Grund des Zuschlags der Zeile, z. B. FC für Fracht.",
       "Code for the reason of the line charge, e.g. FC for freight.",
       "Grund-Code des Positionszuschlags", "Invoice line charge reason code"),
    _k("BT-157-1", "GTIN / EAN – Schema", "GTIN / EAN – scheme", "position", "code", "",
       "Schema-Code der Artikelkennung (BT-157), z. B. 0160 für GTIN. Ohne Angabe gilt 0160 nur bei einer GTIN.",
       "Scheme code of the item identifier (BT-157), e.g. 0160 for GTIN. Without it, 0160 only applies to a GTIN.",
       "Schema der Artikelkennung", "Item standard identifier scheme"),
    _k("BT-158-1", "Klassifizierung – Schema", "Classification – scheme", "position", "code", "",
       "Listenkennung der Klassifizierung (BT-158), z. B. HS für den Zolltarif. Leer = ZZZ.",
       "List identifier of the classification (BT-158), e.g. HS for the customs tariff. Empty = ZZZ.",
       "Schema der Artikelklassifizierung", "Item classification identifier scheme"),
    _k("BT-158-2", "Klassifizierung – Version", "Classification – version", "position", "text", "",
       "Version der Klassifizierungsliste (BT-158), z. B. 2026. Nur mit einer Klassifizierung.",
       "Version of the classification list (BT-158), e.g. 2026. Only together with a classification.",
       "Version der Artikelklassifizierung", "Item classification identifier scheme version"),
)

KATALOG_NACH_BT: dict[str, KFeld] = {k.bt: k for k in KATALOG}
NACH_BT = KATALOG_NACH_BT

# Nur im Profil (YAML-Block ``verkaeufer``), nie als Spalte oder Rahmen: Angaben zum Verkäufer ändern sich nicht von
# Rechnung zu Rechnung (Skizze Q-F). Schlüssel im Block -> (BT, Beispiel)
VERKAEUFER_YAML: dict[str, tuple[str, str]] = {
    "handelsname": ("BT-28", "Muster-Werkstatt"),
    "kennung": ("BT-29", "LIEF-4711"),
    "rechtliche_angaben": ("BT-33", "Muster GmbH, Sitz Musterstadt, Amtsgericht Musterstadt HRB 12345"),
    "elektronische_adresse_schema": ("BT-34-1", "EM"),
    "anschrift.region": ("BT-39", "Bayern"),
    "anschrift.zeile3": ("BT-162", "Gebäude C"),
}


def csv_felder() -> list[tuple[str, str, str, str, bool]]:
    """Einträge für ``csv_einrichtung.FELDER``: (Schlüssel, Anzeige, Teil, Typ, Pflicht)."""
    return [(k.bt, k.name, k.ebene, k.typ if k.typ != "code" else "text", False) for k in KATALOG if k.csv]


def pdf_felder() -> dict[str, tuple[str, str]]:
    """Einträge für ``pdferkennung.FREIE_FELDER``: Schlüssel -> (Anzeige, Lesetyp)."""
    return {k.bt: (k.name, k.pdf_typ) for k in KATALOG if k.pdf}


def uebersetzungen() -> dict[str, str]:
    """Deutsch -> Englisch für Anzeige, Erklärung und Gruppentitel (für ``gui.texte.EN``)."""
    aus = {GRUPPE_TITEL: GRUPPE_TITEL_EN}
    for k in KATALOG:
        aus[k.name] = k.en
        aus[k.tip] = k.tip_en
    return aus


def standard_namen() -> dict[str, tuple[str, str]]:
    """Name im Standard je BT (für ``csv_einrichtung.STANDARD_NAME``)."""
    return {k.bt: (k.std_de, k.std_en) for k in KATALOG}


def tooltips() -> dict[str, str]:
    return {k.bt: k.tip for k in KATALOG}


def attribut_setzen(obj, pfad: str, wert) -> None:
    """``kaeufer.anschrift.zeile3`` an ``obj`` setzen."""
    *kette, letztes = pfad.split(".")
    for teil in kette:
        obj = getattr(obj, teil)
    setattr(obj, letztes, wert)


def attribut_lesen(obj, pfad: str):
    for teil in pfad.split("."):
        obj = getattr(obj, teil)
    return obj
