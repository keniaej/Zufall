"""Lädt die Grenzen der deutschen Landkreise von Eurostat (GISCO) und speichert sie in daten/kreisgrenzen_de.json.

Der Agent berechnet daraus bei jedem Lauf die Landkreise im Umkreis der Standorte (agent/region.py),
ohne Internet. Diese Datei hier ist nur nötig, wenn Eurostat neue Kreis-Codes (NUTS) veröffentlicht,
also etwa alle drei Jahre:
    python werkzeuge/kreisgrenzen_aktualisieren.py

Landkreise = NUTS-3-Regionen. TED und öffentlichevergabe.de geben den Leistungsort als NUTS-3-Code an.
Es werden die Stände 2021 UND 2024 gespeichert, weil Bekanntmachungen beide verwenden können.
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))   # damit agent/ gefunden wird
from agent.netz import json_abrufen  # noqa: E402
from agent.region import KREISGRENZEN  # noqa: E402

GISCO = "https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson"
JAHRE = ["2021", "2024"]
STELLEN = 4   # Nachkommastellen der Koordinaten, 4 = etwa 10 m genau


def laden(datei):
    return json_abrufen(f"{GISCO}/{datei}", timeout=300, versuche=3)["features"]


def ringe(geometrie):
    """Alle Außenringe einer Fläche (Polygon oder MultiPolygon), Koordinaten gerundet."""
    polygone = [geometrie["coordinates"]] if geometrie["type"] == "Polygon" else geometrie["coordinates"]
    return [[[round(x, STELLEN), round(y, STELLEN)] for x, y in poly[0]] for poly in polygone]


def main():
    kreise = {}   # (Code, Grenzen als Text) -> Eintrag; gleiche Grenzen in beiden Jahren nur einmal
    for jahr in JAHRE:
        print(f"Lade Kreisgrenzen {jahr} ...")
        mittelpunkte = {f["properties"]["NUTS_ID"]: f["geometry"]["coordinates"]
                        for f in laden(f"NUTS_LB_{jahr}_4326_LEVL_3.geojson")}
        for f in laden(f"NUTS_RG_01M_{jahr}_4326_LEVL_3.geojson"):
            code = f["properties"]["NUTS_ID"]
            if not code.startswith("DE"):
                continue
            r = ringe(f["geometry"])
            schluessel = (code, json.dumps(r))
            if schluessel in kreise:
                kreise[schluessel]["jahre"].append(jahr)
                continue
            lon, lat = mittelpunkte[code]
            kreise[schluessel] = {
                "code": code,
                "name": f["properties"].get("NAME_LATN") or f["properties"].get("NUTS_NAME"),
                "jahre": [jahr],
                "mitte": [round(lon, STELLEN), round(lat, STELLEN)],
                "ringe": r,
            }

    KREISGRENZEN.parent.mkdir(exist_ok=True)
    inhalt = {"quelle": "Eurostat GISCO, NUTS-3, Maßstab 1:1 Mio., " + " und ".join(JAHRE),
              "kreise": sorted(kreise.values(), key=lambda k: (k["code"], k["jahre"]))}
    KREISGRENZEN.write_text(json.dumps(inhalt, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(kreise)} Kreise gespeichert in {KREISGRENZEN.relative_to(REPO)} "
          f"({KREISGRENZEN.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
