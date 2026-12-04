# blog-visual v2 (lesson of figures) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the one-diagram summary page with a lesson page: ordered steps, each a takeaway + plain explanation + one validated, animated figure.

**Architecture:** `scripts/validate.py` checks schema v2 (one function per figure type). `scripts/render.py` validates, then inlines the payload and every `assets/figures/*.js` module into `assets/template.html`. The template holds the page shell, CSS and a figure controller (autoplay on view, step/replay, reduced motion); each figure module registers one renderer in a shared `FIGURES` map.

**Tech Stack:** Python 3 stdlib (`unittest`), vanilla JS + inline SVG, CSS. Headless Google Chrome for browser smoke tests (skipped if absent).

**Spec:** `docs/superpowers/specs/2026-12-05-lesson-of-figures-design.md`

The folder is not a git repository: there are no commit steps.

## Global Constraints

- `schema_version` must be `"2"`; `"1"` is rejected with: `schema_version 1 is no longer supported; see references/schema.md for v2`.
- Steps: 5–14. Terms: 2–6. Takeaway ≤ 110 chars. Explain ≤ 80 words. Hook ≤ 30 words. `caption_note` ≤ 80 chars.
- Step `kind` ∈ `context | problem | mechanism | change | result`; `link` ∈ `so | but | null`.
- Figure `type` ∈ `architecture | sequence | flow | states | layout | bars | table | timeline | custom`; exactly one figure per step.
- Limits: sequence 2–5 actors and 2–12 messages; states 2–6; timeline 2–8 events; flow patterns `spread | hot | fan_in | fan_out | queue`.
- Every stated item has `source.section` + `source.evidence` (evidence > 25 words is an error, 15–25 a warning); `confidence` ∈ `stated | inferred`, inferred draws dashed.
- Flow figures always render the tag `Illustration, not measured`.
- Motion: explanatory moves 500ms ease-in-out; UI feedback 200ms ease; animate only `transform` and `opacity` (SVG `animateMotion` allowed for dots). Autoplay once when ≥ 50% visible.
- `prefers-reduced-motion: reduce`: no autoplay, no loops, final frame shown, step controls still work.
- One self-contained HTML file; no external JS; Google Fonts (Inter, Source Serif 4) is the only external request.
- Notion tokens from the current `assets/template.html` `:root` (canvas `#f6f5f4`, cards `#fff` with `rgba(0,0,0,.08)` hairline, radius 12px cards / 8px buttons / 9999px pills, single blue `#0075de` action, accents `#ffb110 #62aef0 #f64932 #02093a #b18164 #097fe8`).

## Review Focus

1. **Long labels at phone width** (sequence lanes, states, flow): the page must not scroll sideways at 500px. Pinned by `test_examples_have_no_horizontal_overflow` (Task 5).
2. **Reduced motion**: every figure must land on its final frame with no autoplay. Pinned by `test_reduced_motion_shows_final_frames` (Task 5).
3. **Bars with ranges or zero values** (`[40, 125]`, `0`): ranges draw as a span, zero draws a visible stub, and mixed units are rejected. Pinned by `test_bars_rejects_mixed_units` and `test_bars_accepts_range_and_zero` (Task 3).
4. **Custom SVG injection** (`<SCRIPT`, `onload=`, `href="javascript:`, `xlink:href="http`): each is a validation error. Pinned by `test_custom_svg_rejects_active_content` (Task 3).
5. **Architecture figure without `system`**, or naming an id not in it: a validation error, not a blank figure. Pinned by `test_architecture_requires_system_ids` (Task 2).

---

### Task 1: v2 validation core

**Files:**
- Create: `scripts/validate.py`
- Test: `tests/test_validate.py`

**Interfaces:**
- Produces: `validate(post: dict) -> list[tuple[str, str]]` (level `"error"|"warn"`, message); `check_source(where: str, item: dict, required: bool) -> list`; `FIGURE_CHECKS: dict[str, Callable[[str, dict, dict], list]]` (initially empty; Tasks 2–3 fill it); the helpers `err`, `warn`, `words`, `too_long` moved from `render.py` unchanged.

