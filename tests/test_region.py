"""Tests für die Berechnung der Region (agent/region.py) und das Einlesen von standorte.csv."""
import pytest

from agent.kriterien import Kriterien, KriterienFehler, _CsvLeser
from agent.region import Kreis, Standort, berechnen, km

# Drei quadratische Test-"Kreise" in einer Reihe, je ca. 0,2 Grad breit (ca. 14 km).
# Standort liegt in der Mitte von A.


def quadrat(code, lon):
    ring = [[lon, 50.0], [lon + 0.2, 50.0], [lon + 0.2, 50.2], [lon, 50.2], [lon, 50.0]]
    return Kreis(code, f"Kreis {code}", ["2024"], [lon + 0.1, 50.1], [ring])


KREISE = [quadrat("DEA", 9.0), quadrat("DEB", 9.2), quadrat("DEC", 9.6)]
STANDORT = (50.1, 9.1)


def test_km():
    assert round(km(51.5328, 9.9352, 50.5515, 9.6762)) == 111   # Göttingen - Fulda


def test_im_radius_und_randkreis():
    # Mitte B ist ca. 14 km entfernt, Rand von C ca. 36 km, Mitte von C ca. 43 km
    zeilen = berechnen([Standort("Test", *STANDORT, 40)], KREISE)
    lage = {z["NUTS-Code"]: (z["Lage"], z["Entfernung Rand km"]) for z in zeilen}
    assert lage["DEA"] == ("im Radius", 0)
    assert lage["DEB"][0] == "im Radius"
    assert lage["DEC"][0] == "Randkreis"


def test_ohne_randkreise():
    zeilen = berechnen([Standort("Test", *STANDORT, 40, randkreise=False)], KREISE)
    assert [z["NUTS-Code"] for z in zeilen] == ["DEA", "DEB"]


def test_naechster_standort_gewinnt():
    zeilen = berechnen([Standort("Weit", 50.1, 9.0, 80), Standort("Nah", 50.1, 9.7, 80)], KREISE)
    standort = {z["NUTS-Code"]: z["Standort"] for z in zeilen}
    assert standort == {"DEA": "Weit", "DEB": "Weit", "DEC": "Nah"}


def test_radius_aendern_wirkt_sofort(tmp_path):
    """Die Region wird beim Laden der Kriterien neu berechnet, ohne Zwischenschritt."""
    from agent.einstellungen import Einstellungen
    ordner = Einstellungen().kriterien_ordner
    for datei in ordner.glob("*.csv"):
        (tmp_path / datei.name).write_bytes(datei.read_bytes())
    eng = Kriterien.laden(tmp_path)
    text = (tmp_path / "standorte.csv").read_text(encoding="utf-8-sig").replace(";70;", ";20;")
    (tmp_path / "standorte.csv").write_text(text, encoding="utf-8-sig")
    klein = Kriterien.laden(tmp_path)
    assert 0 < len(klein.region_kreise) < len(eng.region_kreise)


@pytest.mark.parametrize("zeile, meldung", [
    ("Fulda;9,6762;50,5515;70;ja", "Breitengrad.*vertauscht"),
    ("Fulda;50.55;9.67;siebzig;ja", "Radius km.*Zahl"),
    ("Fulda;50.55;9.67;70;vielleicht", "Randkreise.*ja"),
])
def test_standorte_fehler_mit_zeile(tmp_path, zeile, meldung):
    (tmp_path / "standorte.csv").write_text(
        "Standort;Breitengrad;Längengrad;Radius km;Randkreise\n" + zeile + "\n", encoding="utf-8")
    with pytest.raises(KriterienFehler, match="Zeile 2.*" + meldung):
        _CsvLeser(tmp_path).standorte()


def test_standorte_komma_und_ohne_randkreis_spalte(tmp_path):
    (tmp_path / "standorte.csv").write_text(
        "Standort;Breitengrad;Längengrad;Radius km\nFulda;50,5515;9,6762;70\n", encoding="utf-8")
    [s] = _CsvLeser(tmp_path).standorte()
    assert (s.breitengrad, s.laengengrad, s.radius_km, s.randkreise) == (50.5515, 9.6762, 70, True)


def test_kreisgrenzen_fehlen(tmp_path):
    from agent.einstellungen import Einstellungen
    with pytest.raises(KriterienFehler, match="Kreisgrenzen fehlt.*kreisgrenzen_aktualisieren"):
        Kriterien.laden(Einstellungen().kriterien_ordner, kreisgrenzen=tmp_path / "gibtsnicht.json")
