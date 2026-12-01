# Fakturafalter – Details

Die kurze Übersicht mit Bildern steht in der [README](../README.md).
Die Anleitung für den Alltag (CSV und XML zuerst, Nur PDF weiter unten) steht im [Handbuch](handbuch.md).

Alle Beispieldaten in `beispiele/` sind erfunden.

## Installation (Entwicklung)
    python -m venv .venv && .venv/bin/pip install -e .[gui,test]

## Nutzung
    fakturafalter                        # Oberfläche (Standard, falls PySide6 installiert)
    fakturafalter --minimiert            # Oberfläche, startet im Tray / minimiert
    fakturafalter --headless             # ohne Oberfläche: Eingangsordner überwachen
    fakturafalter --einmal               # Eingang einmal abarbeiten und beenden
    fakturafalter -c beispiele/konfiguration.yaml --einmal
    fakturafalter --einmal --ohne-pruefung       # ohne Prüfung nach Erstellung (nur dieser Aufruf)
    fakturafalter --pruefe datei.pdf datei.xml   # vorhandene Dateien lokal prüfen

Ohne `--config` wird gesucht: `./konfiguration.yaml`, dann der portable Ordner neben
dem Programm, dann der Benutzerordner (beim ersten Start mit Beispielwerten angelegt).

Ein **Arbeitsordner**, die Unterordner legt Fakturafalter selbst an: `Eingang` → `Ausgang` (nur fertige
Ergebnisse), Quellen nach `Erledigt`, `Pruefen` (Abweichung CSV ↔ Druck-PDF, Freigabe/Verwerfen in der
Oberfläche; `Pruefen/Anlernen` = PDFs, die auf den Anlern-Assistenten warten) oder `Fehler`, dazu `Protokoll`
(`protokoll.tsv`, ab 0.9.6).
Wer Ordner getrennt braucht (z. B. Ausgang auf einem Netzlaufwerk): Einstellungen → Ordner →
„Ordner einzeln festlegen“. Ältere Konfigurationen mit einzelnen Ordnern laufen unverändert weiter.

## Ausgang, Protokoll und Dateihandling (ab 0.9.6)

Der Ausgang ist eine reine Postbox: Dein Archiv- oder DMS-Programm oder du selbst darf ihn jederzeit leeren.

- **Erzeugen und Prüfen** geschehen in einem eigenen Ordner im System-Temp (`fakturafalter-…`), der danach sofort
  gelöscht wird. Erst die fertige, geprüfte Datei kommt in den Ausgang – je Datei atomar (Umbenennen), die
  XRechnung-XML vor der PDF. Liegt der Ausgang auf einem anderen Laufwerk als der Temp-Ordner, geht der
  Zwischenschritt über den Ordner `Protokoll`; nur wenn auch das nicht auf dem Laufwerk des Ausgangs liegt, entsteht
  für Sekundenbruchteile eine versteckte `.<name>.part` im Ausgang. Ungültige Rechnungen gehen direkt nach
  `Fehler`. Fehlen die Prüfwerkzeuge, wird wie bisher „nicht geprüft“ ausgegeben.
- **Protokoll:** `protokoll.tsv` liegt im sichtbaren Ordner `Protokoll` im Arbeitsordner (bei einzeln gewählten
  Ordnern neben dem Eingang); ein anderer Ort lässt sich unter Einstellungen → Ordner → Protokollordner wählen
  (`protokoll_ordner`). Es ist die Grundlage der Doppelprüfung und der Lückenwarnung. Jede abgelegte Rechnung
  wird sofort eingetragen, nicht erst am Ende des Laufs. Vor dem Lauf prüft Fakturafalter, ob der Ordner
  beschreibbar ist. Ist `protokoll.tsv` gerade gesperrt (z. B. in Excel geöffnet), gehen die Zeilen in
  `protokoll-nachtrag.tsv` und werden beim nächsten Lauf übernommen; geht auch das nicht, stehen sie in der
  Logdatei. Die Verarbeitung hält dafür nie an.
- **Protokoll fehlt:** Gibt es offenbar frühere Läufe (Dateien in Ausgang/Erledigt), aber kein Protokoll, kommt
  ein Hinweis in Oberfläche und Log; ein neues Protokoll wird angelegt. Es gibt keinen Halt.
- Ein altes `protokoll.tsv` im Ausgang (bis 0.9.5) wird **nicht** übernommen und nicht mehr gelesen. Wer die
  bisherigen Nummern für die Doppelprüfung behalten will, kopiert es von Hand in den Ordner `Protokoll`, bevor der
  erste Lauf mit 0.9.6 startet.
