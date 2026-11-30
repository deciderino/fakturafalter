# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""Einfache Übersetzungstabelle: Deutsch ist der Schlüssel, Englisch steht in ``EN``.
Aufruf ``_("Text {n}").format(n=…)``. Fehlt eine Übersetzung, erscheint der deutsche Text."""

from __future__ import annotations

import re

SPRACHEN = {"de": "Deutsch", "en": "English"}
_sprache = "de"


def sprache_setzen(s: str) -> None:
    global _sprache
    _sprache = s if s in SPRACHEN else "de"


def sprache() -> str:
    return _sprache


def _(text: str) -> str:
    if _sprache == "en":
        return EN.get(text, text)
    return text


EN: dict[str, str] = {
    "Prüfung: an": "Validation: on",
    "Prüfung: aus": "Validation: off",
    "Prüfung: Werkzeuge fehlen": "Validation: tools missing",
    "Ordner „werkzeuge“ neben dem Programm nicht gefunden": "Folder “werkzeuge” next to the program not found",
    "Nach Erstellung prüfen": "Validate after creation",
    "Lokal mit Mustang (PDF/A-3, ZUGFeRD) und KoSIT (EN 16931), ohne Internet. Ungültige Rechnungen landen mit Begründung im Fehlerordner.": "Locally with Mustang (PDF/A-3, ZUGFeRD) and KoSIT (EN 16931), no internet. Invalid invoices go to the error folder with the reason.",
    "Prüfwerkzeuge nicht gefunden (Ordner „werkzeuge“ neben dem Programm).": "Validation tools not found (folder “werkzeuge” next to the program).",
    "Prüfung nach Erstellung: aus (Einstellungen → Prüfung)": "Validation after creation: off (Settings → Validation)",
    "Prüfung nach Erstellung: Prüfwerkzeuge nicht gefunden": "Validation after creation: validation tools not found",
    "Prüfung nach Erstellung: an ({werkzeuge}) · ✓ gültig  ✗ ungültig  – nicht geprüft": "Validation after creation: on ({werkzeuge}) · ✓ valid  ✗ invalid  – not validated",
    "1 Datei mit Fehler – nicht erstellt": "1 file with an error – not created",
    "1 Rechnung braucht deine Prüfung": "1 invoice needs your review",
    "Alle Vorgänge (Strg+L)": "All activity (Ctrl+L)",
    "Alle anderen Rechnungen wurden erstellt.": "All other invoices were created.",
    "Bereit – wartet auf Dateien im Eingang.": "Ready – waiting for files in the input folder.",
    "Details in der Logdatei. Mit dem Schalter „Überwachung“ neu starten.": "Details in the log file. Use the “Monitoring” switch to restart.",
    "Details stehen im Fehlerbericht.": "Details are in the error report.",
    "Eingang ist leer – keine lesbaren PDF- oder CSV-Dateien.": "Input folder is empty – no readable PDF or CSV files.",
    "Jetzt einlesen": "Process now",
    "Logdatei öffnen": "Open log file",
    "Neue Dateien im Eingang bleiben liegen, bis du fortsetzt.": "New files stay in the input folder until you resume.",
    "Nichts zu tun.": "Nothing to do.",
    "Noch nichts erstellt heute.": "Nothing created yet today.",
    "Quelle: protokoll.tsv im Ordner „Protokoll“ · Technische Details in der Logdatei": "Source: protokoll.tsv in the “Protokoll” folder · technical details in the log file",
    "Startet, sobald die Einstellungen vollständig sind.": "Starts as soon as the settings are complete.",
    "Zu tun": "To do",
    "Zuletzt: {nr}, {zeit}": "Latest: {nr}, {zeit}",
    "{n} Datei(en) im Eingang – warte, bis sie fertig geschrieben sind.": "{n} file(s) in the input folder – waiting until they are fully written.",
    "{n} Dateien mit Fehler – nicht erstellt": "{n} files with errors – not created",
    "{n} Rechnungen brauchen deine Prüfung": "{n} invoices need your review",
    "{pr} zu prüfen, {fe} mit Fehler": "{pr} to review, {fe} with errors",
    "Abbrechen": "Cancel",
    "Absender (Stammdaten)": "Sender (master data)",
    "Abweichung zwischen CSV und Druck-PDF:": "Mismatch between CSV and print PDF:",
    "Alle anzeigen": "Show all",
    "Als Dienst ohne Anmeldung ausführen": "Run as a service without login",
    "Ansehen": "View",
    "Anzeigen": "Show",
    "Ausgabe": "Output",
    "Ausgang": "Output folder",
    "Ausgang öffnen": "Open output folder",
    "Autostart nicht geändert": "Autostart not changed",
    "Beenden": "Quit",
    "Bereit – wartet auf Dateien": "Ready – waiting for files",
    "Bericht": "Report",
    "Bericht öffnen": "Open report",
    "Bitte Ordner angeben: {was}": "Please enter folders: {was}",
    "Bitte zuerst in den Einstellungen eintragen: {was}": "Please enter in Settings first: {was}",
    "Brutto": "Gross",
    "CSV (gilt)": "CSV (applies)",
    "CSV ansehen": "View CSV",
    "CSV-Profil oder PDF-Vorlage": "CSV profile or PDF template",
    "CSV-Profile": "CSV profiles",
    "CSV-Profile: {csv}  ·  PDF-Vorlagen: {pdf}  ·  Absender: {abs}": "CSV profiles: {csv}  ·  PDF templates: {pdf}  ·  Sender: {abs}",
    "Darstellung": "Appearance",
    "Datei": "File",
    "Dateien korrigieren und wieder in den Eingang legen. Erledigte Berichte können gelöscht werden.": "Fix the files and put them back into the input folder. Reports that are done can be deleted.",
    "Dateien: {liste} (im Ordner „Zu prüfen“)": "Files: {liste} (in the “To review” folder)",
    "Datenschutz": "Privacy",
    "Details im Protokoll.": "Details in the log.",
    "Die Dateien liegen jetzt im Ordner „Fehler“.": "The files are now in the “Errors” folder.",
    "Die fünf Ordner müssen verschieden sein.": "The five folders must be different.",
    "Dienst-Modus folgt später.": "Service mode will follow later.",
    "Druck-PDF": "Print PDF",
    "Druck-PDF ansehen": "View print PDF",
    "Eingang": "Input folder",
    "Eingang ist leer": "Input folder is empty",
    "Eingang liegt auf Netzlaufwerk (langsamer, aber zuverlässig)": "Input folder is on a network drive (slower, but reliable)",
    "Eingang sofort verarbeiten (F5)": "Process input folder now (F5)",
    "Eingang öffnen": "Open input folder",
    "Eingangsdaten (Profile und Vorlagen sind Dateien – hier nur Anzeige)": "Input data (profiles and templates are files – display only)",
    "Einrichtung unvollständig": "Setup incomplete",
    "Einstellungen": "Settings",
    "Einstellungen (Strg+,)": "Settings (Ctrl+,)",
    "Einstellungen gespeichert": "Settings saved",
    "Einstellungen nicht übernommen": "Settings not applied",
    "Einstellungen öffnen": "Open settings",
    "Ergebnis": "Result",
    "Erzeugte Rechnung öffnen": "Open generated invoice",
    "Fakturafalter – Prüfen und Protokoll": "Fakturafalter – Review and log",
    "Farbschema": "Colour scheme",
    "Fehler": "Errors",
    "Fehler ({n})": "Errors ({n})",
    "Fehlerordner öffnen": "Open errors folder",
    "Feld": "Field",
    "Fenster schließen = im Tray weiterlaufen": "Closing the window = keep running in the tray",
    "Format": "Format",
    "Fortsetzen": "Resume",
    "Heute: {n} erstellt": "Today: {n} created",
    "Hinweis schließen": "Close notice",
    "Immer neu erzeugen": "Always generate new",
    "Dateiname und Rechnungsnummer": "File name and invoice number",
    "Die Rechnungsnummer kommt immer aus der CSV bzw. XML (dem ERP). Fakturafalter vergibt keine Nummern und ändert sie nie, es prüft sie nur. Leere Felder: wie bisher.": "The invoice number always comes from the CSV or XML (your ERP). Fakturafalter never assigns or changes numbers, it only checks them. Empty fields: as before.",
    "Rechnungen": "Invoices",
    "Gutschriften": "Credit notes",
    "Dateiname der ZUGFeRD-PDF": "File name of the ZUGFeRD PDF",
    "Dateiname der XRechnung-XML (falls erzeugt)": "File name of the XRechnung XML (if created)",
    "wie bei Rechnungen": "same as invoices",
    "Prüfmuster der Rechnungsnummer (optional)": "Check pattern for the invoice number (optional)",
    "z. B. JJJJ###### oder RE-JJJJ-####": "e.g. JJJJ###### or RE-JJJJ-####",
    "Lücken im Nummernkreis melden (nur Warnung)": "Report gaps in the number range (warning only)",
    "Platzhalter im Dateinamen: {rechnungsnummer} {jahr} {monat} {tag} {datum} {kundennummer} {kunde} {belegart} {belegart_kurz}. Umlaute und Sonderzeichen werden für Windows und Linux ersetzt. Gibt es die Datei schon, wird nichts überschrieben: die Rechnung geht nach „Zu prüfen“.": "Placeholders in the file name: {rechnungsnummer} {jahr} {monat} {tag} {datum} {kundennummer} {kunde} {belegart} {belegart_kurz}. Umlauts and special characters are replaced for Windows and Linux. If the file already exists, nothing is overwritten: the invoice goes to “To review”.",
    "Prüfmuster: JJJJ = Jahr, JJ = Jahr zweistellig, MM = Monat, # = eine Ziffer, * = beliebige Zeichen, alles andere wörtlich. Passt eine Nummer nicht, geht die Rechnung nach „Zu prüfen“. Lücken (der letzte #-Block zählt) sind erlaubt und werden nur gemeldet. Doppelte Nummern hält Fakturafalter immer an.": "Check pattern: JJJJ = year, JJ = two-digit year, MM = month, # = one digit, * = any characters, everything else literal. If a number does not match, the invoice goes to “To review”. Gaps (the last # block counts) are allowed and only reported. Duplicate numbers are always stopped.",
    "Braucht ein Prüfmuster mit # (Zähler), z. B. JJJJ######.": "Needs a check pattern with # (counter), e.g. JJJJ######.",
    "Vorschau mit Nummer {nr}: {pdf} · {xml}": "Preview with number {nr}: {pdf} · {xml}",
    "Vorschau des Dateinamens": "File name preview",
    "Prüfmuster ist leer": "Check pattern is empty",
    "Klammern { } passen nicht zusammen": "Braces { } do not match",
    "Kein Infobereich (Tray) auf diesem System gefunden.": "No system tray found on this system.",
    "PDF-Erkennung": "PDF recognition",
    "Kein CSV-Profil – nichts einzustellen.": "No CSV profile – nothing to set.",
    "Gegenprüfung: CSV mit dem Druck vergleichen": "Cross-check: compare CSV with the printout",
    "Anlernen: Layout aus Paaren CSV + PDF lernen": "Learning: learn the layout from CSV + PDF pairs",
    "Nur PDF: Rechnung ohne CSV aus dem Druck lesen": "PDF only: read invoices without CSV from the printout",
    "Noch keine Vorlage angelernt.": "No template learned yet.",
    "{n} Rechnungen, Trefferquote {q}, {f} von {ab} in Folge": "{n} invoices, hit rate {q}, {f} of {ab} in a row",
    "sicher": "reliable",
    "USt": "VAT",
    "Rechnungsnummer": "Invoice number",
    "Leistungsdatum": "Delivery date",
    "Leistungszeitraum": "Service period",
    "Steuersatz": "Tax rate",
    "Keine Fehler.": "No errors.",
    "Keine lesbaren PDF- oder CSV-Dateien gefunden.": "No readable PDF or CSV files found.",
    "Kunde": "Customer",
    "Letzte Vorgänge": "Recent activity",
    "Läuft im Infobereich weiter. Beenden über das Tray-Menü.": "Keeps running in the tray. Quit via the tray menu.",
    "Minimiert im Infobereich (Tray) starten": "Start minimised to the tray",
    "Mit dem System starten": "Start with the system",
    "Neue Dateien bleiben im Eingang, bis Sie fortsetzen.": "New files stay in the input folder until you resume.",
    "Neue Dateien im Eingang bleiben liegen, bis Sie fortsetzen.": "New files in the input folder wait until you resume.",
    "Neues Sichtbild + erstellen": "New visual + create",
    "Nichts zu prüfen.": "Nothing to review.",
    "Noch keine Einträge.": "No entries yet.",
    "Noch keine Vorgänge. Legen Sie PDF- und CSV-Dateien in den Eingang.": "No activity yet. Put PDF and CSV files into the input folder.",
    "Ordner": "Folders",
    "Original-Druck verwenden (sonst neu erzeugen)": "Use original print (otherwise generate new)",
    "PDF-Vorlagen": "PDF templates",
    "Pausieren": "Pause",
    "Pausiert": "Paused",
    "Protokoll": "Log",
    "Protokoll (Strg+L)": "Log (Ctrl+L)",
    "Prüfen": "Review",
    "Prüfen / Protokoll": "Review / Log",
    "Prüfung": "Validation",
    "Quelle nach „Erledigt“ verschoben": "Source moved to “Done”",
    "Quelle: protokoll.tsv im Ordner „Protokoll“": "Source: protokoll.tsv in the “Protokoll” folder",
    "Rechnung": "Invoice",
    "Rückgängig": "Undo",
    "Sichtbild": "Visual",
    "Speichern": "Save",
    "Sprache": "Language",
    "Start und Hintergrund": "Startup and background",
    "Text {n}": "Text {n}",
    "Verarbeite …": "Processing …",
    "Verwerfen": "Discard",
    "Wählen…": "Choose…",
    "ZUGFeRD + XRechnung im Ausgang": "ZUGFeRD + XRechnung in the output folder",
    "ZUGFeRD im Ausgang": "ZUGFeRD in the output folder",
    "ZUGFeRD-PDF (EN 16931, PDF/A-3)": "ZUGFeRD PDF (EN 16931, PDF/A-3)",
    "Zeit": "Time",
    "Zu prüfen": "To review",
    "Zu prüfen ({n})": "To review ({n})",
    "heute {uhr}": "today {uhr}",
    "leer": "empty",
    "zu prüfen": "to review",
    "{datei}: nicht verarbeitet": "{datei}: not processed",
    "{name} öffnen": "Open {name}",
    "{nr} erstellt": "{nr} created",
    "{nr} verworfen": "{nr} discarded",
    "{nr} wiederhergestellt": "{nr} restored",
    "{nr}: bitte prüfen": "{nr}: please review",
    "{nr}: nicht erstellt": "{nr}: not created",
    "1 Bericht": "1 report",
    "{n} Berichte": "{n} reports",
    "{n} Datei(en) im Eingang – warte, bis sie fertig geschrieben sind": "{n} file(s) in the input folder – waiting until they are fully written",
    "1 Datei wartet": "1 file waiting",
    "{n} Dateien warten": "{n} files waiting",
    "{n} Fehler": "{n} error(s)",
    "1 Vorgang": "1 item",
    "{n} Vorgänge": "{n} items",
    "{n} neu heute": "{n} new today",
    "{n} ohne E-Mail (für XRechnung nötig)": "{n} without e-mail (needed for XRechnung)",
    "{n} zu prüfen": "{n} to review",
    "{ok} erstellt · {pr} zu prüfen · {fe} Fehler": "{ok} created · {pr} to review · {fe} errors",
    "Öffnen": "Open",
    "Überwachung aktiv": "Monitoring active",
    "Überwachung gestoppt": "Monitoring stopped",
    "Überwachung gestoppt (Fehler)": "Monitoring stopped (error)",
    "Überwachung läuft wieder": "Monitoring resumed",
    "Überwachung pausiert": "Monitoring paused",
    "„Neues Sichtbild + erstellen“: Die CSV-Daten gelten, das PDF wird neu gesetzt. „Verwerfen“: Dateien gehen nach „Fehler“ (mit Rückgängig im Hinweis).": "“New visual + create”: the CSV data applies, the PDF is typeset anew. “Discard”: files go to “Errors” (with Undo in the notice).",
    "▶  Fortsetzen": "▶  Resume",
    "⚠ Datei fehlt oder ist leer": "⚠ File missing or empty",
    "⚠ Kein Profil und keine Vorlage – es kann nichts verarbeitet werden": "⚠ No profile and no template – nothing can be processed",
    "✓ {n} Kunden geladen": "✓ {n} customers loaded",
    "✓ {n} Profil(e)/Vorlage(n) gefunden und lesbar · automatische Erkennung": "✓ {n} profile(s)/template(s) found and readable · automatic detection",
    "❚❚  Pausieren": "❚❚  Pause",
    "⟳  Jetzt einlesen": "⟳  Process now",
    "📂  Profilordner öffnen": "📂  Open profile folder",
    "Erledigt": "Done",
    "Firma": "Company",
    "Anschrift": "Address",
    "Straße": "Street",
    "PLZ": "Postcode",
    "Ort": "City",
    "USt-IdNr.": "VAT ID",
    "Steuernummer": "Tax number",
    "IBAN": "IBAN",
    "BIC": "BIC",
    "E-Mail (Rechnung)": "E-mail (invoicing)",
    "Kontakt": "Contact",
    "Telefon": "Phone",
    "E-Mail (Kontakt)": "E-mail (contact)",
    "Register": "Register",
    "Wie System": "Same as system",
    "Hell": "Light",
    "Dunkel": "Dark",
    "Netto": "Net",
    "Positionen": "Line items",
    "Kundennummer": "Customer number",
    "Rechnungsdatum": "Invoice date",
}

# Anlern-Assistent, Ersteinrichtung, Einstellungen (0.4.1)
EN.update(
    {
        "1 Rechnung wartet aufs Anlernen": "1 invoice waiting to be taught",
        "1 Vorlage angelernt": "1 template taught",
        "Absender": "Sender",
        "Absender importieren": "Import sender",
        "Absender unvollständig": "Sender incomplete",
        "Absender unvollständig (Schritt 1)": "Sender incomplete (step 1)",
        "Absender unvollständig – bitte in den Einstellungen ergänzen.": "Sender incomplete – please complete it in the settings.",
        "Absender übernommen": "Sender imported",
        "Absender: {n}": "Sender: {n}",
        "Alles vollständig": "All complete",
        "Allgemein": "General",
        "Anlernen": "Teach",
        "Anlernen starten": "Start teaching",
        "Ansprechpartner (freiwillig)": "Contact person (optional)",
        "Arbeitsordner": "Working folder",
        "Arbeitsordner: {p}": "Working folder: {p}",
        "Artikelnummer": "Item number",
        "Aus Datei importieren…": "Import from file…",
        "Aus einer Rechnung (PDF) übernehmen…": "Take from an invoice (PDF)…",
        "Automatisch, ohne Nachfrage": "Automatic, without asking",
        "BIC (freiwillig)": "BIC (optional)",
        "Beispiel-PDFs": "Sample PDFs",
        "Bereich": "Section",
        "Bestellnummer (freiwillig)": "Order number (optional)",
        "Beträge": "Amounts",
        "Bezeichnung": "Description",
        "Bitte die Angaben eintippen.": "Please type in the details.",
        "Bitte einen Arbeitsordner angeben.": "Please enter a working folder.",
        "Bitte kurz prüfen.": "Please check briefly.",
        "Bitte prüfen und Fehlendes ergänzen.": "Please check and fill in what is missing.",
        "Bruttobetrag": "Gross amount",
        "CSV-Dateien (*.csv *.txt)": "CSV files (*.csv *.txt)",
        "Darin entstehen automatisch:": "Created inside automatically:",
        "Darin liegen Eingang, Ausgang, Pruefen, Fehler, Erledigt und Protokoll. Fakturafalter legt sie selbst an.": "Contains Eingang, Ausgang, Pruefen, Fehler, Erledigt and Protokoll. Fakturafalter creates them itself.",
        "Datei fehlt oder ist leer": "File missing or empty",
        "Datei nicht lesbar": "File not readable",
        "Dein Unternehmen als Absender. Am schnellsten: aus einer deiner Rechnungen übernehmen. Bei „Nur PDF“ kann jede Vorlage später einen eigenen Absender haben.": "Your company as sender. Quickest: take it from one of your invoices. With “PDF only”, each template can later have its own sender.",
        "Deine Warenwirtschaft legt zu jeder PDF eine CSV-Datei mit den Daten ab. Dann ist kein Anlernen nötig.": "Your ERP saves a CSV file with the data next to each PDF. No teaching needed then.",
        "Details im Log": "Details in the log",
        "Die App liest alles aus dem Rechnungsdruck. Jedes Layout lernst du einmal an.": "The app reads everything from the printed invoice. You teach each layout once.",
        "Die IBAN ist ungültig (Prüfziffer).": "The IBAN is invalid (check digits).",
        "Die Vorlage ist sicher. „Automatisch, ohne Nachfrage“ kannst du in den Einstellungen einschalten.": "The template is reliable. You can switch on “Automatic, without asking” in the settings.",
        "Die Warenwirtschaft legt zu jeder PDF eine CSV-Datei mit den Daten ab.": "The ERP saves a CSV file with the data next to each PDF.",
        "Die einzelnen Ordner trägst du nach der Einrichtung unter Einstellungen → Ordner ein.": "Enter the individual folders after setup under Settings → Folders.",
        "Diese Angaben stehen meist schon auf der PDF. Bitte kurz prüfen – sie werden nur einmal gespeichert.": "These details are usually already on the PDF. Please check briefly – they are saved only once.",
        "Du hast nur die gedruckten Rechnungen als PDF. Fakturafalter liest die Angaben daraus. Dafür zeigst du ihm einmal pro Layout, wo was steht.": "You only have the printed invoices as PDF. Fakturafalter reads the details from them. You show it once per layout where everything is.",
        "Du kannst ihn später in den Einstellungen ergänzen.": "You can complete it later in the settings.",
        "E-Mail (freiwillig)": "Email (optional)",
        "E-Mail Kontakt (freiwillig)": "Contact email (optional)",
        "E-Mail für Rechnungen (freiwillig)": "Email for invoices (optional)",
        "Eingang überwachen": "Watching the inbox",
        "Einheit": "Unit",
        "Einheit für alle Positionen": "Unit for all lines",
        "Einheiten erkannt: {liste}.": "Units recognised: {liste}.",
        "Einrichten": "Set up",
        "Einzelpreis": "Unit price",
        "Erwartet: CSV mit Kopfzeile Name;Strasse;PLZ;Ort;…": "Expected: CSV with header Name;Strasse;PLZ;Ort;…",
        "Fakturafalter einrichten": "Set up Fakturafalter",
        "Feld anklicken, dann den Wert in der PDF anklicken. Oder einfach eintippen – die App sucht ihn dann selbst.": "Click a field, then click the value in the PDF. Or just type it – the app then finds it itself.",
        "Fertig": "Done",
        "Fertig – Fakturafalter ist bereit.": "Done – Fakturafalter is ready.",
        "Firmenname": "Company name",
        "Fälligkeit oder Zahlungsbedingung": "Due date or payment terms",
        "Ganze Seite": "Whole page",
        "Gesamt": "Total",
        "Gespeichert: {nr}": "Saved: {nr}",
        "Gramm": "Gram",
        "Handelsregister (freiwillig)": "Commercial register (optional)",
        "In der PDF anklicken oder eintippen": "Click in the PDF or type",
        "Jetzt anlernen": "Teach now",
        "Karton": "Carton",
        "Kein Absender gefunden": "No sender found",
        "Kein gemeinsamer Absender – jede Vorlage bringt ihren eigenen mit.": "No common sender – each template brings its own.",
        "Kilogramm": "Kilogram",
        "Kilometer": "Kilometre",
        "Klicke in der PDF auf: <b>{was}</b>": "Click in the PDF on: <b>{was}</b>",
        "Kubikmeter": "Cubic metre",
        "Kundennummer (freiwillig)": "Customer number (optional)",
        "Käufer": "Buyer",
        "Käufer: ": "Buyer: ",
        "Käufer: Name": "Buyer: name",
        "Käufer: Ort": "Buyer: city",
        "Käufer: PLZ": "Buyer: postcode",
        "Käufer: Straße und Hausnummer": "Buyer: street and number",
        "Lege eine PDF mit ihrer CSV in den Eingang. Welche Spalten die CSV braucht, steht in der Anleitung (docs/csv-format.md). Das CSV-Profil liegt im Profilordner.": "Put a PDF with its CSV into the inbox. The columns the CSV needs are listed in the guide (docs/csv-format.md). The CSV profile is in the profile folder.",
        "Leistungsdatum oder -zeitraum": "Delivery date or period",
        "Liter": "Litre",
        "Menge": "Quantity",
        "Meter": "Metre",
        "Minute": "Minute",
        "Nachbessern": "Improve",
        "Nettobetrag": "Net amount",
        "Neue Rechnung anlernen…": "Teach a new invoice…",
        "Nicht gespeichert": "Not saved",
        "Konnte nicht speichern": "Could not save",
        "Die PDF blieb im Anlern-Ordner ({grund}).": "The PDF stayed in the learning folder ({grund}).",
        "Weiter mit der nächsten PDF ({i} von {n}).": "Continuing with the next PDF ({i} of {n}).",
        "Keine weitere PDF wartet: Lege die nächste Rechnung dieses Absenders in den Eingang (oder wähle sie unter „Anlernen“).": "No further PDF is waiting: put the next invoice from this sender into the input folder (or choose it under “Learn”).",
        "Noch einzurichten: {was}": "Still to set up: {was}",
        "Noch kein Rahmen. Zieh mit der Maus einen Rahmen um die Tabelle.": "No frame yet. Drag a frame around the table with the mouse.",
        "Noch keine Rechnung ohne Korrektur. Jede angelernte Rechnung zählt.": "No invoice without correction yet. Every taught invoice counts.",
        "Noch keine Vorlage. Lerne die erste Rechnung an – danach erscheint sie hier.": "No template yet. Teach the first invoice – it then appears here.",
        "Noch {n} Angaben offen": "{n} details still open",
        "Noch {n} Felder offen": "{n} fields still open",
        "Noch {n} Felder offen (Schritt 2)": "{n} fields still open (step 2)",
        "Noch {r} Rechnungen ohne Korrektur, dann kannst du „Automatisch, ohne Nachfrage“ einschalten.": "{r} more invoices without correction, then you can switch on “Automatic, without asking”.",
        "Nur PDF": "PDF only",
        "Nur nötig, wenn z. B. der Ausgang auf einem Netzlaufwerk liegen soll.": "Only needed if e.g. the outbox should be on a network drive.",
        "Nächste Seite": "Next page",
        "Oder aus einer Datei übernehmen:": "Or take from a file:",
        "Ohne Anlernen weiter": "Continue without teaching",
        "Ordner einzeln festlegen": "Set folders individually",
        "Ordner einzeln festlegen (für Fortgeschrittene)": "Set folders individually (advanced)",
        "PDF + CSV": "PDF + CSV",
        "PDF + CSV: {n} CSV-Profile": "PDF + CSV: {n} CSV profiles",
        "PDF nicht lesbar": "PDF not readable",
        "PDF und CSV": "PDF and CSV",
        "PDF-Dateien (*.pdf)": "PDF files (*.pdf)",
        "PDFs auswählen…": "Choose PDFs…",
        "Paar": "Pair",
        "Packung": "Pack",
        "Passt": "Correct",
        "Pauschale": "Lump sum",
        "Pflichtangaben": "Required details",
        "Pflichtangaben vollständig": "Required details complete",
        "Positionsnummer": "Line number",
        "Preis gilt für": "Price applies to",
        "Preiseinheit (z. B. pro 100)": "Price unit (e.g. per 100)",
        "Pro Rechnungslayout eine Vorlage. Nach {n} Rechnungen in Folge ohne Korrektur kannst du „Automatisch, ohne Nachfrage“ einschalten.": "One template per invoice layout. After {n} invoices in a row without correction you can switch on “Automatic, without asking”.",
        "Profilordner öffnen": "Open profile folder",
        "Quadratmeter": "Square metre",
        "Rechnung auswählen": "Choose invoice",
        "Rechnungen anlernen": "Teach invoices",
        "Rechnungen zum Anlernen": "Invoices to teach",
        "Rechnungsdaten": "Invoice data",
        "Rolle": "Roll",
        "Satz": "Set",
        "Schritt {n} von 4": "Step {n} of 4",
        "Sicher erkannt. Du kannst „Automatisch, ohne Nachfrage“ einschalten.": "Reliably recognised. You can switch on “Automatic, without asking”.",
        "Sicher erkannt. Neue Rechnungen laufen ohne Nachfrage.": "Reliably recognised. New invoices run without asking.",
        "So geht es weiter: Rechnungen in den Eingang legen. Neue Layouts landen in „Zu tun“ zum Anlernen. Alles lässt sich unter Einstellungen ändern.": "Next: put invoices into the inbox. New layouts appear under “To do” for teaching. Everything can be changed in the settings.",
        "Spalte „{name}“": "Column “{name}”",
        "Spalten zuordnen": "Assign columns",
        "Speichern && fertig": "Save && finish",
        "Speichern && nächste PDF": "Save && next PDF",
        "Später einrichten": "Set up later",
        "Steht auf jeder Rechnung als Verkäufer. Vorlagen (Nur PDF) und CSV-Profile können einen eigenen Absender haben – der geht dann vor.": "Appears on every invoice as seller. Templates (PDF only) and CSV profiles can have their own sender – that one then takes precedence.",
        "Straße und Hausnummer": "Street and number",
        "Stunde": "Hour",
        "Stück": "Piece",
        "Summe Positionen {s} = Netto {n}": "Sum of lines {s} = net {n}",
        "Summe Positionen {s} – Nettobetrag fehlt noch (Schritt 2)": "Sum of lines {s} – net amount still missing (step 2)",
        "Summe Positionen {s} ≠ Netto {n} – Rahmen oder Spalten prüfen": "Sum of lines {s} ≠ net {n} – check frame or columns",
        "Summe passt nicht zum Nettobetrag": "Sum does not match the net amount",
        "Tabelle erkannt": "Table recognised",
        "Tag": "Day",
        "Telefon (freiwillig)": "Phone (optional)",
        "Tonne": "Tonne",
        "USt-IdNr. oder Steuernummer – eins von beiden reicht.": "VAT ID or tax number – either one is enough.",
        "USt-Satz": "VAT rate",
        "Umsatzsteuer": "VAT",
        "Unbekannte Einheit „{e}“ ist:": "Unknown unit “{e}” is:",
        "Positionen ohne Einheit sind:": "Items without a unit are:",
        "Menge × Preis ÷ Preiseinheit {pe} = {b}": "Quantity × price ÷ price unit {pe} = {b}",
        "Vergrößern": "Zoom in",
        "Vergrößern (Strg+Mausrad)": "Zoom in (Ctrl+mouse wheel)",
        "Seite einpassen (auch: Doppelklick auf eine leere Stelle)": "Fit page (or double-click an empty spot)",
        "Verkleinern": "Zoom out",
        "Verkleinern (Strg+Mausrad)": "Zoom out (Ctrl+mouse wheel)",
        "Vier kurze Schritte, danach läuft alles von selbst.": "Four short steps, then everything runs by itself.",
        "Vorige Seite": "Previous page",
        "Vorlage anlernen": "Teach template",
        "Vorlage anlernen: {name}  ·  PDF {i} von {n}": "Teach template: {name}  ·  PDF {i} of {n}",
        "Vorlage: {n} von {ab} Rechnungen ohne Korrektur.": "Template: {n} of {ab} invoices without correction.",
        "Zähler zurückgesetzt: {grund}.": "Counter reset: {grund}.",
        "Empfohlen: Die Rechnung nennt Skonto. Bitte die Zahlungsbedingung übernehmen – sonst kann sie nicht gespeichert werden.": "Recommended: the invoice mentions an early-payment discount. Please take over the payment terms – otherwise it cannot be saved.",
        "Empfohlen: Die Rechnung nennt eine Zahlungsbedingung.": "Recommended: the invoice states payment terms.",
        "Empfohlen: Zahlungsbedingung aus dem Druck. Steht sie über mehrere Zeilen, den ganzen Absatz einrahmen.": "Recommended: payment terms from the print. If they span several lines, draw a frame around the whole paragraph.",
        "Empfohlen: Zahlungsbedingung über mehrere Zeilen. Passt der Rahmen?": "Recommended: payment terms over several lines. Does the frame fit?",
        "Vorlagen & Anlernen": "Templates & teaching",
        "Vorschau: so liest die App die Tabelle": "Preview: how the app reads the table",
        "Wartet auf deinen Klick in der PDF.": "Waiting for your click in the PDF.",
        "Weiter": "Next",
        "Weiter anlernen": "Continue teaching",
        "Weiter: Positionen": "Next: line items",
        "Weiter: Rechnungsdaten": "Next: invoice data",
        "Weitere Angaben (freiwillig)": "Further details (optional)",
        "Wer stellt die Rechnung aus?": "Who issues the invoice?",
        "Wer stellt die Rechnungen aus?": "Who issues the invoices?",
        "Wert in der PDF anklicken": "Click the value in the PDF",
        "Wo sollen deine Rechnungen liegen?": "Where should your invoices live?",
        "Woher kommen deine Rechnungsdaten?": "Where does your invoice data come from?",
        "Woher kommen die Rechnungsdaten?": "Where does the invoice data come from?",
        "Wähle eine oder mehrere echte Rechnungen aus – am besten verschiedene Layouts. Pro Rechnung klickst du die Angaben einmal an.": "Choose one or more real invoices – ideally different layouts. For each invoice you click the details once.",
        "Wähle einen Ordner. Fakturafalter legt darin alles Nötige selbst an.": "Choose a folder. Fakturafalter creates everything it needs inside.",
        "Zieh in der PDF einen Rahmen um die Tabelle (mit Kopfzeile). Dann sag pro Spalte, was drinsteht.": "Drag a frame around the table in the PDF (with header row). Then say for each column what it contains.",
        "Zurück": "Back",
        "bitte prüfen": "please check",
        "bitte wählen": "please choose",
        "braucht deinen Blick, z. B. neues Layout": "needs your attention, e.g. new layout",
        "erkannt": "recognised",
        "fehlt": "missing",
        "fertige E-Rechnungen": "finished e-invoices",
        "hier legst du Rechnungen ab (PDF, CSV oder XML, je nach Eingangsformat)": "put invoices here (PDF, CSV or XML, depending on the input format)",
        "ignorieren": "ignore",
        "konnte nicht erstellt werden, mit Begründung": "could not be created, with reason",
        "neuer Absender": "new sender",
        "verarbeitete Originale": "processed originals",
        "{datei}  ·  Seite {i} von {n}": "{datei}  ·  page {i} of {n}",
        "{n} Kunden geladen": "{n} customers loaded",
        "{n} Positionen, {s} Spalten": "{n} lines, {s} columns",
        "{n} Rechnungen warten aufs Anlernen": "{n} invoices waiting to be taught",
        "{n} Vorlagen angelernt": "{n} templates taught",
        "{n} von {ab} ohne Korrektur": "{n} of {ab} without correction",
        "{x} von {n} erledigt": "{x} of {n} done",
        "Ändern…": "Change…",
        "… und {n} weitere": "… and {n} more",
        "1 Einheit": "1 unit",
        "100 Einheiten": "100 units",
        "1000 Einheiten": "1000 units",
        "aus Spalte lesen": "read from column",
    }
)

# 0.4.2
EN.update(
    {
        "Bekannter Absender:": "Known sender:",
        "Bekannter Absender": "Known sender",
        "Neuer Absender (aus der PDF)": "New sender (from the PDF)",
        "Neues Rechnungslayout eines Absenders, den die App schon kennt?": "New invoice layout from a sender the app already knows?",
        "Noch kein Absender gespeichert.": "No sender saved yet.",
        "Bereich ziehen": "Drag area",
        "Bereich ziehen: Rahmen um den Wert in der PDF ziehen (mehrere Wörter oder Zeilen)": "Drag area: draw a frame around the value in the PDF (several words or lines)",
        "Wartet auf deinen Rahmen in der PDF.": "Waiting for your frame in the PDF.",
        "Ziehe in der PDF einen Rahmen um: <b>{was}</b>": "Draw a frame in the PDF around: <b>{was}</b>",
        "Bereich übernommen": "Area applied",
        "Im Rahmen steht kein Text.": "There is no text inside the frame.",
        "Anschrift als Block": "Address as a block",
        "Anschrift übernommen": "Address applied",
        "Ganze Anschrift auf einmal: Rahmen ziehen oder Zeilen mit Strg+Klick wählen.": "Whole address at once: draw a frame or pick the lines with Ctrl+click.",
        "Name, Adresszusatz, Straße, PLZ und Ort aus einem Rahmen übernehmen": "Take name, address line 2, street, postcode and city from one frame",
        "Ziehe einen Rahmen um die <b>ganze Käuferanschrift</b> – oder wähle die Zeilen mit Strg+Klick und dann "
        "„Übernehmen“.": "Draw a frame around the <b>whole buyer address</b> – or pick the lines with Ctrl+click, then “Apply”.",
        "Übernehmen": "Apply",
        "Käufer: Adresszusatz (freiwillig)": "Buyer: address line 2 (optional)",
        "Adresszusatz (freiwillig)": "Address line 2 (optional)",
        "Käufer: Adresszeile 3 (freiwillig)": "Buyer: address line 3 (optional)",
        "Käufer: Kontaktstelle (freiwillig)": "Buyer: contact (optional)",
        "Sitzt eine Spaltenlinie falsch, zieh sie in der PDF mit der Maus an die richtige Stelle.": "If a column line is in the wrong place, drag it in the PDF to the right spot.",
        # 0.4.3: Spalten als eigene Rahmen, Diagnose
        "Spalte „{name}“ hinzugefügt": "Column “{name}” added",
        "{n} Werte erkannt. Bedeutung rechts in der Liste ändern.": "{n} values recognised. Change the meaning in the list on the right.",
        "Jetzt: Rahmen um eine Spalte ziehen (Kopfzeile bis letzte Position).": "Now: draw a frame around one column (header to last item).",
        "Jetzt: Rahmen um die ganze Tabelle ziehen.": "Now: draw a frame around the whole table.",
        "Spalte hinzufügen": "Add column",
        "Zieh in der PDF einen Rahmen über eine Spalte – von der Überschrift bis zur letzten Position.": "In the PDF, draw a frame over one column – from the heading to the last item.",
        "Tabellenrahmen neu ziehen": "Redraw table frame",
        "Zieh in der PDF einen Rahmen um die ganze Tabelle. Gezogene Spalten darin bleiben.": "In the PDF, draw a frame around the whole table. Columns you drew inside it are kept.",
        "Spalte „{name}“ entfernt": "Column “{name}” removed",
        "Diagnose kopiert": "Diagnostics copied",
        "Enthält nur Lage und Form der Wörter (z. B. „Aaaa 99,99“), keinen Rechnungstext. Füge sie in deine Nachricht an den Support ein.": "Contains only the position and shape of the words (e.g. “Aaaa 99,99”), no invoice text. Paste it into your message to support.",
        "Klappt das nicht, zieh die Spalten einzeln: „Spalte hinzufügen“, dann einen Rahmen über die Spalte ziehen und die Bedeutung wählen.": "If that does not work, draw the columns one by one: “Add column”, then draw a frame over the column and choose its meaning.",
        "Einen Rahmen über eine einzelne Spalte ziehen": "Draw a frame over a single column",
        "Den Rahmen um die ganze Tabelle neu ziehen": "Redraw the frame around the whole table",
        "Diagnose kopieren": "Copy diagnostics",
        "Lage und Form der Wörter ohne Rechnungstext in die Zwischenablage kopieren": "Copy the position and shape of the words, without invoice text, to the clipboard",
        "Bedeutung der Spalte {n}": "Meaning of column {n}",
        "{n} Werte": "{n} values",
        "Entfernen": "Remove",
        "Spalte {n} entfernen": "Remove column {n}",
        "Tipp: „Diagnose kopieren“ erstellt eine Beschreibung ohne Rechnungstext für den Support.": "Tip: “Copy diagnostics” creates a description without invoice text for support.",
    }
)

# Texte, die über Variablen übersetzt werden (für den Vollständigkeitstest)
DYNAMISCH = (
    "Erledigt",
    "Firma",
    "Anschrift",
    "Straße",
    "PLZ",
    "Ort",
    "USt-IdNr.",
    "Steuernummer",
    "IBAN",
    "BIC",
    "E-Mail (Rechnung)",
    "Kontakt",
    "Telefon",
    "E-Mail (Kontakt)",
    "Register",
    "Wie System",
    "Hell",
    "Dunkel",
    "Netto",
    "Positionen",
    "Kundennummer",
    "Rechnungsdatum",
    "USt",
    "Rechnungsnummer",
    "Leistungsdatum",
    "Leistungszeitraum",
    "Steuersatz",
)
# Feld-, Spalten-, Einheiten- und Bereichsnamen (0.4.1)
DYNAMISCH += (
    "Absender",
    "Allgemein",
    "Ansprechpartner (freiwillig)",
    "Artikelnummer",
    "Artikelnummer des Verkäufers",
    "Ausgang",
    "BIC (freiwillig)",
    "Bestellnummer (freiwillig)",
    "Bezeichnung",
    "Bruttobetrag",
    "E-Mail (freiwillig)",
    "E-Mail Kontakt (freiwillig)",
    "E-Mail für Rechnungen (freiwillig)",
    "Eingang",
    "Einheit",
    "Einzelpreis",
    "Fehler",
    "Fertig",
    "Firmenname",
    "Fälligkeit oder Zahlungsbedingung",
    "Gesamt",
    "Gramm",
    "Handelsregister (freiwillig)",
    "Karton",
    "Kilogramm",
    "Kilometer",
    "Kubikmeter",
    "Käufer: Kundennummer (freiwillig)",
    "Käufer: Name",
    "Käufer: Ort",
    "Käufer: PLZ",
    "Käufer: Straße und Hausnummer",
    "Leistungsdatum oder -zeitraum",
    "Liter",
    "Menge",
    "Meter",
    "Minute",
    "Nettobetrag",
    "Ordner",
    "Paar",
    "Packung",
    "Pauschale",
    "Positionsnummer",
    "Preiseinheit (z. B. pro 100)",
    "Prüfung",
    "Quadratmeter",
    "Rechnungen anlernen",
    "Rechnungsdaten",
    "Rolle",
    "Satz",
    "Straße und Hausnummer",
    "Stunde",
    "Stück",
    "Tag",
    "Telefon (freiwillig)",
    "Tonne",
    "USt-Satz",
    "Umsatzsteuer",
    "Vorlagen & Anlernen",
    "Zu prüfen",
    "braucht deinen Blick, z. B. neues Layout",
    "fertige E-Rechnungen",
    "hier legst du Rechnungen ab (PDF, CSV oder XML, je nach Eingangsformat)",
    "ignorieren",
    "konnte nicht erstellt werden, mit Begründung",
    "verarbeitete Originale",
    "1 Einheit",
    "100 Einheiten",
    "1000 Einheiten",
    "aus Spalte lesen",
    "Käufer: Adresszusatz (freiwillig)",
    "Adresszusatz (freiwillig)",
    "Käufer: Adresszeile 3 (freiwillig)",
    "Käufer: Kontaktstelle (freiwillig)",
)
# Bereiche festlegen (0.4.5)
DYNAMISCH += (
    "Bereiche",
    "Anschrift Empfänger",
    "Rechnungskopf (Nr., Datum, Kd.-Nr., Best.-Nr.)",
    "Positionstabelle",
    "Summen",
    "Zahlungsbedingungen",
    "allen Seiten",
    "erster Seite",
    "letzter Seite",
)
DYNAMISCH += (
    "Im festgelegten Bereich nicht gefunden.",
    "Gelesen aus dem Bereich „Zahlungsbedingungen“. Passt das?",
    "Im Bereich „Anschrift Empfänger“ keine Zeile „PLZ Ort“ gefunden.",
)
EN.update(
    {
        "Absender unvollständig (Schritt 2)": "Sender incomplete (step 2)",
        "Noch {n} Felder offen (Schritt 3)": "{n} fields still open (step 3)",
        "Summe Positionen {s} – Nettobetrag fehlt noch (Schritt 3)": "Line item total {s} – net amount still missing (step 3)",
        "Bereiche": "Areas",
        "Bereiche festlegen": "Define areas",
        "Bereiche bearbeiten…": "Edit areas…",
        "Anschrift Empfänger": "Recipient address",
        "Rechnungskopf (Nr., Datum, Kd.-Nr., Best.-Nr.)": "Invoice header (no., date, customer no., order no.)",
        "Positionstabelle": "Line item table",
        "Summen": "Totals",
        "Zahlungsbedingungen": "Payment terms",
        "allen Seiten": "all pages",
        "erster Seite": "first page",
        "letzter Seite": "last page",
        "Gilt auf:": "Applies to:",
        "Bereich anklicken, dann in der PDF einen Rahmen darum ziehen. Diese Angaben werden danach nur noch innerhalb "
        "deiner Rahmen gelesen. Freiwillig – „Weiter“ geht immer.": "Click an area, then draw a frame around it in the PDF. These details are then read only inside your "
        "frames. Optional – “Next” always works.",
        "„Vorschlag übernehmen“ setzt den Rahmen der automatischen Erkennung; ist er zu klein, zieh ihn einfach größer "
        "neu.": "“Use suggestion” sets the frame found by automatic recognition; if it is too small, simply draw a larger "
        "one.",
        "Bereich entfernt: {name}": "Area removed: {name}",
        "Bereich gesetzt: {name}": "Area set: {name}",
        "Vorschlag übernommen: {name}": "Suggestion used: {name}",
        "Vorschlag übernehmen": "Use suggestion",
        "Kein Vorschlag": "No suggestion",
        "Die automatische Erkennung hat hier nichts gefunden. Bitte einen Rahmen ziehen.": "Automatic recognition found nothing here. Please draw a frame.",
        "Eine Rechnung dieses Absenders wählen und die Bereiche (Anschrift, Rechnungskopf, Summen …) neu ziehen": "Choose an invoice from this sender and redraw the areas (address, invoice header, totals …)",
        "Kein Rahmen – automatische Erkennung": "No frame – automatic recognition",
        "Rahmen gesetzt": "Frame set",
        "Rahmen in der PDF ziehen": "Draw a frame in the PDF",
        "Neu gelesen: {felder}.": "Read again: {felder}.",
        "Werte unverändert.": "Values unchanged.",
        "Zählt beim Speichern als Korrektur: Bereich „{name}“ geändert, der Zähler beginnt wieder bei 0.": "Counts as a correction when saving: area “{name}” changed, the counter starts again at 0.",
        "Seite {s}": "Page {s}",
        "alle {n} Seiten": "all {n} pages",
        "{name}: gilt auf {wo}": "{name}: applies to {wo}",
        "{n} Positionen gelesen.": "{n} line items read.",
        "{n} von {m} Bereichen gesetzt": "{n} of {m} areas set",
        "Weiter ▶": "Next ▶",
        "Im festgelegten Bereich nicht gefunden.": "Not found in the defined area.",
        "Gelesen aus dem Bereich „Zahlungsbedingungen“. Passt das?": "Read from the “Payment terms” area. Is that right?",
        "Im Bereich „Anschrift Empfänger“ keine Zeile „PLZ Ort“ gefunden.": "No “postcode town” line found in the “Recipient address” area.",
    }
)
# Robustheit (0.4.6): Rahmenvorrang, Gegenprobe, Typprüfung, Selbstkontrolle
DYNAMISCH += (
    "Im gezogenen Rahmen nicht gefunden.",
    "Rechnerisch bestimmt: Summe der Positionen = Netto, Netto + USt = Brutto. Passt das?",
    "Summen gehen nicht auf (Positionen, Netto, USt, Brutto) – bitte prüfen.",
    "Gelesener Wert ist keine PLZ (5 Ziffern) – nicht übernommen.",
    "Gelesener Wert ist kein gültiges Datum – nicht übernommen.",
    "Gelesener Wert ist kein Betrag – nicht übernommen.",
    "Gelesener Wert ist kein Steuersatz – nicht übernommen.",
    "Selbstkontrolle: Nach dem letzten Speichern hat die Vorlage dieses Feld anders gelesen – bitte prüfen.",
    "Selbstkontrolle: Nach dem letzten Speichern hat die Vorlage die Positionen anders gelesen – bitte prüfen.",
    "Selbstkontrolle offen: Die Vorlage {profil}-{kennung} hat {name} nach dem letzten Anlernen anders gelesen als bestätigt – bitte prüfen. Bestätigt ist es, sobald eine angelernte PDF dieses Absenders das Feld wieder richtig liest.",
)
EN.update(
    {
        "Im gezogenen Rahmen nicht gefunden.": "Not found in the drawn frame.",
        "Rechnerisch bestimmt: Summe der Positionen = Netto, Netto + USt = Brutto. Passt das?": "Determined by calculation: line item total = net, net + VAT = gross. Is that right?",
        "Summen gehen nicht auf (Positionen, Netto, USt, Brutto) – bitte prüfen.": "Totals do not add up (line items, net, VAT, gross) – please check.",
        "Gelesener Wert ist keine PLZ (5 Ziffern) – nicht übernommen.": "The value read is not a postcode (5 digits) – not used.",
        "Gelesener Wert ist kein gültiges Datum – nicht übernommen.": "The value read is not a valid date – not used.",
        "Gelesener Wert ist kein Betrag – nicht übernommen.": "The value read is not an amount – not used.",
        "Gelesener Wert ist kein Steuersatz – nicht übernommen.": "The value read is not a tax rate – not used.",
        "Selbstkontrolle: Nach dem letzten Speichern hat die Vorlage dieses Feld anders gelesen – bitte prüfen.": "Self-check: after the last save, the template read this field differently – please check.",
        "Selbstkontrolle: Mit der neuen Vorlage anders gelesen: {felder}. Die Felder sind bei der nächsten PDF "
        "markiert – Details im Log.": "Self-check: the new template read these differently: {felder}. The fields are marked on the next PDF "
        "– details in the log.",
        "Selbstkontrolle: Nach dem letzten Speichern hat die Vorlage die Positionen anders gelesen – bitte prüfen.": "Self-check: after the last save, the template read the line items differently – please check.",
        "Selbstkontrolle offen: Die Vorlage {profil}-{kennung} hat {name} nach dem letzten Anlernen anders gelesen als bestätigt – bitte prüfen. Bestätigt ist es, sobald eine angelernte PDF dieses Absenders das Feld wieder richtig liest.": "Self-check open: template {profil}-{kennung} read {name} differently after the last training than confirmed – please check. It is confirmed once a trained PDF from this sender reads the field correctly again.",
        "Felder bestätigen": "Confirm fields",
        "Felder bestätigt": "Fields confirmed",
        "Die offene Selbstkontrolle der Vorlage {vorlage} ist erledigt.": "The open self-check for template {vorlage} is done.",
        "Felder nicht bestätigt": "Fields not confirmed",
        "Die Vorlage wurde nicht gefunden.": "The template was not found.",
    }
)
# Begründungen der lokalen Prüfung (validierung.gruende)
EN.update(
    {
        "PDF/A-Regel": "PDF/A rule",
        "PDF/A-Prüfung (veraPDF) ohne Ergebnis – PDF/A-Konformität nicht geprüft": "PDF/A check (veraPDF) returned no result – PDF/A conformance not verified",
        "{werkzeug}: Prüfung konnte nicht laufen ({fehler})": "{werkzeug}: validation could not run ({fehler})",
        "PDF/A-Prüfung (veraPDF) nicht bestanden – das PDF ist nicht PDF/A-3-konform": "PDF/A check (veraPDF) failed – the PDF is not PDF/A-3 compliant",
        "PDF/A-3- bzw. ZUGFeRD-Prüfung (Mustang/veraPDF) nicht bestanden": "PDF/A-3 or ZUGFeRD check (Mustang/veraPDF) failed",
        "Prüfung der Rechnungsdaten nach EN 16931 (KoSIT) nicht bestanden": "Validation of the invoice data against EN 16931 (KoSIT) failed",
        "eingebettete XML": "embedded XML",
        "und {n} weitere (siehe Logdatei)": "and {n} more (see log file)",
        "ohne Einzelmeldung abgelehnt (siehe Logdatei)": "rejected without a detailed message (see log file)",
    }
)

# Einheiten aus 0.4.8 (anlernen.EINHEIT_NAMEN, UN/ECE Rec 20/21)
DYNAMISCH += (
    "Woche",
    "Monat",
    "Jahr",
    "Millimeter",
    "Zentimeter",
    "Milliliter",
    "Kilowattstunde",
    "Dutzend",
    "Palette",
    "Sack",
    "Kiste",
    "Flasche",
    "Blatt",
)
EN.update(
    {
        "Woche": "Week",
        "Monat": "Month",
        "Jahr": "Year",
        "Millimeter": "Millimetre",
        "Zentimeter": "Centimetre",
        "Milliliter": "Millilitre",
        "Kilowattstunde": "Kilowatt hour",
        "Dutzend": "Dozen",
        "Palette": "Pallet",
        "Sack": "Sack",
        "Kiste": "Box",
        "Flasche": "Bottle",
        "Blatt": "Sheet",
    }
)


# 0.5.0 – Assistenten für CSV/XML, Überwachungsschalter, Absender-Profile, neue Einstellungs-Gliederung
EN.update(
    {
        "(ohne Namen)": "(no name)",
        "Absender entfernt": "Sender removed",
        "Absender-Profil": "Sender profile",
        "Andere XML-Formate (z. B. DATEV, Lexware) werden nicht gelesen – die Datei kommt dann mit Begründung in den Fehlerordner.": "Other XML formats (e.g. DATEV, Lexware) are not read – such a file goes to the error folder with a reason.",
        "Auf die zweite Datei warten (Minuten)": "Wait for the second file (minutes)",
        "Bitte einen Namen angeben.": "Please enter a name.",
        "CSV einrichten": "Set up CSV",
        "CSV einrichten…": "Set up CSV…",
        "CSV-Datei auswählen…": "Choose CSV file…",
        "CSV-Zuordnungen": "CSV mappings",
        "Das gewählte Profil gilt beim Speichern für alle Rechnungen ohne eigenen Absender.": "When you save, the selected profile applies to all invoices without their own sender.",
        "Datei lässt sich nicht lesen": "File cannot be read",
        "Dateien: {m}": "Files: {m}",
        "Datumsformat": "Date format",
        "Deine Software legt zu jeder PDF eine ZUGFeRD- oder XRechnung-XML ab. Nichts anzulernen, nichts zuzuordnen.": "Your software saves a ZUGFeRD or XRechnung XML next to each PDF. Nothing to train, nothing to map.",
        "Dezimalzeichen": "Decimal separator",
        "Nachkommastellen bei Preisen": "Decimal places for prices",
        "Wie in der Quelle": "As in the source",
        "„Wie in der Quelle“ übernimmt jeden Preis so, wie er in der Datei steht. Nullen am Ende fallen weg: aus 12,230000 wird 12,23. Wählen Sie eine feste Zahl, wenn Ihr System zu viele Stellen ausgibt, zum Beispiel 12,2299999. Der Preis wird dann auf diese Stellen gerundet. Passen die Summen danach nicht mehr, landet die Rechnung unter „Zu prüfen“. Beträge und Summen bleiben, wie sie sind.": "“As in the source” takes every price exactly as it is in the file. Trailing zeros are dropped: 12.230000 "
        "becomes 12.23. Choose a fixed number if your system outputs too many digits, for example 12.2299999. The price is "
        "then rounded to that many digits. If the totals no longer match, the invoice goes to “To review”. Amounts and "
        "totals stay as they are.",
        "Die Software legt zu jeder PDF eine ZUGFeRD- oder XRechnung-XML ab.": "The software saves a ZUGFeRD or XRechnung XML next to each PDF.",
        "Die Verarbeitung startet, sobald PDF und CSV bzw. XML mit gleichem Namen im Eingang liegen. Kommt die zweite Datei nicht, geht es nach dieser Zeit über die Rechnungsnummer weiter. 0 = nicht warten.": "Processing starts as soon as a PDF and a CSV or XML with the same name are in the inbox. If the second file "
        "does not arrive, matching by invoice number takes over after this time. 0 = do not wait.",
        "Diese Datei hat getrennte Kopf- und Positionszeilen (Satzart). Das richtet der Assistent nicht ein – ein Profil dafür schreibst du von Hand (siehe docs/csv-format.md).": "This file has separate header and line records (record type). The assistant does not set that up – write a "
        "profile for it by hand (see docs/csv-format.md).",
        "Eine Beispiel-CSV aus deiner Warenwirtschaft genügt. Danach liest Fakturafalter jede CSV dieser Art von selbst.": "One sample CSV from your inventory system is enough. After that Fakturafalter reads every CSV of this kind "
        "by itself.",
        "Eingang überwachen an/aus": "Monitor inbox on/off",
        "Einheiten ohne Zuordnung (kommen zur Prüfung): {e}": "Units without mapping (go to review): {e}",
        "Einschalten": "Turn on",
        "Fakturafalter erzeugt ZUGFeRD-PDFs (EN 16931, PDF/A-3): die Rechnung zum Ansehen mit den Daten darin.": "Fakturafalter creates ZUGFeRD PDFs (EN 16931, PDF/A-3): the invoice to look at, with the data inside.",
        "Fakturafalter hat es erkannt. Passt die Vorschau nicht, stelle es hier um.": "Fakturafalter detected it. If the preview looks wrong, change it here.",
        "Fehler: {g}": "Error: {g}",
        "Fertig – die CSV ist eingerichtet.": "Done – the CSV is set up.",
        "Fertig – „PDF + XML“ ist eingeschaltet.": "Done – “PDF + XML” is turned on.",
        "Feste Zuordnung nach EN 16931 – nichts einzurichten. Fehlt der Verkäufer in der XML, gilt der Absender aus den Einstellungen.": "Fixed mapping according to EN 16931 – nothing to set up. If the XML has no seller, the sender from the "
        "settings applies.",
        "Format und Spaltenzuordnung mit einer Beispiel-CSV ändern": "Change format and column mapping with a sample CSV",
        "In der Spalte steht der Steuersatz – er wird direkt übernommen.": "The column contains the tax rate – it is used directly.",
        "Lege ab jetzt die PDF und die CSV mit gleichem Namen in den Eingang. Ändern kannst du die Zuordnung unter Einstellungen → Eingang & Vorlagen.": "From now on, put the PDF and the CSV with the same name into the inbox. You can change the mapping under "
        "Settings → Input & templates.",
        "Lege ab jetzt die PDF und die XML mit gleichem Namen in den Eingang. Fakturafalter bettet die Daten in die PDF ein und prüft das Ergebnis.": "From now on, put the PDF and the XML with the same name into the inbox. Fakturafalter embeds the data in the "
        "PDF and checks the result.",
        "Mit dieser Einstellung nicht lesbar": "Not readable with this setting",
        "Name für diese Zuordnung": "Name for this mapping",
        "Neue CSV einrichten…": "Set up new CSV…",
        "CSV-Vorlage speichern…": "Save CSV template…",
        "Spalten zuordnen": "Map columns",
        "eine Datei = eine Rechnung. Zuerst die Spalten, jetzt die Blöcke. ": "One file = one invoice. Columns first, then blocks. ",
        "Felder je Block sind frei wählbar. Genau ein Block wiederholt sich (Positionen).": "Fields per block are free to choose. Exactly one block is repeating (line items).",
        "Blöcke festlegen": "Define blocks",
        "z. B. #Kopf": "e.g. #Kopf",
        "Hinweis: Kopffeld in mehreren Blöcken wird verglichen, Abweichung → Zu prüfen ({t}).": "Note: a header field in several blocks will be compared; a difference → needs review ({t}).",
        "Im Eingang würde derzeit das Profil „{n}“ greifen, nicht dieses. Es steht weiter oben und passt ebenfalls. Reihenfolge in den Einstellungen prüfen.": "In the inbox, profile “{n}” would apply now, not this one. It is listed higher and also matches. Check the order in Settings.",
        "Blöcke in dieser Datei": "Blocks in this file",
        "eine Datei = eine Rechnung. Zuerst die Spalten, jetzt die Blöcke. Felder je Block sind frei wählbar. Genau ein Block wiederholt sich (Positionen).": "One file = one invoice. Columns first, then blocks. Fields per block are free to choose. Exactly one block is repeating (line items).",
        "Marker (optional)": "Marker (optional)",
        "Spalten in diesem Block": "Columns in this block",
        "Dieser Block wiederholt sich (Positionsblock).": "This block repeats (line-item block).",
        "Genau ein Block darf das sein. Positionsfelder (Bezeichnung, Menge, Preis, Einheit, Steuer der Zeile, …) gehören in diesen Block.": "Exactly one block may do that. Line-item fields (description, quantity, price, unit, line tax, …) belong in this block.",
        "Felder in diesem Block (frei wählbar)": "Fields in this block (freely chosen)",
        "Marker (optional): steht in der Datei eine eigene Zeile wie #Kopf, trage den Wortlaut hier ein. Die Markerzeile erscheint nicht auf der Rechnung. Ohne Marker erkennt Fakturafalter den Block an seiner Kopfzeile.": "Marker (optional): if the file has a line such as #Header, enter the wording here. The marker line does not appear on the invoice. Without a marker, Fakturafalter recognises the block by its header row.",
        "Es muss genau einen wiederholenden Block (Positionen) geben.": "There must be exactly one repeating block (line items).",
        "Positionsfelder dürfen nur im wiederholenden Block liegen ({t}).": "Line-item fields may only be in the repeating block ({t}).",
        "„{p}“ bleibt für gewollte Leerzeilen reserviert und kann kein Marker sein.": "“{p}” remains reserved for intentional blank lines and cannot be a marker.",
        "Hinweis: Der Marker „{m}“ gleicht einem Spaltennamen.": "Note: the marker “{m}” looks like a column name.",
        "Diese Datei sieht nach mehreren Blöcken aus.": "This file looks like it has several blocks.",
        "Ob die Rechnung vollständig ist, prüft Fakturafalter am Ende, wenn alle Blöcke zusammengeführt sind.": "Fakturafalter checks whether the invoice is complete at the end, once all blocks have been merged.",
        "Noch nicht zugeordnet, aber empfohlen: {was}.": "Not yet mapped, but recommended: {was}.",
        "Summen": "Totals",
        "Lieferung": "Delivery",
        "Zahlung": "Payment",
        "Kopfzeile": "Header row",
        "Marker": "Marker",
        "CSV-Dateien (*.csv)": "CSV files (*.csv)",
        "CSV-Vorlage speichern": "Save CSV template",
        "Minimal": "Minimal",
        "Vollständig": "Full",
        "Beide": "Both",
        "Ordner für die Vorlagen": "Folder for the templates",
        "Vorlage gespeichert": "Template saved",
        "Eingebautes Standardprofil, greift zuletzt. Lässt sich nicht löschen oder verschieben.": "Built-in standard profile, used last. It cannot be deleted or moved.",
        "Neue Dateien im Eingang bleiben liegen, bis du die Überwachung einschaltest.": "New files stay in the inbox until you turn monitoring on.",
        "Noch keine CSV eingerichtet.": "No CSV set up yet.",
        "Noch keine Datei gewählt.": "No file chosen yet.",
        "Noch zuordnen: {was}": "Still to map: {was}",
        "Optional: Probe mit einer XML deiner Software.": "Optional: test with an XML from your software.",
        "PDF + XML": "PDF + XML",
        "PDF + XML: ZUGFeRD / XRechnung (CII oder UBL)": "PDF + XML: ZUGFeRD / XRechnung (CII or UBL)",
        "PDF und XML": "PDF and XML",
        "Probe fehlgeschlagen: {f}": "Test failed: {f}",
        "Probe mit deiner Datei": "Test with your file",
        "Probe mit einer XML…": "Test with an XML…",
        "Ruht, solange die Einstellungen offen sind.": "Paused while the settings are open.",
        "Schritt {n} von {m}": "Step {n} of {m}",
        "So würde Fakturafalter die Rechnungen lesen. Es wird nichts erzeugt oder verschoben.": "This is how Fakturafalter would read the invoices. Nothing is created or moved.",
        "Spalte {s}": "Column {s}",
        "Steuer": "Tax",
        "Steuerwert {w}": "Tax value {w}",
        "Stimmt das Format?": "Is the format right?",
        "Trennzeichen": "Delimiter",
        "Was bedeutet welcher Wert? Unklares bleibt auf „prüfen“ – solche Rechnungen kommen zur Prüfung, nichts wird geraten.": "What does each value mean? Anything unclear stays on “review” – such invoices go to review, nothing is "
        "guessed.",
        "Was steht in welcher Spalte?": "What is in which column?",
        "Welche CSV legt deine Warenwirtschaft ab?": "Which CSV does your inventory system save?",
        "Welche XML legt deine Software ab?": "Which XML does your software save?",
        "Wie Fakturafalter die CSV deiner Warenwirtschaft liest: Format und welche Spalte was bedeutet. Trennzeichen, Zeichensatz und Dezimalzeichen erkennt der Assistent selbst.": "How Fakturafalter reads the CSV from your inventory system: format and what each column means. The "
        "assistant detects delimiter, encoding and decimal separator by itself.",
        "Wähle eine Beispiel-CSV: Der Assistent erkennt das Format und schlägt vor, welche Spalte was bedeutet.": "Choose a sample CSV: the assistant detects the format and suggests what each column means.",
        "Wähle eine Beispiel-XML. Erkannt werden ZUGFeRD/Factur-X und XRechnung, jeweils als CII oder UBL.": "Choose a sample XML. ZUGFeRD/Factur-X and XRechnung are recognised, each as CII or UBL.",
        "Wähle eine echte Export-Datei. Sie wird nur gelesen, nicht verändert.": "Choose a real export file. It is only read, not changed.",
        "XML einrichten": "Set up XML",
        "XML einrichten…": "Set up XML…",
        "XML-Datei auswählen…": "Choose XML file…",
        "XML-Dateien (*.xml)": "XML files (*.xml)",
        "XML-Eingang": "XML input",
        "ZUGFeRD / Factur-X und XRechnung, jeweils CII oder UBL": "ZUGFeRD / Factur-X and XRechnung, each CII or UBL",
        "ZUGFeRD/Factur-X- und XRechnung-Dateien (CII oder UBL) liest Fakturafalter fest – eine Zuordnung ist nicht nötig.": "Fakturafalter reads ZUGFeRD/Factur-X and XRechnung files (CII or UBL) with a fixed mapping – no mapping "
        "needed.",
        "Zeichensatz": "Encoding",
        "Zuordnung „{n}“ gespeichert: {p}": "Mapping “{n}” saved: {p}",
        "bereit": "ready",
        "braucht Prüfung": "needs review",
        "braucht Prüfung: {g}": "needs review: {g}",
        "bereit, mit Hinweisen: {g}": "ready, with notes: {g}",
        "{h} davon mit Hinweisen – Einzelheiten in der Spalte „Ergebnis“ und im Protokoll.": "{h} of them with notes – details in the “Result” column and in the log.",
        "z. B. Warenwirtschaft": "e.g. inventory system",
        "{datei}: nicht lesbar – {grund}": "{datei}: not readable – {grund}",
        "{datei}: {format}": "{datei}: {format}",
        "{datei}: {n} Zeilen, {s} Spalten": "{datei}: {n} rows, {s} columns",
        "{ok} von {n} Rechnungen bereit. Was „braucht Prüfung“ zeigt, landet im Lauf in „Zu prüfen“ – du kannst es dort freigeben oder hier die Zuordnung ändern.": "{ok} of {n} invoices ready. Anything marked “needs review” ends up in “To review” when processed – you can "
        "approve it there or change the mapping here.",
        "Über jeder Spalte steht, wofür Fakturafalter sie nimmt. Stimmt etwas nicht, wähle es im Feld darüber um.": "Above each column you see what Fakturafalter uses it for. If something is wrong, change it in the field "
        "above.",
        "Überwachung an": "Monitoring on",
        "Überwachung aus": "Monitoring off",
    }
)
EN.update({"Eingang & Vorlagen": "Input & templates", "+ Neuer Absender": "+ New sender"})
# ab 0.9.6: Protokollordner, XRechnung-Ablage, Updateprüfung
EN.update(
    {
        "Alle Rechnungsdaten werden ausschließlich lokal verarbeitet: keine Telemetrie, keine Daten verlassen diesen Rechner. Einziger Netzzugriff ist die optionale Updateprüfung (unten). Freie Software (Apache-2.0), ohne Gewähr, kein Support.": "All invoice data is processed locally only: no telemetry, no data leaves this computer. The only network access is the optional update check (below). Free software (Apache-2.0), no warranty, no support.",
        "Protokollordner": "Record folder",
        "protokoll.tsv (alle Vorgänge, Grundlage der Doppelprüfung) liegt getrennt vom Ausgang, damit Archiv oder andere Programme den Ausgang leeren dürfen. Leer = Ordner „Protokoll“ im Arbeitsordner.": "protokoll.tsv (all operations, basis of the duplicate check) is kept separate from the output folder, so an archive or other programs may empty the output folder. Empty = folder “Protokoll” in the working folder.",
        "XRechnung zusätzlich erzeugen": "Also create XRechnung",
        "Ablage der XRechnung-Datei": "Where to save the XRechnung file",
        "XRechnung-Liste": "XRechnung list",
        "Eintrag hinzufügen": "Add entry",
        "Entfernen": "Remove",
        "Leitweg-ID (optional)": "Routing ID (optional)",
        "Hinweis zu den Einstellungen": "Settings notice",
        "Dieses Profil passt nicht mehr zu Fakturafalter 1.0": "This profile no longer works with Fakturafalter 1.0",
        "Feld suchen …": "Search field …",
        "Feld suchen": "Search field",
        "Abstand zwischen zwei Positionen, nicht nur eine leere Zeile am Dateiende.": "Space between two line items, not just an empty line at the end of the file.",
        "Altes Profilformat – wird nicht gelesen. Bitte im Assistenten neu einrichten.": "Old profile format – not read. Please set it up again in the wizard.",
        "Assistent öffnen": "Open wizard",
        "Beispiel: eine Zeile „Lieferung KW 48“ unter der Position.": "Example: a line “Delivery week 48” below the line item.",
        "Dieser Abschnitt kommt in der Datei mehrmals vor. Typisch der Positionsblock, jedes Mal nach #Pos. Bei Kunde oder Beleg aus.": "This section occurs several times in the file. Typically the line item block, each time after #Pos. Off for customer or document.",
        "Erklärt, warum dieses Profil nicht mehr gelesen wird": "Explains why this profile is no longer read",
        "Feld für Spalte „{s}“": "Field for column “{s}”",
        "In der Datei 40,00 → auf der Sichtseite 40,00, nicht 40. Die XML bleibt unverändert.": "40.00 in the file → 40.00 on the visible page, not 40. The XML stays unchanged.",
        "Pauschale ohne Menge: entweder Menge 1 annehmen oder die Rechnung zur Prüfung legen.": "Flat fee without quantity: either assume quantity 1 or put the invoice up for review.",
        "Spalte Einheit leer, Menge 2, „Beratung“ → Stück. Hinweis im Protokoll, kein Prüffall.": "Unit column empty, quantity 2, “Consulting” → piece. Note in the log, no review case.",
        "Spalte anklicken, dann Feld wählen": "Click a column, then choose a field",
        "Warum?": "Why?",
        "abgelehnt – altes Profilformat, bitte neu einrichten": "rejected – old profile format, please set up again",
        "Absender muss gepflegt sein; der Kundenname steht in der CSV.": "The sender must be maintained; the customer name is in the CSV.",
        "Kundenname": "Customer name",
        "Kundenname (Zeile 1)": "Customer name (line 1)",
        "Kundenname (Zeile 2)": "Customer name (line 2)",
        "Kundenname (Zeile 3)": "Customer name (line 3)",
        "E-Rechnungsadresse des Kunden": "Customer e-invoicing address",
        "Gesamtpreis der Position (netto)": "Line total (net)",
        "USt-Betrag je Zeile": "VAT amount per line",
        "Leistungs- oder Lieferdatum": "Service or delivery date",
        "Listenpreis der Position (brutto vor Nachlass)": "List price of the line (gross before discount)",
        "Preiseinheit / Preisbasis": "Price unit / price base",
        "Rechnungsbetrag brutto": "Invoice total gross",
        "Rechnungsbetrag netto": "Invoice total net",
        "Zahlbetrag": "Amount due",
        "Steuerbetrag": "VAT amount",
        "optional – fehlt er, rechnet Fakturafalter die Umsatzsteuer selbst": "optional – if missing, Fakturafalter calculates the VAT itself",
        "Ohne Steuerbetrag rechnet Fakturafalter die Umsatzsteuer je Steuersatz selbst (EN 16931) und vermerkt das im Protokoll. Das geht nur, wenn die Datei vollständig gelesen wurde. Wer streng prüfen will, ordnet „Summe USt“ zu.": (
            "Without a VAT amount, Fakturafalter calculates the VAT per tax rate itself (EN 16931) and notes this in the "
            "log. This only works if the file was read completely. To check strictly, assign “Summe USt” (VAT total)."
        ),
        "Steuerbetrag: „Summe USt der Rechnung“, „USt-Betrag je Zeile“, „USt-Betrag je Steuersatz“, „Rechnungsbetrag brutto“ oder „Zahlbetrag“ (eins davon genügt)": "VAT amount: “Invoice VAT total”, “VAT amount per line”, “VAT amount per rate”, “Invoice total gross” or “Amount due” (one of them is enough)",
        "Steuersatz im Steuerblock": "VAT rate in the VAT block",
        "Nettobetrag je Steuersatz": "Net amount per VAT rate",
        "USt-Betrag je Steuersatz": "VAT amount per rate",
        "Steuer je Satz": "VAT per rate",
        "Steuer je Steuersatz (eine Zeile je Satz)": "VAT per rate (one row per rate)",
        "Die Spalte „{spalte}“ klingt nach einem Preis mit Umsatzsteuer. Fakturafalter erwartet hier Nettobeträge "
        "und rechnet nicht um. Bitte nur zuordnen, wenn die Werte ohne Umsatzsteuer sind.": (
            "The column “{spalte}” sounds like a price including VAT. Fakturafalter expects net amounts here and does "
            "not convert. Only map it if the values are without VAT."
        ),
        "MM/TT/JJJJ (USA)": "MM/DD/YYYY (USA)",
        "Übernommen aus der Zeile darüber.": "Taken from the row above.",
        "Zeilen ohne Rechnungsnummer gehören zur Rechnung darüber (grau markiert). Beträge werden nie übernommen.": (
            "Rows without an invoice number belong to the invoice above (marked grey). Amounts are never copied."
        ),
        "Zeilen darüber (z. B. ein Titel) werden übersprungen.": "Rows above (e.g. a title) are skipped.",
        "UTF-16 (Unicode-Text)": "UTF-16 (Unicode text)",
        "UTF-16 ohne BOM": "UTF-16 without BOM",
        "DOS (cp850)": "DOS (cp850)",
        "Zeichensatz erkannt: {name}. Stimmen die Umlaute in der Vorschau nicht, oben einen anderen wählen.": (
            "Character set detected: {name}. If umlauts look wrong in the preview, choose another one above."
        ),
        "Zeichensatz vermutet: Windows-1252. Die Datei enthält Zeichen, die auch aus einer alten DOS-Datei stammen könnten. Stimmen Namen oder Umlaute in der Vorschau nicht, oben „DOS (cp850)“ wählen.": (
            "Character set assumed: Windows-1252. The file contains characters that could also come from an old DOS file. "
            "If names or umlauts look wrong in the preview, choose “DOS (cp850)” above."
        ),
        "Vorschlag geraten – bitte prüfen.": "Suggestion is a guess – please check.",
        "Gelb markiert = Vorschlag geraten, bitte prüfen: {spalten}": "Marked yellow = suggestion is a guess, please check: {spalten}",
        "Datum aus der Datei: „{roh}“ = {tag}. {monat} {jahr}": "Date from the file: “{roh}” = {monat} {tag}, {jahr}",
        "Achtung: Bei „/“ kann auch der Monat vorne stehen (USA). Stimmt der Monat nicht, "
        "Datumsformat „MM/TT/JJJJ (USA)“ wählen.": (
            "Note: with “/” the month may come first (USA). If the month is wrong, choose the date format "
            "“MM/DD/YYYY (USA)”."
        ),
        "Januar": "January", "Februar": "February", "März": "March", "April": "April", "Mai": "May",
        "Juni": "June", "Juli": "July", "August": "August", "September": "September", "Oktober": "October",
        "November": "November", "Dezember": "December",
        # Gruppen im Feldauswahl-Menü (csv_einrichtung.GRUPPE_TITEL), ab rc3 übersetzt
        "Kunde / Käufer": "Customer / buyer",
        "Summen und Steuer": "Totals and VAT",
        "Nachlässe und Zuschläge der Rechnung": "Invoice allowances and charges",
        "Zahlung und Skonto": "Payment and cash discount",
        "Weitere Referenzen": "Further references",
        "Skontofrist (Tage)": "Cash discount period (days)",
        "Skontofrist 2 (Tage)": "Cash discount period 2 (days)",
        "Summe USt der Rechnung": "Invoice VAT total",
        "Währung": "Currency",
        "Zahlungsziel (netto, ohne Skonto)": "Payment term (net, without cash discount)",

        "Bezeichnung der Position": "Line item description",
        "Einzelpreis (netto)": "Unit price (net)",
        "Steuersatz oder Steuerschlüssel": "Tax rate or tax code",
        "Kommt mehrmals vor: an": "Occurs more than once: on",
        "Kommt mehrmals vor: aus": "Occurs more than once: off",
        "Es gibt Zeilen nur mit Text, ohne Menge und Preis": "There are text-only lines, without quantity and price",
        "Es gibt absichtliche Leerzeilen auf der Rechnung": "There are intentional blank lines on the invoice",
        "Vorsätze wie „Beschreibung:“ und „Art.-Nr.“ auf der Rechnung weglassen": "Leave out prefixes such as “Description:” and “Item no.” on the invoice",
        "Unter der Position steht nur der Text, z. B. „Farbe schwarz“ statt „Beschreibung: Farbe schwarz“. Gilt für angehängte Textzeilen und für Spalten wie Beschreibung, Art.-Nr. oder Kostenstelle. Die E-Rechnung (XML) bleibt gleich.": "Below the line item only the text is shown, e.g. “Farbe schwarz” instead of “Description: Farbe schwarz”. Applies to attached text lines and to columns such as description, item no. or cost centre. The e-invoice (XML) stays the same.",
        "Markierung in der Datei für eine leere Zeile, z. B. #LEER": "Marker in the file for a blank line, e.g. #LEER",
        "Nachkommastellen der Menge so lassen wie in der Datei (z. B. 40,00)": "Keep the quantity decimal places as in the file (e.g. 40,00)",
        "Wenn die Einheit fehlt, Stück eintragen": "If the unit is missing, enter piece",
        "Hat eine Position Menge und Preis, aber keine Einheit, trägt Fakturafalter Stück ein. Im Protokoll steht ein Hinweis, die Rechnung kommt deshalb nicht zur Prüfung. Beispiel: Spalte Einheit leer bei „Beratung 2,00“.": "If a line has quantity and price but no unit, Fakturafalter enters piece. A note appears in the log; the invoice is not sent for review because of this. Example: Unit column empty for “Beratung 2,00”.",
        "Ist der Schalter an, bekommt jede Rechnung, deren Kundenname oder Kundennummer in der Liste steht, zusätzlich zum ZUGFeRD-PDF eine XRechnung (CII). Die Leitweg-ID (BT-10) ist optional und wird gesetzt, wenn die Datei keine mitbringt. Lokal prüft Fakturafalter mit KoSIT.": "If the switch is on, every invoice whose customer name or customer number is in the list also gets an XRechnung (CII) besides the ZUGFeRD PDF. The routing ID (BT-10) is optional and is set if the file does not provide one. Fakturafalter checks locally with KoSIT.",
        "Beispielwert: {w}": "Example value: {w}",

        "Eine CSV-Vorlage im Standardformat speichern (UTF-8 mit BOM, Semikolon). Absender muss gepflegt sein; der Kundenname steht in der CSV.": "Save a CSV template in the standard format (UTF-8 with BOM, semicolon). The sender must be maintained; the customer name is in the CSV.",
        "Neben der PDF im Ausgang": "Next to the PDF in the output folder",
        "Im Unterordner „{n}“ des Ausgangs": "In the subfolder “{n}” of the output folder",
        "Keine XRechnung-Datei": "No XRechnung file",
        "Updates": "Updates",
        "Fragt nur die aktuelle Versionsnummer bei GitHub ab und sendet keine Daten. Gibt es eine neuere Version, erscheint ein Hinweis mit Link – heruntergeladen wird nichts.": "Only asks GitHub for the current version number and sends no data. If there is a newer version, a notice with a link appears – nothing is downloaded.",
        "Beim Start nach Updates suchen": "Check for updates at startup",
        "Pre-Releases einbeziehen": "Include pre-releases",
        "Jetzt prüfen": "Check now",
        "Prüfe …": "Checking …",
        "Neue Version verfügbar: Fakturafalter {v}": "New version available: Fakturafalter {v}",
        "Release-Seite öffnen": "Open release page",
        "Download auf der Release-Seite (kein automatischer Download).": "Download from the release page (no automatic download).",
        "Fakturafalter {v} ist aktuell.": "Fakturafalter {v} is up to date.",
        "Keine Verbindung – später erneut versuchen.": "No connection – try again later.",
        "Hinweis zum Protokoll": "Note about the record",
        "Kein Protokoll in {ordner} gefunden, obwohl schon Rechnungen erzeugt wurden. Ein neues Protokoll wird angelegt; die Doppelprüfung kennt Rechnungsnummern erst ab jetzt.": "No record found in {ordner}, although invoices were created before. A new record is started; the duplicate check only knows invoice numbers from now on.",
        "Protokollordner {ordner} ist nicht beschreibbar – Protokollzeilen gehen ersatzweise in die Logdatei.": "Record folder {ordner} is not writable – record lines go to the log file instead.",
        "Protokoll {datei} ist gerade gesperrt – Zeilen stehen vorerst in {ersatz} und werden nachgetragen.": "Record {datei} is locked right now – lines are kept in {ersatz} for now and will be added later.",
    }
)
DYNAMISCH += ("Eingang & Vorlagen", "Ausgabe", "+ Neuer Absender")
_ASSISTENT = {
    "Semikolon ;": "Semicolon ;",
    "Komma ,": "Comma ,",
    "Tabulator": "Tab",
    "Senkrechter Strich |": "Vertical bar |",
    "UTF-8": "UTF-8",
    "UTF-8 mit BOM": "UTF-8 with BOM",
    "Windows-1252 (ANSI)": "Windows-1252 (ANSI)",
    "ISO-8859-15": "ISO-8859-15",
    "Komma (1.234,56)": "Comma (1.234,56)",
    "Punkt (1,234.56)": "Point (1,234.56)",
    "TT.MM.JJJJ": "DD.MM.YYYY",
    "JJJJ-MM-TT": "YYYY-MM-DD",
    "TT.MM.JJ": "DD.MM.YY",
    "TT/MM/JJJJ": "DD/MM/YYYY",
    "JJJJMMTT": "YYYYMMDD",
    "Vorschau": "Preview",
    "Probe": "Test",
    "– nicht verwenden –": "– do not use –",
    "Kunde – Name": "Customer – name",
    "Kunde – Name (Zeile 1)": "Customer – name (line 1)",
    "Kunde – Name (Zeile 2)": "Customer – name (line 2)",
    "Kunde – Name (Zeile 3)": "Customer – name (line 3)",
    "Kunde – Straße": "Customer – street",
    "Kunde – Hausnummer": "Customer – house number",
    "Schrift": "Font",
    "Schrift für die ganze Rechnung.": "Font for the whole invoice.",
    "Schrift dieses Textfelds": "Font of this text field",
    "Nur für dieses Textfeld.": "Only for this text field.",
    "Schrift hinzufügen…": "Add font…",
    "Schrift fehlt auf diesem Rechner: {namen}. Die Rechnung nutzt bis dahin Liberation Sans.": (
        "Font missing on this computer: {namen}. Until then the invoice uses Liberation Sans."
    ),
    "Wie das Layout": "Same as layout",
    "{name} (Standard)": "{name} (default)",
    "{name} (fehlt)": "{name} (missing)",
    "Eigene Schrift hinzufügen …": "Add your own font …",
    "Schrift wählen (Normal, optional dazu Fett)": "Choose font (regular, optionally bold)",
    "Schriften (*.ttf *.otf)": "Fonts (*.ttf *.otf)",
    "Zu viele Dateien": "Too many files",
    "Bitte eine Datei für Normal und höchstens eine für Fett.": "Please one file for regular and at most one for bold.",
    "Schrift nicht übernommen": "Font not added",
    "Schrift „{name}“ übernommen": "Font “{name}” added",
    "Eigene Schriften": "Your own fonts",
    "Im Layouteditor über die Schriftauswahl hinzugefügt. Sie liegen im Konfigurationsordner unter „schriften“.": (
        "Added in the layout editor via the font list. They are stored in the configuration folder under “schriften”."
    ),
    "Noch keine eigene Schrift.": "No font of your own yet.",
    "wird benutzt von: {namen}": "used by: {namen}",
    "wird nicht benutzt": "not used",
    "Erst im Layout eine andere Schrift wählen.": "First choose another font in the layout.",
    "Schrift löschen.": "Delete font.",
    "Schrift entfernt": "Font removed",
    # Meldungen aus schriften.py (Vorlagen, siehe schriften.MELDUNGEN)
    "Bitte eine einzelne TTF- oder OTF-Datei verwenden (keine Schriftsammlung, keine Web-Schrift).": (
        "Please use a single TTF or OTF file (no font collection, no web font)."
    ),
    "Die Schrift „{familie}“ darf laut Hersteller nicht in PDF-Dateien eingebettet werden. Eine E-Rechnung "
    "(PDF/A-3) muss alle Schriften enthalten. Bitte eine andere Schrift wählen.": (
        "According to its maker, the font “{familie}” must not be embedded in PDF files. An e-invoice (PDF/A-3) "
        "must contain all fonts. Please choose another font."
    ),
    "„{datei}“ ist keine lesbare Schrift ({art}).": "“{datei}” is not a readable font ({art}).",
    "Die Schrift lässt sich nicht für PDF verwenden ({grund}).": "The font cannot be used for PDF ({grund}).",
    "Variable Schrift: Normal wurde daraus erzeugt (Gewicht {gewicht}).": (
        "Variable font: regular was created from it (weight {gewicht})."
    ),
    "Variable Schrift: Fett wurde daraus erzeugt (Gewicht {gewicht}).": (
        "Variable font: bold was created from it (weight {gewicht})."
    ),
    "Die Schrift wurde umgewandelt (OTF → TTF, ohne Hinting).": "The font was converted (OTF → TTF, without hinting).",
    "In der Schrift „{familie}“ fehlen Zeichen, die eine Rechnung braucht: {zeichen}": (
        "The font “{familie}” lacks characters an invoice needs: {zeichen}"
    ),
    "Ohne Fett-Datei wird auch für Fettes die normale Schrift verwendet.": (
        "Without a bold file, the regular font is also used for bold text."
    ),
    "PDF/A-Probe nicht gelaufen (Prüfwerkzeuge fehlen).": "PDF/A test not run (validation tools missing).",
    "Mit dieser Schrift entsteht keine gültige PDF/A-3-Datei: {gruende}": (
        "This font does not give a valid PDF/A-3 file: {gruende}"
    ),
    "Die eigene Schrift „{familie}“ wurde ersetzt.": "Your font “{familie}” was replaced.",
    "Kunde – Adresszusatz": "Customer – address line 2",
    "Kunde – PLZ": "Customer – postcode",
    "Kunde – Ort": "Customer – city",
    "Kunde – Land": "Customer – country",
    "Kunde – USt-IdNr.": "Customer – VAT ID",
    "Kunde – E-Rechnungsadresse": "Customer – e-invoice address",
    "Leitweg-ID / Käuferreferenz": "Leitweg-ID / buyer reference",
    "Bestellnummer": "Order number",
    "Summe brutto (Kontrolle)": "Gross total (check)",
    "Summe netto (Kontrolle)": "Net total (check)",
    "Summe USt (Kontrolle)": "VAT total (check)",
    "Skonto %": "Cash discount %",
    "Skonto": "Cash discount",
    "Zahlungsziel mit Skonto": "Payment term with cash discount",
    "Skonto-Basisbetrag": "Cash discount base amount",
    "Skonto 2": "Cash discount 2",
    "Zahlungsziel mit Skonto 2": "Payment term with cash discount 2",
    "Skonto-Basisbetrag 2": "Cash discount base amount 2",
    "Zahlungsziel ohne Abzug": "Payment term without deduction",
    "Standard-Skonto (freiwillig)": "Default cash discount (optional)",
    "Skonto % (freiwillig)": "Cash discount % (optional)",
    "Zahlungsziel mit Skonto in Tagen (freiwillig)": "Payment term with cash discount in days (optional)",
    "Skonto-Basisbetrag (freiwillig)": "Cash discount base amount (optional)",
    "Skonto 2 % (freiwillig)": "Cash discount 2 % (optional)",
    "Zahlungsziel mit Skonto 2 in Tagen (freiwillig)": "Payment term with cash discount 2 in days (optional)",
    "Skonto-Basisbetrag 2 (freiwillig)": "Cash discount base amount 2 (optional)",
    "Gilt, wenn die Rechnung kein eigenes Skonto mitbringt. Satz und Tage einer Stufe gehören zusammen. In der E-Rechnung stehen sie maschinenlesbar (#SKONTO#), auf der PDF nur als Klartext. Der Basisbetrag nur, wenn nicht der volle Zahlbetrag gilt.": "Used when the invoice has no cash discount of its own. Rate and days of a stage belong together. They appear machine-readable in the e-invoice (#SKONTO#) and as plain text on the PDF. The base amount only if it is not the full amount payable.",
    "Einzelpreis netto": "Unit price net",
    "Preiseinheit (pro 100 …)": "Price unit (per 100 …)",
    "Positionsbetrag netto (Kontrolle)": "Line amount net (check)",
    "Steuer (Satz oder Schlüssel)": "Tax (rate or key)",
    "19 %": "19 %",
    "7 %": "7 %",
    "0 % – Steuerschuldnerschaft des Leistungsempfängers": "0 % – reverse charge",
    "0 % – steuerfrei": "0 % – tax exempt",
    "prüfen": "review",
    # 0.6.0: weitere Felder nach EN 16931
    "Belegart (Rechnung/Gutschrift/Korrektur)": "Document type (invoice/credit note/correction)",
    "Bezug: ursprüngliche Rechnungsnummer": "Reference: original invoice number",
    "Bezug: Datum der ursprünglichen Rechnung": "Reference: date of original invoice",
    "Leistungszeitraum von": "Billing period from",
    "Leistungszeitraum bis": "Billing period to",
    "Zeilenart (Position/Rabatt/Zuschlag)": "Line type (item/discount/charge)",
    "Rabatt % (Position)": "Discount % (line)",
    "Rabatt Betrag (Position)": "Discount amount (line)",
    "Rabattgrund (Position)": "Discount reason (line)",
    "Zuschlag Betrag (Position)": "Charge amount (line)",
    "Bruttopreis vor Preisnachlass": "Gross price before price discount",
    "Preisnachlass je Einheit": "Price discount per unit",
    "Rabatt % (ganze Rechnung)": "Discount % (whole invoice)",
    "Rabatt Betrag (ganze Rechnung)": "Discount amount (whole invoice)",
    "Rabattgrund (ganze Rechnung)": "Discount reason (whole invoice)",
    "Zuschlag Betrag (z. B. Fracht)": "Charge amount (e.g. freight)",
    "Zuschlag % (ganze Rechnung)": "Surcharge % (whole invoice)",
    "Zuschlaggrund": "Charge reason",
    "Bereits gezahlt (Anzahlung)": "Already paid (prepayment)",
    "Zahlungsart (Überweisung/Lastschrift)": "Payment method (transfer/direct debit)",
    "Mandatsreferenz (Lastschrift)": "Mandate reference (direct debit)",
    "IBAN des Kunden (Lastschrift)": "Customer IBAN (direct debit)",
    "Gläubiger-ID (Lastschrift)": "Creditor ID (direct debit)",
    "Verwendungszweck": "Payment reference",
    "Bemerkung zur Rechnung": "Invoice note",
    "Auftragsnummer": "Sales order number",
    "Projektnummer": "Project number",
    "Vertragsnummer": "Contract number",
    "Lieferscheinnummer": "Delivery note number",
    "Wareneingangsnummer": "Receiving advice number",
    "Vergabe-/Losnummer": "Tender/lot number",
    "Objektkennung": "Object identifier",
    "Buchungsreferenz des Kunden (Kostenstelle)": "Buyer accounting reference (cost centre)",
    "Lieferanschrift – Name": "Delivery address – name",
    "Lieferanschrift – Straße": "Delivery address – street",
    "Lieferanschrift – Hausnummer": "Delivery address – house number",
    "Lieferanschrift – PLZ": "Delivery address – postcode",
    "Lieferanschrift – Ort": "Delivery address – city",
    "Lieferanschrift – Land": "Delivery address – country",
    "Zahlungsempfänger (falls abweichend)": "Payee (if different)",
    "Link auf Unterlage": "Link to document",
    "Positionstext / Notiz": "Line text / note",
    "Artikelbeschreibung (lang)": "Item description (long)",
    "Artikelnummer des Kunden": "Buyer's item number",
    "GTIN / EAN": "GTIN / EAN",
    "Warengruppe / Klassifizierung": "Product group / classification",
    "Ursprungsland": "Country of origin",
    "Artikelmerkmal – Name": "Item attribute – name",
    "Artikelmerkmal – Wert": "Item attribute – value",
    "Bestellposition": "Order line",
    "Buchungsreferenz (Position)": "Accounting reference (line)",
    "Leistung von (Position)": "Service from (line)",
    "Leistung bis (Position)": "Service to (line)",
    "Zeichnungsnummer": "Drawing number",
    "Index (Zeichnung)": "Revision (drawing)",
    "Objektkennung (Position)": "Object identifier (line)",
    "Zuschlag % (Position)": "Charge % (line)",
    "Zuschlaggrund (Position)": "Charge reason (line)",
    # ab 0.9.7: Steuer-Sonderfälle und Fremdwährung
    "Kunde – Handelsregister / Registernummer": "Customer – trade register / registration no.",
    "Steuerhinweis (z. B. Reverse Charge)": "Tax note (e.g. reverse charge)",
    "Währung (z. B. EUR, USD)": "Currency (e.g. EUR, USD)",
    "Umrechnungskurs (1 EUR = … Fremdwährung)": "Exchange rate (1 EUR = … foreign currency)",
    "Kursdatum": "Exchange rate date",
    "Umsatzsteuer in EUR": "VAT in EUR",
    "0 % – innergemeinschaftliche Lieferung": "0 % – intra-community supply",
    "0 % – Ausfuhrlieferung (Drittland)": "0 % – export (non-EU)",
    "0 % – nicht im Inland steuerbar": "0 % – not taxable in Germany",
    "0 % – Kleinunternehmer (§ 19 UStG)": "0 % – small business (§ 19 UStG)",
    "Gläubiger-ID (freiwillig, nur für Lastschrift)": "Creditor ID (optional, direct debit only)",
}
EN.update({k: v for k, v in _ASSISTENT.items() if k not in EN})
DYNAMISCH += tuple(_ASSISTENT)

# Layouteditor (0.7.0)
_LAYOUT = {
    "A4-Seite": "A4 page",
    "Ausrichtung": "Alignment",
    "Baustein links oder auf der Seite anklicken.": "Click a block on the left or on the page.",
    "Bausteine": "Blocks",
    "Bereit. Raster {r} mm · {seite} · Profil „{p}“. Details stehen im Log.": "Ready. Grid {r} mm · {seite} · profile “{p}”. Details are in the log.",
    "Bild wählen": "Choose image",
    "Bild wählen…": "Choose image…",
    "Bilder (*.png *.jpg *.jpeg)": "Images (*.png *.jpg *.jpeg)",
    "Bildfeld": "Image field",
    "Bildfeld hinzufügen…": "Add image field…",
    "Bitte korrigieren: {fehler}": "Please correct: {fehler}",
    "Bitte kurz warten.": "Please wait a moment.",
    "Briefpapier abgelehnt": "Letterhead rejected",
    "Briefpapier als Bild übernommen": "Letterhead added as an image",
    "Briefpapier entfernen": "Remove letterhead",
    "Briefpapier ist PDF/A-tauglich": "Letterhead is PDF/A-ready",
    "Briefpapier ist nicht A4": "Letterhead is not A4",
    "Briefpapier laden…": "Load letterhead…",
    "Briefpapier wird geprüft (veraPDF)…": "Checking letterhead (veraPDF)…",
    "Briefpapier wird noch geprüft": "Letterhead is still being checked",
    "Briefpapier wählen": "Choose letterhead",
    "Briefpapier übernommen": "Letterhead added",
    "Das PDF war nicht PDF/A-tauglich ({grund}). Details stehen im Log.": "The PDF was not PDF/A-ready ({grund}). Details are in the log.",
    "Ebene nach hinten": "Send backward",
    "Ebene nach vorn": "Bring forward",
    "Ebene {n} von {m} (darüber liegen die Pflichtangaben)": "Layer {n} of {m} (mandatory details lie above)",
    "Ebene: oben (fest)": "Layer: top (fixed)",
    "Eigenes Feld, nur Gestaltung – geht nicht in die XML.": "Custom field, design only – not part of the XML.",
    "Eigenes Layout anlegen": "Create own layout",
    "Eigenes Layout.": "Own layout.",
    "Eigenschaften": "Properties",
    "Es wird auf A4 eingepasst.": "It will be fitted to A4.",
    "Feld gelöscht": "Field deleted",
    "Feld löschen": "Delete field",
    "Folgeseite": "Following page",
    "Freiwillig, lässt sich ausblenden.": "Optional, can be hidden.",
    "Freiwillig. Ausgeblendet stehen vereinbarte Skonti trotzdem im Summenblock (§ 14 Abs. 4 Nr. 7 UStG).": "Optional. When hidden, agreed cash discounts still appear in the totals block (§ 14 (4) no. 7 UStG).",
    "Geprüft ohne veraPDF (Prüfwerkzeuge fehlen). Jede Rechnung wird nach dem Erstellen geprüft.": "Checked without veraPDF (validation tools missing). Every invoice is validated after creation.",
    "Gespeichertes Layout nicht lesbar": "Saved layout not readable",
    "Gilt, wenn der Sichtteil neu erzeugt wird (Ausgabe → Sichtbild).": "Applies when the visible part is generated (Output → Visible part).",
    "Hinweis: {t}": "Note: {t}",
    "Layout gestalten…": "Design layout…",
    "Layout so nicht speicherbar": "Layout cannot be saved like this",
    "Layout übernommen": "Layout applied",
    "Layouteditor": "Layout editor",
    "Mit „Speichern“ unten sichern.": "Use “Save” below to keep it.",
    "Mit „Speichern“ übernehmen.": "Apply with “Save”.",
    "Nicht PDF/A-tauglich und nicht umwandelbar. Details stehen im Log.": "Not PDF/A-ready and cannot be converted. Details are in the log.",
    "Nichts gewählt": "Nothing selected",
    "PDF nicht lesbar oder verschlüsselt. Details stehen im Log.": "PDF not readable or encrypted. Details are in the log.",
    "Pflichtangabe nach § 14 Abs. 4 UStG": "Mandatory under § 14 (4) UStG",
    "Pflichtangabe nach § 14 Abs. 4 UStG. Der Baustein bleibt sichtbar und liegt immer über allen anderen.": "Mandatory under § 14 (4) UStG. The block stays visible and always lies above all others.",
    "Pflichtangaben liegen immer oben.": "Mandatory details always lie on top.",
    "Raster an": "Grid on",
    "Raster aus": "Grid off",
    "Schloss = Pflichtangabe nach § 14 Abs. 4 UStG, lässt sich nicht ausblenden. Häkchen = sichtbar.": "Lock = mandatory under § 14 (4) UStG, cannot be hidden. Tick = visible.",
    "Schon ganz hinten": "Already at the back",
    "Schon ganz vorn": "Already at the front",
    "Seite 1": "Page 1",
    "Sichtbar": "Visible",
    "Sichtbar (nicht änderbar)": "Visible (cannot be changed)",
    "Standard geladen. Details stehen im Log.": "Default loaded. Details are in the log.",
    "Standardlayout (fest, wie bisher). Zum Gestalten „Eigenes Layout anlegen“.": "Default layout (fixed, as before). To design, use “Create own layout”.",
    "Standardlayout eingestellt": "Default layout set",
    "Standardlayout.": "Default layout.",
    "Text": "Text",
    "Textfeld": "Text field",
    "Textfeld hinzufügen": "Add text field",
    "Vorlage / Profil: {name}": "Template / profile: {name}",
    "Vorschau mit Beispieldaten": "Preview with sample data",
    "Vorschau nicht möglich": "Preview not possible",
    "Zurücksetzen auf Standard": "Reset to default",
    "keins": "none",
    "{seite} · A4 (210 × 297 mm) · Briefpapier: {bp}": "{seite} · A4 (210 × 297 mm) · letterhead: {bp}",
    # dynamisch (Eigenschaften, Bausteinnamen, Regeln aus layout.pruefen)
    "X (mm)": "X (mm)",
    "Y (mm)": "Y (mm)",
    "Breite (mm)": "Width (mm)",
    "Höhe (mm)": "Height (mm)",
    "Schriftgröße (pt)": "Font size (pt)",
    "Links": "Left",
    "Mitte": "Centre",
    "Rechts": "Right",
    "Logo": "Logo",
    "Empfängeranschrift": "Recipient address",
    "Rechnungskopf": "Invoice header",
    "Summenblock": "Totals block",
    "Zahlung / Bank": "Payment / bank",
    "Hinweise": "Notes",
    "Fußzeile": "Footer",
    "{seite}: {name} ist kleiner als {mm} mm": "{seite}: {name} is smaller than {mm} mm",
    "{seite}: {name} ragt über den Seitenrand": "{seite}: {name} extends beyond the page edge",
    "{seite}: {name}: Schriftgröße {pt} pt (erlaubt 4–40)": "{seite}: {name}: font size {pt} pt (allowed 4–40)",
    "{seite}: Positionstabelle muss mindestens 120 × 30 mm groß sein": "{seite}: the line items table must be at least 120 × 30 mm",
    "{seite}: {a} und {b} überlappen (Pflichtangaben dürfen sich nicht verdecken)": "{seite}: {a} and {b} overlap (mandatory details must not cover each other)",
}
EN.update({k: v for k, v in _LAYOUT.items() if k not in EN})
DYNAMISCH += tuple(_LAYOUT)

_FORTSCHRITT = {
    "Bereit": "Ready",
    "Verarbeitung läuft": "Processing",
    "Lesen": "Read",
    "Erkennen": "Recognise",
    "Einlesen": "Import",
    "Einlesen (CSV)": "Import (CSV)",
    "Einlesen (XML)": "Import (XML)",
    "XML": "XML",
    "XML erzeugen": "Create XML",
    "XML übernehmen": "Take over XML",
    "PDF/A": "PDF/A",
    "Sichtseite": "Visible page",
    "Sichtseite (PDF/A)": "Visible page (PDF/A)",
    "Prüfen ({werkzeug})": "Validating ({werkzeug})",
    "Ablegen": "File away",
    "Datei {nr} von {n}": "File {nr} of {n}",
    "Rechnung {nr} von {n}": "Invoice {nr} of {n}",
    "{n} Rechnungen": "{n} invoices",
    "{datei}: Fehler – liegt im Ordner Fehler. Verarbeitung läuft weiter.": "{datei}: error – moved to the error folder. Processing continues.",
    "{n} verarbeitet, {m} prüfen": "{n} processed, {m} to review",
    "Eine Rechnung wartet auf deine Prüfung.": "One invoice is waiting for your review.",
    "{m} Rechnungen warten auf deine Prüfung.": "{m} invoices are waiting for your review.",
    "{datei} wartet auf die passende {art}": "{datei} is waiting for the matching {art}",
    "{datei} wartet auf das passende PDF": "{datei} is waiting for the matching PDF",
    "{n} Dateien warten auf die passende CSV/XML bzw. das PDF": "{n} files are waiting for the matching CSV/XML or PDF",
    "Logs anonymisieren": "Anonymise logs",
    "Ohne Gewährleistung und ohne Support": "No warranty and no support",
    "Fakturafalter ist freie Software unter der Apache-Lizenz 2.0. Sie wird ohne Gewährleistung bereitgestellt "
    "(Abschnitt 7) und ohne Haftung für Schäden (Abschnitt 8). Es gibt keinen Support. Prüfe erzeugte Rechnungen, "
    "bevor du sie verschickst.": "Fakturafalter is free software under the Apache License 2.0. It is provided without warranty (section 7) "
    "and without liability for damages (section 8). There is no support. Check created invoices before you "
    "send them.",
    "Nicht mehr anzeigen": "Don’t show again",
    "Schließen": "Close",
    "Einstellung nicht gespeichert": "Setting not saved",
    "Namen, Anschriften, IBAN, USt-IdNr., E-Mail-Adressen und Beträge erscheinen in der Logdatei als Platzhalter "
    "(z. B. „[Name]“). Gut, bevor du ein Log weitergibst. Gilt ab jetzt, ältere Logzeilen bleiben, "
    "wie sie sind.": "Names, addresses, IBANs, VAT IDs, e-mail addresses and amounts appear as placeholders (e.g. “[Name]”) in "
    "the log file. Useful before you pass on a log. Applies from now on; older log lines "
    "stay as they are.",
    "Gutschrift (381) ohne Nummer der Ursprungsrechnung (BT-25). Eine Berichtigung muss sich eindeutig "
    "auf die Rechnung beziehen (§ 31 Abs. 5 UStDV; XRechnung BR-DE-26).": "Credit note (381) without the number of the original invoice (BT-25). A correction must clearly "
    "refer to the invoice (§ 31 (5) UStDV; XRechnung BR-DE-26).",
    "Rechnungskorrektur (384) ohne Nummer der Ursprungsrechnung (BT-25). Eine Berichtigung muss sich eindeutig "
    "auf die Rechnung beziehen (§ 31 Abs. 5 UStDV; XRechnung BR-DE-26).": "Corrected invoice (384) without the number of the original invoice (BT-25). A correction must clearly "
    "refer to the invoice (§ 31 (5) UStDV; XRechnung BR-DE-26).",
    "Gutschrift (381): Der Rechnungsbetrag ist nicht positiv. In EN 16931 sind die Beträge positiv; "
    "das Vorzeichen steckt in der Belegart (BR-27).": "Credit note (381): The invoice total is not positive. In EN 16931 the amounts are positive; "
    "the sign is carried by the invoice type (BR-27).",
    "Rechnungskorrektur (384): Der Rechnungsbetrag ist nicht positiv. In EN 16931 sind die Beträge positiv; "
    "das Vorzeichen steckt in der Belegart (BR-27).": "Corrected invoice (384): The invoice total is not positive. In EN 16931 the amounts are positive; "
    "the sign is carried by the invoice type (BR-27).",
    "Lieferanschrift (BG-15) ohne Land (BT-80). Ist eine Lieferanschrift angegeben, "
    "muss das Land stehen (EN 16931).": "Deliver-to address (BG-15) without a country (BT-80). If a deliver-to address is present, "
    "the country is required (EN 16931).",
    "Lieferanschrift (BG-15) ohne Ort (BT-77). Ist eine Lieferanschrift angegeben, "
    "müssen Ort und Postleitzahl stehen.": "Deliver-to address (BG-15) without a city (BT-77). If a deliver-to address is present, "
    "city and post code are required.",
    "Lieferanschrift (BG-15) ohne Postleitzahl (BT-78). Ist eine Lieferanschrift angegeben, "
    "müssen Ort und Postleitzahl stehen.": "Deliver-to address (BG-15) without a post code (BT-78). If a deliver-to address is present, "
    "city and post code are required.",
    "Gutschrift": "Credit note",
    "Belegart: Titel im Druck (freiwillig)": "Document type: title on the printout (optional)",
    "Bezug: Nummer der Ursprungsrechnung (bei Gutschrift)": "Reference: number of the original invoice (for credit notes)",
    "Gutschrift erkannt (Belegart 381).": "Credit note recognised (document type 381).",
    "Belegart unklar: Der Titel ist weder Rechnung noch Gutschrift (z. B. Korrektur, Storno, Abschlag). Fakturafalter leitet die Belegart nicht ab – die Rechnung geht nach „Zu prüfen“.": (
        "Document type unclear: the title is neither invoice nor credit note (e.g. correction, cancellation, "
        "advance invoice). Fakturafalter does not guess the document type – the invoice goes to “To check”."
    ),
    "Rechnung (Belegart 380).": "Invoice (document type 380).",
    "Gutschrift: Bitte die Nummer der Ursprungsrechnung angeben (Rahmen um die Bezugszeile ziehen) – "
    "ohne Bezug kann die Gutschrift nicht gespeichert werden (§ 31 Abs. 5 UStDV).": "Credit note: Please enter the number of the original invoice (draw a frame around the reference line) – "
    "without a reference the credit note cannot be saved (§ 31 (5) UStDV).",
    "Bezug gilt nur für Gutschriften – bei einer Rechnung leer lassen.": "The reference applies only to credit notes – leave it empty for an invoice.",
    "Gelesener Wert ist kein Belegtitel – nicht übernommen.": "The value read is not a document title – not applied.",
    "Gelesener Wert enthält keine Rechnungsnummer – nicht übernommen.": "The value read does not contain an invoice number – not applied.",
    "Belegart nicht an der angelernten Stelle gefunden – als Rechnung (380) übernommen. Ist es eine "
    "Gutschrift? Bitte prüfen.": "Document type not found at the learned position – applied as an invoice (380). If this is a "
    "credit note, please check.",
    "Gutschrift erkannt (Belegart 381). Gutschrift: Bitte die Nummer der Ursprungsrechnung angeben (Rahmen um die Bezugszeile ziehen) – ohne Bezug kann die Gutschrift nicht gespeichert werden (§ 31 Abs. 5 UStDV).": "Credit note recognised (document type 381). Credit note: Please enter the number of the original invoice (draw a frame around the reference line) – without a reference the credit note cannot be saved (§ 31 (5) UStDV).",
}
EN.update({k: v for k, v in _FORTSCHRITT.items() if k not in EN})
DYNAMISCH += tuple(_FORTSCHRITT)


EN.update(
    {
        "Position {i}: Einheit „Stück“, die Bezeichnung nennt aber „{einheit}“ – bitte Einheit prüfen": "Position {i}: unit “piece”, but the description mentions “{einheit}” – please check the unit",
        "Zahlungsbedingung aus dem Druck übernommen (in der Vorlage nicht angelernt): „{text}“. Bitte prüfen.": "Payment terms taken from the print (not trained in the template): “{text}”. Please check.",
        "Zahlungsbedingung nicht an der angelernten Stelle – aus dem Druck übernommen: „{text}“. Bitte prüfen.": "Payment terms not found at the trained position – taken from the print: “{text}”. Please check.",
        "BT-44: Name beginnt mit einem Vermerk („z. Hd.“, „Abteilung“ …), kein Firmenname darüber – prüfen": "BT-44: name starts with a note (“z. Hd.”, “Abteilung”, …), no company name above it – please check",
        "Anschrift: Name beginnt mit einem Vermerk („z. Hd.“, „Abteilung“ …), kein Firmenname darüber – prüfen": "Address: name starts with a note (“z. Hd.”, “Abteilung”, …), no company name above it – please check",
        "BT-44: erste Namenszeile kleiner gedruckt (Vermerk/Absender im Namen?) – prüfen": "BT-44: first name line is printed smaller (a note or seller in the name?) – please check",
    }
)
DYNAMISCH += (
    "Position {i}: Einheit „Stück“, die Bezeichnung nennt aber „{einheit}“ – bitte Einheit prüfen",
    "Zahlungsbedingung aus dem Druck übernommen (in der Vorlage nicht angelernt): „{text}“. Bitte prüfen.",
    "Zahlungsbedingung nicht an der angelernten Stelle – aus dem Druck übernommen: „{text}“. Bitte prüfen.",
    "BT-44: Name beginnt mit einem Vermerk („z. Hd.“, „Abteilung“ …), kein Firmenname darüber – prüfen",
    "Anschrift: Name beginnt mit einem Vermerk („z. Hd.“, „Abteilung“ …), kein Firmenname darüber – prüfen",
    "BT-44: erste Namenszeile kleiner gedruckt (Vermerk/Absender im Namen?) – prüfen",
)


# 0.9.2 – Eingangsformat CSV/XML mit optionalem PDF
EN.update(
    {
        "CSV": "CSV",
        "CSV: {n} CSV-Profile": "CSV: {n} CSV profiles",
        "Eingangsformat": "Input format",
        "XML (ZUGFeRD / XRechnung)": "XML (ZUGFeRD / XRechnung)",
        "Die Rechnungsdaten kommen aus einem CSV-Export der Warenwirtschaft.": "The invoice data comes from a CSV export of the inventory system.",
        "Die Rechnungsdaten kommen aus einer ZUGFeRD- oder XRechnung-XML (CII oder UBL).": "The invoice data comes from a ZUGFeRD or XRechnung XML (CII or UBL).",
        "Zusätzlich das PDF der Rechnung verwenden": "Also use the invoice PDF",
        "Dann gilt das Original-PDF als Sichtseite, und Fakturafalter wartet auf das Gegenstück mit gleichem Namen. Ohne Haken wird die Sichtseite aus den Daten neu gebaut (Layout unter Absender → „Layout gestalten…“).": "The original PDF is then used as the visible page, and Fakturafalter waits for the counterpart with the same name. Without the tick, the visible page is built from the data (layout under Sender → “Edit layout…”).",
        "Wartezeit auf das PDF (Minuten)": "Wait time for the PDF (minutes)",
        "Fertig – XML-Eingang ist eingeschaltet.": "Done – XML input is turned on.",
        "Lege ab jetzt die CSV in den Eingang. Wenn du zusätzlich das Original-PDF als Sichtseite nutzen willst, hake das unter Einstellungen → Eingang & Vorlagen an.": "From now on, put the CSV into the inbox. If you also want to use the original PDF as the visible page, tick that under Settings → Input & templates.",
        "Lege ab jetzt die XML in den Eingang. Fakturafalter erzeugt daraus eine ZUGFeRD-PDF und prüft das Ergebnis. Das Original-PDF als Sichtseite hake unter Einstellungen → Eingang & Vorlagen an.": "From now on, put the XML into the inbox. Fakturafalter creates a ZUGFeRD PDF from it and checks the result. Tick the original PDF as the visible page under Settings → Input & templates.",
    }
)

# 0.9.4 – Nur PDF nach unten, Hinweis „nicht empfohlen“
EN.update(
    {
        "nicht empfohlen": "not recommended",
        "Nur wenn kein CSV- oder XML-Export da ist. Die App liest die Angaben aus dem Rechnungsdruck; jedes Layout lernst du einmal an. Die Erkennung kann fehlgehen – prüfe die erzeugte Rechnung, bevor du sie verschickst.": (
            "Only if there is no CSV or XML export. The app reads the details "
            "from the printed invoice; you teach each layout once. Recognition "
            "can go wrong – check the created invoice before you send it."
        ),
        "Eingang ist leer – keine lesbaren CSV-, XML- oder PDF-Dateien.": (
            "Inbox is empty – no readable CSV, XML or PDF files."
        ),
    }
)


KONTROLLE_OFFEN = (
    "Selbstkontrolle offen: Die Vorlage {profil}-{kennung} hat {name} nach dem letzten Anlernen "
    "anders gelesen als bestätigt – bitte prüfen. Bestätigt ist es, sobald eine angelernte PDF dieses "
    "Absenders das Feld wieder richtig liest."
)
_KONTROLLE_OFFEN_RE = re.compile(
    r"^Selbstkontrolle offen: Die Vorlage (.+)-([0-9a-f]{8}) hat (.+) nach dem letzten Anlernen "
    r"anders gelesen als bestätigt – bitte prüfen. Bestätigt ist es, sobald eine angelernte PDF dieses "
    r"Absenders das Feld wieder richtig liest\.$"
)


EINHEIT_KLAMMER = (
    "Position {i}: Einheit „Stück“, die Bezeichnung nennt aber „{einheit}“ – bitte Einheit prüfen"
)
_EINHEIT_KLAMMER_RE = re.compile(
    r"^Position (\d+): Einheit „Stück“, die Bezeichnung nennt aber „(.+)“ – bitte Einheit prüfen$"
)
ZAHLUNG_OHNE_VORLAGE = "Zahlungsbedingung aus dem Druck übernommen (in der Vorlage nicht angelernt): „{text}“. Bitte prüfen."
_ZAHLUNG_OHNE_VORLAGE_RE = re.compile(
    r"^Zahlungsbedingung aus dem Druck übernommen \(in der Vorlage nicht angelernt\): „(.+)“. Bitte prüfen\.$"
)
ZAHLUNG_NICHT_AN_STELLE = "Zahlungsbedingung nicht an der angelernten Stelle – aus dem Druck übernommen: „{text}“. Bitte prüfen."
_ZAHLUNG_NICHT_AN_STELLE_RE = re.compile(
    r"^Zahlungsbedingung nicht an der angelernten Stelle – aus dem Druck übernommen: „(.+)“. Bitte prüfen\.$"
)


# ab 1.0.0-rc3: Prüfung nach Erstellung technisch ausgefallen, leere/beschädigte Dateien
EN.update(
    {
        "Die Prüfung nach Erstellung (Mustang/KoSIT) konnte nicht laufen: {grund}. Die Rechnung wurde deshalb nicht "
        "in den Ausgang gelegt. Was tun: Prüfwerkzeuge in Ordnung bringen (Programm neu installieren, Logdatei "
        "ansehen) und die Rechnung in der Prüfansicht erstellen bzw. die Datei erneut in den Eingang legen.": (
            "Validation after creation (Mustang/KoSIT) could not run: {grund}. The invoice was therefore not put "
            "into the output folder. What to do: repair the validation tools (reinstall, see the log file), then "
            "create the invoice in the review window or put the file into the input folder again."
        ),
        "Die Datei ist leer (0 Byte). Wahrscheinlich ist der Export oder das Speichern abgebrochen – bitte "
        "die Datei neu erzeugen und erneut in den Eingang legen.": (
            "The file is empty (0 bytes). The export or save was probably interrupted – please create the file "
            "again and put it into the input folder."
        ),
        "Prüfwerkzeuge nicht gefunden (Ordner „werkzeuge“ neben dem Programm). Solange die Prüfung "
        "eingeschaltet ist, gehen neue Rechnungen nach „Zu prüfen“ statt ungeprüft in den Ausgang. "
        "Abhilfe: Programm neu installieren.": (
            "Validation tools not found (folder “werkzeuge” next to the program). While validation is switched "
            "on, new invoices go to “To review” instead of unvalidated into the output folder. Fix: reinstall "
            "the program."
        ),
    }
)
_NICHT_PRUEFBAR_RE = re.compile(
    r"^Die Prüfung nach Erstellung \(Mustang/KoSIT\) konnte nicht laufen: (.+)\. Die Rechnung wurde deshalb nicht "
    r"in den Ausgang gelegt\. Was tun: .*$",
    re.S,
)


# ab 1.0.0-rc3: Zeichen, die gedruckt würden und in der Schrift fehlen
EN.update(
    {
        "Fehlendes Zeichen: {zeichen} {ist} in der Schrift „{schrift}“ nicht enthalten. Auf der Rechnung würde "
        "stattdessen ein leeres Platzhalterkästchen stehen. Die Rechnung wurde deshalb nicht erstellt. Was tun: im "
        "Layout-Editor eine Schrift wählen, die das Zeichen enthält, oder das Zeichen in der Quelle ersetzen.": (
            "Missing character: {zeichen} {ist} not in the font “{schrift}”. The invoice would show an empty "
            "placeholder box instead. The invoice was therefore not created. What to do: choose a font that "
            "contains the character in the layout editor, or replace the character in the source."
        ),
        "… (insgesamt {n})": "… ({n} in total)",
    }
)
_ZEICHEN_FEHLT_RE = re.compile(
    r"^Fehlendes Zeichen: (.+) (ist|sind) in der Schrift „(.+)“ nicht enthalten\. Auf der Rechnung würde "
    r"stattdessen ein leeres Platzhalterkästchen stehen\. Die Rechnung wurde deshalb nicht erstellt\. Was tun: .*$",
    re.S,
)
_ZEICHEN_ZUSAMMEN_RE = re.compile(r"… \(insgesamt (\d+)\)")


def _en_anfuehrung(text: str) -> str:
    return text.replace("“", "”").replace("„", "“") if sprache() == "en" else text


def hinweis_text(text: str) -> str:
    """Hinweise der Pipeline übersetzen; interpolierte Texte über die Vorlage."""
    from .. import pipeline as _pl

    m = _ZEICHEN_FEHLT_RE.match(text)
    if m:
        zeichen = _ZEICHEN_ZUSAMMEN_RE.sub(lambda x: _("… (insgesamt {n})").format(n=x.group(1)), m.group(1))
        ist = ("is" if m.group(2) == "ist" else "are") if sprache() == "en" else m.group(2)
        return _(_pl.ZEICHEN_FEHLEN_TEXT).format(
            zeichen=_en_anfuehrung(zeichen), ist=ist, schrift=_en_anfuehrung(m.group(3))
        )
    m = _NICHT_PRUEFBAR_RE.match(text)
    if m:
        return _(_pl.NICHT_PRUEFBAR_TEXT).format(grund=m.group(1))
    m = _KONTROLLE_OFFEN_RE.match(text)
    if m:
        return _(KONTROLLE_OFFEN).format(profil=m.group(1), kennung=m.group(2), name=_(m.group(3)))
    m = _EINHEIT_KLAMMER_RE.match(text)
    if m:
        return _(EINHEIT_KLAMMER).format(i=m.group(1), einheit=m.group(2))
    m = _ZAHLUNG_OHNE_VORLAGE_RE.match(text)
    if m:
        return _(ZAHLUNG_OHNE_VORLAGE).format(text=m.group(1))
    m = _ZAHLUNG_NICHT_AN_STELLE_RE.match(text)
    if m:
        return _(ZAHLUNG_NICHT_AN_STELLE).format(text=m.group(1))
    return _(text)


# Steuer-Sonderfälle, Fremdwährung, Leitweg-ID (0.9.7)
_STEUER_097 = {
    "Ausfuhrlieferung (Drittland)": "Export (non-EU)",
    "Dann steht auf jeder Rechnung „Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.“ Liefert eine Quelle "
    "trotzdem einen Steuersatz, wird die Rechnung angehalten.": "Every invoice then states “Gemäß § 19 UStG wird "
    "keine Umsatzsteuer berechnet.” (no VAT under the German small business scheme). If a source still supplies "
    "a VAT rate, the invoice is held.",
    "Innergemeinschaftliche Lieferung": "Intra-community supply",
    "Kein Steuerhinweis im Druck – Regelbesteuerung.": "No tax note in the print – standard VAT.",
    "Kleinunternehmer (§ 19 UStG)": "Small business (§ 19 UStG)",
    "Kleinunternehmer (§ 19 UStG) – Rechnungen ohne Umsatzsteuer": "Small business (§ 19 UStG) – invoices "
    "without VAT",
    "Käufer: Land (freiwillig)": "Buyer: country (optional)",
    "Käufer: Registernummer (freiwillig)": "Buyer: registration number (optional)",
    "Käufer: USt-IdNr. (freiwillig)": "Buyer: VAT ID (optional)",
    "Leitweg-ID / Käuferreferenz (freiwillig)": "Leitweg-ID / buyer reference (optional)",
    "Lieferland (freiwillig)": "Delivery country (optional)",
    "Nicht im Inland steuerbar": "Not taxable in Germany",
    "Regelbesteuerung (Steuersatz aus dem Druck)": "Standard VAT (rate from the print)",
    "Reverse Charge (§ 13b UStG)": "Reverse charge (§ 13b UStG)",
    "Steuerfall": "Tax case",
    "Steuerhinweis & Kennungen": "Tax note & identifiers",
    "Steuerhinweis & Kennungen (freiwillig)": "Tax note & identifiers (optional)",
    "Steuerhinweis (z. B. Reverse Charge, § 19 UStG)": "Tax note (e.g. reverse charge, § 19 UStG)",
    "Steuerwert „{t}“ ist:": "Tax value “{t}” means:",
    "Umrechnungskurs (1 EUR = …)": "Exchange rate (1 EUR = …)",
    "Vorschlag aus dem Steuerhinweis: {f}": "Suggested from the tax note: {f}",
    "Währung (freiwillig, z. B. USD)": "Currency (optional, e.g. USD)",
    "automatisch (aus dem Steuerhinweis im Druck)": "automatic (from the tax note in the print)",
    "aus dem Steuerhinweis je Rechnung": "from the tax note of each invoice",
    "Gelesener Wert ist keine USt-IdNr. – nicht übernommen.": "The value read is not a VAT ID – not used.",
    "Gelesener Wert ist kein Land – nicht übernommen.": "The value read is not a country – not used.",
    "Steuerhinweis im Druck gefunden. Steuerfall unten bei den Positionen prüfen.": "Tax note found in the print. "
    "Check the tax case below the line items.",
    "Fremdwährung im Druck gefunden – Kurs oder USt in EUR angeben.": "Foreign currency found in the print – "
    "enter the exchange rate or the VAT in EUR.",
    "Land aus der Anschrift gelesen.": "Country read from the address.",
}
EN.update(_STEUER_097)
DYNAMISCH += tuple(_STEUER_097)


# ab 0.9.8: CSV-Blöcke und Profillogik in den Einstellungen
_PROFILE_098 = {
    "Aktiv": "Active",
    "Auch die Datei {n} löschen?": "Also delete the file {n}?",
    "Aufbau der Datei": "File structure",
    "CSV zum Testen": "CSV to test",
    "Das Profil „{n}“ aus der Liste nehmen? Die Datei kannst du zusätzlich löschen.": "Remove the profile “{n}” from the list? You can also delete the file.",
    "Datei nicht gelöscht": "File not deleted",
    "Erkannte Blöcke – typisiere sie, falls nötig.": "Detected blocks – set their type if needed.",
    "Format und Spaltenzuordnung ändern": "Change format and column mapping",
    "Für {d} greift kein aktives Profil.": "No active profile matches {d}.",
    "Für {d} würde „{n}“ greifen (oberstes passendes aktives Profil).": "For {d}, “{n}” would apply (topmost matching active profile).",
    "Hoch": "Up",
    "Keine Profile eingerichtet.": "No profiles set up.",
    "Keine Rechnung lesbar.": "No invoice could be read.",
    "Kennwort-Spalte (Satzart) erkannt. Kopf- und Positionszeilen werden getrennt gelesen.": "Keyword column (record type) detected. Header and line items will be read separately.",
    "Kopf": "Header",
    "Kopfzeile": "Header row",
    "Leerzeile erkennen": "Detect blank lines",
    "Lieferanschrift": "Delivery address",
    "Löschen…": "Delete…",
    "Mehrere Blöcke mit eigener Kopfzeile erkannt.": "Several blocks with their own header row detected.",
    "Notizen": "Notes",
    "Platzhalter für eine gewollte Leerzeile auf der Sichtseite": "Placeholder for an intentional blank line on the visual page",
    "Profil löschen": "Delete profile",
    "Profil nicht übernommen": "Profile not imported",
    "Profil testen": "Test profile",
    "Profil testen…": "Test profile…",
    "Profil übernehmen": "Import profile",
    "Profil übernehmen…": "Import profile…",
    "Profildatei löschen": "Delete profile file",
    "Rabatte": "Allowances",
    "Runter": "Down",
    "Sichtseite ansehen…": "View visual page…",
    "Sichtseite nicht erzeugbar": "Visual page could not be created",
    "Spalten zuordnen für": "Map columns for",
    "Summen / Steuer": "Totals / VAT",
    "Text ohne Menge/Preis kommt nach": "Text without quantity/price is added to",
    "Textzeile vor der ersten Position": "Text line before the first item",
    "Textzeilen und Leerzeilen": "Text lines and blank lines",
    "Textzeilen": "Text lines",
    "Darstellung": "Appearance",
    "Darstellung…": "Appearance…",
    "Darstellung auf der Rechnung": "Appearance on the invoice",
    "Darstellung auf der Rechnung ändern, ohne den ganzen Assistenten": "Change the appearance on the invoice without going through the whole assistant",
    "Kommentar- und Leerzeilen": "Comment and blank lines",
    "Kommt in der CSV Text oder eine gewollte Leerzeile ohne Menge und Preis vor? Dann legen wir fest, woran Fakturafalter das erkennt. 0 und 0,00 gelten als leer.": "If the CSV has text or an intentional blank line without quantity and price, we define how Fakturafalter recognises it. 0 and 0.00 count as empty.",
    "Kommentarzeilen sind zu erwarten": "Comment lines are expected",
    "Gewollte Leerzeilen sind zu erwarten": "Intentional blank lines are expected",
    "Damit eine Zeile als Kommentar oder Leerzeile gilt, müssen leer sein:": "For a line to count as a comment or blank line, these must be empty:",
    "Text / Bezeichnung (für eine Leerzeile)": "Text / description (for a blank line)",
    "Platzhalter für eine gewollte Leerzeile (optional)": "Placeholder for an intentional blank line (optional)",
    "Preis vorhanden, Menge leer oder 0": "Price present, quantity empty or 0",
    "Wenn ein Preis steht, die Menge aber leer oder 0 ist": "If a price is set but the quantity is empty or 0",
    "Zu prüfen (Standard)": "Needs review (default)",
    "Menge 1 setzen": "Set quantity to 1",
    "Als Kommentarzeile (nur Text, nicht in der Summe)": "Treat as comment line (text only, not in the total)",
    "Vorschau: so werden die Zeilen der Datei erkannt": "Preview: how the lines in the file are recognised",
    "Erkennung": "Recognition",
    "Inhalt": "Content",
    "Kommentarzeile": "Comment line",
    "Leerzeile": "Blank line",
    "wird ignoriert": "ignored",
    "Preis ohne Menge": "Price without quantity",
    "Hier bestimmst du, wie die Sichtseite aussieht. Die XML (ZUGFeRD/XRechnung) bleibt unverändert. Mit Weiter werden die Vorschläge übernommen.": "Here you decide how the visual page looks. The XML (ZUGFeRD/XRechnung) stays unchanged. Next accepts the suggestions.",
    "Positionsnummer auf der Sichtseite zeigen": "Show the item number on the visual page",
    "Menge exakt aus der CSV zeigen (z. B. 40,00)": "Show the quantity exactly as in the CSV (e.g. 40.00)",
    "Kurzform (Stk., Std., …)": "Short form (pc., hrs, …)",
    "Einheit wie in der CSV anzeigen": "Show the unit as in the CSV",
    "Einheit auf der Sichtseite": "Unit on the visual page",
    "PDF-Bezeichnung je Spalte (Pflichtfelder können nur umbenannt, nicht ausgeblendet werden)": "PDF label per column (required fields can only be renamed, not hidden)",
    "Bezeichnung auf der PDF": "Label on the PDF",
    "Auf PDF zeigen": "Show on PDF",
    "Position": "Item",
    "Preis": "Price",
    "Vorschau der Positionszeile": "Preview of the item row",
    "ohne Positionsnummer": "without item number",
    "Pos {n}": "Pos {n}",
    "Menge {m}": "Qty {m}",
    "Einheit {e}": "Unit {e}",
    "Textzeilen und Leerzeilen im Positionsblock": "Text lines and blank lines in the item block",
    "Text zwischen zwei Positionen": "Text between two items",
    "Textziel": "Text target",
    "Zur folgenden Position (BT-154)": "Add to the following item (BT-154)",
    "Zur folgenden Position (darüber auf der Sichtseite)": "Add to the following item (shown above it on the visual page)",
    "Zur vorherigen Position (Beschreibung)": "Add to the previous item (description)",
    "Typ": "Type",
    "Wie Fakturafalter die CSV deiner Warenwirtschaft liest. Passen mehrere Profile, gilt das oberste aktive. Beispielprofile aus dem Testdaten-ZIP kannst du übernehmen.": "How Fakturafalter reads the CSV from your ERP. If several profiles match, the topmost active one applies. You can import example profiles from the test-data ZIP.",
    "YAML/JSON (*.yaml *.yml *.json)": "YAML/JSON (*.yaml *.yml *.json)",
    "Zahlung / Skonto": "Payment / cash discount",
    "Zeile": "Line",
    "aktiv": "active",
    "aus": "off",
    "leer = kein Platzhalter": "empty = no placeholder",
    "{t} (Zeile {n})": "{t} (line {n})",
    "Fehlende Einheit = Stück verwenden": "Use piece as the unit when it is missing",
    "Positionen mit Menge und Preis, aber ohne Einheit, erhalten Stück (H87). Im Protokoll erscheint der Hinweis „Einheit fehlte, Stück angenommen“ – kein Prüffall.": (
        "Items that have a quantity and a price but no unit are given piece (H87). "
        "The record then shows the note “Einheit fehlte, Stück angenommen” – this is not a review case."
    ),
    "fehlende Einheit = Stück": "missing unit = piece",
    # 0.9.10 Block-Assistent
    "Aktiver Block: {t}. Klick auf eine Spalte – dieselbe Position darf im Kopf ein anderes Feld sein.": "Active block: {t}. Click a column – the same position may be a different field in the header.",
    "Anfangsregeln dieses Blocks ({t})": "Start rules for this block ({t})",
    "Bedeutung": "Meaning",
    "Block": "Block",
    "Block ohne erkennbaren Anfang": "Block without a recognizable start",
    "Die Zeilen {a}–{b} ({t}) wurden von dir markiert, aber Fakturafalter sieht keinen Marker, keine Kopfzeile und keinen Satzart-Wert, den es schon kennt.\nBitte eine Anfangsregel wählen, sonst geht dieser Block beim nächsten Einlesen verloren (Zeilennummern werden nicht gespeichert):": (
        "You marked lines {a}–{b} ({t}), but Fakturafalter sees no marker, no header row and no record-type value it already knows.\n"
        "Please choose a start rule, otherwise this block will be lost the next time the file is read (line numbers are not saved):"
    ),
    "Die Zeilennummern werden nicht gespeichert. Ohne erkennbare Anfangsregel erscheint unten ein Hinweis.": "Line numbers are not saved. Without a recognizable start rule, a hint appears below.",
    "Erster Beispielwert: {w}": "First sample value: {w}",
    "Hinweis": "Note",
    "{im} ist Spalte {n} als „{anz}“ belegt. Das ist zulässig.": "{im}, column {n} is assigned as “{anz}”. That is allowed.",
    "Im Kopf": "In the header",
    "In den Positionen": "In the line items",
    "In den Summen": "In the totals",
    "In der Zahlung": "In the payment block",
    "In der Lieferung": "In the delivery block",
    "Im Block „{t}“": "In the “{t}” block",
    "{im} ist Spalte {n} „{nm}“ ({anz}). Das ist zulässig.": "{im}, column {n} is “{nm}” ({anz}). That is allowed.",
    "Jede Farbe ist ein Block. Der Block läuft bis zum nächsten Anfang. Grenzen mit der Maus ziehen oder Zeilen markieren und zuweisen.": "Each colour is a block. The block runs until the next start. Drag the boundaries with the mouse or select rows and assign them.",
    "Kein Beispielwert in den Datenzeilen.": "No sample value in the data rows.",
    "Keinen Block gewählt.": "No block selected.",
    "Kopfzeile erkannt ({k})": "Header row detected ({k})",
    "Kopfzeile in der Warenwirtschaft ergänzen und hier zuweisen": "Add a header row in your ERP and assign it here",
    "Marker setzen, z. B. {m} (eigene Zeile vor dem Block)": "Set a marker, e.g. {m} (a line of its own before the block)",
    "Marker, z. B. #Kopf": "Marker, e.g. #Kopf",
    "Marker: {m}": "Marker: {m}",
    "Markerzeile": "Marker row",
    "Noch keine Anfangsregel. Zeilennummern werden nicht gespeichert.": "No start rule yet. Line numbers are not saved.",
    "Pflichtfelder prüft Fakturafalter erst an der ganzen Rechnung, nicht in jedem Block.": "Fakturafalter checks required fields only on the whole invoice, not in every block.",
    "Positionen (wiederholend)": "Items (repeating)",
    "Regel übernehmen": "Apply rule",
    "Satzart-Kennwerte (neben K und P auch S, R oder eigene Wörter)": "Record-type codes (besides K and P also S, R or your own words)",
    "Satzart-Spalte {s}, Wert {w}  →  Typ {t}  (empfohlen)": "Record-type column {s}, value {w}  →  type {t}  (recommended)",
    "Satzart-Spalte „{s}“": "Record-type column “{s}”",
    "Satzart-Wert": "Record-type value",
    "Satzart-Wert, z. B. K oder P": "Record-type value, e.g. K or P",
    "Spalte": "Column",
    "Spalte 1": "Column 1",
    "Spalte {n}": "Column {n}",
    "Spalte {n} in diesem Block": "Column {n} in this block",
    "Spalte „{s}“": "Column “{s}”",
    "Spalten je Block": "Columns per block",
    "Spalten je Block zuordnen": "Assign columns per block",
    "Wert": "Value",
    "grün": "green",
    "ja": "yes",
    "{s}, Wert {w}": "{s}, value {w}",
    "„{f}“ steckt in {a} und {b}. Fakturafalter vergleicht die Werte. Weichen sie ab, geht die Rechnung nach „Zu prüfen“.": "“{f}” is in {a} and {b}. Fakturafalter compares the values. If they differ, the invoice goes to “needs review”.",
}
EN.update(_PROFILE_098)
DYNAMISCH += tuple(_PROFILE_098)

EN.update({
    # 1.0.0-rc6: Spalten je Block kompakt, Markierung der Pflichtangaben
    "Pflichtangaben aus den Spalten dieser Datei. Absender, Währung und übrige Angaben prüft die Probe.": "Required details from the columns of this file. The preview checks seller, currency and the remaining details.",
    "{b} · Sp. {n} {s}": "{b} · col. {n} {s}",
    "Steuerbetrag (optional)": "VAT amount (optional)",
    "fehlt er, rechnet Fakturafalter die Umsatzsteuer selbst": "if missing, Fakturafalter calculates the VAT itself",
    "Noch offen: {l}": "Still open: {l}",
    "Alle Pflichtangaben zugeordnet": "All required details assigned",
})

EN.update({
    " (wiederholend)": " (repeating)",
    "Absender, Währung und übrige Angaben prüft die Probe. Die Pflichtangaben dieser Seite stehen rechts.": "The preview still checks seller, currency and the remaining fields. Required invoice fields for this step are on the right.",
    "Aktiver Block: {t}. Klick auf eine Spalte – dieselbe Position darf in einem anderen Block ein anderes Feld sein.": "Active block: {t}. Click a column – the same position may be a different field in another block.",
    "Alle Pflichtangaben der Rechnung sind zugeordnet.": "All required invoice fields are assigned.",
    "Anfangsregel dieses Blocks ({t})": "Start rule of this block ({t})",
    "Anfangsregel nicht eindeutig: Block „{a}“ und Block „{b}“ hätten dieselbe Regel. Bitte Satzart-Wert, Marker oder Kopfzeile unterscheidbar machen, sonst wird der Block in der nächsten Datei möglicherweise nicht wiedergefunden.": "Start rule is not unique: block “{a}” and block “{b}” would have the same rule. Please make the record-type value, marker or header row distinguishable, otherwise this block may not be found in the next file.",
    "Beleg": "Document",
    "Block entfernen": "Remove block",
    "Block hinzufügen": "Add block",
    "Block {b}, Spalte {n} {s}": "Block {b}, column {n} {s}",
    "Block „{n}“ entfernen? Die Dateizeilen bleiben erhalten.": "Remove block “{n}”? The file rows will be kept.",
    "Blöcke selbst festlegen. Grenzen mit der Maus ziehen oder Zeilen markieren und zuweisen.": "Define the blocks yourself. Drag the boundaries with the mouse or select rows and assign them.",
    "Die Zeilen {a}–{b} ({t}) wurden von dir markiert, aber Fakturafalter sieht keinen Marker, keine Kopfzeile und keinen Satzart-Wert, den es schon kennt.\nKeine Anfangsregel für Block „{n}“ ableitbar. Du kannst trotzdem weiter; beim nächsten Einlesen wird dieser Block vielleicht nicht erkannt. Eine Regel kannst du hier wählen:": "You marked rows {a}–{b} ({t}), but Fakturafalter sees no marker, no header row and no record-type value it already knows.\nNo start rule can be derived for block “{n}”. You can continue anyway; this block may not be recognised the next time the file is read. You can choose a rule here:",
    "Kein Block ist als wiederholend markiert. Positionszeilen werden sonst nur einmal gelesen. Ein wiederholender Block (üblicherweise die Positionen) wird empfohlen.": "No block is marked as repeating. Item rows would then be read only once. One repeating block (usually the items) is recommended.",
    "Keine Anfangsregel für Block „{n}“ ableitbar. Du kannst trotzdem weiter; beim nächsten Einlesen wird dieser Block vielleicht nicht erkannt.": "No start rule can be derived for block “{n}”. You can continue anyway; this block may not be recognised the next time the file is read.",
    "Kopf / Kunde / Beleg": "Header / customer / document",
    "Käufername (BT-44)": "Buyer name (BT-44)",
    "Käufername (BT-44) oder Kundennummer": "Buyer name (BT-44) or customer number",
    "Mehrere Blöcke sind als wiederholend markiert. Genau einer wird empfohlen.": "Several blocks are marked as repeating. Exactly one is recommended.",
    "Name des Blocks": "Name of the block",
    "Noch nicht zugeordnet: {l}.": "Not yet assigned: {l}.",
    "Pflichtangaben der Rechnung": "Required invoice fields",
    "Rechnungsdatum (BT-2)": "Invoice date (BT-2)",
    "Rechnungsnummer (BT-1)": "Invoice number (BT-1)",
    "Satzart-Wert in der Datenzeile": "Record-type value in the data row",
    "Satzart-Wert, z. B. #Kopf oder #Beleg": "Record-type value, e.g. #Kopf or #Beleg",
    "Umbenennen": "Rename",
    "Wiederholend: an": "Repeating: on",
    "Wiederholend: aus": "Repeating: off",
    "Zuerst Zeilen markieren, dann den Block anlegen.": "Select rows first, then create the block.",
    "fehlt noch": "still missing",
    "{n} (wiederholend)": "{n} (repeating)",
    "{s}, Wert {w}. Die Zeile mit diesem Wert enthält zugleich Daten und wird mitgelesen.": "{s}, value {w}. The row with this value also contains data and is read as well.",
})

# 1.0.0-rc2: Umwandeln von Hand
EN.update(
    {
        "Dateien oder einen Ordner von Hand umwandeln – mit dem eingestellten Profil, auch bei ausgeschalteter Überwachung. Du kannst Dateien auch ins Fenster ziehen.": "Convert files or a folder by hand – with the configured profile, even with monitoring off. You can also drag files onto the window.",
        "Dateien umwandeln": "Convert files",
        "Dateien wählen …": "Choose files …",
        "Die Dateien liegen im Ausgang. Die Originale sind unverändert.": "The files are in the output folder. The originals are unchanged.",
        "Erst die Einrichtung abschließen": "Finish the setup first",
        "Gerade läuft eine Verarbeitung": "Processing is running",
        "Gleiches Profil und gleiche Prüfungen wie im Eingang. Ergebnisse in den Ausgang, die Originale bleiben, wo sie sind. Eine gleichnamige PDF neben der CSV/XML wird wie gewohnt als Sichtteil genommen.": "Same profile and same checks as the input folder. Results go to the output folder, the originals stay where they are. A PDF with the same name next to the CSV/XML is used as the visible part as usual.",
        "In der Auswahl ist keine passende CSV-, XML-, Excel/ODS- oder PDF-Datei.": "The selection contains no suitable CSV, XML, Excel/ODS or PDF file.",
        "Loslassen zum Umwandeln: {name}": "Drop to convert: {name}",
        "Loslassen zum Umwandeln: {n} Dateien/Ordner": "Drop to convert: {n} files/folders",
        "Nichts zum Umwandeln": "Nothing to convert",
        "Ordner umwandeln": "Convert folder",
        "Ordner wählen …": "Choose folder …",
        "Rechnungsdateien (*.csv *.txt *.tsv *.xml *.pdf *.xlsx *.ods);;Alle Dateien (*)": "Invoice files (*.csv *.txt *.tsv *.xml *.pdf *.xlsx *.ods);;All files (*)",
        "Umwandeln fehlgeschlagen": "Conversion failed",
        "Umwandeln läuft: {n} Datei(en)": "Converting: {n} file(s)",
        "Umwandeln …": "Convert …",
        "Versuch es gleich noch einmal, wenn sie fertig ist.": "Try again once it has finished.",
        "{namen} – passt nicht zum eingestellten Eingang oder wird nicht unterstützt (z. B. Textdokumente). Details in der Logdatei.": "{namen} – does not match the configured input or is not supported (e.g. text documents). Details in the log file.",
        "Textdokumente (.docx, .doc, .odt, .rtf): als PDF speichern und unter „Nur PDF“ anlernen, oder als CSV exportieren. .xls: als .xlsx speichern.": "Text documents (.docx, .doc, .odt, .rtf): save as PDF and train it under “PDF only”, or export as CSV. .xls: save as .xlsx.",
        "{n} Datei(en) übersprungen": "{n} file(s) skipped",
        "{n} Rechnung(en) umgewandelt": "{n} invoice(s) converted",
    }
)

# 1.0.0-rc2: Excel/ODS
EN.update(
    {
        "Auch Excel (.xlsx) und LibreOffice Calc (.ods) gehen – das Blatt und die Zeile mit den Spaltenüberschriften wählst du im nächsten Schritt. Textdokumente (.docx, .doc, .odt, .rtf) werden nicht unterstützt.": "Excel (.xlsx) and LibreOffice Calc (.ods) work too – you choose the sheet and the row with the column headers in the next step. Text documents (.docx, .doc, .odt, .rtf) are not supported.",
        "CSV- und Tabellendateien (*.csv *.txt *.tsv *.xlsx *.ods)": "CSV and spreadsheet files (*.csv *.txt *.tsv *.xlsx *.ods)",
        "Kopfzeile steht in Zeile": "Header row is row",
        "Tabellenblatt": "Sheet",
        "Zahlen und Datumszellen übernimmt Fakturafalter genau (ohne Rundungsfehler). Formeln: es zählt der zuletzt gespeicherte Wert.": "Fakturafalter takes numbers and date cells exactly (no rounding errors). Formulas: the last saved value counts.",
    }
)

# 1.0.0-rc2: Flexibler Layouteditor (Layoutformat 2), Pflichtangaben, Briefpapier-Haken, Platzhalter
_LAYOUT2 = {
    "Absender, Fußzeile und Pflichtbausteine liegen immer oben.": "Sender, footer and the required blocks always stay on top.",
    "Anderes Briefpapier…": "Other letterhead…",
    "Bleibt nötig (Pflichtangaben nach § 14 Abs. 4 UStG)": "Stays required (mandatory details under § 14 (4) UStG)",
    "Briefpapier enthält:": "Letterhead contains:",
    "Briefpapier – Folgeseite": "Letterhead – following page",
    "Briefpapier – Seite 1": "Letterhead – page 1",
    "Briefpapier…": "Letterhead…",
    "Datei: {name}": "File: {name}",
    "Dieser Baustein ist nicht fest vorgeschrieben. Du kannst ihn ausblenden, wenn die Angaben schon im Briefpapier oder in einem anderen Baustein stehen.": "This block is not strictly required. You can hide it if the details are already on the letterhead or in another block.",
    "Dieser Baustein zeigt:": "This block shows:",
    "Ebene {n} von {m} (darüber liegen Absender, Fußzeile und die Pflichtbausteine)": "Layer {n} of {m} (sender, footer and the required blocks lie above)",
    "Eigene Spalten aus deinen CSV-Profilen": "Your own columns from your CSV profiles",
    "Eigene Spalten: tippe den Spaltennamen in geschweiften Klammern in den Text.": "Own columns: type the column name in curly braces into the text.",
    "Fehlt (Speichern nicht möglich):": "Missing (cannot save):",
    "Hinweis:": "Note:",
    "Platzhalter einfügen…": "Insert placeholder…",
    "Platzhalter wie {Bestellnummer} oder {BT-13} füllt Fakturafalter beim Erzeugen mit dem Wert aus der Rechnung bzw. der CSV-Spalte (nur Kopfwerte). Fehlt ein Wert, bleibt die Stelle leer.": "Fakturafalter fills placeholders such as {Bestellnummer} or {BT-13} with the value from the invoice or the CSV column when it creates the invoice (header values only). If a value is missing, the spot stays empty.",
    "Rechnungsangaben": "Invoice details",
    "Rücksendezeile über der Anschrift (für Fensterkuverts). Standard: an.": "Return address line above the address (for window envelopes). Default: on.",
    "Schloss = dieser Baustein bleibt nötig (Empfänger, Kopf, Positionen, Summen). Absender und Fußzeile kannst du ausblenden, wenn die Angaben schon im Briefpapier oder in einem anderen Baustein stehen. Häkchen = sichtbar.": "Lock = this block stays required (recipient, header, line items, totals). You can hide sender and footer if the details are already on the letterhead or in another block. Tick = visible.",
    "Start auf dem Standard. Mit „Speichern“ entsteht Layoutformat 2.": "Starting from the default. “Save” creates layout format 2.",
    "Steht schon im Briefpapier, wird hier nicht gedruckt: {liste}": "Already on the letterhead, not printed here: {liste}",
    "Was schon auf dem Briefpapier steht, druckt Fakturafalter nicht noch einmal. Die Pflichtangaben müssen trotzdem irgendwo auf der Rechnung stehen – hier oder in einem Baustein. Prüfe danach die Vorschau: Fakturafalter liest das Briefpapier nicht.": "Fakturafalter does not print again what is already on the letterhead. The mandatory details still have to appear somewhere on the invoice – here or in a block. Check the preview afterwards: Fakturafalter does not read the letterhead.",
    # layout.py (über t=_)
    "Name": "Name",
    "USt-IdNr.": "VAT ID",
    "Steuernummer": "Tax number",
    "Handelsregister": "Commercial register",
    "Bank (IBAN/BIC)": "Bank (IBAN/BIC)",
    "Kontakt": "Contact",
    "Rücksendezeile": "Return address line",
    "Briefpapier": "Letterhead",
    "Der Verkäufername": "The seller name",
    "Die Anschrift des Verkäufers": "The seller address",
    "Die USt-IdNr. bzw. Steuernummer": "The VAT ID or tax number",
    "Die USt-IdNr.": "The VAT ID",
    "Die Steuernummer": "The tax number",
    "Der Handelsregistereintrag": "The commercial register entry",
    "Die Bankverbindung (IBAN)": "The bank details (IBAN)",
    "{seite}: {angabe} fehlt. Zeige die Angabe in einem Baustein oder hake am Briefpapier an, dass sie schon drauf ist.": "{seite}: {angabe} is missing. Show it in a block or tick on the letterhead that it is already there.",
    "Die Bankverbindung (IBAN) fehlt auf mindestens einer Seite, auf der die Zahlung steht. Zeige sie in „Zahlung / Bank“ oder in der Fußzeile, oder hake am Briefpapier an, dass sie schon drauf ist.": "The bank details (IBAN) are missing on at least one page that carries the payment. Show them in “Payment / bank” or in the footer, or tick on the letterhead that they are already there.",
    "Folgeseite: {name} fehlt.": "Following page: {name} is missing.",
    "Dieses Layout passt nicht mehr zu Fakturafalter 1.0": "This layout no longer fits Fakturafalter 1.0",
    "Layoutformat 1": "layout format 1",
    "ohne Layoutformat": "no layout format",
    "Das Layout des Absenders „{name}“ wurde mit einer älteren Version eingerichtet ({format}, dieses Fakturafalter erwartet Layoutformat 2).\n\nFakturafalter übernimmt es deshalb nicht – die Pflichtangaben und die Briefpapier-Haken haben sich geändert, und es gibt keine automatische Übernahme.\n\nWas du tun kannst:\n\n• Das Layout im Editor neu einrichten. Dein Briefpapier und deine Bilder liegen weiter im Ordner „layout/“, du lädst sie dort erneut.\n\n• Oder bei der Version 0.9.11 bzw. 1.0.0-rc1 bleiben; dort funktioniert das bisherige Layout weiter.\n\nDie Konfiguration bleibt unverändert.": "The layout of the sender “{name}” was set up with an older version ({format}; this Fakturafalter expects layout format 2).\n\nFakturafalter therefore does not take it over – the mandatory details and the letterhead ticks have changed, and there is no automatic conversion.\n\nWhat you can do:\n\n• Set up the layout again in the editor. Your letterhead and images are still in the “layout/” folder; load them from there again.\n\n• Or stay on version 0.9.11 or 1.0.0-rc1, where the previous layout keeps working.\n\nThe configuration stays unchanged.",
}
EN.update({k: v for k, v in _LAYOUT2.items() if k not in EN})
DYNAMISCH += tuple(_LAYOUT2)

# ab rc3 (S6): PDF-Anlernen – Zusatzfelder und Feldrahmen
EN.update(
    {
        "Bezüge": "References",
        "Sonstiges": "Other",
        "Gilt nur für diese Rechnung. Rahmen ziehen, damit die Vorlage es sich merkt.": (
            "Applies to this invoice only. Draw a frame so the template remembers it."
        ),
        "Feld entfernen": "Remove field",
        "Zusatzfelder (freiwillig)": "Extra fields (optional)",
        "Weiteres Feld hinzufügen …": "Add another field …",
        "Ein Feld wählen und dann in der PDF einen Rahmen um den Wert ziehen.": (
            "Choose a field, then draw a frame around the value in the PDF."
        ),
        "Feld entfernt: {name}": "Field removed: {name}",
        "{name}: Klicken wählt, Ziehen verschiebt, am Rand ziehen ändert die Größe, Entf löscht.": (
            "{name}: click to select, drag to move, drag the edge to resize, Del deletes."
        ),
        "Rahmen gelöscht: {name}": "Frame deleted: {name}",
        "Rahmen liegen übereinander: nochmal klicken wählt den darunter.": (
            "Frames overlap: click again to select the one below."
        ),
        "Liest denselben Text wie: {name}.": "Reads the same text as: {name}.",
        "Die gespeicherte Stelle in der Vorlage war beschädigt. Bitte neu setzen.": (
            "The position saved in the template was damaged. Please set it again."
        ),
    }
)
DYNAMISCH += (
    "Bezüge",
    "Zahlung",
    "Sonstiges",
    "Lieferanschrift",
    "Zahlbetrag",
    "Elektronische Adresse des Käufers",
    "Gilt nur für diese Rechnung. Rahmen ziehen, damit die Vorlage es sich merkt.",
    *(
        "Auftragsnummer Projektnummer Vertragsnummer Lieferscheinnummer Wareneingangsnummer Objektkennung "
        "Verwendungszweck"
    ).split(),
    "Vergabe-/Losnummer",
    "Buchungsreferenz des Käufers (Kostenstelle)",
    "Bereits gezahlt (Anzahlung)",
    "Lieferanschrift – Name",
    "Lieferanschrift – Straße",
    "Lieferanschrift – PLZ",
    "Lieferanschrift – Ort",
    "Bemerkung zur Rechnung",
)

# ab rc4: Feldkatalog – Namen, Erklärungen und Gruppentitel stehen mit ihrer englischen Fassung in ``feldkatalog``
from .. import feldkatalog as _feldkatalog  # noqa: E402

EN.update(_feldkatalog.uebersetzungen())
EN.update(
    {
        "Weitere Felder des Standards (z. B. Fälligkeitsdatum, Rundungsbetrag). Anklicken zum Aufklappen.": (
            "More fields of the standard (e.g. payment due date, rounding amount). Click to expand."
        ),
        "Weitere Felder anzeigen": "Show more fields",
        "0 % – laut Steuerhinweis der Rechnung": "0 % – as stated in the invoice's tax note",
        "Rabatt Betrag": "Discount amount",
        "Rabatt in %": "Discount in %",
        "Rabattgrund": "Discount reason",
        "Zuschlag Betrag": "Charge amount",
        "Zuschlag in %": "Charge in %",
        "Zuschlaggrund": "Charge reason",
        "Bestellposition": "Order line",
        "Artikelnummer des Kunden": "Buyer's item number",
        "GTIN / EAN": "GTIN / EAN",
        "Herkunftsland": "Country of origin",
        "Rabatt auf diese Position als Betrag (BT-136). Er wird von Menge × Preis abgezogen.": (
            "Discount on this line as an amount (BT-136). It is subtracted from quantity × price."
        ),
        "Rabatt auf diese Position in Prozent (BT-138), z. B. 10 %.": "Discount on this line in percent (BT-138), "
        "e.g. 10 %.",
        "Grund des Rabatts auf diese Position (BT-139), z. B. Mengenrabatt.": (
            "Reason for the discount on this line (BT-139), e.g. volume discount."
        ),
        "Zuschlag auf diese Position als Betrag (BT-141). Er wird zu Menge × Preis addiert.": (
            "Charge on this line as an amount (BT-141). It is added to quantity × price."
        ),
        "Zuschlag auf diese Position in Prozent (BT-143).": "Charge on this line in percent (BT-143).",
        "Grund des Zuschlags auf diese Position (BT-144), z. B. Mindermengenzuschlag.": (
            "Reason for the charge on this line (BT-144), e.g. small-quantity surcharge."
        ),
        "Position in der Bestellung des Kunden (BT-132). Die Bestellnummer selbst ist ein Kopffeld (BT-13).": (
            "Line in the buyer's purchase order (BT-132). The order number itself is a header field (BT-13)."
        ),
        "Artikelnummer, die der Kunde für den Artikel verwendet (BT-156). Deine eigene ist „Artikelnummer“.": (
            "The buyer's own item number for the item (BT-156). Your own is “Item number”."
        ),
        "GTIN bzw. EAN des Artikels (BT-157), 8, 12, 13 oder 14 Ziffern. Eine andere Kennung geht nach "
        "„Zu prüfen“.": (
            "GTIN or EAN of the item (BT-157), 8, 12, 13 or 14 digits. Any other identifier goes to “To review”."
        ),
        "Herkunftsland des Artikels (BT-159), als Code wie DE oder als Name wie Deutschland.": (
            "Country of origin of the item (BT-159), as a code like DE or a name like Germany."
        ),
        "Die Spalte „{spalte}“ klingt nach „{feld}“, ist aber keinem Feld zugeordnet und wird nicht verwendet.": (
            "The column “{spalte}” sounds like “{feld}” but is not assigned to any field and will not be used."
        ),
        "Weitere Felder ausblenden": "Hide more fields",
    }
)
DYNAMISCH += tuple(_feldkatalog.uebersetzungen())


# ab 1.0.0-rc4: feste Hinweise der neuen Prüfungen
EN.update(
    {
        "Schema der E-Rechnungsadresse (BT-49-1) ohne E-Rechnungsadresse (BT-49): nicht übernommen": (
            "Scheme of the electronic address (BT-49-1) without an electronic address (BT-49): not used"
        ),
        "Kennung oder Registernummer des Zahlungsempfängers (BT-60/BT-61) ohne dessen Namen (BT-59): nicht "
        "übernommen. Bitte „Zahlungsempfänger“ zuordnen": (
            "Identifier or registration number of the payee (BT-60/BT-61) without the payee's name (BT-59): not "
            "used. Please map “Payee”"
        ),
        "Kennung oder Beschreibung der Unterlage (BT-122/BT-123) ohne Link auf die Unterlage (BT-124): nicht "
        "übernommen. Bitte den Link zuordnen": (
            "Identifier or description of the supporting document (BT-122/BT-123) without a link to the document "
            "(BT-124): not used. Please map the link"
        ),
        "Betreff-Code der Bemerkung (BT-21) ohne Bemerkung (BT-22): nicht übernommen": (
            "Subject code of the note (BT-21) without a note (BT-22): not used"
        ),
        "Belegart 386 (Anzahlungsrechnung) gehört nicht zu den Codes der XRechnung (BR-DE-17: 326, 380, 381, 384, "
        "389, 875, 876, 877). Der Prüfer meldet eine Warnung; Empfänger können die Rechnung ablehnen.": (
            "Document type 386 (prepayment invoice) is not one of the XRechnung codes (BR-DE-17: 326, 380, 381, 384, "
            "389, 875, 876, 877). The validator reports a warning; recipients may reject the invoice."
        ),
        "Steuerbetrag fehlt in der Quelle. Beim Lesen eines PDF ohne CSV kann Fakturafalter nicht unterscheiden, ob "
        "die Steuer fehlt oder nicht gelesen wurde – bitte den Rahmen für die Umsatzsteuer prüfen": (
            "VAT amount missing in the source. When reading a PDF without a CSV, Fakturafalter cannot tell whether the "
            "VAT is missing or was not read – please check the frame for the VAT amount"
        ),
    }
)


# ab 1.0.0-rc5: PDF-Anlernen – Summenblock (USt je Steuersatz, Abzug, Zuschlag)
_RC5_SUMMENBLOCK = {
    "Summenblock": "Totals block",
    "USt-Zeilen je Steuersatz": "VAT lines per rate",
    "Abzug auf die ganze Rechnung (Rabatt)": "Deduction on the whole invoice (discount)",
    "Zuschlag auf die ganze Rechnung (z. B. Fracht)": "Charge on the whole invoice (e.g. freight)",
    "Rahmen um alle Steuerzeilen im Summenblock ziehen, z. B. „USt 19 % auf 300,00: 57,00“. Jede Zeile wird auf den "
    "Cent genau mit den Positionen verglichen.": (
        "Draw a frame around all VAT lines in the totals block, e.g. “USt 19 % auf 300,00: 57,00”. Each line is "
        "compared with the line items to the cent."
    ),
    "Rahmen um die Rabatt- oder Abzugszeile unter der Tabelle ziehen, z. B. „abzgl. 3 % Rabatt −12,00“. Bei mehreren "
    "Steuersätzen muss klar sein, zu welchem Satz der Betrag gehört, sonst kommt die Rechnung in „Zu prüfen“.": (
        "Draw a frame around the discount or deduction line below the table, e.g. “abzgl. 3 % Rabatt −12,00”. With "
        "several VAT rates it must be clear which rate the amount belongs to, otherwise the invoice goes to “To review”."
    ),
    "Rahmen um die Zuschlagszeile unter der Tabelle ziehen, z. B. „Fracht 8,50“. Bei mehreren Steuersätzen muss klar "
    "sein, zu welchem Satz der Betrag gehört, sonst kommt die Rechnung in „Zu prüfen“.": (
        "Draw a frame around the charge line below the table, e.g. “Fracht 8,50”. With several VAT rates it must be "
        "clear which rate the amount belongs to, otherwise the invoice goes to “To review”."
    ),
    "Nicht lesbar: je Steuersatz der Satz mit % und danach USt (oder Netto und USt), z. B. „USt 19 % auf 100,00: "
    "19,00“.": (
        "Not readable: for each rate the rate with % followed by the VAT (or net and VAT), e.g. “USt 19 % auf "
        "100,00: 19,00”."
    ),
    "Nicht lesbar: je Zeile ein Text und ein Betrag, z. B. „abzgl. 3 % Rabatt −12,00“.": (
        "Not readable: one text and one amount per line, e.g. “abzgl. 3 % Rabatt −12,00”."
    ),
    "Nicht lesbar: je Zeile ein Text und ein Betrag, z. B. „Fracht 8,50“.": (
        "Not readable: one text and one amount per line, e.g. “Fracht 8,50”."
    ),
    "{p} − Abzug {a} + Zuschlag {z}": "{p} − deduction {a} + charge {z}",
}
EN.update(_RC5_SUMMENBLOCK)
DYNAMISCH += tuple(_RC5_SUMMENBLOCK)


# ab 1.0.0-rc5: alle Feld-Tooltips (Datenassistent, Feldsuche, Weitere Felder) auf Englisch
_RC5_TOOLTIPS = {
    'Eindeutige Nummer der Rechnung aus deiner Warenwirtschaft (ERP). In manchen Exporten „Belegname“, „Belegnummer“ '
    'oder „Belegnr“. Ordnest du keine Spalte zu, nimmt Fakturafalter den Dateinamen ohne Endung: RE-2026-0042.csv wird '
    'zu RE-2026-0042. Dann muss jede Datei genau eine Rechnung enthalten.': (
        'Unique invoice number from your ERP system. In some exports “Belegname”, “Belegnummer” or “Belegnr”. If you '
        'assign no column, Fakturafalter uses the file name without its extension: RE-2026-0042.csv becomes '
        'RE-2026-0042. Each file must then contain exactly one invoice.'
    ),
    'Ausstellungsdatum der Rechnung. In Exporten oft „Belegdatum“.': (
        'Issue date of the invoice. In exports often “Belegdatum”.'
    ),
    'Tag der Leistung oder Lieferung. Alternative: Leistungszeitraum von/bis. Nicht das Rechnungsdatum.': (
        'Day of the service or delivery. Alternative: service period from/to. Not the invoice date.'
    ),
    'Nummer des Kunden in der Warenwirtschaft (Käuferkennung, BT-46). Optional.': (
        'Number of the customer in the ERP (buyer identifier, BT-46). Optional.'
    ),
    'Name oder Firma in der Anschrift, erste Zeile. In Exporten oft Kunde1 oder Kundenbezeichnung 1.': (
        'Name or company in the address, first line. In exports often Kunde1 or Kundenbezeichnung 1.'
    ),
    'Weitere Namenszeile, z. B. Abteilung oder z. Hd. Nicht die Straße.': (
        'Further name line, e.g. department or attention line. Not the street.'
    ),
    'Dritte Namenszeile. Nicht die Straße.': (
        'Third name line. Not the street.'
    ),
    'Straße und Hausnummer des Kunden. Beispiel: Musterweg 1.': (
        'Street and house number of the customer. Example: Musterweg 1.'
    ),
    'Nur wenn die Hausnummer eine eigene Spalte hat. Wird an die Straße gehängt.': (
        'Only if the house number has its own column. It is appended to the street.'
    ),
    'Zweite Adresszeile, z. B. Hinterhaus oder Postfach. Nicht der Name.': (
        'Second address line, e.g. rear building or PO box. Not the name.'
    ),
    'Postleitzahl des Kunden. Beispiel: 12345.': (
        'Post code of the customer. Example: 12345.'
    ),
    'Ort des Kunden. Beispiel: Musterstadt.': (
        'City of the customer. Example: Musterstadt.'
    ),
    'Land des Kunden als Code oder Name, z. B. DE oder Deutschland.': (
        'Country of the customer as a code or name, e.g. DE or Deutschland.'
    ),
    'Umsatzsteuer-Identifikationsnummer des Kunden. Beispiel: DE123456789.': (
        'VAT identification number of the customer. Example: DE123456789.'
    ),
    'Elektronische Adresse für den Rechnungseingang, oft eine E-Mail, aber nicht automatisch jede Kontakt-Mail.': (
        'Electronic address for receiving invoices, often an e-mail address, but not automatically every contact e-mail.'
    ),
    'Leitweg-ID oder Referenz des Kunden, bei Behörden Pflicht für die XRechnung. Beispiel: 991-12345-67.': (
        'Leitweg-ID or reference of the customer, required by public authorities for XRechnung. Example: 991-12345-67.'
    ),
    'Bestellnummer des Kunden. Beispiel: B-2026-0815.': (
        'Purchase order number of the customer. Example: B-2026-0815.'
    ),
    'Summe der ganzen Rechnung mit Umsatzsteuer laut Warenwirtschaft. Fakturafalter prüft sie auf den Cent genau. Nicht der Gesamtpreis einer Position.': (
        'Total of the whole invoice including VAT according to the ERP. Fakturafalter checks it to the cent. Not the total price of a line item.'
    ),
    'Nettosumme der ganzen Rechnung. Fakturafalter prüft sie auf den Cent genau.': (
        'Net total of the whole invoice. Fakturafalter checks it to the cent.'
    ),
    'Umsatzsteuer der ganzen Rechnung. Fakturafalter übernimmt sie und prüft sie auf den Cent genau. Bei mehreren Steuersätzen ergibt sich daraus die Aufteilung.': (
        'VAT of the whole invoice. Fakturafalter takes it over and checks it to the cent. With several VAT rates, the split follows from it.'
    ),
    'Betrag, den der Kunde überweisen soll, nach Abzug von Anzahlungen. Nur zum Abgleich.': (
        'Amount the customer is to pay, after deducting prepayments. Only used for checking.'
    ),
    'Steuersatz einer Zeile im Steuerblock, z. B. 19 oder 7 %. Eine Zeile je Steuersatz.': (
        'VAT rate of a line in the VAT block, e.g. 19 or 7 %. One line per VAT rate.'
    ),
    'Nettobetrag für diesen Steuersatz. Wird mit der Summe der Positionen verglichen.': (
        'Net amount for this VAT rate. It is compared with the sum of the line items.'
    ),
    'Umsatzsteuer für diesen Steuersatz in Euro. Fakturafalter übernimmt sie und prüft sie auf den Cent genau.': (
        'VAT for this VAT rate in euros. Fakturafalter takes it over and checks it to the cent.'
    ),
    'Skontosatz in Prozent, z. B. 2 für 2 %. Die Frist steht in „Skontofrist (Tage)“.': (
        'Cash discount rate in percent, e.g. 2 for 2 %. The period is in “Cash discount period (days)”.'
    ),
    'Anzahl der Tage, binnen derer Skonto gilt.': (
        'Number of days within which the cash discount applies.'
    ),
    'Betrag, auf den Skonto gerechnet wird, wenn nicht die ganze Rechnung. Leer = Rechnungsbetrag.': (
        'Amount the cash discount is calculated on, if not the whole invoice. Empty = invoice amount.'
    ),
    'Satz der zweiten Skontostufe, z. B. 1 für 1 %.': (
        'Rate of the second cash discount level, e.g. 1 for 1 %.'
    ),
    'Frist der zweiten Skontostufe.': (
        'Period of the second cash discount level.'
    ),
    'Basisbetrag der zweiten Skontostufe. Leer = Rechnungsbetrag.': (
        'Base amount of the second cash discount level. Empty = invoice amount.'
    ),
    'Frist in Tagen bis zur Zahlung ohne Abzug.': (
        'Period in days until payment without deduction.'
    ),
    'Laufende Nummer der Position. Beispiel: 1, 2, 3.': (
        'Sequential number of the line item. Example: 1, 2, 3.'
    ),
    'Eure Artikel- oder Leistungsnummer, z. B. ART-1042.': (
        'Your item or service number, e.g. ART-1042.'
    ),
    'Artikel- oder Leistungstext der Zeile. In Kommentarzeilen (Menge und Preis leer) steht hier der Text.': (
        'Item or service text of the line. In comment lines (quantity and price empty) the text is here.'
    ),
    'Abgerechnete Menge der Zeile, z. B. 4 oder 4,00.': (
        'Invoiced quantity of the line, e.g. 4 or 4,00.'
    ),
    'Mengeneinheit, z. B. Stück oder Stunde. Kann später einem Code zugeordnet werden.': (
        'Unit of measure, e.g. piece or hour. Can be mapped to a code later.'
    ),
    'Nettopreis je Preiseinheit, nicht die Zeilensumme. Beispiel: 1,00 € je Stück.': (
        'Net price per price unit, not the line total. Example: €1.00 per piece.'
    ),
    'Auf wie viele Einheiten sich der Einzelpreis bezieht, oft 1. Beispiel: 500 Stück zu 4,80 € je 100 Stück = 24,00 €. Leer zählt als 1. In Exporten oft „Preisbasis“.': (
        'How many units the unit price refers to, often 1. Example: 500 pieces at €4.80 per 100 pieces = €24.00. Empty counts as 1. In exports often “Preisbasis”.'
    ),
    'Nettobetrag der Zeile laut Warenwirtschaft (ERP). Fakturafalter übernimmt ihn und rechnet nach, z. B. 10 Stück × 1,00 € ÷ Preiseinheit 1 = 10,00 €. Weicht er ab, landet die Rechnung unter „Zu prüfen“. In Exporten oft „Gesamtpreis“.': (
        'Net amount of the line according to the ERP. Fakturafalter takes it over and recalculates it, e.g. 10 pieces × €1.00 ÷ price unit 1 = €10.00. If it differs, the invoice goes to “To review”. In exports often “Gesamtpreis”.'
    ),
    'Umsatzsteuer dieser Zeile in Euro. Fakturafalter übernimmt sie, addiert sie je Steuersatz und prüft jede Zeile auf den Cent genau.': (
        'VAT of this line in euros. Fakturafalter takes it over, adds it up per VAT rate and checks every line to the cent.'
    ),
    'Zum Beispiel 19, 19 %, 7 oder ein Schlüssel aus der Warenwirtschaft (wird später zugeordnet). Nicht die Summe USt. In Exporten oft „USt-Satz“.': (
        'For example 19, 19 %, 7 or a code from the ERP (mapped later). Not the VAT total. In exports often “USt-Satz”.'
    ),
    'Rechnung, Gutschrift oder Korrektur. Leer = Rechnung.': (
        'Invoice, credit note or correction. Empty = invoice.'
    ),
    'Bei Gutschrift oder Korrektur: Nummer der ursprünglichen Rechnung.': (
        'For a credit note or correction: number of the original invoice.'
    ),
    'Bei Gutschrift oder Korrektur: Datum der ursprünglichen Rechnung.': (
        'For a credit note or correction: date of the original invoice.'
    ),
    'Beginn des Leistungszeitraums. Beispiel: 01.11.2026.': (
        'Start of the service period. Example: 01.11.2026.'
    ),
    'Ende des Leistungszeitraums. Beispiel: 30.11.2026.': (
        'End of the service period. Example: 30.11.2026.'
    ),
    'Markiert eine Zeile als Position, Rabatt oder Zuschlag. Leer = Position.': (
        'Marks a line as line item, discount or charge. Empty = line item.'
    ),
    'Rabatt der Zeile in Prozent, z. B. 10 für 10 %. Nicht der Betrag.': (
        'Discount of the line in percent, e.g. 10 for 10 %. Not the amount.'
    ),
    'Rabatt der Zeile als Betrag, z. B. 5,00. Nicht der Prozentsatz.': (
        'Discount of the line as an amount, e.g. 5,00. Not the percentage.'
    ),
    'Grund des Rabatts der Zeile. Beispiel: Mengenrabatt.': (
        'Reason for the line discount. Example: volume discount.'
    ),
    'Zuschlag auf die Zeile als Betrag, z. B. 2,50.': (
        'Charge on the line as an amount, e.g. 2,50.'
    ),
    'Listenpreis vor einem Nachlass je Einheit. Nicht der Rechnungsbetrag und nicht der Gesamtpreis der Position.': (
        'List price per unit before a discount. Not the invoice amount and not the total price of the line item.'
    ),
    'Nachlass je Einheit auf den Listenpreis. Beispiel: Liste 10,00, Nachlass 1,00 → Einzelpreis 9,00.': (
        'Discount per unit on the list price. Example: list 10,00, discount 1,00 → unit price 9,00.'
    ),
    'Rabatt auf die ganze Rechnung in Prozent, z. B. 3 für 3 %.': (
        'Discount on the whole invoice in percent, e.g. 3 for 3 %.'
    ),
    'Rabatt auf die ganze Rechnung als Betrag, z. B. 20,00.': (
        'Discount on the whole invoice as an amount, e.g. 20,00.'
    ),
    'Grund des Rabatts auf die ganze Rechnung. Beispiel: Treuerabatt.': (
        'Reason for the discount on the whole invoice. Example: loyalty discount.'
    ),
    'Zuschlag auf die ganze Rechnung als Betrag, z. B. Fracht 12,50.': (
        'Charge on the whole invoice as an amount, e.g. freight 12,50.'
    ),
    'Zuschlag auf die ganze Rechnung in Prozent.': (
        'Charge on the whole invoice in percent.'
    ),
    'Grund des Zuschlags. Beispiel: Fracht oder Verpackung.': (
        'Reason for the charge. Example: freight or packaging.'
    ),
    'Schon bezahlter Betrag, z. B. eine Anzahlung. Wird vom Zahlbetrag abgezogen.': (
        'Amount already paid, e.g. a prepayment. It is deducted from the amount due.'
    ),
    'Überweisung oder Lastschrift. Leer = wie in den Zahlungsdaten eingestellt.': (
        'Bank transfer or direct debit. Empty = as set in the payment details.'
    ),
    'Mandatsreferenz der SEPA-Lastschrift. Nur bei Lastschrift.': (
        'Mandate reference of the SEPA direct debit. Only for direct debit.'
    ),
    'IBAN, von der abgebucht wird. Nur bei Lastschrift.': (
        'IBAN that is debited. Only for direct debit.'
    ),
    'Gläubiger-Identifikationsnummer für die Lastschrift. Beispiel: DE98ZZZ09999999999.': (
        'Creditor identifier for the direct debit. Example: DE98ZZZ09999999999.'
    ),
    'Text für die Überweisung. Leer = Rechnungsnummer.': (
        'Text for the bank transfer. Empty = invoice number.'
    ),
    'Freier Hinweis auf der Rechnung. Beispiel: Vielen Dank für Ihren Auftrag.': (
        'Free note on the invoice. Example: Thank you for your order.'
    ),
    'Auftragsnummer, oft aus der Auftragsbestätigung.': (
        'Sales order number, often from the order confirmation.'
    ),
    'Projektnummer oder -bezeichnung des Kunden.': (
        'Project number or name of the customer.'
    ),
    'Nummer des Vertrags, auf den sich die Rechnung bezieht.': (
        'Number of the contract the invoice refers to.'
    ),
    'Nummer des Lieferscheins. Beispiel: LS-4711.': (
        'Number of the delivery note. Example: LS-4711.'
    ),
    'Wareneingangsnummer des Kunden.': (
        'Goods receipt number of the customer.'
    ),
    'Vergabe- oder Losnummer bei öffentlichen Aufträgen.': (
        'Tender or lot number for public contracts.'
    ),
    'Kennung eines Objekts, z. B. Zählernummer oder Gebäude.': (
        'Identifier of an object, e.g. meter number or building.'
    ),
    'Kostenstelle oder Buchungskonto des Kunden.': (
        'Cost centre or accounting account of the customer.'
    ),
    'Name der Lieferanschrift, wenn sie von der Rechnungsanschrift abweicht.': (
        'Name of the delivery address, if it differs from the invoice address.'
    ),
    'Straße der Lieferanschrift.': (
        'Street of the delivery address.'
    ),
    'Nur wenn die Hausnummer eine eigene Spalte hat. Wird an die Lieferstraße gehängt.': (
        'Only if the house number has its own column. It is appended to the delivery street.'
    ),
    'Postleitzahl der Lieferanschrift.': (
        'Post code of the delivery address.'
    ),
    'Ort der Lieferanschrift.': (
        'City of the delivery address.'
    ),
    'Land der Lieferanschrift, z. B. DE.': (
        'Country of the delivery address, e.g. DE.'
    ),
    'Name des Zahlungsempfängers, nur wenn nicht du selbst, z. B. ein Factoring-Dienst.': (
        'Name of the payee, only if it is not you, e.g. a factoring service.'
    ),
    'Link (URL) auf eine Unterlage zur Rechnung.': (
        'Link (URL) to a supporting document for the invoice.'
    ),
    'Notiz zu einer Position. Beispiel: Lieferung KW 48.': (
        'Note on a line item. Example: delivery week 48.'
    ),
    'Lange Beschreibung des Artikels, zusätzlich zur Bezeichnung.': (
        'Long description of the item, in addition to the item name.'
    ),
    'Artikelnummer, die der Kunde für den Artikel verwendet.': (
        'Item number the customer uses for the item.'
    ),
    'GTIN oder EAN des Artikels. Beispiel: 4012345678901.': (
        'GTIN or EAN of the item. Example: 4012345678901.'
    ),
    'Warengruppe oder Klassifizierung, z. B. Zolltarifnummer.': (
        'Product group or classification, e.g. customs tariff number.'
    ),
    'Ursprungsland des Artikels als Code, z. B. DE.': (
        'Country of origin of the item as a code, e.g. DE.'
    ),
    'Name eines Artikelmerkmals. Beispiel: Farbe.': (
        'Name of an item attribute. Example: colour.'
    ),
    'Wert eines Artikelmerkmals. Beispiel: blau.': (
        'Value of an item attribute. Example: blue.'
    ),
    'Positionsnummer in der Bestellung des Kunden.': (
        "Line number in the customer's purchase order."
    ),
    'Kostenstelle oder Buchungskonto des Kunden für diese Zeile.': (
        'Cost centre or accounting account of the customer for this line.'
    ),
    'Beginn der Leistung dieser Zeile.': (
        'Start of the service for this line.'
    ),
    'Ende der Leistung dieser Zeile.': (
        'End of the service for this line.'
    ),
    'Zeichnungsnummer des Teils. Beispiel: Z-1001.': (
        'Drawing number of the part. Example: Z-1001.'
    ),
    'Änderungsindex der Zeichnung. Beispiel: B.': (
        'Revision index of the drawing. Example: B.'
    ),
    'Kennung eines Objekts für diese Zeile.': (
        'Identifier of an object for this line.'
    ),
    'Zuschlag auf die Zeile in Prozent.': (
        'Charge on the line in percent.'
    ),
    'Grund des Zuschlags der Zeile.': (
        'Reason for the line charge.'
    ),
    'Handelsregister- oder Registernummer des Kunden. Beispiel: HRB 12345.': (
        'Commercial register or registration number of the customer. Example: HRB 12345.'
    ),
    'Hinweis zur Steuer, z. B. Steuerschuldnerschaft des Leistungsempfängers.': (
        'Note on the VAT, e.g. reverse charge (the recipient owes the VAT).'
    ),
    'Zum Beispiel EUR, EURO, € oder USD – wird zu einem ISO-Code (EUR).': (
        'For example EUR, EURO, € or USD – becomes an ISO code (EUR).'
    ),
    'Umrechnungskurs bei Fremdwährung: 1 EUR = … Fremdwährung. Beispiel: 1,08.': (
        'Exchange rate for a foreign currency: 1 EUR = … foreign currency. Example: 1,08.'
    ),
    'Datum des Umrechnungskurses.': (
        'Date of the exchange rate.'
    ),
    'Umsatzsteuer der Rechnung in EUR, wenn die Rechnung in einer Fremdwährung ist.': (
        'VAT of the invoice in EUR, if the invoice is in a foreign currency.'
    ),
}
EN.update(_RC5_TOOLTIPS)
DYNAMISCH += tuple(_RC5_TOOLTIPS)

# 1.0.0-rc6 (t280u): Feldnamen nach den Begriffen der EN 16931 (Käufer/Verkäufer); Tooltips erklären in einfachen Worten
EN.update({
    "Kennung des Käufers (Kundennummer)": "Buyer identifier (customer number)",
    "Name des Käufers": "Buyer name",
    "Name des Käufers (Zeile 1)": "Buyer name (line 1)",
    "Name des Käufers (Zeile 2)": "Buyer name (line 2)",
    "Name des Käufers (Zeile 3)": "Buyer name (line 3)",
    "Käufer – Straße": "Buyer – street",
    "Käufer – Hausnummer": "Buyer – house number",
    "Käufer – Adresszusatz": "Buyer – address line 2",
    "Käufer – PLZ": "Buyer – postcode",
    "Käufer – Ort": "Buyer – city",
    "Käufer – Land": "Buyer – country",
    "Käufer – USt-IdNr.": "Buyer – VAT ID",
    "Käufer – Handelsregister / Registernummer": "Buyer – trade register / registration no.",
    "Elektronische Adresse des Käufers": "Buyer electronic address",
    "IBAN des Käufers (Lastschrift)": "Buyer IBAN (direct debit)",
    "Buchungsreferenz des Käufers (Kostenstelle)": "Buyer accounting reference (cost centre)",
    "Artikelnummer des Käufers": "Buyer's item number",
    "Artikelnummer des Verkäufers": "Seller's item number",
    "Kopf / Käufer / Beleg": "Header / buyer / document",
    "Käufer: Kundennummer (freiwillig)": "Buyer: customer number (optional)",
    "Straße des Käufers": "Buyer street",
    "Adresszusatz des Käufers": "Buyer address line 2",
    "PLZ des Käufers": "Buyer postcode",
    "Ort des Käufers": "Buyer city",
    "Land des Käufers": "Buyer country",
    "USt-IdNr. des Käufers": "Buyer VAT ID",
    "Registernummer des Käufers": "Buyer registration number",
    "Ansprechpartner des Käufers": "Buyer contact person",
    "Telefon des Käufers": "Buyer phone",
    "E-Mail des Käufers": "Buyer e-mail",
    "Anschrift des Käufers": "Buyer address",
    "Name des Käufers (gekürzt)": "Buyer name (shortened)",
    "Eine CSV-Vorlage im Standardformat speichern (UTF-8 mit BOM, Semikolon). Absender muss gepflegt sein; der Name des Käufers steht in der CSV.": "Save a CSV template in the standard format (UTF-8 with BOM, semicolon). The sender must be maintained; the buyer name is in the CSV.",
    "Ist der Schalter an, bekommt jede Rechnung, deren Käufer (Name oder Kundennummer) in der Liste steht, zusätzlich zum ZUGFeRD-PDF eine XRechnung (CII). Die Leitweg-ID (BT-10) ist optional und wird gesetzt, wenn die Datei keine mitbringt. Lokal prüft Fakturafalter mit KoSIT.": "If the switch is on, every invoice whose buyer (name or customer number) is in the list also gets an XRechnung (CII) besides the ZUGFeRD PDF. The routing ID (BT-10) is optional and is set if the file does not provide one. Fakturafalter checks locally with KoSIT.",
    "Der Kunde, an den die Rechnung geht: Name oder Firma in der Anschrift, erste Zeile. In Exporten oft Kunde1 oder Kundenbezeichnung 1.": "The customer the invoice goes to: name or company in the address, first line. Exports often call it Kunde1 or Kundenbezeichnung 1.",
    "Weitere Namenszeile des Kunden, z. B. Abteilung oder z. Hd. Nicht die Straße.": "Another name line of the customer, e.g. department or attn. Not the street.",
    "Dritte Namenszeile des Kunden. Nicht die Straße.": "Third name line of the customer. Not the street.",
    "Deine eigene Artikel- oder Leistungsnummer (du bist der Verkäufer), z. B. ART-1042.": "Your own item or service number (you are the seller), e.g. ART-1042.",
    "Artikelnummer, die der Kunde für den Artikel verwendet (BT-156). Deine eigene ist „Artikelnummer des Verkäufers“.": "The buyer's own item number for the item (BT-156). Your own is “Seller's item number”.",
})

# ab 1.0.0-rc7: Rechnungsnummer aus dem Dateinamen
_RC7_NUMMER = {
    "aus dem Dateinamen": "from the file name",
    "Keine Rechnungsnummer zugeordnet – der Dateiname wird verwendet: {nummer}. Jede Datei muss dann genau eine "
    "Rechnung enthalten.": "No invoice number assigned – the file name is used: {nummer}. Each file must then "
    "contain exactly one invoice.",
}
EN.update(_RC7_NUMMER)
DYNAMISCH += tuple(_RC7_NUMMER)
