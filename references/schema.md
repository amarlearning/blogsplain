# Lesson JSON — schema_version "2"

Field reference. Every limit here is enforced by `scripts/validate.py` (run through
`scripts/render.py`). **Error** = render refuses. **Warn** = renders, but fix it unless you
have a reason. How to write the content is in `SKILL.md`.

Full examples: `references/example-discord.json` (architecture, layout, flow, sequence,
timeline, bars), `example-stripe.json` (flow, sequence, layout, states, table),
`example-instagram.json` (table, layout, states, sequence; paraphrased evidence), and
`tests/fixtures/lesson-all-figures.json` (one of every type, including `custom`).

## Page

```jsonc
{
  "schema_version": "2",                  // error otherwise; "1" is rejected outright
  "post": {
    "title": "How Discord Stores Trillions of Messages",   // required, exact title
    "company": "Discord",                                  // required
    "url": "https://discord.com/blog/...",                 // required, starts with http
    "published": "2023-03-06",                             // optional, YYYY-MM-DD
    "author": "Bo Ingram",                                 // optional
    "highlight": "Trillions"     // optional; error if not a substring of title
  },
  "question": "Why did ... and what fixed it?",            // required
  "hook": "The one-line answer teaser.",                   // required; warn > 30 words
  "scoreboard": { "type": "bars", ... },                   // optional; error unless a bars figure
  "terms": [ /* Term, 2–6 */ ],           // error > 6, warn < 2
  "system": { /* System */ },             // only needed by architecture figures
  "steps": [ /* Step, 5–14 */ ],          // error outside 5–14
  "takeaways": ["..."],                   // error unless a list of strings
  "unknowns": ["..."]                     // error unless a list of strings
}
```

## Term

```jsonc
{ "term": "Quorum",                                  // required
  "plain": "A majority of a partition's copies.",    // required
  "example": "With three copies, two must answer.",  // optional
  "source": { "section": "...", "evidence": "..." } } // required
```

## Step

```jsonc
{
  "id": "hot-partition",          // ^[a-z0-9][a-z0-9_-]*$, unique (error)
  "kind": "problem",              // context | problem | mechanism | change | result (error)
  "link": "but",                  // "so" | "but" | null (error); warn if missing after step 1
  "takeaway": "One sentence.",    // required; warn > 110 chars
  "explain": "2–4 plain sentences.",  // required; warn > 80 words
  "figure": { "type": "...", ... },   // exactly one (error if missing)
  "metrics": [ { "label": "p99, fetching history", "value": "15ms", "previous": "40-125ms",
                 "source": { ... } } ],     // optional; values exactly as the post writes them.
                                            // label, value: non-empty strings; previous: optional string;
                                            // source required (error). Anything else is an error.
  "source": { ... }               // optional; checked when present
}
```

Two consecutive steps with identical figures warn.

## Every figure

- `type`: `architecture | sequence | flow | states | layout | bars | table | timeline | custom`. Anything else is an error.
- `source`: optional on the figure. Where noted below it stands in for item sources.
- `caption_note`: optional string, one line shown under the figure, ≤ 80 chars (warn; not a string, error). Use it to say what was simplified or made up.
- `illustrative: true`: optional boolean (error if not). Adds the tag "Illustration, not measured". Use it when the values or scenario are made up. **Flow figures always get the tag**; the page draws it, you don't set it.
- Put both on the figure. The page also reads them from the step as a fallback, checked the same way.

## Sources and confidence

```jsonc
"source": {
  "section": "Our Cassandra Troubles",   // the post's heading; "Introduction" before the first
  "evidence": "we refer to imaginatively as a “hot partition”",  // verbatim quote
  "paraphrase": true,                    // optional boolean (error if not); see below
  "anchor": "#our-cassandra-troubles",   // optional, must start with "#" (error)
  "url": "https://..."                   // optional, must start with http (error); defaults to post.url
}
```

