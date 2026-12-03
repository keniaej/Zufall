# Ablauf und Aufbau des Agenten

Stand: 24.11.2026 (Branch `v2`). Diagramme in Mermaid: GitHub zeigt sie direkt als Grafik, in VS Code mit der Erweiterung „Markdown Preview Mermaid Support“.

## 1. Ablauf eines Laufs (wann passiert was)

```mermaid
%%{init: {"flowchart": {"curve": "linear"}}}%%
flowchart TD
    START([Doppelklick auf Agent starten.bat]) --> MAIN["main.py<br/>Agent zusammenbauen"]
    MAIN --> EIN["Einstellungen laden<br/>einstellungen.py"]
    MAIN --> KRIT["Kriterien laden<br/>kriterien.py liest kriterien/*.csv"]
    KRIT --> REG["Region berechnen<br/>region.py: Landkreise im Umkreis<br/>aus standorte.csv + daten/kreisgrenzen_de.json"]
    EIN --> AGENT
    REG --> AGENT["ablauf.py<br/>Agent.ausfuehren()"]
    AGENT --> S1

    subgraph S1 ["1 · Quellen abrufen (agent/quellen/)"]
        TED["TED<br/>Search-API, CPV-Filter auf dem Server"]
        OEV["öffentlichevergabe.de<br/>Monats-CSV, dann XML-Details"]
    end
    TED -. "Ausfall" .-> STAT["Status: FEHLER<br/>andere Quellen laufen weiter"]
    OEV -. "Ausfall" .-> STAT
    TED --> ZUS["Zusammenführen<br/>eine Tabelle, einheitliche Spalten (modell.py)"]
    OEV --> ZUS

    ZUS --> S2["2 · Produkt zuordnen<br/>CPV-Codes → ZUFALL-Produkt<br/>+ Spalte 'Gefunden auf'"]
    S2 --> S3["3 · Dubletten entfernen<br/>gleiche Verfahrens-ID → neueste Fassung bleibt"]

    subgraph S4 ["4 · Prüfungen nacheinander (agent/pruefungen/)"]
        P1["CPV-Codes<br/>kein ZUFALL-Code / Ausschlusscode"] --> P2["Region<br/>nur Landverkehr: Kreis im Umkreis?"]
        P2 --> P3["Frist<br/>Angebotsfrist abgelaufen"]
        P3 --> P4["Schlagwörter<br/>Ausschlusswort im Titel"]
    end
    S3 --> P1
    P1 & P2 & P3 & P4 -. "raus mit Grund" .-> AUS[("aussortiert<br/>+ Ausschlussgrund")]
    P4 --> REL[("relevant")]

    subgraph S5 ["5 · Bericht (agent/bericht/)"]
        UEB["Übersicht abgleichen<br/>ZUFALL-Einträge bleiben"] --> BL["Blätter je Plattform<br/>+ Status + Region neu"]
        BL --> SICH["alte Datei sichern<br/>output/sicherungen/ (letzte 10)"]
        SICH --> SPEI["speichern<br/>output/ausschreibungen.xlsx"]
    end
    REL --> UEB
    AUS --> UEB
    STAT --> BL
    SPEI -.-> PBI["Power-BI-Dashboard<br/>(noch offen)"]
```

**Kurz erklärt**
- **CPV-Code:** EU-weite Kennnummer für die Art der Leistung (z. B. 60100000 = Straßentransport)
- **Verfahrens-ID:** bleibt über alle Änderungen und Plattformen gleich; die Bekanntmachungs-ID ändert sich bei jeder Änderung
- Dubletten laufen **vor** den Prüfungen, damit die neueste Frist geprüft wird
- Die **Region** wird bei jedem Lauf zu Beginn neu berechnet: Standort oder Radius in `kriterien/standorte.csv` ändern genügt
- CPV-Prüfung läuft **vor** der Region, weil die Region das Produkt braucht (nur Landverkehr ist regional begrenzt)
- Aussortiertes geht nicht verloren: steht mit Grund in den Plattform-Blättern
- Abbrüche sind zur Übersicht weggelassen: Fehler in einer Kriterien-CSV (Meldung mit Datei und Zeile) und geöffnete Excel-Datei (Prüfung gleich zu Beginn, nicht erst nach dem Abruf)

## 2. Wie die Bausteine zusammenhängen (Klassen)

