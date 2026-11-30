<p align="center">
  <img src="src/fakturafalter/ressourcen/fakturafalter.svg" width="96" height="96" alt="Logo von Fakturafalter">
</p>

<h1 align="center">Fakturafalter</h1>

<p align="center"><b>CSV / XML / PDF rein. ZUGFeRD raus. Lokal geprüft.</b><br>
validiert nach EN 16931 und PDF/A-3</p>

<p align="center">
  <img src="docs/bilder/ablauf.gif" width="800" alt="Schema: Jeweils eine Datei (CSV oder XML oder PDF) wandert aus dem Ordner Eingang zu Fakturafalter, wird geprüft, und eine ZUGFeRD-PDF wandert in den Ordner Ausgang">
</p>

Fakturafalter macht aus den Rechnungen deiner Warenwirtschaft (ERP) gültige E-Rechnungen.
Typischerweise kommen die Exporte als CSV, Excel oder XML; bei Bedarf erzeugst du ZUGFeRD
auch aus einem fertigen Rechnungs-PDF. Heraus kommt immer ZUGFeRD: PDF/A-3 mit eingebetteter
XML nach EN 16931. Du kannst einen Eingangsordner überwachen oder Dateien und Ordner von Hand
umwandeln – auch per Ziehen ins Fenster. Jede Rechnung wird lokal geprüft und im Ausgang
abgelegt. Von dort übernimmt sie dein Archiv- oder DMS-Programm oder du selbst.

Fakturafalter schließt eine Lücke im bestehenden Ablauf: Die Warenwirtschaft und das Archiv bleiben,
Fakturafalter ergänzt nur die E-Rechnung.

## Kernpunkte

- 📥 **Eingänge:** CSV, Excel oder LibreOffice Calc (`.xlsx`, `.ods`), ZUGFeRD- und XRechnung-XML oder der
  fertige Rechnungsdruck als PDF.
- 📂 **Hotfolder oder von Hand:** einen Eingangsordner überwachen oder Dateien über **Umwandeln …** wählen
  bzw. ins Fenster ziehen.
- 🔒 **Offline und lokal geprüft:** Die Rechnungsdaten bleiben auf dem Rechner. Mustang (mit veraPDF) und der
  KoSIT-Validator prüfen jede Rechnung lokal.
- 🖥️ **Mit Oberfläche oder headless, portabel:** Einrichtung am Bildschirm, Betrieb auch ohne Oberfläche
  (`--headless`). Windows-ZIP und Linux-AppImage bringen Java-Laufzeit und Prüfwerkzeuge mit.
- ⚖️ **Quelle hat Vorrang, exakt geprüft:** Beträge und Steuer aus der Quelle gelten. Fakturafalter rechnet nur,
  was fehlt, kennzeichnet es und prüft alles auf den Cent genau.
- 🔍 **Ordner „Zu prüfen“:** Stimmt etwas nicht exakt oder fehlt eine Pflichtangabe, landet die Rechnung dort,
  mit Grund. Nichts geht still raus.
- 🎨 **Eigenes Rechnungsbild und Profile:** Layout-Editor mit Briefpapier, Logo und Schriften (auch eigenen);
  für jeden Export ein eigenes Profil.
- ✅ **ZUGFeRD EN 16931 mit PDF/A-3** (in Frankreich Factur-X). Passt in den bestehenden Ablauf: Die
  Warenwirtschaft und das Archiv bleiben.

## Was die App macht und was nicht

- **Macht:** Sie liest die Rechnungsdaten aus deiner Quelle, baut daraus die ZUGFeRD-Rechnung, prüft sie
  lokal und legt sie im Ausgang ab.
- **Quelle hat Vorrang:** Positionen, Netto, Umsatzsteuer, Brutto, Anzahlung und Zahlbetrag aus der Quelle
  gelten, auch eine gelieferte 0,00. Fakturafalter ersetzt keinen gelieferten Wert und vergleicht jeden auf den
  Cent genau mit dem, was sich aus den Positionen ergibt. Es gibt keine Toleranz. Passt etwas nicht, kommt die
  Rechnung nach „Zu prüfen“. Korrigiere die Quelle, dann geht die Rechnung beim nächsten Lauf durch.
