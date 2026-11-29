# Fakturafalter 1.0.0-rc5

CSV / Excel / XML / PDF rein. ZUGFeRD raus. Lokal geprüft.

Fünftes Release Candidate auf dem Weg zu 1.0. Es enthält auch alles aus
1.0.0-rc4, das nicht einzeln veröffentlicht wurde. Die Quelle hat Vorrang: Was
die Warenwirtschaft (ERP) liefert, gilt und wird exakt geprüft. Fakturafalter
rechnet nur, was fehlt, und sagt es. Neu in rc5: Im PDF-Anlernen lassen sich die
USt-Zeilen je Steuersatz sowie Rabatt und Zuschlag auf die ganze Rechnung aus
dem Summenblock lesen, und in englischer Sprache sind alle Tooltips englisch.
CSV-Profile, Layouts und Vorlagen aus 1.0.0-rc3 laufen weiter. Vorheriger
veröffentlichter Stand: 1.0.0-rc3; die stabile Linie bleibt 0.9.11.2, bis 1.0
erscheint.

## Neu in rc5

- **Summenblock im PDF-Anlernen.** Unter „Weiteres Feld hinzufügen …“ gibt es
  die Gruppe „Summenblock“ mit drei freiwilligen Feldern, die du mit einem Rahmen
  festlegst. Ohne diese Felder ändert sich nichts.
  - **USt-Zeilen je Steuersatz** (z. B. „USt 19 % auf 285,00 54,15“): Je Satz
    werden Umsatzsteuer und, wenn gedruckt, Netto und Brutto gelesen und exakt
    gegen die Positionen geprüft. Jede Abweichung und jede unlesbare Zeile führt
    nach „Zu prüfen“.
  - **Abzug auf die ganze Rechnung (Rabatt)** und **Zuschlag auf die ganze
    Rechnung (z. B. Fracht)**: In der XML stehen Grund, Betrag und Steuersatz;
    Netto, Summe der Abzüge und Zuschläge, Umsatzsteuer und Brutto passen dazu.
    Die gedruckten Summen bleiben Kontrollwerte.
  - **Nie anteilig verteilt.** Bei mehreren Steuersätzen gilt ein Satz nur, wenn
    er eindeutig ist: nur ein Satz auf der Rechnung, der Satz steht in der Zeile
    („Fracht 8,50 zzgl. 19 % USt“; „3 % Rabatt“ ist kein Steuersatz), oder die
    USt-Zeilen je Satz lösen ihn auf. Sonst kommt die Rechnung nach „Zu prüfen“.
  - Ein gedrucktes Skonto wird gegen den Rechnungsbetrag nach dem Abzug geprüft.
  - Die Summenzeile im Anlernen zeigt „Summe Positionen … − Abzug … + Zuschlag …
    = Netto …“.
- **Tooltips auf Englisch.** Ist die Sprache Englisch, sind jetzt alle Tooltips
  englisch, auch die Erklärungen zu jedem Feld im CSV-Assistenten, in
  „Feld suchen …“ und im PDF-Anlernen. Ein Test schlägt fehl, wenn ein Tooltip
  im englischen Modus deutsch bleibt.
- **Nur PDF: wann es gut funktioniert.** Das Handbuch beschreibt, welcher Druck
  sich gut lesen lässt: klare Spalten, eine Zeile je Position, gleichmäßige
  Zeilen und ein Summenblock mit erkennbaren Zeilen.
- **CSV-Blöcke mit Steuerblock.** Ein fester Belegrabatt ohne Steuersatz bei
  mehreren Sätzen wird über das Netto je Satz des Steuerblocks aufgelöst, wenn
  genau ein Satz um genau diesen Betrag abweicht; sonst „Zu prüfen“.

## Aus rc4 (erstmals veröffentlicht)

- **Summenregel: Quelle hat Vorrang.** Netto, Umsatzsteuer, Brutto, Anzahlung,
  Rundungsbetrag und Zahlbetrag aus der Quelle werden nie ersetzt, auch eine
  gelieferte 0,00 zählt. Jeder Wert wird auf den Cent genau gegen die Positionen
  geprüft; passt etwas nicht, kommt die Rechnung nach „Zu prüfen“.
  - Fehlt in einer CSV- oder Excel-Datei die Umsatzsteuer ganz, rechnet
    Fakturafalter sie je Steuersatz nach EN 16931 und vermerkt das als Warnung
    „Umsatzsteuer von Fakturafalter berechnet“ mit den Beträgen je Satz. Das gilt
    nur, wenn die Datei vollständig gelesen wurde; sonst „Zu prüfen“.
  - „Nur PDF“ und XML bleiben streng: Fehlt dort die Steuer, kommt die Rechnung
    nach „Zu prüfen“.
  - Zahlbetrag = Brutto − Anzahlung + Rundungsbetrag. Anzahlung und
    Rundungsbetrag kommen nur aus der Quelle, nie aus einer Differenz.