```mermaid
classDiagram
    direction LR
    class Agent {
        ausfuehren()
        abrufen()
        pruefen()
    }
    class Quelle {
        <<Basisklasse>>
        abrufen()
        umwandeln()
        holen()
    }
    class Pruefung {
        <<Basisklasse>>
        gruende()
        pruefen()
    }
    class Kriterien {
        laden()
        produkt_text()
        ausschlussgrund()
    }
    class ExcelBericht {
        pruefen_ob_offen()
        schreiben()
    }
    Agent --> "viele" Quelle : ruft holen()
    Agent --> "viele" Pruefung : ruft pruefen()
    Agent --> DublettenErkennung
    Agent --> ExcelBericht
    Quelle <|-- TedQuelle
    Quelle <|-- OeffentlicheVergabeQuelle
    Pruefung <|-- CpvPruefung
    Pruefung <|-- RegionPruefung
    Pruefung <|-- FristPruefung
    Pruefung <|-- SchlagwortPruefung
    ExcelBericht --> UebersichtAbgleich
    ExcelBericht --> PlattformBlatt
    ExcelBericht --> StatusBlatt
    Quelle ..> Kriterien : nutzt
    Pruefung ..> Kriterien : nutzt
```

**Lesehilfe**
- Pfeil mit leerem Dreieck (`<|--`) = **erbt von**: `TedQuelle` ist eine `Quelle`
- Normaler Pfeil = **benutzt**
- **Basisklasse** = Norm: jede Quelle muss `abrufen()` + `umwandeln()` haben, jede Prüfung `gruende()`
- Der `Agent` kennt nur die Basisklassen → neue Plattform/Regel ohne Änderung am Ablauf
- Neue Quelle: `quellen/vorlage.py` kopieren, in `QUELLEN_KLASSEN` eintragen
- Neue Prüfung: Klasse von `Pruefung` ableiten, in `standard_pruefungen()` eintragen

## 3. Abgleich der Übersicht (was passiert mit einer Zeile)

```mermaid
%%{init: {"flowchart": {"curve": "linear"}}}%%
flowchart TD
    V["Verfahren aus diesem Lauf<br/>oder Zeile in der Übersicht"] --> D{"Schon in der<br/>Übersicht?"}
    D -- nein --> R1{"relevant?"}
    R1 -- ja --> NEU["unten anfügen<br/>Neu = ja, neue interne ID"]
    R1 -- nein --> NIX["nicht aufnehmen<br/>(nur im Plattform-Blatt)"]
    D -- ja --> G{"in diesem Lauf<br/>wieder gefunden?"}
    G -- "ja, relevant" --> AKT["Werte aktualisieren<br/>Status Agent = relevant"]
    G -- "ja, aussortiert" --> NMR["Status Agent =<br/>nicht mehr relevant: Grund"]
    G -- nein --> NMG["Status Agent =<br/>nicht mehr gefunden<br/>Inhalte bleiben stehen"]
```

- Spalten **Entscheidung** und **Kommentar** schreibt nur ZUFALL, der Agent fasst sie nie an
- Zeilen ohne Verfahrens-ID (von ZUFALL selbst angelegt) bleiben unberührt

## 4. Dateien und Ordner im Überblick

| Ordner | Rolle im Ablauf | Dateien |
|---|---|---|
| Hauptordner | Start | `Agent starten.bat` |
| `agent/` | Zusammenbau + Ablauf | `main.py`, `ablauf.py` |
| `agent/` | Grundlagen | `einstellungen.py`, `kriterien.py`, `modell.py`, `werte.py`, `netz.py` |
| `agent/quellen/` | Schritt 1 | `basis.py`, `ted.py`, `oeffentlichevergabe.py`, `vorlage.py` |
| `agent/pruefungen/` | Schritte 3 + 4 | `basis.py`, `dubletten.py`, `cpv.py`, `region.py`, `frist.py`, `schlagwoerter.py` |
| `agent/bericht/` | Schritt 5 | `excel_bericht.py`, `uebersicht.py`, `blaetter.py`, `excel_hilfen.py` |
| `kriterien/` | Steuerung durch ZUFALL | `*.csv` (in Excel bearbeitbar) |
| `output/` | Ergebnis | `ausschreibungen.xlsx`, `sicherungen/`, `log.txt` |
| `tests/` | Qualität | 39 Tests ohne Internet |
