# Entscheidungen von ZUFALL und CPV-Liste v2 (Stand 14.11.2026)

Beantwortet Frage 3b aus den Jour-fixe-Fragen. Weitere Entscheidungen von ZUFALL werden hier ergänzt.

## Entscheidungen
- **14.11.2026: Radius Landverkehr ca. 70 km** um die Standorte (Göttingen, Fulda, Eichenzell, Haiger, Grammetal, Kassel)
- **17.11.2026 (Projektteam): Radius = Luftlinie ab Ortsmitte je Standort**, großzügig: Landkreis zählt, sobald ein Teil im Radius liegt (einfachste Umsetzung, keine harte Linie). Ergebnis: 93 NUTS-Codes (69 im Radius, 24 Randkreise, NUTS 2021 + 2024), Fulda und Eichenzell als zwei Standorte
- **22.12.2026: CPV-Codes auf Detailebene** (Datei "CPV-Codes mit Branche und Auftragstyp.xlsx", Blatt "CPV-Codes Relevant", Spalte F). Ersetzt die CPV-Liste v2 und die Entscheidung vom 17.11. zur breiten Trefferliste über Oberbegriffe:
  - Bereiche und Untergruppen (60000000, 60100000, 60400000, 60600000, 63000000, 63100000, 64000000, 64100000) bleiben relevant, zählen aber nur noch exakt (neue Spalte "Unterkategorien" = nein). *Annahme, von der Projektgruppe zu bestätigen*
  - Codes mit "Nein" zählen nicht, auch nicht ihre Unterkategorien
  - 60424000 (Luftfahrzeuge mit Besatzung) und 63121110 (Gaslagerung) ebenfalls "nein": im ersten Blatt als nicht logistikrelevant markiert, lägen sonst unter einem Ja-Code
  - 79571000, 79920000, 79921000, 79991000 (Postversand, Verpackung, Bestandskontrolle) stehen nicht in der neuen Liste und sind deshalb auf "nein" gesetzt
- **22.12.2026 (ZUFALL): Ausland.** Hauptziele DK, PL, CZ, AT, CH, FR, LU, BE, NL, SE; selektiv IT, SI, SK, HR, HU, LT, LV, EE, FI, RO, BG; alle gleich berücksichtigen (`laender` in `agent/einstellungen.py`). Hauptfokus dort Kontraktlogistik, Luft- und Seefracht, vorerst aber keine Einschränkung auf Produktebene
  - ZUFALL schrieb "SL", gelesen als Slowakei (SK), weil Slowenien (SI) schon genannt ist. *Bitte bestätigen*
  - Der 70-km-Umkreis für Landverkehr gilt nur für Leistungsorte in Deutschland (Projektteam)
  - Ausländische Auftraggeber kommen praktisch nur über TED, öffentlichevergabe.de ist das deutsche Portal
- **22.12.2026: Fehler in der CPV-Prüfung behoben.** Bekanntmachungen ohne relevanten Code wurden im echten Lauf nie aussortiert (NaN statt None). Testlauf danach, nur TED, alle 22 Länder: 2.218 abgerufen, 791 ohne relevanten Code aussortiert, 372 relevant (33 Deutschland, 339 Ausland)
- ZUFALL bietet weitere geografische Informationen bei Bedarf an
- **14.11.2026: Generell lieber mehr Treffer als zu wenige** (Vollständigkeit vor Genauigkeit)
- **14.11.2026 (Projektteam): Zuerst die Basis fertigstellen, Erweiterungen am Ende.** Keine Relevanz-Spalte jetzt, kann später ergänzt werden
- **17.11.2026 (Projektteam): Breite Trefferliste ist zu Beginn gewollt.** Fehltreffer über Oberbegriffe (60000000, 63000000), Schiene, Luft, Briefpost, Qualifizierungssysteme bleiben vorerst drin, damit ZUFALL eine breite Liste sieht. Eingrenzen später über `kriterien/ausschluss_codes.csv` (ohne Code-Änderung)
- **17.11.2026 (Projektteam): Betrieb unter Windows, manuell per Doppelklick** (`Agent starten.bat`); automatischer Lauf über die Aufgabenplanung optional
- **18.11.2026 (Projektteam): So wenige Pakete wie möglich.** Für den Betrieb nur pandas und openpyxl (7 statt 107 installierte Pakete), Internetabrufe über die Python-Standardbibliothek statt requests; pytest nur für die Entwicklung (`requirements-dev.txt`)
- **18.11.2026 (Projektteam): Dubletten bei gleichem Veröffentlichungstag:** Es wird die TED-Fassung behalten (Reihenfolge der Quellen). Vorher war die Wahl zufällig (140 Fälle im Lauf vom 18.11.)
- **03.12.2026 (Projektteam): Region wird bei jedem Lauf neu berechnet.** Standorte, Radius und neu „Randkreise ja/nein“ je Standort nur in `kriterien/standorte.csv`; der Agent rechnet zu Beginn jedes Laufs (offline, Kreisgrenzen in `daten/kreisgrenzen_de.json`). `region_kreise.csv` und das Skript `region_berechnen.py` entfallen; Ergebnis im Excel-Blatt „Region“
- **14.11.2026 (Projektteam): Keine KI-Bewertung.** Gefiltert wird nur regelbasiert (CPV, Region, Fristen, Schlagwörter); Platzhalter `ki_bewertung.py` entfernt

