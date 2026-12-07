<p align="center">
  <img src="docs/img/banner.png" alt="blogsplain: hard engineering posts, taught one figure at a time. A dense Discord blog post becomes step 6 of 12 in a visual lesson, with an architecture figure." width="100%">
</p>

<p align="center">
  <a href="https://github.com/amarlearning/blogsplain/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/amarlearning/blogsplain/test.yml?branch=main&style=flat-square&label=tests" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-PolyForm%20Noncommercial-0075de?style=flat-square" alt="PolyForm Noncommercial license"></a>
  <img src="https://img.shields.io/badge/agent-skill-ffb110?style=flat-square" alt="Agent skill">
  <img src="https://img.shields.io/badge/python-3.12%2B-62aef0?style=flat-square" alt="Python 3.12+">
  <img src="https://img.shields.io/badge/dependencies-none-02093a?style=flat-square" alt="No dependencies">
</p>

<p align="center">
  <b>Paste a link to a Discord, Stripe or Cloudflare engineering post.<br>
  Get back one page that teaches it, step by step, with animated figures.</b>
</p>

<p align="center">
  <a href="#get-started">Get started</a>&nbsp;&nbsp;&nbsp;
  <a href="#see-it">Examples</a>&nbsp;&nbsp;&nbsp;
  <a href="#accurate-by-design">Why you can trust it</a>&nbsp;&nbsp;&nbsp;
  <a href="#how-it-works">How it works</a>
</p>

---

## Get started

**1. Install it.** In Claude Code:

```
/plugin install blogsplain --marketplace amarlearning/blogsplain
```

<details>
<summary>Using Codex, Cursor, Gemini CLI or another agent?</summary>

blogsplain is a plain `SKILL.md` skill. Your agent needs to be able to fetch web pages and run
Python 3.12+. Codex, Cursor and Gemini CLI all load skills from `~/.agents/skills`:

```bash
git clone https://github.com/amarlearning/blogsplain ~/.agents/skills/blogsplain
```

To install it by hand in Claude Code, clone it into `~/.claude/skills/blogsplain` instead.

On older Claude Code versions, run `/plugin marketplace add amarlearning/blogsplain`, then
`/plugin install blogsplain@blogsplain`.
</details>

**2. Give your agent a post.**

> Explain this post visually: https://discord.com/blog/how-discord-stores-trillions-of-messages

**3. Open the page.** You get one HTML file, such as `discord-trillions-of-messages.html`, in
your current folder. It works offline and needs nothing installed.

## Why

Engineering blogs from Discord, Stripe, Uber or Cloudflare are some of the best learning
material on the internet. They are also dense: a wall of jargon, a couple of diagrams and
numbers you need context to read.

A summary doesn't fix that. It just makes the post shorter. **blogsplain teaches the post
instead.** You finish the page able to explain how the system works to a colleague, not just
knowing that it exists.

<p align="center">
  <img src="docs/img/lesson.gif" alt="A blogsplain step playing: a sequence figure draws three reads, a fast answer, then a late answer from a busy node, showing why quiet reads slowed down" width="760">
  <br>
  <sub>Step 4 of a lesson on Discord's message database. Each figure plays as you scroll to it. <a href="https://amarlearning.github.io/blogsplain/examples/discord-trillions-of-messages.html">Open the full lesson</a></sub>
</p>

## What you get

One self-contained HTML page per post, built like a good lesson:

- **A question you care about**, such as *"Why did Discord's message database keep paging
  on-call, and what finally made it calm?"*, answered up front in one line with the post's
  real numbers.
- **The words you'll need**, each with a plain meaning and a tiny example, before anything
  depends on them.
- **A chain of 5–14 steps.** Each step is one sentence of takeaway, a short explanation, and
  one figure that proves it. Steps connect with *so* and *but*, so you can read just the
  headlines and still follow the story.
- **Figures that move.** Architecture diagrams, request sequences, traffic flows, state
  changes, byte layouts, before/after bars, tables and timelines. Each figure animates once as
  you scroll to it, and Back / Next / Replay let you step through it at your own pace.