- **Rechnet nur, was fehlt, und sagt es:** Ein fehlender Zeilenbetrag entsteht aus Menge × Preis, fehlende
  Summen aus den Positionen, der Zahlbetrag aus Brutto − Anzahlung + Rundung. Fehlt in einer CSV- oder
  Excel-Datei die Umsatzsteuer ganz, rechnet Fakturafalter sie je Steuersatz nach EN 16931 und vermerkt das als
  Warnung im Protokoll. Das gilt nur, wenn die Datei vollständig gelesen wurde; sonst und beim Nur-PDF kommt die
  Rechnung nach „Zu prüfen“. Anzahlung und Rundungsbetrag werden nie aus einer Differenz geraten. Preise werden
  nur gerundet, wenn du im Profil feste „Nachkommastellen bei Preisen“ wählst.
- **Macht nicht:** Rechnungen schreiben, Rechnungsnummern vergeben, Kunden oder Artikel verwalten, Rechnungen
  versenden oder archivieren. Das bleibt bei der Warenwirtschaft und deinem Archiv.

## Für wen ist Fakturafalter?

Fakturafalter ist für den regelmäßigen Einsatz gedacht: wenn du laufend Rechnungen erzeugst und eine einfache
Alternative brauchst, weil deine Warenwirtschaft kein ZUGFeRD kann. Typisch ist ein Volumen im vierstelligen
Bereich pro Jahr oder mehr. Die Rechnungsnummern vergibt weiterhin dein System; in der App tippst du die
Rechnungsdaten nicht von Hand. Für einzelne Rechnungen, die du selbst schreibst, ist ein Rechnungsprogramm
die bessere Wahl.

## Warum Fakturafalter?

Die Kernpunkte im Einzelnen:

- **Grafische Oberfläche.** Einrichtung, Profile und Prüffälle am Bildschirm. Ohne Oberfläche läuft
  Fakturafalter trotzdem (`--headless`), z. B. auf einer VM.
- **Hotfolder oder von Hand.** Du legst Dateien in den Ordner `Eingang`, oder du wählst Dateien und Ordner
  über **Umwandeln …** bzw. ziehst sie ins Fenster – auch bei ausgeschalteter Überwachung. Die geprüfte
  ZUGFeRD-PDF liegt im `Ausgang`. Beim Hotfolder wandert die Quelle nach `Erledigt`; beim Umwandeln von Hand
  bleiben die Originale unangetastet. Das Protokoll liegt getrennt im Ordner `Protokoll`; Archiv oder andere
  Programme dürfen den Ausgang jederzeit leeren.
- **Verschiedene Eingaben.** CSV- oder Excel-Export aus der Warenwirtschaft, vorhandene ZUGFeRD- oder
  XRechnung-XML, oder der fertige Rechnungsdruck als PDF.
- **Selbstprüfung.** Jede Rechnung wird nach der Erstellung lokal geprüft: mit Mustang (mit veraPDF) für PDF/A-3
  und ZUGFeRD, mit dem KoSIT-Validator für die Rechnungsdaten nach EN 16931. Dazu kommen Pflichtangaben und
  Plausibilität (§ 14 Abs. 4 UStG, Summen, doppelte Nummern). Unklares landet in „Zu prüfen“, Ungültiges in
  „Fehler“ – nichts geht still raus.
- **Kein manuelles Tippen der Rechnungsdaten.** Die Angaben kommen aus deinen Dateien und den Absenderdaten in den
  Einstellungen. Du richtest einmal ein, danach läuft die Verarbeitung automatisch.
- **Lokal und offen.** Rechnungsdaten verlassen den Rechner nicht, ohne Cloud und ohne Telemetrie. Apache-2.0,
  für Windows und Linux; Java-Laufzeit und Prüfwerkzeuge sind im Paket enthalten. CSV-Assistent und Layout-Editor
  passen Fakturafalter an deinen Export und deine Sichtseite an. Optional: Prüfmuster für die Rechnungsnummer
  und eigene Dateinamen. Liefert der CSV/Excel-Export keine Spalte für die Rechnungsnummer, gilt der Dateiname
  (ab 1.0.0-rc7; eine Datei = eine Rechnung, `export.csv` geht ab dem 2. Lauf nach „Zu prüfen“).


