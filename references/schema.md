# Post JSON format — schema_version "1"

One JSON file describes one blog post as a **story told in stages** over a
**fixed set of components**. The renderer places every component once (by
layer) and each stage chooses which ones are visible, which are in focus,
which edges exist, and what numbers to show. Readers step through stages with a timeline and Previous/Next (or ← →).

```jsonc
{
  "schema_version": "1",
  "visual_type": "architecture", // architecture (default) | comparison | bitfield

  "post": {
    "title": "How Discord Stores Trillions of Messages",   // exact post title
    "company": "Discord",
    "url": "https://discord.com/blog/...",                 // canonical URL
    "published": "2023-03-06",                              // YYYY-MM-DD, or "" if unknown
    "author": "Bo Ingram",                                  // optional; "" if not named
    "highlight": "Trillions"     // optional: one word/phrase of the title, shown in a pill
  },

  "hook": "One sentence on why a reader should care.",      // ≤ 30 words, your words
  "tldr": ["3–5 short bullets, your words"],              // ≤ 25 words each; read as a sequence
  "problem": "Optional, ≤ 90 words: the situation that forced the work. Strongly recommended for comparison and bitfield.",

  "outcomes": {                                       // optional, shown before the story
    "title": "Impact at a glance",
    "summary": "A short description of what changed.",
    "items": [{
      "label": "History-read p99", "before": "40-125ms", "after": "15ms",
      "trend": "improved", "source": { "section": "Several Months Later…", "evidence": "..." }
    }]
  },

  "layers": ["Clients", "API", "Data services", "Storage"], // columns, left → right

  "components": [ /* Component */ ],
  "stages":     [ /* Stage, 3–8 of them, in story order */ ],

  "takeaways": ["2–4 lessons a reader can reuse elsewhere"],
  "unknowns":  ["Things a reader would want to know that the post does not say"]
}
```

## Component

Every box that appears in any stage. Declared once, so its position never
jumps between stages.

```jsonc
{
  "id": "data_service",            // ^[a-z0-9][a-z0-9_-]*$, unique
  "label": "Data services",        // ≤ 22 chars, shown in the box
  "sublabel": "Rust · gRPC",       // optional, ≤ 24 chars, second line
  "kind": "service",               // client | lb | service | worker | cache |
                                   // queue | database | storage | external
  "layer": 2,                      // index into "layers"
  "detail": "One or two sentences shown on hover.",
  "confidence": "stated",          // stated | inferred
  "source": { "section": "Data Services Serving Data",
              "evidence": "Sit between the API monolith and the database clusters" }
}
```

## Stage

One scroll step. Pick a `kind` from the story arc:

| kind             | use for                                                    |
|------------------|------------------------------------------------------------|
| `context`        | what the system does and its shape before the story starts |
| `before`         | the old design in detail                                   |
| `breaking_point` | what went wrong, at what scale, and why                    |
| `change`         | a step of the fix (new component, migration, rollout)      |
| `after`          | the new design and the results                             |
| `deep_dive`      | one mechanism explained up close (optional)                |

```jsonc
{
  "id": "coalescing",
  "kind": "change",
  "title": "Put a Rust service in front of the database",   // ≤ 60 chars
  "narrative": "2–4 sentences in your own words. ≤ 80 words.",

  "show":  ["users", "api", "data_service", "cassandra"],    // visible components
  "focus": ["data_service"],                                  // highlighted (⊆ show)

  "edges": [
    {
      "from": "api", "to": "data_service",                    // both ∈ show
      "label": "gRPC by channel_id",    // ≤ 20 chars, optional — short labels place cleanly
      "style": "sync",                // sync | async | replication | migration
      "animate": true,                // moving dots = the flow this stage is about
      "confidence": "stated",
      "source": { "section": "...", "evidence": "..." }
    }
  ],

  "callouts": [                       // pills attached to a component
    { "on": "data_service", "kind": "fix", "text": "Request coalescing" }   // problem | fix | note, ≤ 32 chars
  ],

  "mechanism": {                      // optional focused explainer
    "type": "fan_in",
    "title": "Many readers, one database query",
    "input": "Same row requested at once",
    "process": "One worker task",
    "output": "One query; shared result",
    "source": { "section": "...", "evidence": "..." }
  },

  "metrics": [
    { "label": "p99 insert latency", "value": "5 ms", "previous": "5–70 ms",
      "source": { "section": "...", "evidence": "..." } }    // value exactly as the post writes it
  ],

  "source": { "section": "Data Services Serving Data", "evidence": "..." }
}
```