<p align="center">
  <img src="docs/img/step-change.png" alt="Step 6 of the Discord lesson: an architecture figure showing a Rust data-services layer between the API and Cassandra, with a cited quote underneath" width="760">
</p>

## Accurate by design

A pretty diagram that's wrong is worse than none. blogsplain is built to stay honest:

- **Every fact is sourced.** Each item in a figure links back to a verbatim quote from the post.
- **Guesses look like guesses.** Anything the post implies but never says is drawn dotted and
  lighter, so you can tell it apart at a glance.
- **Illustrations are labelled.** Animated traffic is tagged *"Illustration, not measured"*.
- **No post, no lesson.** If the full post can't be fetched, the skill stops instead of
  writing from memory.
- **A validator checks every lesson** for missing sources, malformed figures and overlong
  text before the page is written. Given the saved post, it also checks that every quote
  really appears in it.

## See it

Three finished lessons, live in your browser. Scroll, and use Back, Next and Replay on any figure.

| Lesson | What you'll learn |
| --- | --- |
| [Discord: storing trillions of messages](https://amarlearning.github.io/blogsplain/examples/discord-trillions-of-messages.html) | Why one busy channel could slow a 177-node Cassandra cluster, and how a Rust layer and ScyllaDB fixed it |
| [Stripe: rate limiters](https://amarlearning.github.io/blogsplain/examples/stripe-rate-limiters.html) | The four kinds of limiter Stripe runs, and how each protects the API |
| [Instagram: sharding and IDs](https://amarlearning.github.io/blogsplain/examples/instagram-sharding-ids.html) | How Instagram packs time, shard and sequence into one 64-bit ID |

## How it works

```
blog post ──▶ agent follows SKILL.md ──▶ lesson.json ──▶ validate.py ──▶ render.py ──▶ lesson.html ──▶ look.py
```

- [`SKILL.md`](SKILL.md) tells the agent how to read a post and build the lesson.
- [`scripts/validate.py`](scripts/validate.py) checks the lesson; [`scripts/render.py`](scripts/render.py)
  inlines the template and figure code into one file that works offline.
- [`scripts/look.py`](scripts/look.py) opens the page in headless Chrome at desktop and phone width and
  lists layout faults: figures that didn't draw, sideways scroll, overlapping or hidden labels,
  two arrows meeting a box at one point.
- [`assets/figures/`](assets/figures/) holds one small renderer per figure type.
- [`docs/design.md`](docs/design.md) explains the design and the research behind it.

### Render a lesson by hand

Lessons are plain JSON, so you can edit one and re-render it. Python 3.12+ is all you need;
there are no dependencies.

```bash
python3 scripts/render.py references/example-discord.json -o discord.html
```

Add `--source post.txt` (the post's saved text) to check every quote against the post.

The lesson format is documented in [`references/schema.md`](references/schema.md).

## Contributing

Issues and pull requests are welcome, especially new example lessons and new figure types.
Run the tests before you send a change:

```bash
python3 -m unittest discover tests
```

The browser tests use Google Chrome and are skipped if it isn't installed.

## Evals

[`evals/`](evals/) holds 20 test cases built on real posts (Discord, Stripe, Figma, Cloudflare, Meta, Notion
and more), including a roundup and a dead link where the skill must stop instead of writing a lesson. Before
you change `SKILL.md` or a figure renderer, run the skill on a few cases, then check each run against your
own copy of the post:

```bash
python3 evals/check_lesson.py <run-outputs-folder> <post.txt>
```

It checks that every number appears in the post, every quote is found in it, and `look.py` sees no layout
faults. Compare against the old skill to catch regressions; keep some cases unseen while you tune.

## License

[PolyForm Noncommercial 1.0.0](LICENSE). Free for personal use, study, research and non-profit
or educational organisations. Keep the `Required Notice:` line crediting the author with any copy
or change you share.

Commercial use needs permission: open an issue or get in touch through
[amarpandey.me](https://amarpandey.me). Copies published before 8 December 2026 were released under
MIT and stay under MIT.
