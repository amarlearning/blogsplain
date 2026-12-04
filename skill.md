---
name: blog-visual
description: Turn an engineering blog post (Uber, Discord, Figma, Cloudflare, Netflix, Stripe...) into a faithful, sourced visual explainer. Use when given a tech blog URL and asked to visualize, explain visually, or make it digestible. Choose an architecture story, a comparison, or a bitfield layout to match the post rather than forcing every post into a system diagram.
---

# blog-visual

Turns one engineering blog post into one JSON file (the story) and one
self-contained HTML page (the explainer). The JSON is the product; the HTML
is just a renderer for it. Your job is to read the post like a careful
reviewer and write JSON that is **faithful, sourced and easy to follow**.

Files in this skill:
- `references/schema.md` — the JSON format. Read it before writing JSON.
- `references/example-discord.json` — a finished example. Read it once to
  calibrate length, tone and level of detail.
- `scripts/render.py` — validates the JSON and writes the HTML.
- `assets/template.html` — the page template (render.py fills it in).

## Workflow

1. **Get the full post.** Fetch the URL. Ask the fetch for: every section
   heading in order, every named component, how requests flow, every number
   exactly as written, problems, and the steps of any migration. Diagrams
   in posts are usually images, so their contents are unknown to you —
   don't pretend otherwise. If the post is paywalled or truncated, stop and
   say so; don't fill gaps from memory or from other people's summaries.

2. **Choose the visual grammar before writing JSON.** Pick the form that
   makes the post's central idea visible:

   - `architecture` (the default): a system changes over time — an outage,
     migration, rollout, or request path. Use *context → breaking point →
     change(s) → after* and draft 3–8 stage titles first.
   - `comparison`: the post contrasts a small set of complementary options,
     policies, or trade-offs. Use 2–6 concise, sourced cards; do not invent a
     failure-and-recovery arc just to make a diagram.
   - `bitfield`: the important idea is how a fixed-width identifier or value
     is packed. Use sourced segments whose bit counts add up exactly to the
     declared width.

   If none fit — for example, the post is primarily a protocol, concurrency
   story, state machine, or sequence over time — say that the current skill
   needs another visual grammar. Do not make a misleading architecture diagram
   merely because it is the only available template.

3. **Model the chosen form.** For `architecture`, list every box that appears
   in any stage once with a `layer` (usually clients → edge/API → services →
   storage). Prefer 4–9 components and merge incidental internals into
   `detail`. For `comparison` and `bitfield`, write the `visual` object from
   the schema instead; they do not use `layers`, `components`, or `stages`.

4. **Write the explanation.** For `architecture`, each stage declares what is
   visible (`show`), what to look at (`focus`), the edges that matter,
   `animate: true` on the flow in focus, and sourced callouts and metrics.
   For a comparison, make each item's description explain the mechanism and
   `best_for` name the pressure it addresses. For a bitfield, explain what
   every range represents and why its position matters.

5. **Source everything.** Every component, edge and metric gets
   `source.section` + `source.evidence`. Anything the post implies but
   never says is `confidence: "inferred"` — it renders dashed. Questions a
   reader would have that the post doesn't answer go in `unknowns`.

6. **Validate and render.**
   ```bash
   python scripts/render.py <company>-<slug>.json
   ```
   Fix every error. Treat warnings as review notes and fix them unless you
   have a reason. Re-run until clean.

7. **Self-review** against the checklist below, then deliver the JSON and
   the HTML. Mention anything you marked inferred and anything in
   `unknowns`, so the human reviewer knows where to look.

## Rules

- **Faithful beats impressive.** A diagram looks authoritative, so a wrong
  box misleads more than a wrong sentence. If you aren't sure a component
  exists, leave it out or mark it inferred. Never add components from
  general knowledge of the company (e.g. "Discord uses Elixir") unless this
  post says so.
- **Numbers are copied, never rounded or converted.** "40–125ms" stays
  "40–125ms". If the post contradicts itself, use the clearer figure and
  note the contradiction in `unknowns`.
- **Your words, not theirs.** `hook`, `tldr`, `narrative` and `takeaways`
  are written fresh — explain, don't excerpt. `evidence` may quote, but
  under 15 words. Never copy paragraphs. The page links to the original
  and should make people want to read it, not replace it.
- **Write for a smart reader who isn't a specialist.** Define jargon the
  first time in a few words ("tombstones — markers left by deletes").
  Short sentences. No hype ("revolutionary", "game-changing").
- **The visual carries the idea.** In an architecture, each stage should
  change something visible: a box, a flow, or a callout. If two consecutive
  stages look identical, merge them. In a comparison, every card should make
  a genuinely different choice legible. In a bitfield, the segment widths
  must communicate the real proportions.

## What makes the page good

The page (`assets/template.html`) follows a Notion-style system: warm paper
canvas, white hairline cards, one blue action, accent-coloured cards. Don't
fight it with your content; feed it well:

- **Hook = tension in one line.** Before → after, ideally with a number:
  "177 nodes and constant pages; a Rust layer and a nine-day migration fixed it."
  Not a summary of the topic.
- **`post.highlight`** — pick the one word of the title that carries the
  story ("Trillions", "rate limiters"). It must appear verbatim in the title.
- **TL;DR reads top to bottom as the whole story** in ≤ 25 words a bullet.
  Don't repeat numbers the outcome cards already show unless they're the point.
- **`problem`** — for comparison and bitfield pages, always write it: the
  situation that forced the work. Without it those pages are a bare card grid.
- **Outcomes are the scoreboard.** 2–4 items, the headline numbers only.
  Short `after` values ("15ms", "nine days") render big; long ones don't.
- **Comparison cards** — give each a concrete `example` from the post and, if
  the post has one, a `metric`. A card with only a description is weak.
- **Stage narratives**: first sentence is the point, then why. 2–4 sentences.
  Edge labels ≤ 20 chars and callouts ≤ 32 chars, or the diagram gets crowded.
- **Takeaways are reusable lessons**, not a recap. **Unknowns are questions
  about the system**, never notes about your own tooling or fetch problems.

## Self-review checklist

- [ ] The selected visual grammar matches the post's central idea.
- [ ] For an architecture, every stage title alone tells the story top to bottom.
- [ ] For a comparison, every card answers both “what is it?” and “when is it useful?”
- [ ] For a bitfield, all segment widths add up exactly and their proportions are visible.
- [ ] Every number matches the post character for character.
- [ ] Every stated item's evidence can be found in the named section.
- [ ] Inferred items are marked, and there are few of them.
- [ ] No component comes from outside knowledge.
- [ ] Narratives explain *why*, not just *what*.
- [ ] `unknowns` lists the questions you had while reading.
- [ ] Open the HTML and look at it: hero, outcome cards, each stage of the diagram.
- [ ] render.py reports 0 errors; warnings addressed or deliberate.

## Naming

`<company>-<short-slug>.json`, lowercase, hyphens: `discord-trillions-of-messages.json`,
`figma-multiplayer.json`. The HTML gets the same name.