- **XRechnung-Zusatzdatei** (Einstellungen → Ausgabe, `optionen.xrechnung_ablage`): neben der PDF im Ausgang
  (Standard, wie bisher), im Unterordner `Ausgang/XRechnung` oder keine (`optionen.xrechnung_zusatz: false`).
- **Hinweis „Es gibt keinen Kundenstamm mehr“** (ab 1.0.0-rc6 nur einmal): Er erscheint beim Start, wenn
  „XRechnung zusätzlich erzeugen“ an und die XRechnung-Liste leer ist. Nach der Anzeige schreibt die App
  `optionen.kundenstamm_hinweis_gesehen: true` in die Konfiguration; der Schalter selbst bleibt unverändert.

## Updateprüfung (ab 0.9.6)

Einziger Netzzugriff der App: ein GET auf `https://api.github.com/repos/deciderino/fakturafalter/releases`,
gesendet wird nur der nötige User-Agent `Fakturafalter/<Version>` – keine Rechnungsdaten, keine Kennung. Kurzer
Timeout (4 s), immer im Hintergrund; ohne Netz still (nur ein Debug-Eintrag im Log). Bei einer neueren Version
erscheint ein Hinweis mit Link zur Release-Seite, heruntergeladen wird nichts. Einstellungen → Allgemein →
Updates: „Beim Start nach Updates suchen“ (`optionen.updatepruefung`, Standard an), „Pre-Releases einbeziehen“
(`optionen.updates_vorab`, Standard aus), Knopf „Jetzt prüfen“. Im Hintergrundmodus (`--headless`) gibt es nur
eine Logzeile; `--einmal`/`--dateien` prüfen nicht.

## Eingabevarianten

