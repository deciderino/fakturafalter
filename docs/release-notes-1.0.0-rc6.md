# Fakturafalter 1.0.0-rc6

CSV / Excel / XML / PDF rein. ZUGFeRD raus. Lokal geprüft.

Sechstes Release Candidate auf dem Weg zu 1.0. Der CSV-Assistent ist
übersichtlicher, die Feldnamen folgen den Begriffen der EN 16931, und bei
Textzeilen gibt es Korrekturen. CSV-Profile, Layouts und PDF-Vorlagen aus
1.0.0-rc5 bleiben gültig, Einstellungen bleiben. Vorheriger Stand: 1.0.0-rc5;
die stabile Linie bleibt 0.9.11.2, bis 1.0 erscheint.

## Neu in rc6

- **Spalten je Block kompakt.**
  - Das Fenster des Assistenten lässt sich auf 1024 × 640 verkleinern. Jede
    Seite rollt, „Zurück“ und „Weiter“ bleiben sichtbar.
  - Rechts steht eine schmale Spalte „Pflichtangaben“ mit Block und Spalte je
    Feld: grüner Haken und getönte Zeile = zugeordnet, oranges „!“ = fehlt,
    graues „○“ = optional. Sind alle zugeordnet, steht darunter grün „Alle
    Pflichtangaben zugeordnet“, auch in der Vorschau des normalen Aufbaus. Die
    Zeichen sind im dunklen und im hellen Design gut lesbar.
  - Ein Hinweis steht in einer Zeile; den ganzen Text zeigt der Tooltip.
  - Die Feldwahl steht unter der Tabelle nebeneinander: Suche, Liste, Erklärung.
  - Behoben: Einzelne Texte in „Spalten je Block“ und bei der Anfangsregel
    hatten einen eigenen Rahmen. Jetzt hat nur der Kasten einen.
- **Feldliste.** Sie beginnt mit der Gruppe „Pflichtangaben“ (Bezeichnung,
  Menge, Einzelpreis, Steuer, Rechnungsnummer, Rechnungsdatum, Name des
  Käufers). Die übrigen Gruppen, auch „Weitere Felder“, folgen aufsteigend nach
  BT-Nummer; Zusatzfelder ohne eigene BT-Nummer stehen direkt hinter ihrem
  BT-Feld.
- **Feldnamen nach EN 16931.** „Käufer“ und „Verkäufer“ statt „Kunde“, zum
  Beispiel „Name des Käufers“, „Käufer – Ort“, „Kennung des Käufers
  (Kundennummer)“, „Elektronische Adresse des Käufers“, „Artikelnummer des
  Verkäufers“ und „Artikelnummer des Käufers“; ebenso in Meldungen, im
  PDF-Anlernen, in den Einstellungen und auf Englisch. Die Tooltips erklären in
  einfachen Worten. „Feld suchen …“ findet weiter die alten Wörter wie
  „Kundenname“; „Käufer“ findet keine Felder des Verkäufers mehr. Profile,
  Spaltennamen des Standardformats und alle Dateiformate bleiben unverändert.
- **Textzeilen.**
  - Der Schalter „Vorsätze wie „Beschreibung:“ und „Art.-Nr.“ auf der Rechnung
    weglassen“ steht jetzt im Schritt „Textzeilen“ und wird für jeden Aufbau
    gespeichert (Block, Satzart, Ändern).
  - Das Textziel „Bezeichnung (BT-153)“ wirkt auch im normalen Aufbau. Eine
    Leerzeile ergibt dabei kein leeres Beschreibungsfeld mehr in der XML
    (PEPPOL-EN16931-R008).
  - Spalten „Artikel“ und „Beschreibung“ werden als Bezeichnung (BT-153) und
    Beschreibung (BT-154) vorgeschlagen.
  - Text „zur folgenden Position“ landet im normalen Aufbau in der XML als
    Hinweis zur Rechnung (BT-22); das Handbuch beschreibt das jetzt.
- **Hinweis „Es gibt keinen Kundenstamm mehr“** erscheint nur noch einmal.

## Geplant und nicht unterstützt

Unverändert gegenüber rc5:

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

README, Handbuch (Abschnitt „Neu in 1.0.0-rc6“), `details.md`, `csv-format.md`,
`csv-standard.md` (Spezifikation 1.11, Format unverändert) und die
Testdaten-Anleitung (Test 30) beschreiben die Neuerungen. Mitmachen und
Rückmeldungen: [Issues](https://github.com/deciderino/fakturafalter/issues).

## Von rc5 umsteigen

CSV-Profile, Layouts und PDF-Vorlagen aus 1.0.0-rc5 bleiben gültig. Ein Profil
mit Textziel „Bezeichnung (BT-153)“ im normalen Aufbau hängt den Text jetzt an
die Bezeichnung an, wie im Assistenten gewählt; bis rc5 landete er in der
Beschreibung (BT-154).

## Unter Linux

1. `Fakturafalter-1.0.0-rc6-x86_64.AppImage` herunterladen, optional prüfen:
   `sha256sum -c Fakturafalter-1.0.0-rc6-x86_64.AppImage.sha256`
2. Ausführbar machen: `chmod +x Fakturafalter-1.0.0-rc6-x86_64.AppImage`
   (oder im Dateimanager: Eigenschaften → Berechtigungen → „Ausführbar“).
3. Doppelklick oder `./Fakturafalter-1.0.0-rc6-x86_64.AppImage`. Eine
   Installation ist nicht nötig. Startet sie nicht (fehlendes FUSE):
   `APPIMAGE_EXTRACT_AND_RUN=1 ./Fakturafalter-1.0.0-rc6-x86_64.AppImage`
4. Java-Laufzeit und Prüfwerkzeuge (Mustang, KoSIT) sind im Paket; die Prüfung
   läuft offline.

Windows: ZIP entpacken und `Fakturafalter.exe` starten.
Zum Ausprobieren ohne eigene Daten: `Fakturafalter-1.0.0-rc6-Testdaten.zip`
mit `ANLEITUNG.txt`.

## Prüfung

Lokal, ohne CI, nur fiktive Daten.

- Volle Testsuite: 2208 Tests, alle bestanden (0 Fehler, 0 übersprungen).
- Mustang 2.26 (veraPDF) und KoSIT 1.6.3 mit XRechnung-Konfiguration 3.0.2:
  alle Beispielrechnungen aus AppImage und Windows-ZIP gültig (PDF/A-3b,
  EN 16931); die einzige Warnung ist CII-SR-475 bei einem UBL-Eingang mit zwei
  Anhängen, wie in den Vorversionen.
- AppImage und Windows-ZIP (unter Wine) mit Rauchtest: alle 15 Beispielvarianten
  gültig, Fehlerordner leer, Updateprüfung ohne Netz still.
- Neue Tests für die Pflichtangaben-Spalte, die Markierung in dunkel und hell,
  die Feldreihenfolge und die Begriffe nach EN 16931.

## Prüfsummen (SHA256)

```
ddc0be613e0766c00d6e7d2399a8e5d1fcb28a42eac8fac0d964279b1fe95c1b  Fakturafalter-1.0.0-rc6-x86_64.AppImage
3014f1abbb297e67b992202e71870392ba034bfd5d24f759c8897a677d553876  Fakturafalter-1.0.0-rc6-Windows-x86_64.zip
874f1d4f2d99732d2fc055a53fdee78afaf18c630de83c5c4bf3aa795381073b  Fakturafalter-1.0.0-rc6-Testdaten.zip
```

## Credits

Konzept und Idee: deciderino. Code: geschrieben von der KI Grok Bot.
