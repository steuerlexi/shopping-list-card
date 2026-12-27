"""Tests fuer das Rendering und die Zustandsverwaltung der Card.

Regressionsschutz fuer die Befunde aus dem Code Review:
  - der Kategorie-Collapse war komplett kaputt ("chevron is not defined")
  - der Suchfilter starb nach jedem Backend-Echo (der Tile-Index wurde im
    Fast-Path geleert, aber nicht neu aufgebaut)
  - die Kategorie fehlte im Fingerprint, ein Katalog-Reload gruppierte die
    Liste nicht neu
  - quantity 0 wurde zu 1 umgeschrieben
"""
import pytest

from conftest import attach_hass, make_items


# ------------------------------------------------------------------ Render

def test_card_renders_tiles(page):
    attach_hass(page)
    assert page.locator(".sl-tile:not(.sl-ghost)").count() >= 3


def test_tiles_carry_their_state_in_data_attributes(page):
    attach_hass(page)
    status = page.locator('.sl-tile[data-uid="u1"]').first.get_attribute("data-status")
    assert status == "needs_action"


def test_quantity_is_rendered(page):
    attach_hass(page)
    qty = page.locator('.sl-tile[data-uid="u2"]').first.get_attribute("data-qty")
    assert qty == "2"


# --------------------------------------------------------- Kategorie-Toggle

def test_category_collapse_works(page):
    """Der Chevron war in beiden Branches des Banner-Checks deklariert, aber
    im umgebenden Scope verwendet -> bei jedem Klick ein ReferenceError."""
    attach_hass(page)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    header = page.locator(".sl-header").first
    header.click()
    page.wait_for_timeout(300)
    assert errors == [], f"Fehler beim Klick: {errors}"
    assert header.get_attribute("aria-expanded") == "false"


def test_category_collapse_sets_the_dataset(page):
    """grid.dataset.collapsed steuert, ob dercollapsed Zustand nach einem
    Suchfilter-Roundtrip wiederhergestellt wird."""
    attach_hass(page)
    page.locator(".sl-header").first.click()
    page.wait_for_timeout(300)
    grid = page.locator(".sl-grid").first
    assert grid.get_attribute("data-collapsed") == "true"


def test_category_expand_works(page):
    attach_hass(page)
    header = page.locator(".sl-header").first
    header.click()
    page.wait_for_timeout(200)
    header.click()
    page.wait_for_timeout(200)
    assert header.get_attribute("aria-expanded") == "true"


# -------------------------------------------------------------- Suchfilter

def test_search_filter_narrows_the_tiles(page):
    attach_hass(page)
    page.evaluate(
        """() => document.getElementById('card')._filterVisible(
             document.querySelector('shopping-list-card'), 'milch')""")
    visible = page.locator('.sl-tile:not(.sl-ghost)').evaluate_all(
        "els => els.filter(e => e.style.display !== 'none').length")
    assert 0 < visible < 10


def test_search_filter_survives_a_fast_path_render(page):
    """REGRESSION: _render() leerte den Tile-Index, kehrte aber zurueck,
    ohne ihn neu aufzubauen. _filterVisible iteriert genau diesen Index -
    danach filterte die Suche nicht mehr."""
    attach_hass(page)
    # Einen Backend-Echo simulieren (gleicher Fingerprint -> Fast-Path)
    page.evaluate(
        """() => {
            const card = document.getElementById('card');
            card._items = card._items.map(i => ({...i}));
            card._fingerprint = card._fingerprintOf(card._items);
            card._lastFingerprint = card._fingerprint;
            card._render();
        }""")
    page.wait_for_timeout(300)
    # Der Index muss nach dem Fast-Path wieder gefuellt sein.
    index_len = page.evaluate(
        "() => document.getElementById('card')._tileIndex.length")
    assert index_len > 0, \
        "der Tile-Index ist nach dem Fast-Path leer - der Suchfilter waere blind"
    page.evaluate(
        """() => document.getElementById('card')._filterVisible(
             document.querySelector('shopping-list-card'), 'milch')""")
    visible = page.locator('.sl-tile:not(.sl-ghost)').evaluate_all(
        "els => els.filter(e => e.style.display !== 'none').length")
    assert 0 < visible < 10, "der Suchfilter hat den Tile-Index verloren"


def test_search_transliterates_umlauts(page):
    """'kaese' muss 'Käse' finden - die Auto-Kategorisierung normalisiert
    Umlaute ebenfalls."""
    attach_hass(page, items=[{
        "uid": "k1", "summary": "Käse", "status": "needs_action",
        "quantity": 1, "category": "Milchprodukte & Eier", "icon": "1F9C0",
        "list": "standard"}])
    page.evaluate(
        """() => document.getElementById('card')._filterVisible(
             document.querySelector('shopping-list-card'), 'kaese')""")
    visible = page.locator('.sl-tile:not(.sl-ghost)').evaluate_all(
        "els => els.filter(e => e.style.display !== 'none').length")
    assert visible == 1


