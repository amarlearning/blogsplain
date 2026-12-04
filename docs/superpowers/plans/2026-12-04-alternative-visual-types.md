# Alternative visual types Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Render comparison and bit-field explainers without forcing posts into an architecture story.

**Architecture:** Add an optional root `visual_type` that defaults to `architecture`. The Python validator branches into a compact visual-specific contract; the existing self-contained browser template selects an alternate renderer before initializing the architecture scrollytelling UI.

**Tech Stack:** Python 3 standard library (`unittest`), JSON, self-contained HTML/CSS/JavaScript.

**Spec:** `docs/superpowers/specs/2026-12-04-alternative-visual-types.md`

## Global Constraints

- Preserve valid architecture JSON with no `visual_type`.
- No third-party dependencies.
- Every comparison item and bit-field segment has a source.
- Validate bit-field widths exactly against `total_bits`.

## Review Focus

- Architecture posts remain rendered through the existing scrollytelling route.
- Alternative visual types cannot omit their required data or source evidence.
- Bit-field widths cannot silently under- or over-fill the declared ID width.
- Visual labels are escaped before entering HTML.
- Alternate renderers remain readable on narrow screens.

---

### Task 1: Validate alternative visual contracts

**Files:**
- Modify: `scripts/render.py`
- Modify: `references/schema.md`
- Modify: `tests/test_render.py`

- [ ] Write failing tests for a source-backed comparison fixture, missing comparison data, and a bit-field whose segments do not total `total_bits`.
- [ ] Run the focused tests and verify they fail.
- [ ] Add `visual_type` and visual-specific validation while keeping architecture as the default.
- [ ] Document the JSON contracts.
- [ ] Run `python3 -m unittest discover -s tests -v`.

### Task 2: Render comparison and bit-field visuals

**Files:**
- Modify: `assets/template.html`
- Modify: `tests/test_render.py`

- [ ] Write failing rendered-output tests for comparison cards and proportional bit segments.
- [ ] Run the focused tests and verify they fail.
- [ ] Add responsive, source-linked alternate renderers and route non-architecture posts before scrollytelling initialization.
- [ ] Run `python3 -m unittest discover -s tests -v` and a browser-script parse check.

### Task 3: Add and render Stripe and Instagram fixtures

**Files:**
- Create: `references/example-stripe.json`
- Create: `references/example-instagram.json`
- Create: `stripe-rate-limiters.html`
- Create: `instagram-sharding-ids.html`

- [ ] Create sourced fixtures from the original posts.
- [ ] Validate and render both fixtures.
- [ ] Run the full suite, all three fixture validation checks, and browser-script parse checks.
