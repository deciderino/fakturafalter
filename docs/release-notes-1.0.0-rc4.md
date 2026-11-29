# Fakturafalter 1.0.0-rc4

CSV / Excel / XML / PDF rein. ZUGFeRD raus. Lokal geprüft.

Viertes Release Candidate auf dem Weg zu 1.0. Die Quelle hat Vorrang: Was die
Warenwirtschaft (ERP) liefert, gilt und wird exakt geprüft. Fakturafalter
rechnet nur, was fehlt, und sagt es. Dazu kommen Fehlerbehebungen aus einem
Review, bei denen rc3 falsche Zahlen in eine gültige E-Rechnung schreiben
konnte, 28 weitere Felder der EN 16931, neue Positionsspalten im PDF-Anlernen
und eine Layout-Kontrolle für „Nur PDF“. CSV-Profile und Layouts aus
1.0.0-rc3 laufen weiter. Vorheriger Stand: 1.0.0-rc3; die stabile Linie bleibt
0.9.11.2, bis 1.0 erscheint.

## Was sich ändert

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

- **Dokumente.** README, Handbuch (Abschnitt „Neu in 1.0.0-rc4“),
  `csv-format.md` und `csv-standard.md` (Spezifikation 1.9) beschreiben die
  Neuerungen. Mitmachen und Rückmeldungen:
  [Issues](https://github.com/deciderino/fakturafalter/issues).

## Von rc3 umsteigen

CSV-Profile und Layouts aus 1.0.0-rc3 bleiben gültig, Einstellungen bleiben.
Einige Rechnungen verhalten sich anders als in rc3:

- Eine CSV oder Excel-Datei ohne Steuerbetrag geht mit gerechneter Steuer und
  Warnung durch, statt nach „Zu prüfen“ (nur bei vollständig gelesener Datei).
- Eine Zeile mit Menge und Preis, die „Summe“, „Gesamt“ oder „Übertrag“ heißt,
  ist jetzt eine Position; passt sie nicht, kommt die Rechnung nach „Zu prüfen“.
- Im „Nur PDF“ kann die Layout-Kontrolle einen Druck nach „Zu prüfen“ schicken,
  den rc3 durchgelassen hätte. Dann die Vorlage neu anlernen oder den Beleg
  prüfen.

## Unter Linux

1. `Fakturafalter-1.0.0-rc4-x86_64.AppImage` herunterladen, optional prüfen:
   `sha256sum -c Fakturafalter-1.0.0-rc4-x86_64.AppImage.sha256`
2. Ausführbar machen: `chmod +x Fakturafalter-1.0.0-rc4-x86_64.AppImage`
   (oder im Dateimanager: Eigenschaften → Berechtigungen → „Ausführbar“).
3. Doppelklick oder `./Fakturafalter-1.0.0-rc4-x86_64.AppImage`. Eine
   Installation ist nicht nötig. Startet sie nicht (fehlendes FUSE):
   `APPIMAGE_EXTRACT_AND_RUN=1 ./Fakturafalter-1.0.0-rc4-x86_64.AppImage`
4. Java-Laufzeit und Prüfwerkzeuge (Mustang, KoSIT) sind im Paket; die Prüfung
   läuft offline.

Windows: ZIP entpacken und `Fakturafalter.exe` starten.
Zum Ausprobieren ohne eigene Daten: `Fakturafalter-1.0.0-rc4-Testdaten.zip`
mit `ANLEITUNG.txt`.

## Prüfung

Lokal, ohne CI, nur fiktive Daten.

- Volle Testsuite: 2070 Tests, alle bestanden (0 Fehler, 0 übersprungen).
- Mustang 2.26 (veraPDF) und KoSIT 1.6.3 mit XRechnung-Konfiguration 3.0.2:
  alle Beispielrechnungen aus AppImage und Windows-ZIP gültig (PDF/A-3b,
  EN 16931); die einzige Warnung ist CII-SR-475 bei einem UBL-Eingang mit zwei
  Anhängen, wie in den Vorversionen.
- AppImage und Windows-ZIP (unter Wine) mit Rauchtest: alle 15 Beispielvarianten
  gültig, Fehlerordner leer, Updateprüfung ohne Netz still.

## Prüfsummen (SHA256)

```
01b7dc22760b9e066b42d702008939037481edd72b0f3c5670f9f601c495bda6  Fakturafalter-1.0.0-rc4-x86_64.AppImage
3879b01757dd571539dea727806e93e5029a16df20cb4fb31aad1dacdf437579  Fakturafalter-1.0.0-rc4-Windows-x86_64.zip
ba529b82f560771a7f53c4b0d7951c0d61e0f40b417ee28c17b608d1c02b8aff  Fakturafalter-1.0.0-rc4-Testdaten.zip
```

## Credits

Konzept und Idee: deciderino. Code: geschrieben von der KI Grok Bot.