# -------------------------------------------------------------- Fingerprint

def test_fingerprint_changes_with_the_category(page):
    """REGRESSION: die Kategorie war nicht Teil des Fingerprints. Ein
    Katalog-Reload verschiebt einen Artikel in eine andere Kategorie, ohne
    ein anderes Feld zu aendern - die Render-Pipeline bemerkte es nicht."""
    attach_hass(page)
    changed = page.evaluate(
        """() => {
            const card = document.getElementById('card');
            const a = card._fingerprintOf([{uid:'u1',status:'needs_action',
                summary:'Milch',quantity:1,icon:'1F95B',category:'A'}]);
            const b = card._fingerprintOf([{uid:'u1',status:'needs_action',
                summary:'Milch',quantity:1,icon:'1F95B',category:'B'}]);
            return a !== b;
        }""")
    assert changed


def test_fingerprint_is_stable_for_equal_items(page):
    attach_hass(page)
    same = page.evaluate(
        """() => {
            const card = document.getElementById('card');
            const items = [{uid:'u1',status:'needs_action',summary:'Milch',
                            quantity:1,icon:'1F95B',category:'A'}];
            return card._fingerprintOf(items) === card._fingerprintOf(items);
        }""")
    assert same


# -------------------------------------------------------------- Quantity 0

def test_quantity_zero_is_not_rewritten_to_one(page):
    """REGRESSION: 'item.quantity || 1' machte aus einer legitimen 0 eine 1.
    Das Backend erlaubt 0 ausdruecklich ('Menge leeren')."""
    attach_hass(page, items=[{
        "uid": "z1", "summary": "Null", "status": "needs_action",
        "quantity": 0, "category": "Sonstiges", "icon": "1F6D2",
        "list": "standard"}])
    qty = page.locator('.sl-tile[data-uid="z1"]').first.get_attribute("data-qty")
    assert qty == "0"


# ------------------------------------------------- v2.5.8: Toast-Lesbarkeit

def test_toast_is_readable_outside_the_card(page):
    """REGRESSION: --sl-toast-bg/--sl-toast-text wurden auf der ha-card
    gesetzt, der Toast haengt aber an document.body. Ausserhalb der Card
    sind die Variablen undefiniert -> transparenter Hintergrund, schwarze
    Schrift: der Toast war unsichtbar."""
    attach_hass(page)
    result = page.evaluate(
        """() => {
            document.getElementById('card')._showToast('Testfehler');
            const toast = [...document.body.querySelectorAll('div')]
                .find(d => d.textContent === 'Testfehler');
            if (!toast) return { found: false };
            const cs = getComputedStyle(toast);
            return { found: true, bg: cs.backgroundColor, color: cs.color };
        }""")
    assert result["found"], "Toast wurde nicht gerendert"
    assert result["bg"] not in ("rgba(0, 0, 0, 0)", "transparent"), \
        "Toast-Hintergrund ist transparent - der Toast ist unlesbar"
    # Der Text muss sich vom Hintergrund abheben (nicht schwarz auf schwarz).
    assert result["color"] != result["bg"]


# --------------------------------- v2.5.8: Suchfeld-Fokus ueberlebt Rebuild

