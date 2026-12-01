# CSV-Exportspezifikation für Fakturafalter

**Spezifikation 1.11** · Stand 30.11.2026 (Europe/Berlin) · Grundlage App **1.0.0-rc6**

Diese Beschreibung richtet sich an Systemadmins und Entwickler einer
**Warenwirtschaft (ERP)**. Sie legt fest, wie ein Rechnungs-CSV aussehen soll,
damit Fakturafalter daraus eine geprüfte ZUGFeRD-Rechnung (EN 16931, PDF/A-3)
erzeugen kann. Sie ist eine Schnittstellenbeschreibung, keine Pflicht zum
Mitliefern einer Vorlagendatei.

Fakturafalter liest dieses Format **heute**, sobald ein CSV-Profil die Spalten
zuordnet (Einstellungen → Eingang & Vorlagen → „Neue CSV einrichten…“, oder ein
handgeschriebenes Profil). Ein **eingebautes Standardprofil**, das die hier
genannten Spaltennamen ohne Assistent erkennt, mit letzter Priorität greift und
unbekannte Spalten im Protokoll erwähnt, ist *verfügbar ab 0.9.9*. Vorlagen speicherst du unter Einstellungen → Eingang & Vorlagen → „CSV-Vorlage speichern…“.

### Statusmarker

Damit sich die Spezifikation beim Release nur an den Markern und der
Versionsgeschichte (§ 10) drehen muss:

