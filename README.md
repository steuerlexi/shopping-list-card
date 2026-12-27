# Shopping List Card

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/release/steuerlexi/shopping-list-card.svg?style=for-the-badge)](https://github.com/steuerlexi/shopping-list-card/releases)
[![License](https://img.shields.io/github/license/steuerlexi/shopping-list-card.svg?style=for-the-badge)](LICENSE)

A Home Assistant Lovelace custom card for managing shopping lists — with a
server-side AppDaemon backend as the single source of truth.

> **v2.0+** replaces HA's native `todo` shopping-list integration with an
> AppDaemon middleware backend (`sensor.einkaufsliste_backend`). The card no
> longer talks to a `todo.*` entity directly. See
> [Migration from v1](#migration-from-v1-todo) if you are upgrading.

![Screenshot](assets/screenshot.svg)

---

## How it works

```
┌───────────────┐    commands (input_text)    ┌──────────────────────────┐
│  Lovelace     │ ─────────────────────────▶ │  AppDaemon app           │
│  Card (this)  │                            │  einkaufsliste_backend   │
│               │ ◀──── state + attributes ─ │  • persistence (JSON)    │
│  reads sensor │     (items array)          │  • auto-categorize        │
└───────────────┘                            │  • auto-dedup            │
                                             └──────────────────────────┘
```

- The **card** is a pure-JS web component (`shopping-list-card.js`). It reads the
  list from one sensor and sends every user action as a command through the
  helper `input_text.einkaufsliste_command`.
- The **backend** (`apps/einkaufsliste_backend.py`) listens to those events,
  mutates the persistent list, auto-categorizes and de-duplicates, and publishes
  the full list back onto `sensor.einkaufsliste_backend`.
- The **catalog** (`apps/artikel_katalog.json`) is the editable knowledge base:
  categories, article aliases, and icon filenames. Edit it to teach the backend
  new articles — no card edit, no HA restart needed (see
  [Katalog pflegen](#katalog-pflegen)).

---

## Features

- **Tile grid view** — responsive tiles with local SVG icons (auto-fallback when a file is missing)
- **Server-side auto-categorization** — Obst & Gemüse, Milchprodukte & Eier,
  Fleisch, Trockenwaren, Getränke, Haushalt & Hygiene, … (shared across all
  devices, persisted)
- **Server-side auto-dedup** — adding "Banane" while "Bananen" is already active
  merges into the existing item (quantity increases) instead of creating a
  duplicate
- **Search bar** with live filter
- **Long-press edit** — hold a tile to change quantity or delete it
- **Collapsible done section** („Erledigt")
- **Removes by uid** — no more "Banane"/"Bananen" confusion like the native
  `todo.remove_item` (which matches by summary string and can't delete completed
  items)
- **Fully themed** with Home Assistant CSS variables, mobile-optimized

---

## Installation

### 1. Card via HACS (recommended)

1. Open HACS → **Frontend** → **Custom repositories**
2. Add `https://github.com/steuerlexi/shopping-list-card` — Category: **Lovelace**
3. Click **Download** on the Shopping List Card entry
4. Refresh your browser cache (Ctrl+Shift+R)

### 2. Backend (AppDaemon) — required

The card is useless without the backend. The backend app lives in the `apps/`
folder of this repo.

1. Install the **AppDaemon** add-on (Settings → Apps → Add-on Store) and start it.
2. Copy these files into the AppDaemon apps directory
   (`/addon_configs/a0d7b954_appdaemon/apps/` on HA OS) — use **Studio Code
   Server** or the AppDaemon add-on's file access (the dir is not on the
   `/config` Samba share):
   - `apps/einkaufsliste_backend.py`
   - `apps/artikel_katalog.json`
3. Create the **command helper**. The card sends its commands through an
   `input_text` helper and the backend listens to it:
   Settings → Devices & services → Helpers → **+ Create helper** → **Text**,
   name it `Einkaufsliste Command` and keep the default maximum length of
   255 characters. Its entity id must be `input_text.einkaufsliste_command`
   (check under Settings → Devices & services → Entities). Without the helper
   the card shows a notice and cannot send anything.
4. Append the block from `apps/apps.yaml` to your AppDaemon `apps.yaml` (same dir):
   ```yaml
   einkaufsliste_backend:
     module: einkaufsliste_backend
     class: EinkaufslisteBackend
     # optional: override where einkaufsliste.json is stored
     # data_dir: /config/appdaemon_data/einkaufsliste
     # optional: additional lists the cards may address (multi-list).
     # "standard" is always allowed.
     # lists: [edeka, baumarkt]
   ```
5. Restart the AppDaemon add-on (Settings → Apps → AppDaemon → ⋯ → Restart).
6. Confirm in `appdaemon.log`: `Einkaufsliste backend started (N items,
   catalog …)`. The sensor `sensor.einkaufsliste_backend` now exists.

**Exclude the sensor from the recorder.** The backend publishes the whole
list into one entity attribute. Home Assistant's recorder refuses attributes
larger than 16 KB (≈ 70 items — full list incl. `added_at`/`completed_at`)
and logs a warning on **every** state change once you cross that line. The
card only ever reads live state, so no history is needed:

```yaml
# configuration.yaml
recorder:
  exclude:
    entities:
      - sensor.einkaufsliste_backend
```

### Multi-Listen

The backend accepts only list ids it knows — an unknown `list` is rejected
(and logged) and falls back to `standard`, because the command channel is
writable by every HA user and an open list id would let one user read or
wipe another user's list. To use more than the default list, list them in
apps.yaml:

```yaml
einkaufsliste_backend:
  module: einkaufsliste_backend
  class: EinkaufslisteBackend
  lists: [edeka, baumarkt]   # or a single string: lists: edeka
```

Then point cards at them:

```yaml
type: custom:shopping-list-card
entity: sensor.einkaufsliste_backend
list: edeka
```

Every card reads the same sensor but addresses its own list server-side —
adds, removes and toggles all carry the list id.

> Editing `einkaufsliste_backend.py` hot-reloads automatically (AppDaemon watches
> the apps dir). Editing `artikel_katalog.json` takes effect after a
> `einkaufsliste_reload_catalog` event or an AppDaemon restart (see
> [Katalog pflegen](#katalog-pflegen)).

### 3. Add the card to a dashboard

```yaml
type: custom:shopping-list-card
entity: sensor.einkaufsliste_backend
title: "Einkaufen"
```

---

## Configuration

| Name | Type | Default | Description |
|------|------|---------|-------------|
| `entity` | string | **required** | Must be `sensor.einkaufsliste_backend` (the AppDaemon sensor). A `todo.*` entity shows a legacy warning. |
| `title` | string | none | Card header. Leave it out or empty for no header. |
| `list` | string | `"standard"` | List key. Only lists listed in the backend's apps.yaml `lists:` option are accepted — everything else silently falls back to `standard` (see [Multi-Listen](#multi-listen)). |
| `color` | string | `"#43A047"` | Active-tile accent color (CSS color). Not in the visual editor, which in Home Assistant 2026.9 shows its colour field black for every value. |
| `icon_map` | object | `{}` | Per-summary icon override, keyed by article name (filename or URL). Takes precedence over the catalog/mapping. |
| `icon_base_url` | string | `/local/shopping-list-card` | Base path for local SVG icons (items/ and categories/ subfolders) |
| `category_icon_mode` | string | `"inline"` | Category icon source: `inline` (local SVG with built-in animated fallback), `fam`, `local`, `openmoji` |
| `category_banner_mode` | boolean | `false` | Use full-width banner images for category headers |
| `category_banner_base_url` | string | `/local/shopping-list-card/categories` | Base path for category banner PNGs |
| `show_category_labels` | boolean | `true` | Show category names on headers |
| `category_order` | array | supermarket aisle order | Override category display order |
| `mirror` | boolean | `true` | Render the "Verfügbar" backlog section under the list. `false` skips it entirely — recommended on weak clients (the kiosk tablet), where the mirror adds ~116 tiles. |
| `probe_animated` | boolean | `true` | Probe `categories/animated/{key}.svg` for category headers. Set to `false` once you know no animated variants exist — skips the initial 404 round-trips. A learned 404 expires after 24h, so a later-uploaded animated SVG is picked up automatically. |

### Example

```yaml
type: custom:shopping-list-card
entity: sensor.einkaufsliste_backend
title: "Einkaufen"
color: "#2E7D32"
category_banner_mode: true
icon_map:
  "Spezialartikel": "spezial.svg"
```

---

## Icons (v2.1.0+)

Starting with **v2.1.0** the card loads article and category icons as local SVG
files from `/config/www/shopping-list-card/`:

```
/config/www/shopping-list-card/
├── items/
│   ├── apfel.svg
│   ├── banane.svg
│   └── mapping.json
├── categories/
│   ├── obst_gemuese.svg
│   ├── brot_backwaren.svg
│   └── animated/
│       └── obst_gemuese.svg
```

- Article icons are resolved in this order: `icon_map` → backend catalog icon
  field (if it already is a filename/URL) → `items/mapping.json` → filename
  guess from the summary.
- Missing files fall back to `items/sonstiges.svg`.
- Category icons: `categories/animated/{key}.svg` is tried first, then
  `categories/{key}.svg`; if both are missing the card uses the built-in
  animated SVG fallback.
- Animated SVGs are embedded inline so CSS/SMIL animations run; static SVGs can
  be simple files.
- PNG/JPG article images are also supported, but SVG is recommended.

See [`ICONS.md`](ICONS.md) for a quick-start mapping template.

---

## Katalog pflegen

The catalog `apps/artikel_katalog.json` is the editable knowledge base. It tells
the backend which category and which icon an article belongs to, and which
spellings should be treated as the same article (aliases → auto-dedup).

You edit the JSON **on the HA server** (Studio Code Server or AppDaemon file
access), then fire a reload event — no card change, no HA restart.

### Structure

```json
{
  "version": "2026-07-30",
  "icon_format": "openmoji_hex",
  "icon_url": "https://cdn.jsdelivr.net/npm/openmoji@latest/color/svg/{hex}.svg",
  "categories": [
    {"id": "obst_gemuese", "name": "Obst & Gemüse", "icon": "1F955", "color": "#E67E22"}
  ],
  "artikel": [
    {"name": "Banane", "aliases": ["Bananen"], "category": "obst_gemuese", "icon": "1F34C"}
  ]
}
```

- `categories[].id` — internal key, referenced by `artikel[].category`
- `categories[].icon` / `color` — header icon (OpenMoji HEX) and accent color
- `artikel[].name` — canonical name (this is what the card shows)
- `artikel[].aliases` — other spellings matched case- and umlaut-insensitively
  for **both** auto-categorization and auto-dedup
- `artikel[].icon` — **OpenMoji HEX codepoint** without `0x`, e.g. `1F34C`
- `artikel[].dedup` — optional; set to `false` to opt an article out of
  auto-merge (e.g. you want two separate "Apfel" entries)

The full, authoritative icon mapping table lives in
[`ARTIKEL_ICONS.md`](ARTIKEL_ICONS.md).

### Einen neuen Artikel hinzufügen

1. Open `artikel_katalog.json` (Studio Code Server →
   `/addon_configs/a0d7b954_appdaemon/apps/artikel_katalog.json`).
2. Find the `artikel` array and add an entry:
   ```json
   {"name": "Grünkohl", "aliases": ["Grunkohl"], "category": "obst_gemuese", "icon": "1F96C"}
   ```
   - `category` must match an existing `categories[].id` (see the table in
     `ARTIKEL_ICONS.md`). Unknown categories fall back to `sonstiges`.
   - `aliases` should list plural/alternative spellings so that "Grünkohl" and
     "Grunkohl" both resolve to the same article and merge on add.
3. Save the file.
4. Reload the catalog (see [Nach dem Editieren](#nach-dem-editieren-reload)).

After the reload, adding "Grünkohl" from the card (or via the
`einkaufsliste_add` event) auto-categorizes it into **Obst & Gemüse** with the
chosen icon.

### Passendes Icon vergeben

Icons are **OpenMoji** color SVGs, referenced by their Unicode HEX codepoint
(without `0x`).

- **Find an icon:**
  1. Browse the [OpenMoji library](https://openmoji.org/library/).
  2. Pick an emoji and copy its **HEX code**, e.g. the broccoli emoji 🥦 has
     HEX `1F966`.
  3. Use that code as the `icon` value (lowercase hex is fine): `"icon": "1F966"`.
- **Verify the URL:** the icon resolves to
  `https://cdn.jsdelivr.net/npm/openmoji@latest/color/svg/<HEX>.svg` — open that
  URL in a browser to confirm the SVG exists. If it 404s, the HEX code is wrong.
- **Reference table:** [`ARTIKEL_ICONS.md`](ARTIKEL_ICONS.md) lists the HEX code
  and OpenMoji name for every article and category already in the catalog — use
  it as a quick lookup and as a style reference for new entries.
- **Per-article override without editing the catalog:** set `icon_map` in the
  card config (keyed by article name). This only changes the icon in **that one
  card instance**; editing the catalog changes it for **all** devices.

### Alte / nicht mehr gebrauchte Artikel löschen

There are two things you may want to remove — don't confuse them:

**A. Remove an article from the catalog** (so it won't be auto-categorized anymore):

1. Open `artikel_katalog.json`.
2. Find the entry in the `artikel` array, e.g.
   ```json
   {"name": "Rote Bete", "aliases": ["Rotebete"], "category": "obst_gemuese", "icon": "1F955"}
   ```
3. **Delete the whole object** (including the comma, keeping the JSON valid).
4. Save and reload (see [Nach dem Editieren](#nach-dem-editieren-reload)).

After the reload, the article is no longer recognized — if someone adds it again,
it lands in **Sonstiges** with the default shopping-cart icon `1F6D2`. Existing
items on the list that were already categorized keep their category and icon
(the reload re-categorizes against the catalog, but unknown articles keep their
last-known category/icon).

**B. Remove an article from the actual shopping list** (a one-off delete, not a
catalog change):

- In the card: **long-press the tile → Delete**. This fires
  `einkaufsliste_remove` by uid and removes it from the list (active *or*
  completed).
- Or fire the event manually (Developer Tools → **Events** → Fire Event):
  - Event type: `einkaufsliste_remove`
  - Event data: `{"uid": "<item-uid>"}`

> Never edit `einkaufsliste.json` (the persistent list) by hand — it is
> generated user data. Use the card or the events. Only `artikel_katalog.json`
> is meant for manual editing.

### Nach dem Editieren (Reload)

After changing `artikel_katalog.json`, fire a reload event so the backend picks
up the new catalog and re-categorizes all existing items:

- **Developer Tools → Events → Fire Event**
  - Event type: `einkaufsliste_reload_catalog`
  - Event data: `{}`

The `catalog_version` attribute on `sensor.einkaufsliste_backend` updates, which
also cache-busts the icons in the card.

### Manueller Weg (JSON direkt editieren) — Schritt für Schritt

For users who want the full manual path without the UI:

1. Open **Studio Code Server** (or the AppDaemon add-on's file access / SSH).
2. Open `/addon_configs/a0d7b954_appdaemon/apps/artikel_katalog.json`.
3. Edit the JSON directly — add an object to `artikel`, remove one, or change
   `icon`/`aliases`/`category`. Keep the JSON valid (trailing commas break it).
4. Save.
5. Fire `einkaufsliste_reload_catalog` (Developer Tools → Events → Fire Event,
   data `{}`) — or restart the AppDaemon add-on.
6. Hard-refresh the browser (Ctrl+Shift+R) so the card picks up new icons.

That's it — no card edit, no HA Core restart, no redeploy of the card.

---

## Commands (API)

The card sends every user action as a command through the helper
`input_text.einkaufsliste_command` (wire format below). Admins can send the
same commands as HA bus events from **Developer Tools → Events**, for testing
or scripting; the backend accepts both.

| Event | Payload | Effect |
|-------|---------|--------|
| `einkaufsliste_add` | `{summary, quantity?, list?, no_dedup?}` | Add item; auto-dedup + auto-categorize |
| `einkaufsliste_remove` | `{uid}` | Remove item by uid (active **or** completed) |
| `einkaufsliste_toggle` | `{uid}` | Flip needs_action ↔ completed |
| `einkaufsliste_update` | `{uid, summary?, quantity?, category?, icon?}` | Edit fields (long-press edit) |
| `einkaufsliste_clear_completed` | `{list?}` | Delete all completed items |
| `einkaufsliste_clear_all` | `{list?}` | Empty the (entire / given) list |
| `einkaufsliste_import` | `{from_entity?}` | One-shot migration from a native `todo` entity (default `todo.einkaufsliste`) |
| `einkaufsliste_reload_catalog` | `{}` | Reload `artikel_katalog.json` and re-categorize all items |

### Wire format on the helper

Home Assistant reports a helper value only when it changes, and limits
`input_text` to 255 characters. The card therefore writes every command in
this compact form:

```json
{"e": "add", "d": {"s": "Milch", "q": 2}, "n": "m6k2f3a11"}
```

- `e` — the event name without its `einkaufsliste_` prefix
- `d` — the payload with short field names (`s` summary, `q` quantity,
  `l` list, `u` uid, `st` status, `c` category, `i` icon); values equal to
  the default are left out
- `n` — a token that differs for every command. Without it, a command
  identical to the one still waiting in the helper (a second tap before the
  backend had cleared it) changed nothing and was not delivered.

The backend reads only `e` and `d`.

### Quick test (Developer Tools → Events)

- **Event type:** `einkaufsliste_add`
- **Event data (JSON):** `{"summary": "Bananen", "quantity": 3}`

Then check `sensor.einkaufsliste_backend` — its `items` attribute contains the
new entry, auto-categorized into **Obst & Gemüse** with icon `1F34C`. Adding
"Banane" afterwards **merges** into the existing item (quantity increases)
rather than creating a duplicate.

---

## Migration from v1 (todo)

If you are moving from the old `todo.einkaufen` / `todo.einkaufsliste` setup:

1. Install the backend (see [Installation](#2-backend-appdaemon--required)).
2. Fire the import event once (Developer Tools → Events → Fire Event):
   - Event type: `einkaufsliste_import`
   - Event data: `{"from_entity": "todo.einkaufsliste"}`
   All existing items are read via `todo.get_items`, auto-categorized, and
   written to the backend's persistent list. Re-running is safe (already-known
   uids are skipped).
3. Repoint your dashboard cards from `entity: todo.einkaufsliste` to
   `entity: sensor.einkaufsliste_backend`.
4. After verifying, disable the old `todo.einkaufsliste` entity.

---

## Tips

- Add items via voice using Assist: "Füge Milch zur Einkaufsliste hinzu" (fires
  `einkaufsliste_add` via a conversation intent).
- The whole list lives in one sensor attribute. Run
  `einkaufsliste_clear_completed` periodically to keep it tidy.
- Auto-dedup only merges into **active** items — adding "Banane" while a
  completed "Bananen" exists creates a new active item (by design, so completed
  items aren't resurrected). Clear completed items first if you want a clean
  merge target.
- After a card update via HACS, hard-refresh the browser (Ctrl+Shift+R) so the
  new `shopping-list-card.js` is loaded.

---

## Troubleshooting

- **The card reports a missing helper** (`input_text.einkaufsliste_command`):
  the card sends nothing until the helper exists. Create it (see
  [Installation](#2-backend-appdaemon--required), step 3) and reload the
  dashboard.
- **„Sensor … nicht gefunden"** in the card: the AppDaemon backend isn't
  running. Check `appdaemon.log` for import errors and restart the add-on. The
  sensor reappears once AppDaemon finishes `initialize()`.
- **Items not categorizing:** the `summary` must match an article `name` or one
  of its `aliases` (case/umlaut-insensitive). Unknown items fall back to
  **Sonstiges** with the shopping-cart icon `1F6D2`. Add the article to the
  catalog (see [Katalog pflegen](#katalog-pflegen)).
- **Dedup not merging:** the dedup matcher compares normalized singular forms;
  very short or irregular plurals may not collapse. Add an alias, or set
  `dedup: false` to force separate entries.
- **Stale tile after deleting a completed item (fixed in v2.0.1):** the card now
  also subscribes to `state_changed` events so attribute-only updates (deletes
  that don't change the active count) are picked up. A hard-refresh
  (Ctrl+Shift+R) always forces a clean rebuild.
- **Checking off an item does nothing (fixed in v2.5.7):** the backend did not
  clear the `input_text` command channel after a command, so the next command
  with the same payload produced the same entity value. Home Assistant then
  fired only `state_reported` and no `state_changed`, so AppDaemon's
  `listen_state` never ran and the command was silently dropped. The first
  click worked, the second click on the *same* item did not. Check the
  AppDaemon log for `failed to clear command input` — if it appears, the
  deployed `apps/einkaufsliste_backend.py` is older than v2.5.7.

---

## Tests

The card and the backend have an automated test suite. It runs in CI on every
push and covers the regressions from the code review (silent command loss,
stored XSS via the icon field, the broken category collapse, the search filter
losing its tile index).

```bash
python3 -m venv .venv
.venv/bin/pip install -r tests/requirements.txt
.venv/bin/python -m playwright install chromium
.venv/bin/python -m pytest tests/ -v
```

See [`tests/README.md`](tests/README.md) for the details.

---

## License

MIT