## Sources and confidence

- `source.section` is the heading in the post the claim comes from (use
  `"Introduction"` for text before the first heading).
- `source.evidence` is a short paraphrase, or a quote of **under 15 words**.
  It exists so a reviewer can find the claim in the post in seconds.
- `confidence: "inferred"` marks a component or edge the post implies but
  never states (e.g. "the API must have called the database directly before
  the data service existed"). Inferred items render **dashed** and are
  labelled as such. They still need a `source` pointing at the passage that
  implies them.
- `stated` items without a `source` fail validation. `confidence` defaults to
  `stated` when omitted.
- `source.url` is optional. It must be an `http(s)` URL and defaults to
  `post.url` when the renderer creates a citation link.
- `source.anchor` is optional and must begin with `#`. Use it to link a
  source directly to the relevant heading in the original post.

## Outcomes (optional)

Use `outcomes` for 1–4 sourced comparisons readers should understand before
entering the story. Every item needs a `label`, exact `before` and `after`
values, and a `source`. `trend` is optional: `improved`, `neutral`, or
`tradeoff`.

## Alternative visual types

`visual_type` defaults to `architecture`, which uses `layers`, `components`,
and `stages` as described above. The following alternatives use `visual`
instead and do not require an architecture story.

### `comparison`

```jsonc
{
  "visual_type": "comparison",
  "visual": {
    "title": "Four complementary strategies",
    "summary": "Each protects a different capacity constraint.",
    "items": [{
      "label": "Request rate", "description": "Caps requests per second.",
      "best_for": "Misbehaving clients", "source": { "section": "...", "evidence": "..." },
      "example": "Optional ≤ 140 chars: a concrete setting or case from the post",
      "metric": { "value": "12,000", "label": "requests limited in a month" }   // optional, value ≤ 14 chars, exact
    }]
  }
}
```

It needs 2–6 sourced items. `example` and `metric` come from the same
section as the item's `source`; copy numbers exactly.

### `bitfield`

```jsonc
{
  "visual_type": "bitfield",
  "visual": {
    "title": "A packed identifier", "summary": "Each bit range has one job.",
    "total_bits": 64,
    "segments": [
      { "label": "Time", "bits": 41, "description": "Milliseconds since epoch.", "source": { "section": "...", "evidence": "..." } }
    ]
  }
}
```

It needs 2–8 sourced segments whose positive widths total `total_bits` exactly.

## Mechanisms (optional)

A stage can add one compact, sourced mechanism explainer. The only supported
type in schema version 1 is `fan_in`: several equivalent incoming requests
are coalesced into one worker task and one downstream query. It requires
`title`, `input`, `process`, `output`, and `source`.

## Validation (scripts/render.py enforces)

Errors (render refuses):
- wrong `schema_version`, missing required fields, bad enums
- duplicate or malformed ids; `layer` out of range
- `focus`, edge endpoints or callout targets not in that stage's `show`
- a component never shown in any stage
- a stated component / edge / metric with no `source.section` and `source.evidence`
- fewer than 3 or more than 8 stages
- `evidence` over 25 words

Warnings (render proceeds):
- `evidence` of 15–25 words (shorten it, or paraphrase)
- `narrative` over 80 words, `label`s over their length limits
- a stage with no `focus`, or no `edges` while showing 2+ components
- a stage kind sequence with no `breaking_point` or no `after`
