# CSV-Format für Fakturafalter

Fakturafalter liest Rechnungsdaten aus einem CSV-Export der Warenwirtschaft (ERP). Ein **Profil**
(YAML-Datei) beschreibt, wie der Export aussieht. Hier steht, welches Format erwartet wird und
welche Spalten mindestens vorhanden sein müssen.

Wer den Export festlegen oder in der Warenwirtschaft implementieren will, nimmt die
[CSV-Exportspezifikation](csv-standard.md) (ab 0.9.9). Trägt die Kopfzeile die neun
Pflichtnamen (`Rechnungsnummer`, `Rechnungsdatum`, `Leistungsdatum`, `Kundennummer`,
`Bezeichnung`, `Menge`, `Einheit`, `Einzelpreis`, `Steuersatz`), greift das **eingebaute
Standardprofil** – ohne Assistenten, mit letzter Priorität. Vorlagen speicherst du unter
Einstellungen → Eingang & Vorlagen → „CSV-Vorlage speichern…“. Abweichende Spaltennamen
richtest du weiterhin mit „Neue CSV einrichten…“ ein.

## Erwartete Form

- Kodierung **UTF-8**
- Trennzeichen **Semikolon** (`;`), Textbegrenzer `"`
- erste Zeile = Spaltennamen
- Zahlen mit **Dezimalkomma** (`1234,50`; Tausenderpunkt erlaubt: `1.234,50`)
- Datum **TT.MM.JJJJ** (`02.10.2026`)
- **eine Zeile je Position**; die Kopfwerte (Rechnungsnummer, Datum, Kunde …) stehen in jeder
  Zeile der Rechnung gleich. Zeilen mit derselben Rechnungsnummer bilden eine Rechnung.
  Ohne Spalte für die Rechnungsnummer gilt ab 1.0.0-rc7 der Dateiname, und die ganze Datei ist
  eine Rechnung (siehe [Rechnungsnummer aus dem Dateinamen](#rechnungsnummer-aus-dem-dateinamen-ab-100-rc7)).
  Eine Zeile ohne Menge und Preis, aber mit Text (z. B. in der Bezeichnung), ist eine
  **Textzeile**; eine Zeile, die nur Kopffelder trägt, eine **gewollte Leerzeile**.
  Beides gilt ab 0.9.8.1 auch in diesem Standardaufbau (nicht nur bei `bloecke`).

## Excel und LibreOffice Calc (ab 1.0.0-rc2)

Statt einer CSV darf der Export auch eine **Excel-Mappe (`.xlsx`)** oder eine
**LibreOffice-Calc-Tabelle (`.ods`)** sein. Eingerichtet wird sie im Assistenten wie
eine CSV („Neue CSV einrichten…“, Dateiauswahl „CSV- und Tabellendateien“):

- **Tabellenblatt:** vorgeschlagen ist das aktive (bzw. erste sichtbare) Blatt.
- **Kopfzeile steht in Zeile:** Titelzeilen über den Spaltenüberschriften erkennt der
  Assistent und schlägt die erste passende Zeile vor; du kannst sie ändern.
- Trennzeichen und Zeichensatz entfallen. Zahlen- und Datumszellen übernimmt
  Fakturafalter **genau**: Beträge als Dezimalzahl ohne die Rundungsreste der
  Tabellenkalkulation (z. B. `0,30` statt `0,30000000000000004`), Datumszellen als Datum,
  Prozentzellen (`19 %`) als Steuersatz 19. Bei Formeln zählt der zuletzt gespeicherte
  Wert; eine Formel ohne gespeicherten Wert bleibt leer.
- Das Profil merkt sich Blatt und Zeile (`datei.blatt`, `datei.startzeile`, Muster
  `*.xlsx` bzw. `*.ods`). Fehlt das Blatt später, passt das Profil nicht (Meldung mit
  Blattnamen), nichts wird geraten.
- Die Tabellen laufen über den Eingangsordner und über **Umwandeln …** im Hauptfenster.

*Nicht unterstützt:* das alte Excel-Format `.xls` (in Excel als `.xlsx` speichern),
verschlüsselte Mappen sowie Textdokumente (`.docx`, `.doc`, `.odt`, `.rtf`).
Tipp für Textdokumente: als PDF speichern und unter „Nur PDF“ anlernen, oder aus der
Warenwirtschaft (ERP) als CSV exportieren.

## Spaltennamen mit BT-Nummer (ab 1.0.0-rc2)

Trägt eine Spalte statt eines Namens die **BT-Nummer** aus EN 16931 (`BT-1`, `BT-13`,
auch `bt_13`, `BT 13` oder `Bestellnummer (BT-13)`), ordnet der Assistent sie direkt
diesem Feld zu – vor jeder Namenserkennung, auch in Block-Kopfzeilen. Eigene
Feldschlüssel aus Profilen (z. B. `kundennummer`) gelten genauso. Für Felder ohne eigene
BT-Nummer im Modell gilt: `BT-46` → Kundennummer, `BT-131` → Gesamtpreis der Position,
`BT-152` → Steuersatz, `BT-81` → Zahlungsart.

In der Feldliste des Assistenten steht die BT-Nummer grau neben dem Namen; der Tooltip
nennt den amtlichen Namen („Im Standard: BT-13 Bestellreferenz (Purchase order reference)“).
„Feld suchen …“ findet auch Käufer/Verkäufer, Buyer/Seller und BT-Nummern.

## Was das Profil sonst zulässt

| Einstellung | Möglich |
|---|---|
| Kodierung | `auto`, `utf-8`, `utf-8-sig` (mit BOM), `cp1252`, `cp850`, `iso-8859-15`, `utf-16`. `auto` (ab 1.0.0-rc3): ein Byte-Order-Mark wird immer abgeschnitten; erkannt werden UTF-8, UTF-16 (mit und ohne BOM), DOS (`cp850`) und sonst Windows-1252. Ab 1.0.0-rc4 gilt DOS nur bei klarem Beleg (z. B. „ß“ nach einem Vokal wie in „Straße“); ein einzelnes „á“ wie in „Novák“ reicht nicht mehr. War die Erkennung unsicher, sagt es der Assistent. Im Assistenten wählbar sind auch UTF-16 und DOS (cp850). |
| Zeilenende | `LF`, `CRLF` und alte Mac-Zeilenenden (nur `CR`, ab 1.0.0-rc3) |
| Trennzeichen | `;` `,` Tabulator `\|` oder `auto`. `auto` (ab 1.0.0-rc3): gewählt wird das Zeichen, das in den ersten 20 Zeilen am häufigsten und mit gleicher Spaltenzahl vorkommt; nur bei Gleichstand entscheidet die Python-Erkennung (`csv.Sniffer`). Eine erste Zeile `sep=;` legt das Trennzeichen fest. |
| Kopfzeile / Zeilen überspringen | ja/nein, Anzahl. „Kopfzeile steht in Zeile“ gilt ab 1.0.0-rc3 auch für CSV (Titelzeilen darüber werden übersprungen). `kopfzeile: false` wirkt nur im Blockaufbau. |
| Zahlen | Dezimal- und Tausenderzeichen frei (`1.234,50` oder `1,234.50`) |
| Datum | jedes feste Format, z. B. `%d.%m.%Y`, `%d.%m.%y`, `%Y-%m-%d`, `%m/%d/%Y` (US-Datum; `10/02/2026` gilt als mehrdeutig, die Vorschau zeigt den Monatsnamen). Ab 1.0.0-rc3 wird ein Datum mit Uhrzeit oder ISO-`T` gelesen, die Uhrzeit fällt weg. |
| Beträge | ab 1.0.0-rc3 auch mit `€`, `EUR`, `$`, `CHF`, `£`, in Klammern `(1,50)` (negativ) oder mit „−“. Eine andere Währung am Betrag als in der Rechnung führt nach „Zu prüfen“. Beträge mit mehr als zwei Nachkommastellen ebenfalls. |
| Aufbau | `zeile_je_position` (Standard, mehrere Rechnungen je Datei), `bloecke` (ab 0.9.8, eine Datei = eine Rechnung; ab 0.9.9: Marker und freie Felder; ab 0.9.10: Satzart als Anfangsregel, Spalten je Block), `satzart` (Kopf- und Positionszeilen, z. B. K/P), `feste_breite` (nur mit einem von Hand geschriebenen Profil, nicht im Assistenten) |
| Kopfwerte nur in der ersten Zeile | ab 1.0.0-rc3: `aufbau.auffuellen: true` übernimmt leere Kopfwerte (Rechnungsnummer, Kunde, Datum …) aus der Zeile darüber; Beträge nie. Bei Satzart ohne Nummer in den Positionszeilen: `aufbau.rechnung_schluessel: fortlaufend`. |
| Fuß- und Summenzeilen | ab 1.0.0-rc3: reine Summen- und Seitenzeilen werden übersprungen. Ab 1.0.0-rc4 bleibt eine Zeile mit Menge und Einzelpreis eine Position, auch wenn darin „Summe“, „Gesamt“ oder „Übertrag“ steht; wird eine Zeile mit Zahlen übersprungen, kommt die Rechnung nach „Zu prüfen“. Textzeilen nach der letzten Rechnungszeile: `aufbau.fusszeilen: pruefen` (Standard, nach „Zu prüfen“), `vorzeile` (als Text an die Position darüber) oder `ignorieren`. Nur in der YAML-Datei. |
| Nachkommastellen bei Preisen | ab 1.0.0-rc3: `zahlen.preis_stellen`: `quelle` (Standard), `2`, `3` oder `4` (kaufmännisch gerundet, nur Einzelpreise) |
| Spaltennamen | frei; das Profil ordnet jede Spalte einem Feld zu. Groß- und Kleinschreibung zählt nicht (ab 1.0.0-rc3). Doppelte Namen werden eindeutig: „Preis“, „Preis (2)“. Heißt die Preisspalte „brutto“ oder „inkl.“, warnt der Assistent (Fakturafalter erwartet Nettopreise). Unsichere Vorschläge sind gelb markiert. |
| Kopfwerte | ab 1.0.0-rc3 müssen wiederholte Kopfwerte (auch die Währung) innerhalb einer Rechnung gleich sein, sonst „Zu prüfen“. Ab 1.0.0-rc4 zählt bei Beträgen wie Anzahlung oder Summen der erste belegte Wert, auch wenn er nicht in der ersten Zeile steht (Info „aus Zeile n“). Ein Leistungsdatum je Position wird als Positionsdatum (BT-134) gelesen. |
| PLZ | eine vierstellige Zahl aus Excel mit Land DE bekommt die führende Null zurück, mit Hinweis (ab 1.0.0-rc3) |
| Einheiten, Steuer | Hausbezeichnungen (`Stk`, `Std`, Steuerschlüssel `1`/`2` …) werden im Profil übersetzt |

## Mindestspalten

Pflichtangaben nach § 14 Abs. 4 UStG bzw. EN 16931, soweit sie **nicht fest im Profil** stehen.
Fest im Profil stehen: Verkäufer (Name, Anschrift, USt-IdNr. oder Steuernummer), IBAN,
Währung (EUR), Rechnungsart (380), Land des Käufers (DE), Einheiten- und Steuerübersetzung.
Ab 1.0.0-rc4 gilt die Summenregel: Beträge aus der Quelle haben Vorrang und werden auf den Cent genau
geprüft; Fakturafalter rechnet nur, was fehlt, und kennzeichnet es. Fehlt der Positionsbetrag, entsteht er aus
Menge × Einzelpreis ÷ Preiseinheit. Liefert die Datei keinen **Steuerbetrag** (Summe USt, USt-Betrag je Zeile,
Steuerblock je Steuersatz oder Brutto bzw. Zahlbetrag), berechnet Fakturafalter die Umsatzsteuer je Steuersatz
und vermerkt das als Warnung, aber nur, wenn die Datei vollständig gelesen wurde; sonst kommt sie nach
„Zu prüfen“ (in rc3 immer). Details:
[Handbuch, Summenregel](handbuch.md#summenregel-quelle-hat-vorrang).

| Spalte (Beispielname) | Bedeutung | BT | Beispiel |
|---|---|---|---|
| Rechnungsnr | fortlaufende, einmalige Rechnungsnummer; ohne Spalte gilt der Dateiname (ab 1.0.0-rc7) | BT-1 | `SK-2026-0412` |
| Datum | Rechnungsdatum | BT-2 | `02.10.2026` |
| Lieferdatum | Tag der Lieferung/Leistung – **oder** stattdessen zwei Spalten Leistung von/bis (BT-73/BT-74) **oder** eine Spalte Leistungsmonat (`10/2026`, § 31 Abs. 4 UStDV) | BT-72 | `01.10.2026` |
| Kundenbezeichnung 1 (oder Kunde) | Name des Käufers, Zeile 1 (Zeilen 2 und 3 optional, siehe unten) | BT-44 | `Café Morgenrot` |
| Strasse | Straße und Hausnummer des Käufers (oder Straße plus Spalte Hausnummer, siehe unten) | BT-50 | `Lindenplatz 2` |
| PLZ | Postleitzahl des Käufers | BT-53 | `31134` |
| Ort | Ort des Käufers | BT-52 | `Hildesheim` |
| Artikel | Bezeichnung der Leistung | BT-153 | `Dinkelbrötchen` |
| Menge | Menge | BT-129 | `30` |
| Einheit | Mengeneinheit (Hausbezeichnung, im Profil übersetzt) | BT-130 | `Stk` |
| Einzelpreis | Einzelpreis netto | BT-146 | `0,55` |
| USt-Satz | Steuersatz oder Steuerschlüssel (im Profil übersetzt in Kategorie und Satz; bei Befreiung mit Grund) | BT-151/BT-152 | `7` |

Der **Name des Käufers** (BT-44, Spalte oft `Kundenname` oder `Kundenbezeichnung 1`) ist Pflicht
und kommt aus der Datei. Eine Kundennummer allein reicht nicht; es gibt keinen
Kundenstamm mehr. Straße, PLZ und Ort bleiben empfohlene Angaben in der Quelle.

## Optionale Spalten

- Kennung des Käufers (Kundennummer, BT-46; ersetzt den Namen des Käufers nicht)
- Positionsnummer (BT-126), Artikelnummer des Verkäufers (BT-155)
- Bestellnummer (BT-13), Leitweg-ID (BT-10)
- USt-IdNr. (BT-48) und E-Mail (BT-49) des Käufers, Land (BT-55)
- **Adresszusatz** des Käufers (BT-51, Adresszeile 2, z. B. Abteilung oder Gebäude; im XML `ram:LineTwo`).
  Im Profil: `BT-51: {spalte: Adresszusatz}`
- Netto-, USt- und Bruttosumme laut Warenwirtschaft (BT-109/BT-110/BT-112). Ab 1.0.0-rc3 werden sie
  übernommen und exakt gegengeprüft; ab 1.0.0-rc4 ist kein Steuerbetrag mehr Pflicht (siehe oben).
- **Zahlbetrag** (BT-115, ab 1.0.0-rc3): exakt geprüft gegen Brutto − Anzahlung (BT-113) + Rundungsbetrag
  (BT-114, ab 1.0.0-rc4). Anzahlung und Rundungsbetrag kommen nur aus der Quelle; eine negative Anzahlung kommt
  ab 1.0.0-rc4 nach „Zu prüfen“ (rc3 drehte das Vorzeichen still um).
- **Weitere Felder** (ab 1.0.0-rc4): 28 weitere Felder der EN 16931 in der eingeklappten Gruppe „Weitere
  Felder“ des Assistenten, z. B. Fälligkeitsdatum (BT-9, hat Vorrang vor dem Zahlungsziel in Tagen),
  Rundungsbetrag (BT-114), Handelsname, Telefon und Ansprechpartner des Käufers. Die Liste steht in
  [csv-standard.md § 4.9](csv-standard.md#49-weitere-felder-ab-100-rc4). Spaltennamen wie `BT-9` oder `BT-49-1`
  ordnet der Assistent direkt zu. Klingt eine Spalte nach einem Feld, ist aber keinem zugeordnet, nennt der
  Assistent sie.
- **USt-Betrag** je Zeile (ab 1.0.0-rc3): Umsatzsteuer dieser Zeile in Euro; je Steuersatz addiert und je
  Zeile auf den Cent genau geprüft.
- **Positionsbetrag** (BT-131): wird ab 1.0.0-rc3 übernommen und nachgerechnet.
- **Hausnummer** und **Liefer-Hausnummer** (ab 1.0.0-rc3): eigene Spalte, wird an die Straße gehängt, nie
  doppelt. Steht in der Straße schon eine andere Nummer, kommt die Rechnung nach „Zu prüfen“. Spalten wie
  „Straße und Hausnummer“ oder „Straße + Nr.“ gelten als Straße.
- **Preiseinheit** (BT-149): auf wie viele Einheiten sich der Einzelpreis bezieht, z. B. `100` für
  „Preis pro 100 Stk“. Fehlt die Spalte oder ist die Zelle leer, gilt `1`. Gesamt = Menge × Einzelpreis
  ÷ Preiseinheit (500 Stk zu 4,80 € pro 100 Stk = 24,00 €). Im Profil: `BT-149: {spalte: Preiseinheit, typ: zahl}`

## Blöcke mit eigener Kopfzeile (ab 0.9.8, überarbeitet ab 0.9.9)

Manche Exporte legen in **einer Datei eine Rechnung** ab, aber in mehreren
Abschnitten: zuerst die Positionen, darunter Zahlung oder Summen – jeder Abschnitt
mit einer eigenen Kopfzeile. Im Profil: `aufbau.art: bloecke`. Welche Felder in
welchem Block stehen, ist frei wählbar; die Pflichtprüfung läuft am Ende über die
zusammengeführte Rechnung. Positionsfelder (Bezeichnung, Menge, Preis, Einheit,
Zeilensteuer, …) gehören nur in den **einen wiederholenden** Block
(`wiederholend: true`; in älteren Profilen: `typ: positionen`).

- Eine Zeile gilt als neue Block-Kopfzeile, wenn mindestens *n* Zellen (Standard
  `kopfzeile_schwelle: 2`) **zugeordnete** Spaltennamen sind, oder wenn sie
  **exakt** einer im Profil gespeicherten `kopfzeile` entspricht. Unbenutzte Namen
  zählen nicht für die Schwelle, dürfen aber stehen. Beginnt die Datei weder mit
  einer Kopfzeile noch mit einem Marker, geht die Rechnung nach „Zu prüfen“.
- Optional erkennt ein Block eine **Markerzeile** (`bloecke[].marker`, z. B.
  `#Kopf`, `#Positionen`; auch ohne `#` erlaubt). Vergleich: erste nicht-leere
  Zelle, ohne Groß/Klein-Unterschied (`name_norm`), alle anderen Zellen leer,
  exakter Wortlaut. Die Markerzeile erscheint nicht auf der Rechnung. Die nächste
  Zeile darf eine Kopfzeile sein; kennt das Profil die Spalten schon und die
  nächste Zeile ist keine Kopfzeile, sind das bereits Daten. `#LEER` (bzw. der
  eingestellte Platzhalter) kann kein Marker sein. Ein Kommentar wie
  `# bitte nicht …` ist kein Marker.
- Leere Zeilen zwischen Blöcken trennen nur; sie erscheinen nicht auf der Sichtseite.
- Kopffelder (Rechnungsnummer, Datum, Kunde, Skonto, Summen, Lieferanschrift …)
  dürfen in jedem Block stehen, auch wiederholt. Gleiche Werte werden
  zusammengeführt, abweichende Werte halten die Rechnung in „Zu prüfen“ an.
  Zwei verschiedene Rechnungsnummern oder ein zweiter Positionsblock → „Zu prüfen“.
- **Textzeilen** (wie im Standardaufbau, ab 0.9.9 vollständig angeschlossen):
  Menge und Preis leer oder `0` / `0,00`, Text vorhanden → der Text hängt
  standardmäßig als Beschreibung (BT-154) an der Position darüber (`zwischen:
  vorher`; Option `nachher`: untere Position, im Blockaufbau ebenfalls als
  BT-154). Eine Textzeile *vor* der ersten Position: Standard Hinweistext
  (BT-22), optionale `verwaist`. Ab 1.0.0-rc7 steht dieser Text auch auf der
  Sichtseite, über der Positionstabelle.
- **Gewollte Leerzeile** auf der Sichtseite: Platzhalter (Standard `#LEER`)
  und/oder eine Zeile, die nur Kopffelder trägt (`leerzeile_modus`).
- Steht nur der Preis, entscheidet `preis_ohne_menge` (`pruefen` / `eins` / `kommentar`).
- Im Assistenten (ab 0.9.10, erweitert ab 0.9.11): nach dem Format **Blöcke festlegen**.
  Blöcke lassen sich frei anlegen, umbenennen und als Bereich aufziehen. Die Blockart
  (*normaler Block* oder *sich wiederholend / Positionsblock*) wählst du selbst;
  sie wird nicht aus zugeordneten Feldern abgeleitet. Ein normaler Block liefert nur
  einen Teil der Rechnungsinfo (z. B. Kunde, Beleg, Summen); die Rechnung entsteht
  aus allen Blöcken zusammen. Mehrere normale Blöcke dürfen nicht kollidieren
  (Kunde und Beleg nicht beide als Typ `kopf`). Die Anfangsregel wird aus den ersten
  inhaltlichen Zeilen abgeleitet: Satzart-Wert (auch in einer Datenzeile, z. B.
  `#Kopf;Testkunde;…`), dann die enge Markerform, dann Kopfzeile
  (*verfügbar ab 0.9.10*; Marker *verfügbar ab 0.9.9*; Satzart in der Datenzeile
  *verfügbar ab 0.9.11*). Zeilennummern werden nicht gespeichert. Blockende ist der
  nächste erkannte Blockstart oder das Dateiende. Weiter auf dieser Seite ist nur
  gesperrt, wenn kein Block existiert oder ein Block keine Zeilen hat; fehlende
  Anfangsregel und abweichende Anzahl wiederholender Blöcke sind Warnungen.
  Danach **Spalten je Block** – dieselbe Position darf je Block ein anderes Feld
  sein. Weiter erst, wenn die Pflichtfelder zugeordnet sind:
  Rechnungsdatum, Bezeichnung der Position, Menge, Einzelpreis (netto),
  Steuersatz oder Steuerschlüssel und Name des Käufers (BT-44). Die Kundennummer ist
  optional. Die Rechnungsnummer ist Pflicht, aber ohne Spalte gilt ab 1.0.0-rc7 der
  Dateiname („✓ aus dem Dateinamen“ in der Spalte Pflichtangaben, dazu eine Hinweiszeile). Über der Feldliste steht „Feld suchen …“ (gruppierte Liste, filtert
  beim Tippen nach Label, Tooltip und typischen Spaltennamen). Gespeichert werden Name und 1-basierte
  Position; beim Lesen hat der Name Vorrang, wenn die Kopfzeile ihn trägt. Ein
  Kopffeld in mehreren Blöcken wird verglichen (Abweichung → Zu prüfen). Probe
  und Eingang nutzen denselben Lesepfad. Dunkles und helles Theme setzen eigene
  Blockfarben mit fester Schriftfarbe (WCAG AA).
  Ab 1.0.0-rc6 ist die Seite kompakter: Ein Hinweis steht in einer Zeile (der
  ganze Text im Tooltip). Rechts daneben listet eine schmale Spalte
  „Pflichtangaben“ jedes Pflichtfeld mit Block und Spalte: grüner Haken und
  getönte Zeile = zugeordnet, oranges „!“ = fehlt noch, graues „○“ = optional.
  Sind alle zugeordnet, steht darunter grün „Alle Pflichtangaben zugeordnet“.
  Die Feldliste zeigt zuerst die Gruppe „Pflichtangaben“, danach die übrigen
  Gruppen aufsteigend nach BT-Nummer; Zusatzfelder ohne eigene BT-Nummer
  (z. B. Name des Käufers Zeile 2) stehen direkt hinter ihrem BT-Feld. Die
  Feldnamen folgen der EN 16931 („Name des Käufers“, „Käufer – Ort“,
  „Artikelnummer des Verkäufers“); die Suche findet auch die alten Wörter
  („Kundenname“). Das Fenster des Assistenten lässt sich auf 1024 × 640
  verkleinern; jede Seite rollt, „Zurück“ und „Weiter“ bleiben sichtbar.
- Der Aufbau `satzart` bleibt parallel bestehen; alte Profile ohne `anfang`
  werden aus `marker` bzw. `kopfzeile` abgeleitet und laufen unverändert.
- Bestehende Block-Profile ohne `marker` und `wiederholend` laufen unverändert weiter.


Skonto und Zahlungsziel stehen in eigenen Spalten (`Skonto`, `Zahlungsziel mit
Skonto`, `Zahlungsziel`). Fakturafalter setzt das Fälligkeitsdatum (BT-9) auf
Rechnungsdatum plus **Nettotage** – das Skontodatum ersetzt BT-9 nicht. Sobald
Satz *und* Tage einer Stufe gesetzt sind, stehen in BT-20 zuerst maschinenlesbare
Zeilen der XRechnung-Konvention, danach der bisherige deutsche Klartext:

```
#SKONTO#TAGE=10#PROZENT=2.00#
2 % Skonto innerhalb von 10 Tagen (bis 10.12.2026), zahlbar innerhalb von 14 Tagen ohne Abzug (bis 14.12.2026).
```

In der CSV bleibt das Dezimalkomma (`2` oder `2,00`); in der Konventionszeile
steht der Dezimalpunkt mit genau zwei Nachkommastellen, und nach jeder Stufe
folgt ein Zeilenumbruch. Optional: `Skonto-Basisbetrag`, wenn nicht der volle
Zahlbetrag gilt, sowie eine zweite Stufe (`Skonto 2`, `Zahlungsziel mit Skonto 2`,
`Skonto-Basisbetrag 2`). Fehlt Satz oder Tage einer Stufe, entfällt die
Konventionszeile. Der Sichtteil der PDF zeigt nur den Klartext. Werte können
auch als Profil-Standard kommen (CSV hat Vorrang).
Bei Gutschrift (381) entfällt strukturiertes Skonto typischerweise.

Verzug oder Mahnung nur als Klartext ohne `#`, etwa in der Bemerkung (BT-22).
Eine Zeile `#VERZUG#` ist in XRechnung 3.0.2 unzulässig und wird nicht erzeugt.
Einzelheiten: [csv-standard.md](csv-standard.md#46-zahlung-und-skonto).

Beispiele (fiktiv): `beispiele/variante-blo_hotel.csv` (SK-2026-0413) und
`beispiele/variante-blo_getrennt.csv`. Profil: `beispiele/profil-variante-blo.yaml`.
Ab 0.9.9 außerdem `beispiele/beispiel-bloecke-klassisch.csv` (Kopf, Positionen,
Zahlung), `beispiele/beispiel-bloecke-frei.csv` (Felder frei verteilt, Kommentar
und `#LEER`) und `beispiele/beispiel-bloecke-marker.csv` (Erkennung über `#Kopf`,
`#Positionen`, `#Summen`) mit den zugehörigen `profil-beispiel-bloecke-*.yaml`.
Ab 0.9.10 außerdem `beispiele/beispiel-satzart-bloecke-koepfe.csv` (Satzart und eigene Kopfzeile je Block),
`beispiele/beispiel-satzart-bloecke-marker.csv`,
`beispiele/beispiel-satzart-gleiche-positionen.csv` (gleiche Spaltenposition, andere Bedeutung) und
`beispiele/beispiel-satzart-ohne-blockkopf.csv` (nur Satzart K/P/S) mit den zugehörigen
`profil-beispiel-satzart-*.yaml`.
Ab 0.9.11 außerdem `beispiele/beispiel-satzart-marker-in-spalte.csv` (fiktiv: `#Kopf` und `#Beleg` als Satzart-Wert in der Datenzeile, kurze Datumsangaben TT.MM.JJ, getrennte Blöcke Kunde und Beleg). Ab 0.9.11.1 wertet der Eingang (und die Probe-Liste) dieselben Block-Felder gegen die jeweilige Block-Kopfzeile aus wie die Sichtseiten-Vorschau. Ab 1.0.0-rc1 außerdem `beispiele/beispiel-satzart-pos-kopf-und-restzeile.csv` (fiktiv: `#Kunde`/`#Beleg`/`#Pos`, Kopfzeile vor den Positionszeilen, Währung `EURO` → EUR, Textzeilen und eine Restzeile am Ende ohne falsches „Spalte fehlt“).
Standardaufbau: `beispiele/variante-zjp_textzeilen.csv` (fiktiv, RE-2026-0818:
Kommentar und Leerzeile über der Position, Kommentar darunter; netto 394,40 /
USt 74,94 / brutto 469,34). Profil: `beispiele/profil-variante-zjp-textzeilen.yaml`.

## Textzeilen, Darstellung und Mengen (ab 0.9.8.1, ab 0.9.9 auch im Blockaufbau)

In den Aufbauten `zeile_je_position` und `bloecke` gilt:

- **Leer** sind leere Zellen, nur Leerzeichen sowie `0` / `0,00`. Menge *und* Preis leer oder 0 → keine Position (Textzeile oder gewollte Leerzeile). Steht nur die Menge, ist es eine Position. Steht nur der Preis, entscheidet `aufbau.textzeile.preis_ohne_menge`: `pruefen` (Standard), `eins` (Menge 1) oder `kommentar`.
- Spalten auf „nicht verwenden“ zählen nirgends mit, auch nicht bei der Erkennung von Kommentar- und Leerzeilen.
- Ohne zugeordnete Positionsspalte erhalten echte Positionen die Nummern 1, 2, 3 … Mit Spalte gilt die Nummer aus der Warenwirtschaft (BT-126 in der XML immer eindeutig). `sicht.positionsnummer: false` blendet die Nummer nur auf der Sichtseite aus.
- `sicht.menge_exakt: true` (Standard): die Sichtseite zeigt die Menge wie in der CSV (`40,00`). In der XML bleibt der Zahlenwert normal.
- `sicht.einheit: csv` zeigt den Einheitentext aus der CSV; Standard `kurz` (z. B. `Stk.`). In der XML steht weiter der Rec-20-Code in BT-130.
- `aufbau.einheit_fehlt_stueck: true` (ab 0.9.8.3): Positionen mit Menge und Preis, aber leerer Einheit, erhalten Stück (Rec 20 H87). Auf der Sichtseite steht die Einheit ab 1.0.0-rc2 wie bei den übrigen Positionen, also als Kurzform „Stk.“ (bei „Einheit wie in der CSV“ der CSV-Text einer anderen Stück-Position derselben Rechnung, sonst „Stk.“). Im Protokoll erscheint der Hinweis „Einheit fehlte, Stück angenommen“ (kein Prüffall). Standard `false`: fehlende Einheit bleibt „Zu prüfen“. Die Option wirkt in der gemeinsamen Rechnungserzeugung, also auch in anderen Aufbauten, wenn sie im Profil steht. Kommentarzeilen bleiben unverändert.
- Kommentarzeilen stehen im Standardaufbau auf der Sichtseite ohne Vorsatz „Beschreibung:“ direkt unter der Position (XML: BT-154). Im Blockaufbau und bei einer eigenen Beschreibungsspalte steht „Beschreibung:“ davor. `sicht.kommentar_ohne_bezeichnungen: true` zeigt in den Unterzeilen nur den Wert, ohne Vorsatz: Art.-Nr., Ihre Art.-Nr., GTIN, Beschreibung, Ursprungsland, Bestellpos., Kostenstelle, Objekt, Leistungszeitraum, Hinweis. Zeichnungs-Nr./Index, Merkmale, Listenpreis und Zu-/Abschläge behalten ihren Text. Die XML bleibt gleich. Im Assistenten heißt der Schalter ab 1.0.0-rc6 „Vorsätze wie „Beschreibung:“ und „Art.-Nr.“ auf der Rechnung weglassen“ und steht im Schritt „Textzeilen“ direkt unter „Text ohne Menge/Preis kommt nach“ (bis rc5: „Unterzeilen ohne Vorsatz anzeigen“ im Schritt „Darstellung“). Er wird ab rc6 für jeden Aufbau gespeichert; bis rc5 ging er im Block- und Satzart-Aufbau beim Speichern verloren. Block-Profile ohne `sicht` sehen weiter aus wie bisher.
- `aufbau.textzeile.ziel`: `BT-154` (Standard, Beschreibung) oder `BT-153` (der Text wird an die Bezeichnung angehängt). Ab 1.0.0-rc6 wirkt `BT-153` auch im Standardaufbau; bis rc5 landete der Text dort trotzdem in BT-154.
- `aufbau.textzeile.zwischen: nachher` (Assistent: „Text zwischen zwei Positionen“ → „Zur folgenden Position“): Im Standardaufbau (auch Excel) steht der Text auf der Sichtseite über der folgenden Position, in der XML aber nur als Hinweis zur Rechnung (BT-22), nicht bei der Position. Im Blockaufbau hängt er als BT-154 an der folgenden Position. Text, der bei der Position stehen soll: `vorher` (Standard).
- Im Assistenten folgen (beim Blockaufbau nach „Blöcke festlegen“ und „Spalten je Block“) die Schritte „Textzeilen“ und „Darstellung“ (PDF-Bezeichnung umbenennen, optionale Felder ausblenden, Schalter „Wenn die Einheit fehlt, Stück eintragen“). „Darstellung…“ ist später auch direkt in den Einstellungen am Profil erreichbar; „Zurück“ führt von dort zu den Textzeilen.

## Profile in den Einstellungen (ab 0.9.8)

In der Konfiguration darf `csv_profile` eine Zeichenkette (Pfad) oder
`{datei: …, aktiv: true|false}` sein. Fehlt `aktiv`, gilt das Profil als aktiv
(bestehende Konfigurationen bleiben gültig). Die Reihenfolge in der Liste ist
die Prüf-Reihenfolge: das erste *aktive* passende Profil gewinnt. Ein
Block-Profil passt ab 0.9.9.1 nur, wenn seine zugeordneten Spalten als
Kopfzeilen in der Datei vorkommen (nicht schon bei ein paar gemeinsamen Namen).
Das Protokoll (`protokoll.tsv`) hat eine neunte Spalte mit dem Profilnamen;
weitere passende Profile weiter unten werden dort erwähnt.
Ab 0.9.10 richtet der Assistent Blockdateien farbig ein (Blöcke festlegen, ab 0.9.11 frei benennbar,
Spalten je Block, Satzart als Anfangsregel). Probe und Eingang nutzen denselben
Lesepfad; bei mehreren passenden Profilen gewinnt das spezifischste, bei
Gleichstand das weiter vorne in der Liste.

## Rabatt, Zuschlag, Gutschrift, Lastschrift und weitere Felder (ab 0.6.0)

Alle Felder sind freiwillig. Fehlt eine Spalte, bleibt alles wie bisher. Bestehende Profile laufen unverändert.
Der CSV-Assistent schlägt diese Felder nur vor, wenn der Spaltenname genau passt, z. B. „Belegart“,
„Zeilenart“, „Rabatt %“, „Mandatsreferenz“. Sonst ordnet man sie in der Vorschau von Hand zu.

| Feld im Profil | Bedeutung | Werte / Beispiel |
|---|---|---|
| `belegart` | Belegart → BT-3 | `Rechnung`/`RE` = 380, `Gutschrift`/`GS` = 381, `Korrektur`/`KO` = 384, `Teilrechnung` = 326; eigene Werte unter `mappings.belegart` |
| `BT-25`, `BT-26` | Bezug auf die ursprüngliche Rechnung (Nummer, Datum) | `RE-2026-0101`, `05.10.2026` |
| `zahlungsart` | Zahlungsart → BT-81 | `Überweisung` = 58, `Lastschrift`/`LS` = 59, `Bar` = 10, `Karte` = 48; eigene Werte unter `mappings.zahlungsart` |
| `BT-89`, `BT-91` | SEPA-Lastschrift: Mandatsreferenz, IBAN des Käufers | `MANDAT-2026-007` |
| `BT-90` | Gläubiger-ID (sonst aus Einstellungen → Absender) | `DE98ZZZ09999999999` |
| `BT-113` | bereits gezahlt (Anzahlung) | `100,00` |
| `BT-92`/`BT-94`, `BT-97` | Rabatt auf die ganze Rechnung: Betrag oder %, Grund | `15,00` / `2` |
| `BT-99`/`BT-101`, `BT-104` | Zuschlag auf die ganze Rechnung (z. B. Fracht): Betrag oder %, Grund | `8,50`, `Versandkosten` |
| `BT-138` (`typ: prozent`), `BT-136`, `BT-139` | Rabatt je Position: % oder Betrag, Grund | `10`, `10 %` |
| `BT-141`/`BT-143` (`typ: prozent`), `BT-144` | Zuschlag je Position: Betrag oder %, Grund | `5,00` |
| `BT-148`, `BT-147` | Listenpreis und Preisnachlass je Einheit (Einzelpreis = Listenpreis − Nachlass) | `85,00`, `5,00` |
| `zeilenart` | Position oder Rabatt-/Zuschlagszeile | leer/`Position`, `Rabatt`, `Zuschlag`, `Fracht`, `Versand` |
| `BT-11` … `BT-19` | Projekt, Vertrag, Auftrag, Wareneingang, Lieferschein, Vergabe, Objekt, Kostenstelle | |
| `BT-70`, `BT-75` … `BT-80` | Lieferanschrift | |
| `BT-22`, `BT-83`, `BT-124`, `BT-59` | Bemerkung, Verwendungszweck, Link auf Unterlage, abweichender Zahlungsempfänger | |
| `BT-128` | Objektkennung je Position | `OBJ-7` |
| `BT-127`, `BT-154` … `BT-161`, `BT-132`, `BT-133`, `BT-134`/`BT-135` | Positionsnotiz, Beschreibung, Artikelnummer des Käufers, GTIN, Klassifizierung, Ursprungsland, Merkmal, Bestellposition, Kostenstelle, Leistungszeitraum je Position | |

- **Rabatt- und Zuschlagszeilen.** Ist die Spalte `zeilenart` auf `Rabatt` oder `Zuschlag` gesetzt, wird
  die Zeile keine Position. Sie wird zu einem Nachlass oder Zuschlag auf die ganze Rechnung (BG-20/BG-21).
  Der Betrag ist Menge × Preis bzw. der Positionsbetrag. Das Vorzeichen spielt keine Rolle. Die Steuer kommt
  aus der Steuerspalte der Zeile. Bei `aufbau.art: satzart` geht das Gleiche über eigene Satzarten:
  `aufbau: {rabatt: R, zuschlag: Z}`.
- **Fester Betrag ohne Steuersatz bei mehreren Sätzen** (ab 1.0.0-rc5): Fakturafalter verteilt ihn nicht
  anteilig. Liefert ein Block-Eingang einen Steuerblock je Steuersatz mit Netto und weicht genau ein Satz um
  genau diesen Betrag von der Summe seiner Positionen ab, gilt dieser Satz (Info im Protokoll); sonst kommt die
  Rechnung nach „Zu prüfen“. Ein Rabatt in Prozent gilt wie bisher für jeden Steuersatz.
- **Gutschrift.** Ist `belegart` = Gutschrift, dürfen Mengen oder Preise negativ sein. Fakturafalter übernimmt
  sie als positive Beträge, denn bei Belegart 381 steckt das Vorzeichen in der Belegart.
  Negative Preise auf normalen Rechnungen werden als negative Menge übernommen (BR-27).
- **Lastschrift.** Mandatsreferenz (BT-89) und IBAN des Käufers (BT-91) stehen in der Quelle.
  Eine Mandatsreferenz ohne Zahlungsart-Spalte bedeutet Lastschrift.

Beispiel: `beispiele/variante-d_rabatt_gutschrift_lastschrift.csv` mit `beispiele/profil-variante-d.yaml`.

## Kundenbezeichnung 1–3 und Angaben unter der Positionsbezeichnung (ab 0.9.5)

Alles außer dem **Namen des Käufers** (BT-44, erste Namenszeile) ist freiwillig. Eine Spalte `Kunde`
mit Werten wie `K-1001` wird als Kundennummer vorgeschlagen; trotzdem muss eine Namensspalte
als Pflicht zugeordnet werden. `kunden_name_2` und `kunden_name_3` bleiben optionale weitere Zeilen.

| Feld im Profil | Spalte (Beispiel) | Wirkung |
|---|---|---|
| `BT-44` | `Kundenbezeichnung 1` bzw. `Kundenname` | Pflicht |
| `kunden_name_2`, `kunden_name_3` | `Kundenbezeichnung 2`, `Kundenbezeichnung 3` | optional; leer = keine Zeile |
| `zeichnungsnummer`, `index` | `Zeichnungsnummer`, `Index` | optional; im XML Artikelmerkmal (BT-160/BT-161) „Zeichnungsnummer“ bzw. „Index“ |

- **Im PDF** steht jede gefüllte Kundenbezeichnung in einer eigenen Zeile des Adressblocks, leere Zeilen
  entfallen (keine Lücke). **Im XML** gibt es nur einen Käufernamen: BT-44 = die gefüllten Zeilen mit je einem
  Leerzeichen verbunden (`Feinmechanik Beispiel GmbH Werk Süd Wareneingang Tor 3`). Adresszusatz (BT-51) und
  Ansprechpartner (BT-56) bleiben eigene Felder.
- Fehlt Zeile 1, aber Zeile 2 oder 3 ist gefüllt, rückt nichts nach: die Rechnung geht nach „Zu prüfen“.
- **Positionstabelle.** Die Spalte Art.-Nr. gibt es nicht mehr, die Bezeichnung ist breiter. Alles Weitere
  steht klein unter der Bezeichnung – nur, wenn es gefüllt ist, in dieser Reihenfolge:
  1. grau: Art.-Nr. (BT-155), Ihre Art.-Nr. (BT-156), „Zeichnungs-Nr. X, Index Y“ (eine Zeile), GTIN (BT-157)
  2. Beschreibung (BT-154), weitere Merkmale „Name: Wert“ (BT-160/BT-161), Ursprungsland (BT-159)
  3. Bestellposition (BT-132), Kostenstelle (BT-133), Objekt (BT-128), Leistungszeitraum (BT-134/BT-135)
  4. Hinweis (BT-127)
  5. Listenpreis/Nachlass, Rabatt und Zuschlag der Position

  Lange Werte (z. B. sehr lange Artikelnummern) werden umbrochen, nie gekürzt. Die Beschriftungen folgen der
  Sprache der Rechnung (Deutsch/Englisch). Klassifizierung (BT-158), Steuer-Kategorie (BT-151) und
  Kostenkonto (BT-121) stehen nur im XML.
- Der CSV-Assistent schlägt `Kundenbezeichnung 1/2/3` von selbst vor, Zeichnungsnummer und Index nur bei genau
  passendem Spaltennamen.

Beispiel: `beispiele/variante-k_kundenbezeichnung_erp.csv` mit `beispiele/profil-variante-k.yaml`.
Rechnungsnummer prüfen und Dateinamen festlegen: siehe [Handbuch](handbuch.md#dateiname-und-rechnungsnummer-ab-095).

### Rechnungsnummer aus dem Dateinamen (ab 1.0.0-rc7)

Ordnet das Profil **kein Feld** für die Rechnungsnummer (BT-1) zu – weder `felder.kopf.BT-1` noch
`aufbau.rechnung_schluessel` noch BT-1 in einem Block –, gilt der Dateiname ohne Endung als Rechnungsnummer
(Unicode NFC, außen getrimmt, sonst unverändert). Gilt für CSV (eine Zeile je Position, Blöcke, Satzart,
Festbreite) und Excel/ODS. Es gibt keinen neuen Profilschlüssel; der Assistent lässt
`rechnung_schluessel` dann weg.

- Eine Datei = eine Rechnung. Ergibt die Datei mehrere Rechnungen (z. B. mehrere K-Zeilen), ist das ein
  Dateifehler: „… enthält n Rechnungen, aber das Profil hat keine Spalte für die Rechnungsnummer …“.
- Abweichende Kopfwerte innerhalb der Datei → „Zu prüfen“ mit dem Zusatz „stehen mehrere Rechnungen in der Datei?“.
- `export.csv` in jedem Lauf → ab dem 2. Lauf „Zu prüfen“ (Nummer `export` laut Protokoll schon erzeugt bzw.
  Ausgabe existiert). Gleicher Name im selben Lauf → Fehler „kommt im Eingang mehrfach vor“.
- Zugeordnete, aber leere Spalte → weiter „Zu prüfen“ (Pflichtfeld BT-1 fehlt; kein Ersatz durch den Dateinamen).
- Prüfmuster, Lückenwarnung und Dateinamen-Muster gelten unverändert.
- *nicht unterstützt:* PDF- und XML-Eingang (Nummer muss im Druck bzw. in der XML stehen), das eingebaute
  Standardprofil (Spalte `Rechnungsnummer` bleibt Pflicht).

## Steuerfälle und Fremdwährung (ab 0.9.7)

Alles freiwillig; ohne diese Spalten bleibt es bei Regelbesteuerung in EUR.

| Feld im Profil | Spalte (Beispiel) | Wirkung |
|---|---|---|
| `steuer` (Position) | `Steuer` | neben Sätzen auch Kennzeichen; im Mapping je Wert ein Fall: `AE` (Reverse Charge), `K` (igL), `G` (Ausfuhr), `O` (nicht steuerbar), `KU` (§ 19) oder `{BT-151: S, BT-152: 19}` |
| `steuerhinweis` | `Steuerhinweis` | Pflichthinweis auf der Rechnung (BT-120); fehlt er, gilt der Standardtext des Falls |
| `BT-48` | `USt-IdNr Kunde` | USt-IdNr. des Käufers (Pflicht bei igL, empfohlen bei Reverse Charge) |
| `BT-47` | `Register Kunde` | Registernummer des Käufers |
| `BT-55`, `BT-80` | `Land`, `Lieferland` | ISO-Code oder Ländername („Österreich“); Lieferland nur, wenn anders als das Käuferland |
| `BT-5` | `Waehrung` | Rechnungswährung (`EUR`, `USD`, auch `$`); Standard EUR |
| `kurs`, `kursdatum` | `Kurs`, `Kursdatum` | Kurs „1 EUR = x Fremdwährung“ und sein Stand |
| `BT-111` | `USt EUR` | Umsatzsteuer in EUR, wenn die Warenwirtschaft sie selbst liefert |

- Bei Fremdwährung muss **Kurs oder USt in EUR** in den Daten stehen, sonst „Zu prüfen“. Fakturafalter ruft keinen
  Kurs ab.
- Kleinunternehmer stellst du am **Absender** ein (Einstellungen → Absender), nicht in der CSV. Die Steuerspalte
  darf dann fehlen oder `0` enthalten; ein Satz über 0 % hält die Rechnung an.
- Der CSV-Assistent erkennt Kennzeichen wie `RC`, `13b`, `igL`, `EX`, `§19` und schlägt den Fall vor.
- Ab 1.0.0-rc4: Steht in der Steuerspalte nur `0` bzw. `0 %` und der Grund in einer Spalte `Steuerhinweis`,
  wählst du für 0 % den Eintrag „0 % – laut Steuerhinweis der Rechnung“ (im Profil `{fall: hinweis}`). Je
  Rechnung entscheidet dann der Text (z. B. Reverse Charge oder innergemeinschaftliche Lieferung).

Beispiele: `beispiele/variante-s_steuerfaelle.csv` mit `beispiele/profil-variante-s.yaml` (Reverse Charge, igL nach
Österreich, Ausfuhr in die Schweiz, nicht steuerbar in USD, 19 % in USD mit Kurs, gemischt) und
`beispiele/variante-u_kleinunternehmer.csv` (Absender mit Schalter Kleinunternehmer).

## XML-Eingang (XRechnung/ZUGFeRD, CII und UBL)

XML-Dateien liest Fakturafalter mit allen Feldern nach EN 16931: Rechnungen und Gutschriften (UBL `Invoice`
und `CreditNote`), Nachlässe und Zuschläge, Lastschrift, Anzahlung, Anhänge, Lieferung und Referenzen.
Für jedes Element, das nicht übernommen wird (z. B. aus dem Profil EXTENDED), steht im Protokoll eine
Warnung „XML-Element nicht übernommen: …“. Die Rechnung wird trotzdem erzeugt.
Ab 0.9.7 auch AE/K/G/O/E und Fremdwährung mit Steuerwährung EUR (BT-6/BT-111, Kurs aus einer Notiz
„Umrechnungskurs …“). Beispiele: `beispiele/xml-eingang/` (u. a. `XU-2026-0007_ubl_usd.xml`,
`XC-2026-0008_cii_usd.xml`).

## Beispiel

```csv
Rechnungsnr;Datum;Lieferdatum;Kunde;Strasse;PLZ;Ort;Artikel;Menge;Einheit;Einzelpreis;USt-Satz
SK-2026-0412;02.10.2026;01.10.2026;Café Morgenrot;Lindenplatz 2;31134;Hildesheim;Quarkbällchen;2,5;kg;9,60;7
SK-2026-0412;02.10.2026;01.10.2026;Café Morgenrot;Lindenplatz 2;31134;Hildesheim;Brotkorb Leihgebühr;30;Stk;2,50;19
```

Das passende Profil: `beispiele/pdf-erkennung/profil-baeckerei.yaml`. Alle Daten sind erfunden.

## Absender importieren

Die eigenen Firmendaten (Verkäufer) erkennt Fakturafalter meist aus dem Druck-PDF. Alternativ lassen sie
sich aus einer CSV übernehmen (Einstellungen → Absender → „Aus CSV übernehmen“, ebenso im Anlern-Assistenten).
Eine Kopfzeile und **eine** Datenzeile, Trennzeichen `;` (auch `,` oder Tab), UTF-8 oder Windows-1252:

```csv
Name;Strasse;PLZ;Ort;USt-IdNr;Steuernummer;IBAN;BIC;Telefon;E-Mail;Register
Normteile Brückner GmbH;Gewerbering 14;42897;Remscheid;DE290319664;126/5743/0815;DE34000000000071100842;;02191 990420;rechnung@normteile-brueckner.invalid;Amtsgericht Wuppertal HRB 990042
```

Nötig sind Name, Strasse, PLZ, Ort, IBAN und USt-IdNr. **oder** Steuernummer; der Rest ist freiwillig.
Freiwillig ist auch eine Spalte **Adresszusatz** (BT-36, Adresszeile 2; auch „Zusatz“ oder „Adresszeile 2“).
Gängige Schreibweisen der Spaltennamen werden erkannt (z. B. „Firma“, „Straße“, „USt-Id“, „Mail“).
Beispiel: `beispiele/industrie/absender-normteile.csv` (erfunden).

## Status

- *unterstützt:* eine Zeile je Position, Blöcke mit eigener Kopfzeile, Satzart-Spalte, Festbreite, Skonto in zwei Stufen (maschinenlesbar in BT-20), Excel `.xlsx` und LibreOffice `.ods` (ab 1.0.0-rc2), BT-Nummern als Spaltennamen (ab 1.0.0-rc2).
- *ab 1.0.0-rc4:* Belegarten 389 (Gutschriftverfahren), 875, 876 und 877 in der Spalte „Belegart“; weitere Felder (Gruppe „Weitere Felder“). Eine Schlussrechnung mit Anzahlung geht über `Belegart`, `Anzahlung` und `Bezugsrechnung`.
- *ab 1.0.0-rc5:* keine Änderung am CSV-Format; ein fester Belegrabatt ohne Steuersatz bei mehreren Sätzen wird über den Steuerblock aufgelöst, wenn das eindeutig ist (siehe oben).
- *ab 1.0.0-rc7:* Rechnungsnummer aus dem Dateinamen, wenn das Profil keine zuordnet (siehe oben).
- *geplant, nach 1.0:* ein fester Belegtyp je Profil (z. B. 389), Zahlungsempfänger und Steuervertreter als feste Profilwerte, mehrere Bankverbindungen, Datum und Code der Steuerfälligkeit (BT-7, BT-8) und Schema-Attribute von Kennungen, mehrere Werte für ein Feld (z. B. mehrere Bemerkungen), weitere Steuerfälle.
- *nicht unterstützt:* OCR und eingebettete Anlagen aus der CSV (der Link auf eine Unterlage, BT-124, geht), Zahlungskarte (BG-18), eigene Einheit für die Basismenge des Preises (BT-150), mehrere Ursprungsrechnungen, ZUGFeRD-Profile EXTENDED, MINIMUM und BASIC WL, eine gleichnamige eigene Schrift ohne Neustart austauschen.
- *nicht unterstützt:* Bruttopreise umrechnen, Breitformat (Positionen nebeneinander in einer Zeile), mehrere Absender in einem Export, Stücklisten, Zahl und Text in einer Zelle („10 Stk“), getrennte Kopf- und Positionsdateien, eine Weiterentwicklung des XML-Eingangs (weitere XML-Formate).
- *nicht unterstützt:* Layout-Erkennung ohne Vorlage, Textdokumente (Word `.docx`/`.doc`, `.odt`, `.rtf`) und das alte Excel-Format `.xls` (Tipp: als PDF speichern und „Nur PDF“ anlernen, oder als CSV exportieren).