| Marker | Bedeutung |
|---|---|
| ohne Marker bzw. **verfügbar ab 0.9.8.4** | Verhalten seit 0.9.8.4, soweit nicht anders markiert. |
| **verfügbar ab 0.9.9** | Eingebautes Standardprofil und strukturiertes Skonto in BT-20 (`#SKONTO#`). |
| **verfügbar ab 1.0.0-rc2** | BT-Nummern als Spaltennamen, Excel (`.xlsx`) und LibreOffice Calc (`.ods`) über ein Profil. |
| **ab 1.0.0-rc4** | Summenregel (Quelle hat Vorrang, fehlende Umsatzsteuer wird berechnet, § 6), weitere Felder über den Assistenten (§ 4.9), Belegarten 389, 875, 876, 877. |
| **ab 1.0.0-rc5** | Keine Änderung am CSV-Format. Ein fester Belegrabatt oder -zuschlag ohne Steuersatz bei mehreren Sätzen wird über einen Steuerblock je Steuersatz aufgelöst, wenn das eindeutig ist (§ 4.7). |
| **ab 1.0.0-rc7** | Keine Änderung am Standardformat: die Spalte `Rechnungsnummer` bleibt hier Pflicht. Neu nur für eigene Profile aus dem Assistenten: ohne Spalte für die Rechnungsnummer gilt der Dateiname (eine Datei = eine Rechnung), siehe [csv-format.md](csv-format.md#rechnungsnummer-aus-dem-dateinamen-ab-100-rc7). |
| **geplant, später** | Beschlossen, aber noch nicht in der aktuellen Lieferung (nach 1.0). |
| **nicht unterstützt** | Wird nicht umgesetzt, siehe § 8 (früher: nicht vorgesehen). |

Absenderdaten (Verkäufer, Steuernummer bzw. USt-IdNr., IBAN) stehen nicht in der
CSV, sondern in den Einstellungen. Die Rechnungsnummer vergibt weiterhin die
Warenwirtschaft.

---

## 1. Zweck und Zielgruppe

Die Warenwirtschaft soll Rechnungen so exportieren, dass Fakturafalter sie im
Hotfolder automatisch verarbeiten kann – ohne die Rechnungsdaten in der App
abzutippen. Adressaten sind Personen, die den Export implementieren oder
konfigurieren. Kleinere Betriebe, typischerweise mit regelmäßigem Belegaufkommen,
nutzen Fakturafalter als Alternative, wenn die Warenwirtschaft selbst kein
ZUGFeRD erzeugt.

---

## 2. Dateiformat

| Eigenschaft | Vorgabe | Verhalten (*verfügbar ab 0.9.8.4*, Abweichungen markiert) |
|---|---|---|
| Kodierung | **UTF-8 mit BOM** | Ohne BOM wird gültiges UTF-8 ebenfalls gelesen. Schlägt UTF-8 fehl, versucht die Automatik Windows-1252. *Ab 1.0.0-rc3:* Ein BOM wird immer abgeschnitten; die Automatik erkennt auch UTF-16 (mit und ohne BOM) und DOS (cp850). *Ab 1.0.0-rc4:* DOS (cp850) nur bei klarem Beleg (z. B. „ß“ nach einem Vokal wie in „Straße“), sonst Windows-1252; war die Erkennung unsicher, sagt es der Assistent. Andere Kodierungen (z. B. CP1252 fest) sind per Profil möglich, gehören aber nicht zu diesem Standard. |
| Trennzeichen | **Semikolon** (`;`) | Ein Profil kann Komma, Tabulator oder `\|` festlegen oder automatisch erkennen. Für diesen Standard fest Semikolon verwenden. |
| Textbegrenzer | `"` | Feld, das Semikolon, Anführungszeichen oder Zeilenumbruch enthält, in Anführungszeichen setzen; ein `"` im Wert als `""`. |
| Zeilenende | `LF` oder `CRLF` | Beides wird gelesen, ab 1.0.0-rc3 auch alte Mac-Zeilenenden (nur `CR`). |
| Kopfzeile | **Pflicht**, erste Zeile = genaue Spaltennamen | Ohne Kopfzeile nur mit abweichendem Profil. Spaltennamen ohne führende/trailing Leerzeichen (die App trimmt sie). *Verfügbar ab 1.0.0-rc2:* Statt des Namens darf eine Spalte die **BT-Nummer** aus EN 16931 tragen (`BT-1`, `BT-13`, auch `bt_13` oder `BT 13`); der Assistent ordnet sie dann direkt zu, vor jeder Namenserkennung. `BT-1` und `BT-10` werden sicher unterschieden; eine Spalte mit zwei BT-Nummern gilt nicht als BT-Spalte. *Ab 1.0.0-rc3:* Spaltennamen ohne Groß- und Kleinschreibung; doppelte Namen werden beim Lesen eindeutig („Zuschlag Prozent“, „Zuschlag Prozent (2)“). Titelzeilen über der Kopfzeile und eine erste Zeile `sep=;` sind erlaubt. |
| Dezimaltrennzeichen | **Komma** (`149,00`, `1234,50`) | |
| Tausenderpunkt | optional `1.234,50` | Wird nur gelesen, wenn das Profil `zahlen.tausender: "."` setzt (der Assistent tut das typischerweise bei DezimalKomma). Ohne diese Einstellung wird `1.234,50` nicht als Zahl erkannt (*verfügbar ab 0.9.9:* das Standardprofil setzt den Tausenderpunkt). Empfehlung an den Export: Beträge **ohne** Tausendergruppierung schreiben, das ist eindeutig. |
| Datum | **`TT.MM.JJJJ`** (`02.11.2026`) | Andere Formate nur mit abweichendem Profil. *Ab 1.0.0-rc3:* Ein Datum mit Uhrzeit wird gelesen, die Uhrzeit fällt weg. |
| Leere Zelle | kein Wert | Nur Leerzeichen gilt als leer. Bei **Menge** und **Einzelpreis** gelten außerdem `0`, `0,00` und `0.0` als leer (keine Position). |
| Dateiname | Extension `.csv`, kein führender Punkt oder `~` | Dateien, deren Name mit `.` oder `~` beginnt oder auf `.tmp`, `.part` bzw. `.crdownload` endet, **werden ignoriert**. Groß/Kleinschreibung der Endung ist egal. Ein festes Namensmuster ist nicht vorgeschrieben; sinnvoll z. B. `RE-2026-1001.csv` oder eine Sammeldatei `rechnungen-2026-11-26.csv`. |
| Excel / LibreOffice | *verfügbar ab 1.0.0-rc2* | `.xlsx` (Excel 2007 und neuer) und `.ods` (LibreOffice Calc) liest Fakturafalter über ein Profil aus dem Assistenten wie eine CSV: Tabellenblatt und Zeile der Spaltenüberschriften wählst du dort. Zahlen- und Datumszellen werden genau übernommen (Beträge als Dezimalzahl, ohne Rundungsfehler der Tabellenkalkulation); bei Formeln zählt der zuletzt gespeicherte Wert. Das alte Excel-Format `.xls` und verschlüsselte Mappen sind *nicht unterstützt* (in `.xlsx` speichern). Für einen neuen Export bleibt **CSV** die Empfehlung. |
| Rechnungen je Datei | **eine oder mehrere** | Im Standardaufbau (eine Zeile je Position) bilden alle Zeilen mit derselben Rechnungsnummer eine Rechnung. Der Blockmodus (eine Datei = eine Rechnung, optionale Marker *verfügbar ab 0.9.9*, Satzart als Anfangsregel und Spalten je Block *verfügbar ab 0.9.10*, freie Blöcke und Satzart-Wert in der Datenzeile *verfügbar ab 0.9.11*, Textzeilen wie hier) ist ein **anderer, optionaler Eingang**, nicht Bestandteil dieses Export-Standards. Wer neu exportiert, liefert weiter eine Zeile je Position. Einzelheiten: [csv-format.md](csv-format.md#blöcke-mit-eigener-kopfzeile-ab-098-überarbeitet-ab-099). |

### Hotfolder (Eingangsordner)

Fakturafalter überwacht den Ordner `Eingang`. Eine Datei wird erst verarbeitet,
wenn **Größe und Änderungszeit** für `stabil_sekunden` (Standard **2 Sekunden**)
unverändert bleiben, die Datei größer als 0 Byte ist und sich zum Lesen öffnen
lässt (unter Windows schlägt das fehl, solange der Exporter die Datei noch offen
hält). *Ab 1.0.0-rc3:* Bleibt eine Datei leer oder unlesbar, hält sie die übrigen
höchstens eine Minute auf (mindestens 60 Sekunden, sonst das Zehnfache von
`stabil_sekunden`). Danach geht eine leere Datei mit Grund nach `Fehler`, eine
unlesbare bekommt einen Fehlerbericht.

**Empfehlung:** zuerst vollständig nach `….csv.tmp` schreiben und anschließend
in `….csv` umbenennen. Dateien mit der Endung `.tmp` werden während des
Schreibens ignoriert; nach dem Umbenennen wartet die App die Stabilitätszeit ab.
Nicht die fertige Datei stückweise direkt als `.csv` wachsen lassen, ohne sie
am Ende zu schließen.

Ist zusätzlich „PDF der Rechnung verwenden“ aktiv, wartet die App auf eine
PDF mit **gleichem Dateinamen ohne Endung** (z. B. `RE-2026-1001.csv` und
`RE-2026-1001.pdf`), höchstens `gegenstueck_minuten` (Standard 10). Nach der
Verarbeitung wandert die Quelle nach `Erledigt`, die ZUGFeRD-PDF nach `Ausgang`.

---

## 3. Satzaufbau

- Genau **eine Datenzeile je Rechnungsposition**.
- **Kopffelder** (Rechnungsnummer, Datum, Käufer, …) stehen in **jeder** Zeile
  derselben Rechnung, auch in Kommentarzeilen, und müssen **identisch** sein.
- Gruppierung: Spalte `Rechnungsnummer`. Fehlt sie in einer Zeile, landet die
  Zeile in einer namenlosen Gruppe und die Rechnung ist unvollständig.
- **Widerspruch in Kopffeldern:** Ein mit dem Assistenten erzeugtes Profil
  prüft heute nur **Rechnungsdatum** und **Kennung des Käufers** (Spalte `Kundennummer`). Weichen sie innerhalb
  der Rechnung ab, geht die Datei nach „Zu prüfen“. Andere Kopffelder werden
  aus der **ersten** Zeile der Rechnung genommen, spätere Abweichungen bleiben
  ohne Hinweis. *verfügbar ab 0.9.9:* das Standardprofil prüft alle wiederholten
  Kopffelder der Pflicht- und Beleggruppe.
- **Kommentarzeile:** Menge und Einzelpreis leer (oder 0), aber Text in
  `Bezeichnung`. Text *vor* der ersten Position wird Rechnungs-Hinweis
  (BT-22) und steht auf der Sichtseite über der ersten Position; Text *unter*
  einer Position wird Artikelbeschreibung (BT-154).
  Das ist der Standard; ein Profil kann das umstellen.
- **Gewollte Leerzeile** auf der Sichtseite: in `Bezeichnung` den Platzhalter
  `#LEER` (anpassbar im Profil). Vollständig leere Zeilen werden übersprungen
  und erscheinen nicht auf der PDF.
- **Preis ohne Menge:** Standard „Zu prüfen“. Ein Profil kann Menge 1 setzen
  oder die Zeile als Kommentar behandeln.
- **Spaltenreihenfolge:** empfohlen wie in Abschnitt 4 (Pflichtspalten vorn).
  Die App ordnet über den Namen, nicht über die Position. Unbenutzte optionale
  Spalten darf der Export weglassen.
- *verfügbar ab 0.9.9:* unbekannte Spaltennamen werden weiterhin nicht gelesen, künftig
  aber mit einem **Hinweis im Protokoll** (kein Prüffall) vermerkt. Heute
  werden sie still ignoriert.

---

## 4. Feldreferenz

Pflicht: **ja** = immer nötig für eine gültige Rechnung. **bed.** = nur in
bestimmten Fällen. **opt.** = darf fehlen oder leer sein.

Typen: *Text* (keine Längenprüfung in der App; die nachgelagerte Prüfung mit
Mustang/KoSIT kann zu lange oder unzulässige Werte ablehnen), *Datum*
(`TT.MM.JJJJ`), *Zahl* (DezimalKomma), *Tage* (ganze Zahl, optional mit
„Tage“/„Tagen“), *Prozent* (Zahl, optional mit `%`).

### 4.1 Pflichtspalten (stehen vorn)

| Spaltenname | BT | Pflicht | Typ | Beispiel | Wenn die Spalte fehlt |
|---|---|---|---|---|---|
| Rechnungsnummer | BT-1 | ja | Text, eindeutig, von der Warenwirtschaft vergeben | `RE-2026-1001` | Zu prüfen |
| Rechnungsdatum | BT-2 | ja | Datum, nicht in der Zukunft | `02.11.2026` | Zu prüfen |
| Leistungsdatum | BT-72 | bed. | Datum | `31.10.2026` | Alternativ `Leistung von`/`Leistung bis` (BT-73/74) oder Leistungsmonat (`10/2026`). Mindestens eines ist Pflicht (§ 14 UStG). |
| Kundenname | BT-44 | ja | Text, Name oder Firma des Käufers | `Beispiel Handel GmbH` | Zu prüfen. Pflicht aus der Quelle; es gibt keinen Kundenstamm mehr. |
| Bezeichnung | BT-153 | ja | Text | `Bürostuhl Modell Münster` | Zu prüfen. In Kommentarzeilen steht hier der Text. |
| Menge | BT-129 | ja | Zahl, in der XML bis 4 Nachkommastellen | `2` / `1,5` | Zusammen mit leerem Preis: Kommentar- oder Leerzeile. Nur Preis ohne Menge: siehe § 3. |
| Einheit | BT-130 | ja | Klartext aus der Einheitenliste (§ 5) | `Stück` | Zu prüfen. Profiloption „Wenn die Einheit fehlt, Stück eintragen“ (ab 0.9.8.3, Name ab 1.0) setzt H87 und schreibt einen Hinweis ins Protokoll, kein Prüffall. |
| Einzelpreis | BT-146 | ja | Zahl, Netto je Preiseinheit, nicht negativ | `149,00` | Zu prüfen (bzw. Kommentar, siehe Menge). |
| Steuersatz | BT-151/152 | ja | Satz oder Steuerfall, siehe § 5 | `19 %` | Zu prüfen (kein stilles 19 %). |

### 4.2 Beleg

| Spaltenname | BT | Pflicht | Typ / Werte | Beispiel | Wenn fehlt |
|---|---|---|---|---|---|
| Belegart | BT-3 | opt. | siehe § 5 | `Rechnung` | 380 (Rechnung) |
| Währung | BT-5 | opt. | ISO 4217 | `EUR` | EUR |
| Leistung von | BT-73 | bed. | Datum | `01.10.2026` | nur ohne Leistungsdatum nötig |
| Leistung bis | BT-74 | bed. | Datum | `31.10.2026` | wie vor |
| Bestellnummer | BT-13 | opt. | Text | `AB-44019` | leer |
| Leitweg-ID | BT-10 | bed. | Leitweg-ID (Prüfziffer Mod 97-10, wird geprüft, wenn der Wert wie eine Leitweg-ID aussieht) | | sonst optional aus der XRechnung-Liste in den Einstellungen, wenn Name oder Nummer trifft; bei XRechnung Fallback: Kundennummer |
| Summe netto | BT-109 | opt. | Zahl, übernommen und exakt geprüft (ab 1.0.0-rc3) | `363,00` | aus den Positionen |
| Summe USt | BT-110 | opt. | Zahl, übernommen und exakt geprüft (ab 1.0.0-rc3) | `68,97` | *Ab 1.0.0-rc4:* aus `USt-Betrag` je Zeile, Steuerblock, `Summe brutto` oder `Zahlbetrag`; liefert die Datei keinen davon, berechnet die App die USt je Steuersatz (Warnung im Protokoll), aber nur bei vollständig gelesener Datei, sonst Zu prüfen. (rc3: Pflicht, sonst Zu prüfen.) |
| Summe brutto | BT-112 | opt. | Zahl, exakt geprüft | `431,97` | keine Gegenprüfung |
| Zahlbetrag | BT-115 | opt. | Zahl, exakt geprüft (*ab 1.0.0-rc3*); *ab 1.0.0-rc4:* Brutto − Anzahlung + Rundungsbetrag | `431,97` | keine Gegenprüfung |

### 4.3 Käufer

Der **Name des Käufers** (BT-44, Spalte `Kundenname`) ist Pflicht und kommt aus der Quelle. Die
**Kennung des Käufers** (BT-46, Spalte `Kundennummer`, intern `kundennummer`) ist optional. Es gibt keinen
Kundenstamm mehr: Name, Anschrift und die übrigen Käuferangaben stehen in der
CSV (oder in XML / im Rechnungsdruck). Fehlt der Name: Zu prüfen.

| Spaltenname | BT | Pflicht | Typ | Beispiel | Wenn fehlt |
|---|---|---|---|---|---|
| Kundennummer | — | opt. | Text, Käuferkennung (BT-46) | `K-1001` | leer. Reicht allein nicht; der Name des Käufers bleibt Pflicht. |
| Kundenbezeichnung 2 | — | opt. | Text, zweite Namenszeile; in der XML mit Leerzeichen an BT-44 gehängt | | leer |
| Kundenbezeichnung 3 | — | opt. | wie Zeile 2 | | leer |
| Straße | BT-50 | bed. | Text | `Beispielweg 5` | leer; die nachgelagerte Prüfung kann die Rechnung ablehnen |
| Hausnummer | — | opt. | Text (*ab 1.0.0-rc3*), wird an die Straße gehängt, nie doppelt; steht in der Straße schon eine andere Nummer: Zu prüfen. Für die Lieferanschrift: `Liefer-Hausnummer`. | `5` | Nummer steht in der Straße |
| Adresszusatz | BT-51 | opt. | Text, Adresszeile 2 | `Gebäude C` | leer |
| PLZ | BT-53 | bed. | Text; in DE 5 Ziffern | `12345` | leer |
| Ort | BT-52 | bed. | Text | `Musterstadt` | leer |
| Land | BT-55 | bed. | ISO 3166-1 alpha-2, häufige Namen werden übersetzt (`Österreich` → `AT`) | `DE` | sonst DE |
| Kunde-USt-IdNr. | BT-48 | bed. | USt-IdNr., Format wird geprüft | `DE000000003` | leer. Pflicht u. a. bei igL und Reverse Charge. |
| E-Rechnungsadresse | BT-49 | opt. | E-Mail (Schema in der XML immer `EM`) | `rechnung@beispiel-handel.example` | leer |
| Handelsregister | BT-47 | opt. | Text | `HRB 12345` | leer |

### 4.4 Lieferung (nur bei abweichender Lieferanschrift)

| Spaltenname | BT | Pflicht | Wenn fehlt |
|---|---|---|---|
| Liefername | BT-70 | opt. | keine eigene Lieferanschrift; bei innergemeinschaftlicher Lieferung übernimmt die App die Käuferanschrift |
| Lieferstraße | BT-75 | opt. | wie vor |
| Liefer-PLZ | BT-78 | bed., wenn Lieferanschrift | wenn eine Lieferanschrift da ist: Ort, PLZ und Land nötig |
| Lieferort | BT-77 | bed., wenn Lieferanschrift | |
| Lieferland | BT-80 | bed., wenn Lieferanschrift oder igL/Ausfuhr | ISO-Code bzw. Name wie beim Käufer |

### 4.5 Weitere Positionsangaben

| Spaltenname | BT | Pflicht | Typ / Hinweis | Wenn fehlt |
|---|---|---|---|---|
| Positionsnummer | BT-126 | opt. | Text, in der XML eindeutig | 1, 2, 3 … |
| Artikelnummer | BT-155 | opt. | Nummer des Verkäufers | leer |
| Preiseinheit | BT-149 | opt. | Zahl > 0, „Preis gilt je …“ | 1 |
| Positionsbetrag | BT-131 | opt. | Zahl; ab 1.0.0-rc3 übernommen und exakt nachgerechnet | Menge × Einzelpreis ÷ Preiseinheit ± Zu-/Abschläge |
| USt-Betrag | — | opt. | Zahl (*ab 1.0.0-rc3*): Umsatzsteuer dieser Zeile; je Steuersatz addiert, je Zeile exakt geprüft | aus Summe USt bzw. Brutto |
| Positionstext | BT-127 | opt. | Notiz zur Zeile | leer |
| Artikelbeschreibung | BT-154 | opt. | Langtext; Kommentarzeilen darunter werden hier ergänzt | leer bzw. Kommentar |
| Kundenartikelnummer | BT-156 | opt. | | leer |
| GTIN | BT-157 | opt. | Schema standardmäßig 0160; Prüfziffer nur Warnung | leer |
| Zeichnungsnummer | BT-160/161 | opt. | wird als Merkmal „Zeichnungsnummer“ geschrieben | leer |
| Index | BT-160/161 | opt. | Merkmal „Index“ | leer |
| Bestellposition | BT-132 | opt. | | leer |
| Ursprungsland | BT-159 | opt. | ISO-Ländercode | leer |
| Warengruppe | BT-158 | opt. | Code, Schema-Standard ZZZ | leer |
| Objektkennung Position | BT-128 | opt. | | leer |
| Buchungsreferenz Position | BT-133 | opt. | z. B. Kostenstelle der Zeile | leer |
| Leistung von Position | BT-134 | opt. | Datum, wenn abweichend vom Beleg | leer |
| Leistung bis Position | BT-135 | opt. | Datum | leer |
| Merkmal | BT-160 | opt. | Name, zusammen mit Merkmalwert | leer |
| Merkmalwert | BT-161 | opt. | | leer |
| Rabatt Prozent | BT-138 | opt. | Prozent; ohne Betrag wird aus dem Positionsnetto gerechnet | kein Positionsrabatt |
| Rabatt Betrag | BT-136 | opt. | Zahl | |
| Rabattgrund | BT-139 | opt. | Text, Code in der XML typisch 95 | „Rabatt“ |
| Zuschlag Prozent | BT-143 | opt. | | kein Positionszuschlag |
| Zuschlag Betrag | BT-141 | opt. | | |
| Zuschlaggrund Position | BT-144 | opt. | | „Zuschlag“ |
| Bruttopreis | BT-148 | opt. | Listenpreis vor Nachlass | nur Nettoeinzelpreis |
| Preisnachlass | BT-147 | opt. | Nachlass je Einheit (BT-146 = BT-148 − BT-147) | |

### 4.6 Zahlung und Skonto

Das Fälligkeitsdatum (BT-9) ist das **Netto-Ziel** (Rechnungsdatum + Nettotage).
Es wird nicht durch ein Skontodatum ersetzt. Bei Gutschrift (381) schreibt die
App keinen Fälligkeitstermin, sondern den Satz „Der Betrag wird Ihnen
gutgeschrieben.“

EN 16931 hat kein eigenes Skontofeld. XRechnung 3.0 übermittelt Skonto
maschinenlesbar in den Zahlungsbedingungen (BT-20) über die Konvention
`#SKONTO#` (Regel BR-DE-18, bei XRechnung fatal).

Bis 0.9.8.4 flossen die Spalten `Skonto` und `Zahlungsziel mit Skonto` nur in
einen **deutschen Klartext** in BT-20 (zusammen mit dem Netto-Satz aus
`Zahlungsziel`); es entstand keine `#SKONTO#`-Zeile.

*verfügbar ab 0.9.9:* Sobald Satz *und* Tage einer Stufe gesetzt sind, schreibt
die App in BT-20 zuerst die Konventionszeilen, danach denselben Klartext wie
bisher. Der Sichtteil der PDF zeigt nur den Klartext, nicht die Hash-Zeilen.
Die Ausgabe wird mit Mustang (ZUGFeRD) und KoSIT (XRechnung, BR-DE-18) geprüft.
Die strukturierten Zeilen stehen auch im ZUGFeRD-XML, nicht nur in einer
optionalen XRechnung.

Syntax je Stufe (Großbuchstaben, kein Leerzeichen in der Zeile, die Zeile
beginnt und endet mit `#`, nach *jeder* Zeile ein XML-Zeilenumbruch, auch nach
der letzten):

```
#SKONTO#TAGE=10#PROZENT=2.00#
```

In der CSV bleibt das Dezimal**komma** (`2` oder `2,00`); in der Konventionszeile
steht der Dezimal**punkt** mit genau zwei Nachkommastellen (`2.00`). `TAGE` ist
eine ganze Zahl. `BASISBETRAG` nur, wenn die Spalte `Skonto-Basisbetrag`
gefüllt ist (wenn die Bemessung nicht der volle Zahlbetrag BT-115 ist), Format
in der XML wie Amount (`1500.00`).

Fiktives Beispiel, eine Stufe plus Klartext:

```
#SKONTO#TAGE=10#PROZENT=2.00#
2 % Skonto innerhalb von 10 Tagen (bis 10.12.2026), zahlbar innerhalb von 14 Tagen ohne Abzug (bis 14.12.2026).
```

Fehlt Satz oder Tage einer Stufe, entsteht für diese Stufe keine
Konventionszeile. Bei Gutschrift (381) entfällt strukturiertes Skonto
typischerweise (weiterhin der festgelegte Gutschrift-Satz). Der Klartext in
BT-20 darf **kein `#`** enthalten; die App setzt keines.

**Verzug und Mahnung** (*verfügbar ab 0.9.9*, nur Dokumentation und
Klartext, kein eigenes Feld): Es gibt **keine** zulässige Konvention `#VERZUG#`
(in XRechnung 3.0.2 würde sie BR-DE-18 fatal verletzen). Einen Verzugs- oder
Mahnhinweis als normalen Satz ohne `#` in `Bemerkung` (BT-22) schreiben.

| Spaltenname | BT | Pflicht | Typ / Werte | Wenn fehlt | Status |
|---|---|---|---|---|---|
| Zahlungsziel | BT-9 / BT-20 | opt. | Tage netto | sonst typisch 14 Tage aus der Konfiguration | verfügbar ab 0.9.8.4 |
| Skonto | BT-20 | opt. | Prozent (erste Stufe) | kein Skonto | verfügbar ab 0.9.8.4 (Klartext), ab 0.9.9 zusätzlich `#SKONTO#`-Zeile |
| Zahlungsziel mit Skonto | BT-20 | opt. | Tage (erste Stufe) | | wie `Skonto` |
| Skonto-Basisbetrag | BT-20 | opt. | Zahl, nur wenn nicht der volle BT-115 gilt | Segment `BASISBETRAG` entfällt | *verfügbar ab 0.9.9* |
| Skonto 2 | BT-20 | opt. | Prozent der zweiten Stufe | keine zweite Konventionszeile | *verfügbar ab 0.9.9* |
| Zahlungsziel mit Skonto 2 | BT-20 | opt. | Tage der zweiten Stufe | | *verfügbar ab 0.9.9* |
| Skonto-Basisbetrag 2 | BT-20 | opt. | wie `Skonto-Basisbetrag`, für Stufe 2 | Segment entfällt | *verfügbar ab 0.9.9* |
| Zahlungsart | BT-81 | opt. | siehe § 5 | 58 (SEPA-Überweisung); eine Mandatsreferenz ohne Zahlungsart setzt 59 | verfügbar ab 0.9.8.4 |
| Verwendungszweck | BT-83 | opt. | Text | Rechnungsnummer | verfügbar ab 0.9.8.4 |
| Mandatsreferenz | BT-89 | bed. bei Lastschrift | Text | leer; bei Lastschrift Zu prüfen | verfügbar ab 0.9.8.4 |
| Gläubiger-ID | BT-90 | bed. bei Lastschrift | Text | Absender | verfügbar ab 0.9.8.4 |
| Kunden-IBAN | BT-91 | bed. bei Lastschrift | IBAN, Prüfsumme wird geprüft | leer; bei Lastschrift Zu prüfen | verfügbar ab 0.9.8.4 |
| Zahlungsempfänger | BT-59 | opt. | nur wenn abweichend vom Verkäufer | Verkäufer (IBAN bleibt die des Absenders) | verfügbar ab 0.9.8.4 |

### 4.7 Zu- und Abschläge auf die Rechnung

| Spaltenname | BT | Pflicht | Wenn fehlt |
|---|---|---|---|
| Belegrabatt Prozent | BT-94 | opt. | kein Belegrabatt (Code in der XML typisch 95) |
| Belegrabatt Betrag | BT-92 | opt. | |
| Belegrabattgrund | BT-97 | opt. | „Rabatt“ |
| Fracht | BT-99 | opt. | kein Zuschlag; Code typisch FC bei Fracht, sonst ABL |
| Zuschlag Prozent | BT-101 | opt. | im Assistenten-Katalog nicht enthalten, im Profil zuordenbar. In der Vollvorlage steht „Zuschlag Prozent“ zweimal; ab 1.0.0-rc3 liest die zweite Spalte (nach Fracht) als „Zuschlag Prozent (2)“ BT-101, die erste bleibt der Positionszuschlag BT-143. |
| Zuschlaggrund | BT-104 | opt. | „Zuschlag“ |
| Anzahlung | BT-113 | opt. | 0 (wird in der XML geschrieben) |

Statt eigener Spalten kann eine Positionszeile mit `Zeilenart` `Rabatt` oder
`Zuschlag` als Nachlass bzw. Zuschlag auf Belegebene gelesen werden.

*Ab 1.0.0-rc5:* Hat die Rechnung mehrere Steuersätze und trägt ein fester
Belegrabatt oder -zuschlag keinen Steuersatz, verteilt Fakturafalter den Betrag
nicht anteilig. Liefert die Datei einen Steuerblock je Steuersatz mit Netto
(Block-Eingang) und weicht genau ein Satz um genau diesen Betrag von der Summe
seiner Positionen ab, gilt dieser Satz (Info im Protokoll). Sonst geht die
Rechnung nach Zu prüfen. Ein Belegrabatt in Prozent gilt wie bisher für jeden
Steuersatz.

### 4.8 Referenzen und Sonstiges

| Spaltenname | BT | Pflicht | Wenn fehlt |
|---|---|---|---|
| Auftragsnummer | BT-14 | opt. | leer |
| Projektnummer | BT-11 | opt. | leer |
| Vertragsnummer | BT-12 | opt. | leer |
| Lieferscheinnummer | BT-16 | opt. | leer |
| Wareneingang | BT-15 | opt. | leer |
| Vergabenummer | BT-17 | opt. | leer |
| Objektkennung | BT-18 | opt. | leer |
| Kostenstelle | BT-19 | opt. | leer |
| Bemerkung | BT-22 | opt. | zusätzlich möglich: Profil-Hinweise, Kommentar vor der ersten Position, bei Fremdwährung der Kurstext; ab 1.0.0-rc7 auch auf der Sichtseite über der Positionstabelle |
| Steuerhinweis | — | opt. | hilft, den Steuerfall zu erkennen, wenn der Satz allein nicht reicht |
| Kurs | — | bed. bei Fremdwährung | „1 EUR = x Rechnungswährung“; ohne Kurs und ohne `USt EUR` bei USt ≠ 0: Zu prüfen |
| Kursdatum | — | opt. | steht im Hinweistext, kein eigenes BT |
| USt EUR | BT-111 | bed. bei Fremdwährung | sonst aus USt ÷ Kurs gerechnet |
| Link auf Unterlage | BT-124 | opt. | URI, keine eingebettete Datei (eingebettete Anlagen über BT-125 sind *nicht unterstützt*, siehe § 8) |
| Zeilenart | — | opt. | `Position`, `Rabatt`, `Zuschlag` (und Synonyme wie Nachlass, Fracht) | Position |
| Bezugsrechnung | BT-25 | bed. bei Gutschrift/Korrektur (381/384) | Zu prüfen, wenn sie fehlt |
| Bezugsdatum | BT-26 | opt. | leer. CII gibt nur **eine** Bezugsrechnung aus. |

### 4.9 Weitere Felder (ab 1.0.0-rc4)

Zusätzlich zu den Spalten oben kennt der CSV- und Block-Assistent 28 weitere
Felder der EN 16931, alle freiwillig, in der eingeklappten Gruppe **Weitere
Felder**. Das eingebaute Standardprofil liest sie nicht; sie brauchen ein
Profil aus dem Assistenten. Eine Spaltenüberschrift mit der BT-Nummer (z. B.
`BT-9`, `BT-49-1`) ordnet der Assistent direkt zu.

| BT | Feld |
|---|---|
| BT-9 | Fälligkeitsdatum (Datum; hat Vorrang vor dem Zahlungsziel in Tagen; erkannt auch „Fälligkeit“, „zahlbar bis“) |
| BT-20 | Zahlungsbedingungen (Text, ersetzt den Standardtext des Profils) |
| BT-114 | Rundungsbetrag (Zahl, geht in den Zahlbetrag ein) |
| BT-21 | Betreff-Code der Bemerkung |
| BT-18-1 | Schema der Objektkennung |
| BT-45, BT-163, BT-54 | Käufer: Handelsname, Adresszeile 3, Region |
| BT-56, BT-57, BT-58 | Käufer: Ansprechpartner, Telefon, E-Mail |
| BT-49-1 | Schema der elektronischen Adresse des Käufers |
| BT-60, BT-61 | Zahlungsempfänger: Kennung, Registernummer |
| BT-71, BT-76, BT-165, BT-79 | Lieferung: Kennung des Lieferorts, Adresszusatz, Adresszeile 3, Region |
| BT-82 | Zahlungsart als Text |
| BT-98, BT-105 | Grund-Code für Rabatt bzw. Zuschlag der Rechnung |
| BT-122, BT-123 | Kennung und Beschreibung einer Unterlage (zum Link BT-124) |
| BT-140, BT-145 | Grund-Code für Rabatt bzw. Zuschlag der Position |
| BT-157-1 | Schema der GTIN (ohne Angabe 0160, nur wenn die Kennung wie eine GTIN aussieht) |
| BT-158-1, BT-158-2 | Schema und Version der Artikelklassifizierung |

Klingt eine Spalte nach einem dieser Felder, ist aber keinem zugeordnet, nennt
der Assistent sie (Hinweis, kein Fehler).

---

## 5. Codelisten

### 5.1 Einheiten (BT-130)

In der CSV den **Klartext** schreiben, nicht den Rec-20-Code. Das Profil
übersetzt. Die folgende Liste entspricht der in der App hinterlegten Erkennung
(Auszug der üblichen Werte). **Stück wird als H87** geliefert, nicht als C62
(C62 erscheint auf der Sichtseite ebenfalls als „Stück“, ist aber nicht der
Standard). Unbekannte Einheiten: Zu prüfen, kein stilles C62. Wenn das Profil
`unbekannt: allgemein` setzt (Assistent), gelten dieselben Klartexte wie in der
PDF-Erkennung.

| Klartext in der CSV | Rec 20 |
|---|---|
| Stück, Stk, Stk., Stck, St. | H87 |
| Stunde, Stunden, Std, Std., h | HUR |
| m, Meter, lfm | MTR |
| m², m2, qm | MTK |
| m³, m3, cbm | MTQ |
| kg | KGM |
| g | GRM |
| t | TNE |
| l, Ltr | LTR |
| pauschal, pausch, Pauschale, psch | LS |
| Tag, Tage | DAY |
| Woche, Wochen | WEE |
| Monat | MON |
| Paar | PR |
| Set, Satz | SET |
| Rolle | XRO |
| Karton | XCT |
| Paket, Pkt, Pak | XPK |

### 5.2 Steuersatz und Steuerkategorie

Empfohlene Werte in der Spalte `Steuersatz` und die Zuordnung, die ein
Standard- bzw. Assistenten-Profil vornehmen soll. Befreiungsgrund (BT-120) und
Code (BT-121) setzt die App aus dem Steuerfall, sofern nicht anders angegeben.
Kategorien AE, K, G, O, E und Kleinunternehmer brauchen einen Befreiungsgrund
(sonst Zu prüfen).

| Wert in der CSV | Kategorie (BT-151/118) | Satz | BT-120 (Standardtext) | BT-121 |
|---|---|---|---|---|
| `19 %`, `19` | S | 19 | — | — |
| `7 %`, `7` | S | 7 | — | — |
| `0 %` / `steuerfrei` | E | 0 | Steuerfrei | — |
| `Reverse Charge`, `RC` | AE | 0 | Steuerschuldnerschaft des Leistungsempfängers | VATEX-EU-AE |
| `igL` | K | 0 | Steuerfreie innergemeinschaftliche Lieferung | VATEX-EU-IC |
| `Ausfuhr` | G | 0 | Steuerfreie Ausfuhrlieferung | VATEX-EU-G |
| `nicht steuerbar` | O | 0 (Satz entfällt in der XML) | Nicht im Inland steuerbare Leistung | VATEX-EU-O |
| `Kleinunternehmer` | E | 0 | Gemäß § 19 UStG wird keine Umsatzsteuer berechnet. | — |

Heute wirkt das nur, wenn das Profil den Wert zuordnet. Numerische Sätze
(`19`, `7,00 %`) erkennt der Assistent oft automatisch (`unbekannt: satz`).
Kurzformen wie `igL` oder `RC` müssen im Mapping stehen oder als
`steuerhinweis` mitgeliefert werden. Der Schalter „Kleinunternehmer“ am
Absender setzt alle Positionen auf E/0 % mit dem §-19-Text, unabhängig von der
Spalte.

Mischsätze in einer Rechnung sind zulässig (verschiedene Kategorien bzw. 19 und
7). Bei Reverse Charge braucht der Käufer in der Regel eine USt-IdNr. (im Inland
ersatzweise BT-47); bei igL USt-IdNr. von Verkäufer und Käufer sowie ein anderes
EU-Lieferland; bei Ausfuhr ein Drittland als Lieferland.

### 5.3 Belegart (BT-3, UNTDID 1001)

| Wert in der CSV | Code |
|---|---|
| Rechnung, RE, RG, Invoice, 380 | 380 |
| Gutschrift, GS, Credit Note, 381 | 381 |
| Korrektur, Rechnungskorrektur, KO, 384 | 384 |
| Anzahlung, Anzahlungsrechnung, AR, 386 | 386 |
| Teilrechnung, TR, 326 | 326 |
| Schlussrechnung | 380 |
| Gutschriftverfahren, Selbstfakturierung, Self-Billing, 389 (*ab 1.0.0-rc4*) | 389 |
| 875, 876, 877 (*ab 1.0.0-rc4*, nur als Code) | 875, 876, 877 |

Unbekannte Werte: Zu prüfen. Ohne Spalte: 380.

*verfügbar ab 0.9.8.4:* `Schlussrechnung` wird als 380 ausgegeben. Code 386
(Anzahlung) ist in EN 16931 zulässig; in einer XRechnung erzeugt er die
KoSIT-Warnung BR-DE-17.

*ab 1.0.0-rc4:* die Codes 389 (Gutschriftverfahren), 875 (Abschlag), 876
(Teilschluss) und 877 (Schluss). „Gutschrift“ bleibt 381. Für eine XRechnung mit
386 nennt das Protokoll die KoSIT-Warnung BR-DE-17.

Eine Schlussrechnung mit Anzahlung geht über die Spalten `Belegart`, `Anzahlung`
(BT-113) und `Bezugsrechnung` (BT-25). Mehrere Ursprungsrechnungen sind *nicht
unterstützt*.

### 5.4 Zahlungsart (BT-81, UNTDID 4461)

| Wert in der CSV | Code |
|---|---|
| Überweisung, SEPA-Überweisung, UE, 58 | 58 |
| 30 | 30 (ebenfalls Überweisung, IBAN Pflicht wie bei 58) |
| Lastschrift, SEPA-Lastschrift, Einzug, LS, 59 | 59 |
| 49 | 49 (Lastschrift) |
| Bar, Barzahlung, 10 | 10 |
| Karte, Kartenzahlung, EC, 48 | 48 |
| Kreditkarte, 54 | 54 |
| PayPal, 68 | 68 |
| Verrechnung, 97 | 97 |

Ohne Spalte: 58. Bei 30 und 58 ist die IBAN des Absenders Pflicht.

### 5.5 Land und Währung

- **Land:** ISO 3166-1 alpha-2 (`DE`, `AT`, `CH`, …). Häufige deutsche und
  englische Namen werden erkannt. Der Verkäufer muss in **Deutschland** sitzen;
  ein anderes Verkäuferland ist *nicht vorgesehen*.
- **Währung:** ISO 4217 (`EUR`, `USD`, …). Standard EUR. Bei einer anderen
  Währung muss die Umsatzsteuer zusätzlich in EUR stehen (Kurs und/oder Spalte
  `USt EUR`). Fakturafalter ruft keinen Kurs ab.

---

## 6. Berechnung

*Ab 1.0.0-rc4:* **Die Quelle hat Vorrang.** Positionsbeträge, Umsatzsteuer und
Summen aus der Quelle gelten und werden nie ersetzt, auch eine gelieferte 0,00.
Die App rechnet nur, was fehlt, kennzeichnet es und prüft alles **exakt, ohne
Toleranz**. Was nicht auf den Cent stimmt, geht nach Zu prüfen. (rc3: Die App
ergänzte keine Steuer. Bis rc2 rechnete sie alle Summen selbst und ließ einen
Cent Abweichung zu.)

- **Positionsbetrag (BT-131):** steht er in der Quelle, wird er übernommen und
  gegen runden(Menge × Einzelpreis ÷ Preiseinheit) ± Positions-Zu-/Abschläge
  geprüft. Fehlt er, entsteht er aus dieser Formel. Preiseinheit leer oder ≤ 0
  zählt als 1. Rundung kaufmännisch auf **0,01** (`ROUND_HALF_UP`).
- **Steuerbetrag:** Liefert die Datei `Summe USt`, `USt-Betrag` (je Zeile), einen
  Steuerblock, `Summe brutto` oder `Zahlbetrag` (USt = Brutto − Netto), gilt
  dieser Wert und muss exakt passen. *Ab 1.0.0-rc4:* Fehlt alles, berechnet die
  App die USt je Steuersatz nach Weg A und schreibt die Warnung „Umsatzsteuer von
  Fakturafalter berechnet (keine Steuer in der Quelle)“ mit den Beträgen je Satz
  ins Protokoll. Das gilt nur, wenn die Datei vollständig gelesen wurde (keine
  übersprungene Zeile mit Zahlen, keine unsichere Zuordnung); sonst Zu prüfen.
  Liefert nur ein Teil der Zeilen einen `USt-Betrag`, werden diese Zeilen exakt
  geprüft; mit Steuerblock entscheidet der Block. (rc3: Fehlte alles, Zu
  prüfen.)
- **Rechenweg je Steuersatz:** (A) runden(Summe der Zeilen × Satz) nach EN 16931,
  (B) Summe der gerundeten Zeilensteuern, (C) gelieferte `USt-Betrag`-Werte. Es
  gilt der Weg, der den gelieferten Betrag exakt trifft; das Protokoll nennt ihn.
  Bei mehreren Sätzen und nur einer Steuersumme gilt die Aufteilung dieses Wegs.
  Treffen A und B die Summe mit verschiedener Aufteilung oder trifft keiner: Zu
  prüfen.
- Rechnungsnetto (BT-109) = Summe der Positionen − Belegrabatte + Belegzuschläge;
  Brutto (BT-112) = Netto + USt (BT-110); Zahlbetrag (BT-115) = Brutto −
  Anzahlung (BT-113) + Rundungsbetrag (BT-114, ab 1.0.0-rc4). Jeder gelieferte
  Wert wird exakt verglichen. Anzahlung und Rundungsbetrag kommen nur aus der
  Quelle, nie aus einer Differenz; eine negative Anzahlung geht nach Zu prüfen
  (ab 1.0.0-rc4, rc3 drehte das Vorzeichen still um).
- *Ab 1.0.0-rc4:* **Kopfwerte aus jeder Zeile.** Steht ein Kopfwert wie
  Anzahlung oder eine Summe nicht in der ersten Zeile der Rechnung, zählt der
  erste belegte Wert. Zwei verschiedene Werte in einer Rechnung: Zu prüfen.
- *Ab 1.0.0-rc4:* **Summen- und Übertragszeilen.** Eine Zeile mit Menge und
  Einzelpreis bleibt eine Position, auch wenn darin „Summe“, „Gesamt“ oder
  „Übertrag“ steht. Wird eine Zeile mit Zahlen übersprungen, geht die Rechnung
  nach Zu prüfen.
- **Genauigkeit:** Mengen und Einzelpreise behalten ihre Stellen (Nullen am Ende
  fallen weg, mindestens 2 Stellen); XML und Sichtseite zeigen dasselbe. Ein Preis
  mit mehr als 4 Nachkommastellen geht nach Zu prüfen, außer das Profil setzt
  `zahlen.preis_stellen` (2, 3 oder 4, kaufmännisch gerundet, im Assistenten
  „Nachkommastellen bei Preisen“). Beträge mit mehr als 2 Nachkommastellen: Zu
  prüfen.
- Beträge mit `€`, `EUR`, `$`, `CHF`, `£`, in Klammern `(1,50)` (negativ) oder
  mit „−“ werden gelesen; eine andere Währung am Betrag als in der Rechnung: Zu
  prüfen.
- Negative Einzelpreise werden als negative Menge übernommen (Hinweis). Bei
  Gutschrift 381 mit negativen Beträgen dreht die App die Vorzeichen auf positiv.

---

## 7. Validierung und Fehlerverhalten

Nach dem Einlesen prüft Fakturafalter Pflichtangaben und Plausibilität und
danach lokal mit **Mustang** (PDF/A-3 und ZUGFeRD) und **KoSIT** (EN 16931 /
XRechnung). Unklares oder Ungültiges geht **nicht still** in den Ausgang.

**Zu prüfen** (Auswahl, die Datei bleibt im Ordner `Pruefen`):

- Pflichtfeld fehlt oder ist unlesbar (Nummer, Datum, Bezeichnung, Menge,
  Einheit, Einzelpreis, Leistungsdatum bzw. -zeitraum, Name des Käufers).
- Kopfwiderpruch bei den im Profil genannten Feldern (heute typisch Datum und
  Kennung des Käufers).
- Kontrollbetrag weicht ab (ab 1.0.0-rc3 ohne Toleranz), die Steueraufteilung
  ist nicht eindeutig, oder der Steuerbetrag fehlt und die Datei wurde nicht
  vollständig gelesen (ab 1.0.0-rc4).
- Negative Anzahlung (ab 1.0.0-rc4).
- Wiederholte Kopfwerte (auch die Währung) weichen innerhalb einer Rechnung ab
  (ab 1.0.0-rc3).
- Die Prüfung mit Mustang/KoSIT konnte technisch nicht laufen (ab 1.0.0-rc3).
- Einheit oder Steuersatz nicht zugeordnet.
- Preis ohne Menge (Standardoption).
- Ungültige IBAN, USt-IdNr., Leitweg-ID (wenn sie wie eine aussieht).
- Gutschrift/Korrektur ohne Bezugsrechnung; Lastschrift ohne Mandat, Gläubiger-ID
  oder IBAN des Käufers.
- Steuerfall ohne nötigen Befreiungsgrund oder ohne die dazu gehörenden
  Parteien-/Länderangaben.
- Fremdwährung mit USt, aber ohne Kurs und ohne USt in EUR.
- Verkäufer nicht in DE.

**Hinweis** (Rechnung kann trotzdem raus, je nach Stufe auch nur Information):

- Einheit wurde als Stück angenommen (`einheit_fehlt_stueck`).
- GTIN-Prüfziffer ungültig (Warnung).
- Lücke in der Rechnungsnummernfolge (Warnung, erlaubt).
- Gutschrift mit negativen Beträgen umgedreht; negativer Preis als negative Menge.
- Gläubiger-ID aus dem Absender ergänzt.
- *verfügbar ab 0.9.9:* unbekannte CSV-Spalte ignoriert (Hinweis im Protokoll, kein Prüffall).
- *ab 1.0.0-rc4:* Umsatzsteuer von Fakturafalter berechnet (Warnung, § 6).

**Fehler:** Validierung durch Mustang oder KoSIT nicht bestanden, oder ein
unbehebbarer Lesefehler (leere Datei, Pflichtspalte laut Profil fehlt in der
Kopfzeile). Zielordner `Fehler`.

---

## 8. Geplant und nicht unterstützt

Strukturiertes Skonto (§ 4.6) und das eingebaute Standardprofil sind
*verfügbar ab 0.9.9*.

### 8.1 Geplant, später (nach 1.0)

- **Fester Belegtyp je Profil** (z. B. 389 für das Gutschriftverfahren), ohne
  Spalte `Belegart`.
- **Zahlungsempfänger und Steuervertreter** (BG-10, BG-11) als feste
  Profilwerte. Heute geht der Zahlungsempfänger über die Spalte (§ 4.6), der
  Steuervertreter nur über den XML-Import.
- **Mehrere Bankverbindungen** je Rechnung.
- **Datum und Code der Steuerfälligkeit** (BT-7, BT-8) sowie **Schema-Attribute
  von Kennungen** (z. B. das Schema einer Registernummer, BT-30-1, BT-47-1).
- **Mehrere Werte für ein Feld**, z. B. mehrere Klassifizierungen, mehr als ein
  Merkmalspaar oder mehrere Bemerkungen.
- **Weitere Steuerfälle** als Auswahl (z. B. E, Z, L, M); heute über das
  Profil-Mapping.

### 8.2 Nicht unterstützt

- **Verkäufer außerhalb Deutschlands** (BT-40 ≠ DE).
- **Textdokumente** (Word `.docx`/`.doc`, `.odt`, `.rtf`) und das
  alte Excel-Format `.xls`. Tipp: das Dokument als PDF speichern und unter
  „Nur PDF“ anlernen, oder aus der Warenwirtschaft (ERP) als CSV exportieren
  (bzw. `.xls` als `.xlsx` speichern).
- **OCR** (reine Scans ohne Textebene) und **eingebettete Anlagen** (BG-24,
  BT-125) über diese CSV-Schnittstelle. Der Link auf eine Unterlage
  (`Link auf Unterlage`, BT-124) geht; eine vorhandene Anlage aus einer
  ZUGFeRD-XML bleibt beim XML-Import erhalten.
- **Positionsgruppen bzw. Zwischensummen** im EN-16931-Profil (nur ZUGFeRD
  EXTENDED). Zwischenzeilen auf der Sichtseite über Kommentarzeilen (§ 3).
- **ZUGFeRD-Profile EXTENDED, MINIMUM und BASIC WL.**
- **Eigenes Lieferscheindatum:** EN 16931 hat im Kernprofil kein solches Feld.
  `Lieferscheinnummer` (BT-16) und Leistungsdatum (BT-72) verwenden.
- **Strukturierte Verzugsangabe `#VERZUG#`** in BT-20 (in XRechnung 3.0.2
  unzulässig, siehe § 4.6).
- **Mehrere Ursprungsrechnungen** (BG-3) – CII gibt nur die erste aus.
- **Elektronische Adresse:** ohne Angabe gilt Schema `EM` (E-Mail). *Ab
  1.0.0-rc4* lässt sich das Schema des Käufers (BT-49-1) über „Weitere Felder“
  zuordnen, das des Verkäufers (BT-34-1) steht in der YAML-Datei.
- **Zahlungskarte** (BG-18). Handelsname, Kennung, Adresszeile 3 und Region des
  *Verkäufers* stehen ab 1.0.0-rc4 in der YAML-Datei (Block `absender` oder
  `verkaeufer`), nicht in der CSV. Die entsprechenden Käuferfelder und der
  Rundungsbetrag gehen über „Weitere Felder“ (§ 4.9).
- **Eigene Einheit für die Basismenge des Preises** (BT-150): Sie ist immer die
  Einheit der Menge (BT-130). Die Preiseinheit selbst (BT-149, z. B. „pro 100“)
  geht.
- **Weiterentwicklung des XML-Eingangs:** Andere XML-Formate der Warenwirtschaft
  (DATEV, Lexware usw.) werden nicht als Eingang gelesen – nur CII/UBL
  (ZUGFeRD/XRechnung) oder eben CSV in diesem Format.
- **Bruttopreise** in Nettopreise umrechnen (der Assistent warnt bei „brutto“
  oder „inkl.“ im Spaltennamen), **Breitformat** (Positionen nebeneinander in
  einer Zeile), **mehrere Absender** in einem Export, **Stücklisten**, **Zahl und
  Text in einer Zelle** („10 Stk“), **getrennte Kopf- und Positionsdateien**.
- **Eine eigene Schrift gegen eine gleichnamige austauschen**, ohne die App neu
  zu starten (Layout-Editor).

---

## 9. Checkliste für Entwickler

1. Datei als **UTF-8 mit BOM**, Trennung **Semikolon**, erste Zeile die
   Spaltennamen genau wie in § 4.
2. Datum `TT.MM.JJJJ`, Beträge mit **Dezimalkomma**, möglichst **ohne**
   Tausenderpunkt.
3. **Eine Zeile je Position**, Kopffelder in jeder Zeile gleich, auch bei
   Kommentaren. Mehrere Rechnungen in einer Datei über die Rechnungsnummer
   unterscheiden.
4. Die Pflichtspalten sind immer vorhanden, darunter `Kundenname` (BT-44, Name des Käufers).
   `Kundennummer` (BT-46, Kennung des Käufers) ist optional und ersetzt den Namen nicht.
5. `Einheit` als Klartext der Liste in § 5.1 (`Stück` → H87, `Stunde` → HUR,
   `pauschal` → LS).
6. `Steuersatz` als `19 %` / `7 %` oder benannter Fall (`igL`, `Reverse Charge`,
   …), nicht als interner Steuerschlüssel ohne Mapping.
7. Kommentar: Text in `Bezeichnung`, Menge und Preis leer – nicht `0` als
   Menge einer echten Position verwenden, wenn keine Position gemeint ist.
8. Semikolon oder Zeilenumbruch im Textfeld in Anführungszeichen setzen.
9. In den Eingangsordner **erst nach vollständigem Schreiben** legen
   (z. B. `*.csv.tmp` schreiben, dann in `*.csv` umbenennen).
10. Prüfung: in Fakturafalter **„Profil testen…“** (Einstellungen → Eingang &
    Vorlagen), anschließend eine fiktive Testdatei durchlaufen lassen und die
    ZUGFeRD-PDF (Mustang/KoSIT im Paket) kontrollieren. Im Testdaten-ZIP liegen
    weitere fiktive Beispiele.

### Minimalbeispiel

Die neun Pflichtspalten plus Straße, PLZ und Ort (ohne Anschrift landet die
Rechnung in „Zu prüfen“, § 14 UStG), zwei Rechnungen, eine Kommentarzeile. Datei:
[`fakturafalter-standard-minimal.csv`](../beispiele/fakturafalter-standard-minimal.csv)
(fiktiv, UTF-8 mit BOM).

```csv
Rechnungsnummer;Rechnungsdatum;Leistungsdatum;Kundenname;Bezeichnung;Menge;Einheit;Einzelpreis;Steuersatz;Straße;PLZ;Ort
RE-2026-1001;02.11.2026;31.10.2026;Beispiel Handel GmbH;Bürostuhl Modell Münster;2;Stück;149,00;19 %;Beispielweg 5;12345;Musterstadt
RE-2026-1001;02.11.2026;31.10.2026;Beispiel Handel GmbH;Lieferung frei Haus;;;;;Beispielweg 5;12345;Musterstadt
RE-2026-1001;02.11.2026;31.10.2026;Beispiel Handel GmbH;Montage vor Ort;1;Stunde;65,00;19 %;Beispielweg 5;12345;Musterstadt
RE-2026-1002;03.11.2026;03.11.2026;Beispiel Handel GmbH;Beratung Einrichtung;3;Stunde;90,00;19 %;Beispielweg 5;12345;Musterstadt
```

Voraussetzung: Absender in den Einstellungen; der Name des Käufers steht in der CSV.

### Vollbeispiel

Dieselben Rechnungen mit den in § 4 genannten optionalen Spalten, einschließlich
der Skonto-Spalten *verfügbar ab 0.9.9* (leere Zellen und weglassbare Spalten
sind zulässig). Datei:
[`fakturafalter-standard-voll.csv`](../beispiele/fakturafalter-standard-voll.csv).

Die Vollvorlage enthält `Skonto`, `Zahlungsziel mit Skonto`, `Skonto-Basisbetrag`
sowie die zweite Stufe (`Skonto 2`, `Zahlungsziel mit Skonto 2`,
`Skonto-Basisbetrag 2`).

Die ersten Pflichtfelder der ersten Positionszeile:

```csv
Rechnungsnummer;Rechnungsdatum;Leistungsdatum;Kundennummer;Bezeichnung;Menge;Einheit;Einzelpreis;Steuersatz;Belegart;…
RE-2026-1001;02.11.2026;31.10.2026;K-1001;Bürostuhl Modell Münster;2;Stück;149,00;19 %;Rechnung;…
```

---

## 10. Pflege dieser Spezifikation

Diese Spezifikation liegt im Repository als `docs/csv-standard.md`.

**Regel:** Jede Änderung am CSV-Verhalten oder an den Feldern wird im **selben
Release** an allen folgenden Stellen nachgezogen:

- diese Spezifikation (`docs/csv-standard.md`)
- `docs/csv-format.md`
- das Handbuch (`docs/handbuch.md`)
- die `README.md`

Dabei die **Statusmarker** umstellen (zum Beispiel *geplant (ab
Skonto-Release)* → *verfügbar ab 0.9.x*), die Versionsnummer dieser
Spezifikation erhöhen und die Änderung in der Liste unten eintragen.

### Versionsgeschichte

| Version | Datum (Europe/Berlin) | Änderung |
|---|---|---|
| 1.0 | 26.11.2026 | Erste Fassung, gilt für App 0.9.8.4. |
| 1.1 | 26.11.2026 | Statusmarker vereinheitlicht. Strukturiertes Skonto (`#SKONTO#` in BT-20, inkl. Basisbetrag und Stufe 2) und Verzug als Klartext: *verfügbar ab 0.9.9*. Abschnitt 8 aufgeteilt in geplant / nicht vorgesehen. Abschlags-/Schlussrechnung (875/876/877) und eingebettete Anlagen: *geplant, später*. Dieser Pflegeabschnitt ergänzt. |
| 1.2 | 26.11.2026 | Eingebautes Standardprofil und strukturiertes Skonto (`#SKONTO#` in BT-20, inkl. Basisbetrag und Stufe 2) sowie Verzug nur als Klartext in `Bemerkung`: *verfügbar ab 0.9.9*. Vollvorlage um die neuen Skonto-Spalten ergänzt. Diese Datei liegt jetzt im Repository.
| 1.3 | 26.11.2026 | Optionaler Block-Eingang (freie Felder je Block, optionale Marker, Textzeilen einschließlich `zwischen` und `0` / `0,00`) als *verfügbar ab 0.9.9* beschrieben. Der Export-Standard bleibt eine Zeile je Position.
| 1.4 | 26.11.2026 | Satzart als Anfangsregel im optionalen Block-Eingang, Spalten je Block (Name und Position) und farbiger Assistent: *verfügbar ab 0.9.10*. Der Export-Standard bleibt eine Zeile je Position.
| 1.5 | 26.11.2026 | Optionaler Block-Eingang: Blöcke frei anlegen und benennen, Blockart (normal / sich wiederholend) manuell, Satzart-Wert auch in einer Datenzeile (z. B. `#Kopf`, `#Beleg`), mehrere normale Blöcke (Kunde und Beleg) ohne Kollision, Pflichtfelder inkl. Käufername oder Kundennummer vor dem Weiter im Spalten-Schritt: *verfügbar ab 0.9.11*. Ab 0.9.11.1 liest der Eingang die Blockspalten gegen die jeweilige Block-Kopfzeile (wie die Vorschau); der Export-Standard bleibt eine Zeile je Position. Ab 0.9.11.2 gelten EURO/Euro/€/EUR als EUR; Text- und Restzeilen im Positionsblock lösen keine falsche Meldung „Spalte fehlt“ aus.
| 1.6 | 27.11.2026 | App 1.0.0-rc1. Kundenname (BT-44) ist Pflichtspalte des Standardformats, Kundennummer optional. Der Kundenstamm entfällt; Käuferangaben kommen aus der Quelle. Profile im Format 1 werden abgelehnt (neu einrichten oder bei 0.9.11 bleiben). XRechnung zusätzlich über eine einfache Liste in den Einstellungen (Name und/oder Nummer, optionale Leitweg-ID). Marker *nicht unterstützt* (früher: nicht vorgesehen).
| 1.7 | 27.11.2026 | App 1.0.0-rc2. Spaltennamen dürfen BT-Nummern sein (`BT-13` …), *verfügbar ab 1.0.0-rc2*. Excel (`.xlsx`) und LibreOffice Calc (`.ods`) über ein Profil (Blatt und Kopfzeile im Assistenten), *verfügbar ab 1.0.0-rc2*. Textdokumente (`.docx`, `.doc`, `.odt`, `.rtf`) und `.xls`: *nicht unterstützt* (mit Tipp). Der Export-Standard bleibt CSV, eine Zeile je Position.
| 1.8 | 29.11.2026 | App 1.0.0-rc3. Beträge und Steuer kommen aus der Quelle und werden exakt gegengeprüft (keine Toleranz, § 6); ein Steuerbetrag ist Pflicht. Neue optionale Spalten `Zahlbetrag`, `USt-Betrag`, `Hausnummer`, `Liefer-Hausnummer`. Kodierung, Zeilenende und Trennzeichen werden besser erkannt (§ 2). Der Export-Standard bleibt CSV, eine Zeile je Position. |
| 1.9 | 29.11.2026 | App 1.0.0-rc4. Summenregel (§ 6): Werte der Quelle haben Vorrang und werden exakt geprüft; fehlt die Umsatzsteuer ganz, berechnet die App sie je Steuersatz und vermerkt das (nur bei vollständig gelesener Datei). Zahlbetrag = Brutto − Anzahlung + Rundungsbetrag, negative Anzahlung Zu prüfen, Kopfwerte aus jeder Zeile, Zeilen mit Menge und Preis bleiben Positionen. 28 weitere Felder über den Assistenten (§ 4.9), u. a. BT-9 und BT-114. Belegarten 389, 875, 876, 877 (§ 5.3). DOS-Kodierung nur bei klarem Beleg (§ 2). Der Export-Standard bleibt CSV, eine Zeile je Position. |
| 1.10 | 29.11.2026 | App 1.0.0-rc5. Keine Änderung am CSV-Format. Fester Belegrabatt/-zuschlag ohne Steuersatz bei mehreren Sätzen: Auflösung über den Steuerblock je Satz, sonst Zu prüfen, nie anteilig (§ 4.7). Statusmarker nach dem Plan für 1.0 (§ 8): geplant nach 1.0 u. a. fester Belegtyp je Profil, Zahlungsempfänger und Steuervertreter, mehrere Bankverbindungen, BT-7/BT-8 und Schema-Attribute, mehrere Werte, weitere Steuerfälle; eingebettete Anlagen und ein Schlussrechnungs-Muster nicht mehr geplant. |
| 1.11 | 30.11.2026 | App 1.0.0-rc6. Keine Änderung am CSV-Format: Spaltennamen (z. B. `Kundenname`, `Kundennummer`, `Kunde-USt-IdNr.`) und Profil-Schlüssel bleiben. Beschreibungen nennen die Begriffe der EN 16931 (Name/Kennung des Käufers, Verkäufer). |
