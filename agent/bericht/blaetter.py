"""Blätter, die bei jedem Lauf komplett neu aufgebaut werden: je Plattform eines, "Status" und "Region".

Gemeinsame Basisklasse `NeuesBlatt`: Unterklassen liefern nur `name` und `tabelle()`,
das Schreiben und Formatieren übernimmt `schreiben()`.
"""
from abc import ABC, abstractmethod
from datetime import datetime

import pandas as pd
from openpyxl.styles import Alignment, Font

from agent.bericht.excel_hilfen import als_tabelle, blattname, spaltenbreite, zelle_formatieren, zellwert


class NeuesBlatt(ABC):
    """Ein Blatt, das bei jedem Lauf gelöscht und neu geschrieben wird."""

    @property
    @abstractmethod
    def name(self):
        """Blattname im Excel"""

    @abstractmethod
    def tabelle(self):
        """Inhalt als pandas-Tabelle"""

    def schreiben(self, wb, position):
        name = blattname(self.name)
        if name in wb.sheetnames:
            wb.remove(wb[name])
        ws = wb.create_sheet(name, position)
        tabelle = self.tabelle()
        spalten = list(tabelle.columns)
        ws.append(spalten)
        for zeile in tabelle.itertuples(index=False):
            ws.append([zellwert(w) for w in zeile])
        for nr, spalte in enumerate(spalten, start=1):
            for (zelle,) in ws.iter_rows(min_row=2, min_col=nr, max_col=nr):
                zelle_formatieren(zelle, spalte, neu_angelegt=True)
            spaltenbreite(ws, nr, str(spalte))
        for zelle in ws[1]:
            zelle.alignment = Alignment(vertical="center")
        ws.freeze_panes = "A2"
        als_tabelle(ws)
        return ws


class PlattformBlatt(NeuesBlatt):
    """Alles, was von einer Plattform abgerufen wurde, mit Spalte "Ergebnis" vorne zum Filtern."""

    def __init__(self, plattform, gesamt):
        self.plattform = plattform
        self.gesamt = gesamt

    @property
    def name(self):
        return self.plattform

    def tabelle(self):
        t = self.gesamt[self.gesamt["Plattform"] == self.plattform].sort_values("Publikation", ascending=False)
        vorne = ["Ergebnis", "Zufall Produkt"]
        return t[[s for s in vorne if s in t.columns] + [s for s in t.columns if s not in vorne]]


class StatusBlatt(NeuesBlatt):
    """Wann der Lauf war, was jede Plattform geliefert hat, was in der Übersicht passiert ist.

    Die Zahlen sind aufgeschlüsselt: Jede Zeile ist die Summe der eingerückten "davon"-Zeilen darunter.
        Abgerufen gesamt          = Dubletten (beide Arten) + verschiedene Verfahren
        verschiedene Verfahren    = relevant + aussortiert (je Grund)
        Übersicht: Zeilen         = neu + weiterhin relevant + nicht mehr relevant + nicht mehr gefunden
    """

    name = "Status"

    def __init__(self, status, gesamt, zahlen_uebersicht, seit_datum):
        self.status = status
        self.gesamt = gesamt
        self.zahlen = zahlen_uebersicht
        self.seit_datum = seit_datum

    UEBERSICHT_TEXTE = {"neu": "neu (relevant)", "aktualisiert": "weiterhin relevant (aktualisiert)",
                        "nicht mehr relevant": "nicht mehr relevant", "nicht mehr gefunden": "nicht mehr gefunden"}

    def zeilen(self):
        """-> Liste (Ebene, Punkt, Wert). Ebene 1 und 2 sind "davon"-Zeilen und werden eingerückt."""
        z = [(0, "Letzter Lauf", f"{datetime.now():%d.%m.%Y %H:%M}"),
             (0, "Bekanntmachungen ab", pd.Timestamp(self.seit_datum).strftime("%d.%m.%Y"))]
        z += [(0, f"Abruf {name}", text) for name, text in self.status.items()]

        ergebnis = self.gesamt["Ergebnis"].fillna("")
        art = ergebnis.str.extract(r"^(Dublette \([^)]*\))")[0]
        verfahren = ergebnis[art.isna()]
        z.append((0, "Abgerufen gesamt (alle Plattformen)", len(ergebnis)))
        for name in ["Dublette (andere Plattform)", "Dublette (ältere Fassung)"]:
            z.append((1, f"davon {name}", int((art == name).sum())))
        z.append((1, "davon verschiedene Verfahren (geprüft)", len(verfahren)))
        z.append((2, "davon relevant", int((verfahren == "relevant").sum())))
        aussortiert = verfahren[verfahren != "relevant"].value_counts()
        z += [(2, f"davon {grund}", int(anzahl)) for grund, anzahl in aussortiert.items()]

        z.append((0, "Übersicht: Zeilen des Agenten", sum(self.zahlen.values())))
        z += [(1, f"davon {self.UEBERSICHT_TEXTE.get(k, k)}", v) for k, v in self.zahlen.items()]
        return z

    def tabelle(self):
        return pd.DataFrame([(punkt, wert) for _, punkt, wert in self.zeilen()], columns=["Punkt", "Wert"])

    def schreiben(self, wb, position):
        """Wie bei allen Blättern, dazu "davon"-Zeilen eingerückt und Summenzeilen fett."""
        ws = super().schreiben(wb, position)
        for nr, (ebene, _, wert) in enumerate(self.zeilen(), start=2):
            ws.cell(row=nr, column=1).alignment = Alignment(indent=2 * ebene)
            if isinstance(wert, int) and ebene < 2:
                naechste = self.zeilen()[nr - 1][0] if nr - 1 < len(self.zeilen()) else 0
                if naechste > ebene:   # hat "davon"-Zeilen -> Summe
                    ws.cell(row=nr, column=1).font = Font(bold=True)
                    ws.cell(row=nr, column=2).font = Font(bold=True)
        return ws


class RegionBlatt(NeuesBlatt):
    """Die Landkreise im Umkreis der Standorte, wie zu Beginn des Laufs aus kriterien/standorte.csv
    berechnet. Zum Nachschauen, welche Kreise für Landverkehr zählen."""

    name = "Region"
    SPALTEN = ["NUTS-Code", "Landkreis", "Standort", "Lage", "Entfernung Mittelpunkt km",
               "Entfernung Rand km", "NUTS-Stand"]

    def __init__(self, region):
        self.region = region

    def tabelle(self):
        return pd.DataFrame(self.region, columns=self.SPALTEN)
