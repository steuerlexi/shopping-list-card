"""Tests fuer das dedizierte Salami-Icon (salami.svg).

Hintergrund (Prod-Analyse 2027-01):
  Der Katalog-Eintrag "Salami" fuehrte den OpenMoji-Hex 1F953 (Bacon). Die
  Karten-Icon-Aufloesung akzeptiert im Backend-Icon-Feld (Step 2) nur
  blossen Dateinamen, der Hex-Wert wurde also ignoriert und Salami fiel
  auf das Kategorie-Icon (fleisch_fisch) zurueck - obwohl check_icons.py
  salami.svg bereits als Ziel definiert.

Verdrahtung (Prezedenz: Bratwuerstchen -> bratwurst.svg):
  - apps/artikel_katalog.json: Salami.icon = "salami.svg"
  - icons-staging/items/salami.svg: die eigentliche Datei. Sie liegt
    bewusst NICHT in git (/icons-staging/items/ ist ignoret — wie alle
    Flaticon-/Staging-Dateien ein Deploy-Artefakt) und wird beim Upload
    auf den Server mitgenommen. Ihre Sauberkeit garantiert die
    Karten-Sanitizer-Testsuite (test_card_security.py), nicht ein
    Repo-Test — ein Test, der ignorete Dateien liest, waere auf CI rot.
"""
import re

from conftest import attach_hass

# Ein Katalog-Icon ist entweder ein OpenMoji-Hex (4-6 Zeichen) oder ein
# blosser Dateiname - nie eine URL oder ein Pfad.
CATALOG_ICON_RE = re.compile(r"^([0-9A-Fa-f]{4,6}|[\w.-]+\.(svg|png|jpg|jpeg))$")


def _resolve(page, summary, icon=None):
    """Direktaufruf der Karten-Icon-Aufloesung fuer einen Summary."""
    return page.evaluate(
        """([summary, icon]) => {
            const card = document.getElementById('card');
            return card._resolveItemIconFile({ summary: summary, icon: icon });
        }""",
        [summary, icon],
    )


def _salami_entry(bk):
    for art in bk._catalog.get("artikel", []):
        if art.get("name") == "Salami":
            return art
    return None


# --------------------------------------------------------------------- Katalog

def test_catalog_salami_points_at_dedicated_svg(bk):
    """REGRESSION: Salami fuehrte den Hex 1F953 (Bacon). Die Karten-
    Aufloesung ignoriert Hex-Werte, das dedizierte salami.svg wurde nie
    geladen - jetzt zeigt der Katalog auf die lokale Datei."""
    entry = _salami_entry(bk)
    assert entry is not None, "Salami fehlt im Katalog"
    assert entry.get("icon") == "salami.svg"


def test_backend_attachs_salami_svg_on_add(bk):
    """End-to-End: Ein 'Salami'-Add haengt den Katalog-Dateinamen als
    Icon-Feld an das Item (die Karte liest es in Step 2 der Aufloesung)."""
    bk.command_json({"e": "add", "d": {"s": "Salami"}})
    items = [i for i in bk._items if i["summary"] == "Salami"]
    assert len(items) == 1
    assert items[0]["icon"] == "salami.svg"


def test_catalog_icons_are_hex_or_bare_filename(bk):
    """Alle Katalog-Icon-Werte sind OpenMoji-Hex oder blosser Dateiname -
    nie URL/Pfad (Stored-XSS-Invariante: die Karte inline-t Backend-Icons
    als SVG)."""
    for art in bk._catalog.get("artikel", []):
        icon = art.get("icon")
        assert icon is None or CATALOG_ICON_RE.match(str(icon)), \
            "ungueltiger Icon-Wert %r fuer %r" % (icon, art.get("name"))


# --------------------------------------------------------- Karten-Aufloesung

def test_card_uses_backend_filename_for_salami(page):
    """Der Katalog-Wert 'salami.svg' wird als blosser Dateiname direkt
    uebernommen (Aufloesung Step 2)."""
    attach_hass(page, items=[])
    assert _resolve(page, "Salami", "salami.svg") == "salami.svg"


def test_card_slug_guess_covers_salami(page):
    """Selbst mit dem alten Hex 1F953 im Item faellt die Aufloesung auf
    den Slug-Guess 'salami.svg' zurueck (Step 6): der Hex wird ignoriert,
    der Guess trifft die deployte Datei."""
    attach_hass(page, items=[])
    assert _resolve(page, "Salami", "1F953") == "salami.svg"