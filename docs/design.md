# blogsplain: a lesson built from figures

Status: draft for approval · 2026-12-05

## Intent

Turn an advanced or intermediate engineering blog post into a **lesson**: a page that
teaches the reader how the system works and why it changed, in plain language, with
**many accurate, simple, animated figures**. Not a summary. A reader should finish able
to explain the mechanism to a colleague.

Grounding: `references/explainer-principles.md` (Mayer, Tversky, Case, Rose, Evans,
Google tech writing, The Pudding).

## Goals

- Every idea in the post that matters gets its own step: one takeaway sentence, a short
  plain-language explanation, and one figure that proves the takeaway.
- The figure type is chosen by the shape of the idea (who-calls-whom, order of events,
  load over time, layout, before/after, options).
- Motion only where the idea is change in time or space; reader controls the pace.
- Everything drawn comes from validated JSON with a source, so diagrams can't drift from the post.
- A lab-notebook visual system: white page, neutral greys, white hairline cards, raised buttons,
  one blue action, accent hues carrying meaning; Geist Pixel for headlines, Inter for everything else.

## Non-goals

- No external JS libraries; one self-contained HTML file (Google Fonts only).
- No copying images from the post.
- No free-play sandboxes in this version.
- No dark mode.

## Anti-goals (failure even if it "works")

- A figure that shows something the post doesn't say, or a number that isn't the post's.
- Animation that decorates instead of explaining.
- A wall of figures with no "therefore/but" thread between them.
- Jargon left undefined; five new terms in one step.

## Approaches considered

| | Approach | Trade-off | Decision |
|---|---|---|---|
| A | Lesson of typed figures: ordered steps, each with one figure from a fixed set of renderer-backed types | Accurate and consistent; costs ~8 renderers; ideas outside the set need a new type | **Chosen by user** |
| B | Claude hand-draws SVG/animation per post | Unique per post; accuracy and quality vary, can't be validated, costly | Rejected: works against "super accurate" |
| C | Extend v1 single-diagram page | Least work; still ~one diagram per post | Rejected: misses "more visual the merrier" |

A gets a flagged escape hatch (`custom` figure) for the rare idea no type can show.

## Page structure

```
Top bar: company · "visual explainer"                        [Original post]
Hero:    dateline · title (pixel face, highlighted word) · the question · [Read the original]
Scoreboard (optional): before→after bars figure for the headline numbers
Words you'll need: 2–6 term cards (term, plain meaning, tiny example)
Lesson: 5–14 steps, stacked, page scrolls normally
   ┌ Step n of N · kind ─────────────────────────────────┐
   │ Takeaway (h3, the caption, one sentence)            │
   │ Explanation (2–4 sentences, plain)                  │
   │ ┌ figure ─────────────────────────────────────────┐ │
   │ │  SVG                                            │ │
   │ │  ‹ step  2/5  step ›   ▶ replay    (if animated)│ │
   │ └─────────────────────────────────────────────────┘ │
   │ Source: Section, "evidence"                          │
   └──────────────────────────────────────────────────────┘
   steps divided by a thin line carrying "so" or "but" (from JSON)
Takeaways (dark card) · Open questions (white card)
Footer
```

One reading column. A thin blue bar under the top bar fills as you scroll through the steps.

## JSON format (schema_version "2")

```jsonc
{
  "schema_version": "2",
  "post": { "title", "company", "url", "published", "author", "highlight" },
  "question": "Why did Discord's message database page on-call constantly, and what fixed it?",
  "hook": "One-sentence answer teaser, ≤ 30 words",
  "scoreboard": { /* a `bars` figure */ },                    // optional
  "terms": [ { "term": "Partition", "plain": "…", "example": "…", "source": {…} } ],   // 2–6
  "system": {                                                  // optional; needed by architecture figures
    "layers": [...], "components": [ /* v1 component objects */ ]
  },
  "steps": [ {
    "id": "hot-partition",
    "kind": "context|problem|mechanism|change|result",
    "link": "but",                                  // "so" | "but" | null — how it follows the previous step
    "takeaway": "One busy channel sends every read to the same few nodes.",   // ≤ 110 chars
    "explain": "2–4 plain sentences, ≤ 80 words.",
    "figure": { "type": "...", ... },                // exactly one, see below
    "metrics": [ { "label", "value", "previous", "source" } ],   // optional, exact values
    "source": { "section", "evidence", "anchor" }
  } ],
  "takeaways": [...], "unknowns": [...]
}
```

### Figure types

