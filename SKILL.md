---
name: blogsplain
description: Turn an advanced or intermediate engineering blog post (Discord, Stripe, Uber, Figma, Cloudflare, Netflix...) into a visual lesson - a chain of plain-language steps, each proved by one accurate, sourced, animated figure (architecture, sequence, flow, states, layout, bars, table, timeline). Use when given a tech blog URL and asked to visualize it, explain it visually, teach it, or make it digestible.
---

# blogsplain

Turns one engineering post into one JSON file (the lesson) and one self-contained HTML page.
The goal is to **teach, not summarise**: a reader should finish able to explain the mechanism
to a colleague. Each step is one takeaway sentence, a short plain explanation, and one figure
that proves the takeaway.

Paths below are relative to this skill's folder (the folder holding this SKILL.md), written
`<skill>/…`. Run commands from the user's working folder and save the lesson files there.

Files:
- `references/schema.md` — every field and limit. Read it before writing JSON.
- `references/explainer-principles.md` — why lessons are built this way, and the table for picking figures.
- `references/example-discord.json` — read once to calibrate tone, length and detail.
  `example-stripe.json` and `example-instagram.json` show tables, states and paraphrased evidence.
- `scripts/render.py` — validates the JSON and writes the HTML.
- `scripts/look.py` — opens the HTML in headless Chrome and lists layout faults.

## Workflow

