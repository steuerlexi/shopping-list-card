"""Tests fuer v2.6.2: idempotenter Toggle + robustere Lookup-Keys.

P1 (Toggle-Idempotenz): Das Backend unterstuetzt einen expliziten Zielstatus
(``status``), macht den Befehl damit idempotent (ein Replay setzt denselben
Status, statt ihn zurueck zu flippen - siehe test_backend_commands.py).
Die Karte sendete aber nur ``{uid}``: zwei schnelle Tipps (oder zwei
Geraete) vor dem Backend-Echo flippten den Artikel zurueck. Die Karte muss
den Zielstatus explizit mitschicken.

P2.1 (Lookup-Haertung): ``_normLookup`` las ``map[summary]`` direkt - bei
Artikeln wie "constructor" oder "__proto__" gabe das geerbte Object-Mitglied
zurueck (truthy!) statt null. Nur eigene Eigenschaften zaehlen.
"""
import json

from conftest import attach_hass, sent_commands


def _toggle_payloads(page):
    """Die JSON-Payloads aller gesendeten Toggle-Befehle."""
    return [json.loads(c["value"]) for c in sent_commands(page, "toggle")]


# ------------------------------------------- P1: Zielstatus im Toggle

def test_toggle_needs_action_sends_target_completed(page):
    """Klick auf einen aktiven Artikel: der Befehl traegt st=completed."""
    attach_hass(page)
    page.locator('.sl-tile[data-uid="u1"]').first.click()
    page.wait_for_timeout(300)
    payloads = _toggle_payloads(page)
    assert len(payloads) == 1
    assert payloads[0]["d"].get("st") == "completed", \
        f"Toggle ohne Zielstatus ist nicht idempotent: {payloads[0]}"


def test_toggle_completed_sends_target_needs_action(page):
    """Klick auf einen erledigten Artikel (Mirror-Kachel): st=needs_action.

    Der Artikel ist im Katalog, deshalb landet er als echte (erledigte)
    Kachel im Mirror-Bereich - Klick nimmt ihn zurueck auf die Liste.
    """
    items = [{
        "uid": "u1", "summary": "Milch", "status": "completed",
        "quantity": 1, "category": "Milchprodukte & Eier", "icon": "1F95B",
        "list": "standard",
    }]
    attach_hass(page, items=items, state="0")
    page.locator('.sl-tile[data-uid="u1"]').first.click()
    page.wait_for_timeout(300)
    payloads = _toggle_payloads(page)
    assert len(payloads) == 1
    assert payloads[0]["d"].get("st") == "needs_action", \
        f"Toggle ohne Zielstatus ist nicht idempotent: {payloads[0]}"


def test_rapid_double_tap_sends_same_target_status(page):
    """Zwei schnelle Tipps = zwei Befehle mit DEMSELBEN Zielstatus.

    Das ist der eigentliche Bug-Fix: vor dem Backend-Echo kennt die Karte
    den neuen Status nicht, sendet also beide Male 'completed'. Das Backend
    wendet den Befehl idempotent an - der Artikel flippt nicht zurueck.
    (Die Tokens unterscheiden die Strings, damit HA beide zustellt.)
    """
    attach_hass(page)
    tile = page.locator('.sl-tile[data-uid="u1"]').first
    tile.click()
    tile.click()
    page.wait_for_timeout(300)
    payloads = _toggle_payloads(page)
    assert len(payloads) == 2, f"erwartet 2 Toggles, erhalten {len(payloads)}"
    statuses = [p["d"].get("st") for p in payloads]
    assert statuses == ["completed", "completed"], \
        f"beide Tipps muessen denselben Zielstatus tragen: {statuses}"
    # Die Strings selbst muessen unterschiedlich sein (HA-Verwerpfschutz,
    # v2.6.0) - das ist bereits durch test_identical_commands... abgedeckt,
    # hier nur als Sicherheitsnetz fuer den zusaetzlichen Status-Value.
    raw = [c["value"] for c in sent_commands(page, "toggle")]
    assert raw[0] != raw[1]


def test_toggle_payload_still_fits_limit(page):
    """Der zusaetzliche Status-Value darf das 255-Zeichen-Limit nicht
    sprengen (regression guard fuer den zusaetzlichen Feld-Wert)."""
    attach_hass(page)
    page.locator('.sl-tile[data-uid="u1"]').first.click()
    page.wait_for_timeout(300)
    for call in sent_commands(page, "toggle"):
        assert len(call.get("value") or "") <= 255


# ------------------------------------- P2.1: eigene Props-only im Lookup

def test_norm_lookup_ignores_inherited_properties(page):
    """_normLookup darf keine geerbten Object-Mitglieder zurueckgeben.

    'constructor', 'toString', '__proto__' sind auf jedem Plain-Object
    vorhanden (truthy!) - ein Artikel mit genau diesem Namen darf kein
    geerbtes Object-Mitglied als Icon-Wert zurueckhalten.
    """
    attach_hass(page, items=[])
    result = page.evaluate("""() => {
        const c = document.getElementById('card');
        return {
            constructor: c._normLookup({}, 'constructor'),
            toString: c._normLookup({}, 'toString'),
            proto: c._normLookup({}, '__proto__'),
            hasOwnProperty: c._normLookup({}, 'hasOwnProperty'),
        };
    }""")
    for key, val in result.items():
        assert val is None, \
            f"_normLookup gab für '{key}' {val!r} zurück (erwartet None)"


def test_norm_lookup_own_and_normalized_keys_still_work(page):
    """Regressions-Guard: der Fix duerfte normale Lookups nicht kaputten
    (exakter Key, lowercased Key, normalisierter Key - alles v2.6.1)."""
    attach_hass(page, items=[],
                icon_map={"Bio-Beutel": "muellbeutel.svg"})
    result = page.evaluate("""() => {
        const c = document.getElementById('card');
        const map = c.config.icon_map;
        return {
            exact: c._normLookup(map, 'Bio-Beutel'),
            lower: c._normLookup(map, 'bio-beutel'),
            normalized: c._normLookup(map, 'BIO BEUTEL'),
            miss: c._normLookup(map, 'Esel'),
        };
    }""")
    assert result["exact"] == "muellbeutel.svg"
    assert result["lower"] == "muellbeutel.svg"
    assert result["normalized"] == "muellbeutel.svg"
    assert result["miss"] is None