"""Tests fuer die selbst erzeugten Artikel-Flaticons (Batch 2027-01-02).

Die 56 Artikel ohne eigenes Server-SVG (47 aus dem Flaticon-Batch 2027-01-01,
die 9 nie gestagten Ziele und Bregenwurst) bekamen handgebaute Flat-SVGs im
Karten-Stil (tools/generate_icons.py, Palette und Regeln siehe Modul-Header).
Die Dateien liegen in icons-staging/items/ — bewusst untracked, das sind
Deploy-Artefakte; sie werden beim naechsten Upload auf den Server genommen.

Dieser Test verdrahtet die Artikeln im Katalog auf die eigenen Dateinamen
(Step 2 der Aufloesung). Bis zum Upload degradieren sie sauber auf das
Kategorie-Icon (404-Fallback), genau wie vorher mit dem Hex.
"""
import pytest


@pytest.mark.parametrize("name,expected", [
    ("Ingwer", "ingwer.svg"),
    ("Rhabarber", "rhabarber.svg"),
    ("Spitzkohl", "spitzkohl.svg"),
    ("Heidelbeeren", "heidelbeeren.svg"),
    ("Feige", "feige.svg"),
    ("Dill", "dill.svg"),
    ("Petersilie", "petersilie.svg"),
    ("Brezeln", "brezeln.svg"),
    ("Milchreis", "milchreis.svg"),
    ("Pudding", "pudding.svg"),
    ("Calamari", "calamari.svg"),
    ("Mortadella", "mortadella.svg"),
    ("Bregenwurst", "bregenwurst.svg"),
    ("Kaviar", "kaviar.svg"),
    ("Brühe", "bruehe.svg"),
    ("Kapern", "kapern.svg"),
    ("Gewürze", "gewuerze.svg"),
    ("Cornflakes", "cornflakes.svg"),
    ("Müsli", "muesli.svg"),
    ("Müsliriegel", "muesliriegel.svg"),
    ("Grieß", "griess.svg"),
    ("Zwieback", "zwieback.svg"),
    ("Brühwürfel", "bruehwuerfel.svg"),
    ("Essiggurken", "essiggurken.svg"),
    ("Oliven", "oliven.svg"),
    ("Sauerkraut", "sauerkraut.svg"),
    ("TK-Beeren", "tkbeeren.svg"),
    ("Gemüsepfanne", "gemuesepfanne.svg"),
    ("Sekt", "sekt.svg"),
    ("Ayran", "ayran.svg"),
    ("Zahnbürste", "zahnbuerste.svg"),
    ("Biobeutel", "biobeutel.svg"),
    ("Geschirrtabs", "geschirrtabs.svg"),
    ("Spülschwamm", "spuelschwamm.svg"),
    ("Batterien", "batterien.svg"),
    ("Zahnseide", "zahnseide.svg"),
    ("Wattestäbchen", "wattestaebchen.svg"),
    ("Sonnencreme", "sonnencreme.svg"),
    ("Haarspülung", "haarspuelung.svg"),
    ("Haargel", "haargel.svg"),
    ("Rasierschaum", "rasierschaum.svg"),
    ("Vitamine", "vitamine.svg"),
    ("Backpapier", "backpapier.svg"),
    ("Glühbirne", "gluehbirne.svg"),
    ("Kerze", "kerze.svg"),
    ("Handschuhe", "handschuhe.svg"),
    ("Deo", "deo.svg"),
    ("Rasierklingen", "rasierklingen.svg"),
    ("Medikamente", "medikamente.svg"),
    ("Make-up", "makeup.svg"),
    ("Hustensaft", "hustensaft.svg"),
    ("Desinfektionsmittel", "desinfektionsmittel.svg"),
    ("Streichhölzer", "streichhoelzer.svg"),
    ("Lakritz", "lakritz.svg"),
    ("Lutscher", "lutscher.svg"),
    ("Trockenobst", "trockenobst.svg")
])
def test_catalog_article_uses_generated_svg(bk, name, expected):
    """Jeder Batch-Artikel zeigt auf sein eigenes (erzeugtes) SVG."""
    entry = next((a for a in bk._catalog["artikel"] if a["name"] == name), None)
    assert entry is not None, name + " fehlt im Katalog"
    assert entry.get("icon") == expected
