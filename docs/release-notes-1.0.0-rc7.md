# Fakturafalter 1.0.0-rc7

CSV / Excel / XML / PDF rein. ZUGFeRD raus. Lokal geprüft.

Siebtes Release Candidate auf dem Weg zu 1.0. Die Rechnungsnummer darf aus dem
Dateinamen kommen, und die Bemerkung zur Rechnung steht jetzt auch im PDF.
CSV-Profile, Layouts und PDF-Vorlagen aus 1.0.0-rc6 bleiben gültig,
Einstellungen bleiben. Vorheriger Stand: 1.0.0-rc6; die stabile Linie bleibt
0.9.11.2, bis 1.0 erscheint.

## Neu in rc7

- **Rechnungsnummer aus dem Dateinamen.** Ordnest du im Assistenten keine
  Spalte als Rechnungsnummer zu, gilt der Dateiname ohne Endung:
  `RE-2026-0042.csv` → Rechnungsnummer `RE-2026-0042` →
  `RE-2026-0042_zugferd.pdf`. Das gilt für CSV, Festbreite, Excel und ODS in
  allen Aufbauten.
  - Der Assistent zeigt es in einer Hinweiszeile und in der Spalte
    „Pflichtangaben“ („✓ aus dem Dateinamen“); Prüfansicht und Logdatei nennen
    es als Info. Einen Schalter dafür gibt es nicht.
  - Eine Datei = eine Rechnung. Ergibt eine Datei mehrere Rechnungen, wird
    nichts erzeugt, und die Meldung nennt den Weg (Rechnungsnummer zuordnen
    oder je Rechnung eine Datei exportieren).
  - Ein immer gleicher Name wie `export.csv` geht ab dem 2. Lauf nach „Zu
    prüfen“. Die Warenwirtschaft (ERP) muss die Datei je Rechnung eindeutig
    benennen.
  - Prüfmuster, Lückenwarnung und Dateinamen-Muster gelten auch für die Nummer
    aus dem Dateinamen.
- **Bemerkung zur Rechnung im PDF.** Die Bemerkung zur Rechnung (BT-22) steht
  jetzt mit demselben Text auch auf der Sichtseite, ohne Vorsatz.
  - In der Standardansicht steht sie unter „Rechnung“ und über der
    Positionstabelle, mit eigenem Layout oben im Rahmen der Positionstabelle.
  - Lange Bemerkungen werden umbrochen und laufen bei Bedarf auf die nächste
    Seite weiter.
  - Text, der schon an anderer Stelle gedruckt wird, steht nicht doppelt da.
    Dazu zählen Registerangaben, Zahlungsbedingungen, Steuerhinweise, der
    Umrechnungskurs und Text vor der ersten Position im normalen Aufbau, der
    wie bisher in der Tabelle steht. Zeigt ein Textfeld auf Seite 1 des
    Layouts die Bemerkung schon über einen Platzhalter (z. B. `{Bemerkung}`),
    entfällt der Bereich über der Tabelle.
  - Betroffen war vor allem der Text vor der ersten Position bei CSV in
    Blöcken. Er stand bisher nur in der XML.
- **Doku.** README und Handbuch beschreiben nur noch, was die App kann und für
  wen sie gedacht ist. Ein fester Abschnitt nennt, was Fakturafalter nicht
  macht, und eine kurze Liste die nicht unterstützten Formate.

## Von rc6 umsteigen

CSV-Profile, Layouts und PDF-Vorlagen aus 1.0.0-rc6 bleiben gültig.

**Umlaute im Dateinamen:** Ohne Dateinamen-Muster schreibt Fakturafalter
Umlaute im Namen der Ausgabe jetzt um, so wie es mit Muster schon geschah. Aus
der Rechnungsnummer `März-07` wird `Maerz-07_zugferd.pdf`; bis rc6 hieß die
Datei `M_rz-07_zugferd.pdf`.
- Offene Prüffälle aus rc6 bleiben unter ihrem alten Namen (`M_rz-07`) in „Zu
  prüfen“ und lassen sich wie gewohnt freigeben. Die erzeugte PDF heißt dann
  `Maerz-07_zugferd.pdf`.
- Die Prüfung „Ausgabe existiert bereits“ vergleicht den Dateinamen. Eine mit
  rc6 erzeugte `M_rz-…`-Datei erkennt sie deshalb nicht als dieselbe Rechnung.
- Das betrifft nur Rechnungsnummern mit Umlauten oder ß und nur ohne eigenes
  Dateinamen-Muster.

## Nicht unterstützt

- Die ZUGFeRD-Profile EXTENDED, BASIC WL und MINIMUM. Fakturafalter erzeugt
  ZUGFeRD im Profil EN 16931 und optional zusätzlich eine XRechnung in CII.
- Andere XML-Formate (z. B. DATEV, Lexware), Textdokumente (Word, ODT, RTF),
  das alte Excel-Format `.xls`, OCR und eingebettete Anlagen.

## Dokumente

README, Handbuch (Abschnitte „Rechnungsnummer aus dem Dateinamen“ und
„Positionstabelle“ mit der Bemerkung), `details.md`, `csv-format.md`,
`csv-standard.md` und die Testdaten-Anleitung (Test 31) beschreiben die
Neuerungen.

## Prüfung

Lokal, ohne CI, nur fiktive Daten.

- Volle Testsuite: 2251 Tests, alle bestanden (0 Fehler, 0 übersprungen).
- Mustang 2.26 (veraPDF) und KoSIT 1.6.3 mit XRechnung-Konfiguration 3.0.2:
  alle Beispielrechnungen aus AppImage und Windows-ZIP gültig (PDF/A-3b,
  EN 16931), auch das neue Beispiel `beispiele/rc7`. Ebenso gültig: Bemerkungen
  über mehrere Seiten in Standardansicht und eigenem Layout (Quellstand). Die
  einzige Warnung ist CII-SR-475 bei einem UBL-Eingang mit zwei Anhängen, wie
  in den Vorversionen.
- AppImage und Windows-ZIP (unter Wine) mit Rauchtest: alle 16 Beispielvarianten
  gültig, Fehlerordner leer, Updateprüfung ohne Netz still.
- Neue Tests für die Rechnungsnummer aus dem Dateinamen und die Bemerkung im
  PDF (Standardansicht, eigenes Layout, Seitenumbruch, Platzhalter).

## Prüfsummen (SHA256)

```
ae326783de56a8b8cae45a19ff8d71af8c574724db39f58e84f56426ba302e68  Fakturafalter-1.0.0-rc7-x86_64.AppImage
e8f65b83a63282a14f7b43182c2c53f99a72606b06a0103dd38e27e6770dd7ab  Fakturafalter-1.0.0-rc7-Windows-x86_64.zip
c0144b0846c98ceb72fd56cefb7a52e6a618a9eb0ae29d64538e5f617757dcb3  Fakturafalter-1.0.0-rc7-Testdaten.zip
```

## Credits

Konzept und Idee: deciderino. Code: geschrieben von der KI Grok Bot.
