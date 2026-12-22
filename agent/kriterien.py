"""Die fachlichen Kriterien von ZUFALL: CPV-Codes, Produkte, Standorte/Region, Ausschlüsse, Suchworte.

Sie stehen als CSV-Dateien in kriterien/ und können in Excel bearbeitet werden (kriterien/README.md).
Diese Datei liest sie ein, prüft sie und stellt sie als ein Objekt `Kriterien` bereit:

    kriterien = Kriterien.laden(Path("kriterien"))
    kriterien.cpv_codes                       # alle aktiven Codes
    kriterien.produkte_ermitteln(["60161000"])  # -> ["NSE"]

Quellen und Prüfungen bekommen dieses Objekt übergeben, statt selbst Dateien zu lesen.
"""
import csv
from dataclasses import dataclass, field
from pathlib import Path

from agent import region


class KriterienFehler(ValueError):
    """Fehler in einer Kriterien-Datei, mit Dateiname und Zeile in der Meldung."""


def cpv_passt(code, ziel):
    """CPV-Codes sind ein Baum: 60100000 umfasst alle Codes, die mit 601 beginnen.
    Die oberste Ebene sind 2 Ziffern (Abteilung): 60000000 umfasst alles mit 60,
    nicht alles mit 6 (sonst fielen z. B. 66000000 Finanzdienste darunter)."""
    stamm = ziel.rstrip("0")
    stamm = ziel[:max(len(stamm), 2)]
    return str(code).startswith(stamm)


@dataclass
class Kriterien:
    """Eingelesene Kriterien. Für Tests kann man das Objekt auch direkt erzeugen,
    z. B. Kriterien(produkte={"Landverkehr": ["60100000"]})."""

    # CPV-Codes nach ZUFALL-Produkt gruppiert, nur aktive Codes: {"Landverkehr": ["60100000", ...]}
    produkte: dict = field(default_factory=dict)
    # Je aktivem Code: Code, Bezeichnung, Zufall Produkt, Segment
    cpv_tabelle: list = field(default_factory=list)
    # Codes mit "Unterkategorien = nein" (Bereiche und Untergruppen): zählen nur, wenn genau dieser Code
    # in der Bekanntmachung steht. 60100000 holt also nicht mehr automatisch Taxi oder Busse herein.
    nur_exakt: set = field(default_factory=set)
    # Codes mit "Aktiv = nein" samt Unterkategorien: kein Treffer, außer ein genauerer Code ist aktiv
    nicht_relevant: list = field(default_factory=list)
    # Produkte mit örtlicher Eingrenzung (aktuell nur Landverkehr)
    region_produkte: list = field(default_factory=list)
    # Standorte aus standorte.csv (agent.region.Standort)
    standorte: list = field(default_factory=list)
    # Landkreise im Umkreis, bei jedem Laden neu berechnet: {"DE732": "Fulda (Fulda)", ...}
    region_kreise: dict = field(default_factory=dict)
    # Dieselben Landkreise mit allen Angaben (Lage, Entfernung ...), für das Blatt "Region" im Excel
    region_tabelle: list = field(default_factory=list)
    # Hauptcode in dieser Liste (inkl. Unterkategorien) -> aussortiert: {"60112000": "Personenverkehr"}
    ausschluss_codes: dict = field(default_factory=dict)
    # Wort im Titel -> aussortiert (klein geschrieben)
    ausschluss_woerter: list = field(default_factory=list)
    # Suchworte von ZUFALL. Werden noch NICHT zum Filtern verwendet (Rolle mit ZUFALL klären)
    suchworte: list = field(default_factory=list)

    @property
    def cpv_codes(self):
        """Alle aktiven Codes als eine Liste, für Abfragen und Filter."""
        return [code for codes in self.produkte.values() for code in codes]

    def produkt_zu_code(self, code):
        """ZUFALL-Produkt zu einem einzelnen CPV-Code, sonst None. Es zählt der GENAUESTE passende
        Eintrag aus cpv_codes.csv, auch wenn er auf "nein" steht: 60183000 (Lieferwagen, nein) zählt
        nicht, obwohl es im CPV-Baum unter 60180000 (Güterfahrzeuge, ja) liegt."""
        eintraege = [(ziel, produkt) for produkt, ziele in self.produkte.items() for ziel in ziele]
        eintraege += [(ziel, None) for ziel in self.nicht_relevant]
        passend = [(len(ziel.rstrip("0")), produkt) for ziel, produkt in eintraege
                   if (str(code) == ziel if ziel in self.nur_exakt else cpv_passt(code, ziel))]
        return max(passend, key=lambda p: p[0])[1] if passend else None   # längster Präfix = genauester Code

    def produkte_ermitteln(self, codes):
        """Alle ZUFALL-Produkte zu einer Liste von CPV-Codes. Leer heißt: kein relevanter Code dabei."""
        return sorted({p for p in map(self.produkt_zu_code, codes) if p})

    def produkt_text(self, alle_cpv):
        """'60100000, 63120000' -> 'Kontraktlogistik, Landverkehr', leer (None) ohne ZUFALL-Code."""
        codes = [c.strip() for c in str(alle_cpv or "").split(",") if c.strip()]
        return ", ".join(self.produkte_ermitteln(codes)) or None

    def ausschlussgrund(self, hauptcode):
        """Grund aus ausschluss_codes.csv, wenn der Hauptcode darunter fällt, sonst None."""
        for code, grund in self.ausschluss_codes.items():
            if cpv_passt(hauptcode, code):
                return grund
        return None

    @classmethod
    def laden(cls, ordner, kreisgrenzen=region.KREISGRENZEN):
        """Liest alle CSV-Dateien aus `ordner` und prüft sie. Fehler nennen Datei und Zeile.
        Berechnet dabei die Landkreise im Umkreis der Standorte neu (agent/region.py)."""
        leser = _CsvLeser(Path(ordner))
        regional = leser.produkte()
        produkte, cpv_tabelle, nur_exakt, nicht_relevant = leser.cpv_codes(regional)
        region_produkte = [p for p, ist_regional in regional.items() if ist_regional]
        standorte = leser.standorte()
        if region_produkte and not standorte:
            raise KriterienFehler(f"kriterien/standorte.csv: kein Standort, aber regional begrenzte Produkte "
                                  f"({', '.join(region_produkte)}) in kriterien/produkte.csv")
        region_tabelle = region_berechnen(standorte, kreisgrenzen) if standorte else []
        return cls(
            produkte=produkte,
            cpv_tabelle=cpv_tabelle,
            nur_exakt=nur_exakt,
            nicht_relevant=nicht_relevant,
            region_produkte=region_produkte,
            standorte=standorte,
            region_kreise={z["NUTS-Code"]: f"{z['Landkreis']} ({z['Standort']})" for z in region_tabelle},
            region_tabelle=region_tabelle,
            ausschluss_codes=leser.ausschluss_codes(),
            ausschluss_woerter=[w.lower() for w in leser.woerter("ausschluss_woerter.csv", "Wort")],
            suchworte=leser.woerter("suchworte.csv", "Begriff"),
        )