- **Fehlerbehebungen (falsche Zahlen in gültiger Datei).**
  - Ein im Druck richtig gelesener Rechnungsbetrag wurde durch eine andere,
    zu den Positionen passende Summenzeile ersetzt. Jetzt bleibt der gelesene
    Wert, ein Widerspruch geht nach „Zu prüfen“.
  - Eine Anzahlung, die nicht in der ersten CSV-Zeile einer Rechnung stand, ging
    verloren. Jetzt zählt der erste belegte Wert; verschiedene Werte gehen nach
    „Zu prüfen“.
  - Eine negative Anzahlung wurde still positiv. Jetzt „Zu prüfen“.
  - Eine Position wie „Übertrag“ mit Menge und Preis wurde als Summenzeile
    übersprungen. Zeilen mit Menge und Einzelpreis bleiben jetzt Positionen; wird
    eine Zeile mit Zahlen übersprungen, geht die Rechnung nach „Zu prüfen“.
  - „Novák“ wurde als DOS-Zeichensatz gelesen („Novßk“). DOS gilt jetzt nur bei
    klarem Beleg; war die Erkennung unsicher, sagt es der Assistent.
  - Ein vollständiger Steuerblock mit USt-Betrag nur in einem Teil der Zeilen
    ging unnötig nach „Zu prüfen“. Jetzt entscheidet der Steuerblock, die
    gelieferten Zeilen werden exakt geprüft.
  - „Rechnungsbetrag netto“ wurde als Brutto vorgeschlagen. Behoben, dazu mehr
    Schreibweisen.
- **Layout-Kontrolle für „Nur PDF“.** Beim Anlernen merkt sich die Vorlage, was
  im Druck steht. Trägt ein Druck später einen anderen Belegtitel (zum Beispiel
  „Rechnungskorrektur“), einen Abzug ohne Rahmen wie „Anzahlung“ oder einen
  gedruckten Betrag, der nicht zur Rechnung passt, kommt er nach „Zu prüfen“.
  Die Belegart wird nicht geraten. Dafür gibt es keine Einstellung.
- **Weitere Felder.** 28 weitere Felder der EN 16931, alle freiwillig, in der
  eingeklappten Gruppe „Weitere Felder“ des CSV- und Block-Assistenten, darunter
  **Fälligkeitsdatum** (BT-9, Vorrang vor dem Zahlungsziel in Tagen),
  **Rundungsbetrag** (BT-114), Zahlungsbedingungen als Text, Handelsname,
  Ansprechpartner, Telefon und E-Mail des Kunden. Elf davon gibt es im
  PDF-Anlernen unter „Weiteres Feld hinzufügen …“. Spaltenüberschriften wie
  „BT-9“ oder „BT-49-1“ werden direkt zugeordnet. Eine Spalte, die nach einem
  Feld klingt, aber keinem zugeordnet ist, nennt der Assistent. Feste
  Verkäuferangaben (Handelsname, Kennung, weitere rechtliche Angaben, Region,
  Adresszeile 3) stehen in der YAML-Datei.
- **PDF-Anlernen: neue Positionsspalten.** Rabatt und Zuschlag je Position
  (Betrag, Prozent, Grund), Bestellposition (BT-132), Artikelnummer des Kunden
  (BT-156), GTIN / EAN (BT-157) und Herkunftsland (BT-159). Eine GTIN in Blöcken
  wird ohne Leerzeichen übernommen, ein Ländername wird zum Code. Ein Rabatt,
  den die Vorlage nicht liest, führt weiter nach „Zu prüfen“. Die Auswahllisten
  im Anlernen folgen dem dunklen Design.
- **Belegarten und Steuer.** Neu 389 (Gutschriftverfahren) sowie 875, 876 und
  877; „Gutschrift“ bleibt 381. Für eine XRechnung mit 386 nennt das Protokoll
  die Warnung des Prüfers. Für „0 %“ mit dem Grund in einer Spalte
  „Steuerhinweis“ gibt es den Eintrag „0 % – laut Steuerhinweis der Rechnung“
  (zum Beispiel Reverse Charge). Das GTIN-Schema 0160 wird nur geschrieben,
  wenn die Kennung wie eine GTIN aussieht.

## Geplant und nicht unterstützt

- *geplant, nach 1.0:* ein fester Belegtyp je Profil (z. B. 389),
  Zahlungsempfänger und Steuervertreter als feste Profilwerte, mehrere
  Bankverbindungen, Datum und Code der Steuerfälligkeit (BT-7, BT-8) und
  Schema-Attribute von Kennungen, mehrere Werte für ein Feld, weitere
  Steuerfälle.
