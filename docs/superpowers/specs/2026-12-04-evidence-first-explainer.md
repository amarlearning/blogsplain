# Evidence-first explainer enhancement

## Intent

Make generated explainers easier to trust and quicker to understand without
weakening the skill's current architecture-story focus.

## Goals

- Give readers an outcome scorecard before the scroll-driven narrative.
- Let every stage and metric link back to the relevant source section.
- Let a stage include a compact, explicitly sourced mechanism explainer.
- Make the Discord coalescing stage demonstrate many equivalent requests
  becoming one database query.
- Provide non-essential reader controls: stage navigation, reduced-motion
  support, and keyboard/touch-accessible component details.

## Non-goals

- Do not choose different visual formats for different blog genres yet.
- Do not fetch, copy, or reproduce source images in this iteration.
- Do not change existing valid JSON unless an example opts into a new feature.

## Data design

`source` gains optional `url` and `anchor` fields. If omitted, rendered
citations link to the post's canonical URL. `anchor` must start with `#`.

The root-level optional `outcomes` object contains a short title, a summary,
and 1–4 sourced before/after comparisons. Each comparison uses `label`,
`before`, `after`, and optional `trend` (`improved`, `neutral`, `tradeoff`).

An optional stage-level `mechanism` object is deliberately small: `type` is
currently `fan_in`; it contains `title`, `input`, `process`, `output`, and a
required source. The renderer turns it into a compact many-to-one visual. New
mechanism types require a renderer and schema change together.

## Reader interaction design

- The scorecard appears after the TL;DR and before the visual narrative.
- Each stage source and metric source is an outbound, labeled link.
- `fan_in` shows several request dots converging on one worker, then one
  database query and a shared response.
- A sticky stage navigator selects a stage without requiring a long scroll;
  normal scroll remains the primary progression.
- Node details are opened by pointer click, Enter, or Space and are not
  dependent on hover. Escape closes the detail card.
- `prefers-reduced-motion: reduce` disables all nonessential transitions and
  moving request dots.

## Compatibility

- JSON without `outcomes`, `mechanism`, `source.url`, or `source.anchor`
  remains valid and renders as before.
- The standard-library `unittest` suite is the verification harness; no
  third-party dependencies are introduced.