- [ ] **Step 1: Write failing tests** in `tests/test_validate.py` with a `lesson_post()` fixture: 5 steps of kind `context, problem, mechanism, change, result`, each with a `table` figure (2 columns, 1 row, sourced), 2 terms, a question and a hook. Tests:
  - `test_minimal_lesson_is_valid`: no errors (register a stub `table` check in the test).
  - `test_v1_is_rejected`: `schema_version "1"` gives the exact Global Constraints message.
  - `test_step_count_limits`: 4 steps and 15 steps each give `need 5–14 steps`.
  - `test_terms_limits`: 1 term gives `terms needs 2–6`.
  - `test_takeaway_and_explain_length_warn`: takeaway of 111 chars, explain of 81 words, both warnings.
  - `test_unknown_figure_type_errors`: `type "pie"` gives an error naming the step.
  - `test_missing_link_warns_after_first_step`: step 2 without `link` warns; step 1 does not.
  - `test_question_required`.
  - `test_repeated_identical_figure_warns`: two consecutive steps whose `figure` dicts are equal give a warning.
- [ ] **Step 2: Run** `python3 -m unittest tests.test_validate -v`. Expected: ImportError / FAIL.
- [ ] **Step 3: Implement** `validate.py`: post meta checks (reuse v1 `post.*`, `highlight` substring rule), `question`, `hook`, `tldr` removed, `terms` (each `term`, `plain`, `source` required), `steps` (fields, kinds, links, unique ids, exactly one `figure`), `caption_note` length, `illustrative` boolean, dispatch `FIGURE_CHECKS[type](where, figure, post)`, unknown type → error, `takeaways`/`unknowns` optional lists.
- [ ] **Step 4: Run** the tests. Expected: PASS.

### Task 2: Figure validators, part 1 (architecture, sequence, flow, states)

**Files:**
- Modify: `scripts/validate.py`
- Test: `tests/test_validate.py`

**Interfaces:**
- Consumes: `FIGURE_CHECKS`, `check_source`, `err`/`warn` from Task 1.
- Produces: `FIGURE_CHECKS["architecture"|"sequence"|"flow"|"states"]`; `check_system(post) -> list` (v1 `layers`/`components` checks moved here; a component never shown by any architecture figure is an error).

- [ ] **Step 1: Write failing tests:**
  - `test_architecture_requires_system_ids`: figure shows `"ghost"` gives `'ghost' is not in system.components`; an architecture figure with no `system` gives `architecture figures need post.system`.
  - `test_architecture_edges_must_be_shown`: v1 rule, edge endpoint not in `show` is an error.
  - `test_sequence_actor_and_message_limits`: 1 actor, 6 actors and 13 messages are each errors; a message `from` an undeclared actor is an error; `kind` outside `call|return|async|note` is an error.
  - `test_flow_pattern_enum_and_sources`: `pattern "zigzag"` is an error; empty `sources` is an error.
  - `test_states_limits_and_current`: 7 states is an error; `current` not in states is an error; a transition to an unknown state is an error.
- [ ] **Step 2: Run** them. Expected: FAIL.
- [ ] **Step 3: Implement** the four checks plus `check_system`. Each item with a `source` goes through `check_source`; sequence messages and state transitions need a source only when `confidence` is `stated` and the figure has no figure-level `source`.
- [ ] **Step 4: Run** `python3 -m unittest tests.test_validate -v`. Expected: PASS.

### Task 3: Figure validators, part 2 (layout, bars, table, timeline, custom)

**Files:**
- Modify: `scripts/validate.py`
- Test: `tests/test_validate.py`

**Interfaces:**
- Produces: `FIGURE_CHECKS["layout"|"bars"|"table"|"timeline"|"custom"]`; `UNSAFE_SVG: re.Pattern` (case-insensitive: `<script`, `\son\w+\s*=`, `href\s*=\s*["']?\s*(javascript:|https?:)`, `<foreignObject`).

