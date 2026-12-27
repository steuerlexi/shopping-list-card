# Tests

Automatisierte Tests für die Karte (`shopping-list-card.js`) und das
AppDaemon-Backend (`apps/einkaufsliste_backend.py`).

## Ausführen

```bash
# Einmalig
python3 -m venv .venv
.venv/bin/pip install -r tests/requirements.txt
.venv/bin/python -m playwright install chromium

# Alle Tests
.venv/bin/python -m pytest tests/ -v

# Nur Backend / nur Card
.venv/bin/python -m pytest tests/test_backend_*.py -v
.venv/bin/python -m pytest tests/test_card_*.py -v
```

## Aufbau

| Datei | Prüft |
|---|---|
| `conftest.py` | Fixtures: `FakeBackend` (AppDaemon-Stub), `page` (Card im echten Chromium), `attach_hass`, `bk`, `shared_bk` |
| `test_backend_validation.py` | Eingabevalidierung: Icons, Listen, Mengen, Artikelnamen, Kategorien |
| `test_backend_commands.py` | Command-Kanal: Wire-Format, Input-Leerung, Idempotenz, Robustheit gegen kaputte Payloads |
| `test_card_interaction.py` | Klick-Verhalten: ein Klick = ein Befehl, Long-Press, Tastatur, Payload-Länge |
| `test_card_security.py` | Stored XSS: SVG-Sanitizer, Icon-URLs, HTML-Injection, CSS-Scoping |
| `test_card_rendering.py` | Rendering: Kategorie-Toggle, Suchfilter, Fingerprint, Quantity 0 |
| `test_live.py` | Optional: gegen eine laufende HA-Instanz (`HA_URL` + `HA_TOKEN`) |

## Warum echtes Chromium statt jsdom

Die Karte ist ein Web Component ohne Build-Schritt. Playwright lädt die
unveränderte `shopping-list-card.js` in ein echtes Chromium und prüft das
tatsächliche Verhalten: Event-Delegation, Fokus, `content-visibility`,
Shadow-DOM-Grenzen. Ein DOM-Emulator bildet das nicht ab.

## Regressionen, die diese Tests abdecken

| Test | Verhindert |
|---|---|
| `test_two_identical_commands_are_both_executed` | Der Input-Kanal wird nach jedem Befehl geleert. Sonst erzeugt der nächste identische Befehl denselben Entity-Wert, HA feuert kein `state_changed` und der Befehl geht **still** verloren (Symptom: der zweite Klick auf denselben Artikel ging nicht). |
| `test_handler_exception_still_clears_the_input` | v2.5.8: Eine Exception **im Handler** (Bug, korrupte Persistenz) uebersprang das Leeren des Kanals — derselbe Fehlermodus wie oben, nur ueber den Fehlerpfad. try/finally schliesst ihn. |
| `test_stale_command_input_is_discarded_on_startup` | v2.5.8: Ein Befehl, der waehrend eines AppDaemon-Restarts im Kanal klebte, feuert nie `listen_state` und blockiert den Kanal fuer den naechsten **identischen** Befehl. Der Startup-Discard leert den Kanal ohne Ausfuehrung. |
| `test_toast_is_readable_outside_the_card` | v2.5.8: `--sl-toast-bg` wurde auf der ha-card gesetzt, der Toast haengt aber an `document.body` — transparenter Hintergrund, unlesbarer Text. |
| `test_search_input_keeps_focus_across_full_rebuild` | v2.5.8: Ein Backend-Echo waehrend der Suche (zweites Geraet fuegt hinzu) baute die Searchbar neu — Fokus und Caret weg, auf dem Tablet klappt die Tastatur zu. |
| `test_banner_headers_are_keyboard_accessible` | v2.5.8: Im Banner-Modus fehlten role/tabindex/aria-expanded am Kategorie-Header — Sektionen waren per Tastatur nicht einklappbar. |
| `test_no_animated_negative_cache_expires` | v2.5.8: Die 404-Markierung fuer animated SVGs wurde ohne TTL **fuer immer** in localStorage gespeichert — ein spaeter hochgeladenes `categories/animated/*.svg` wurde nie entdeckt. |
| `test_call_service_uses_a_single_service_string` | AppDaemon erwartet **einen** `"<domain>/<service>"`-String. Zwei positionale Argumente werfen `not enough values to unpack`. |
| `test_malformed_payload_does_not_crash` | Ein kaputter Befehl darf den Handler nicht abbrechen — sonst bleibt der Input dirty. |
| `test_category_collapse_works` | Der Chevron war in beiden Branches des Banner-Checks deklariert, aber im umgebenden Scope verwendet → `ReferenceError` bei jedem Klick. |
| `test_search_filter_survives_a_fast_path_render` | Der Tile-Index wurde im Fast-Path geleert, aber nicht neu aufgebaut → die Suche filterte nichts mehr. |
| `test_fingerprint_changes_with_the_category` | Die Kategorie war nicht Teil des Fingerprints → ein Katalog-Reload gruppierte die Liste nicht neu. |
| `test_quantity_zero_is_not_rewritten_to_one` | `item.quantity || 1` machte aus einer legitimen 0 eine 1. |
| `test_svg_parser_strips_event_handlers` | Gespeichertes XSS über das Backend-Feld `icon`. |
| `test_stylesheet_is_scoped_to_the_host` | Die Klassen der Karte formten andere Custom Cards um. |
| `test_payload_fits_the_input_text_limit` | HA verwirft Werte über 255 Zeichen **stillschweigend** — der Artikel ginge verloren. |
| `test_commands_with_different_tokens_arrive_before_the_clear_does` | v2.6.0: Das Leeren des Kanals kommt erst nach dem Handler. Ein identischer Befehl, der vorher geschrieben wird, ändert den Wert nicht und geht **still** verloren. Der Token (`n`) macht jeden Befehl zu einer Änderung. |
| `test_identical_commands_sent_back_to_back_differ` | v2.6.0: Die Karte schickte für zwei schnelle Tipps auf dieselbe Kachel zweimal denselben String. |
| `test_dialog_quantity_taps_add_up_and_are_sent_once` | v2.6.0: Die Mengen-Buttons rechneten mit einer vom Backend noch nicht bestätigten Menge. Der Dialog zeigte +7, das Backend endete bei +2. |
| `test_dialog_sends_the_quantity_when_it_closes_early` | v2.6.0: Ein Tippen kurz vor dem Schließen ging verloren. |
| `test_missing_command_helper_is_reported_in_the_card` | v2.6.0: Ein fehlender Helfer `input_text.einkaufsliste_command` war nur beim ersten Tippen als Fehler-Toast sichtbar. |
| `test_title_is_rendered_as_a_header_when_set` | v2.6.0: `title` war dokumentiert und im Editor ein Pflichtfeld, wurde aber nie angezeigt. |

## Live-Test

`tests/test_live.py` läuft nur mit gesetzten Umgebungsvariablen und wird
sonst übersprungen:

```bash
HA_URL=http://192.168.1.147:8123 \
HA_TOKEN=<Long-Lived-Access-Token> \
    .venv/bin/python -m pytest tests/test_live.py -v
```

Der Test schickt echte Toggle-Befehle und prüft, dass jeder einzelne
ankommt. Er stellt den Ausgangszustand wieder her.
