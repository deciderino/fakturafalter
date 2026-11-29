# Fakturafalter 1.0.0-rc3

CSV / Excel / XML / PDF rein. ZUGFeRD raus. Lokal geprüft.

Drittes Release Candidate auf dem Weg zu 1.0. Fakturafalter wandelt nur um:
Beträge und Steuer kommen aus der Quelle, die App rechnet exakt gegen und
schickt jede Abweichung nach „Zu prüfen“. Neu sind außerdem mitgelieferte und
eigene Schriften, weitere Felder mit eigenen Rahmen im PDF-Anlernen und
viele Verbesserungen beim Einlesen von CSV und Excel aus der
Warenwirtschaft (ERP). CSV-Profile und Layouts aus 1.0.0-rc2 laufen weiter.
Vorheriger Stand: 1.0.0-rc2; die stabile Linie bleibt 0.9.11.2, bis 1.0
erscheint.

## Was sich ändert

- **Exakte Gegenprüfung statt Toleranz.** Positionsbeträge, Umsatzsteuer und
  Summen kommen aus der Quelle und werden auf den Cent genau verglichen, auch
  gegen ein Druck-PDF. Fakturafalter erkennt, wie die Warenwirtschaft die
  Steuer rechnet (auf die Summe der Zeilen, als Summe der Zeilensteuern oder
  mit gelieferten Zeilensteuern), und nennt den Weg im Protokoll. Passt nichts
  exakt oder ist die Aufteilung nicht eindeutig, kommt die Rechnung nach „Zu
  prüfen“. Rechnungen, die rc2 mit einem Cent Abweichung als „ok“ erzeugt hat,
  gehen jetzt dorthin. Das ist gewollt.

- **Steuerbetrag aus der Quelle.** Jede Rechnung braucht einen: Summe USt,
  USt-Betrag je Zeile, einen Steuerblock je Steuersatz, oder Brutto bzw.
  Zahlbetrag (dann muss Brutto − Netto exakt passen). Sonst steht der Grund
  „Steuerbetrag fehlt in der Quelle“ in „Zu prüfen“. Ausnahmen: Kleinunternehmer
  und Rechnungen nur mit 0 %. Neue Quellfelder: **Zahlbetrag**, **USt-Betrag je
  Zeile**, **Steuerblock je Steuersatz**. Der Positionsbetrag wird übernommen und
  nachgerechnet. Bestehende Profile laufen weiter; ihre Rechnungen gehen bis zur
  Zuordnung mit klarem Grund nach „Zu prüfen“.

- **Nachkommastellen bei Preisen.** Preise behalten ihre Stellen (1,549 bleibt
  1,549, 12,2300 wird 12,23). Mehr als vier Stellen oder ein Betrag mit mehr als
  zwei Stellen kommen nach „Zu prüfen“. Im Assistenten wählst du „Nachkommastellen
  bei Preisen“: wie in der Quelle, 2, 3 oder 4 (kaufmännisch gerundet, jeder
  gerundete Preis wird vermerkt).

- **Schriften.** Im Layout-Editor wählst du die Schrift für das Layout und je
  Textfeld: Liberation Sans (Standard), Source Sans 3 und Noto Serif sind dabei
  (SIL OFL 1.1). Mit „Eigene Schrift hinzufügen …“ nimmst du eine TTF- oder
  OTF-Datei (optional eine zweite für Fett); variable Schriften und OTF/CFF
  werden umgewandelt, Schriften ohne Einbettungserlaubnis oder ohne
  Rechnungszeichen werden mit Grund abgelehnt. Fehlt eine eigene Schrift auf
  einem anderen Rechner, nimmt Fakturafalter Liberation Sans und warnt.

- **Fehlendes Zeichen → „Zu prüfen“.** Druckt die Sichtseite ein Zeichen, das in
  der gewählten Schrift fehlt (zum Beispiel ², × oder → in einer eigenen
  Schrift), kommt die Rechnung nach „Zu prüfen“. Der Grund nennt das Zeichen und
  die Schrift. Geprüft wird nur, was tatsächlich gedruckt wird. Dafür gibt es
  keine Einstellung.

- **PDF-Anlernen.** Unter „Weiteres Feld hinzufügen …“ legst du zusätzliche
  Felder (Bemerkung, Auftrag, Projekt, Zahlbetrag, Lieferanschrift …) mit einem
  eigenen Rahmen fest. Rahmen lassen sich auf der Seite wählen, verschieben,
  in der Größe ändern und löschen. Bei Wertfeldern liest ein Rahmen nur den
  Wert („Ihre Bestellung: B-4500“ wird „B-4500“); Freitext bleibt ganz.
  Überlappende Rahmen sind erlaubt, ein erneuter Klick wählt den darunter.
  Beschädigte Stellen in alten Vorlagen stürzen nichts mehr ab, sie werden zum
  Neusetzen angezeigt. Etiketten auf der Seite sind in beiden Themen lesbar.