def test_search_input_keeps_focus_across_full_rebuild(page):
    """REGRESSION: ein Backend-Echo waehrend der Suche (zweiter User fuegt
    hinzu) loeste einen Full-Render aus. Die Searchbar wird dabei komplett
    neu gebaut -> Fokus weg, auf dem Tablet klappt die Tastatur zu."""
    attach_hass(page)
    page.evaluate(
        """() => {
            window.__hass = document.getElementById('card')._hass;
            const input = document.querySelector('.sl-search input');
            input.focus();
            input.value = 'mil';
            input.setSelectionRange(3, 3);
            input.dispatchEvent(new Event('input', { bubbles: true }));
        }""")
    page.wait_for_timeout(400)
    focused_before = page.evaluate(
        "() => document.activeElement === document.querySelector('.sl-search input')")
    assert focused_before, "Setup: das Suchfeld muss fokussiert sein"
    # Backend-Echo simulieren: neuer Artikel -> neuer Fingerprint ->
    # Full-Render waehrend der Suche (der Suchfilter erzwingt den Full-Pfad).
    page.evaluate(
        """() => {
            const card = document.getElementById('card');
            const old = window.__hass;
            const st = old.states['sensor.einkaufsliste_backend'];
            const newSt = { ...st, last_changed: String(Date.now()),
                            last_updated: String(Date.now()),
                            attributes: { ...st.attributes,
                                items: [...st.attributes.items,
                                    { uid: 'u9', summary: 'Bananen',
                                      status: 'needs_action', quantity: 1,
                                      category: 'Obst & Gemüse', icon: '1F34C',
                                      list: 'standard' }] } };
            card.hass = { ...old,
                states: { ...old.states,
                          'sensor.einkaufsliste_backend': newSt } };
        }""")
    page.wait_for_timeout(600)
    result = page.evaluate(
        """() => {
            const input = document.querySelector('.sl-search input');
            return { focused: document.activeElement === input,
                     text: input ? input.value : null,
                     caret: input ? input.selectionStart : null };
        }""")
    assert result["focused"], \
        "der Full-Render hat dem Suchfeld den Fokus geraubt (Tastatur klappt zu)"
    assert result["text"] == "mil", "der Suchtext wurde nicht wiederhergestellt"
    assert result["caret"] == 3, "die Caret-Position wurde nicht wiederhergestellt"


# -------------------------------------- v2.5.8: Banner-Header tastaturfaehig

def test_banner_headers_are_keyboard_accessible(page):
    """REGRESSION: im category_banner_mode fehlten role/tabindex/
    aria-expanded am Kategorie-Header (nur der Standard-Zweig setzte sie)
    -> die Sektionen liessen sich per Tastatur nicht mehr einklappen."""
    attach_hass(page)
    # Banner-Modus + Fingerprint-Change erzwingt einen Full-Render.
    page.evaluate(
        """() => {
            const card = document.getElementById('card');
            card.setConfig({ entity: 'sensor.einkaufsliste_backend',
                             title: 'T', category_banner_mode: true });
            window.__hass = card._hass;
            const old = window.__hass;
            const st = old.states['sensor.einkaufsliste_backend'];
            const newSt = { ...st, last_changed: String(Date.now()),
                            last_updated: String(Date.now()),
                            attributes: { ...st.attributes,
                                items: [...st.attributes.items,
                                    { uid: 'u9', summary: 'Bananen',
                                      status: 'needs_action', quantity: 1,
                                      category: 'Obst & Gemüse', icon: '1F34C',
                                      list: 'standard' }] } };
            card.hass = { ...old,
                states: { ...old.states,
                          'sensor.einkaufsliste_backend': newSt } };
        }""")
    page.wait_for_timeout(600)
    headers = page.evaluate(
        """() => [...document.querySelectorAll('.sl-banner-header')].map(h => ({
            role: h.getAttribute('role'),
            tabindex: h.getAttribute('tabindex'),
            ariaExpanded: h.getAttribute('aria-expanded'),
        }))""")
    assert headers, "keine Banner-Header gerendert - Setup pruefen"
    for i, h in enumerate(headers):
        assert h["role"] == "button", f"Banner-Header {i}: role fehlt"
        assert h["tabindex"] == "0", f"Banner-Header {i}: tabindex fehlt"
        assert h["ariaExpanded"] == "true", f"Banner-Header {i}: aria-expanded fehlt"


# --------------------------- v2.5.8: negativer Animated-SVG-Cache verfaellt

def test_no_animated_negative_cache_expires(page):
    """REGRESSION: die 404-Markierung fuer animated SVGs wurde ohne TTL
    fuer immer in localStorage gespeichert. Ein spaeter hochgeladenes
    categories/animated/*.svg wurde NIE entdeckt, bis man den Key manuell
    loeschte. Der Eintrag muss nach der TTL verfallen."""
    page.evaluate(
        """() => {
            // Abgelaufener Eintrag: vor 3 Tagen markiert (TTL ist 24h).
            localStorage.setItem('slc_no_animated_v2',
                JSON.stringify({ ts: Date.now() - 3 * 24 * 3600 * 1000,
                                 keys: ['obst_gemuese'] }));
            const card = document.getElementById('card');
            card._noAnimatedSvg.clear();
            card._loadNoAnimatedSvg();
            return card._noAnimatedSvg.size;
        }""")
    expired = page.evaluate(
        "() => document.getElementById('card')._noAnimatedSvg.size")
    assert expired == 0, \
        "ein abgelaufener 404-Eintrag wurde nicht verworfen - " \
        "hochgeladene animated SVGs blieben fuer immer unsichtbar"
    # Frischer Eintrag bleibt (kein 404-Sturm bei jedem Render).
    page.evaluate(
        """() => {
            localStorage.setItem('slc_no_animated_v2',
                JSON.stringify({ ts: Date.now(), keys: ['obst_gemuese'] }));
            const card = document.getElementById('card');
            card._noAnimatedSvg.clear();
            card._loadNoAnimatedSvg();
        }""")
    fresh = page.evaluate(
        "() => document.getElementById('card')._noAnimatedSvg.has('obst_gemuese')")
    assert fresh, "ein frischer 404-Eintrag muss den Probe weiter ueberspringen"