- `evidence` is a **verbatim quote** a reviewer can find with search. Over 25 words is an error; 15–25 words warns. Aim under 15.
  With `render.py --source <saved post text>`, any evidence whose words aren't in the post is an error
  (quote marks, dashes, case and markdown are ignored; `…` or `...` marks a cut, and each piece must appear in order).
- `paraphrase: true` when the evidence is not verbatim (the post couldn't be fetched in full, or the passage is too long to quote). It renders as `Paraphrase: ...` with no quote marks. Word limits still apply.
- Where a source is required, missing `section` or `evidence` is an error.
- `confidence`: `stated` (default) or `inferred`, on components, edges, sequence messages and state transitions. Inferred items render **dotted and lighter** and still need a `source` pointing at the passage that implies them.
- **Table**: a figure-level `source` makes row sources optional. **Sequence / states**: a figure-level `source` makes stated message and transition sources optional.

## Figure types

### architecture — parts and who calls whom

Needs `post.system` (error without it). Boxes keep their position on every architecture figure of the page.

```jsonc
"system": {
  "layers": ["Clients", "API", "Data services", "Storage"],   // non-empty list (error); columns, left → right
  "components": [{
    "id": "cassandra",             // id pattern, unique (error)
    "label": "cassandra-messages", // required (error); warn > 22 chars
    "sublabel": "Cassandra · Java", // optional; warn > 24 chars
    "kind": "database",            // client | lb | service | worker | cache | queue | database | storage | external
    "layer": 3,                    // index into layers (error if out of range)
    "detail": "Shown when the box is tapped.",
    "confidence": "stated", "source": { ... }    // source required (error)
  }]
}
```

Every component must appear in some architecture figure's `show` (error).

```jsonc
{ "type": "architecture",
  "show": ["users", "api", "data_service", "cassandra"],  // non-empty; ids from system.components (error)
  "focus": ["data_service"],            // ⊆ show (error); the rest dims
  "edges": [{ "from": "api", "to": "data_service",  // both in show (error)
              "label": "by channel ID", // optional; warn > 20 chars
              "animate": true,          // boolean (error); dots move along it
              "confidence": "stated", "source": { ... } }],   // source required (error)
  "callouts": [{ "on": "data_service",  // in show (error)
                 "kind": "fix",         // problem | fix | note (error)
                 "text": "1 channel → 1 instance" }] }  // warn > 32 chars
```

### sequence — what happens in order between parties

```jsonc
{ "type": "sequence",
  "actors": [{ "id": "migrator", "label": "Rust migrator" }],     // 2–5 (error); id pattern, unique; warn label > 18 chars
  "messages": [{ "from": "migrator", "to": "cassandra",  // declared actors (error)
                 "label": "read next token range", // required; warn > 40 chars
                 "kind": "call",                   // call | return | async | note (error)
                 "confidence": "stated", "source": { ... } }],   // 2–12 (error)
  "source": { ... } }
```

`from` = `to` only for `note` (error). Messages play one at a time with step controls.

### flow — load, routing, hot spots, merging

```jsonc
{ "type": "flow",
  "pattern": "hot",                     // spread | hot | fan_in | fan_out | queue (error)
  "sources": [{ "id": "r1", "label": "Reader" }],   // 1–8 (error); warn label > 18 chars
  "targets": [{ "id": "n1", "label": "Node 1" }],   // 1–8 (error); warn label > 18 chars
  "via": { "id": "ds", "label": "Data service" },   // optional middle box; needs id and label (error); warn label > 18
  "hot": "n1",                          // pattern hot: required target id (error); other patterns: warn
  "source": { ... } }
```

| pattern | draws |
|---|---|
| `spread` | requests spread evenly across the targets |
| `hot` | every request lands on the `hot` target |
| `fan_in` | many requests merge into one |
| `fan_out` | one request splits into one per target |
| `queue` | requests wait in line before they are handled |

Dots loop while visible. No numbers are drawn.

### states — phases and the moves between them

```jsonc
{ "type": "states",
  "states": [{ "id": "dark", "label": "Dark launch",     // 2–6 (error); warn label > 28 chars
               "note": "Logs what it would block; blocks nothing." }],   // note optional
  "transitions": [{ "from": "dark", "to": "enforce",     // state ids (error)
                    "label": "thresholds tuned",         // required; warn > 30 chars
                    "confidence": "stated", "source": { ... } }],
  "current": "enforce",                 // optional state id (error); the stepping stops here
  "source": { ... } }
```

The highlight moves one state per step. With `current`, stepping ends at that state, so put it on where things stand now.

### layout — how a key, ID or record is built

```jsonc
{ "type": "layout",
  "fields": [{ "label": "timestamp",    // required (error); warn > 24 chars
               "size": 41,              // optional positive integer (error)
               "unit": "bits",          // optional
               "description": "Milliseconds since a custom epoch." }],  // required (error); 1–8 fields (error)
  "total": 64,                          // optional positive integer (error)
  "source": { ... } }
```

With `total`, every field needs a `size` and the sizes must sum to `total` (error). Fields without sizes draw equal width (composite keys like `(channel_id, bucket)`). When every field's unit is `bits` and the total is ≤ 128, per-bit cells are drawn.

### bars — numbers before vs after, on one scale

```jsonc
{ "type": "bars",
  "items": [{ "label": "p99, fetching history",   // 1–6 items (error)
              "before": "40-125ms", "after": "15ms",   // required: the post's exact text
              "before_n": [40, 125], "after_n": 15,    // number ≥ 0, or [lo, hi] with lo ≤ hi (error)
              "unit": "ms",                            // required; same for every item (error); warn > 12 chars
              "source": { ... } }] }                   // required (error)
```

A range draws as a span; zero draws a visible stub. Also used for `scoreboard`.

### table — options and trade-offs

```jsonc
{ "type": "table",
  "columns": ["Limiter", "Watches", "Stops", "Fired in a month"],   // 2–5 (error)
  "rows": [{ "cells": ["Request rate", "Requests per second, per user",
                       "One user going too fast", "Millions of requests"],  // one cell per column (error); 1–8 rows (error)
             "source": { ... } }],                     // required unless the figure has a source
  "source": { ... } }
```

No motion. Rows become cards on phones.

### timeline — events across weeks or years

```jsonc
{ "type": "timeline",
  "events": [{ "when": "Beginning of 2022",   // required; the post's exact words; warn > 20 chars
               "label": "177 Cassandra nodes",     // required
               "source": { ... } }] }   // required (error); 2–8 events (error)
```

### custom — escape hatch

```jsonc
{ "type": "custom", "svg": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 400 80\">...</svg>",
  "source": { ... } }
```

Always warns `custom figure used`. `svg` must be a non-empty, well-formed XML string whose root is `<svg>` (error otherwise). Allowlist (anything else is an error):

- Elements: `svg g rect circle ellipse line polyline polygon path text tspan title desc`.
- Attributes: `x y x1 y1 x2 y2 cx cy r rx ry width height d points transform viewBox fill stroke stroke-width stroke-dasharray stroke-linecap stroke-linejoin opacity fill-opacity stroke-opacity font-size font-weight font-family text-anchor dominant-baseline class id role aria-label xmlns preserveAspectRatio`.
- Never: `<script>`, `on...=` handlers, `href` to `javascript:` or `http(s):`, `<foreignObject>`, anything starting `<!` or `<?` (comments, CDATA, `<!DOCTYPE>`, `<?xml ...?>`), or values containing `url(`, `javascript:`, `data:`, `@import`, `expression(`. So no `style`, `<style>`, gradients, markers or images: use plain attributes and hex colours.

Give it a `viewBox`; it scales to the card width but never above its natural width. No motion.
