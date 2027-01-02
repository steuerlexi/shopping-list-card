"""Tests fuer die katalogweite Umstellung auf eigenstaendige Artikel-Icons.

Hintergrund: Der Server hat fuer die meisten Katalogartikel eigene SVGs
(apfel.svg, milch.svg, ...), aber der Katalog verwies fast noch auf
gemeinsame OpenMoji-Hexes (1F34E fuer Apfel & Co.). Die Karten-Aufloesung
ignoriert Hex-Werte (Step 2 nimmt nur blossen Dateinamen), sodass diese
Artikel ihr eigenes SVG liegen liessen und - ausser der Slug-Guess trifft
per Zufall - das Kategorie-Icon zeigten. Bei Namen, deren Slug-Guess nicht
dem Server-Dateinamen entspricht (z.B. "TK-Gemuese" -> Guess
"tkgemuese.svg", Server-Datei "tk-gemuese.svg"), half auch der Guess nicht.

Jetzt traegt jeder dieser Artikel seinen eigenen Dateinamen im Katalog
(Step 2 der Aufloesung, explizit und unabhaengig vom Guess). Artikel, die
schon auf einen Server-Dateinamen schauten (Bratwuerstchen -> bratwurst.svg),
bleiben unangetastet.

Die Artikel ohne eigenes Server-SVG (Flaticon-Batch) sind ein separates
Thema und werden hier nicht behauptet.
"""
import pytest


@pytest.mark.parametrize("name,expected", [
    ("Apfel", "apfel.svg"),
    ("Bananen", "bananen.svg"),
    ("Birne", "birne.svg"),
    ("Kiwi", "kiwi.svg"),
    ("Orange", "orange.svg"),
    ("Trauben", "trauben.svg"),
    ("Kirschen", "kirschen.svg"),
    ("Erdbeeren", "erdbeeren.svg"),
    ("Pfirsich", "pfirsich.svg"),
    ("Zitrone", "zitrone.svg"),
    ("Melone", "melone.svg"),
    ("Ananas", "ananas.svg"),
    ("Mango", "mango.svg"),
    ("Avocado", "avocado.svg"),
    ("Tomaten", "tomaten.svg"),
    ("Gurke", "gurke.svg"),
    ("Paprika", "paprika.svg"),
    ("Karotten", "karotten.svg"),
    ("Zucchini", "zucchini.svg"),
    ("Aubergine", "aubergine.svg"),
    ("Brokkoli", "brokkoli.svg"),
    ("Spinat", "spinat.svg"),
    ("Kartoffeln", "kartoffeln.svg"),
    ("Zwiebeln", "zwiebeln.svg"),
    ("Knoblauch", "knoblauch.svg"),
    ("Pilze", "pilze.svg"),
    ("Kürbis", "kuerbis.svg"),
    ("Mais", "mais.svg"),
    ("Brot", "brot.svg"),
    ("Croissants", "croissants.svg"),
    ("Kuchen", "kuchen.svg"),
    ("Wraps", "wraps.svg"),
    ("Milch", "milch.svg"),
    ("Joghurt", "joghurt.svg"),
    ("Butter", "butter.svg"),
    ("Käse", "kaese.svg"),
    ("Eier", "eier.svg"),
    ("Hähnchen", "haehnchen.svg"),
    ("Hackfleisch", "hackfleisch.svg"),
    ("Schinken", "schinken.svg"),
    ("Fisch", "fisch.svg"),
    ("Garnelen", "garnelen.svg"),
    ("Lamm", "lamm.svg"),
    ("Tofu", "tofu.svg"),
    ("Aufschnitt", "aufschnitt.svg"),
    ("Nudeln", "nudeln.svg"),
    ("Reis", "reis.svg"),
    ("Mehl", "mehl.svg"),
    ("Zucker", "zucker.svg"),
    ("Salz", "salz.svg"),
    ("Pfeffer", "pfeffer.svg"),
    ("Olivenöl", "olivenoel.svg"),
    ("Essig", "essig.svg"),
    ("Honig", "honig.svg"),
    ("Linsen", "linsen.svg"),
    ("Ketchup", "ketchup.svg"),
    ("Chips", "chips.svg"),
    ("Tiefkühlpizza", "tiefkuehlpizza.svg"),
    ("Pommes", "pommes.svg"),
    ("Eis", "eis.svg"),
    ("TK-Gemüse", "tk-gemuese.svg"),
    ("Waffeln", "waffeln.svg"),
    ("Wasser", "wasser.svg"),
    ("Saft", "saft.svg"),
    ("Cola", "cola.svg"),
    ("Bier", "bier.svg"),
    ("Wein", "wein.svg"),
    ("Kaffee", "kaffee.svg"),
    ("Tee", "tee.svg"),
    ("Toilettenpapier", "toilettenpapier.svg"),
    ("Shampoo", "shampoo.svg"),
    ("Zahnpasta", "zahnpasta.svg"),
    ("Weichspüler", "weichspueler.svg"),
    ("Spülmittel", "spuelmittel.svg"),
    ("Waschmittel", "waschmittel.svg"),
    ("Müllbeutel", "muellbeutel.svg"),
    ("Alufolie", "alufolie.svg"),
    ("Schokolade", "schokolade.svg"),
    ("Kekse", "kekse.svg"),
    ("Nüsse", "nuesse.svg"),
    ("Wirsing", "wirsing.svg"),
    ("Putensteak", "putensteak.svg"),
    ("Schweinesteak", "schweinesteak.svg"),
])
def test_catalog_article_uses_its_dedicated_svg(bk, name, expected):
    """Jeder umgestellte Artikel zeigt auf sein eigenes SVG, nicht auf einen
    gemeinsamen OpenMoji-Hex."""
    entry = next((a for a in bk._catalog["artikel"] if a["name"] == name), None)
    assert entry is not None, name + " fehlt im Katalog"
    assert entry.get("icon") == expected


def test_bratwuerstchen_keeps_existing_server_file(bk):
    """Bratwuerstchen showte bereits auf das Server-File bratwurst.svg - die
    Umstellung darf keinen bestehenden Filename-Verweis ueberschreiben."""
    entry = next((a for a in bk._catalog["artikel"] if a["name"] == "Bratwürstchen"), None)
    assert entry is not None
    assert entry.get("icon") == "bratwurst.svg"