# ----------------------------------------------------------------- Struktur

def test_custom_element_registration_is_guarded(page):
    """Eine doppelte Registrierung wuerfe NotSupportedError und verhindert
    den customCards-Eintrag - die Card verschwinde aus dem Card-Picker."""
    registered = page.evaluate(
        "() => typeof customElements.get('shopping-list-card')")
    assert registered == "function"


def test_card_size_reflects_the_content(page):
    attach_hass(page)
    size = page.evaluate("() => document.getElementById('card').getCardSize()")
    assert size >= 1


# ------------------------------------------ v2.6.0: Titel, Helfer, Editor

def test_title_is_rendered_as_a_header_when_set(page):
    """v2.6.0: `title` war dokumentiert und im Editor ein Pflichtfeld, wurde
    aber nie angezeigt."""
    attach_hass(page)  # setzt title: 'Test'
    assert page.locator("shopping-list-card .sl-title").inner_text() == "Test"


def test_no_title_renders_no_header(page):
    attach_hass(page, title=None)
    assert page.locator("shopping-list-card .sl-title").count() == 0


def test_missing_command_helper_is_reported_in_the_card(page):
    """REGRESSION (v2.6.0): Ohne den Helfer input_text.einkaufsliste_command
    kann die Karte nichts senden. Das war bisher nur beim ersten Tippen als
    kurzer Fehler-Toast sichtbar."""
    attach_hass(page, command_helper=False)
    notice = page.locator("shopping-list-card .sl-notice")
    assert notice.count() == 1
    assert "input_text.einkaufsliste_command" in notice.inner_text()


def test_no_notice_when_the_command_helper_exists(page):
    attach_hass(page)  # der Helfer gehoert zum Standard-Aufbau der Testumgebung
    assert page.locator("shopping-list-card .sl-notice").count() == 0


def test_editor_form_offers_the_documented_options(page):
    """v2.6.0: Der Editor bot nur title und entity; alles andere war nur als
    YAML einstellbar. Jedes dokumentierte einfach Option braucht ein Feld mit
    deutschem Label."""
    form = page.evaluate(
        """() => {
            const form = customElements.get('shopping-list-card').getConfigForm();
            return form.schema.map(field => ({
                name: field.name,
                required: field.required === true,
                label: form.computeLabel(field),
            }));
        }""")
    by_name = {field["name"]: field for field in form}
    # `color` bleibt absichtlich ohne Feld: Home Assistant 2026.9 zeigt sein
    # Farbfeld fuer jeden gueltigen Wert schwarz.
    for name in ("title", "entity", "list", "mirror",
                 "show_category_labels", "category_banner_mode",
                 "category_order", "probe_animated"):
        assert name in by_name, f"der Editor hat kein Feld für {name}"
        assert by_name[name]["label"], f"das Feld {name} hat kein Label"
    assert [field["name"] for field in form if field["required"]] == ["entity"], \
        "nur entity ist Pflicht - ein Pflicht-titel erzwingt eine Ueberschrift"
    # Ein Schalter zeigt den gespeicherten Wert. Die Optionen, die die Karte
    # standardmaessig einschaltet, stehen deshalb in der Startkonfiguration,
    # sonst begannen sie im Editor in der Stellung "aus".
    stub = page.evaluate(
        "() => customElements.get('shopping-list-card').getStubConfig()")
    for name in ("mirror", "show_category_labels", "probe_animated"):
        assert stub.get(name) is True, f"{name} fehlt in der Startkonfiguration"


def test_category_order_of_the_wrong_type_does_not_break_the_card(page):
    """Ein einzelner String statt einer Liste (so speichert ihn ein aelterer
    Editor) darf die Karte nicht zum Absturz bringen."""
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    attach_hass(page)
    page.evaluate(
        """() => {
            const card = document.getElementById('card');
            card.setConfig({ entity: 'sensor.einkaufsliste_backend',
                             category_order: 'milch_eier' });
            card._lastFingerprint = -1;  // vollstaendigen Neuaufbau erzwingen
            card._render();
        }""")
    page.wait_for_timeout(300)
    assert errors == [], f"die Karte bricht ab: {errors}"
    assert page.locator('.sl-tile[data-uid="u1"]').count() == 1
