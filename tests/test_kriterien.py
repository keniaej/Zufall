"""Tests für das Einlesen der Kriterien-Dateien (agent/kriterien.py)."""
import pytest

from agent.kriterien import Kriterien, KriterienFehler, _CsvLeser, cpv_normalisieren, cpv_passt


def test_kriterien_stimmig(kriterien):
    # Prüft nur, ob die Dateien zusammenpassen, nicht die genaue Anzahl.
    # So können die Listen in kriterien/ geändert werden, ohne dass Tests angepasst werden müssen.
    assert kriterien.cpv_codes
    assert len(set(kriterien.cpv_codes)) == len(kriterien.cpv_codes)
    if kriterien.region_produkte:
        assert kriterien.region_kreise, "Es gibt regional begrenzte Produkte, aber keine Landkreise"
        # Jeder Standort liegt selbst in einem Landkreis, der zählt
        assert {z["Standort"] for z in kriterien.region_tabelle} == {s.name for s in kriterien.standorte}
    # Ein gesuchter Code darf nicht gleichzeitig ausgeschlossen sein
    assert not set(kriterien.cpv_codes) & set(kriterien.ausschluss_codes)


def test_cpv_baum():
    assert cpv_passt("60161000", "60100000")
    assert not cpv_passt("60600000", "60100000")
    # 60000000 umfasst alles mit 60, aber nicht 66000000 (Finanzdienste)
    assert cpv_passt("60112000", "60000000")
    assert not cpv_passt("66000000", "60000000")
    assert not cpv_passt("63120000", "60000000")


def test_genauester_code_gewinnt(kriterien):
    # 60161000 ist NSE, obwohl es im CPV-Baum unter Landverkehr (60100000) liegt
    assert kriterien.produkte_ermitteln(["60161000"]) == ["NSE"]
    assert kriterien.produkte_ermitteln(["60100000"]) == ["Landverkehr"]
    # 63111000 Containerumschlag ist Seefracht, obwohl es unter 63110000 (Kontraktlogistik) liegt
    assert kriterien.produkte_ermitteln(["63111000"]) == ["Seefracht"]
    assert kriterien.produkte_ermitteln(["60181000"]) == ["Landverkehr"]
    assert kriterien.produkte_ermitteln(["66000000"]) == []


def test_bereiche_nur_exakt(kriterien):
    # Bereiche und Untergruppen zählen selbst, holen aber nichts darunter herein
    assert kriterien.produkte_ermitteln(["60000000"]) == ["Transport allgemein"]
    assert kriterien.produkte_ermitteln(["60400000"]) == ["Luftfracht"]
    for code in ("60120000", "60300000", "60440000", "63510000", "63712400", "64200000"):
        assert kriterien.produkte_ermitteln([code]) == [], code


def test_nicht_relevante_codes(kriterien):
    # 60183000 (nein) liegt unter 60180000 (ja) und zählt trotzdem nicht
    assert kriterien.produkte_ermitteln(["60183000"]) == []
    # 60161000 (ja) liegt unter 60160000 (nein) und zählt trotzdem
    assert kriterien.produkte_ermitteln(["60161000"]) == ["NSE"]
    # "nein" gilt samt Unterkategorien: 64113000 unter 64110000, 60424120 (Hubschrauber) unter 60424000
    for code in ("60160000", "60200000", "60423000", "60424120", "63121110", "64113000", "90512000", "98392000"):
        assert kriterien.produkte_ermitteln([code]) == [], code
    # Unterkategorien eines Detail-Codes mit "ja" zählen weiter
    assert kriterien.produkte_ermitteln(["64121200"]) == ["NSE"]
    # Ein relevanter Code in der Bekanntmachung reicht
    assert kriterien.produkte_ermitteln(["98392000", "63120000"]) == ["Kontraktlogistik"]


def test_kriterien_direkt_erzeugen():
    # Für Tests und Experimente ohne CSV-Dateien
    k = Kriterien(produkte={"Lager": ["63120000"]}, ausschluss_codes={"63121000": "Test"})
    assert k.cpv_codes == ["63120000"]
    assert k.produkte_ermitteln(["63122000"]) == ["Lager"]
    assert k.ausschlussgrund("63121100") == "Test"
    assert k.ausschlussgrund("63122000") is None


def test_cpv_normalisieren():
    assert cpv_normalisieren("60100000-9", "x.csv", 2) == "60100000"
    assert cpv_normalisieren("3000000", "x.csv", 2) == "03000000"   # Excel hat die 0 verschluckt
    assert cpv_normalisieren("60100000.0", "x.csv", 2) == "60100000"
    with pytest.raises(KriterienFehler):
        cpv_normalisieren("Lagerung", "x.csv", 2)


def test_excel_csv_varianten(tmp_path):
    # Deutsches Excel speichert "CSV (Trennzeichen-getrennt)" im Windows-Zeichensatz,
    # englisches Excel mit Komma. Beides muss gehen.
    (tmp_path / "a.csv").write_bytes("Wort;Hinweis\nschülerverkehr;\n\n".encode("cp1252"))
    (tmp_path / "b.csv").write_text("Wort,Hinweis\npax,\n", encoding="utf-8")
    leser = _CsvLeser(tmp_path)
    assert leser.woerter("a.csv", "Wort") == ["schülerverkehr"]
    assert leser.woerter("b.csv", "Wort") == ["pax"]


def test_unbekanntes_produkt_gibt_klare_meldung(tmp_path):
    (tmp_path / "cpv_codes.csv").write_text(
        "Code;Bezeichnung;Zufall Produkt;Aktiv\n60100000;Straße;Landverkehrr;ja\n", encoding="utf-8")
    with pytest.raises(KriterienFehler, match="Zeile 2.*Landverkehrr"):
        _CsvLeser(tmp_path).cpv_codes({"Landverkehr": True})


def test_inaktive_codes_werden_ignoriert(tmp_path):
    (tmp_path / "cpv_codes.csv").write_text(
        "Code;Bezeichnung;Zufall Produkt;Aktiv\n60100000;Straße;Landverkehr;ja\n60200000;Schiene;Landverkehr;nein\n",
        encoding="utf-8")
    produkte, _, nur_exakt, nicht_relevant = _CsvLeser(tmp_path).cpv_codes({"Landverkehr": True})
    assert produkte == {"Landverkehr": ["60100000"]}
    assert nicht_relevant == ["60200000"]
    assert nur_exakt == set()   # Spalte "Unterkategorien" fehlt -> mit Unterkategorien


def test_fehlende_datei_gibt_klare_meldung(tmp_path):
    with pytest.raises(KriterienFehler, match="Datei fehlt: kriterien/produkte.csv"):
        Kriterien.laden(tmp_path)