Every figure has `type`, optional `caption_note` (≤ 80 chars, shown under the figure),
optional `illustrative: true` (renders an "Illustration, not measured" tag), and items
that need `source` + `confidence` like v1.

| type | shows | data | motion |
|---|---|---|---|
| `architecture` | parts and who calls whom | `show`, `focus`, `edges`, `callouts` over `system` (v1 stage engine, positions fixed across the page) | flow dots on `animate` edges |
| `sequence` | what happens in order between 2–5 parties | `actors[]`, `messages[]` {from, to, label, kind: call/return/async/note} 2–12 | messages travel one by one; step controls |
| `flow` | load, routing, hot spots, coalescing | `sources[]`, `targets[]`, `pattern`: spread / hot / fan_in / fan_out / queue, optional `via` | dots loop continuously; always `illustrative` |
| `states` | phases and transitions (migration, failover) | `states[]` 2–6 in a row, `transitions[]` {from, to, label}, `current` | highlight moves per step |
| `layout` | how a key, ID, row or record is built | `fields[]` {label, size?, unit, description}, `total?`; bitfield = unit bits + total | fields reveal in order once |
| `bars` | numbers before vs after | `items[]` {label, before, after (exact strings), before_n, after_n (numbers or [lo,hi]), unit} | bars grow once on view |
| `table` | options and trade-offs | `columns[]`, `rows[]` (cells strings), row `source` | none |
| `timeline` | events across weeks/years | `events[]` {when (exact), label, source} 2–8 | none |
| `custom` | escape hatch | `svg` (sanitised: no script, no on*, no external href) | none; validator warns |

### Validation (render.py)

Errors: unknown type; missing required fields; ids not in `system`; sequence actor not declared;
bars without numeric `before_n`/`after_n`; layout sizes not adding to `total`; number of
items outside limits; stated items without source; `custom` svg containing `<script`, `on…=`,
`href="http`.
Warnings: takeaway > 110 chars; explain > 80 words; two consecutive steps with the same figure
type and same data; a step with no `link` after the first; fewer than 2 terms; `custom` used.

## Animation and interaction

- Figures autoplay once when ≥ 50% visible, then hold the final frame; controls: step back,
  step forward, replay. Continuous loops (`flow`, architecture dots) pause when off-screen.
- Explanatory moves 500ms ease-in-out; UI feedback 200ms ease. Only transform and opacity.
- `prefers-reduced-motion`: no autoplay, no loops; final frame shown; step controls still work.
- Keyboard: figure controls are buttons; arrow keys step the focused figure.
- Phones: every figure has a narrow layout (architecture vertical as today; sequence keeps ≤ 5
  lanes with smaller labels; flow vertical). Heights from layout, not `vh`.

## Skill workflow (SKILL.md)

1. Fetch the full post (as today). Stop if truncated.
2. Write the **question** the post answers, and the one-line answer.
3. List the **terms** a smart non-specialist needs; plain meaning each.
4. Draft the **takeaway chain**: 5–14 sentences linked by so/but, simplest working setup first,
   one complication per step. Read the takeaways alone: they must tell the whole story.
5. For each takeaway, pick the figure type from the table in `explainer-principles.md`.
   If none fits, use `custom` and say so in the delivery note.
6. Fill figures only with what the post states; mark inferred items; `illustrative` for flows.
7. Render, fix errors, review against the checklist, open the HTML and look at every figure.

## Migration

- v1 is dropped: render.py rejects `schema_version: "1"` with a message pointing to v2.
- Convert the three examples: Discord (architecture + flow hot/fan_in + sequence for dual-write
  + timeline + bars), Stripe (table + one flow per limiter), Instagram (layout; retry fetching
  the post to rewrite its content and its unknowns).
- Tests: one validation test and one render-smoke test per figure type.

## Calls made in the builder check (not decided by the user)

1. v1 support dropped rather than kept alongside (only three files use it).
2. `fan_in` mechanism folds into `flow` as a pattern.
3. Bars need explicit numeric values next to the exact display strings; ranges are `[lo, hi]`
   and draw as a span. This keeps the visual proportional without re-parsing the post's text.
4. Flow figures are always marked illustrative and show no numbers unless sourced.
5. Autoplay once on view (not click-to-start), with replay.
6. Each step has exactly one figure; no text-only steps.
7. One reading column; a thin progress bar under the top bar instead of a side rail.
8. Layout fields without sizes render equal width (for composite keys like `(channel_id, bucket)`).

## Left to the builder

SVG geometry for each figure type, label fitting, exact control styling, test structure.