- [ ] **Step 1: Write failing tests:**
  - `test_layout_sizes_must_add_to_total`: fields 41+13+9 with `total 64` is an error; fields without `size` and without `total` are valid.
  - `test_bars_requires_numbers`: a missing `after_n` is an error; `before_n "fast"` is an error.
  - `test_bars_accepts_range_and_zero`: `before_n [40, 125]` and `after_n 0` are valid; `[125, 40]` (lo > hi) is an error.
  - `test_bars_rejects_mixed_units`: items with `unit "ms"` and `"s"` in one figure is an error.
  - `test_table_row_width_matches_columns`: a row with 2 cells under 3 columns is an error.
  - `test_timeline_limits`: 1 and 9 events are errors; an event without `when` is an error.
  - `test_custom_svg_rejects_active_content`: each of `<SCRIPT>`, `<rect onload="x">`, `<a href="javascript:x">`, `<image xlink:href="https://x">`, `<foreignObject>` gives an error; a plain `<svg><rect/></svg>` gives only the `custom figure used` warning.
- [ ] **Step 2: Run** them. Expected: FAIL.
- [ ] **Step 3: Implement** the five checks.
- [ ] **Step 4: Run** the whole suite. Expected: PASS.

### Task 4: Renderer inlines figure modules

**Files:**
- Modify: `scripts/render.py` (keep CLI flags `-o`, `--check`; delete the v1 validators now in `validate.py`)
- Create: `assets/figures/` (empty modules created by later tasks; this task adds `assets/figures/_registry.js` containing `const FIGURES = {};`)
- Modify: `tests/test_render.py` (replace v1 tests)

**Interfaces:**
- Consumes: `validate(post)` from Task 1.
- Produces: `render(post: dict, template: str, figures_js: str) -> str`; `load_figures_js() -> str` (concatenates `assets/figures/*.js` sorted by name, `_registry.js` first); template placeholders `/*__POST_JSON__*/null`, `/*__FIGURES__*/`, `{{TITLE}}`.

- [ ] **Step 1: Write failing tests:** `test_render_inlines_payload_and_figures` (output contains `const FIGURES = {};` and the escaped payload, with `</` escaped as `<\/`); `test_render_title_is_escaped` (title `A<B & C` gives `A&lt;B &amp; C`); `test_cli_rejects_v1` (run `main([...])` on a temp v1 file, return code 1).
- [ ] **Step 2: Run** `python3 -m unittest tests.test_render -v`. Expected: FAIL.
- [ ] **Step 3: Implement.** `render.py` does `sys.path.insert(0, str(Path(__file__).parent))` and then `from validate import validate`, so the tests' file-based import still works.
- [ ] **Step 4: Run** all tests. Expected: PASS.

### Task 5: Page shell, figure controller and browser smoke harness

**Files:**
- Rewrite: `assets/template.html`
- Create: `tests/test_browser.py`, `tests/fixtures/lesson-all-figures.json` (one step per figure type, 9 steps, valid; once Tasks 6–9 land it renders every type)

**Interfaces:**
- Consumes: `FIGURES` map; each entry `FIGURES[type](fig, ctx) -> { html: string, frames: int, show(root: Element, frame: int, animate: bool): void, loop?: boolean, start?(root): void, stop?(root): void }`; `ctx = { post, step, index, esc, srcHtml, accent }`.
- Produces: DOM contract the smoke test reads. Each figure root is `.fig[data-type][data-frame][data-frames]`; class `ready` after first render; on renderer exception `.fig-error` showing the message; `window.__lessonReady = true` after init.

Page sections, in this order: top bar; hero (dateline, title with `.hl` highlight, `question` in serif, `hook`, primary CTA); scoreboard (`bars` figure, optional); "Words you'll need" term cards; steps (kind pill, `link` connector line rendered as "So…" / "But…" before the step, takeaway h3, explain, figure card, metrics, source); desktop left rail (step takeaways, current step highlighted via IntersectionObserver, hidden ≤ 900px); takeaways (dark card); open questions; footer.

Controller: an IntersectionObserver at threshold 0.5 plays frames 0→last once at 900ms per frame, then holds. Controls are buttons: `Back`, `Next`, `Replay` and a `n / N` counter, shown only when `frames > 1`. Looping figures `start()` when visible and `stop()` when hidden. Reduced motion means `show(last, false)` with no autoplay and no loops. ArrowLeft/ArrowRight step the figure that contains focus.

