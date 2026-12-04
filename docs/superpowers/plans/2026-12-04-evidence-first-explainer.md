# Evidence-first explainer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make generated blog explainers cite their evidence directly, foreground outcomes, and explain a key mechanism accessibly.

**Architecture:** Extend the JSON contract with optional source URLs/anchors, a root outcome scorecard, and a narrowly scoped `fan_in` mechanism. The Python validator remains the authority on content validity; the dependency-free HTML template renders optional enhancements while retaining backward compatibility.

**Tech Stack:** Python 3 standard library (`unittest`), JSON, self-contained HTML/CSS/SVG/JavaScript.

**Spec:** `docs/superpowers/specs/2026-12-04-evidence-first-explainer.md`

## Global Constraints

- Preserve schema version `"1"` and keep all existing valid example JSON valid.
- Keep source evidence under the existing 25-word hard limit.
- Use only the Python standard library and self-contained browser code.
- Test production behavior with `python3 -m unittest discover -s tests -v`.
- Do not add a new visual format or source-image extraction in this iteration.

## Review Focus

- A source without an explicit URL must safely link to the canonical post URL.
- A malformed source URL or anchor must be rejected before HTML is generated.
- An explainer without optional enhancements must retain its existing rendered behavior.
- `fan_in` content must be escaped so a blog's text cannot inject markup.
- Node details and motion must remain usable without hover or animation.

---

### Task 1: Validate and render evidence links and outcome scorecards

**Files:**
- Modify: `references/schema.md`
- Modify: `scripts/render.py`
- Modify: `assets/template.html`
- Modify: `references/example-discord.json`
- Create: `tests/test_render.py`

**Interfaces:**
- Consumes: existing post JSON and `render(post: dict, template: str) -> str`.
- Produces: optional `source.url`, `source.anchor`, and root `outcomes` in valid JSON; rendered citation links and outcome scorecard markup.

- [ ] **Step 1: Write failing validation and rendering tests**

```python
def test_source_anchor_must_start_with_hash():
    post = minimal_post_with_source(anchor="section")
    assert "source.anchor" in error_messages(validate(post))

def test_render_uses_source_anchor_or_canonical_post_url():
    html = render(post_with_outcomes_and_anchored_source(), TEMPLATE.read_text())
    assert 'href="https://example.test/post#results"' in html
    assert 'class="outcome-card"' in html
```

- [ ] **Step 2: Run the focused tests and verify they fail**

Run: `python3 -m unittest tests.test_render.RenderTests.test_source_anchor_must_start_with_hash tests.test_render.RenderTests.test_render_uses_source_anchor_or_canonical_post_url -v`

Expected: FAIL because optional source anchors and outcome markup do not exist.

- [ ] **Step 3: Extend the schema and validator**

Update `references/schema.md` with the optional source and outcome contracts. In `scripts/render.py`, validate optional `source.url` values as `http(s)` URLs, `source.anchor` values as `#` fragments, and 1–4 outcomes with required label/before/after/source plus optional allowed trend.

- [ ] **Step 4: Render sources and outcomes in the template**

Update source and metric rendering functions to create escaped outbound links using `source.url` or `post.url`, appending `source.anchor`. Render `outcomes` below the TL;DR as a responsive scorecard. Keep absent optional fields invisible.

- [ ] **Step 5: Add the Discord scorecard and source anchors**

Populate exact before/after figures for nodes, history-read p99, insert p99, and migration estimate, and add headings as anchors for its relevant sources.

- [ ] **Step 6: Run the focused and full suites**

Run: `python3 -m unittest discover -s tests -v && python3 scripts/render.py references/example-discord.json --check`

Expected: all tests pass and validation reports `0 error(s), 0 warning(s)`.

### Task 2: Add a sourced fan-in mechanism explainer

**Files:**
- Modify: `references/schema.md`
- Modify: `scripts/render.py`
- Modify: `assets/template.html`
- Modify: `references/example-discord.json`
- Modify: `tests/test_render.py`

