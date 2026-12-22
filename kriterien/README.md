# Kriterien: was der Agent sucht

In diesem Ordner stehen alle fachlichen Kriterien als CSV-Dateien. Sie lassen sich in Excel bearbeiten, ohne den Code anzufassen. Der Agent liest sie bei jedem Lauf neu ein.

| Datei | Inhalt | Spalten |
|-------|--------|---------|
| `cpv_codes.csv` | CPV-Codes, nach denen gesucht wird (Stand: Liste mit Ja/Nein auf Detailebene, 21.12.2026) | Code, Bezeichnung, Zufall Produkt, Segment, Aktiv, Unterkategorien |
| `produkte.csv` | Erlaubte ZUFALL-Produkte und ob sie regional begrenzt sind | Zufall Produkt, Regional begrenzt, Kürzel in ZUFALLs Liste |
| `standorte.csv` | ZUFALL-Standorte mit Koordinaten der Ortsmitte und Radius (70 km Luftlinie) | Standort, Breitengrad, Längengrad, Radius km |
| `ausschluss_codes.csv` | Ist einer dieser Codes der **Hauptcode** einer Ausschreibung, wird sie aussortiert (inkl. Unterkategorien) | Code, Bezeichnung, Grund |
| `ausschluss_woerter.csv` | Steht eines dieser Wörter im **Titel**, wird die Ausschreibung aussortiert | Wort |
| `suchworte.csv` | Suchbegriffe von ZUFALL. **Werden noch nicht verwendet**, ihre Rolle ist noch offen | Begriff, Sprache |

## So bearbeitet man die Dateien

1. Datei per Doppelklick in Excel öffnen.
2. Zeilen ändern, hinzufügen oder löschen. Die **Überschriften in Zeile 1 nicht ändern**.
3. Speichern mit *Datei → Speichern unter → „CSV UTF-8 (durch Trennzeichen getrennt)“*. Falls Excel fragt, ob das Format beibehalten werden soll: **Ja**.

Auch „CSV (Trennzeichen-getrennt)“ und Komma statt Semikolon funktionieren. Nur nicht als `.xlsx` speichern.

## Regeln

- **Code:** 8 Ziffern. `60100000-9` (mit Prüfziffer) geht auch, die Prüfziffer wird ignoriert. Jeder Code darf nur einmal vorkommen.
- **Unterkategorien:** `ja` = der Code findet auch alles darunter (`64120000` findet auch `64121200` Paketzustellung). `nein` = es zählt nur genau dieser Code. Bereiche und Untergruppen wie `60000000` oder `60100000` stehen auf `nein`, sonst kämen Taxi, Busse oder Reisebüros mit. Leer = `ja`.
- **Gleicher Zweig, mehrere Produkte:** Es gewinnt der genaueste Code. `63111000` (Seefracht) schlägt `63110000` (Kontraktlogistik).
- **Aktiv:** `ja` oder `nein`. `nein` heißt nicht relevant, auch für alles darunter, außer ein genauerer Code steht auf `ja`: `60183000` (nein) zählt nicht, obwohl `60180000` auf `ja` steht. `60161000` (ja) zählt, obwohl `60160000` auf `nein` steht.
- **Mehrere Codes in einer Ausschreibung:** Ein relevanter Code reicht. Soll ein **Hauptcode** immer zum Aussortieren führen, gehört er nach `ausschluss_codes.csv`.
- **Zufall Produkt** muss genau so in `produkte.csv` stehen. Ein neues Produkt zuerst dort eintragen.
- **Regional begrenzt = ja:** Ausschreibungen dieses Produkts zählen nur, wenn der Leistungsort in einem Landkreis im Umkreis der Standorte liegt (siehe unten). Ohne Angabe zum Leistungsort bleiben sie drin.
- **Ausschluss-Wörter** werden ohne Rücksicht auf Groß- und Kleinschreibung gesucht und passen auch auf Wortanfänge: `pax` sortiert auch „PAX-Flüge“ aus.

## Region: Standorte und Radius

Entscheidung: **70 km Luftlinie ab Ortsmitte** jedes Standorts.

**Standort, Koordinaten oder Radius ändern:** nur `standorte.csv` bearbeiten. Der Agent berechnet die
Landkreise im Umkreis **bei jedem Lauf zu Beginn neu**, ohne Internet und ohne Zwischenschritt.
Welche Kreise herausgekommen sind, steht danach im Excel auf dem Blatt **Region** und am Anfang des Protokolls.

| Spalte in `standorte.csv` | Bedeutung |
|---|---|
| Standort | Name, erscheint im Excel (z. B. „Fulda (Fulda)“ in der Spalte *Region Landverkehr*) |
| Breitengrad, Längengrad | Ortsmitte, z. B. aus Google Maps (Rechtsklick auf den Ort). Komma oder Punkt sind beide in Ordnung |
| Radius km | Luftlinie in km, je Standort einzeln |
| Randkreise | `ja`: Ein Landkreis zählt, sobald **irgendein Teil** von ihm im Radius liegt (großzügig, Standard). `nein`: nur Kreise, deren **Mittelpunkt** im Radius liegt |

- Liegt ein Landkreis im Umkreis mehrerer Standorte, wird der nächste genannt.
- Ein Kreis kann zweimal vorkommen (z. B. Wartburgkreis DEG0P und DEG0R): Eurostat hat die Codes
  einiger Kreise 2024 geändert, Bekanntmachungen verwenden beide Stände.
- Die Kreisgrenzen liegen in `daten/kreisgrenzen_de.json`. Neu laden muss man sie nur, wenn Eurostat
  neue Kreis-Codes veröffentlicht (etwa alle drei Jahre): `python werkzeuge/kreisgrenzen_aktualisieren.py`

Der Umkreis gilt nur in Deutschland: Liegt ein Leistungsort im Ausland, bleibt die Ausschreibung drin.
Ausschreibungen ganz ohne Angabe zum Leistungsort bleiben drin (lieber mehr als zu wenig).

## Prüfen nach einer Änderung

Am einfachsten: `Agent starten.bat` starten. Wer die Tests nutzen will (einmalig `pip install -r requirements-dev.txt`):

```bash
python -m pytest
```

Enthält eine Datei einen Fehler, bricht der Agent mit einer Meldung ab, die Datei und Zeile nennt, zum Beispiel:
`kriterien/cpv_codes.csv, Zeile 5: Produkt 'Landverkehrr' gibt es nicht in kriterien/produkte.csv`.