- [ ] **Step 1: Write `tests/test_browser.py`** (skip if Chrome is missing at `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome` or on `PATH` as `google-chrome`). It renders the fixture and each `references/example-*.json` to a temp dir and runs Chrome `--headless=new --dump-dom` with an injected script that writes results into `document.title` once `__lessonReady` is set. Tests:
  - `test_every_figure_renders`: the `.fig.ready` count equals the step count plus the scoreboard, and the `.fig-error` count is 0.
  - `test_examples_have_no_horizontal_overflow`: at `--window-size=500,900`, `scrollWidth <= innerWidth`.
  - `test_reduced_motion_shows_final_frames`: with `--force-prefers-reduced-motion`, every `.fig` has `data-frame == data-frames - 1`.
- [ ] **Step 2: Run** `python3 -m unittest tests.test_browser -v`. Expected: FAIL (no shell yet).
- [ ] **Step 3: Implement the template** (CSS tokens kept from the current file; remove the v1 stage timeline and the comparison and bitfield code; keep `esc`, `sourceHref`, `srcHtml`, `highlight`, `prettyDate`, `ACCENTS`).
- [ ] **Step 4: Run** the browser tests on the fixture. Expected: shell renders; figure types without a module show a `.fig-error` reading `no renderer for <type>` until Tasks 6–9 add them.

### Task 6: `architecture` figure

**Files:**
- Create: `assets/figures/architecture.js`

**Interfaces:**
- Consumes: the controller contract from Task 5; `post.system`.
- Produces: `FIGURES.architecture`. Port the v1 engine (`layout`, `edgePath`, `bezierAt`, `placeLabel`, `calloutBoxes`, lanes, `fitNodeText`, node detail card on click/Enter/Space, Escape closes). Positions are computed once per page from `post.system`, so boxes never move between steps. `frames: 1`, `loop: true` when any edge has `animate`. Every figure on the page uses its own SVG `id`s (prefix them with the step index).

- [ ] **Step 1:** Add one architecture step to the fixture (already there from Task 5) and run `test_every_figure_renders`. Expected: FAIL with `no renderer for architecture`.
- [ ] **Step 2: Implement.**
- [ ] **Step 3: Run** the browser tests. Expected: architecture renders, no errors.

### Task 7: `sequence` figure

**Files:**
- Create: `assets/figures/sequence.js`

**Interfaces:**
- Produces: `FIGURES.sequence`. Actors are columns with a header box and a dashed lifeline; messages are horizontal arrows top to bottom. `call` is a solid arrow, `return` a dashed arrow labelled with what came back, `async` an open arrowhead, `note` a marigold pill on the actor's lifeline. `frames = messages.length`; frame k shows messages 0..k (opacity), with the newest drawing in over 500ms (stroke-dashoffset) and a dot travelling along it. Label width follows the v1 `CH_LABEL` estimate and wraps to two lines past the gap width. Below 900px, lane spacing compresses to fit and labels drop to 12px.

- [ ] **Step 1: Run** the browser tests. Expected: FAIL for sequence.
- [ ] **Step 2: Implement.**
- [ ] **Step 3: Run** them. Expected: PASS, including no overflow at 500px.

### Task 8: `flow` and `states` figures

**Files:**
- Create: `assets/figures/flow.js`, `assets/figures/states.js`

**Interfaces:**
- Produces: `FIGURES.flow`: sources on the left, optional `via` in the middle, targets on the right (stacked vertically below 900px). The pattern decides where dots go:
  - `spread`: round-robin across targets.
  - `hot`: every dot goes to the first target, whose box fills coral.
  - `fan_in`: many dots merge at `via` into one dot.
  - `fan_out`: one dot splits into one per target.
  - `queue`: dots stack in the `via` box before draining.
  `frames: 1`, `loop: true`; the `Illustration, not measured` tag is always rendered.
