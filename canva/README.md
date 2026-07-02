# Canva tearsheet update pipeline

Updates the "PM Tearsheet" Canva design(s) — one persistent design per
strategy — from the same `data/*.yaml` files used by the HTML/PDF
generator. Covers: strategy name, factsheet date, strategy overview,
inception, AUM, fees, minimum investment, prime broker, monthly returns
(table + both charts), performance characteristics, commentary, and the
PM profile.

## Why this isn't a single standalone script

Canva's MCP tools in this environment are only reachable from inside a
Claude Code session with the Canva connector authenticated — there's no
API token a plain `python update.py` could use on its own. So the work
splits in two:

- **Deterministic part** (`apply_update.py`, runs locally, no network):
  merges `data/_defaults.yaml` + `data/<strategy>.yaml`, matches each
  field to its element on the Canva page, and renders the two charts to
  PNG. Output is a `canva/plans/<strategy>_plan.json` — an exact list of
  `replace_text` operations plus chart file paths.
- **Applying the plan** (done by Claude, inside a session): push the
  chart PNGs to GitHub (for a public URL Canva can fetch), upload them
  as Canva assets, then run the plan's operations via
  `start-editing-transaction` → `perform-editing-operations` →
  `commit-editing-transaction`.

## Why fields are matched by position, not element_id

Canva assigns a **new** element_id to every element whenever a design is
copied. Since there's one persistent design per strategy (5 copies of
the same template), element_ids differ across them — but the layout
coordinates (top/left) are identical. `canva/layout_map.py` matches
fields by position for exactly that reason.

## Monthly update (existing strategy)

1. Update `data/<strategy>.yaml` with the month's numbers (returns, PM
   commentary, performance characteristics, etc.) and, if changed,
   `data/_defaults.yaml`'s `factsheet_month` / `fund_terms`.
2. In a Claude Code session with Canva connected, fetch the design's
   current layout (read-only):
   ```
   start-editing-transaction(design_id=<from canva/designs.json>)
   ```
   Save the returned `richtexts`/`fills`/`pages` to a JSON file, then
   `cancel-editing-transaction` (no changes made yet).
3. Run the plan builder:
   ```
   python canva/apply_update.py <strategy> --richtexts <that JSON file>
   ```
   This writes `canva/charts/<strategy>_growth.png`,
   `canva/charts/<strategy>_riskreturn.png`, and
   `canva/plans/<strategy>_plan.json`. Check the printed
   `unmatched_fields` list is empty — if not, the design layout has
   drifted from `layout_map.py` and needs reconciling before continuing.
4. `git add`/`commit`/`push` the two chart PNGs so they're reachable at
   `raw.githubusercontent.com/.../canva/charts/<strategy>_*.png`.
5. Upload both PNGs via `upload-asset-from-url`, note the returned
   `asset_id`s.
6. Open a new transaction on the design, then in one
   `perform-editing-operations` call:
   - all `text_ops` from the plan (as-is)
   - for each chart: `update_fill` on the element_id already recorded in
     `canva/designs.json` (from the one-time migration below), pointing
     at the newly uploaded `asset_id`
7. `commit-editing-transaction`, then update `canva/designs.json` if
   anything changed.

## Onboarding a new strategy (one-time)

Only needed once per strategy — after this, step 6 above always uses
`update_fill`, never `insert_fill`.

1. `copy-design` from the Macro design (`canva/designs.json` →
   `macro.design_id`) to create the new strategy's design. Rename it.
2. Run `apply_update.py <strategy> --richtexts <fresh dump of the copy>`.
   Since it's a fresh copy, the plan's `legacy_chart_element_ids_to_delete`
   will be empty (the Macro design was already migrated) — the copy
   inherits the clean single-image charts.
3. Apply the plan's `text_ops`, then `update_fill` both charts using the
   copy's own (inherited) chart element_ids (same trick as step 6 above —
   `find_image_in_box` in `apply_update.py` already finds them for you
   under `plan["charts"][...]["existing_element_id"]`).
4. Add the new design_id + chart element_ids to `canva/designs.json`.

## Fields NOT covered by this pipeline

A few things are still manual, inherited from the original PDF import:
- The "Riptide Opportunities Fund" hero title is flattened into the
  header background art, not editable text.
- 3 small leftover decorative squares near the Portfolio Manager box
  (vector shapes with no exposed element_id).
- Platform Construction Guardrails were dropped from this single-strategy
  layout entirely (see main README) — nothing to update there.
