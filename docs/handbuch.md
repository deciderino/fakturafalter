# Fakturafalter – Handbuch

Kurze Anleitung für den Alltag. Die Kernfunktion: Du legst **CSV-**, **Excel-** oder
**XML-Exporte** in einen Ordner oder wandelst Dateien von Hand um. Fakturafalter erzeugt
daraus **ZUGFeRD-Rechnungen** (Profil EN 16931, PDF/A-3 mit eingebettetem XML) und prüft
sie lokal. Den sichtbaren Teil gestaltest du im Layout-Editor, wenn die Sichtseite neu
gebaut wird.

Fakturafalter ist für den regelmäßigen Einsatz gedacht, typisch im vierstelligen Bereich
pro Jahr oder mehr, als einfache Alternative, wenn die Warenwirtschaft (ERP) kein ZUGFeRD
kann. Einzelne Rechnungen von Hand schreibst du besser in einem Rechnungsprogramm.

Die kurze Übersicht mit Bildern steht in der [README](../README.md).
Technische Einzelheiten stehen in [details.md](details.md) und [csv-format.md](csv-format.md).

Alle Beispiele und Screenshots in diesem Handbuch nutzen erfundene Daten.

## Inhalt

1. [Installation](#1-installation)
2. [Ersteinrichtung](#2-ersteinrichtung)
3. [Schnellstart: CSV](#3-schnellstart-csv)
4. [Schnellstart: XML](#4-schnellstart-xml)
5. [Layout-Editor](#5-layout-editor)
6. [Automatische Prüfungen](#6-automatische-prufungen)
7. [Ablauf: Eingang → Ausgabe](#7-ablauf-eingang-ausgabe)
8. [Absenderprofil](#8-absenderprofil)
9. [Nur PDF](#9-nur-pdf)
10. [Gutschrift](#10-gutschrift)
11. [Steuer, Fremdwährung und Leitweg-ID](#11-steuer-sonderfalle-fremdwahrung-und-leitweg-id-ab-097)
12. [Einstellungen, Logs und Updates](#12-einstellungen-logs-und-updates)
13. [Kommandozeile](#13-kommandozeile)
14. [Häufige Probleme](#14-haufige-probleme)
- [Neu in 1.0.0-rc6](#neu-in-100-rc6)
- [Neu in 1.0.0-rc5](#neu-in-100-rc5)
- [Neu in 1.0.0-rc4](#neu-in-100-rc4)
- [Neu in 1.0.0-rc3](#neu-in-100-rc3)
- [Profile von 0.9.11 und der Sprung auf 1.0](#profile-von-0911-und-der-sprung-auf-10)
- [Wie die App entstanden ist](#wie-die-app-entstanden-ist)
- [Rechtliches und Lizenz](#rechtliches-und-lizenz)

**Grundsatz.** Die Quelle hat Vorrang. Positionen, Netto, Umsatzsteuer, Brutto, Anzahlung und Zahlbetrag aus
der Quelle gelten und werden nie ersetzt. Die App rechnet nur, was fehlt, kennzeichnet es und prüft alles auf
den Cent genau, ohne Toleranz. Fehlt in einer vollständig gelesenen CSV oder Excel-Datei die Umsatzsteuer,
rechnet Fakturafalter sie je Steuersatz und vermerkt das als Warnung; beim Nur-PDF bleibt es bei **Zu prüfen**.
Geht die Prüfung nicht exakt auf oder fehlt eine Pflichtangabe, kommt die Rechnung nach **Zu prüfen**, nie
still in den Ausgang. Wer die Quelle korrigiert, bekommt die Rechnung beim nächsten Lauf durch. Was in
1.0.0-rc6 dazukam, steht im Abschnitt [Neu in 1.0.0-rc6](#neu-in-100-rc6), was in
1.0.0-rc5 dazukam, im Abschnitt [Neu in 1.0.0-rc5](#neu-in-100-rc5), was in 1.0.0-rc4 dazukam, im
Abschnitt [Neu in 1.0.0-rc4](#neu-in-100-rc4), was in 1.0.0-rc3 dazukam, im Abschnitt
[Neu in 1.0.0-rc3](#neu-in-100-rc3).

## 1. Installation

Unter [Releases](https://github.com/deciderino/fakturafalter/releases) liegen
ein Linux-AppImage und ein portables Windows-ZIP. Beide bringen eine eigene
Java-Laufzeit und die Prüfwerkzeuge (Mustang/veraPDF und KoSIT) mit.
Es ist nichts extra zu installieren.

- **Linux:** Die Datei `Fakturafalter-…-x86_64.AppImage` ausführbar machen
  (`chmod +x …`) und starten, zum Beispiel per Doppelklick oder im Terminal.
- **Windows:** Das ZIP entpacken und `Fakturafalter.exe` starten.
  Eine Installation in Windows ist nicht nötig; der Ordner darf auf dem
  Rechner oder einem Laufwerk liegen. Für Skripte und Prüfungen liegt
  `fakturafalter-cli.exe` im selben Ordner (Abschnitt 13). Im AppImage
  heißt das Programm `fakturafalter` und versteht dieselben Schalter.

Beim ersten Start führt ein kurzer Assistent durch Arbeitsordner und Absender.

![Einrichtungsassistent: Arbeitsordner festlegen](bilder/einrichtung.png)

## 2. Ersteinrichtung

Der Assistent hat vier Schritte: **Ordner** → **Absender** → **Woher kommen deine Rechnungsdaten?** → **Fertig**.

1. **Arbeitsordner.** Fakturafalter legt darin selbst die Unterordner an:
   `Eingang` (neue Dateien), `Ausgang` (nur fertige E-Rechnungen),
   `Erledigt` (verarbeitete Quellen), `Pruefen` (Rechnungen, die du ansehen sollst),
   `Fehler` und `Protokoll` (`protokoll.tsv`, alle Vorgänge).
2. **Absender.** Dein Unternehmen, das die Rechnungen ausstellt. Am schnellsten:
   „Aus einer Rechnung (PDF) übernehmen…“ oder „Aus Datei importieren…“.
   Prüfe danach, ob die Pflichtfelder vollständig sind (siehe Abschnitt 8).
   Fehlt der Verkäufer in einer XML, gilt dieser Absender. Bei CSV kann ein Profil
   einen eigenen Verkäufer haben; sonst gilt ebenfalls dieser Absender.
3. **Woher kommen die Daten?** Wähle **CSV** oder **XML (ZUGFeRD / XRechnung)**
   und richte bei CSV eine Beispiel-Datei ein (Abschnitt 3). **Nur PDF**
   (Abschnitt 9) ist ein eigener Weg, wenn du fertige Rechnungs-PDFs verarbeiten
   willst; CSV oder XML sind zuverlässiger.
4. **Fertig.** Danach kannst du die Überwachung einschalten und Dateien in den
   Eingang legen.

„Später einrichten“ ist jederzeit möglich; das Hauptfenster zeigt dann, was noch fehlt.
Einstellungen (Sprache, Farbschema, Autostart, Ordner und die übrigen Optionen)
änderst du später unter **Einstellungen** (Tastenkürzel Strg+,; Abschnitt 12).

## 3. Schnellstart: CSV

Der Assistent erkennt Format, Excel-Blätter und BT-Nummern als Spaltennamen. In der Feldliste
steht der verständliche Name, grau daneben die BT-Nummer; „Feld suchen …“ findet auch Käufer
oder BT-13.

Trägt deine CSV die neun Pflichtnamen des [Standardformats](csv-standard.md)
(`Rechnungsnummer`, `Rechnungsdatum`, `Leistungsdatum`, `Kundenname`,
`Bezeichnung`, `Menge`, `Einheit`, `Einzelpreis`, `Steuersatz`), brauchst du
keinen Assistenten: das **eingebaute Standardprofil** (ab 0.9.9, ab 1.0 mit
dem Namen des Käufers statt der Kundennummer als Pflicht) greift mit letzter Priorität,
sobald kein eigenes aktives Profil passt. Liefert die Quelle einen Steuerbetrag,
zum Beispiel `Summe USt` oder `USt-Betrag` je Zeile, wird er übernommen und exakt
geprüft. Fehlt er, rechnet Fakturafalter ab 1.0.0-rc4 die Umsatzsteuer und vermerkt
das (siehe [Summenregel](#summenregel-quelle-hat-vorrang)). Unter Einstellungen → Eingang &
Vorlagen → **CSV-Vorlage speichern…** kannst du eine Minimal- oder Vollvorlage
(UTF-8 mit BOM, Semikolon) ablegen; der Absender steht in den Einstellungen,
der Name des Käufers in der CSV.

Weichen die Spaltennamen ab, richtest du die Datei einmal ein:

1. Einstellungen → **Eingang & Vorlagen** → Eingangsformat **CSV**.
2. **Neue CSV einrichten…** Eine echte Export-Datei aus der Warenwirtschaft
   wählen (sie wird nur gelesen). Ab 1.0.0-rc2 geht auch eine Excel-Mappe
   (`.xlsx`) oder eine LibreOffice-Calc-Tabelle (`.ods`). Der Zuordnung einen
   Namen geben und **Weiter**.
3. **Format:** Trennzeichen, Zeichensatz, Dezimalzeichen und Datumsformat sind
   erkannt. Passt die Vorschau nicht, stelle sie um. Bei Excel/ODS wählst du das
   **Tabellenblatt** und die Zeile der **Kopfzeile** (Titelzeilen darüber erkennt
   der Assistent). Zahlen- und Datumszellen übernimmt Fakturafalter ohne
   Rundungsreste. Unter **Aufbau** legst du fest, ob jede Zeile eine Position
   ist, die Datei **Blöcke** hat (eine Datei = eine Rechnung) oder eine
   Satzart-Spalte Kopf und Positionen trennt.
4. **Spalten zuordnen** (nur wenn jede Zeile eine Position ist oder eine
   Satzart-Spalte Kopf und Positionen trennt): Über jeder Spalte steht, wofür
   Fakturafalter sie nimmt. Stimmt etwas nicht, wähle das Feld um oder
   „nicht verwenden“. Unklare Steuerwerte bleiben auf „prüfen“. Neben jedem
   Feld steht grau die BT-Nummer aus EN 16931; der Tooltip nennt den amtlichen
   Namen („Im Standard: BT-13 Bestellreferenz (Purchase order reference)“).
   „Feld suchen …“ findet auch „Käufer“, „Verkäufer“, „Buyer“, „Seller“ oder
   „BT-13“. Heißt eine Spalte schon `BT-13` (oder `bt_13`), ist sie gleich
   zugeordnet (ab 1.0.0-rc2). Ordnest du keine Spalte als **Rechnungsnummer**
   zu, gilt der Dateiname (siehe
   [Rechnungsnummer aus dem Dateinamen](#rechnungsnummer-aus-dem-dateinamen-ab-100-rc7)).
5. Nur bei **Blöcken** (eine Datei = eine Rechnung): nach dem Format kommt
   **Blöcke festlegen**. Die CSV erscheint als farbige Tabelle. Blöcke fügst du
   hinzu, entfernst oder benennst du um; Grenzen ziehst du mit der Maus, oder
   du markierst Zeilen und weist sie einer Blockart zu (*normal* oder *sich
   wiederholend / Positionsblock*). Ein normaler Block liefert nur einen Teil
   der Rechnung (z. B. Kunde oder Beleg); die Rechnung entsteht aus allen
   Blöcken zusammen. Die **Anfangsregel** wird aus den ersten inhaltlichen
   Zeilen abgeleitet, nicht aus Zeilennummern. Danach **Spalten je Block:** auf
   eine Spalte klicken und das Feld zuordnen; dieselbe Spalte darf in einem
   anderen Block ein anderes Feld sein. Weiter erst, wenn Rechnungsdatum,
   Bezeichnung, Menge, Einzelpreis (netto), Steuersatz oder Steuerschlüssel und
   Name des Käufers zugeordnet sind (die Kundennummer ist optional). Die
   Rechnungsnummer ordnest du zu, wenn die Datei eine liefert; sonst gilt der
   Dateiname (ab 1.0.0-rc7, siehe unten). „Feld suchen …“ filtert die Liste. Ein Kopffeld in mehreren
   Blöcken wird verglichen (Abweichung → Zu prüfen).
   Ab 1.0.0-rc6 zeigt rechts eine schmale Spalte **Pflichtangaben**, was noch
   fehlt: grüner Haken und getönte Zeile = zugeordnet (mit Block und Spalte),
   oranges „!“ = fehlt, graues „○“ = optional. Ohne Spalte für die
   Rechnungsnummer steht dort „✓ aus dem Dateinamen“. Sind alle zugeordnet, steht
   darunter grün „Alle Pflichtangaben zugeordnet“. Ein Hinweis steht in einer
   Zeile; den ganzen Text zeigt der Tooltip. In der Feldliste kommen die
   Pflichtangaben zuerst, danach die Gruppen aufsteigend nach BT-Nummer. Die
   Feldnamen folgen der EN 16931 (z. B. „Name des Käufers“, „Käufer – Ort“,
   „Artikelnummer des Verkäufers“); die Suche findet auch „Kundenname“. Das
   Fenster lässt sich auf 1024 × 640 verkleinern; jede Seite rollt, „Zurück“
   und „Weiter“ bleiben sichtbar.

![CSV-Assistent: Zeilen als Blöcke markieren und den Blockarten zuordnen](bilder/assistent-csv.gif)

6. **Textzeilen** und **Darstellung:** ob Kommentare oder gewollte Leerzeilen
   vorkommen; 0 und 0,00 gelten als leer; Text zwischen zwei Positionen gehört
   standardmäßig zur oberen. Platzhalter `#LEER`. Im Schritt **Textzeilen**
   steht direkt unter „Text ohne Menge/Preis kommt nach“ der Schalter
   **„Vorsätze wie „Beschreibung:“ und „Art.-Nr.“ auf der Rechnung
   weglassen“** (ab 1.0.0-rc6 hier, vorher als „Unterzeilen ohne Vorsatz
   anzeigen“ im Schritt „Darstellung“). Er gilt für jeden Aufbau, auch für den
   Positionsblock einer Blockdatei, und für Excel. Unter der Position steht dann
   nur der Text, z. B. „Farbe schwarz“ statt „Beschreibung: Farbe schwarz“; die
   XML bleibt gleich. Im Schritt **Darstellung:** Schalter für fehlende Einheit
   („Stück eintragen“, Sichtseite „Stk.“, oder die Schreibweise aus der CSV).
   Später erreichst du die Darstellung über **Darstellung…** an der
   Profilkarte; „Zurück“ führt von dort zu den Textzeilen.

   **Text zur folgenden Position:** Stellst du „Text zwischen zwei Positionen“
   auf „Zur folgenden Position“, steht der Text auf der Rechnung über der
   folgenden Position. In der E-Rechnung (XML) landet er im normalen Aufbau
   (eine Zeile je Position, auch Excel) aber nur als Hinweis zur Rechnung
   (BT-22), nicht bei der Position. Die Rechnung bleibt gültig und der Text
   geht nicht verloren. Im Blockaufbau hängt er als Beschreibung (BT-154) an der
   folgenden Position. Soll der Text in der XML sicher bei einer Position
   stehen, bleib beim Standard „Zur vorherigen Position“.
7. **Probe:** zeigt je Rechnung „bereit“ oder „braucht Prüfung“ – es wird
   nichts erzeugt. Optional **Sichtseite ansehen…**. Dann **Speichern**. Die
   Zuordnung erscheint als Karte unter „CSV-Zuordnungen“.
8. Den Haken **„Zusätzlich das PDF der Rechnung verwenden“** nur setzen, wenn
   der Original-Druck die Sichtseite bleiben soll. Ohne Haken (Standard für eine
   neue CSV-Einstellung) baut Fakturafalter die Sichtseite aus den Daten neu
   (Layout unter Absender → „Layout gestalten…“) und wartet nicht auf ein PDF.
   Liegt trotzdem ein PDF mit gleichem Dateinamen daneben, wird es nicht als
   Sichtseite und nicht als eigene Rechnung genommen; es wandert mit der CSV
   nach `Erledigt`.
9. Schalter **Überwachung** einschalten und die CSV in den `Eingang` legen.

Satzart-Dateien richtet der Assistent ebenfalls ein, wenn eine Spalte „Satzart“
(oder ähnlich) erkannt wird; der reine Aufbau `satzart` bleibt parallel bestehen.
In einer **Blockdatei** kann dieselbe Satzart-Spalte die Anfangsregel sein
(K, P, S oder ein eigener Kennwert), auch zusammen mit Markern und Kopfzeilen.
Feineinstellungen stehen in [csv-format.md](csv-format.md).

### Profile in den Einstellungen (ab 0.9.8)

Jede Profilkarte zeigt, ob sie **aktiv** ist und welche Spalten oder Merkmale
sie erkennt. Du kannst ein Profil aus- und wieder einschalten, ohne es zu
löschen, und die Reihenfolge mit **Hoch** / **Runter** ändern. Passen mehrere
Profile zu einer Datei, gewinnt das **oberste aktive**. Ein Block-Profil
passt ab 0.9.9.1 nur, wenn alle ihm zugeordneten Spalten als Kopfzeile in der
Datei stehen – ein älteres Profil mit ein paar gleichen Namen (etwa Rechnungsnr
und Artikel) greift sonst nicht auf eine fremde Blockdatei. Passen mehrere
Profile in diesem Sinne, bleibt das oberste der Gewinner; das Protokoll nennt
weitere Treffer weiter unten. Protokoll und
Rechnungsseite nennen je Datei das verwendete Profil. Mit **Profil testen…**
wählst du eine CSV und siehst, welches Profil greifen würde und warum die
anderen nicht (fehlende Spalten stehen in der Begründung). Die Probe im
CSV-Assistenten warnt, wenn im Eingang ein anderes, weiter oben stehendes
Profil greifen würde. Eigene und übernommene Profile sind bearbeit- und löschbar. Das eingebaute
Standardprofil steht immer zuletzt, lässt sich deaktivieren, aber nicht
löschen oder verschieben.
Beispielprofile (Varianten a/b/c/d/k/s und das Block-Beispiel) liegen im
Testdaten-ZIP und lassen sich mit **Profil übernehmen…** in deine Konfiguration
holen; eine frische Installation startet ohne diese Beispiele, das Standardprofil
ist trotzdem vorhanden.

Die Profildateien (`profil-….yaml`) liegen im **Profilordner** neben der
Konfiguration (**Einstellungen → Eingang & Vorlagen → Profilordner öffnen**).
Bei der portablen App ist das `daten/` neben der AppImage oder der
Windows-Anwendung, sofern beschreibbar; sonst unter Linux
`~/.config/fakturafalter/`, unter Windows `%LOCALAPPDATA%\Fakturafalter`.
Ein eigenes Menü „Profil exportieren“ gibt es nicht – die YAML-Datei kopierst
du aus diesem Ordner und spielst sie mit **Profil übernehmen…** wieder ein.

Ein in 0.9.11 eingerichtetes Blockprofil musst du nicht neu anlegen: ab
0.9.11.1 liest jeder Block gegen seine eigene Kopfzeile; ab 0.9.11.2 gelten
EURO, Euro, € und EUR einheitlich als EUR.

### Skonto (ab 0.9.9)

In der CSV oder als Profil-Vorgabe kannst du bis zu zwei
Skonto-Stufen angeben (`Skonto` / `Zahlungsziel mit Skonto`, optional
`Skonto-Basisbetrag`, und dieselben Felder mit „2“). Sobald Satz und Tage einer
Stufe stehen, schreibt Fakturafalter in die Zahlungsbedingungen (BT-20) zuerst
die maschinenlesbare Zeile `#SKONTO#TAGE=…#PROZENT=…#`, danach denselben
deutschen Klartext wie bisher. Der Sichtteil der PDF zeigt nur den Klartext.
Das Fälligkeitsdatum (BT-9) bleibt das Netto-Ziel. Verzug oder Mahnung nur als
normalen Satz ohne `#` in die Bemerkung, nie als `#VERZUG#`. Einzelheiten:
[csv-standard.md, § 4.6](csv-standard.md#46-zahlung-und-skonto).

### Gegenprüfung und Anlernen aus Paaren

Auf der Profilkarte (CSV) kannst du zwei Schalter setzen, wenn neben der CSV
ein Druck-PDF mit gleichem Namen liegt:

- **Gegenprüfung: CSV mit dem Druck vergleichen.** Fakturafalter sucht Nummer,
  Datum, Steuer, IBAN und Summen im Druck. Weicht ein Wert ab (ab 1.0.0-rc3
  ohne Toleranz, auf den Cent genau), geht die Rechnung nach **Zu prüfen**.
- **Anlernen: Layout aus Paaren CSV + PDF lernen.** Aus jedem Paar ohne
  Abweichung lernt Fakturafalter das Druck-Layout als Vorlage (ohne KI).
  „Nur PDF“ ohne CSV bleibt ein eigener Weg (Abschnitt 9).

**Hinweis.** Die CSV bleibt die Quelle der Rechnungsdaten. Das Druck-PDF dient
hier nur zum Vergleich und zum Lernen. Ob der Original-Druck die Sichtseite
bleibt, stellst du unter Ausgabe bzw. mit dem Haken „Zusätzlich das PDF der
Rechnung verwenden“ ein (Abschnitt 7).

## 4. Schnellstart: XML

1. Einstellungen → **Eingang & Vorlagen** → **XML (ZUGFeRD / XRechnung)**.
   Eine Zuordnung ist nicht nötig. Erkannt werden ZUGFeRD/Factur-X und
   XRechnung, jeweils als CII oder UBL.
2. Optional **Probe mit einer XML…**: So würde Fakturafalter die Rechnungen
   lesen, ohne etwas zu erzeugen oder zu verschieben.
3. Wie bei CSV: Haken nur, wenn ein Original-PDF die Sichtseite sein soll.
   Ohne Haken wird die Sichtseite neu gebaut.
4. Überwachung an, XML in den `Eingang` legen. Fehlt der Verkäufer in der XML,
   gilt der Absender aus den Einstellungen.

Andere XML-Formate (zum Beispiel DATEV oder Lexware) werden nicht gelesen;
die Datei kommt mit Begründung in den Fehlerordner.

## 5. Layout-Editor

Briefpapier laden, festlegen was schon darauf steht, Pflichtangaben nach § 14 Abs. 4 UStG
prüfen und in Textfelder Platzhalter wie `{BT-13}` einfügen. Textfelder und Bausteine
verschiebst du auf der Seite und passt die Größe an den Ecken an.

![Layout-Editor: Textfeld verschieben und in der Größe anpassen](bilder/layouteditor.gif)

![Layout-Editor mit Briefpapier und markiertem Rechnungskopf](bilder/layouteditor.png)

Den **Layout-Editor** öffnest du unter Einstellungen → Absender →
**Layout gestalten…**. Er bestimmt den sichtbaren Teil der *erzeugten*
Rechnung, wenn die Sichtseite neu gebaut wird (Abschnitt 7, Sichtbild).

1. Optional Briefpapier laden und unter **Briefpapier…** anhaken, was schon
   draufsteht (Seite 1 und Folgeseite getrennt). Fakturafalter liest das
   Briefpapier nicht – prüfe danach die Vorschau.
2. Bausteine und Textfelder mit der Maus verschieben; an den Ecken die Größe
   ändern. **Raster an** hilft beim Ausrichten. **Folgeseite** zeigt die
   zweite Seite, **Vorschau mit Beispieldaten** die fertige Rechnung.
3. Links die Bausteine, rechts die Eigenschaften in mm. Logo und weitere
   Text- oder Bildfelder kannst du hinzufügen und in der Ebenenreihenfolge
   ändern.
4. Die Fußleiste prüft die Pflichtangaben (siehe unten). Dann speichern.

**Hinweis.** Das Layout gilt nur, wenn die Sichtseite neu erzeugt wird.
Die strukturierten Daten (XML) ändert es nicht.

**Layoutformat 2 (ab 1.0.0-rc2).**

- Ein **Schloss** tragen nur noch Empfänger, Rechnungskopf, Positionstabelle und
  Summen: diese Bausteine bleiben nötig. **Absender** und **Fußzeile** kannst du
  ausblenden, wenn die Angaben schon im Briefpapier oder in einem anderen Baustein
  stehen.
- Bei Absender und Fußzeile wählst du unter **„Dieser Baustein zeigt:“**, welche
  Verkäufer-Angaben er druckt (Absender: Name, Anschrift; Fußzeile zusätzlich
  Handelsregister, USt-IdNr., Steuernummer, Bank und Kontakt). Bei der
  Empfängeranschrift schaltest du die **Rücksendezeile** über der Anschrift
  (für Fensterkuverts, Standard: an).
- **„Briefpapier enthält:“** – was du anhakt, druckt Fakturafalter auf dieser
  Seite nicht noch einmal. Die Haken gelten je Seite.
- Die Fußleiste prüft nach § 14 Abs. 4 UStG, ob jede Pflichtangabe mindestens
  einmal auf der Rechnung steht: Name und Anschrift des Verkäufers, USt-IdNr. oder
  Steuernummer (die, die im Absender steht), das Handelsregister nur, wenn keine
  USt-IdNr. eingetragen ist, die Bank nur bei Überweisung mit IBAN (im Baustein
  „Zahlung / Bank“, in der Fußzeile oder im Briefpapier). Fehlt etwas,
  steht es im **roten Kasten** und Speichern ist gesperrt. Steht eine Angabe
  mehrfach auf der Seite, ist das zulässig und wird nicht gemeldet. Fakturafalter
  hakt nichts von selbst ab.
- Die **Folgeseite** braucht Rechnungskopf und Positionen (die Summen stehen auf
  der letzten Seite). Der Verkäufer muss dort nicht stehen – er steht auf Seite 1.
- Bausteine mit Pflichtangaben dürfen sich nicht überlappen (rote Rahmen).

**Platzhalter in Textfeldern (ab 1.0.0-rc2).** In ein Textfeld kannst du Werte aus
der Rechnung einsetzen: **Platzhalter einfügen…** zeigt die Rechnungsangaben
(z. B. `{BT-13}` Bestellnummer) und die Spalten deiner CSV-Profile, die keinem Feld
zugeordnet sind (z. B. `{Projektleiter}`). Du kannst auch selbst `{Spaltenname}`
tippen. Es zählen nur Kopfwerte (ein Wert je Rechnung, keine Positionswerte). Fehlt
ein Wert, bleibt die Stelle leer. `{{` und `}}` schreiben eine geschweifte Klammer.
Ein Beispiel im Layoutformat 2 liegt unter `beispiele/layout/layout-beispiel.yaml`.

**Layouts aus älteren Versionen (bis 1.0.0-rc1)** (Layoutformat 1) übernimmt Fakturafalter
nicht. Der Editor erklärt das beim Öffnen und startet auf dem Standard, ohne die
alten Positionen und ohne angehängtes Briefpapier. Die Konfiguration bleibt
unverändert, bis du speicherst. Wird die Sichtseite neu erzeugt, geht die
Rechnung mit diesem Grund nach **Zu prüfen** – nie still ins Standardlayout.
Mit „Original-Druck verwenden“ als Sichtteil wird das Layout nicht gebraucht,
dort ändert sich nichts. Wer das alte Layout behalten will, bleibt bei 0.9.11
oder 1.0.0-rc1.

Ohne eigene Vorlage gilt das Standardlayout. Die strukturierten Rechnungsdaten
(XML) ändern sich durch das Layout nicht.

**Positionstabelle (ab 0.9.5).** Die Hauptzeile hat die Spalten Pos,
Bezeichnung, Menge, Einheit, Einzelpreis, Gesamt und USt; eine eigene Spalte
Art.-Nr. gibt es nicht mehr. Artikelnummer, Ihre Artikelnummer,
Zeichnungsnummer mit Index und GTIN stehen klein und grau unter der
Bezeichnung, darunter Beschreibung, Merkmale, Ursprungsland, Bestellposition,
Kostenstelle, Objekt, Leistungszeitraum, Hinweis sowie Rabatt und Zuschlag der
Position – jeweils nur, wenn ein Wert da ist. Lange Werte brechen um, nichts
wird abgeschnitten. **Kundenbezeichnung 1–3** aus der CSV stehen im
Adressblock je in einer eigenen Zeile (siehe [csv-format.md](csv-format.md)).

**Bemerkung zur Rechnung (ab 1.0.0-rc7).** Eine Bemerkung (BT-22) steht auf der
Rechnung über der Positionstabelle, mit genau dem Text aus der E-Rechnung. Das
gilt z. B. für die Spalte „Bemerkung“ und für eine Textzeile vor der ersten
Position im Blockaufbau. Mehrere Bemerkungen stehen als eigene Absätze, lange
brechen um, nichts wird abgeschnitten. Im Standardlayout steht die Bemerkung
zwischen „Rechnung“ und dem Tabellenkopf. In einem eigenen Layout steht sie
oben im Rahmen der Positionstabelle, die Tabelle rückt nach unten; einen
eigenen Baustein dafür gibt es nicht. Zeigt ein Textfeld auf Seite 1 die
Bemerkung schon über einen Platzhalter (z. B. `{Bemerkung}`), entfällt der
Bereich über der Tabelle. Nicht angezeigt werden Registerangaben (Code REG,
die stehen in der Fußzeile), maschinenlesbare Zeilen wie `#SKONTO#…`, der
Umrechnungskurs (steht unter den Summen) und Text, der schon als Steuerhinweis,
Zahlungsbedingung oder als Text über einer Position auf der Rechnung steht. Im
normalen Aufbau (eine Zeile je Position, auch Excel) bleibt eine Textzeile vor
der ersten Position wie bisher in der Tabelle über Position 1.

## 6. Automatische Prüfungen

Jede erzeugte E-Rechnung wird standardmäßig **lokal** nachgeprüft
(Einstellungen → Prüfung → „Nach Erstellung prüfen“), bevor sie in den Ausgang
kommt. Rechnungsdaten gehen dabei nie ins Internet, und zur Laufzeit wird
nichts nachgeladen.

- **Mustang** (mit veraPDF) prüft den PDF/A-3-Aufbau und den ZUGFeRD-Rahmen.
  „Gültig“ nur, wenn veraPDF die Datei als konform meldet.
- **KoSIT-Validator** mit der XRechnung-Konfiguration prüft die Rechnungsdaten
  nach EN 16931, also die eingebettete `factur-x.xml` und eine eventuelle
  zusätzliche XRechnung.

Erzeugt und geprüft wird in einem eigenen Ordner im System-Temp, der danach
gleich wieder gelöscht wird. **Gültig** kommt in den Ausgang. **Ungültig** geht
mit Begründung direkt nach `Fehler` und erscheint nie im Ausgang.
Kann die Prüfung technisch nicht laufen (zum Beispiel Werkzeuge nicht gefunden),
kommt die Rechnung ab 1.0.0-rc3 nach **Zu prüfen**, nie ungeprüft in den Ausgang
(bis rc2: Ausgang mit „nicht geprüft“). Wer bewusst ohne Prüfung arbeiten will,
schaltet „Nach Erstellung prüfen“ aus.

Zusätzlich laufen vor der Ausgabe **Pflicht- und Plausibilitätsprüfungen**
(unter anderem Summen, fehlende Pflichtfelder, Gutschrift oder Korrektur ohne
Rechnungsbezug BT-25, Betrag nicht positiv). Unklares landet in **Zu prüfen**,
nicht still im Ausgang.

In den fertigen Paketen liegt alles im Ordner `werkzeuge/` neben dem Programm
(Java-Laufzeit, Mustang, KoSIT 1.6.3, Konfiguration XRechnung 3.0.2).
Du kannst vorhandene Dateien auch gezielt prüfen:

    fakturafalter --pruefe datei.pdf datei.xml

Unter Windows heißt das Programm `fakturafalter-cli.exe`. Weitere Schalter
stehen in Abschnitt 13.

Die eingebaute Prüfung ersetzt nicht deine eigene Kontrolle vor dem Versand.

## 7. Ablauf: Eingang → Ausgabe

Überwachung, **Jetzt einlesen** und **Umwandeln …**: Dateien legst du in den Eingang
oder wählst sie von Hand bzw. ziehst sie ins Fenster.

![Statusleiste: Überwachung, Umwandeln von Hand und Fortschritt](bilder/statusleiste.gif)

![Hauptfenster von Fakturafalter, Überwachung aktiv](bilder/hauptfenster.png)

### Hauptfenster

Das Hauptfenster zeigt, ob die Überwachung läuft, ob etwas zu tun ist und wie
viele Rechnungen heute erstellt wurden. Oben: Schalter **Überwachung**,
**Jetzt einlesen** (F5), **Umwandeln …**, **Eingang öffnen** und
**Einstellungen** (Strg+,). Darunter die Karten **Zu tun** (Einrichten,
Anlernen, Prüfen). Unten die Statusleiste sowie **Protokoll** (Strg+L) und
**Ausgang öffnen**.

**Hinweis.** Fakturafalter läuft typischerweise in einer Instanz: ein zweiter
Start holt das bestehende Fenster nach vorn.

### Überwachung

Die Überwachung beobachtet den Eingangsordner und startet die Verarbeitung,
sobald eine passende Datei erscheint. Mit dem Schalter **Überwachung** schaltest
du sie an und aus (Status: aktiv, pausiert oder einrichten). **Jetzt einlesen**
arbeitet den Eingang einmal sofort ab, ohne auf eine neue Datei zu warten.

Unter **Einstellungen → Eingang & Vorlagen** stellst du das **Eingangsformat** ein:
**CSV** oder **XML (ZUGFeRD / XRechnung)**, bei Bedarf mit dem Haken auf das
Original-PDF. **Nur PDF** siehe Abschnitt 9.

1. Schalter **Überwachung** einschalten.
2. Dateien in den Ordner `Eingang` legen: die CSV bzw. XML, optional das PDF,
   wenn der Haken gesetzt ist.
3. Fakturafalter liest, erzeugt die E-Rechnung, prüft sie lokal und
   legt sie ab.
4. Fertige Dateien liegen im `Ausgang`, die Quellen wandern nach `Erledigt`.
   Das Protokoll `protokoll.tsv` im Ordner `Protokoll` hält Nummer, Status und
   Prüfstand fest.

**Hinweis.** Liegt der Eingang auf einem Netzlaufwerk, das Dateisystem-Ereignisse
nicht zuverlässig liefert, setzt du unter **Einstellungen → Ordner** den Haken
**Eingang liegt auf Netzlaufwerk**. Fakturafalter fragt den Ordner dann regelmäßig
ab (Polling). Alternativ startest du mit `--polling` (Abschnitt 13).

### Umwandeln von Hand (ab 1.0.0-rc2)

Neben **Jetzt einlesen** steht **Umwandeln …** mit dem Menü **Dateien wählen …**
und **Ordner wählen …**. Du kannst Dateien oder einen Ordner auch einfach ins
Hauptfenster ziehen. Das geht auch bei ausgeschalteter Überwachung; der Schalter
bleibt, wie er ist.

Fakturafalter nimmt dieselbe Strecke wie beim Eingang (Profil, Pflicht- und
Validierungsprüfung, Prüfansicht, Ausgang). Deine **Originale bleiben
unangetastet**: verarbeitet wird eine Kopie, die danach wie eine Datei aus dem
Eingang in `Erledigt`, `Zu prüfen` oder `Fehler` landet. Bei einem Ordner zählen
nur die Dateien direkt darin (keine Unterordner). Passt eine Datei zu keinem
Eingangsformat (z. B. Textdokumente (`.docx`, `.doc`, `.odt`, `.rtf`)), sagt Fakturafalter das, statt sie still zu
überspringen.

**Ausgang als Postbox.** In den Ausgang kommt nur die fertige, geprüfte Datei,
und zwar in einem Schritt (keine halben oder temporären Dateien). Gibt es eine
XRechnung dazu, kommt sie vor der PDF. Dein Archiv- oder DMS-Programm, das den
Ausgang überwacht, oder du selbst dürfen den Ausgang jederzeit leeren – auch
`Erledigt`. Die Doppelprüfung stützt sich auf das Protokoll, nicht auf den
Ausgang.

**Protokoll.** `protokoll.tsv` liegt im Ordner `Protokoll` im Arbeitsordner;
einen anderen Ort wählst du unter Einstellungen → Ordner → **Protokollordner**.
Jede Rechnung wird sofort eingetragen. Ist die Datei gerade geöffnet (z. B. in
Excel), merkt sich Fakturafalter die Zeilen in `protokoll-nachtrag.tsv` und
trägt sie beim nächsten Lauf nach. Fehlt das Protokoll, obwohl es schon
Rechnungen gab, erscheint nur ein Hinweis – die Verarbeitung läuft weiter.
Ein altes `protokoll.tsv` im Ausgang (bis Version 0.9.5) wird nicht mehr
gelesen; wer die alten Nummern für die Doppelprüfung behalten will, kopiert es
vor dem ersten Lauf in den Ordner `Protokoll`.

### Sichtbild

Unter **Einstellungen → Ausgabe → Sichtbild** entscheidest du, was auf der
erzeugten PDF zu sehen ist.

- **Original-Druck verwenden (sonst neu erzeugen):** Hat die Rechnung ein
  Original-PDF (Haken „Zusätzlich das PDF der Rechnung verwenden“ oder
  Nur-PDF-Modus), bleibt dieser Druck die Sichtseite. Fehlt er, wird die Seite
  neu gebaut.
- **Immer neu erzeugen:** Die Sichtseite kommt immer aus dem Layout-Editor,
  auch wenn ein Druck-PDF daneben liegt.

**Hinweis.** Das Layout (Abschnitt 5) gilt nur, wenn die Sichtseite neu erzeugt
wird. Die strukturierten Daten (XML) ändert das Sichtbild nicht.

### XRechnung-Liste

Unter Einstellungen → Ausgabe schaltest du **XRechnung zusätzlich erzeugen**
ein und pflegst eine einfache Liste: je Eintrag Name des Käufers und/oder
Kundennummer und optional eine Leitweg-ID (BT-10). Trifft Name oder Nummer
einer Rechnung, legt Fakturafalter zusätzlich zur ZUGFeRD-PDF eine XRechnung
(CII, lokal mit KoSIT geprüft) ab. Die Ablage wählst du daneben: im Ausgang
neben der PDF oder im Unterordner `XRechnung`. Die Leitweg-ID aus der Quelle
hat Vorrang; die Liste füllt sie nur, wenn die Datei keine mitbringt.

Mit Haken startet die Verarbeitung, sobald PDF und CSV bzw. XML mit gleichem
Namen im Eingang liegen. Bis dahin zeigt die Karte „Zu tun“, dass auf das
Gegenstück gewartet wird. Kommt die zweite Datei nicht, geht die erste nach
der eingestellten Wartezeit (Standard 10 Minuten, 0 = nicht warten) allein
in den Lauf (Paarung über die Rechnungsnummer).

Während der Verarbeitung siehst du den Fortschritt (zum Beispiel
„Rechnung 3 von 12 · Prüfen mit KoSIT“).

![Fortschrittsanzeige: Rechnung 3 von 12, Schritt Prüfen mit KoSIT](bilder/fortschritt.png)

Status kurz:

- **Erstellt / ok** – E-Rechnung liegt im Ausgang.
- **Zu prüfen** – etwas Unklares oder Unvollständiges; die Datei geht nicht
  ungesehen raus.
- **Fehler** – Erzeugung oder lokale Nachprüfung ist gescheitert. Begründung
  liegt bei den Dateien im Ordner `Fehler`, technische Details in der Logdatei.

### Prüfansicht

![Prüfdialog: Abweichung oder Hinweis zur Rechnung](bilder/pruefen.png)

Über die Karte **Zu tun** bzw. **Prüfen** öffnest du die Prüfansicht. Hinweise
erscheinen in der Oberfläche und im Protokoll, **ohne** extra Fenster.

Dort kannst du die Rechnung ansehen, verwerfen (Dateien nach `Fehler`) oder –
je nach Fall – mit einem neuen Sichtbild erstellen lassen. Die Pflichtprüfung
läuft dabei erneut. Technische Details stehen in der **Logdatei** (Schaltfläche
„Logdatei öffnen“ in der Prüfansicht, oder der Ordner `logs/` neben der
Konfiguration).

### Rechnungsnummer aus dem Dateinamen (ab 1.0.0-rc7)

Die Rechnungsnummer kommt aus deiner Warenwirtschaft (ERP): aus einer Spalte
der CSV/Excel-Datei **oder** aus dem Dateinamen. Ordnest du im Assistenten
keine Spalte als Rechnungsnummer zu, gilt der **Dateiname ohne Endung**:
`RE-2026-0042.csv` → Rechnungsnummer `RE-2026-0042` →
`RE-2026-0042_zugferd.pdf`. Der Assistent zeigt das in einer Hinweiszeile
(„Keine Rechnungsnummer zugeordnet – der Dateiname wird verwendet: …“) und in
der Spalte Pflichtangaben („✓ aus dem Dateinamen“); Prüfansicht und Logdatei
nennen es als Info. Einen Schalter dafür gibt es nicht.

- Der Name wird nur außen getrimmt, sonst unverändert übernommen (Leerzeichen,
  Umlaute, Länge). Der Name der Ausgabedatei wird wie immer bereinigt
  (ä → ae, Sonderzeichen → `_`).
- **Eine Datei = eine Rechnung.** Ergibt eine Datei mehrere Rechnungen (z. B.
  mehrere Kopfzeilen bei Satzart K/P), ist das ein **Fehler**: es wird nichts
  erzeugt, die Meldung nennt den Weg (Rechnungsnummer im Assistenten zuordnen
  oder je Rechnung eine Datei exportieren). Weichen im normalen Aufbau
  Kopfwerte ab (z. B. zwei Rechnungsdaten), geht die Datei nach „Zu prüfen“
  mit dem Zusatz „stehen mehrere Rechnungen in der Datei?“.
- **Gleicher Dateiname zweimal:** Schreibt deine Warenwirtschaft jedes Mal
  `export.csv`, geht die Datei **ab dem 2. Lauf nach „Zu prüfen“** (Nummer
  `export` schon erzeugt bzw. Ausgabe existiert). Die Warenwirtschaft muss die
  Datei je Rechnung eindeutig benennen. Zwei Dateien mit gleichem Namen im
  selben Lauf (z. B. `.csv` und `.xlsx`) sind ein Fehler.
- Prüfmuster, Lückenwarnung und Dateinamen-Muster (siehe unten) gelten für die
  Nummer aus dem Dateinamen genauso.
- Ist eine Spalte zugeordnet, aber leer, bleibt es ein Fehler („Rechnungsnummer
  fehlt“); der Dateiname springt dann nicht ein.
- *nicht unterstützt:* PDF- und XML-Eingang – dort muss die Nummer im Druck bzw.
  in der XML stehen. Das eingebaute Standardprofil braucht weiter die Spalte
  `Rechnungsnummer`.

### Dateiname und Rechnungsnummer (ab 0.9.5)

Die Rechnungsnummer kommt **immer aus der Quelle**, also aus deiner
Warenwirtschaft (Spalte, Dateiname oder XML). Fakturafalter vergibt keine
Nummern und ändert sie nie. Unter
**Einstellungen → Ausgabe → „Dateiname und Rechnungsnummer“** stellst du je
Belegart (Rechnungen, Gutschriften) ein:

- **Dateiname der ZUGFeRD-PDF** und der XRechnung-XML mit Platzhaltern:
  `{rechnungsnummer}`, `{jahr}`, `{monat}`, `{tag}`, `{datum}` (JJJJ-MM-TT),
  `{kundennummer}`, `{kunde}` (Name, gekürzt auf 40 Zeichen), `{belegart}`
  (Rechnung, Gutschrift …), `{belegart_kurz}` (RE, GS …). Beispiel:
  `{jahr}_{rechnungsnummer}_{kunde}` → `2026_2026000101_Feinmechanik_Beispiel_GmbH.pdf`.
  Umlaute werden umschrieben (ä → ae), Zeichen, die Windows oder Linux nicht
  mögen, durch `_` ersetzt. Die Vorschau unter den Feldern zeigt das Ergebnis
  beim Tippen. Leer = wie bisher (`<Nummer>_zugferd.pdf`); bei Gutschriften
  heißt leer „wie bei Rechnungen“. Ab 1.0.0-rc7 werden Umlaute auch ohne
  Muster umschrieben (`März` → `Maerz`, vorher `M_rz`).
- **Prüfmuster** (optional): `JJJJ` = Jahr, `JJ` = Jahr zweistellig,
  `MM` = Monat, `#` = eine Ziffer, `*` = beliebige Zeichen, alles andere wörtlich
  (Groß-/Kleinschreibung egal). Beispiele: `JJJJ######` für `2026000101`,
  `RE-JJJJ-####` für `RE-2026-0042`, `GS-JJJJ-####` für Gutschriften. Passt
  eine Nummer nicht, geht die Rechnung nach **Zu prüfen**.
- **Lücken melden** (nur mit Prüfmuster mit `#`): Fehlen Nummern zwischen der
  letzten bekannten und der neuen (der letzte `#`-Block zählt, Jahr bzw.
  Präfix bilden den Kreis), erscheint eine **Warnung**. Die Rechnung läuft
  trotzdem durch – Lücken sind erlaubt.

Doppelte Rechnungsnummern hält Fakturafalter wie bisher immer an. Gibt es eine
Datei mit dem gebildeten Namen schon im Ausgang, wird nichts überschrieben: die
Rechnung geht nach „Zu prüfen“. In der `konfiguration.yaml` steht das unter
`optionen.nummernkreise` (Beispiel als Kommentar in `beispiele/konfiguration.yaml`);
ohne diesen Block bleibt alles wie bisher.

## 8. Absenderprofil

Diese Felder musst du typischerweise ausfüllen, wenn der Verkäufer nicht schon
vollständig in der CSV bzw. XML steht:

| Feld im Profil | Warum | Quelle |
|---|---|---|
| Firmenname | Name des leistenden Unternehmers | § 14 Abs. 4 Nr. 1 UStG; EN 16931 BT-27 |
| Straße und Hausnummer, PLZ, Ort | Vollständige Anschrift des Verkäufers | § 14 Abs. 4 Nr. 1 UStG; EN 16931 BT-35, BT-38, BT-37, Land BT-40 (Standard: DE) |
| USt-IdNr. **oder** Steuernummer | Steuerliche Identifikation des Verkäufers | § 14 Abs. 4 Nr. 2 UStG; EN 16931 BT-31 bzw. BT-32 |
| Handelsregister | Nur nötig, wenn du **keine** USt-IdNr. angibst, sondern nur die Steuernummer | EN 16931, BR-CO-26 (BT-30) |
| Kleinunternehmer (Schalter, ab 0.9.7) | Alle Rechnungen ohne Umsatzsteuer mit Hinweis nach § 19 UStG; siehe Abschnitt 11 | § 19 UStG; EN 16931 Kategorie E |
| IBAN | Bei Zahlung per Überweisung | EN 16931, BR-61 (BT-84) |

Freiwillig, aber sinnvoll: BIC, Adresszusatz (BT-36), Ansprechpartner, Telefon
und E-Mail. Für den üblichen B2B-Einsatz mit ZUGFeRD (Profil EN 16931) sind
sie nicht Pflicht. Sie werden erst relevant, wenn du später an Behörden
XRechnungen schickst.

Die Angaben zum **Käufer**, das Rechnungsdatum, die Rechnungsnummer, das
Leistungsdatum, die Positionen und die Summen kommen bei CSV und XML aus den
Daten. Auch sie sind Pflicht (§ 14 Abs. 4 Nr. 1 und 3–8 UStG; EN 16931 unter
anderem BT-1, BT-2, BT-72 oder BG-14, BG-25, BG-23). Fehlt etwas oder stimmt
eine Summe nicht, geht die Datei nach `Pruefen` oder `Fehler`.

Quellen: [§ 14 Abs. 4 UStG](https://www.gesetze-im-internet.de/ustg_1980/__14.html);
EN 16931-1 (Pflichtfelder und BR-61, BR-CO-25, BR-CO-26).

## 9. Nur PDF

<a id="nur-pdf"></a>

Fakturafalter kann aus einem fertigen Rechnungsdruck eine gültige ZUGFeRD-Rechnung
erzeugen: allein aus einem Druck-PDF mit Textebene (keine reinen Scans, keine OCR).
Das Layout lernst du einmal an, danach gilt derselbe Ablauf über den Eingangsordner
und dieselben Pflicht- und Validierungsprüfungen wie bei CSV und XML. Bei Unsicherheit
landet die Rechnung in „Zu prüfen“.

CSV- oder XML-Export ist zuverlässiger und der bessere Weg. Die Erkennung hängt am
angelernten Layout und kann fehlgehen; die Vorlage muss zum Druck passen, und die
Ergebnisse solltest du kontrollieren, bevor du sie verschickst.

### Wann Nur PDF gut funktioniert

Am besten klappt es, wenn die Rechnungstabelle im Druck sauber aufgebaut ist:

- **Klare Spalten:** Jede Angabe (Menge, Einheit, Einzelpreis, Steuersatz, Betrag) steht in einer eigenen Spalte,
  die Spalten liegen auf jeder Seite an derselben Stelle, und eine Überschrift sagt, was drinsteht.
- **Eine Zeile je Position:** Menge, Preis und Betrag einer Position stehen in derselben Zeile. Längere
  Beschreibungen dürfen darunter umbrechen; Zwischensummen oder Überträge mitten in der Tabelle machen das Lesen
  schwerer.
- **Gleichmäßige Zeilen:** Zahlen immer im selben Format (z. B. `1.234,56`), keine Zahl und kein Text in einer
  Zelle (z. B. „10 Stk“ in der Mengenspalte).
- **Ein Summenblock mit erkennbaren Zeilen:** Netto, Umsatzsteuer und Rechnungsbetrag jeweils in einer eigenen
  Zeile mit Bezeichnung und Betrag; ab 1.0.0-rc5 auch die USt je Steuersatz sowie ein Abzug oder Zuschlag auf die
  ganze Rechnung jeweils in einer eigenen Zeile (siehe [Neu in 1.0.0-rc5](#neu-in-100-rc5)).

Passt der Druck nicht dazu, liest Fakturafalter nicht einfach weiter: Was nicht exakt aufgeht, kommt nach
„Zu prüfen“. Wenn du den Druck in deiner Warenwirtschaft (ERP) anpassen kannst, lohnt sich eine einfache,
gleichmäßige Tabelle. Noch besser ist ein CSV- oder XML-Export.

### Anlernen

Unbekannte Druck-PDFs landen in einer Warteschlange. Das Hauptfenster zeigt
dann zum Beispiel „8 Rechnungen warten aufs Anlernen“. Über **Anlernen**
öffnest du den Assistenten.

![Anlern-Assistent: Pflichtangaben an einer fiktiven Rechnung markieren](bilder/assistent-pdf.gif)

![Anlern-Assistent: Druck-PDF und vorgeschlagene Rechnungsdaten](bilder/anlernen.png)

Typischer Ablauf:

1. **Bereiche festlegen** (freiwillig): Rahmen um Anschrift, Rechnungskopf,
   Positionstabelle, Summen und Zahlungsbedingungen ziehen. Gelesen wird dann
   nur in diesen Rahmen.
2. **Absender prüfen**, falls er aus dem Druck erkannt wurde, oder den
   passenden Absender wählen. Im Nur-PDF-Modus kommt der Verkäufer typischerweise
   aus der Vorlage bzw. dem Absenderprofil.
3. **Rechnungsdaten:** Grün heißt erkannt. Jedes Feld mit „Passt“ bestätigen.
   Fehlt etwas, das Feld anklicken und den Wert im PDF anklicken oder eintippen.
4. **Positionen:** Tabelle und Spalten prüfen. Die Summe der Positionen muss
   zum Netto passen. Ab 1.0.0-rc4 gibt es weitere freiwillige Spalten wie Rabatt,
   Zuschlag, Bestellposition, GTIN und Herkunftsland (siehe
   [Neue Positionsspalten](#pdf-anlernen-neue-positionsspalten)).
5. **Speichern & nächste PDF.** Ab der zweiten Rechnung desselben Layouts ist
   fast alles erkannt.

Weitere Felder (Bemerkung, Auftrags- oder Projektnummer, Zahlbetrag,
Lieferanschrift, ab 1.0.0-rc4 auch Fälligkeitsdatum, Rundungsbetrag, Telefon
des Kunden, ab 1.0.0-rc5 in der Gruppe **Summenblock** die USt-Zeilen je
Steuersatz sowie Abzug und Zuschlag auf die ganze Rechnung …) fügst du unter
**Weiteres Feld hinzufügen …** hinzu und legst sie mit einem Rahmen fest. Rahmen lassen sich auf der Seite wählen, verschieben,
in der Größe ändern und löschen (ab 1.0.0-rc3, siehe
[PDF-Anlernen: weitere Felder und Rahmen](#pdf-anlernen-weitere-felder-und-rahmen)).

Nach mehreren Rechnungen in Folge ohne Korrektur (Standard: 5) kannst du unter
Einstellungen → Eingang & Vorlagen **„Automatisch, ohne Nachfrage“**
einschalten. Ab dann reicht das PDF allein. Pflichtangaben- und Summenprüfung
laufen trotzdem bei jeder Rechnung.

Die Vorlage gilt für ein festes Layout. Ändert sich der Druck (anderes Programm,
stark verschobene Felder), lernst du das Layout neu an.

### Selbstkontrolle

Nach dem Speichern einer Vorlage prüft die App, ob sie die bestätigten Felder
mit den neuen Regeln wieder genauso liest. Weicht etwas ab, merkt sie sich das
in der Vorlage – nicht nur für die nächste PDF derselben Sitzung.

Spätere Rechnungen dieses Absenders halten in der Prüfansicht an; die
betroffenen Felder tragen den Hinweis „prüfen“. Im Anlern-Assistenten
sind die Felder ebenso markiert. Für die Positionen (es gibt keine einzelne
Feldzeile) steht der Hinweis an der Sektion „Positionen“.

Wenn du die Abweichung geprüft und für in Ordnung befunden hast, kannst du
in der Prüfansicht **Felder bestätigen** wählen. Die offene Selbstkontrolle
der Vorlage wird dann ausgetragen. Dasselbe geschieht automatisch, sobald
eine erneut angelernte PDF desselben Absenders das Feld wieder richtig liest.
Vorlagen ohne diesen Eintrag (bis Version 0.8.0) gelten als bestätigt.

### Adresszusatz beim Käufer

In der Käuferanschrift liest die App Zusatzzeilen zwischen Firmenname und Straße
so (Beschluss 23.11.2026):

- **Abteilung, c/o, Gebäude** und ähnliche Vermerke unter dem Namen werden
  **Adresszeile 2 (BT-51)**. Eine zweite solche Zeile wird **Adresszeile 3 (BT-163)**.
- **„z. Hd.“ / „zu Händen“ / „Attn.“** geht in die **Kontaktstelle (BT-56)**,
  nicht in den Firmennamen (BT-44).
- Steht über der Straße nur ein Vermerk, kein Firmenname, bleibt der Vermerk
  im Namen (wie bisher). Die Rechnung hält mit dem Hinweis „prüfen“ an.

Im Anlern-Assistenten siehst du Kontaktstelle und Adresszeile 3 als eigene
Felder. Wenn du Name oder Zusatz änderst, bleiben sie stehen und können
korrigiert werden. In der erzeugten Rechnung stehen sie in der CII-Anschrift
(`ram:LineTwo`, `ram:LineThree`) bzw. als Ansprechpartner
(`DefinedTradeContact/PersonName`) und im Sichtteil.

Die Lieferanschrift kommt im Betrieb nicht vor und wird nicht angelernt.

## 10. Gutschrift

Gemeint ist die kaufmännische **Gutschrift / Credit Note, Typ 381**
(UNTDID 1001), nicht die Selbstfakturierung nach § 14 Abs. 4 Nr. 10 UStG
(Typ 389).

In EN 16931 sind die Beträge einer Gutschrift **positiv**; das Vorzeichen
steckt in der Belegart (BR-27). Eine Berichtigung muss sich eindeutig auf die
ursprüngliche Rechnung beziehen (§ 31 Abs. 5 UStDV). Deshalb verlangt
Fakturafalter bei Typ 381 und 384 die Nummer der Ursprungsrechnung (BT-25).
Fehlt sie, oder ist der Rechnungsbetrag nicht positiv, hält die Pflichtprüfung
die Datei an – mit einem Hinweis, ohne Popup.

Per **CSV oder XML** erzeugst du Gutschriften mit Belegart 381 und einer
Spalte bzw. einem Feld für BT-25 (siehe [csv-format.md](csv-format.md)).

Rechnest du im **Gutschriftverfahren** ab (der Kunde stellt die Abrechnung aus,
Typ 389), trägst du in der Spalte „Belegart“ `389` oder „Gutschriftverfahren“
ein (ab 1.0.0-rc4). Das Wort „Gutschrift“ allein bleibt 381.

### Im Nur-PDF-Modus anlernen

Im Anlern-Assistenten gibt es unter **Rechnungsdaten** die Sektion **Gutschrift**
mit zwei freiwilligen Feldern. Beide haben den Knopf „Bereich ziehen“
(Rahmen um den Wert in der PDF):

- **Belegart: Titel im Druck.** Rahmen um den Titel (zum Beispiel das Wort
  „Gutschrift“ oder „Rechnung“) ziehen. Steht im Titel das Wort „Gutschrift“,
  setzt Fakturafalter die Belegart 381, sonst 380. Ohne diesen Rahmen bleibt
  es bei einer normalen Rechnung (380).
- **Bezug: Nummer der Ursprungsrechnung.** Nur bei einer Gutschrift nötig.
  Rahmen um die Bezugszeile ziehen (zum Beispiel „NB-26-0990 vom 01.10.2026“).
  Die Nummer wird zu BT-25, ein Datum in derselben Zeile zu BT-26.

Ein Hinweis unter den Feldern sagt, welche Belegart erkannt wurde. Fehlt bei
einer Gutschrift der Bezug, erinnert der Hinweis daran, den Rahmen zu ziehen –
ohne Bezug darf die Gutschrift nicht einfach rausgehen.

**Weicht der Kopf der Gutschrift vom üblichen Rechnungslayout ab**
(anderer Titel, andere Position der Bezugszeile, verschobene Felder), lernst du
die Gutschrift als **eigene Vorlage** an, nicht in dieselbe Vorlage wie die
normalen Rechnungen. Sonst trifft die Erkennung den Titel oder den Bezug nicht
zuverlässig.

Nach dem Anlernen gilt dasselbe für weitere Gutschriften desselben Layouts,
sobald „Automatisch, ohne Nachfrage“ eingeschaltet ist. Prüfe die erste
automatisch erzeugte Gutschrift trotzdem in der Prüfansicht, bevor du sie
verschickst.

## 11. Steuer-Sonderfälle, Fremdwährung und Leitweg-ID (ab 0.9.7)

### Steuerfälle

Neben der Regelbesteuerung (19 % / 7 %, Kategorie S) erzeugt Fakturafalter diese Fälle:

| Fall | Kategorie | Pflicht auf der Rechnung | Was Fakturafalter prüft |
|---|---|---|---|
| Reverse Charge (§ 13b UStG) | AE | Hinweis „Steuerschuldnerschaft des Leistungsempfängers“ | USt-IdNr. oder Steuernummer des Verkäufers, USt-IdNr. des Käufers empfohlen |
| Innergemeinschaftliche Lieferung | K | Hinweis auf die Steuerbefreiung | USt-IdNr. von Verkäufer **und** Käufer, Lieferland in einem anderen EU-Land |
| Ausfuhr (Drittland) | G | Hinweis auf die Steuerbefreiung | USt-IdNr. des Verkäufers |
| Nicht im Inland steuerbar | O | Hinweis | keine anderen Kategorien in derselben Rechnung; die USt-IdNr. bleibt nur in der XML weg (BR-O-02), der Briefkopf zeigt sie weiter |
| Kleinunternehmer (§ 19 UStG) | E | „Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.“ | kein Steuersatz > 0 in den Daten |

Ein Verkäufer mit Sitz im Ausland wird nicht unterstützt.

- **Gemischte Rechnungen** (z. B. eine Bauleistung mit Reverse Charge und eine Lieferung mit 19 %) gehen, wenn der
  Steuerfall je Position in den Daten steht. Nur „nicht steuerbar“ (O) darf nicht gemischt werden.
- **Den Hinweistext** nimmt Fakturafalter aus den Daten (Spalte bzw. Feld „Steuerhinweis“). Fehlt er, setzt es
  den Standardtext des Falls ein.
- **CSV:** In der Steuerspalte dürfen neben Sätzen auch Kennzeichen stehen („RC“, „igL“, „EX“, „§19“ usw.); im
  CSV-Assistenten wählst du je Wert den Fall. Siehe [csv-format.md](csv-format.md#steuerfälle-und-fremdwährung-ab-097).
- **XML:** Die Kategorien AE/K/G/O/E werden aus ZUGFeRD/XRechnung (CII und UBL) übernommen.

**Kleinunternehmer:** Einstellungen → Absender, Haken **„Kleinunternehmer (§ 19 UStG)“**. Dann steht auf jeder
Rechnung der § 19-Hinweis, in den Summen nur der Gesamtbetrag. Für die E-Rechnung braucht der Absender eine
USt-IdNr. oder eine Steuernummer **mit** Handelsregisternummer (BR-CO-26); fehlt das, hält
Fakturafalter mit einem Hinweis an. Liefert eine Quelle trotzdem einen Steuersatz über 0 %, geht die Rechnung
nach „Zu prüfen“ – nichts wird still überschrieben.

### Im Nur-PDF-Modus anlernen

Der Anlern-Assistent hat dafür den Bereich **„Steuerhinweis & Kennungen“** (Schritt 1, freiwillig): Rahmen um
den Steuerhinweis, die USt-IdNr. des Kunden, Land, Leitweg-ID, Währung und Kurs ziehen. Ohne Rahmen sucht
Fakturafalter den Hinweis, die Währung an den Beträgen und eine Kurszeile („1 EUR = 1,0850 USD“) selbst.

Unter **Positionen** wählst du den **Steuerfall**:

- **Steuerspalte im Druck** (z. B. „19 %“, „0 %“, „RC“): Die Spalte als **„USt-Satz“** zuordnen (Spaltenrahmen).
  Je Wert erscheint eine Auswahl, was er bedeutet. „0 %“ ohne Kennzeichen gilt als „aus dem Steuerhinweis je
  Rechnung“ – so liest dieselbe Vorlage Reverse-Charge- und igL-Rechnungen. Gemischte Rechnungen gehen.
- **Satz nur in den Summen:** ein Steuerfall je Rechnung. Bei „automatisch“ entscheidet der Steuerhinweis im
  Druck; fehlt er, gilt der Satz aus der Summenzeile („zzgl. 19 % USt“).
- **Fester Fall** (z. B. Kleinunternehmer): in der Auswahl festlegen. „Kleinunternehmer“ setzt auch den Schalter
  am Absender.

Widerspricht der Druck der Vorlage (Hinweis „Reverse Charge“, aber Umsatzsteuer berechnet, oder umgekehrt),
geht die Rechnung nach „Zu prüfen“. Eine Auslandsanschrift erkennt Fakturafalter, wenn unter „PLZ Ort“ eine
Landzeile steht („Österreich“, „Schweiz“, „USA“); das Land wird dann zum Käuferland (BT-55).

Ein durchgespieltes Beispiel mit allen Fällen liegt in [beispiele/steuerfaelle](../beispiele/steuerfaelle/README.md).

### Fremdwährung

Rechnungen in einer anderen Währung als EUR (Feld „Währung“, BT-5) brauchen die Umsatzsteuer zusätzlich in EUR
(§ 14 Abs. 4 Nr. 8 und § 16 Abs. 6 UStG, Art. 230 MwStSystRL). Fakturafalter nimmt dafür

- den **Kurs** „1 EUR = x Fremdwährung“ aus den Daten (Spalte/Feld „Kurs“, optional „Kursdatum“) oder
- die **Umsatzsteuer in EUR** (BT-111) aus den Daten.

Fakturafalter **ruft keinen Kurs ab**. Fehlt beides, geht die Rechnung nach „Zu prüfen“. Stehen beide da und
passen nicht zusammen, ebenso. Die XML erhält die Steuerwährung EUR (BT-6) und den Betrag in EUR (BT-111), die
Sichtseite zeigt „Gesamtbetrag USD“ und „Umsatzsteuer in EUR: … (Umrechnungskurs …)“. Warnungen (ohne Anhalten):
SEPA-Zahlung bei Fremdwährung, Kursdatum älter als zwei Monate.

### Leitweg-ID

Die Leitweg-ID (BT-10) kommt aus der Quelle (Feld „Leitweg-ID“) oder, wenn die Quelle keine mitbringt,
aus einem treffenden Eintrag der XRechnung-Liste in den Einstellungen.
Fehlt beides, dient wie bisher die Kundennummer als Käuferreferenz. Sieht der Wert wie eine Leitweg-ID aus (z. B. `04011000-12345-03`), prüft Fakturafalter Aufbau und
Prüfziffer (Mod 97-10) streng; eine falsche Leitweg-ID geht nach „Zu prüfen“. Andere Werte (Kundennummern)
werden nicht als Leitweg-ID geprüft.

## 12. Einstellungen, Logs und Updates

Alle dauerhaften Optionen erreichst du über **Einstellungen** (Strg+,). Links
sechs Bereiche, unten **Speichern**. Was du in der Ersteinrichtung festlegst,
änderst du hier später.

- **Allgemein:** Start, Infobereich, Sprache, Farbschema, Datenschutz und Updates.
- **Absender:** dein Unternehmen und **Layout gestalten…** (Abschnitte 5 und 8).
- **Eingang & Vorlagen:** Format CSV, XML oder Nur PDF, Profile, Assistenten
  und Anlernen (Abschnitte 3, 4 und 9).
- **Ausgabe:** Sichtbild, XRechnung-Liste, Dateinamen und Nummernkreise
  (Abschnitt 7).
- **Prüfung:** „Nach Erstellung prüfen“ (Abschnitt 6).
- **Ordner:** Arbeitsordner, einzelne Ordner, Protokollordner, Netzlaufwerk.

### Start, Sprache und Farbschema

Unter **Allgemein → Start und Hintergrund**:

- **Mit dem System starten** – Fakturafalter wird nach der Anmeldung
  automatisch gestartet.
- **Minimiert im Infobereich (Tray) starten** – das Fenster bleibt unsichtbar,
  bis du das Symbol anklickst. Dasselbe erreicht `--minimiert` (Abschnitt 13).
- **Fenster schließen = im Tray weiterlaufen** (Standard an) – das
  Schließen-Kreuz versteckt das Fenster; die Überwachung läuft weiter.
  Beenden geht über das Tray-Menü. Das Tray-Symbol zeigt die Zahl offener
  Aufgaben.

Unter **Darstellung** wählst du die **Sprache** (Deutsch oder English) und das
**Farbschema** (Wie System, Hell, Dunkel). Beides gilt nach **Speichern**; das
Fenster wird neu aufgebaut.

**Hinweis.** Fehlt auf dem System ein Infobereich, sind die Tray-Schalter
ausgegraut. Ein zweiter Start holt typischerweise das bestehende Fenster nach
vorn (eine Instanz).

### Ordner

Unter **Ordner** liegt der **Arbeitsordner** mit den Unterordnern Eingang,
Ausgang, Erledigt, Pruefen, Fehler und Protokoll (Abschnitt 2). Mit **Ordner
einzeln festlegen** kannst du diese Pfade getrennt setzen, etwa den Eingang auf
ein Netzlaufwerk. Den Ort von `protokoll.tsv` änderst du unter
**Protokollordner**.

**Hinweis.** Liefert das Netzlaufwerk Dateisystem-Ereignisse nicht zuverlässig,
setze **Eingang liegt auf Netzlaufwerk**. Fakturafalter fragt den Ordner dann
regelmäßig ab (Polling). Alternativ startest du mit `--polling`.

### Logs und Anonymisieren

Die Logdatei liegt im Ordner `logs/` neben der Konfiguration
(rotierend, typisch 1 MB × 5 Dateien). Dort stehen die technischen Details,
nicht in der Oberfläche. Du öffnest sie über die Prüfansicht oder den Ordner
neben der Konfiguration.

Unter Einstellungen → Allgemein → Datenschutz kannst du **„Logs anonymisieren“**
einschalten. Dann erscheinen Namen, Anschriften, IBAN, USt-IdNr., E-Mail-Adressen
und Beträge als Platzhalter wie `[Name]` oder `[IBAN]`. Das gilt ab dem
Einschalten; ältere Zeilen bleiben unverändert. Gut, bevor du ein Log
weitergibst.

Das Protokoll `protokoll.tsv` im Ordner `Protokoll` ist keine Logdatei und
bleibt vollständig.

### Updateprüfung

Beim Start fragt Fakturafalter im Hintergrund bei GitHub nach, ob es eine
neuere Version gibt. Das ist der einzige Netzzugriff der App: Abgefragt wird
nur die aktuelle Versionsnummer, gesendet werden keine Daten. Ohne Netz bleibt
es still. Gibt es eine neuere Version, erscheint ein Hinweis mit Link zur
Release-Seite; heruntergeladen oder installiert wird nichts.

Einstellungen → Allgemein → **Updates**: „Beim Start nach Updates suchen“
(Standard an) abschalten, „Pre-Releases einbeziehen“ (Standard aus) oder
**Jetzt prüfen**. Im Hintergrundmodus (`--headless`) steht ein Hinweis nur in
der Logdatei.

## 13. Kommandozeile

Auf der Kommandozeile steuerst du dieselbe Verarbeitung ohne oder mit
Oberfläche. Unter **Linux** (AppImage) heißt das Programm `fakturafalter`.
Unter **Windows** startet `Fakturafalter.exe` nur die Oberfläche; für Skripte
und Prüfungen nutzt du `fakturafalter-cli.exe` im selben Ordner.

Ohne weiteren Schalter startet die Oberfläche. Typische Aufrufe:

    fakturafalter
    fakturafalter --config konfiguration.yaml --einmal
    fakturafalter --config konfiguration.yaml --headless
    fakturafalter --pruefe datei.pdf datei.xml
    fakturafalter --dateien a.csv b.pdf

Unter Windows ersetzt du `fakturafalter` durch `fakturafalter-cli.exe`.

| Schalter | Wirkung |
| --- | --- |
| `--config` / `-c` | Konfigurationsdatei (YAML). Ohne Angabe: `./konfiguration.yaml`, sonst der portable bzw. Benutzerordner. |
| `--einmal` | Eingang einmal abarbeiten und beenden. |
| `--headless` | Dauerhaft überwachen, ohne Oberfläche (Dienst/Autostart). |
| `--dateien` | Nur die genannten Dateien verarbeiten; die Originale bleiben liegen. |
| `--pruefe` | Vorhandene PDF/XML lokal mit Mustang/veraPDF und KoSIT prüfen (Abschnitt 6). |
| `--gui` | Oberfläche starten (Standard, wenn kein anderer Modus gesetzt ist). |
| `--minimiert` | Oberfläche nur im Infobereich starten. |
| `--polling` | Ordner abfragen statt Dateisystem-Ereignisse (Netzlaufwerke). |
| `--validieren` | Prüfung nach Erstellung für diesen Aufruf erzwingen. |
| `--ohne-pruefung` | Prüfung nach Erstellung für diesen Aufruf aus. |
| `-v` / `--verbose` | Ausführliche Logausgabe. |
| `--version` | Versionsnummer ausgeben. |

`--einmal`, `--headless`, `--dateien`, `--pruefe` und `--gui` schließen einander aus.

**Hinweis.** Nach `--einmal`, `--headless` oder `--dateien` gilt die Einstellung
„Nach Erstellung prüfen“ (Standard an); `--ohne-pruefung` bzw. `--validieren`
überschreibt sie nur für diesen Aufruf. Im Headless-Betrieb steht ein
Update-Hinweis nur in der Logdatei.

## 14. Häufige Probleme

**Eine Rechnung liegt in „Zu prüfen“ mit „Fehlendes Zeichen: … in der Schrift … nicht enthalten“.**
Die gewählte Schrift hat ein Zeichen nicht, das auf der Rechnung steht. Siehe Abschnitt
[Neu in 1.0.0-rc3 → Schriften](#schriften): eine Schrift mit dem Zeichen wählen oder das Zeichen in der Quelle ersetzen.

**Das Fenster ist weg, das Programm läuft aber weiter.**
„Fenster schließen = im Tray weiterlaufen“ ist an (Standard). Ein Klick auf
das Symbol im Infobereich holt das Fenster zurück; Beenden nur über das
Tray-Menü.

**Dateien auf dem Netzlaufwerk werden nicht erkannt.**
Unter Einstellungen → Ordner den Haken **Eingang liegt auf Netzlaufwerk**
setzen oder mit `--polling` starten (Abschnitte 12 und 13).

**Die Überwachung startet nicht / es fehlt noch etwas.**
Im Hauptfenster oder in den Einstellungen fehlt oft der Arbeitsordner oder
ein Pflichtfeld im Absender. Bei CSV fehlt möglicherweise noch eine Zuordnung.
Erst einrichten, dann den Schalter einschalten.

**CSV oder XML wird nicht verarbeitet.**
Prüfe das Eingangsformat unter Einstellungen → Eingang & Vorlagen. Für CSV
muss eine passende Zuordnung existieren. XML muss ZUGFeRD/Factur-X oder
XRechnung (CII oder UBL) sein. Steht der Haken „Zusätzlich das PDF verwenden“,
wartet die Überwachung auf das Gegenstück.

**Rechnung geht nach „Zu prüfen“.**
Den Hinweis in der Prüfansicht lesen. Häufig: unvollständiges Absenderprofil,
fehlendes Leistungsdatum, Summenabweichung oder Gutschrift ohne Rechnungsbezug.
Details stehen in der Logdatei.

**Rechnung geht nach „Fehler“, Prüfung „ungültig“.**
Den Fehlerbericht im Ordner `Fehler` öffnen (Regel und Kurzbeschreibung).
Den technischen Bericht findest du im Log. Die Datei nicht verschicken,
bis die Ursache behoben ist.

**Prüfung: Werkzeuge fehlen.**
Die fertigen Pakete bringen den Ordner `werkzeuge/` mit. Liegt er nicht neben
dem Programm, erscheint „Prüfung: Werkzeuge fehlen“. Die Rechnung kann trotzdem
erzeugt werden, ist dann aber nicht lokal nachgeprüft.

**PDFs bleiben im Eingang oder landen beim Anlernen (Nur PDF).**
Das Layout ist noch nicht angelernt, oder „Automatisch, ohne Nachfrage“ ist
noch aus. Einmal anlernen, mehrere Rechnungen bestätigen, dann die Automatik
einschalten – und die erzeugte Datei kontrollieren.

**Gutschrift kommt als normale Rechnung raus (Nur PDF).**
Ohne Rahmen um den Titel im Anlern-Assistenten bleibt typischerweise Typ 380.
Siehe Abschnitt 10. Die erste automatisch erzeugte Gutschrift solltest du in
der Prüfansicht gegenprüfen.

**„… nicht verteilt“ oder „vorläufig S 19 % zugeordnet“ bei einem Rabatt (Nur PDF, ab 1.0.0-rc5).**
Ein Abzug oder Zuschlag auf die ganze Rechnung trifft Positionen mit verschiedenen Steuersätzen, und der Druck sagt
nicht, zu welchem Satz er gehört. Fakturafalter verteilt ihn nicht anteilig. Steht der Satz in der Rabattzeile
(z. B. „Rabatt (19 % USt)“) oder druckt die Rechnung die USt-Zeilen je Steuersatz mit Netto, markiere diese im
Anlernen (siehe [Neu in 1.0.0-rc5](#neu-in-100-rc5)). Sonst bleibt die Rechnung in „Zu prüfen“.

**Nur ein Scan, kein Text in der PDF.**
Fakturafalter liest die Textebene der PDF. Eine reine Bilddatei ohne Text
kann es nicht verarbeiten (OCR ist *nicht unterstützt*).

**XRechnung / Leitweg-ID an Behörden.**
Der Standardweg ist ZUGFeRD im Profil EN 16931 und erfüllt die E-Rechnungspflicht
im B2B. Für Behörden trägst du die Leitweg-ID in der Quelle oder in der
XRechnung-Liste ein (Abschnitt 11); eine XRechnung (CII) legt Fakturafalter
zusätzlich ab, wenn der Schalter an ist und Name oder Nummer einen Eintrag trifft.

**„Rechnung in USD … Kurs oder USt in EUR fehlt“.**
Den Kurs oder die Umsatzsteuer in EUR in den Export aufnehmen (Abschnitt 11).
Fakturafalter rechnet nie mit einem selbst geholten Kurs.


## Neu in 1.0.0-rc6

1.0.0-rc6 macht den CSV-Assistenten übersichtlicher und behebt Fehler bei
Textzeilen. CSV-Profile, Layouts und PDF-Vorlagen aus 1.0.0-rc5 bleiben gültig.

### Spalten je Block

- Das Fenster des Assistenten lässt sich auf 1024 × 640 verkleinern. Jede Seite
  rollt, „Zurück“ und „Weiter“ bleiben sichtbar.
- Rechts steht eine schmale Spalte **Pflichtangaben** mit Block und Spalte je
  Feld: grüner Haken und getönte Zeile = zugeordnet, oranges „!“ = fehlt noch,
  graues „○“ = optional. Sind alle zugeordnet, steht darunter grün „Alle
  Pflichtangaben zugeordnet“. Die Zeichen sind im dunklen und im hellen Design
  gut lesbar.
- Ein Hinweis steht in einer Zeile; den ganzen Text zeigt der Tooltip.
- Auch im normalen Aufbau zeigt die Vorschau grün „Alle Pflichtangaben
  zugeordnet“, sobald nichts mehr fehlt.

### Feldliste und Feldnamen

- Die Feldliste beginnt mit der Gruppe **Pflichtangaben** (Bezeichnung, Menge,
  Einzelpreis, Steuer, Rechnungsnummer, Rechnungsdatum, Name des Käufers).
  Die übrigen Gruppen folgen aufsteigend nach BT-Nummer; Zusatzfelder ohne
  eigene BT-Nummer stehen direkt hinter ihrem BT-Feld (z. B. „Name des Käufers
  (Zeile 2)“ hinter BT-44).
- Die Feldnamen folgen den Begriffen der EN 16931: **Käufer** und
  **Verkäufer** statt „Kunde“, zum Beispiel „Name des Käufers“, „Käufer – Ort“,
  „Kennung des Käufers (Kundennummer)“, „Artikelnummer des Verkäufers“ und
  „Artikelnummer des Käufers“. Die Tooltips erklären in einfachen Worten. Die
  Suche findet weiter die alten Wörter wie „Kundenname“; „Käufer“ findet keine
  Felder des Verkäufers mehr.
- Profile, Spaltennamen des Standardformats (z. B. `Kundenname`) und alle
  Dateiformate bleiben unverändert.

### Textzeilen

- Der Schalter **„Vorsätze wie „Beschreibung:“ und „Art.-Nr.“ auf der Rechnung
  weglassen“** steht jetzt im Schritt **Textzeilen** und wird für jeden Aufbau
  gespeichert (siehe [Schnellstart: CSV](#3-schnellstart-csv)).
- Das Textziel „Bezeichnung (BT-153)“ wirkt auch im normalen Aufbau. Eine
  Leerzeile ergibt dabei keine leere Beschreibung mehr in der XML.
- Spalten „Artikel“ und „Beschreibung“ werden als Bezeichnung (BT-153) und
  Beschreibung (BT-154) vorgeschlagen.
- Der Hinweis „Es gibt keinen Kundenstamm mehr“ erscheint nur noch einmal.

## Neu in 1.0.0-rc5

1.0.0-rc5 enthält auch alles aus 1.0.0-rc4 (rc4 wurde nicht einzeln veröffentlicht, siehe
[Neu in 1.0.0-rc4](#neu-in-100-rc4)).

### Summenblock im PDF-Anlernen

Unter **Weiteres Feld hinzufügen …** gibt es die neue Gruppe **Summenblock** mit drei Feldern. Alle sind
freiwillig. Du ziehst jeweils einen Rahmen um die passenden Zeilen im Summenblock; ein Rahmen darf mehrere Zeilen
umfassen. Markierst du keines davon, ändert sich nichts.

- **USt-Zeilen je Steuersatz** (BG-23): z. B. „USt 19 % auf 285,00 54,15“ und „USt 7 % auf 200,00 14,00“. Je
  Zeile liest Fakturafalter den Steuersatz und die Beträge dahinter: ein Betrag ist die Umsatzsteuer, zwei sind
  Netto und Umsatzsteuer, drei sind Netto, Umsatzsteuer und Brutto. Jede Zeile wird exakt gegen die Positionen
  dieses Steuersatzes geprüft. Weicht ein Betrag ab, gibt es den Satz bei keiner Position, oder lässt sich eine Zeile
  nicht lesen (Satz doppelt, Betrag vor dem Satz, zu viele Beträge), kommt die Rechnung nach **Zu prüfen**.
- **Abzug auf die ganze Rechnung (Rabatt)** (BG-20) und **Zuschlag auf die ganze Rechnung (z. B. Fracht)**
  (BG-21): z. B. „abzgl. 3 % Rabatt −12,00“ oder „Fracht 8,50“. Jede Zeile mit Betrag wird ein eigener Eintrag;
  der Text der Zeile ist der Grund, das Vorzeichen im Druck ist egal. In der XML stehen Grund, Betrag und
  Steuersatz; Netto, Summe der Abzüge und Zuschläge, Umsatzsteuer und Brutto (BT-107 bis BT-112) passen dazu.
  Die gedruckten Summen bleiben Kontrollwerte und werden exakt geprüft.

In Schritt 4 (Positionen) zeigt die Summenzeile dann z. B. „Summe Positionen 500,00 − Abzug 15,00 + Zuschlag
0,00 = Netto 485,00“.

### Welcher Steuersatz gilt für einen Abzug oder Zuschlag?

Fakturafalter verteilt einen Abzug oder Zuschlag **nie anteilig** auf mehrere Steuersätze. Der Satz gilt nur,
wenn er eindeutig ist:

1. Die Rechnung hat nur einen Steuersatz: dieser.
2. Die Zeile nennt den Satz mit einem Steuerwort, z. B. „Fracht 8,50 zzgl. 19 % USt“ oder „Rabatt (7 % MwSt)“.
   Ein Prozentwert ohne Steuerwort gehört zum Grund („3 % Rabatt“ ist kein Steuersatz). Hat keine Position den
   genannten Satz, kommt die Rechnung nach **Zu prüfen**.
3. Die markierten USt-Zeilen je Steuersatz mit Netto lösen es auf: Genau bei einem Steuersatz weicht das gedruckte
   Netto um genau diesen Betrag von der Summe der Positionen ab. Das Protokoll nennt das als Info.
4. Sonst kommt die Rechnung nach **Zu prüfen**: „Fakturafalter verteilt Beträge nicht anteilig: bitte den
   Steuersatz angeben (in der Zeile oder über die USt-Zeilen je Steuersatz)“.

Regel 3 gilt auch für CSV-Blöcke mit einem Steuerblock je Steuersatz.

### Rabatt und Skonto

Ein Abzug auf die ganze Rechnung senkt den Rechnungsbetrag. Ein gedrucktes Skonto wird gegen den Rechnungsbetrag
**nach** dem Abzug geprüft; rechnet der Druck das Skonto vom Betrag vor dem Abzug, meldet Fakturafalter das.
Maschinenlesbar (`#SKONTO#` in BT-20) bezieht sich das Skonto auf den ganzen Rechnungsbetrag.

### Layout-Kontrolle bleibt

Ein Abzug, Zuschlag oder eine Anzahlung im Druck, den die Vorlage nicht liest, schickt die Rechnung wie in rc4
nach **Zu prüfen**. Steht auf einer Rechnung desselben Layouts plötzlich ein Rabatt, lernst du das Feld einmal nach.

### Tooltips auf Englisch

Ist die Sprache Englisch (Einstellungen → Allgemein → Sprache), sind jetzt auch alle Tooltips englisch,
einschließlich der Erklärungen zu jedem Feld im CSV-Assistenten, in „Feld suchen …“ und im PDF-Anlernen. Ein
Test sorgt dafür, dass kein Tooltip deutsch bleibt.

### Was sich gegenüber rc4 ändert

- Ein Rabatt oder Zuschlag im Summenblock kam in rc4 immer nach **Zu prüfen**. In rc5 geht er durch, wenn du ihn
  im Anlernen markierst und der Steuersatz eindeutig ist.
- Vorlagen aus rc4 bleiben gültig und lesen genau wie bisher.

## Neu in 1.0.0-rc4

### Summenregel: Quelle hat Vorrang

Fakturafalter übernimmt jeden Betrag, den die Quelle liefert, und prüft ihn exakt. Die App rechnet nur, was
fehlt, kennzeichnet es und prüft auch das Gerechnete gegen alles, was geliefert wurde.

- **Geliefert gilt.** Netto, Umsatzsteuer, Brutto, Anzahlung, Rundungsbetrag und Zahlbetrag aus der Quelle
  werden nie ersetzt. Eine gelieferte 0,00 zählt als Wert. Widersprechen sich zwei Angaben oder passen sie nicht
  auf den Cent zu den Positionen, kommt die Rechnung nach **Zu prüfen**.
- **Fehlende Umsatzsteuer.** Steht in einer CSV- oder Excel-Datei kein Steuerbetrag (weder Summe USt noch
  USt-Betrag je Zeile, Steuerblock, Brutto oder Zahlbetrag), rechnet Fakturafalter die Umsatzsteuer je
  Steuersatz nach EN 16931 (Summe der Zeilen × Satz, kaufmännisch gerundet). Im Protokoll steht die Warnung
  „Umsatzsteuer von Fakturafalter berechnet (keine Steuer in der Quelle)“ mit den Beträgen je Satz.
- **Nur bei vollständiger Einlesung.** Hat Fakturafalter beim Lesen eine Zeile mit Zahlen übersprungen oder war
  eine Zuordnung unsicher, rechnet die App keine Steuer. Die Rechnung kommt mit dem Grund nach **Zu prüfen**.
- **Nur PDF und XML bleiben streng.** Fehlt im Druck oder in der XML die Umsatzsteuer, kommt die Rechnung nach
  **Zu prüfen**. Ein im Druck gelesener Wert wird nie durch einen gerechneten ersetzt.
- **Zahlbetrag** = Brutto − Anzahlung + Rundungsbetrag (BT-114). Anzahlung und Rundungsbetrag übernimmt
  Fakturafalter nur aus der Quelle, nie aus einer Differenz. Eine negative Anzahlung kommt nach **Zu prüfen**.
- **Kopfwerte aus jeder Zeile.** Steht eine Anzahlung oder eine Summe nicht in der ersten Zeile einer Rechnung,
  sondern weiter unten, zählt der erste belegte Wert (Info „aus Zeile n“). Derselbe Wert in jeder Zeile zählt
  einmal; zwei verschiedene Werte führen nach **Zu prüfen**.
- **Steuerblock und Zeilensteuer gemischt.** Liefert die Quelle einen Steuerblock je Satz und nur für einen Teil
  der Zeilen einen USt-Betrag, entscheidet der Steuerblock; die gelieferten Zeilen werden exakt geprüft.

Der CSV- und der Block-Assistent verlangen den Steuerbetrag deshalb nicht mehr. Ist keiner zugeordnet, zeigt der
Assistent einen Hinweis, und du kannst die Einrichtung trotzdem abschließen. Im **PDF-Anlernen** bleibt „Umsatzsteuer“ Pflicht, solange
der Steuerfall normal ist.

### Weitere Felder

28 weitere Felder der EN 16931 lassen sich zuordnen, alle freiwillig. Im CSV- und Block-Assistenten stehen sie in
der Gruppe **Weitere Felder** am Ende der Feldliste. Die Gruppe ist eingeklappt; ein Klick auf die Überschrift
klappt sie auf, „Feld suchen …“ findet die Felder auch eingeklappt. Jedes Feld hat einen Tooltip mit Beispiel.

Darunter sind:

- **Fälligkeitsdatum** (BT-9): festes Datum, bis zu dem gezahlt werden soll. Es hat Vorrang vor dem
  Zahlungsziel in Tagen.
- **Rundungsbetrag** (BT-114): geht in den Zahlbetrag ein (siehe oben).
- **Zahlungsbedingungen (Text)** (BT-20): ersetzt den Standardtext aus dem Profil.
- **Kunde:** Handelsname, Adresszeile 3, Bundesland, Ansprechpartner, Telefon, E-Mail des Ansprechpartners,
  Schema der E-Rechnungsadresse.
- **Lieferanschrift:** Kennung des Lieferorts, Adresszusatz, Adresszeile 3, Bundesland.
- **Codes und Schemas:** Betreff-Code der Bemerkung, Schema der Objektkennung, Grund-Codes für Rabatt und
  Zuschlag (Rechnung und Position), Schema der GTIN, Schema und Version der Klassifizierung.
- **Sonstiges:** Kennung und Registernummer des Zahlungsempfängers, Zahlungsart als Text, Kennung und
  Beschreibung einer Unterlage (zum Link BT-124).

Klingt eine Spalte nach einem Feld, ist aber keinem zugeordnet, nennt der Assistent sie: „Die Spalte „…“ klingt
nach „…“, ist aber keinem Feld zugeordnet und wird nicht verwendet.“ Das ist ein Hinweis, kein Fehler.

Im **PDF-Anlernen** stehen elf dieser Felder unter **Weiteres Feld hinzufügen …**: Fälligkeitsdatum,
Rundungsbetrag, Handelsname, Bundesland, Telefon und E-Mail des Kunden, Kennung, Adresszusatz, Adresszeile 3
und Bundesland der Lieferanschrift sowie die Zahlungsart als Text. Wie bisher legst du sie mit einem Rahmen fest.

### Verkäuferangaben in der YAML-Datei

Handelsname (BT-28), Verkäufer-Kennung (BT-29), weitere rechtliche Angaben (BT-33), Schema der elektronischen
Adresse (BT-34-1), Region (BT-39) und Adresszeile 3 (BT-162) trägst du direkt in die YAML-Datei ein: im Block
`absender` der Konfiguration oder im Block `verkaeufer` eines Profils. Ein Fenster dafür gibt es nicht.

```yaml
verkaeufer:
  handelsname: Muster-Werkstatt
  kennung: LIEF-4711
  rechtliche_angaben: Muster GmbH, Sitz Musterstadt, Amtsgericht Musterstadt HRB 12345
  anschrift:
    region: Bayern
    zeile3: Gebäude C
```

### PDF-Anlernen: neue Positionsspalten

In der Positionstabelle kannst du jetzt auch diese Spalten zuordnen, alle freiwillig: **Rabatt Betrag**,
**Rabatt in %**, **Rabattgrund**, **Zuschlag Betrag**, **Zuschlag in %**, **Zuschlaggrund**, **Bestellposition**
(BT-132), **Artikelnummer des Käufers** (BT-156), **GTIN / EAN** (BT-157) und **Herkunftsland** (BT-159). Die
Spaltenauswahl erklärt jede Spalte im Tooltip. Spaltenüberschriften wie „Rabatt %“, „Ihre Art.-Nr.“, „Bestellpos.“,
„EAN“ oder „Herkunft“ schlägt die App vor.

- Eine GTIN, die in Blöcken gedruckt ist („4 012345 678901“), wird ohne Leerzeichen übernommen.
- Das Herkunftsland darf als Name gedruckt sein („Deutschland“ wird DE). Ist es kein Land, kommt die Rechnung mit
  dem Hinweis „Herkunftsland … (BT-159) ist kein Ländercode“ nach **Zu prüfen**.
- **Ein Rabatt, den die Vorlage nicht liest, geht nicht verloren.** Steht im Druck eine Rabattspalte, die beim
  Anlernen nicht zugeordnet wurde, passen die Zeilen nicht zum Netto, und die Rechnung kommt nach **Zu prüfen**.

### Layout-Kontrolle im Nur-PDF

Beim Anlernen merkt sich die Vorlage, was im Druck steht. Beim Lesen prüft Fakturafalter, ob ein Druck etwas trägt,
das die Vorlage nicht kennt, und schickt ihn dann nach **Zu prüfen**:

- einen anderen Belegtitel (Korrektur, Storno, Gutschrift, Abschlags-, Teil- oder Schlussrechnung, Proforma).
  Die Belegart wird nicht geraten; Typ 384 setzt die App nie aus dem Druck.
- Abzüge ohne Rahmen, zum Beispiel „Anzahlung“, „bereits gezahlt“, „Zuschlag“ oder „Rundung“.
- gedruckte Beträge, die nicht zur Rechnung passen.

Dafür gibt es keine Einstellung. An einer bekannten Vorlage ändert sich nichts, solange der Druck gleich bleibt.

### Belegarten und Steuerhinweis

- **Belegart:** neben 380, 381, 384, 386 und 326 jetzt auch **389** (Gutschriftverfahren, auch
  „Gutschriftverfahren“ oder „Selbstfakturierung“) und die Baurechnungen **875** (Abschlag), **876**
  (Teilschluss) und **877** (Schluss). „Gutschrift“ bleibt 381 (siehe [Abschnitt 10](#10-gutschrift)). Für eine
  XRechnung mit 386 meldet KoSIT eine Warnung (BR-DE-17); Fakturafalter nennt sie im Protokoll.
- **„0 % – laut Steuerhinweis der Rechnung“:** Steht in der Steuerspalte nur „0 %“ und der Grund in einer
  Spalte „Steuerhinweis“, wählst du im CSV-Assistenten diesen Eintrag. Je Rechnung entscheidet dann der Text
  (z. B. Reverse Charge oder innergemeinschaftliche Lieferung).
- **GTIN-Schema 0160** wird nur geschrieben, wenn die Kennung wie eine GTIN aussieht (8, 12, 13 oder 14 Ziffern).

### CSV und Excel: was sich beim Einlesen ändert

- **Summen- und Übertragszeilen:** Eine Zeile mit Menge und Einzelpreis bleibt eine Position, auch wenn sie
  „Summe“, „Gesamt“ oder „Übertrag“ heißt. Ist die Einheit leer, kommt die Rechnung nach **Zu prüfen**. Eine echte
  Summenzeile mit Zahlen wird gegen die Positionen geprüft.
- **Spaltenvorschläge:** „Rechnungsbetrag netto“ wird nie als Brutto vorgeschlagen; „Fälligkeitsdatum“ und
  „zahlbar bis“ werden erkannt; Spaltennamen wie „BT-49-1“ werden als Attribut gelesen.
- **Zeichensatz:** Den DOS-Zeichensatz nimmt Fakturafalter nur noch bei klaren Hinweisen. War die Erkennung
  unsicher, sagt es der Assistent.

### Was sich gegenüber rc3 ändert

- Eine CSV oder Excel-Datei ohne Steuerbetrag kam in rc3 nach **Zu prüfen**. In rc4 geht sie mit gerechneter
  Steuer und Warnung durch, wenn die Datei vollständig gelesen wurde.
- Eine Zeile wie `Gesamt:;10;;15,00` wurde in rc3 als Summenzeile übersprungen. In rc4 bleibt sie eine Position
  und die Rechnung kommt nach **Zu prüfen**.
- Ein im Druck gelesener Wert, der nicht zu den Positionen passt, wurde früher teils ersetzt. In rc4 bleibt er,
  und die Rechnung kommt nach **Zu prüfen**.

## Neu in 1.0.0-rc3

### Rechenweg und exakte Gegenprüfung

Fakturafalter übernimmt die Beträge aus der Quelle und prüft sie exakt. Eine Toleranz gibt es nicht mehr,
auch nicht beim Vergleich mit einem Druck-PDF.

- **Zeilen:** Steht der Positionsbetrag in der Quelle, wird er übernommen und gegengerechnet
  (Menge × Preis ÷ Preiseinheit ± Zu- und Abschläge). Fehlt er, entsteht er aus diesen Teilen.
- **Steuer je Steuersatz:** Die Warenwirtschaften rechnen verschieden. Fakturafalter erkennt den Weg:
  Steuer auf die Summe der Zeilen (EN 16931), Summe der gerundeten Zeilensteuern oder die gelieferten
  Zeilensteuern. Der Weg, der den gelieferten Betrag exakt trifft, gilt; das Protokoll nennt ihn.
- **Mehrere Steuersätze, nur eine Steuersumme:** Der Weg, der die Summe exakt trifft, liefert auch die
  Aufteilung. Treffen zwei Wege die Summe, teilen aber verschieden auf, oder trifft keiner, kommt die
  Rechnung nach **Zu prüfen**.
- **Summen:** Netto, Umsatzsteuer, Brutto und Zahlbetrag werden exakt verglichen. Eine Anzahlung erlaubt
  einen Zahlbetrag unter dem Brutto.
- **XML-Eingang:** Die Umsatzsteuer-Aufschlüsselung der Quelle gilt und wird exakt geprüft. Bis rc2 hat
  die App sie neu gerechnet.
- **Genauigkeit:** Preise und Mengen behalten ihre Stellen (1,549 bleibt 1,549); Nullen am Ende fallen weg,
  mindestens zwei Stellen bleiben (12,2300 wird 12,23). XML und Sichtseite zeigen dieselben Stellen. Ein
  Preis mit mehr als vier Nachkommastellen oder ein Betrag mit mehr als zwei kommt nach **Zu prüfen**.
- Rechnungen, die rc2 mit einem Cent Abweichung als „ok“ erzeugt hat, gehen jetzt nach **Zu prüfen**. Das
  ist gewollt.

### Steuerbetrag und neue Felder

*Ab 1.0.0-rc4 geändert:* Fehlt der Steuerbetrag in einer vollständig gelesenen CSV oder Excel-Datei, rechnet
Fakturafalter ihn und vermerkt das (siehe [Summenregel](#summenregel-quelle-hat-vorrang)). Der folgende Absatz
beschreibt den Stand von rc3.

Jede Rechnung braucht einen Steuerbetrag aus der Quelle. Es genügt eine dieser Angaben: **Summe USt**,
**USt-Betrag je Zeile**, ein **Steuerblock je Steuersatz**, oder Brutto bzw. Zahlbetrag (die Umsatzsteuer
ergibt sich dann aus Brutto − Netto und muss exakt passen). Fehlt alles, kommt die Rechnung mit dem Grund
„Steuerbetrag fehlt in der Quelle“ nach **Zu prüfen**. Ausnahmen: Kleinunternehmer und Rechnungen nur mit
0 %. Der CSV-Assistent bietet **Fertig** erst an, wenn ein Steuerbetrag zugeordnet ist, und sagt sonst
warum. Bestehende Profile laufen weiter; ihre Rechnungen gehen bis zur Zuordnung mit klarem Grund nach
**Zu prüfen**.

Neue Felder in Standardformat, CSV- und Block-Assistent:

- **Zahlbetrag** (BT-115): Betrag, den der Kunde überweisen soll, nach Abzug von Anzahlungen. Nur zum
  Abgleich.
- **USt-Betrag je Zeile:** Umsatzsteuer dieser Zeile in Euro. Fakturafalter übernimmt sie, addiert sie je
  Steuersatz und prüft jede Zeile auf den Cent genau.
- **Steuerblock je Steuersatz** (im Block-Assistenten, Gruppe „Steuer je Steuersatz“): eine Zeile je Satz mit
  Steuersatz, USt-Betrag und optional Netto. Er steht in einem nicht wiederholenden Block und wird nicht
  automatisch zugeordnet.
- **Positionsbetrag:** wird jetzt übernommen und nachgerechnet, nicht mehr nur verglichen.

Im **PDF-Anlernen** ist „Umsatzsteuer“ Pflicht, solange der Steuerfall normal ist (bei Reverse Charge,
innergemeinschaftlicher Lieferung, Ausfuhr, § 19 UStG usw. nicht). Alte PDF-Vorlagen laufen weiter.

### Nachkommastellen bei Preisen

Auf der Seite **Stimmt das Format?** im CSV- und Block-Assistenten wählst du **Nachkommastellen bei
Preisen**: Wie in der Quelle (Standard), 2, 3 oder 4. Die Einstellung gilt nur für Einzelpreise; Beträge,
Steuer und Summen bleiben unverändert. Der Tooltip:

> „Wie in der Quelle“ übernimmt jeden Preis so, wie er in der Datei steht. Nullen am Ende fallen weg: aus
> 12,230000 wird 12,23. Wählen Sie eine feste Zahl, wenn Ihr System zu viele Stellen ausgibt, zum Beispiel
> 12,2299999. Der Preis wird dann auf diese Stellen gerundet. Passen die Summen danach nicht mehr, landet die
> Rechnung unter „Zu prüfen“. Beträge und Summen bleiben, wie sie sind.

Eine feste Zahl rundet kaufmännisch und vermerkt jeden gerundeten Preis. Gibt es weder Positionsbetrag noch
eine Summe zum Gegenrechnen, kommt die Rechnung nach **Zu prüfen**. Im Profil heißt der Schlüssel
`zahlen.preis_stellen`.

### Leere und kaputte Dateien, Prüfausfall

- Eine leere (0 Byte) oder dauerhaft unlesbare Datei hält die übrigen Dateien im Eingang nur kurz auf.
  Danach geht eine leere Datei mit Grund nach `Fehler`, eine unlesbare bekommt einen Fehlerbericht.
- Kaputte Excel- oder Calc-Dateien gehen mit Grund nach `Fehler`.
- Fällt die Prüfung technisch aus, kommt die Rechnung nach **Zu prüfen** (Abschnitt 6).

### CSV und Excel: was neu erkannt wird

- **Bruttopreis:** Heißt die Preisspalte „brutto“ oder „inkl.“, warnt der Assistent. Fakturafalter erwartet
  Nettopreise.
- **Doppelte Spaltennamen** werden eindeutig („Preis“, „Preis (2)“), im Assistenten und beim Lesen gleich.
- **Datum:** `10/02/2026` gilt als mehrdeutig; das Format MM/TT/JJJJ ist wählbar, die Vorschau zeigt den
  Monatsnamen. Datum mit Uhrzeit oder ISO-`T` wird gelesen, die Uhrzeit fällt weg.
- **PLZ ohne führende Null** (Zahl aus Excel, vier Stellen, Land DE) wird ergänzt, mit Hinweis.
- **Vorschläge:** schärfere Spaltennamen; unsichere Treffer sind gelb markiert.
- **Kopfwerte je Rechnung gleich:** Weichen wiederholte Kopfwerte (auch die Währung) innerhalb einer
  Rechnung ab, kommt sie nach **Zu prüfen**. Ein Leistungsdatum je Position wird als Positionsdatum gelesen.
- **Beträge** mit €, EUR, $, CHF oder £, in Klammern `(1,50)` oder mit „−“ werden gelesen. Eine andere
  Währung am Betrag als in der Rechnung führt nach **Zu prüfen**.
- **Zeichensatz und Trennzeichen:** siehe [csv-format.md](csv-format.md#was-das-profil-sonst-zulasst)
  (Byte-Order-Mark, UTF-16, DOS-Zeichensatz, Mac-Zeilenenden, Trennzeichen nach Häufigkeit).
- **Titelzeilen und `sep=;`:** „Kopfzeile steht in Zeile“ gilt auch für CSV, mit Vorschlag. Eine erste Zeile
  `sep=;` setzt das Trennzeichen.
- **Kopfwerte nur in der ersten Zeile:** Folgezeilen ohne Rechnungsnummer gehören zur Rechnung darüber
  (Profil `aufbau.auffuellen: true`); bei Satzart K/P ohne Nummer in den P-Zeilen `aufbau.rechnung_schluessel: fortlaufend`.
  Beträge werden nie aufgefüllt. Der Assistent markiert übernommene Zellen.
- **Fuß- und Summenzeilen:** reine Summen- und Seitenzeilen („Summe“, „Gesamt“, „Seite 1 von 1“) werden
  übersprungen. Textzeilen nach der letzten Rechnungszeile: Standard **Zu prüfen**; per Profil
  `aufbau.fusszeilen: vorzeile` oder `ignorieren` (nur in der YAML-Datei).
- **Hausnummer** als eigene Spalte (optional, auch Lieferanschrift): wird an die Straße gehängt, nie doppelt.
  Steht schon eine andere Nummer in der Straße, kommt die Rechnung nach **Zu prüfen**. Spalten wie
  „Straße und Hausnummer“, „Straße + Nr.“ oder „Anschrift“ werden der Straße zugeordnet.
- **Profilwahl ohne Groß- und Kleinschreibung.** „Kein passendes Profil“ nennt das nächste Profil und bis zu
  drei fehlende Spalten.

### Schriften

Im Layout-Editor wählst du die Schrift für das ganze Layout und je Textfeld („wie Layout“ oder eine andere).
Mitgeliefert sind **Liberation Sans** (Standard), **Source Sans 3** und **Noto Serif**, jeweils normal und fett
(SIL OFL 1.1). Ein Layout ohne Schriftangabe bleibt unverändert.

**Eigene Schrift hinzufügen …** in der Schriftauswahl nimmt eine TTF- oder OTF-Datei, optional eine zweite für
Fett. Ohne Fett-Datei wird auch für Fettes die normale Schrift verwendet. Beim Hinzufügen prüft Fakturafalter:

- Darf die Schrift laut Hersteller nicht eingebettet werden, wird sie abgelehnt: Eine E-Rechnung (PDF/A-3) muss
  alle Schriften enthalten.
- OTF mit CFF-Konturen wird automatisch in TTF umgewandelt (ohne Hinting). Aus einer variablen Schrift
  entstehen Normal und Fett. Schriftsammlungen (`.ttc`) und Web-Schriften (`.woff`) werden abgelehnt.
- Fehlen Zeichen, die eine Rechnung braucht (€, Umlaute, ß, Ziffern, übliche Satzzeichen), wird die Schrift
  abgelehnt und die fehlenden Zeichen werden genannt.
- Eine Probeseite als PDF/A-3 muss die Prüfung bestehen (wenn die Prüfwerkzeuge da sind).

**Zeichen, die die Schrift nicht hat:** Druckt die Sichtseite ein Zeichen, das in der gewählten Schrift fehlt
(zum Beispiel ², × oder → in einer eigenen Schrift), kommt die Rechnung nach **Zu prüfen**. Geprüft wird jedes
Zeichen, das tatsächlich gedruckt wird: Bezeichnungen, Anschriften, Texte, Fußzeile, Textfelder mit eigener Schrift.
Ausgeblendete Felder und abgeschnittener Text zählen nicht. Der Grund nennt das Zeichen (mit Unicode-Nummer, etwa
„²“ (U+00B2)) und die Schrift, in der es fehlt; in der englischen Oberfläche steht er auf Englisch. Ohne diese
Prüfung hätte die App an der Stelle ein leeres Kästchen gedruckt. Die Prüfung gilt für alle Schriften, auch für die
mitgelieferten, und es gibt keine Einstellung dafür. Abhilfe: im Layout-Editor eine Schrift wählen, die das Zeichen
enthält, oder das Zeichen in der Quelle ersetzen (zum Beispiel „m2“ statt „m²“). Danach die Rechnung in der
Prüfansicht erneut erstellen oder die Datei wieder in den Eingang legen. Nutzt du den Original-Druck (der
Sichtteil wird nicht neu gesetzt), entfällt die Prüfung.

Eigene Schriften liegen im Konfigurationsordner unter `schriften/` (bei der portablen App in `daten/`) und
lassen sich unter Einstellungen → Absender → **Eigene Schriften** verwalten (benutzt von …, Entfernen nur,
wenn unbenutzt). Fehlt eine Schrift auf einem anderen Rechner, nimmt Fakturafalter Liberation Sans, schreibt
eine Warnung in Rechnung und Log und zeigt im Layout-Editor einen gelben Hinweis mit **Schrift hinzufügen …**.

### PDF-Anlernen: weitere Felder und Rahmen

- Die vorgegebenen Felder bleiben der Start. Unter **Weiteres Feld hinzufügen …** wählst du weitere BT-Felder,
  gruppiert nach Bezüge (Auftrag, Projekt, Vertrag, Lieferschein …), Zahlung (Zahlbetrag, Anzahlung,
  Verwendungszweck), Lieferanschrift und Sonstiges (Bemerkung, E-Rechnungsadresse). Ein solches Feld lernt die
  Vorlage über einen Rahmen; mit ✕ entfernst du es wieder.
- **Rahmen auf der Seite:** Jeder Feldrahmen ist mit dem Feldnamen beschriftet. Klicken wählt ihn (die
  Feldzeile rechts wird hervorgehoben), Ziehen verschiebt ihn, Ziehen am Rand ändert die Größe, **Entf**
  löscht ihn, **Esc** hebt die Auswahl auf. Danach wird neu gelesen.
- **Was ein Rahmen liest:** die Wörter im Rahmen. Bei Wertfeldern (Nummern, Datum, Beträge, Kennungen wie
  IBAN) fällt eine mitgerahmte Beschriftung weg: aus „Ihre Bestellung: B-4500“ wird „B-4500“. Freitext wie
  die Bemerkung oder die Zahlungsbedingung bleibt ganz.
- **Überlappende Rahmen** sind erlaubt; jeder liest für sich. Die Feldzeile zeigt dann „Liest denselben Text
  wie: …“, das ist ein Hinweis, kein Fehler. Ein Klick wählt den kleinsten Rahmen, ein erneuter Klick an
  derselben Stelle den darunter.
- **Ältere Vorlagen** laufen weiter. Ist eine gespeicherte Stelle beschädigt, stürzt nichts ab: Der Assistent
  zeigt das Feld mit „Die gespeicherte Stelle in der Vorlage war beschädigt. Bitte neu setzen.“, im Modus
  „Automatisch, ohne Nachfrage“ kommt die Rechnung mit diesem Hinweis nach **Zu prüfen**. Die Vorlagendatei
  bleibt unverändert, bis du das Feld neu setzt.

## Profile von 0.9.11 und der Sprung auf 1.0

Ab 1.0.0-rc1 gelten CSV-Profile im **Profilformat 2**. Eine Zuordnung aus 0.9.11
(Profilformat 1 oder ältere Feldschlüssel wie `gesamt_kontrolle` und
`kaeufer_name_2` / `kaeufer_name_3`) wird **nicht automatisch umgeschrieben**.
Fakturafalter lehnt sie ab, lässt die Datei unverändert liegen und erklärt das
in der Oberfläche (Du-Form):

- Die Zuordnung im Assistenten **neu einrichten**. Eine Beispiel-CSV aus deiner
  Warenwirtschaft reicht.
- Oder bei der Version **0.9.11** bleiben; dort funktionieren die bisherigen
  Profile weiter.

Der **Kundenstamm** (eigene `kundenstamm.csv` im Profil) entfällt. Der
Name des Käufers (BT-44) ist Pflicht und kommt aus der Quelle; die Kundennummer ist
optional. Wer bisher das Ausgabeformat „aus dem Kundenstamm“ genutzt hat,
trägt die betreffenden Kunden in die XRechnung-Liste ein und schaltet
„XRechnung zusätzlich erzeugen“ ein. Für die XRechnung muss die
elektronische Adresse des Käufers (BT-49) in der Quelle stehen; fehlt sie, landet
die Rechnung mit Hinweis in „Zu prüfen“. Verglichen wird der ganze
Name des Käufers oder dessen erste Zeile, außerdem die Kundennummer.

Ab 1.0.0-rc2 gilt für **Layouts** das Layoutformat 2 (Abschnitt 5). Ein Layout
aus älteren Versionen (bis 1.0.0-rc1) wird abgelehnt und im Editor neu eingerichtet; das
Profilformat 2 der CSV-Profile ist davon nicht betroffen.

Stand der Funktionen in 1.0:

- *ab 1.0.0-rc4:* Abschlags-, Teil- und Schlussrechnungen über die Spalte „Belegart“
  und die Spalte „Anzahlung“.
- *ab 1.0.0-rc5:* USt-Zeilen je Steuersatz sowie Abzug und Zuschlag auf die ganze
  Rechnung aus dem Summenblock des PDF.
- *geplant, nach 1.0:* ein fester Belegtyp je Profil (z. B. 389 für das
  Gutschriftverfahren), Zahlungsempfänger und Steuervertreter als feste
  Profilwerte, mehrere Bankverbindungen, Datum und Code der Steuerfälligkeit
  (BT-7, BT-8) und Schema-Attribute von Kennungen (z. B. das Schema einer
  Registernummer), mehrere Werte für ein Feld (z. B. mehrere Klassifizierungen,
  Merkmale oder Bemerkungen), weitere Steuerfälle.
- *nicht unterstützt:* OCR (reine Scans ohne Textebene), eine Layout-Erkennung
  ohne Vorlage, eingebettete Anlagen (der Link auf eine Unterlage, BT-124, geht),
  Textdokumente (Word `.docx`/`.doc`, `.odt`, `.rtf`) und das alte Excel-Format
  `.xls`. Tipp für Textdokumente: als PDF speichern und unter „Nur PDF“ anlernen,
  oder aus der Warenwirtschaft als CSV exportieren.
- *nicht unterstützt:* Bruttopreise in Nettopreise umrechnen, Breitformat (alle
  Positionen nebeneinander in einer Zeile), mehrere Absender in einem Export,
  Stücklisten, Zahl und Text in einer Zelle (z. B. „10 Stk“), getrennte Kopf- und
  Positionsdateien, eine Weiterentwicklung des
  XML-Eingangs (weitere XML-Formate über ZUGFeRD und XRechnung hinaus).
- *nicht unterstützt:* Zahlungskarte (BG-18), eine eigene Einheit für die
  Basismenge des Preises (BT-150 ist immer die Mengeneinheit), mehrere
  Ursprungsrechnungen, die ZUGFeRD-Profile EXTENDED, MINIMUM und BASIC WL, eine
  eigene Schrift gegen eine gleichnamige austauschen, ohne die App neu zu starten.

## Wie die App entstanden ist

Es gab kein Werkzeug mit diesem Umfang: grafische Oberfläche, Hotfolder oder Umwandeln von Hand, mehrere
Eingänge (CSV, Excel, XML und PDF), lokale Prüfung der fertigen E-Rechnung und keine Rechnungsdaten, die man
in die App abtippen muss.

Der reine PDF-Eingang war zuerst nur ein Rückfall für den Autor deciderino. Er wurde ausgebaut, weil oft zu
hören war, aus einem PDF lasse sich ZUGFeRD nicht zuverlässig erzeugen. Mit einem angelernten Layout und der
exakten Gegenprüfung klappt es: Was nicht auf den Cent stimmt, kommt nach „Zu prüfen“. Ein CSV- oder
XML-Export bleibt trotzdem der bessere Weg.

Feedback, Fehlermeldungen und Beiträge:
[github.com/deciderino/fakturafalter/issues](https://github.com/deciderino/fakturafalter/issues).

## Rechtliches und Lizenz

Fakturafalter ist freie Software unter der [Apache-Lizenz 2.0](../LICENSE),
ohne Gewährleistung und ohne Support. Prüfe erzeugte Rechnungen, bevor du
sie verschickst.

Rechtsgrundlagen, auf die sich die Pflichtprüfung stützt:

- [§ 14 Abs. 4 UStG](https://www.gesetze-im-internet.de/ustg_1980/__14.html)
  (Pflichtangaben der Rechnung)
- [§ 31 Abs. 4 und Abs. 5 UStDV](https://www.gesetze-im-internet.de/ustdv_1980/__31.html)
  (Kalendermonat als Leistungszeitpunkt; Bezug bei einer Berichtigung)
- EN 16931-1 (Pflichtfelder, unter anderem BR-27, BR-61, BR-CO-25, BR-CO-26)
