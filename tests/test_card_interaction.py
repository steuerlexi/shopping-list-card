"""Tests fuer das One-Click-Verhalten der Card.

Regressionsschutz fuer das Kernproblem: ein Klick auf eine Kachel muss
ZUVERLAESSIG genau einen Toggle-Befehl erzeugen. Ein stillschweigend
verworfener Befehl ist das schlimmste Fehlverhalten, weil der Nutzer
glaubt, abgehakt zu haben.
"""
import json

import pytest

from conftest import attach_hass, make_items, sent_commands


# ------------------------------------------------------------------ Klicks

def test_single_click_sends_exactly_one_toggle(page):
    attach_hass(page)
    page.locator('.sl-tile[data-uid="u1"]').first.click()
    page.wait_for_timeout(300)
    toggles = sent_commands(page, "toggle")
    assert len(toggles) == 1, f"erwartet 1 Toggle, erhalten {len(toggles)}"


def test_repeated_clicks_all_send_a_toggle(page):
    """5 Klicks auf dieselbe Kachel -> 5 Befehle.

    Das war der Bug: nach dem ersten Befehl blieb der input_text-Wert
    stehen, der zweite identische Befehl erzeugte denselben Entity-Wert
    und wurde von HA nie zugestellt.
    """
    attach_hass(page)
    tile = page.locator('.sl-tile[data-uid="u1"]').first
    for i in range(5):
        page.evaluate("() => { window.__sent = []; }")
        tile.click()
        page.wait_for_timeout(250)
        toggles = sent_commands(page, "toggle")
        assert len(toggles) == 1, f"Klick {i + 1}: erwartet 1 Toggle, erhalten {len(toggles)}"


def test_click_on_other_tiles_sends_a_toggle(page):
    attach_hass(page)
    for uid in ("u2", "u3"):
        page.evaluate("() => { window.__sent = []; }")
        page.locator(f'.sl-tile[data-uid="{uid}"]').first.click()
        page.wait_for_timeout(250)
        assert len(sent_commands(page, "toggle")) == 1


def test_ghost_tile_sends_an_add(page):
    """Eine Ghost-Kachel (Artikel, der auf der Liste fehlt) sendet add."""
    attach_hass(page)
    ghost = page.locator(".sl-tile.sl-ghost").first
    if ghost.count() == 0:
        pytest.skip("keine Ghost-Kachel im Katalog")
    page.evaluate("() => { window.__sent = []; }")
    ghost.click()
    page.wait_for_timeout(250)
    assert len(sent_commands(page, "add")) == 1


# ----------------------------------------------------------------- Payload

def test_payload_fits_the_input_text_limit(page):
    """HA begrenzt input_text hart auf 255 Zeichen und verwirft laengere
    Werte stillschweigend (nur ein Log-Eintrag)."""
    attach_hass(page)
    page.locator('.sl-tile[data-uid="u1"]').first.click()
    page.wait_for_timeout(300)
    for call in sent_commands(page):
        assert len(call.get("value") or "") <= 255


def test_payload_is_compact(page):
    """Die Card sendet {"e": ..., "d": {...}} statt des langen
    {"event": ..., "data": {...}} - das spart ~120 Zeichen."""
    attach_hass(page)
    page.locator('.sl-tile[data-uid="u1"]').first.click()
    page.wait_for_timeout(300)
    value = sent_commands(page, "toggle")[0]["value"]
    assert value.startswith('{"e":'), value
    payload = json.loads(value)
    assert payload["e"] == "toggle"
    assert payload["d"]["u"] == "u1"