## Folgen von "lieber mehr als zu wenig"
- Radius: Randkreise und unklare Leistungsorte bleiben drin
- Treffer nur über Nebencode, Briefpost (NSE), Qualifizierungssysteme: Tendenz drin (Fragen 5, 6, 7), bitte von ZUFALL bestätigen lassen
- Oberbegriffe 60000000 / 63000000 sind damit eher vertretbar, bringen aber viel Personenverkehr und Reisebüros
- Risiko Trefferflut: Testlauf v1 hatte 21 relevante von 84 Verfahren; mit Radius (65 statt 6 Kreise) und Oberbegriffen deutlich mehr
- Spätere Erweiterung (nicht jetzt): Spalten "Relevanz" und "Trefferbegründung", regelbasiert ohne LLM
- Noch zu klären: Personenverkehr weiter ausschließen? Abgelaufene Fristen weiter raus?

## Radius: noch offen
- Luftlinie oder Fahrstrecke? (70 km Straße ≈ 50–60 km Luftlinie, spürbarer Unterschied)
- Mittelpunkt: Ortsmitte oder genaue Betriebsadresse je Standort? (Fulda und Eichenzell nur ca. 5 km auseinander, ein Standort oder zwei?)
- Bezug: Leistungsort oder Sitz des Auftraggebers? (Frage 3a, weiter offen)
- Bundesweite Ausschreibungen und Lose mit Leistungsort außerhalb (Frage 3c, weiter offen)
- Gilt der Radius nur für Landverkehr (LV)? In der neuen Liste gibt es keine Region-Spalte mehr

## Radius: Auswirkung (berechnet 14.11.2026)
- Methode: Luftlinie ab Ortsmitte, Eurostat NUTS-3 (Kreise) 2021
- Bisher 6 Kreise, bei 70 km: **65 Kreise** mit Kreismittelpunkt im Radius, dazu **19 Randkreise**, die nur teilweise im Radius liegen
- Beispiele drin: Erfurt, Weimar, Jena, Gotha, Kassel, Marburg-Biedenkopf, Gießen, Main-Kinzig, Bad Kissingen, Northeim, Siegen-Wittgenstein
- Beispiele Rand: Frankfurt am Main (Rand bei 68 km), Region Hannover (Rand bei 70 km), Main-Taunus, Wiesbaden
- Draußen: Stadt Leipzig (Rand bei 81 km), Landkreis Leipzig (73 km), Halle (71 km, knapp draußen)
- Problem: TED liefert den Leistungsort oft nur als NUTS-3-Code (ganzer Kreis), Kreise sind groß → Radius auf Kreisebene nur grob
- Umsetzungsvorschlag:
  1. PLZ/Ort des Leistungsorts vorhanden → Entfernung über PLZ-Koordinaten
  2. Nur Kreis bekannt → drin, sobald irgendein Teil des Kreises im Radius liegt (passt zu "lieber mehr")
  3. Kein Leistungsort → drin lassen
- Koordinaten der sechs Standorte sind geschätzt, genaue Adressen von ZUFALL wären besser

## CPV-Liste v2 (Datei "CPV Codes_öffentliche ausschreibungen.xlsx", erhalten 14.11.2026)
- Blatt "CPV Codes überarbeitet": 31 Codes, Spalten CPV-Code (mit Prüfziffer), Code (8-stellig, Suche), Bezeichnung, Zufall Produkt, Segment; Blatt "ggf. Suchworte": 39 deutsche, 17 englische Begriffe
- **Entfallen ggü. v1:** 60650000 Binnenschifffahrt, 60410000, 60420000, 60440000 (Luft), 60160000 (NSE)
- **Neu:** 60000000, 60181000, 60183000, 60200000, 63000000, 63100000, 63110000, 63111000, 63520000, 63521000, 63523000, 63524000, 64100000, 64113000, 79571000, 79920000, 79921000, 79991000
- **Von unseren Vorschlägen übernommen:** Luft-Unterpunkte gestrichen, 63100000 und 63110000 ergänzt, Spediteurs-Codes ergänzt
- Produkt-Kürzel: LV, NSE, KL, See, Luft, dazu neu Schiene, Spedition, "Transport allgemein", "Logistik allgemein"
- Bezeichnungen teils anders als in v1 (z. B. 60180000 jetzt "Güterbeförderungsfahrzeuge" statt "Lastkraftwagen", 63121000 "Speicherung und Nachweis" statt "Lagereinrichtungen", 64121000 "Multimodaler Kurierdienst" statt "Mehrfachzustelldienste") → im Skript die Bezeichnungen aus v2 verwenden

