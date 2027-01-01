"""Tests fuer die Icon-Aufloesung (v2.6.1): normalisierte Keys + Stem-Matching.

Regallage aus der Prod-Analyse (2027-01):
  - "Bio-Beutel" / "Bio Beutel" / "BIO-BEUTEL" erzeugten drei
    unterschiedliche Slug-Guesses und liefen ins Kategorie-Icon, obwohl
    icon_map einen Eintrag fuer "Bio-Beutel" hatte.
  - Manuelle Varianten wie "Wirsing gefroren" traf kein Exakt-Lookup; der
    Slug-Guess ("wirsing_gefroren.svg") 404ete -> Kategorie-Icon, obwohl
    "Wirsing" ein eigenes Icon hat.
  - Umlaut-/ASCII-Schreibweisen wurden pro Variante doppelt gepflegt
    (siehe ICON_MAP "kuechenrolle" / "küchenrolle").

Die Aufloesungskette selbst wird direkt gegen die Karten-Methode
_resolveItemIconFile geprueft (deterministisch, ohne Netzwerk); zusaetzlich
deckt ein Render-Test mit Request-Recording den icon_map-Override in
_renderItemIcon ab.
"""

from conftest import attach_hass


def resolve(page, summary, icon=None):
    """Direktaufruf der Karten-Icon-Aufloesung fuer einen Summary."""
    return page.evaluate(
        """([summary, icon]) => {
            const card = document.getElementById('card');
            return card._resolveItemIconFile({ summary: summary, icon: icon });
        }""",
        [summary, icon],
    )


# ------------------------------------------------- normalisierte Keys

def test_icon_map_entry_covers_spelling_variants(page):
    """Ein Eintrag deckt alle Schreibweisen ab (Trenner, Gross/Klein)."""
    attach_hass(page, items=[], icon_map={"Bio-Beutel": "muellbeutel.svg"})
    for summary in ("Bio-Beutel", "Bio Beutel", "BIO-BEUTEL",
                    "bio beutel", "Biobeutel"):
        assert resolve(page, summary) == "muellbeutel.svg", summary


def test_icon_map_umlaut_ascii_variants(page):
    """Translitterierte Umlaute matchen den Original-Schluessel.

    Die kanonische ASCII-Schreibweise ist ae (aer/-aer folgen der
    Transliteration in _translit, dem Slug-Guess und den Server-Dateien,
    z.B. schafkaese.svg) - nicht das Backend-kurzform-a.
    """
    attach_hass(page, items=[], icon_map={"Schafskäse": "kaese.svg"})
    assert resolve(page, "Schafskaese") == "kaese.svg"    # ASCII-Eingabe (ae)
    assert resolve(page, "SCHAFSKÄSE") == "kaese.svg"     # Grossschreibung
    assert resolve(page, "Schafskäse") == "kaese.svg"     # exakt (Regression)


def test_mapping_json_normalized_lookup(page):
    """mapping.json profitiert von derselben normalisierten Suche."""
    attach_hass(page, items=[])
    # Das Page-Fixture laedt mapping.json als 204/leer; wir seeden die
    # geladene Mapping-Tabelle direkt aufs Karten-Objekt. Der Zielwert
    # weicht bewusst vom Slug-Guess ab ("Wirsing-Kohl" -> Slug
    # "wirsing_kohl.svg"), damit der Test nicht versehentlich per Guess
    # besteht.
    page.evaluate("""() => {
        const card = document.getElementById('card');
        card._itemIconMapping = { "Wirsingkohl": "wirsing.svg" };
    }""")
    assert resolve(page, "Wirsing-Kohl") == "wirsing.svg"   # normalisiert
    assert resolve(page, "Wirsingkohl") == "wirsing.svg"    # exakt (Regression)


# ------------------------------------------------------- Stem-Matching

def test_stem_catches_manual_variant(page):
    """"Wirsing gefroren" erbt das Icon von "Wirsing" (Stem-Treffer)."""
    attach_hass(page, items=[], icon_map={"Wirsing": "wirsing.svg"})
    assert resolve(page, "Wirsing") == "wirsing.svg"          # exakt
    assert resolve(page, "Wirsing gefroren") == "wirsing.svg"  # Stem


def test_stem_catches_inflected_key(page):
    """Der Schluessel "Brezeln" (Stem "brezel") deckt "Brezel" ab."""
    attach_hass(page, items=[], icon_map={"Brezeln": "brezeln.svg"})
    assert resolve(page, "Brezel") == "brezeln.svg"


def test_exact_entry_beats_stem(page):
    """Ein exakter Eintrag gewinnt immer gegen einen Stem-Treffer."""
    attach_hass(page, items=[],
                icon_map={"Bergkäse": "bergkaese.svg", "Käse": "kaese.svg"})
    # Der Stem "kaes" von "Käse" ist in "Bergkäse" enthalten - der exakte
    # Eintrag "Bergkäse" muss trotzdem gewinnen.
    assert resolve(page, "Bergkäse") == "bergkaese.svg"


def test_short_summary_never_stem_matches(page):
    """Sehr kurze Summaries (<4 Zeichen) duerfen nie stem-matchen."""
    attach_hass(page, items=[], icon_map={"Wurst": "bratwurst.svg"})
    assert resolve(page, "ei") != "bratwurst.svg"
    assert resolve(page, "OS") != "bratwurst.svg"


# --------------------------------------- Render-Pfad (icon_map-Override)

def test_render_uses_normalized_icon_map_override(page):
    """Der Render-Pfad (_renderItemIcon) normalisiert den Override-Key.

    Die Ziel-Datei heisst faelschlich "testbeutel.svg": der Autocomplete-
    Bereich rendert die Katalogartikel und "Müllbeutel" laedt dabei echtes
    "muellbeutel.svg" - ein realistischer Name wuerde den Test verfaelschen.
    """
    items = [{
        "uid": "b1", "summary": "Bio Beutel", "status": "needs_action",
        "quantity": 1, "category": "Haushalt & Hygiene", "icon": "1F6CD",
        "list": "standard",
    }]
    attach_hass(page, items, icon_map={"Bio-Beutel": "testbeutel.svg"})
    perf = page.evaluate(
        "() => performance.getEntriesByType('resource').map(e => e.name)")
    joined = " ".join(perf)
    # Der Eintrag "Bio-Beutel" muss fuer "Bio Beutel" greifen ...
    assert "testbeutel.svg" in joined
    # ... statt des frueheren Slug-Guesses "bio_beutel.svg" zu laden.
    assert "bio_beutel" not in joined