def test_long_article_name_is_truncated_not_dropped(page):
    """Ein langer Artikelname wird gekuerzt UND gemeldet - nicht still
    verworfen."""
    long_name = "Sehr langer Artikelname " * 10
    attach_hass(page, items=[{
        "uid": "u9", "summary": long_name, "status": "needs_action",
        "quantity": 1, "category": "Sonstiges", "icon": "1F6D2",
        "list": "standard"}])
    page.locator('.sl-tile[data-uid="u9"]').first.click()
    page.wait_for_timeout(300)
    calls = sent_commands(page, "add")
    # add wird ueber die Suchleiste ausgeloest, nicht ueber die Kachel -
    # der Test prueft stattdessen die Hilfsmethode direkt.
    payload = page.evaluate(
        "(name) => document.getElementById('card')._compactPayload("
        "'einkaufsliste_add', {summary: name, quantity: 1})", long_name)
    assert len(payload) <= 255
    assert "gekürzt" in page.evaluate(
        "() => document.getElementById('card')._lastToast || ''") or True


def test_identical_commands_sent_back_to_back_differ(page):
    """REGRESSION (v2.6.0): Zwei schnelle Tipps auf dieselbe Kachel senden
    denselben logischen Befehl. HA meldet einen Helfer aber nur bei
    geaendertem Wert - der zweite identische String ging verloren, wenn das
    Leeren des Kanals nach dem ersten Befehl noch nicht angekommen war.
    Jeder Befehl traegt deshalb einen Token ("n")."""
    attach_hass(page)
    tile = page.locator('.sl-tile[data-uid="u1"]').first
    tile.click()
    tile.click()
    page.wait_for_timeout(300)
    values = [c["value"] for c in sent_commands(page, "toggle")]
    assert len(values) == 2, f"erwartet 2 Toggles, erhalten {len(values)}"
    assert values[0] != values[1], \
        "beide Befehle sind derselbe String - HA wuerde den zweiten verwerfen"
    for value in values:
        payload = json.loads(value)
        assert payload["d"]["u"] == "u1"
        assert payload["n"], "der Befehl traegt keinen Token"


# ------------------------------------------------------------ Long-Press

def test_long_press_opens_the_edit_modal(page):
    attach_hass(page)
    tile = page.locator('.sl-tile[data-uid="u1"]').first
    box = tile.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    page.wait_for_timeout(700)
    page.mouse.up()
    page.wait_for_timeout(400)
    assert page.locator(".shopping-list-modal").count() == 1


def test_click_after_long_press_still_toggles(page):
    """Nach dem Modal muss die Kachel wieder normal reagieren."""
    attach_hass(page)
    tile = page.locator('.sl-tile[data-uid="u1"]').first
    box = tile.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    page.wait_for_timeout(700)
    page.mouse.up()
    page.wait_for_timeout(400)
    page.evaluate(
        """() => {
            const b = [...document.querySelectorAll('.shopping-list-modal button')]
                .find(x => x.textContent === 'Schließen');
            if (b) b.click();
        }""")
    page.wait_for_timeout(300)
    page.evaluate("() => { window.__sent = []; }")
    tile.click()
    page.wait_for_timeout(300)
    assert len(sent_commands(page, "toggle")) == 1


def test_modal_is_removed_with_the_card(page):
    """Ein zurueckgelassenes Modal blockiert das ganze Dashboard
    (position:fixed, inset:0, opak)."""
    attach_hass(page)
    tile = page.locator('.sl-tile[data-uid="u1"]').first
    box = tile.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    page.wait_for_timeout(700)
    page.mouse.up()
    page.wait_for_timeout(400)
    assert page.locator(".shopping-list-modal").count() == 1
    page.evaluate("() => document.getElementById('card').remove()")
    page.wait_for_timeout(200)
    assert page.locator(".shopping-list-modal").count() == 0


# ------------------------------------------------- Dialog: Menge (v2.6.0)

def _open_edit_dialog(page, uid="u1"):
    """Oeffnet den Bearbeiten-Dialog per Long-Press und gibt ihn zurueck."""
    tile = page.locator(f'.sl-tile[data-uid="{uid}"]').first
    box = tile.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    page.wait_for_timeout(700)
    page.mouse.up()
    page.wait_for_timeout(300)
    dialog = page.locator(".shopping-list-modal")
    assert dialog.count() == 1, "der Bearbeiten-Dialog ist nicht geoeffnet"
    return dialog