**Interfaces:**
- Consumes: an optional stage `mechanism` object with `type`, three labels, and source.
- Produces: a validated, escaped `fan_in` mechanism card within the corresponding stage.

- [ ] **Step 1: Write failing mechanism tests**

```python
def test_fan_in_requires_three_labels_and_a_source():
    post = post_with_mechanism({"type": "fan_in", "title": "Coalesce"})
    assert "mechanism.input" in error_messages(validate(post))

def test_render_includes_escaped_fan_in_card():
    html = render(post_with_valid_fan_in(), TEMPLATE.read_text())
    assert 'class="mechanism fan-in"' in html
    assert '&lt;same row&gt;' in html
```

- [ ] **Step 2: Run the focused tests and verify they fail**

Run: `python3 -m unittest tests.test_render.RenderTests.test_fan_in_requires_three_labels_and_a_source tests.test_render.RenderTests.test_render_includes_escaped_fan_in_card -v`

Expected: FAIL because `mechanism` is not validated or rendered.

- [ ] **Step 3: Validate the `fan_in` contract**

Require `type: "fan_in"`, non-empty `title`, `input`, `process`, `output`, and valid source. Reject unknown mechanism types.

- [ ] **Step 4: Render the fan-in card**

Generate a compact SVG/HTML visual with several input dots converging on a worker card and one outbound query/shared-result label. Include a citation link, use escaped content, and render nothing when no mechanism exists.

- [ ] **Step 5: Add request coalescing to the Discord stage**

Use exact, source-backed language: multiple simultaneous requests for the same row become one worker task, one database query, and a returned row for every subscriber.

- [ ] **Step 6: Run the focused and full suites**

Run: `python3 -m unittest discover -s tests -v && python3 scripts/render.py references/example-discord.json --check`

Expected: all tests pass and validation reports `0 error(s), 0 warning(s)`.

### Task 3: Add accessible reader controls and regenerate the fixture

**Files:**
- Modify: `assets/template.html`
- Modify: `tests/test_render.py`
- Regenerate: `discord-trillions-of-messages.html`

**Interfaces:**
- Consumes: rendered stages/components and current `init(post)` browser lifecycle.
- Produces: stage navigation, click/keyboard component details, and reduced-motion styles without changing JSON requirements.

- [ ] **Step 1: Write failing template-contract tests**

```python
def test_template_has_non_hover_detail_controls_and_reduced_motion():
    html = render(minimal_valid_post(), TEMPLATE.read_text())
    assert 'button class="stage-nav"' in html
    assert 'keydown' in html
    assert '@media (prefers-reduced-motion: reduce)' in html
```

- [ ] **Step 2: Run the focused test and verify it fails**

Run: `python3 -m unittest tests.test_render.RenderTests.test_template_has_non_hover_detail_controls_and_reduced_motion -v`

Expected: FAIL because these controls are absent.

- [ ] **Step 3: Implement the controls in the template**

Add labeled stage buttons that invoke the existing stage activator; make rendered nodes focusable buttons with click/Enter/Space handling; expose details in a persistent card that Escape can close; add reduced-motion CSS for dots and transitions. Preserve normal scroll activation.

- [ ] **Step 4: Run the full suite and regenerate the committed example**

Run: `python3 -m unittest discover -s tests -v && python3 scripts/render.py references/example-discord.json -o discord-trillions-of-messages.html && python3 scripts/render.py references/example-discord.json --check`

Expected: all tests pass; generated HTML changes only through the renderer; validation reports `0 error(s), 0 warning(s)`.

## Self-review

- Spec coverage: Tasks 1–3 cover all goals; adaptive formats and source-image handling are explicitly excluded.
- Type consistency: `source`, `outcomes`, and `mechanism` names are shared consistently between schema, validator, template, fixture, and tests.
- Review focus: Tests in Tasks 1–3 cover fallback linking, malformed values, absent optional data, escaping, and non-hover/reduced-motion contracts.
- Proportion: The plan specifies only three independently testable units and leaves CSS/SVG implementation details to the executor.