- *nicht unterstützt:* Textdokumente (Word, ODT), Breitformat, mehrere Absender
  in einem Export, Stücklisten, Zahl und Text in einer Zelle, getrennte Kopf- und
  Positionsdateien, Bruttopreise umrechnen, Rechnungsnummer aus dem Dateinamen,
  eine Weiterentwicklung des XML-Eingangs, OCR und eingebettete Anlagen,
  Zahlungskarte, eine eigene Einheit für die Basismenge des Preises, mehrere
  Ursprungsrechnungen, die ZUGFeRD-Profile EXTENDED, MINIMUM und BASIC WL, eine
  gleichnamige eigene Schrift ohne Neustart austauschen.

## Dokumente

README, Handbuch (Abschnitte „Neu in 1.0.0-rc5“ und „Neu in 1.0.0-rc4“, im
Abschnitt „Nur PDF“ neu: „Wann Nur PDF gut funktioniert“), `details.md`,
`konzept.md`, `csv-format.md` und `csv-standard.md` (Spezifikation 1.10)
beschreiben die Neuerungen. Mitmachen und Rückmeldungen:
[Issues](https://github.com/deciderino/fakturafalter/issues).

## Von rc3 umsteigen

CSV-Profile, Layouts und PDF-Vorlagen aus 1.0.0-rc3 bleiben gültig,
Einstellungen bleiben. Einige Rechnungen verhalten sich anders als in rc3:

- Eine CSV oder Excel-Datei ohne Steuerbetrag geht mit gerechneter Steuer und
  Warnung durch, statt nach „Zu prüfen“ (nur bei vollständig gelesener Datei).
- Eine Zeile mit Menge und Preis, die „Summe“, „Gesamt“ oder „Übertrag“ heißt,
  ist jetzt eine Position; passt sie nicht, kommt die Rechnung nach „Zu prüfen“.
- Im „Nur PDF“ kann die Layout-Kontrolle einen Druck nach „Zu prüfen“ schicken,
  den rc3 durchgelassen hätte. Dann die Vorlage neu anlernen oder den Beleg
  prüfen. Ein Rabatt oder Zuschlag im Summenblock geht durch, sobald du ihn im
  Anlernen markierst und der Steuersatz eindeutig ist.

## Unter Linux

1. `Fakturafalter-1.0.0-rc5-x86_64.AppImage` herunterladen, optional prüfen:
   `sha256sum -c Fakturafalter-1.0.0-rc5-x86_64.AppImage.sha256`
2. Ausführbar machen: `chmod +x Fakturafalter-1.0.0-rc5-x86_64.AppImage`
   (oder im Dateimanager: Eigenschaften → Berechtigungen → „Ausführbar“).
3. Doppelklick oder `./Fakturafalter-1.0.0-rc5-x86_64.AppImage`. Eine
   Installation ist nicht nötig. Startet sie nicht (fehlendes FUSE):
   `APPIMAGE_EXTRACT_AND_RUN=1 ./Fakturafalter-1.0.0-rc5-x86_64.AppImage`
4. Java-Laufzeit und Prüfwerkzeuge (Mustang, KoSIT) sind im Paket; die Prüfung
   läuft offline.

Windows: ZIP entpacken und `Fakturafalter.exe` starten.
Zum Ausprobieren ohne eigene Daten: `Fakturafalter-1.0.0-rc5-Testdaten.zip`
mit `ANLEITUNG.txt`.

## Prüfung

Lokal, ohne CI, nur fiktive Daten.

- Volle Testsuite: 2110 Tests, alle bestanden (0 Fehler, 0 übersprungen).
- Mustang 2.26 (veraPDF) und KoSIT 1.6.3 mit XRechnung-Konfiguration 3.0.2:
  alle Beispielrechnungen aus AppImage und Windows-ZIP gültig (PDF/A-3b,
  EN 16931); die einzige Warnung ist CII-SR-475 bei einem UBL-Eingang mit zwei
  Anhängen, wie in den Vorversionen.
- AppImage und Windows-ZIP (unter Wine) mit Rauchtest: alle 15 Beispielvarianten
  gültig, Fehlerordner leer, Updateprüfung ohne Netz still.
- Neue Tests für den Summenblock prüfen die erzeugten Rechnungen mit KoSIT,
  Mustang und veraPDF (0 Fehler).

## Prüfsummen (SHA256)

```
154ba9f0de068e30aa5b3bb7ce0f724e57bf0db131e1e0dccb715689c996bd67  Fakturafalter-1.0.0-rc5-x86_64.AppImage
3804e725ca188d7cbde85009aa874ace90ca1f647da18ff17dece991f9d080d1  Fakturafalter-1.0.0-rc5-Windows-x86_64.zip
94ca91b156824457ec531ac8a83ce6c216a16c3dd691f68a735a9f58c35c2852  Fakturafalter-1.0.0-rc5-Testdaten.zip
```

## Credits

Konzept und Idee: deciderino. Code: geschrieben von der KI Grok Bot.