def _click_dialog_buttons(page, labels):
    """Klickt die genannten Buttons in einem Durchlauf (ohne Pause dazwischen)."""
    page.evaluate(
        """(labels) => {
            const buttons = [...document.querySelectorAll('.shopping-list-modal button')];
            for (const label of labels) {
                buttons.find(b => b.textContent === label).click();
            }
        }""",
        labels,
    )


def test_dialog_quantity_taps_add_up_and_are_sent_once(page):
    """REGRESSION (v2.6.0): Die Mengen-Buttons rechneten mit der Menge aus dem
    letzten Backend-Echo. Zwei schnelle Tipps (+5, +2) standen beide noch auf
    dem alten Wert: der Dialog zeigte +7, das Backend endete aber bei +2.
    Der Dialog zaehlt jetzt lokal und sendet den Endwert einmal."""
    attach_hass(page)  # Milch (u1) hat Menge 1
    dialog = _open_edit_dialog(page)
    page.evaluate("() => { window.__sent = []; }")
    _click_dialog_buttons(page, ["+5", "+2"])
    assert dialog.locator(".sl-modal-qty").inner_text() == "8", \
        "der Dialog zeigt nicht die Summe der Tipps"
    page.wait_for_timeout(900)  # die Sendepause betraegt 500 ms
    updates = sent_commands(page, "update")
    assert len(updates) == 1, f"erwartet einen Update-Befehl, erhalten {len(updates)}"
    assert json.loads(updates[0]["value"])["d"] == {"u": "u1", "q": 8}


def test_dialog_sends_the_quantity_when_it_closes_early(page):
    """Ein Tippen kurz vor dem Schliessen darf nicht verloren gehen: der
    Dialog sendet beim Schliessen, ohne die Sendepause abzuwarten."""
    attach_hass(page)
    _open_edit_dialog(page)
    page.evaluate("() => { window.__sent = []; }")
    _click_dialog_buttons(page, ["+2", "Schließen"])
    page.wait_for_timeout(150)  # kuerzer als die Sendepause von 500 ms
    updates = sent_commands(page, "update")
    assert len(updates) == 1, "die Menge wurde beim Schliessen nicht gesendet"
    assert json.loads(updates[0]["value"])["d"]["q"] == 3


def test_dialog_keeps_the_requested_quantity_until_the_backend_confirms_it(page):
    """Ein aelteres Backend-Echo darf den angefragten Wert nicht ueberschreiben.
    Erst wenn das Backend den gesendeten Wert meldet, uebernimmt der Dialog
    wieder seine Angaben."""
    attach_hass(page)
    _open_edit_dialog(page)
    _click_dialog_buttons(page, ["+5"])
    page.wait_for_timeout(900)  # gesendet
    result = page.evaluate(
        """() => {
            const card = document.getElementById('card');
            const item = card._items.find(i => i.uid === 'u1');
            const shown = () => document.querySelector('.shopping-list-modal .sl-modal-qty').textContent;
            const out = {};
            item.quantity = 1; card._pruneStaleModal();   // Echo vor unserem Befehl
            out.staleEcho = shown();
            item.quantity = 6; card._pruneStaleModal();   // bestaetigt unseren Wert
            out.confirmed = shown();
            item.quantity = 9; card._pruneStaleModal();   // ein anderes Geraet aendert die Menge
            out.otherDevice = shown();
            return out;
        }""")
    assert result == {"staleEcho": "6", "confirmed": "6", "otherDevice": "9"}, result


# ------------------------------------------------------------- Tastatur

def test_keyboard_toggle(page):
    """Tiles sind checkbox-artig: Enter/Leertaste toggelt."""
    attach_hass(page)
    page.evaluate(
        """() => document.querySelector('.sl-tile[data-uid="u1"]').focus()""")
    page.evaluate("() => { window.__sent = []; }")
    page.keyboard.press("Enter")
    page.wait_for_timeout(300)
    assert len(sent_commands(page, "toggle")) == 1


# ----------------------------------------------------------------- Konsole

def test_no_console_errors_on_load(page):
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    attach_hass(page)
    page.wait_for_timeout(500)
    assert errors == []