1. **Fetch the full post and save its text** as `<company>-<slug>.source.txt`, the post's own
   words, not a summary. Read it for every heading in order, every named component, how
   requests flow, every number exactly as written, the problems, and each migration step.
   Diagrams and charts in posts are images, so the saved text misses them. When something the
   lesson needs is only in an image (often the results: a before/after graph, a latency chart)
   and you can view images, download that image into your working folder and look at it.
   Anything taken from an image gets the sentence or caption nearest the image as evidence, and
   its figure's `caption_note` says so ("from the post's diagram", "read from the post's chart"),
   since a reader can't find it in the post's text. A value read off a chart is an estimate:
   write it as one ("about 40ms"). If you can't view images, put the missing result in `unknowns`. If the post can't be
   fetched in full (truncated or unreachable), stop and tell the user: never write a lesson
   from memory, other summaries or partial text. If the page is gone (a 404), look for where it
   moved (the blog's own search, or a web search for its title or slug) and offer that URL, but
   don't use it until the user says it's the post they meant.

   **Then check there is one mechanism to teach.** A lesson follows one system through one
   chain of problems and fixes. A roundup, a list of launches, an announcement or a link
   collection gives each item a line and explains none, so it has no chain: stop, tell the user
   why, and suggest the linked deep-dive posts that would make good lessons. Don't build a
   lesson from the headlines, even with a warning on top. Use `"paraphrase": true` only for evidence in
   the fetched post that can't be quoted verbatim, and say so in your delivery note.

2. **Write the question and its answer.** `question` is what the post answers, from the
   reader's side ("Why did Discord's message database keep paging on-call, and what finally
   made it calm?"). `hook` answers it in one line, with the post's numbers.

3. **List the terms** a smart non-specialist would stumble on without (2–6): a plain meaning
   and a tiny concrete example each. Count them from the post, not to a number: go through the
   steps you plan and list each word a reader would have to stop on. A short post may need
   two; a dense one, six. A term earns its place only if a step uses it. Terms are the one place general knowledge is
   allowed: define the word, but add nothing about this company's system. Never introduce a new
   term inside a step that isn't here or explained on the spot.

4. **Draft the takeaway chain** before any figure: 5–14 sentences, simplest working setup
   first, one complication per step, each joined to the last by `so` or `but` (never "and then").
   **Read the takeaways alone, top to bottom: they must tell the whole story.** If one needs
   its explanation to make sense, rewrite it. Discord's chain, abbreviated:
   > Every read went from the API straight to one Cassandra cluster. → *so* Messages are filed
   > by channel and time window. → *but* When a huge server floods one channel, every read hits
   > the same few nodes. → *so* … → *so* Discord put a thin Rust layer between the API and Cassandra.

5. **Pick one figure per takeaway** by the shape of the idea, using the table in
   `explainer-principles.md` (its "flow simulation" and "mechanism figure" are both `flow`;
   "state machine" is `states`). The figure must *prove the caption*: if it can't show the
   takeaway's point, it's the wrong type. Then:
   - A fixed mapping (which shard lives on which server, which key goes to which node) is an
     `architecture` or `layout` figure, not flow `spread`: spread draws every route through one
     point and shows load, not ownership.
   - Something moving between owners or phases (a shard moving servers, a migration) is `states`.
   - `flow` is always an illustration: no numbers, and the page tags it "Illustration, not measured".
   - Several options with trade-offs → `table`; dated events → `timeline`; before vs after → `bars`.
   - Never repeat a figure's data in the next step; a new step shows something new. Use `custom` only when nothing else fits,
     and say so in the delivery note.

6. **Fill figures only with what the post states.** Every item gets a `source` whose evidence
   is a verbatim quote, under 15 words. Something the post implies but never says is
   `confidence: "inferred"` (it draws dotted and lighter). Inferred items should be few: don't
   add an arrow just to connect boxes or to show who calls whom when the post doesn't say. A
   box with no arrow is honest; a guessed arrow looks like a fact. A made-up scenario or value gets
   `illustrative: true` and a `caption_note` saying what's made up. Questions the post leaves
   open go in `unknowns`.

7. **Render, fix, look.**
   ```bash
   python3 <skill>/scripts/render.py <company>-<slug>.json --source <company>-<slug>.source.txt
   ```
   `--source` flags every quoted `evidence` that isn't in the saved post. Fix every error; fix
   warnings unless you have a reason. Then look at the page:
   ```bash
   python3 <skill>/scripts/look.py <company>-<slug>.json
   ```
   It opens the lesson in headless Chrome at desktop and phone width and lists figures that
   failed to draw, sideways scroll, overlapping text, labels hidden under a box and arrows that
   meet a box at the same point. Fix what it
   finds (shorter labels and callouts usually do it) and run it again. It can't judge whether a
   figure makes its point, so if you can open a browser, also check that each animation ends on
   a frame that shows the takeaway. Exit code 2 means no Chrome was found: say so in the delivery note.

## Rules

- **Never state a number or a reason the post doesn't.** A figure looks authoritative, so a
  wrong claim misleads more than a wrong sentence. Real slips caught in review:
  "the *biggest* cluster" when the post said "a big cluster"; "can buy *months*" when it said
  "buys us some time"; and "each node holds more disk, *so* fewer nodes" when the post gave a
  different reason (and the arithmetic didn't even support it). Copy the post's words, or leave it out.
- **Numbers are copied, never rounded or converted.** "40-125ms" stays "40-125ms". An estimate
  stays an estimate ("estimated time to copy"). If you must convert to draw a bar, say so in
  `caption_note` ("Three months drawn as 90 days"). A value read off a chart is the one
  number you write yourself: always "about", always noted as read from the post's chart.
- **No outside knowledge.** Don't add components or facts from what you know about the company.
- **Your words, not theirs.** `question`, `hook`, `takeaway`, `explain`, `takeaways` are written
  fresh, in short sentences. Only `evidence` quotes. Define jargon in a few words the first time.
- **Every step explains why**, not just what. First sentence is the point, then the reason.
- **Motion only where the idea is change** in time or space (requests travelling, load piling
  up, a phase advancing). Tables, layouts and timelines stay still.
- **Takeaways are reusable lessons**, not a recap. **Unknowns are questions about the system**,
  never notes about your tooling.

## Before you deliver

- [ ] The post teaches one mechanism (not a roundup or announcement list).
- [ ] The takeaways, read alone, tell the whole story, joined by so/but.
- [ ] Every figure proves its step's takeaway; no step repeats its neighbour's figure data.
- [ ] Every number matches the post character for character.
- [ ] No adjective, duration or reason that isn't in the post.
- [ ] Every evidence is verbatim and findable in its section, or marked `paraphrase`.
- [ ] Inferred items are marked and few (no guessed arrows); made-up scenarios are `illustrative` with a `caption_note`.
- [ ] Only the terms a reader would stop on, counted from this post; each used in a step; no step leans on an undefined term.
- [ ] render.py with `--source`: 0 errors; warnings fixed or deliberate.
- [ ] look.py: 0 layout faults (or the delivery note says Chrome wasn't available).
- [ ] Results shown only in the post's charts were read (as estimates) or listed in `unknowns`.
- [ ] Delivery note lists: anything inferred, anything paraphrased or unfetched, any `custom` figure, and the `unknowns`.

## Naming

`<company>-<short-slug>.json`, lowercase with hyphens (`discord-trillions-of-messages.json`).
The HTML and the saved post text (`.source.txt`) get the same name.