- Produces: `FIGURES.states`: rounded boxes in a row (2-per-row grid below 900px), arrows between them labelled with `transitions[].label`, back-transitions as an arc. `frames = states.length`; frame k highlights state k (sky-tint fill, blue stroke). `current`, when set, is the frame shown under reduced motion.

- [ ] **Step 1: Run** the browser tests. Expected: FAIL for flow and states.
- [ ] **Step 2: Implement** both.
- [ ] **Step 3: Run** them. Expected: PASS.

### Task 9: `layout`, `bars`, `table`, `timeline`, `custom` figures

**Files:**
- Create: `assets/figures/layout.js`, `assets/figures/bars.js`, `assets/figures/table.js`, `assets/figures/timeline.js`, `assets/figures/custom.js`

**Interfaces:**
- Produces:
  - `FIGURES.layout`: carries over the v1 bitfield (per-unit cells when `unit "bits"` and `total ≤ 128`, proportional bands, a legend with positions high to low). Fields without a size are equal width. `frames = fields.length`; each frame reveals the next field.
  - `FIGURES.bars`: one row per item. The before bar is grey, the after bar is the accent. All bars share one scale (max of every `*_n` upper bound). A range draws as a span from lo to hi with end caps. Zero draws a 2px stub. The exact `before`/`after` strings sit at the bar ends. `frames: 2` (before, then after grows 500ms).
  - `FIGURES.table`: the v2 version of the Notion database table from the current template (columns from `fig.columns`, stacked cards below 900px). `frames: 1`.
  - `FIGURES.timeline`: a horizontal axis with dots and `when` labels above and `label` below (vertical list below 900px). `frames: 1`.
  - `FIGURES.custom`: inserts the validated `svg` string. `frames: 1`.

- [ ] **Step 1: Run** the browser tests. Expected: FAIL for these five.
- [ ] **Step 2: Implement.**
- [ ] **Step 3: Run** the full suite (`python3 -m unittest discover tests -v`). Expected: PASS.

### Task 10: Convert the examples and review them visually

**Files:**
- Rewrite: `references/example-discord.json`, `references/example-stripe.json`, `references/example-instagram.json`
- Regenerate: `discord-trillions-of-messages.html`, `stripe-rate-limiters.html`, `instagram-sharding-ids.html`

Content comes only from the existing JSON's sourced facts, plus a fresh fetch of the Instagram post. If that fetch fails again, keep its current facts and remove the "post did not load" unknown.
- **Discord**, about 9 steps:
  1. Context: architecture.
  2. Partitioning: layout of `(channel_id, bucket)`.
  3. Problem: hot flow.
  4. Quorum reads drag unrelated queries: sequence.
  5. GC and compaction: states or architecture callouts.
  6. Data services: architecture.
  7. Coalescing: flow `fan_in`.
  8. Migration: timeline plus a sequence for the dual write.
  9. Result: bars for nodes, p99 history and p99 insert.

  Terms: partition, quorum, compaction, tombstone, p99.
- **Stripe**, about 6 steps: the problem (flow `hot`), then one step per limiter (flow `spread`/`queue` or table), then a comparison table and the rollout.
- **Instagram**, about 5 steps: requirements (table), alternatives considered (table, only if the fetch works), the ID layout, the time-sortable consequence, and per-shard sequence.

- [ ] **Step 1:** Write the three JSON files. Run `python3 scripts/render.py references/example-<x>.json -o <name>.html` for each. Expected: `0 error(s)`.
- [ ] **Step 2:** Run the full suite. Expected: PASS.
- [ ] **Step 3:** Take headless screenshots at 1366px and 500px wide and check every figure by eye against its takeaway. Fix what doesn't prove its caption.

### Task 11: Rewrite the skill guide and schema reference

**Files:**
- Rewrite: `skill.md` (description plus the 7-step workflow from the spec, rules, checklist), `references/schema.md` (v2 format, one block per figure type with limits)
- Keep: `references/explainer-principles.md` (the skill links it in step 5)

- [ ] **Step 1:** Write both. Every limit in `schema.md` must match `validate.py`; check by grepping each number in the Global Constraints.
- [ ] **Step 2:** Run `python3 scripts/render.py references/example-discord.json --check`. Expected: `0 error(s)`.