def region_berechnen(standorte, kreisgrenzen):
    pfad = Path(kreisgrenzen)
    if not pfad.exists():
        raise KriterienFehler(f"Datei mit den Kreisgrenzen fehlt: {pfad}. "
                              f"Neu erzeugen mit: python werkzeuge/kreisgrenzen_aktualisieren.py")
    return region.berechnen(standorte, region.kreise_laden(pfad))


class _CsvLeser:
    """Liest die einzelnen CSV-Dateien aus einem Ordner. Nur intern von Kriterien.laden() benutzt."""

    def __init__(self, ordner):
        self.ordner = ordner

    def lesen(self, name, pflichtspalten):
        """Liest eine CSV-Datei als Liste von Zeilen (dict pro Zeile).

        Verträgt, wie Excel CSV-Dateien speichert: UTF-8 (mit/ohne BOM) oder Windows-Zeichensatz,
        Trennzeichen Semikolon oder Komma. Leere Zeilen werden übersprungen."""
        pfad = self.ordner / name
        if not pfad.exists():
            raise KriterienFehler(f"Datei fehlt: kriterien/{name}")

        rohdaten = pfad.read_bytes()
        try:
            text = rohdaten.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = rohdaten.decode("cp1252")   # "CSV (Trennzeichen-getrennt)" aus deutschem Excel

        erste_zeile = text.splitlines()[0] if text.strip() else ""
        trennzeichen = ";" if erste_zeile.count(";") >= erste_zeile.count(",") else ","

        leser = csv.DictReader(text.splitlines(), delimiter=trennzeichen)
        spalten = [s.strip() for s in (leser.fieldnames or [])]
        fehlend = [s for s in pflichtspalten if s not in spalten]
        if fehlend:
            raise KriterienFehler(f"kriterien/{name}: Spalte(n) fehlen: {fehlend}. Gefunden: {spalten}")

        zeilen = []
        for nr, zeile in enumerate(leser, start=2):   # Zeile 1 = Überschrift
            zeile = {(k or "").strip(): (v or "").strip() for k, v in zeile.items()}
            if not any(zeile.values()):
                continue
            zeile["_zeile"] = nr
            zeilen.append(zeile)
        return zeilen

    def produkte(self):
        """produkte.csv -> {Produktname: regional begrenzt (True/False)}"""
        produkte = {}
        for z in self.lesen("produkte.csv", ["Zufall Produkt", "Regional begrenzt"]):
            name = z["Zufall Produkt"]
            if name in produkte:
                raise KriterienFehler(f"kriterien/produkte.csv, Zeile {z['_zeile']}: Produkt '{name}' doppelt")
            produkte[name] = ja_nein(z["Regional begrenzt"], "produkte.csv", z["_zeile"], "Regional begrenzt")
        return produkte

    def cpv_codes(self, bekannte_produkte):
        """cpv_codes.csv -> ({Produkt: [Codes]}, [dict je aktivem Code], {nur exakte Codes}, [nicht relevante Codes])"""
        produkte, tabelle, nur_exakt, nicht_relevant, gesehen = {}, [], set(), [], set()
        for z in self.lesen("cpv_codes.csv", ["Code", "Bezeichnung", "Zufall Produkt", "Aktiv"]):
            nr = z["_zeile"]
            code = cpv_normalisieren(z["Code"], "cpv_codes.csv", nr)
            if code in gesehen:
                raise KriterienFehler(f"kriterien/cpv_codes.csv, Zeile {nr}: Code {code} steht doppelt in der Liste")
            gesehen.add(code)
            if not ja_nein(z["Aktiv"], "cpv_codes.csv", nr, "Aktiv"):
                nicht_relevant.append(code)
                continue
            produkt = z["Zufall Produkt"]
            if produkt not in bekannte_produkte:
                raise KriterienFehler(
                    f"kriterien/cpv_codes.csv, Zeile {nr}: Produkt '{produkt}' gibt es nicht in kriterien/produkte.csv. "
                    f"Erlaubt: {', '.join(bekannte_produkte)}")
            # Spalte fehlt oder ist leer -> wie bisher mit Unterkategorien
            if not ja_nein(z.get("Unterkategorien") or "ja", "cpv_codes.csv", nr, "Unterkategorien"):
                nur_exakt.add(code)
            produkte.setdefault(produkt, []).append(code)
            tabelle.append({"Code": code, "Bezeichnung": z["Bezeichnung"], "Zufall Produkt": produkt,
                            "Segment": z.get("Segment", "")})
        if not tabelle:
            raise KriterienFehler("kriterien/cpv_codes.csv: kein aktiver CPV-Code")
        return produkte, tabelle, nur_exakt, nicht_relevant

    def standorte(self):
        """standorte.csv -> [region.Standort]. Komma oder Punkt als Dezimalzeichen."""
        datei, standorte = "standorte.csv", []
        for z in self.lesen(datei, ["Standort", "Breitengrad", "Längengrad", "Radius km"]):
            nr = z["_zeile"]
            if not z["Standort"]:
                raise KriterienFehler(f"kriterien/{datei}, Zeile {nr}: Name des Standorts fehlt")
            if any(s.name == z["Standort"] for s in standorte):
                raise KriterienFehler(f"kriterien/{datei}, Zeile {nr}: Standort '{z['Standort']}' doppelt")
            breite = zahl(z["Breitengrad"], datei, nr, "Breitengrad", 47, 56)    # Deutschland: ca. 47-55
            laenge = zahl(z["Längengrad"], datei, nr, "Längengrad", 5, 16)       # Deutschland: ca. 6-15
            radius = zahl(z["Radius km"], datei, nr, "Radius km", 1, 1000)
            randkreise = ja_nein(z.get("Randkreise") or "ja", datei, nr, "Randkreise")
            standorte.append(region.Standort(z["Standort"], breite, laenge, radius, randkreise))
        return standorte

    def ausschluss_codes(self):
        """ausschluss_codes.csv -> {Code: Grund}"""
        return {cpv_normalisieren(z["Code"], "ausschluss_codes.csv", z["_zeile"]): z.get("Grund") or "Ausschluss-Code"
                for z in self.lesen("ausschluss_codes.csv", ["Code"])}

    def woerter(self, name, spalte):
        return [z[spalte] for z in self.lesen(name, [spalte]) if z[spalte]]


