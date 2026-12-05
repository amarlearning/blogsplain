<h1 align="center">blogsplain</h1>

<p align="center">
  <b>Turn a hard engineering blog post into a visual lesson anyone can follow.</b><br>
  A Claude skill. Give it a link, get back one HTML page that teaches the post step by step.
</p>

<p align="center">
  <img src="docs/img/hero.png" alt="The opening of a blogsplain lesson on how Discord stores trillions of messages" width="800">
</p>

---

## Why

Engineering blogs from Discord, Stripe, Uber or Cloudflare are some of the best learning
material on the internet. They are also dense: a wall of jargon, a couple of diagrams and
numbers you need context to read.

A summary doesn't fix that. It just makes the post shorter. **blogsplain teaches the post
instead.** You finish the page able to explain how the system works to a colleague, not just
knowing that it exists.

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
  text before the page is written.

## See it

Three finished lessons live in [`examples/`](examples/). Download one and open it in your browser.

| Lesson | What you'll learn |
| --- | --- |
| [Discord: storing trillions of messages](examples/discord-trillions-of-messages.html) | Why one busy channel could slow a 177-node Cassandra cluster, and how a Rust layer and ScyllaDB fixed it |
| [Stripe: rate limiters](examples/stripe-rate-limiters.html) | The four kinds of limiter Stripe runs, and how each protects the API |
| [Instagram: sharding and IDs](examples/instagram-sharding-ids.html) | How Instagram packs time, shard and sequence into one 64-bit ID |

## Get started

**1. Install the skill** into your Claude skills folder:

```bash
git clone https://github.com/amarlearning/blogsplain ~/.claude/skills/blogsplain
```

**2. Ask Claude** with a link:

> Explain this post visually: https://discord.com/blog/how-discord-stores-trillions-of-messages

Claude reads the whole post, writes the lesson as JSON, checks it, and saves the HTML page.

### Render a lesson by hand

Lessons are plain JSON, so you can edit one and re-render it. Python 3.9+ is all you need;
there are no dependencies.

```bash
python3 scripts/render.py references/example-discord.json -o discord.html
```

The lesson format is documented in [`references/schema.md`](references/schema.md).

## How it works

```
blog post ──▶ Claude follows SKILL.md ──▶ lesson.json ──▶ validate.py ──▶ render.py ──▶ lesson.html
```

- [`SKILL.md`](SKILL.md) tells Claude how to read a post and build the lesson.
- [`scripts/validate.py`](scripts/validate.py) checks the lesson; [`scripts/render.py`](scripts/render.py)
  inlines the template and figure code into one file that works offline.
- [`assets/figures/`](assets/figures/) holds one small renderer per figure type.
- [`docs/design.md`](docs/design.md) explains the design and the research behind it.

## Contributing

Issues and pull requests are welcome, especially new example lessons and new figure types.
Run the tests before you send a change:

```bash
python3 -m unittest discover tests
```

The browser tests use Google Chrome and are skipped if it isn't installed.

## License

[MIT](LICENSE)