Der empfohlene Weg ist **CSV** oder **XML**. **Nur PDF** bleibt unterstützt, ist aber nicht empfohlen
(Erkennung kann fehlgehen, Kontrolle nötig); siehe [Handbuch](handbuch.md#nur-pdf).

| Eingangsformat (Einstellungen → Eingang & Vorlagen) | Was im Eingang liegt | Schritte der Verarbeitung |
|---|---|---|
| **CSV** | CSV/Text-Export | Lesen → Einlesen (CSV) → XML erzeugen → Sichtseite neu → Prüfen → Ablegen |
| **XML (ZUGFeRD / XRechnung)** | ZUGFeRD- oder XRechnung-XML (CII oder UBL) | Lesen → Einlesen (XML) → XML übernehmen → Sichtseite neu → Prüfen → Ablegen |
| **CSV oder XML plus Haken „Zusätzlich das PDF der Rechnung verwenden“** | Datendatei und Druck-PDF | Original-PDF als Sichtseite, sonst wie CSV bzw. XML |
| **Nur PDF** (unterstützt, nicht empfohlen) | Druck-PDF mit Textebene | Lesen → Erkennen → XML erzeugen → PDF/A → Prüfen → Ablegen |

Ohne den Haken (Standard bei CSV/XML) wird die Sichtseite aus den Daten neu gebaut
(Standardlayout oder die Vorlage unter Absender → „Layout gestalten…“). Die Überwachung
verarbeitet die CSV bzw. XML sofort. Liegt trotzdem ein PDF mit gleichem Dateinamen daneben,
wird es nicht als Sichtseite genommen und nicht als eigene Nur-PDF-Rechnung gelesen;
es wandert mit der Datendatei nach `Erledigt`. Ein PDF ohne passende Datendatei landet
mit Begründung im Fehlerordner.

Mit Haken startet die Verarbeitung erst, wenn PDF und CSV bzw. XML mit gleichem Namen im
Eingang liegen. Bis dahin zeigt die Karte „Zu tun“ z. B. „R-123.pdf wartet auf die passende CSV“.
Kommt die zweite Datei nicht, geht die erste nach `optionen.gegenstueck_minuten` (Standard 10)
allein in den Lauf (Paarung über die Rechnungsnummer). 0 = nicht warten.

Ältere Konfigurationen mit `modus: pdf_csv` bzw. `pdf_xml` werden als CSV bzw. XML mit
gesetztem Haken geladen; die bisherige Wartezeit bleibt. Beim Speichern schreibt Fakturafalter
`modus: csv` oder `modus: xml` und `optionen.pdf_verwenden`.

## Hauptfenster und Fortschritt

Das Hauptfenster beantwortet drei Fragen: Läuft es? Muss ich etwas tun? Wie viele heute? Technische Details stehen
in der Logdatei, nicht in der Oberfläche.

- **Fortschritt:** Während einer Verarbeitung erscheint über der Statusleiste ein eigener Bereich mit Textzeile
  (z. B. „Rechnung 3 von 12 · Prüfen (KoSIT) · RE-2026-0042.pdf“, bei einer einzelnen Datei ohne „1 von 1“),
  einem ruhigen Balken (Rechnungen × 6 Schritte, ohne Animation) und den sechs Schritten mit Symbol: Haken =
  erledigt, volle Scheibe = läuft, leere Scheibe = steht aus. Die Prüfung läuft für alle Rechnungen eines Stapels
  in einer Java-Laufzeit; dann steht dort „12 Rechnungen · Prüfen (veraPDF)“ bzw. „(KoSIT)“.
- Solange verarbeitet wird, ist „Jetzt einlesen“ ausgegraut und die Statuskarte zeigt „Verarbeitung läuft“; im
  Leerlauf ist der Bereich ausgeblendet und links in der Statusleiste steht „Bereit“.
- Scheitert eine Datei, nennt ein kurzer Hinweis über dem Balken die Datei („liegt im Ordner Fehler“); der Lauf
  geht mit der nächsten weiter.
- Am Ende: reiner Erfolg → kein Toast, nur der Zähler „Heute: n erstellt“ steigt. Mit Prüffällen → Toast
  „12 verarbeitet, 1 prüfen“ mit Knopf „Prüfen“. Mit Fehlern → ein zusammengefasster Toast.
- **Starthinweis:** Beim Start steht oben eine Karte „Ohne Gewährleistung und ohne Support“ (Apache-2.0
  Abschnitt 7 und 8). „Schließen“ blendet sie bis zum nächsten Start aus, „Nicht mehr anzeigen“ für immer
  (`oberflaeche.starthinweis_aus`).

## Datenschutz und Logs

Rechnungsdaten werden nur lokal verarbeitet; einziger Netzzugriff ist die abschaltbare Updateprüfung (siehe oben). Die Logdatei liegt im Ordner `logs/` neben der Konfiguration
(1 MB × 5 Dateien). Einstellungen → Allgemein → Datenschutz → **„Logs anonymisieren“**
(`optionen.logs_anonymisieren`, Standard aus) ersetzt in allen Log-Ausgaben Namen, Anschriften (Straße, PLZ Ort,
Postfach), IBAN, USt-IdNr., E-Mail-Adressen und Beträge durch Platzhalter wie `[Name]`, `[IBAN]` oder `[Betrag]`.
Die eigenen Stammdaten und die Käufer eines Laufs werden zusätzlich wörtlich maskiert. Das gilt ab dem Einschalten;
ältere Zeilen bleiben, wie sie sind. Die Tabellen-Diagnose der Erkennung (nur Wortformen wie `Aaaa 99,99`) bleibt
unverändert. `protokoll.tsv` im Ordner `Protokoll` ist keine Logdatei und bleibt vollständig.

## Einrichtung und Anlernen

Beim ersten Start führt ein Assistent in vier Schritten durch die Einrichtung: **Ordner** → **Absender**
(eintippen, aus einer Datei importieren oder aus einer Rechnung übernehmen) → **Rechnungen anlernen** →
**Fertig**. „Später einrichten“ ist jederzeit möglich; das Hauptfenster zeigt dann, was noch fehlt.

Zwei Arbeitsweisen (Einstellungen → Vorlagen & Anlernen):

- **Nur PDF** – die Rechnungen kommen als Druck-PDF. Unbekannte Layouts landen in der Anlern-Warteschlange;
  der **Anlern-Assistent** zeigt das PDF, schlägt Absender, Rechnungsdaten und Positionen vor, du bestätigst
  mit „Passt“ oder klickst den richtigen Wert im PDF an. Der Absender gehört zur Vorlage (mehrere Absender
  möglich) und wird aus dem Druck erkannt oder aus einer CSV importiert. Bei einem neuen Layout eines bekannten
  Absenders wählst du den Absender in Schritt 2 einfach aus. Im ersten Schritt **„Bereiche festlegen“** ziehst du
  auf Wunsch Rahmen um Anschrift, Rechnungskopf, Positionstabelle, Summen und Zahlungsbedingungen (gilt auf
  allen, der ersten oder der letzten Seite); diese Angaben werden dann nur noch dort gelesen (Einstellungen →
  Absender → „Bereiche bearbeiten…“). Werte über mehrere Wörter oder Zeilen holst du mit
  **„Bereich ziehen“**, die ganze Käuferanschrift mit **„Anschrift als Block“** (Rahmen ziehen oder Zeilen mit
  Strg+Klick; wird in Name, Adresszusatz, Straße, PLZ und Ort zerlegt). Sitzt eine Spaltenlinie der
  Positionstabelle falsch, ziehst du sie im PDF an die richtige Stelle. Klappt die automatische Spaltenerkennung
  nicht, legst du die Spalten mit **„Spalte hinzufügen“** einzeln fest: Rahmen über eine Spalte ziehen
  (Überschrift bis letzte Position) und die Bedeutung wählen (Menge, Einheit, Bezeichnung, Einzelpreis,
  Preiseinheit, Betrag, Artikelnr. oder ignorieren; ab 1.0.0-rc4 auch Rabatt Betrag, Rabatt in %, Rabattgrund,
  Zuschlag Betrag, Zuschlag in %, Zuschlaggrund, Bestellposition (BT-132), Artikelnummer des Käufers (BT-156),
  GTIN / EAN (BT-157) und Herkunftsland (BT-159), alle freiwillig). Ab 1.0.0-rc5 lassen sich im Summenblock auch die USt-Zeilen je
  Steuersatz sowie Abzug und Zuschlag auf die ganze Rechnung mit einem Rahmen festlegen (siehe
  [PDF-Erkennung](#pdf-erkennung)). Die Rahmen bleiben farbig sichtbar, lassen sich verschieben,
  in der Breite ändern und entfernen und werden mit der Vorlage gespeichert. Werden trotzdem keine Positionen
  erkannt, kopiert **„Diagnose kopieren“** eine Beschreibung der Tabelle ohne Rechnungstext (nur Lage der
  Wörter und Zeichenmuster wie `9.999,99`) in die Zwischenablage – zum Weitergeben an den Support.
- **PDF + CSV** – die CSV ist die Quelle, das PDF dient zur Gegenprüfung und trainiert die Vorlage mit. Ein
  Assistent (Datei → Format → Vorschau → Probe → Fertig) erkennt Trennzeichen, Zeichensatz und Dezimalzeichen und
  schlägt je Spalte vor, wofür sie steht; das Ergebnis ist ein normales CSV-Profil ([csv-format.md](csv-format.md)).
  Ab 1.0.0-rc4 stehen 28 weitere Felder der EN 16931 in der eingeklappten Gruppe „Weitere Felder“ (z. B.
  Fälligkeitsdatum BT-9, Rundungsbetrag BT-114); elf davon gibt es im PDF-Anlernen unter „Weiteres Feld
  hinzufügen …“. Feste Verkäuferangaben (Handelsname, Kennung, weitere rechtliche Angaben, Schema der
  elektronischen Adresse, Region, Adresszeile 3) stehen in der YAML-Datei (Block `absender` oder `verkaeufer`).
  Ab 1.0.0-rc6 steht die Gruppe „Pflichtangaben“ oben in der Feldliste, die übrigen Gruppen folgen aufsteigend
  nach BT-Nummer; die Feldnamen folgen der EN 16931 (Käufer/Verkäufer, z. B. „Name des Käufers“). Bei „Spalten je
  Block“ zeigt eine schmale Spalte rechts, welche Pflichtangaben zugeordnet sind (✓), fehlen (!) oder optional
  sind (○). Das Fenster lässt sich auf 1024 × 640 verkleinern; jede Seite rollt.
- **PDF + XML** – die Software legt zu jeder PDF eine ZUGFeRD/Factur-X- oder XRechnung-XML (CII oder UBL) mit
  gleichem Namen ab; feste Zuordnung nach EN 16931, nichts einzurichten. Andere XML-Formate (z. B. DATEV,
  Lexware) werden nicht gelesen.

Jede Vorlage hat in den Einstellungen eine Karte mit Fortschritt („3 von 5 ohne Korrektur“). Nach 5 Rechnungen
in Folge ohne Korrektur lässt sich **„Automatisch, ohne Nachfrage“** einschalten: Ab dann reicht das PDF allein.
Pflichtangaben- und Summenprüfung laufen trotzdem bei jeder Rechnung.

Testdaten zum Ausprobieren (erfundener Industrie-Großhändler, mit und ohne CSV):
[beispiele/industrie/](../beispiele/industrie/README.md).

## Prüfung nach Erstellung

Jede erzeugte E-Rechnung wird sofort lokal geprüft (Einstellung „Nach Erstellung prüfen“,
`optionen.nach_erstellung_pruefen`, Standard an). Keine Online-Dienste, keine Downloads zur Laufzeit.

- **Mustang** (mit veraPDF): PDF/A-3 und ZUGFeRD-Aufbau. Gültig nur, wenn veraPDF die Datei als PDF/A-konform
  meldet (`isCompliant=true`); fehlt diese Angabe, gilt die Rechnung als „nicht geprüft“.
- **KoSIT-Validator** mit XRechnung-Konfiguration: Rechnungsdaten nach EN 16931 (Schematron),
  für die eingebettete `factur-x.xml` und eine eventuelle XRechnung.
- **Gültig** → bleibt im `Ausgang`. **Ungültig** → Ausgaben und Quellen nach `Fehler`, mit deutschem
  Fehlerbericht (Regel, Kurzbeschreibung, „Was tun“); der technische Prüfbericht steht im Log.
- Kann die Prüfung technisch nicht laufen, wird die Rechnung trotzdem ausgegeben, Status „nicht geprüft“.
- Prüfstatus: Spalte 8 in `protokoll.tsv`, Prüfansicht der Oberfläche und Statusleiste.
- Ein Java-Prozess pro Stapel (nicht pro Rechnung).

Die fertigen Pakete bringen alles mit (Ordner `werkzeuge/`: Java-Laufzeit, Mustang, KoSIT,
Konfiguration). Gesucht wird in `$FAKTURAFALTER_WERKZEUGE`, `werkzeuge/` neben dem Programm, dann
`werkzeuge/` im Arbeitsverzeichnis; Java über `$FAKTURAFALTER_JAVA`, `werkzeuge/jre*/`, dann PATH.
In der Entwicklung: `packaging/werkzeuge.sh werkzeuge linux` (siehe packaging/README.md).

Welche CSV erwartet wird und welche Spalten mindestens nötig sind: [csv-format.md](csv-format.md). Die Exportspezifikation für die Warenwirtschaft (ERP), das eingebaute Standardprofil und strukturiertes Skonto: [csv-standard.md](csv-standard.md) (ab 0.9.9).

## Layouteditor (Sichtteil gestalten)

Einstellungen → Absender → **„Layout gestalten…“** öffnet den Layouteditor für das gewählte Absender-Profil
(links die Bausteine, Mitte die Seite mit Beispieldaten, rechts die Eigenschaften in mm).
Er gestaltet den sichtbaren Teil der **erzeugten** ZUGFeRD-PDF; die XML bleibt unverändert. Er gilt immer dann,
wenn der Sichtteil neu aufgebaut wird: CSV/XML ohne Druck oder Einstellungen → Ausgabe → Sichtbild
„Immer neu erzeugen“. Mit „Original-Druck verwenden“ bleibt der Druck der Warenwirtschaft sichtbar.

- Bausteine Logo, Absender, Empfängeranschrift, Rechnungskopf, Positionstabelle, Summenblock, Zahlung/Bank,
  Hinweise und Fußzeile mit der Maus verschieben, an Kanten und Ecken in der Größe ändern (Raster 5 mm,
  Einrasten an/aus, Pfeiltasten 1 mm, mit Umschalt 5 mm). Rechts: X/Y/Breite/Höhe in mm, Schriftgröße, Ausrichtung.
- Pflichtangaben nach § 14 Abs. 4 UStG (Absender, Empfänger, Rechnungskopf, Positionen, Summen mit Steuer,
  Fußzeile mit USt-IdNr./Steuernummer) haben ein Schloss: nicht ausblendbar, dürfen sich nicht überlappen und
  liegen immer über allem anderen. Freiwillig: Logo, Zahlung/Bank (ausgeblendet steht ein vereinbartes Skonto
  trotzdem im Summenblock, Nr. 7), Hinweise.
- Eigene Felder: Text- und Bildfelder (PNG/JPEG) hinzufügen und löschen – nur Gestaltung, nicht in der XML.
  Freiwillige Bausteine und eigene Felder lassen sich mit „Ebene nach vorn/hinten“ stapeln.
- Briefpapier-PDF als Hintergrund, getrennt für Seite 1 und Folgeseiten. Beim Laden wird es geprüft (Schriften
  eingebettet, keine CMYK-/Sonderfarben, keine Formulare; mit Prüfwerkzeugen zusätzlich veraPDF an einer
  Probe-Rechnung). Nicht taugliches Briefpapier wird als Bild (sRGB) übernommen, nicht umwandelbares abgelehnt;
  Ergebnis als Hinweis, Details im Log.
- Lange Werte im Rechnungskopf (z. B. eine lange Bestellnummer) brechen um, statt abgeschnitten zu werden; das
  gilt auch für das Standardlayout ohne eigene Vorlage.
- Positionstabelle (ab 0.9.5, Standardlayout und Layouteditor gleich): Pos, Bezeichnung (ab L + 10 mm, 76 mm breit),
  Menge, Einh., Einzelpreis, Gesamt, USt. Unterzeilen in 7,5 pt unter der Bezeichnung, nur wenn gefüllt:
  (a) grau Art.-Nr. BT-155, Ihre Art.-Nr. BT-156, „Zeichnungs-Nr. X, Index Y“ (Merkmale BT-160/161 „Zeichnungsnummer“/
  „Index“), GTIN BT-157; (b) Beschreibung BT-154, übrige Merkmale „Name: Wert“, Ursprungsland BT-159; (c) Bestellpos.
  BT-132, Kostenstelle BT-133, Objekt BT-128, Leistungszeitraum BT-134/135; (d) Hinweis BT-127; (e) Listenpreis/
  Nachlass, Rabatt/Zuschlag. Beschriftungen DE/EN nach Rechnungssprache. Zeilenhöhe = Bezeichnung + Unterzeilen,
  der Seitenumbruch rechnet damit. BT-158, BT-151 und BT-121 nur im XML. Die Preiseinheit bleibt in der Preiszelle.
- Die Positionstabelle bricht auf Folgeseiten um (Tabellenkopf wiederholt, Übertrag unten und oben), Folgeseiten
  haben ein eigenes Layout. Die Vorschau nutzt denselben Renderer wie die Ausgabe, mit fiktiven Beispieldaten.
- Gespeichert wird als Block `layout:` in der Konfiguration (beim aktiven Absender oben, bei gemerkten Absendern
  in `absender_profile`), Bilder und Briefpapier liegen im Ordner `layout/` daneben. Ohne Block gilt das bisherige
  Layout unverändert; „Zurücksetzen auf Standard“ entfernt den Block. Beispiel: [beispiele/layout/](../beispiele/layout/).

## Bemerkung zur Rechnung im PDF (ab 1.0.0-rc7)

`sicht.bemerkungen_fuer_sicht(r)`: die Bemerkungen (BG-1, BT-22) aus `Rechnung.bemerkungen` im Wortlaut der XML,
je Bemerkung ein Absatz, Reihenfolge wie in der XML, gleiche Texte einmal. Weggelassen wird: Code `REG`
(Registerangaben stehen in der Fußzeile), Zeilen der Form `#…#` (z. B. `#SKONTO#`), der Umrechnungskurs bei
Fremdwährung (steht unter den Summen), Texte, die wörtlich als Steuerhinweis oder Zahlungsbedingung gedruckt sind,
und Zeilen, die im normalen CSV-Aufbau schon als Text über einer Position stehen (`zeilen_davor`). Kein Vorsatz
(„Bemerkung:“), kein Schalter; die XML bleibt unverändert.
- Standardlayout: zwischen Titel und Tabellenkopf, volle Breite (170 mm), 9 pt. Was unten nicht mehr passt, steht
  oben auf der nächsten Seite, danach der Tabellenkopf.
- Layouteditor: oben im Rahmen der Positionstabelle auf Seite 1, die Tabelle rückt nach unten (kein eigener
  Baustein). Eine sehr lange Bemerkung läuft oben im Tabellenrahmen der Folgeseite weiter (neu umbrochen auf deren
  Breite); eine Seite nur mit Bemerkung hat keinen Tabellenkopf und keinen Übertrag. Setzt ein sichtbares Textfeld
  auf Seite 1 die Bemerkung schon über einen Platzhalter ein (z. B. `{Bemerkung}`), entfällt der Bereich
  (`sicht_layout.bemerkung_im_textfeld`).
- Mit „Original-Druck verwenden“ bleibt der Druck unverändert.

## Rechnungsnummer aus dem Dateinamen (ab 1.0.0-rc7)

`adapter_csv.nummer_aus_dateiname(profil)`: kein BT-1 in `felder`, `bloecke` oder `saetze` und kein
`aufbau.rechnung_schluessel` (außer `fortlaufend`) → BT-1 = `Path.stem`, NFC, getrimmt, sonst unverändert
(KoSIT 1.6.3/XRechnung 3.0.2 kennen für BT-1 nur BR-02 „nicht leer“ und CII-DT-001; Umlaute, Leerzeichen,
Sonderzeichen und 300 Zeichen wurden offline ohne Meldung angenommen). Herkunft `dateiname:<Datei>`, Info-Hinweis an
BT-1. Mehr als eine Rechnung in der Datei → `ProfilFehler` (Dateifehler, nichts erzeugt). Abweichende Kopfwerte
bekommen den Zusatz „stehen mehrere Rechnungen in der Datei?“. Doppelte: unverändert (`nummer_einmalig`, Ausgabe
existiert → „prüfen“; gleicher Stamm im Lauf → Fehler). Nummernkreis-Regeln gelten unverändert. Assistent:
`fehlende_pflicht` ohne BT-1 (`MIT_ERSATZ`), Pflichtspalte „✓ aus dem Dateinamen“, Hinweiszeile.
*nicht unterstützt:* PDF/XML-Eingang, eingebautes Standardprofil.

## Rechnungsnummer und Dateiname (ab 0.9.5)

`optionen.nummernkreise.{rechnung,gutschrift}` mit `pruefmuster`, `luecken_warnen`, `dateiname`,
`dateiname_xrechnung` (alles optional; Oberfläche: Einstellungen → Ausgabe). Belegart 381 nutzt den Kreis
`gutschrift`, alle anderen `rechnung`. Ohne Block: `<Nummer>_zugferd.pdf` / `<Nummer>_xrechnung.xml`, keine
Formatprüfung – wie bisher.

- Prüfmuster → Pflichtregel `nummer_muster` (Stufe „prüfen“ an BT-1). Ungültiges Muster ebenfalls „prüfen“.
- Lückenwarnung (Stufe „warnung“): Vorgänger = größte bekannte Nummer desselben Kreises aus `protokoll.tsv` und
  dem laufenden Stapel; der letzte `#`-Block ist der Zähler, alles andere (Jahr, Präfix) der Kreis.
- Ohne Dateinamen-Muster: `<Nummer>_zugferd.pdf`; ab 1.0.0-rc7 auch hier Umlaute umschreiben (ä → ae, ß → ss,
  é → e), danach alles außer `A–Z a–z 0–9 . _ -` → `_`.
- Dateiname: Platzhalterwerte werden bereinigt (Umlaute umschreiben, nur `A–Z a–z 0–9 . _ -`), wörtliche Teile
  dürfen `\ / : * ? " < > | , ;` nicht enthalten, reservierte Windows-Namen (CON, NUL …) bekommen ein `_`
  vorangestellt, Stamm höchstens 180 Zeichen. Existiert die Datei im Ausgang schon: „Zu prüfen“, nichts wird
  überschrieben.

## PDF-Erkennung

Die CSV bleibt die Quelle. Das Druck-PDF dient als zweite Quelle (Profil-Abschnitt `pdf_erkennung`,
in der Oberfläche unter Einstellungen → Vorlagen & Anlernen):

- **Gegenprüfung** (an): Rechnungsnummer, Rechnungsdatum, Leistungsdatum/-zeitraum, USt-IdNr./Steuernummer,
  IBAN, Netto/USt/Brutto und Steuersätze werden im Druck gesucht. Weicht ein Wert ab (ab 1.0.0-rc3 exakt, ohne Toleranz),
  geht die Rechnung nach `Prüfen` – mit Feld, CSV-Wert und Druck-Wert.
- **Anlernen** (an): Aus jedem Paar CSV + PDF ohne Abweichung lernt Fakturafalter das Layout als lesbare
  YAML-Vorlage in `angelernt/` neben dem Profil (Fingerabdruck, Fundstellen, Trefferquote). Ohne KI,
  deterministisch, mit pdfplumber.
- **Nur PDF** (aus, in der Oberfläche „Automatisch, ohne Nachfrage“): Erst wenn eine Vorlage `nur_pdf_ab`
  Rechnungen in Folge (Standard 5) vollständig getroffen hat, darf ein PDF ohne CSV verarbeitet werden. Auch dann laufen Pflichtangaben- und Summenprüfung.
  Ab 1.0.0-rc4 gilt im Nur-PDF: Ein im Druck gelesener Betrag wird nie durch einen zu den Positionen passenden
  Wert ersetzt; passt er nicht, geht die Rechnung nach `Prüfen`. Fehlt die Umsatzsteuer im Druck, rechnet die App
  sie nicht (anders als bei CSV und Excel), sondern die Rechnung geht nach `Prüfen`.
- **Layout-Kontrolle** (ab 1.0.0-rc4, keine Einstellung): Beim Anlernen merkt sich die Vorlage den Belegtitel und
  die Zahlungswörter ohne Rahmen (Block `layout_kontrolle` in der Vorlage). Trägt ein Druck im Nur-PDF einen
  anderen Titel (Korrektur, Storno, Berichtigung, Gutschrift, Abschlag, Teil- oder Schlussrechnung, Proforma),
  einen Abzug ohne Rahmen („Anzahlung“, „bereits gezahlt“, „Zuschlag“, „Rundung“) oder einen gedruckten Betrag,
  der nicht zur Rechnung passt, geht er nach `Prüfen`. Die Belegart wird dabei nicht geraten.
- **Summenblock** (ab 1.0.0-rc5, freiwillig): Im Anlern-Assistenten gibt es unter „Weiteres Feld hinzufügen …“
  die Gruppe „Summenblock“ mit **USt-Zeilen je Steuersatz** (BG-23), **Abzug auf die ganze Rechnung** (BG-20) und
  **Zuschlag auf die ganze Rechnung** (BG-21). Sie werden nur über einen Rahmen gelernt (in der Vorlage unter
  `felder` mit `typ: steuerzeilen`, `abschlag` bzw. `zuschlag`). Die USt-Zeilen (je Satz 1 Betrag = USt, 2 = Netto
  und USt, 3 = Netto, USt und Brutto) werden zum Steuerblock der Quelle und je Satz exakt geprüft. Jede Abzugs-
  oder Zuschlagszeile mit Betrag wird ein `AllowanceCharge` auf Belegebene mit Grund (Text der Zeile), Betrag und
  Steuersatz; Grund-Code 95 bei „Rabatt“/„Nachlass“, FC bei Fracht. Ein Prozentwert gilt nur mit Steuerwort
  („USt“, „MwSt“, „Umsatzsteuer“, „VAT“) als Steuersatz, sonst gehört er zum Grund; BT-94 (Prozent) wird nicht
  geschrieben. Bei mehreren Steuersätzen wird nie anteilig verteilt: Der Satz kommt aus der Zeile, aus dem
  einzigen Satz der Rechnung oder aus dem Netto je Satz der USt-Zeilen (genau eine Gruppe weicht um genau den
  Betrag ab), sonst geht die Rechnung nach `Prüfen`. Ohne diese Felder bleibt alles wie in rc4; ein Abzug im Druck
  ohne Rahmen geht weiter nach `Prüfen`.
- **Was gut gelesen wird:** klare Spalten, eine Zeile je Position, gleichmäßige Zeilen und ein Summenblock, in
  dem jede Angabe eine eigene Zeile mit Bezeichnung und Betrag hat (siehe
  [Handbuch, Nur PDF](handbuch.md#wann-nur-pdf-gut-funktioniert)).

```yaml
pdf_erkennung:
  gegenpruefung: true
  felder: [BT-1, BT-2, BT-72, BG-14, BT-31, BT-32, BT-84, BT-109, BT-110, BT-112, BT-119]
  anlernen: true
  nur_pdf: false
  nur_pdf_ab: 5
```

Ein Eintrag `toleranz` aus älteren Profilen wird ab 1.0.0-rc3 nicht mehr beachtet: Geldbeträge werden immer
exakt verglichen.

Beispiele mit sechs erfundenen Verkäufern und Layouts: [beispiele/pdf-erkennung/](../beispiele/pdf-erkennung/).

## Fertige Pakete

Linux-AppImage und portables Windows-ZIP (jeweils mit Java-Laufzeit und Prüfwerkzeugen) werden mit den Skripten in
`packaging/` gebaut, siehe [packaging/README.md](../packaging/README.md).

## Tests
    QT_QPA_PLATFORM=offscreen .venv/bin/pytest -q
    FAKTURAFALTER_WERKZEUGE=$PWD/werkzeuge QT_QPA_PLATFORM=offscreen .venv/bin/pytest -q   # inkl. echter Prüfung