- **CSV und Excel.**
  - Hausnummer als eigene Spalte (auch Lieferanschrift), nie doppelt.
  - Kopfwerte nur in der ersten Zeile einer Rechnung („auffüllen“), Titelzeilen
    und `sep=;`, Fuß- und Summenzeilen.
  - Kodierung (UTF-16, DOS-Zeichensatz), Mac-Zeilenenden und Trennzeichen
    werden besser erkannt.
  - Bruttopreis-Warnung, doppelte Spaltennamen, US-Datum, Datum mit Uhrzeit,
    PLZ ohne führende Null, Beträge mit €, EUR, $, CHF, £, in Klammern oder mit
    Minuszeichen.
  - Wiederholte Kopfwerte (auch die Währung) müssen je Rechnung gleich sein.

- **Nichts geht still raus.** Fällt die Prüfung mit Mustang und KoSIT
  technisch aus, kommt die Rechnung nach „Zu prüfen“ statt ungeprüft in den
  Ausgang. Leere oder kaputte Dateien halten die übrigen im Eingang nicht mehr
  auf und gehen mit Grund nach „Fehler“.

- **Nicht unterstützt (neu aufgeführt).** Bruttopreise umrechnen (auch nicht
  geplant), Breitformat, mehrere Absender in einem Export, Stücklisten, Zahl und
  Text in einer Zelle, getrennte Kopf- und Positionsdateien, Rechnungsnummer aus
  dem Dateinamen. *Geplant:* Steuerzeilen je Steuersatz aus dem PDF lesen.

- **Dokumente.** README mit Kernpunkten und „Wie die App entstanden ist“,
  Handbuch (Abschnitt „Neu in 1.0.0-rc3“), `csv-format.md` und `csv-standard.md`
  (Spezifikation 1.8) beschreiben die Neuerungen. Mitmachen und Rückmeldungen:
  [Issues](https://github.com/deciderino/fakturafalter/issues).

## Von rc2 umsteigen

CSV-Profile und Layouts aus 1.0.0-rc2 bleiben gültig, Einstellungen bleiben.
Ordne in CSV-Profilen einen Steuerbetrag zu (Summe USt, USt-Betrag je Zeile oder
Steuerblock); der Assistent bietet „Fertig“ erst dann an. Rechnungen mit
Abweichungen im Cent-Bereich erscheinen jetzt in „Zu prüfen“.

## Unter Linux

1. `Fakturafalter-1.0.0-rc3-x86_64.AppImage` herunterladen, optional prüfen:
   `sha256sum -c Fakturafalter-1.0.0-rc3-x86_64.AppImage.sha256`
2. Ausführbar machen: `chmod +x Fakturafalter-1.0.0-rc3-x86_64.AppImage`
   (oder im Dateimanager: Eigenschaften → Berechtigungen → „Ausführbar“).
3. Doppelklick oder `./Fakturafalter-1.0.0-rc3-x86_64.AppImage`. Eine
   Installation ist nicht nötig. Startet sie nicht (fehlendes FUSE):
   `APPIMAGE_EXTRACT_AND_RUN=1 ./Fakturafalter-1.0.0-rc3-x86_64.AppImage`
4. Java-Laufzeit und Prüfwerkzeuge (Mustang, KoSIT) sind im Paket; die Prüfung
   läuft offline.

Windows: ZIP entpacken und `Fakturafalter.exe` starten.
Zum Ausprobieren ohne eigene Daten: `Fakturafalter-1.0.0-rc3-Testdaten.zip`
mit `ANLEITUNG.txt`.

## Prüfung

Lokal, ohne CI, nur fiktive Daten.

- Volle Testsuite: 1754 Tests, alle bestanden (0 Fehler, 0 übersprungen).
- Mustang 2.26 (veraPDF) und KoSIT 1.6.3 mit XRechnung-Konfiguration 3.0.2:
  alle Beispielrechnungen aus AppImage und Windows-ZIP gültig (PDF/A-3b,
  EN 16931); die einzige Warnung ist CII-SR-475 bei einem UBL-Eingang mit zwei
  Anhängen, wie schon in rc1 und rc2.
- AppImage und Windows-ZIP (unter Wine) mit Rauchtest: alle 15 Beispielvarianten
  gültig, Fehlerordner leer, Updateprüfung ohne Netz still.

## Prüfsummen (SHA256)

```
9f0700ec024fc21bf554a10b7b502339aa6d3dddd82f51c096c97beae691c2dc  Fakturafalter-1.0.0-rc3-x86_64.AppImage
2a28f0a566ff99db45814eb82429ab891a5edec7cdcf71bd9e9feb21229fb8cd  Fakturafalter-1.0.0-rc3-Windows-x86_64.zip
89443ffc0dfa71250c4cbb1e257ec99735d999ab4287b9aa35c367276fb51a7f  Fakturafalter-1.0.0-rc3-Testdaten.zip
```

## Credits

Konzept und Idee: deciderino. Code: geschrieben von der KI Grok Bot.