def cpv_normalisieren(wert, datei, zeile):
    """'60100000-9' -> '60100000'. Ergänzt führende Nullen, die Excel bei Zahlen weglässt."""
    code = wert.split("-")[0].strip()
    if code.endswith(".0"):            # Excel speichert Zahlen manchmal als 60100000.0
        code = code[:-2]
    if not code.isdigit() or len(code) > 8:
        raise KriterienFehler(f"kriterien/{datei}, Zeile {zeile}: '{wert}' ist kein CPV-Code (8 Ziffern)")
    return code.zfill(8)


def zahl(wert, datei, zeile, spalte, von, bis):
    """'50,5515' oder '50.5515' -> 50.5515, mit Prüfung des Bereichs."""
    try:
        x = float(wert.replace(",", "."))
    except ValueError:
        raise KriterienFehler(f"kriterien/{datei}, Zeile {zeile}: Spalte '{spalte}' muss eine Zahl sein, "
                              f"nicht '{wert}'") from None
    if not von <= x <= bis:
        raise KriterienFehler(f"kriterien/{datei}, Zeile {zeile}: Spalte '{spalte}' = {wert} ist unplausibel "
                              f"(erwartet zwischen {von} und {bis}). Breite und Länge vertauscht?")
    return x


def ja_nein(wert, datei, zeile, spalte):
    w = wert.lower()
    if w in ("ja", "j", "x", "yes", "1", "wahr", "true"):
        return True
    if w in ("nein", "n", "", "no", "0", "falsch", "false"):
        return False
    raise KriterienFehler(f"kriterien/{datei}, Zeile {zeile}: Spalte '{spalte}' muss 'ja' oder 'nein' sein, nicht '{wert}'")