## Produktnamen v1 → v2
| v1 / Berichtsstruktur ("Zufall Produkt") | v2 (Kürzel) | Codes v2 |
|---|---|---|
| Landverkehr / Landverkehre | LV | 60100000, 60180000, 60181000 |
| NSE | NSE | 60161000, 60183000, 64100000, 64113000, 64120000, 64121000, 64121200 |
| Kontraktlogistik | KL | 63100000, 63110000, 63120000, 63121000, 63121100, 63122000, 79571000, 79920000, 79921000, 79991000 |
| Luftfracht | Luft | 60400000 |
| Seefracht | See | 60600000, 60640000, 63111000 |
| – (neu) | Schiene | 60200000 |
| – (neu) | Spedition | 63520000, 63521000, 63523000, 63524000 |
| – (neu) | Transport allgemein | 60000000 |
| – (neu) | Logistik allgemein | 63000000 |

- Vorschlag: In der Ausgabe ausgeschriebene Namen verwenden (Landverkehr, NSE, Kontraktlogistik, Luftfracht, Seefracht, Schiene, Spedition, Transport allgemein, Logistik allgemein), damit Power BI eine feste Werteliste hat. Von ZUFALL bestätigen lassen
- **Neue Spalte "Segment"** (z. B. LTL / FTL, KEP / Express, Kontraktlogistik / VAS, Spedition / 4PL): nicht in der Zielstruktur (17 Spalten). Rückfrage an ZUFALL: als zusätzliche Spalte in den Bericht übernehmen?
- Region je Produkt fehlt in v2 (in v1 noch Spalte "Örtliche Eingrenzung") → Annahme bis zur Klärung: Radius 70 km nur für LV, alle anderen ohne Einschränkung, NSE Deutschland

## CPV-Liste v2: kritische Punkte
- **60000000 und 63000000 ("Alle")** sind Oberbegriffe. TED-CPV-Filter schließt Unterkategorien ein → Taxi, Busse, Linienflüge, Reisebüros (63000000 heißt "… Reisebüros") kommen mit. Hatten wir bewusst ausgenommen. Kein Produkt der Zielstruktur
- **Gestrichene Unter-Codes bringen nichts, solange der Oberbegriff bleibt:** 60400000 holt weiterhin 60410000/60420000/60440000 (Hagelabwehr, Hubschrauber, PAX). Frage 1 ist damit nicht gelöst → Ausschlusscodes oder Schlagwörter
- **Neue Produkte "Schiene", "Spedition":** gehören sie in die Zielstruktur (Werteliste "Zufall Produkt")? Region dafür?
- **60183000 Lieferwagen mit Fahrer → NSE:** Oberbegriff 60180000 ist LV, NSE gilt bundesweit statt Radius → viele kommunale Fahrdienste möglich
- **64100000 Post- und Kurierdienste:** Oberbegriff, enthält Briefpost und Hauspost. 79571000 Postversand ebenfalls
- **63121000** bleibt trotz Fehltreffern (Frage 2); **63111000 Containerumschlag → See:** Hafenumschlag, passt das zum Produkt?
- **Suchworte:**
  - Rolle unklar: Zusatzfilter, Ersatz für fehlende CPV-Codes oder nur Hilfe bei 60000000/63000000? Frühere Stichprobe ohne CPV: fast nur irrelevant
  - Deutsche und englische Liste sind getrennt, keine Übersetzungspaare
  - Tippfehler "Komissionierung" (richtig: Kommissionierung)
  - "Linienverkehr Güter" kollidiert mit unserem Ausschluss "linienverkehr"
  - Sehr generisch: Inventur, Verpackung, container, storage, distribution, transportation, Bevorratung → viele Fehltreffer

## Nächste Schritte
1. Radius schrittweise ins Skript einbauen (erst Kreisliste prüfen, dann PLZ-Genauigkeit)
2. CPV-Liste v2 ins Skript übernehmen (Produktzuordnung, Oberbegriffe)
3. Rückfragen an ZUFALL (Luftlinie/Straße, Mittelpunkt, Leistungsort, Oberbegriffe, neue Produkte, Produktnamen, Spalte "Segment", Region je Produkt, Suchworte, Personenverkehr)
4. Testlauf mit CPV-Liste v2 und Vergleich der Trefferzahlen gegenüber v1 (21 relevante Treffer)
5. Später: Erweiterungen wie Relevanz-Spalte