**Neu in 1.0.0-rc6:** Der CSV-Assistent ist übersichtlicher. Bei „Spalten je Block“ zeigt rechts eine schmale
Spalte die Pflichtangaben: grüner Haken = zugeordnet, oranges „!“ = fehlt, graues „○“ = optional; sind alle
zugeordnet, steht dort grün „Alle Pflichtangaben zugeordnet“. Das Fenster lässt sich auf 1024 × 640 verkleinern,
jede Seite rollt. Die Feldliste beginnt mit den Pflichtangaben, danach geht es nach BT-Nummer. Die Feldnamen
folgen der EN 16931 („Name des Käufers“, „Käufer – Ort“, „Artikelnummer des Verkäufers“); Profile und
Dateiformate bleiben gleich. Dazu Korrekturen bei Textzeilen (Textziel „Bezeichnung“ im normalen Aufbau, Schalter
für Vorsätze im Schritt „Textzeilen“). Einzelheiten im [Handbuch](docs/handbuch.md#neu-in-100-rc6).

**Neu in 1.0.0-rc5:** Im PDF-Anlernen gibt es unter „Weiteres Feld hinzufügen …“ die Gruppe „Summenblock“: die
USt-Zeilen je Steuersatz sowie ein Abzug (Rabatt) oder Zuschlag (z. B. Fracht) auf die ganze Rechnung. Alle drei
sind freiwillig und werden exakt geprüft. Einen Abzug bei mehreren Steuersätzen verteilt Fakturafalter nie
anteilig: Der Satz muss eindeutig sein (nur ein Satz, in der Zeile genannt oder über die USt-Zeilen aufgelöst),
sonst kommt die Rechnung nach „Zu prüfen“. In englischer Sprache sind jetzt alle Tooltips englisch. rc5 enthält
auch alles aus rc4. Einzelheiten im [Handbuch](docs/handbuch.md#neu-in-100-rc5).

**Neu in 1.0.0-rc4:** Die Summenregel: Werte aus der Quelle haben Vorrang, und jeder wird exakt geprüft. Fehlt
in einer vollständig gelesenen CSV oder Excel-Datei die Umsatzsteuer, rechnet Fakturafalter sie und kennzeichnet
das. 28 weitere Felder der EN 16931 (u. a. Fälligkeitsdatum, Rundungsbetrag, Handelsname und Telefon des Kunden)
sind im CSV-Assistenten unter „Weitere Felder“ und zum Teil im PDF-Anlernen unter „Weiteres Feld hinzufügen …“
wählbar, alle freiwillig. Im PDF-Anlernen gibt es neue Positionsspalten (Rabatt und Zuschlag je Position,
Bestellposition, Artikelnummer des Käufers, GTIN, Herkunftsland). Die Layout-Kontrolle im Nur-PDF schickt einen
Druck nach „Zu prüfen“, wenn darauf etwas steht, das die Vorlage nicht liest (z. B. ein anderer Belegtitel oder
ein Abzug). Einzelheiten im [Handbuch](docs/handbuch.md#neu-in-100-rc4).

**Neu in 1.0.0-rc3:** Fakturafalter übernimmt Beträge und Steuer aus der Quelle und prüft exakt (keine
Toleranz mehr). Neue Quellfelder Zahlbetrag, USt-Betrag je Zeile und Steuerblock je Steuersatz; ein Steuerbetrag
musste in der Quelle stehen (ab 1.0.0-rc4 rechnet die App ihn bei CSV und Excel, wenn er fehlt).
Profil-Einstellung „Nachkommastellen bei Preisen“, Hausnummer als eigene Spalte, drei mitgelieferte Schriften und eigene Schriften im Layout-Editor (fehlt der Schrift ein Zeichen, das gedruckt
würde, kommt die Rechnung nach „Zu prüfen“ und nennt das Zeichen), im PDF-Anlernen weitere Felder mit
eigenen Rahmen. Einzelheiten im [Handbuch](docs/handbuch.md#neu-in-100-rc3).

**Neu in 1.0 (rc1 und rc2):** Excel- und LibreOffice-Tabellen als Eingang, **Umwandeln …** von Hand und per
Ziehen ins Fenster, BT-Nummern als Spaltennamen und im Assistenten (verständlicher Name, graue BT-Nummer,
Suche nach Käufer oder BT-13). Der Kundenstamm entfällt; der Name des Käufers steht in der Quelle. Optional eine
einfache XRechnung-Liste. Der Layout-Editor ist flexibler (Layoutformat 2: Absender und Fußzeile frei wählbar,
„Briefpapier enthält …“, Pflichtangaben-Prüfung nach § 14 Abs. 4 UStG, Platzhalter wie `{BT-13}`).
CSV-Profile aus 0.9.11 und Layouts bis 1.0.0-rc1 werden abgelehnt, die Datei bleibt unverändert;
Profile aus rc1 bleiben gültig. Einzelheiten im [Handbuch](docs/handbuch.md#profile-von-0911-und-der-sprung-auf-10)
und in den Release-Notes zu [rc1](docs/release-notes-1.0.0-rc1.md) und [rc2](docs/release-notes-1.0.0-rc2.md).

## In drei Schritten

1. **Herunterladen und starten.** Unter [Releases](https://github.com/deciderino/fakturafalter/releases):
   - Linux: das AppImage ausführbar machen und starten.
   - Windows: das ZIP entpacken und `Fakturafalter.exe` starten.

   Ein kurzer Assistent fragt nach Arbeitsordner und Absender.
2. **Eingang einrichten.** Einstellungen → Eingang & Vorlagen:
   - **CSV oder Excel/ODS**: „Neue CSV einrichten…“ mit einer echten Export-Datei. Der Assistent erkennt, ob jede Zeile eine
     Position ist, ob die Datei Blöcke mit eigener Kopfzeile hat, oder ob eine Satzart-Spalte Kopf und Positionen
     trennt. Heißen die Spalten schon `BT-1`, `BT-44` und so weiter, sind sie gleich zugeordnet. Spalten prüfen,
     Probe und optional die Sichtseite ansehen, speichern.
   - **XML** (ZUGFeRD / XRechnung, CII oder UBL): Eine Zuordnung ist nicht nötig.
   - **Nur PDF**: Wenn du fertige Rechnungs-PDFs verarbeiten willst, lernst du das Layout einmal als Vorlage an.
3. **Umwandeln.** Überwachung einschalten und Exporte in den Ordner `Eingang` legen – oder Dateien und Ordner
   über **Umwandeln …** wählen bzw. ins Fenster ziehen (auch bei „Überwachung aus“). Die geprüfte ZUGFeRD-PDF
   liegt im `Ausgang`.

Ausführlich: [Handbuch](docs/handbuch.md) · Schnellstart [CSV](docs/handbuch.md#3-schnellstart-csv),
[XML](docs/handbuch.md#4-schnellstart-xml) und [Nur PDF](docs/handbuch.md#nur-pdf).

## So sieht es aus

Die Screenshots und GIFs zeigen ausschließlich erfundene Beispieldaten. Die Aufnahmen sind im hellen Theme;
ein Bild weiter unten zeigt dasselbe Hauptfenster im dunklen Theme.

### Statusleiste

Überwachung, **Jetzt einlesen**, **Umwandeln …** und Dateien ins Fenster ziehen. Die Originale bleiben
beim Umwandeln von Hand an ihrem Platz, das Ergebnis landet im Ausgang. Die Leiste zeigt die Schritte
Lesen, Erkennen, XML, PDF/A, Prüfen und Ablegen.

![Statusleiste: Überwachung, Umwandeln von Hand und Fortschritt an drei fiktiven Rechnungen](docs/bilder/statusleiste.gif)

<details>
<summary>Standbilder: Hauptfenster und Fortschritt</summary>

![Hauptfenster von Fakturafalter, Überwachung aktiv, heute 3 Rechnungen erstellt](docs/bilder/hauptfenster.png)

![Fortschrittsanzeige: Rechnung 3 von 12, Schritt Prüfen mit KoSIT](docs/bilder/fortschritt.png)

</details>

Dasselbe Hauptfenster im dunklen Theme (Einstellungen → Allgemein → Farbschema → Dunkel), so wie unter Linux:

![Hauptfenster im dunklen Theme, Überwachung aktiv](docs/bilder/hauptfenster-dunkel.png)

### CSV-Assistent

Einmal eine Export-Datei zuordnen. Der Assistent erkennt Format, Excel-Blatt und BT-Nummern als Spaltennamen.
In der Feldliste steht der verständliche Name, grau daneben die BT-Nummer; „Feld suchen …“ findet auch
Käufer, Verkäufer oder BT-13.

Besteht die Datei aus mehreren Abschnitten (eine Datei = eine Rechnung), markierst du die Zeilen
und ordnest sie den Blockarten zu: Kopf, Positionen, Summen.

![CSV-Assistent: Zeilen als Blöcke markieren und den Blockarten zuordnen](docs/bilder/assistent-csv.gif)

### PDF-Anlernen

Aus einem fertigen Rechnungsdruck eine Vorlage anlernen: Bereiche festlegen, Werte in der PDF anklicken,
Pflichtangaben ergänzen, speichern. Weitere Felder (z. B. Bemerkung, Auftragsnummer, Zahlbetrag) legst du mit
einem eigenen Rahmen fest. Danach derselbe Ablauf wie bei CSV und XML.

![Anlern-Assistent: Pflichtangaben an einer fiktiven Rechnung markieren](docs/bilder/assistent-pdf.gif)

<details>
<summary>Standbild: Anlern-Assistent</summary>

![Anlern-Assistent: Druck-PDF und vorgeschlagene Rechnungsdaten](docs/bilder/anlernen.png)

</details>

### Layout-Editor

Die Sichtseite gestaltest du im Layoutformat 2: Briefpapier laden, festlegen was schon darauf steht,
Pflichtangaben nach § 14 Abs. 4 UStG prüfen, in Textfelder Platzhalter wie `{BT-13}` einfügen.
Textfelder und Bausteine verschiebst du auf der Seite und passt die Größe an den Ecken an.

![Layout-Editor: Textfeld verschieben und in der Größe anpassen](docs/bilder/layouteditor.gif)

<details>
<summary>Standbild: Layout-Editor</summary>

![Layout-Editor mit Briefpapier und markiertem Rechnungskopf](docs/bilder/layouteditor.png)

</details>

### Wenn etwas unklar ist

Abweichungen oder fehlende Angaben landen in „Zu prüfen“. Nichts geht still raus.

![Prüfdialog: Abweichung zwischen CSV und Druck-PDF an einer fiktiven Rechnung](docs/bilder/pruefen.png)

<details>
<summary>Standbild: Einrichtungsassistent</summary>

![Einrichtungsassistent: Arbeitsordner festlegen](docs/bilder/einrichtung.png)

</details>

## Eingangsformate

| Eingang | Empfehlung | Hinweis |
|---|---|---|
| **CSV** (Export aus der Warenwirtschaft) | empfohlen | Passen die Pflichtnamen des [Standardformats](docs/csv-standard.md) (ab 1.0 inkl. `Kundenname`), greift das eingebaute Profil; sonst einmal zuordnen mit dem CSV-Assistenten. Format siehe [csv-format.md](docs/csv-format.md) |
| **Excel / LibreOffice Calc** (`.xlsx`, `.ods`) | möglich (ab 1.0.0-rc2) | wie eine CSV über ein Profil aus dem Assistenten; Tabellenblatt und Kopfzeile wählst du dort |
| **XML** (ZUGFeRD / Factur-X, XRechnung; CII oder UBL) | empfohlen | ohne Zuordnung; andere XML-Formate (z. B. DATEV, Lexware) werden nicht gelesen |
| **CSV oder XML + Original-PDF** | optional | Haken „Zusätzlich das PDF der Rechnung verwenden“: der Original-Druck bleibt die Sichtseite |
| **Nur PDF** (Angaben aus dem Rechnungsdruck) | möglich | Layout einmal anlernen; CSV oder XML sind zuverlässiger, siehe unten |

**Ausgabe:** ZUGFeRD als PDF/A-3 (Profil EN 16931, eingebettete `factur-x.xml`), optional zusätzlich eine
XRechnung (CII), wenn in den Einstellungen „XRechnung zusätzlich erzeugen“ an ist und Name oder Kundennummer des Käufers einen Eintrag der einfachen Liste trifft – neben der PDF oder im Unterordner `XRechnung`
(Einstellungen → Ausgabe). Weitere Funktionen:
- Kundenbezeichnung 1–3 als eigene Adresszeilen.
- Artikel-, Zeichnungs- und Bestellangaben unter der Positionsbezeichnung.
- Rabatte, Gutschriften und Lastschrift; im Nur-PDF ab 1.0.0-rc5 auch Rabatt und Zuschlag aus dem Summenblock.
- Steuer-Sonderfälle: Reverse Charge (§ 13b UStG), innergemeinschaftliche Lieferung, Ausfuhr, nicht steuerbare
  Leistungen und Kleinunternehmer (§ 19 UStG) – auch gemischt in einer Rechnung und im Modus Nur PDF anlernbar.
- Rechnungen in Fremdwährung (z. B. USD) mit der Umsatzsteuer zusätzlich in EUR; der Kurs kommt aus deinen Daten,
  Fakturafalter ruft keinen Kurs ab.
- Leitweg-ID (XRechnung) mit Prüfziffer nach Mod 97-10.
- Strukturiertes Skonto in den Zahlungsbedingungen (BT-20, `#SKONTO#`, bis zwei Stufen); auf der Sichtseite nur der Klartext.
- CSV-Blöcke (eine Datei = eine Rechnung): im Assistenten frei anlegen und farbig festlegen, Spalten je Block zuordnen; Satzart (auch in der Datenzeile), Marker oder Kopfzeile als Anfangsregel; Blockart manuell (normal oder sich wiederholend); Textzeilen wie im Standardaufbau (ab 0.9.11, Satzart-Assistent ab 0.9.10, Marker und freie Felder ab 0.9.9). Ab 0.9.11.1 liest der Eingang die Spalten jedes Blocks gegen dessen eigene Kopfzeile, wie die Vorschau. Ab 0.9.11.2 werden EURO/Euro/€/EUR zu EUR, und Text- oder Restzeilen im Positionsblock lösen kein falsches „Spalte fehlt“ aus.

**Nur PDF.** Du kannst aus einem fertigen Rechnungsdruck eine gültige ZUGFeRD-Rechnung erzeugen: das Layout einmal
anlernen, danach derselbe Ablauf über den Eingangsordner oder **Umwandeln …** und dieselben Pflicht- und
Validierungsprüfungen wie bei CSV und XML. Bei Unsicherheit landet die Rechnung in „Zu prüfen“.

CSV- oder XML-Export ist zuverlässiger und der bessere Weg. Die Erkennung aus dem Druck kann fehlgehen, die
Vorlage muss zum Layout passen, und die Ergebnisse solltest du kontrollieren. Am besten funktioniert es, wenn die
Rechnungstabelle passt: klare Spalten, eine Zeile je Position, gleichmäßige Zeilen und ein Summenblock mit
erkennbaren Zeilen. Details im [Handbuch](docs/handbuch.md#nur-pdf).

## Geplante Funktionen

- *ab 1.0.0-rc4:* Abschlags-, Teil- und Schlussrechnungen über die Spalte „Belegart“ (Code 326, 386, 875, 876
  oder 877) und die Spalte „Anzahlung“. Aus dem Druck wird die Belegart nicht erkannt; ein anderer Titel als
  „Rechnung“ oder „Gutschrift“ kommt im Nur-PDF nach „Zu prüfen“.
- *ab 1.0.0-rc5:* USt-Zeilen je Steuersatz sowie Abzug und Zuschlag auf die ganze Rechnung aus dem Summenblock
  des PDF.
- *geplant, nach 1.0:* ein fester Belegtyp je Profil (z. B. 389 für das Gutschriftverfahren), Zahlungsempfänger
  und Steuervertreter als feste Profilwerte, mehrere Bankverbindungen, Datum und Code der Steuerfälligkeit (BT-7,
  BT-8) und Schema-Attribute von Kennungen (z. B. das Schema einer Registernummer), mehrere Werte für ein Feld
  (z. B. mehrere Klassifizierungen, Merkmale oder Bemerkungen), weitere Steuerfälle.
- *nicht unterstützt:* OCR (reine Scans ohne Textebene), Layout-Erkennung ohne Vorlage, eingebettete Anlagen
  (Dateien) aus CSV oder PDF (der Link auf eine Unterlage, BT-124, geht), Textdokumente (Word `.docx`/`.doc`,
  `.odt`, `.rtf`) sowie das alte Excel-Format `.xls`. Tipp: das Dokument als PDF speichern und unter „Nur PDF“
  anlernen, oder aus der Warenwirtschaft als CSV exportieren.
- *nicht unterstützt:* Bruttopreise in Nettopreise umrechnen, Breitformat (alle Positionen nebeneinander in einer
  Zeile), mehrere Absender in einem Export, Stücklisten, Zahl und Text in einer Zelle (z. B. „10 Stk“), getrennte
  Kopf- und Positionsdateien, eine Weiterentwicklung des XML-Eingangs
  (weitere XML-Formate über ZUGFeRD und XRechnung hinaus).
- *nicht unterstützt:* Zahlungskarten (BG-18), eine eigene Einheit für die Basismenge des Preises (BT-150 ist
  immer die Mengeneinheit), mehrere Ursprungsrechnungen, die ZUGFeRD-Profile EXTENDED, MINIMUM und BASIC WL, eine
  eigene Schrift gegen eine gleichnamige austauschen, ohne die App neu zu starten.

## Datenschutz und Netz

- Alle Rechnungsdaten werden ausschließlich lokal verarbeitet. Einziger Netzzugriff ist die optionale
  Updateprüfung, die nur die aktuelle Versionsnummer bei GitHub abfragt und keine Daten sendet; abschaltbar
  (Einstellungen → Allgemein → Updates). Heruntergeladen wird nichts – bei einer neueren Version erscheint nur ein
  Hinweis mit Link.
- Die Prüfwerkzeuge (Java-Laufzeit, Mustang, KoSIT mit XRechnung-Konfiguration) sind im Paket enthalten. Zur
  Laufzeit wird nichts nachgeladen, und es gibt keine Telemetrie.
- Die Logdatei lässt sich anonymisieren (Einstellungen → Allgemein → „Logs anonymisieren“): Namen, Anschriften,
  IBAN, USt-IdNr. und Beträge erscheinen dann als Platzhalter.

## Lizenz und Haftung

Freie Open-Source-Software unter [Apache-2.0](LICENSE), Drittkomponenten in [NOTICE](NOTICE). Ohne Gewährleistung
und ohne Support. Die eingebaute Prüfung ersetzt nicht deine eigene Kontrolle der Rechnungen vor dem Versand.

## Wie die App entstanden ist

Es gab kein Werkzeug mit diesem Umfang: grafische Oberfläche, Hotfolder oder Umwandeln von Hand, mehrere
Eingänge (CSV, Excel, XML und PDF), lokale Prüfung der fertigen E-Rechnung und keine Rechnungsdaten, die man in
die App abtippen muss.

Der reine PDF-Eingang war zuerst nur ein Rückfall für den Autor deciderino. Er wurde ausgebaut, weil oft zu hören
war, aus einem PDF lasse sich ZUGFeRD nicht zuverlässig erzeugen. Mit einem angelernten Layout und der exakten
Gegenprüfung klappt es: Was nicht auf den Cent stimmt, kommt nach „Zu prüfen“. Ein CSV- oder XML-Export bleibt
trotzdem der bessere Weg.

Konzept und Idee: deciderino. Code: geschrieben von der KI Grok Bot.

## Mehr

- [Handbuch](docs/handbuch.md) – Einrichtung und Alltag, Prüfungen, Gutschrift, häufige Probleme
- [docs/details.md](docs/details.md) – Eingabevarianten, Prüfung, Layout-Editor, Rechnungsnummer und Dateiname,
  Ordner und Protokoll, PDF-Erkennung
- [docs/csv-format.md](docs/csv-format.md) – CSV-Spalten und Profile
- [docs/csv-standard.md](docs/csv-standard.md) – CSV-Exportspezifikation für die Warenwirtschaft (Standardformat ab 0.9.9)

## Mitmachen

Feedback, Fehlermeldungen und Beiträge sind willkommen:
[github.com/deciderino/fakturafalter/issues](https://github.com/deciderino/fakturafalter/issues).
Bitte nur erfundene Beispieldaten anhängen, keine echten Rechnungen.

### Entwickeln

```bash
python -m venv .venv && .venv/bin/pip install -e ".[gui,test]"
fakturafalter
QT_QPA_PLATFORM=offscreen .venv/bin/pytest -q
```

Das Schema-GIF oben entsteht mit `python tools/readme_gif.py` (Pillow, Schrift Liberation Sans aus dem Paket).
Die Oberflächen-GIFs und Screenshots entstehen mit `python tools/doku_bilder.py`.
