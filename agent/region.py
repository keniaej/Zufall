"""Region: welche Landkreise liegen im Umkreis der ZUFALL-Standorte?

Wird bei JEDEM Lauf am Anfang neu berechnet (aus kriterien/standorte.csv), damit eine Änderung
an Standort, Koordinaten oder Radius sofort gilt. Ohne Internet: Die Kreisgrenzen liegen in
daten/kreisgrenzen_de.json (aktualisieren mit werkzeuge/kreisgrenzen_aktualisieren.py).

Regeln (Entscheidung ZUFALL 14.11.2026, Umsetzung Projektteam 17.11.2026):
- Luftlinie ab Ortsmitte jedes Standorts, Radius je Standort aus standorte.csv
- "im Radius":  der Mittelpunkt des Landkreises liegt im Radius
- "Randkreis":  nur ein Teil des Landkreises liegt im Radius. Zählt nur, wenn beim Standort
                "Randkreise = ja" steht ("lieber mehr als zu wenig")
- Liegt ein Landkreis bei mehreren Standorten im Umkreis, zählt der nächste.
"""
import json
import math
from dataclasses import dataclass
from pathlib import Path

KREISGRENZEN = Path(__file__).resolve().parent.parent / "daten" / "kreisgrenzen_de.json"

KM_JE_BREITENGRAD = 110.57


@dataclass
class Standort:
    name: str
    breitengrad: float
    laengengrad: float
    radius_km: float
    randkreise: bool = True


def km(lat1, lon1, lat2, lon2):
    """Luftlinie in km (Haversine-Formel, Erdradius 6371 km)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(a))


def abstand_zur_linie(lat, lon, a, b):
    """Abstand eines Punkts zu einer Grenzlinie von a nach b (Punkte als (lon, lat)), in km.
    Auf diesen kurzen Strecken reicht eine flache Näherung um den Punkt herum."""
    kx = 111.32 * math.cos(math.radians(lat))   # km pro Längengrad an dieser Breite
    ax, ay = (a[0] - lon) * kx, (a[1] - lat) * KM_JE_BREITENGRAD
    bx, by = (b[0] - lon) * kx, (b[1] - lat) * KM_JE_BREITENGRAD
    dx, dy = bx - ax, by - ay
    laenge2 = dx * dx + dy * dy
    t = 0.0 if laenge2 == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / laenge2))
    return math.hypot(ax + t * dx, ay + t * dy)


def im_polygon(lat, lon, ring):
    """Liegt der Punkt in der Fläche? (Strahl-Methode)"""
    drin = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
            drin = not drin
    return drin


class Kreis:
    """Ein Landkreis mit Grenzen und Mittelpunkt (ein Eintrag aus daten/kreisgrenzen_de.json)."""

    def __init__(self, code, name, jahre, mitte, ringe):
        self.code, self.name, self.jahre = code, name, list(jahre)
        self.mitte_lon, self.mitte_lat = mitte
        self.ringe = ringe
        punkte = [p for r in ringe for p in r]
        self.lon_min, self.lon_max = min(p[0] for p in punkte), max(p[0] for p in punkte)
        self.lat_min, self.lat_max = min(p[1] for p in punkte), max(p[1] for p in punkte)

    def abstand_rand(self, lat, lon, hoechstens):
        """0, wenn der Punkt im Kreis liegt, sonst Abstand zur nächsten Kreisgrenze in km.
        Liegt der Kreis sicher weiter weg als `hoechstens`, wird nicht genau gerechnet (schneller)."""
        kx = 111.32 * math.cos(math.radians(lat))
        dx = max(self.lon_min - lon, 0, lon - self.lon_max) * kx
        dy = max(self.lat_min - lat, 0, lat - self.lat_max) * KM_JE_BREITENGRAD
        if math.hypot(dx, dy) > hoechstens * 1.01:   # Rechteck um den Kreis liegt schon zu weit weg
            return math.inf
        if any(im_polygon(lat, lon, r) for r in self.ringe):
            return 0.0
        return min(abstand_zur_linie(lat, lon, a, b) for r in self.ringe for a, b in zip(r, r[1:]))


def kreise_laden(pfad=KREISGRENZEN):
    daten = json.loads(Path(pfad).read_text(encoding="utf-8"))
    return [Kreis(k["code"], k["name"], k["jahre"], k["mitte"], k["ringe"]) for k in daten["kreise"]]


def berechnen(standorte, kreise):
    """-> Liste der Landkreise im Umkreis, je NUTS-Code eine Zeile (dict), sortiert nach Standort und Entfernung."""
    ergebnis = {}
    for kreis in kreise:
        treffer = []
        for s in standorte:
            mitte = km(s.breitengrad, s.laengengrad, kreis.mitte_lat, kreis.mitte_lon)
            rand = kreis.abstand_rand(s.breitengrad, s.laengengrad, s.radius_km)
            im_radius = mitte <= s.radius_km
            if im_radius or (s.randkreise and rand <= s.radius_km):
                treffer.append((mitte, rand, s.name, "im Radius" if im_radius else "Randkreis"))
        if not treffer:
            continue
        mitte, rand, standort, lage = min(treffer)   # nächster Standort (nach Kreismittelpunkt)

        # Gleicher Code mit anderen Grenzen in einem anderen NUTS-Stand: zusammenfassen
        alt = ergebnis.get(kreis.code)
        jahre = sorted(set(kreis.jahre) | set(alt["NUTS-Stand"].split(", ") if alt else []))
        if alt is None or mitte < alt["Entfernung Mittelpunkt km"]:
            ergebnis[kreis.code] = {"NUTS-Code": kreis.code, "Landkreis": kreis.name, "Standort": standort,
                                    "Lage": lage, "Entfernung Mittelpunkt km": mitte, "Entfernung Rand km": rand}
        ergebnis[kreis.code]["NUTS-Stand"] = ", ".join(jahre)

    zeilen = sorted(ergebnis.values(), key=lambda z: (z["Standort"], z["Entfernung Mittelpunkt km"]))
    for z in zeilen:
        z["Entfernung Mittelpunkt km"] = round(z["Entfernung Mittelpunkt km"])
        z["Entfernung Rand km"] = round(z["Entfernung Rand km"])
    return zeilen
