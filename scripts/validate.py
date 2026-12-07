#!/usr/bin/env python3
"""Validate a blogsplain lesson post. Figure-type checks register in FIGURE_CHECKS."""
from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
from itertools import chain
from typing import Callable

SCHEMA_VERSION = "2"
STEP_KINDS = {"context", "problem", "mechanism", "change", "result"}
LINKS = {"so", "but", None}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")

Issue = tuple[str, str]  # (level, message) where level is "error" | "warn"

# figure type -> check(where, figure, post) -> issues. Filled by figure-type modules.
FIGURE_CHECKS: dict[str, Callable[[str, dict, dict], list[Issue]]] = {}


def err(msg: str) -> list[Issue]:
    return [("error", msg)]


def warn(msg: str) -> list[Issue]:
    return [("warn", msg)]


def words(text: str) -> int:
    return len(str(text).split())


def too_long(where: str, field: str, value: str | None, limit: int) -> list[Issue]:
    return warn(f"{where}: {field} is {len(value)} chars (limit {limit})") if value and len(value) > limit else []


def check_source(where: str, item: dict, required: bool) -> list[Issue]:
    src = item.get("source") or {}
    if not isinstance(src, dict):
        return err(f"{where}: source must be an object")
    issues: list[Issue] = []
    if "paraphrase" in src and not isinstance(src["paraphrase"], bool):
        issues += err(f"{where}: source.paraphrase must be true or false")
    missing = [k for k in ("section", "evidence") if not str(src.get(k, "")).strip()]
    if missing:
        return issues + (err(f"{where}: missing source.{', source.'.join(missing)}") if required else [])
    if src.get("url") and not str(src["url"]).startswith(("http://", "https://")):
        issues += err(f"{where}: source.url must start with http")
    if src.get("anchor") and not str(src["anchor"]).startswith("#"):
        issues += err(f"{where}: source.anchor must start with '#'")
    n = words(src["evidence"])
    if n > 25:
        return issues + err(f"{where}: evidence is {n} words (max 25) — paraphrase it")
    if n >= 15:
        issues += warn(f"{where}: evidence is {n} words — keep quotes under 15 words")
    return issues


def check_caption(where: str, item: dict) -> list[Issue]:
    """caption_note and illustrative, on a figure or (fallback) on its step."""
    note = item.get("caption_note")
    return list(chain(
        err(f"{where}: caption_note must be a string") if note is not None and not isinstance(note, str)
        else too_long(where, "caption_note", note, 80),
        err(f"{where}: illustrative must be true or false") if "illustrative" in item and not isinstance(item["illustrative"], bool) else [],
    ))


def check_figure(where: str, fig: object, post: dict) -> list[Issue]:
    if not isinstance(fig, dict):
        return err(f"{where}: figure must be an object")
    check = FIGURE_CHECKS.get(fig.get("type"))
    if not check:
        return err(f"{where}: figure type '{fig.get('type')}' is not supported")
    return check_caption(where, fig) + check(where, fig, post)


def check_metric(where: str, m: dict) -> list[Issue]:
    return list(chain(
        *(err(f"{where}: {k} must be a non-empty string") for k in ("label", "value")
          if not (isinstance(m.get(k), str) and m[k].strip())),
        err(f"{where}: previous must be a string") if "previous" in m and not isinstance(m["previous"], str) else [],
        check_source(where, m, required=True),
    ))


def check_term(i: int, t: dict) -> list[Issue]:
    where = f"term {i + 1}"
    if not isinstance(t, dict):
        return err(f"{where}: must be an object")
    return list(chain(
        *(err(f"{where}: {k} is required") for k in ("term", "plain") if not t.get(k)),
        check_source(where, t, required=True),
    ))


def check_step(i: int, s: dict, post: dict) -> list[Issue]:
    if not isinstance(s, dict):
        return err(f"step {i + 1}: must be an object")
    where = f"step '{s.get('id', i + 1)}'"
    return list(chain(
        err(f"{where}: id must match {ID_RE.pattern}") if not ID_RE.match(str(s.get("id", ""))) else [],
        err(f"{where}: kind '{s.get('kind')}' not in {sorted(STEP_KINDS)}") if s.get("kind") not in STEP_KINDS else [],
        err(f"{where}: takeaway is required") if not s.get("takeaway") else too_long(where, "takeaway", s["takeaway"], 110),
        err(f"{where}: explain is required") if not s.get("explain") else [],
        warn(f"{where}: explain is {words(s.get('explain', ''))} words (limit 80)") if words(s.get("explain", "")) > 80 else [],
        err(f"{where}: link must be 'so', 'but' or null") if s.get("link") not in LINKS else [],
        warn(f"{where}: link ('so' or 'but') missing") if i > 0 and not s.get("link") else [],
        check_caption(where, s),
        check_source(where, s, required=False),
        check_figure(where, s.get("figure"), post) if "figure" in s else err(f"{where}: exactly one figure is required"),
        check_metrics(where, s["metrics"]) if "metrics" in s else [],
    ))


def check_metrics(where: str, metrics: object) -> list[Issue]:
    items, bad = objs(where, "metric", metrics)
    return list(chain(bad, *(check_metric(f"{where} metric {i + 1}", m) for i, m in enumerate(items))))


def check_post(post: dict) -> list[Issue]:
    meta = post.get("post") or {}
    terms = post.get("terms") if isinstance(post.get("terms"), list) else []
    steps = post.get("steps") or []
    steps = steps if isinstance(steps, list) else []
    steps_d = [s for s in steps if isinstance(s, dict)]
    ids = [s.get("id") for s in steps_d]
    sb = post.get("scoreboard")
    return list(chain(
        err("schema_version 1 is no longer supported; see references/schema.md for v2") if str(post.get("schema_version")) == "1"
        else err(f"schema_version must be '{SCHEMA_VERSION}'") if str(post.get("schema_version")) != SCHEMA_VERSION else [],
        *(err(f"post.{k} is required") for k in ("title", "company", "url") if not meta.get(k)),
        err("post.url must start with http") if meta.get("url") and not str(meta["url"]).startswith("http") else [],
        err(f"post.highlight '{meta['highlight']}' is not in post.title") if meta.get("highlight") and meta["highlight"] not in str(meta.get("title", "")) else [],
        err("hook is required") if not post.get("hook") else [],
        warn(f"hook is {words(post.get('hook', ''))} words (limit 30)") if words(post.get("hook", "")) > 30 else [],
        err("question is required") if not post.get("question") else [],
        err(f"terms needs 2–6 entries, got {len(terms)}") if len(terms) > 6 else warn(f"terms needs 2–6 entries, got {len(terms)}") if len(terms) < 2 else [],
        *(check_term(i, t) for i, t in enumerate(terms)),
        err(f"need 5–14 steps, got {len(steps)}") if not 5 <= len(steps) <= 14 else [],
        *(err(f"duplicate step id '{i}'") for i in sorted({i for i in ids if ids.count(i) > 1}, key=str)),
        *(check_step(i, s, post) for i, s in enumerate(steps)),
        *(warn(f"steps '{a.get('id')}' and '{b.get('id')}' use the same figure") for a, b in zip(steps_d, steps_d[1:])
          if a.get("figure") is not None and a.get("figure") == b.get("figure")),
        *(err(f"{k} must be a list of strings") for k in ("takeaways", "unknowns")
          if k in post and not (isinstance(post[k], list) and all(isinstance(x, str) for x in post[k]))),
        [] if sb is None else err("scoreboard must be a bars figure") if not isinstance(sb, dict) or sb.get("type") != "bars"
        else check_figure("scoreboard", sb, post),
    ))


COMPONENT_KINDS = {"client", "lb", "service", "worker", "cache", "queue", "database", "storage", "external"}
CALLOUT_KINDS = {"problem", "fix", "note"}
CONFIDENCE = {"stated", "inferred"}
MESSAGE_KINDS = {"call", "return", "async", "note"}
FLOW_PATTERNS = {"spread", "hot", "fan_in", "fan_out", "queue"}


def objs(where: str, name: str, items: object) -> tuple[list[dict], list[Issue]]:
    """The dict items of a list field, plus an error per missing list or non-object item."""
    if not isinstance(items, list):
        return [], err(f"{where}: {name} must be a list")
    return [x for x in items if isinstance(x, dict)], [
        i for x in items if not isinstance(x, dict) for i in err(f"{where}: every {name} entry must be an object")]


def check_confidence(where: str, item: dict) -> list[Issue]:
    conf = item.get("confidence", "stated")
    if conf not in CONFIDENCE:
        return err(f"{where}: confidence '{conf}' not in {sorted(CONFIDENCE)}")
    return check_source(where, item, required=True)  # inferred items still point at the passage that implies them


def check_component(c: dict, n_layers: int) -> list[Issue]:
    where = f"component '{c.get('id', '?')}'"
    return list(chain(
        err(f"{where}: bad id") if not ID_RE.match(str(c.get("id", ""))) else [],
        err(f"{where}: label is required") if not c.get("label") else [],
        too_long(where, "label", c.get("label"), 22),
        too_long(where, "sublabel", c.get("sublabel"), 24),
        err(f"{where}: kind '{c.get('kind')}' not in {sorted(COMPONENT_KINDS)}") if c.get("kind") not in COMPONENT_KINDS else [],
        err(f"{where}: layer must be 0..{n_layers - 1}") if not (isinstance(c.get("layer"), int) and 0 <= c["layer"] < n_layers) else [],
        check_confidence(where, c),
    ))


def check_system(post: dict) -> list[Issue]:
    sysd = post["system"]
    if not isinstance(sysd, dict):
        return err("system must be an object")
    layers = sysd.get("layers")
    comps, bad = objs("system", "component", sysd.get("components"))
    ids = [c.get("id") for c in comps]
    shown = {i for _, f in all_figures(post) if isinstance(f, dict) and f.get("type") == "architecture"
             for i in (f.get("show") if isinstance(f.get("show"), list) else [])}
    return list(chain(
        bad,
        err("system.layers must be a non-empty list") if not isinstance(layers, list) or not layers else [],
        *(check_component(c, len(layers) if isinstance(layers, list) else 0) for c in comps),
        *(err(f"duplicate component id '{i}'") for i in sorted({i for i in ids if ids.count(i) > 1}, key=str)),
        *(err(f"component '{i}' is never shown in any architecture figure") for i in ids if i not in shown),
    ))


def all_figures(post: dict):
    for s in post.get("steps") if isinstance(post.get("steps"), list) else []:
        if isinstance(s, dict) and "figure" in s:
            yield s.get("id"), s["figure"]


def check_architecture(where: str, fig: dict, post: dict) -> list[Issue]:
    if not isinstance(post.get("system"), dict):
        return err(f"{where}: architecture figures need post.system")
    known = {c.get("id") for c in post["system"].get("components") or [] if isinstance(c, dict)}
    show = fig.get("show") if isinstance(fig.get("show"), list) else []
    shown = set(show)
    focus = fig.get("focus") if isinstance(fig.get("focus"), list) else []
    edges, bad_e = objs(where, "edge", fig.get("edges", []))
    callouts, bad_c = objs(where, "callout", fig.get("callouts", []))
    out: list[Issue] = list(chain(
        err(f"{where}: show must be a non-empty list") if not show else [],
        # past this a figure needs a guide to read: split it into two steps
        warn(f"{where}: shows {len(show)} components (limit 9): split it into two steps") if len(show) > 9 else [],
        warn(f"{where}: has {len(fig.get('edges') or [])} edges (limit 12): split it into two steps") if len(fig.get("edges") or []) > 12 else [],
        *(err(f"'{i}' is not in system.components") for i in show if i not in known),
        *(err(f"{where}: focus '{i}' is not in show") for i in focus if i not in shown),
        bad_e, bad_c,
    ))
    for e in edges:
        w = f"{where} edge {e.get('from')}→{e.get('to')}"
        out += list(chain(
            *(err(f"{w}: '{e.get(k)}' is not in show") for k in ("from", "to") if e.get(k) not in shown),
            err(f"{w}: animate must be true or false") if "animate" in e and not isinstance(e["animate"], bool) else [],
            too_long(w, "label", e.get("label"), 20),
            check_confidence(w, e),
        ))
    for c in callouts:
        out += list(chain(
            err(f"{where}: callout target '{c.get('on')}' is not in show") if c.get("on") not in shown else [],
            err(f"{where}: callout kind '{c.get('kind')}' not in {sorted(CALLOUT_KINDS)}") if c.get("kind") not in CALLOUT_KINDS else [],
            too_long(where, "callout text", c.get("text"), 32),
        ))
    return out + check_source(where, fig, required=False)


def check_ids(where: str, name: str, items: list[dict]) -> list[Issue]:
    ids = [x.get("id") for x in items]
    return list(chain(
        *(err(f"{where}: {name} id '{x.get('id')}' must match {ID_RE.pattern}") for x in items if not ID_RE.match(str(x.get("id", "")))),
        *(err(f"{where}: {name} '{x.get('id')}' needs a label") for x in items if not str(x.get("label") or "").strip()),
        *(err(f"{where}: duplicate {name} id '{i}'") for i in sorted({i for i in ids if ids.count(i) > 1}, key=str)),
    ))


def count(where: str, name: str, items: object, lo: int, hi: int) -> list[Issue]:
    n = len(items) if isinstance(items, list) else 0
    return err(f"{where}: {name} needs {lo}–{hi} entries, got {n}") if not lo <= n <= hi else []


def check_timed(w: str, item: dict, fig: dict) -> list[Issue]:
    """Message / transition: source required only when stated and the figure has no source of its own."""
    conf = item.get("confidence", "stated")
    if conf not in CONFIDENCE:
        return err(f"{w}: confidence '{conf}' not in {sorted(CONFIDENCE)}")
    return check_source(w, item, required=conf == "stated" and not fig.get("source"))


def check_sequence(where: str, fig: dict, post: dict) -> list[Issue]:
    actors, bad_a = objs(where, "actor", fig.get("actors"))
    msgs, bad_m = objs(where, "message", fig.get("messages"))
    aids = {a.get("id") for a in actors}
    out = list(chain(
        bad_a, bad_m,
        count(where, "actors", fig.get("actors"), 2, 5), count(where, "messages", fig.get("messages"), 2, 12),
        check_ids(where, "actor", actors),
        check_source(where, fig, required=False),
        *(too_long(f"{where} actor '{a.get('id')}'", "label", a.get("label"), 18) for a in actors),
    ))
    for i, m in enumerate(msgs):
        w = f"{where} message {i + 1}"
        out += list(chain(
            *(err(f"{w}: '{m.get(k)}' is not a declared actor") for k in ("from", "to") if m.get(k) not in aids),
            err(f"{w}: kind '{m.get('kind')}' not in {sorted(MESSAGE_KINDS)}") if m.get("kind") not in MESSAGE_KINDS else [],
            err(f"{w}: from and to must differ unless kind is note") if m.get("from") == m.get("to") and m.get("kind") != "note" else [],
            err(f"{w}: label is required") if not m.get("label") else too_long(w, "label", m["label"], 40),
            check_timed(w, m, fig),
        ))
    return out


def check_flow(where: str, fig: dict, post: dict) -> list[Issue]:
    srcs, bad_s = objs(where, "source node", fig.get("sources"))
    tgts, bad_t = objs(where, "target", fig.get("targets"))
    via = fig.get("via")
    pattern = fig.get("pattern")
    return list(chain(
        bad_s, bad_t,
        err(f"{where}: pattern '{pattern}' not in {sorted(FLOW_PATTERNS)}") if pattern not in FLOW_PATTERNS else [],
        count(where, "sources", fig.get("sources"), 1, 8), count(where, "targets", fig.get("targets"), 1, 8),
        check_ids(where, "source", srcs), check_ids(where, "target", tgts),
        err(f"{where}: via must be an object with id and label") if via is not None and not (isinstance(via, dict) and via.get("id") and via.get("label")) else [],
        err(f"{where}: hot '{fig.get('hot')}' is not a target id") if pattern == "hot" and fig.get("hot") not in {t.get("id") for t in tgts} else [],
        warn(f"{where}: hot is only used by pattern 'hot'") if "hot" in fig and pattern != "hot" else [],
        check_source(where, fig, required=False),
        *(too_long(f"{where} {k} '{n.get('id')}'", "label", n.get("label"), 18) for k, ns in (("source", srcs), ("target", tgts)) for n in ns),
        too_long(f"{where} via", "label", via.get("label"), 18) if isinstance(via, dict) else [],
    ))


def check_states(where: str, fig: dict, post: dict) -> list[Issue]:
    states, bad_s = objs(where, "state", fig.get("states"))
    trans, bad_t = objs(where, "transition", fig.get("transitions"))
    sids = {s.get("id") for s in states}
    out = list(chain(
        bad_s, bad_t,
        count(where, "states", fig.get("states"), 2, 6),
        check_ids(where, "state", states),
        err(f"{where}: current '{fig.get('current')}' is not in states") if fig.get("current") is not None and fig["current"] not in sids else [],
        check_source(where, fig, required=False),
        *(too_long(f"{where} state '{s.get('id')}'", "label", s.get("label"), 28) for s in states),
    ))
    for i, t in enumerate(trans):
        w = f"{where} transition {i + 1}"
        out += list(chain(
            *(err(f"{w}: '{t.get(k)}' is not in states") for k in ("from", "to") if t.get(k) not in sids),
            err(f"{w}: label is required") if not t.get("label") else too_long(w, "label", t["label"], 30),
            check_timed(w, t, fig),
        ))
    return out


FIGURE_CHECKS.update(architecture=check_architecture, sequence=check_sequence, flow=check_flow, states=check_states)


UNSAFE_SVG = re.compile(r"<script|\son\w+\s*=|href\s*=\s*[\"']?\s*(javascript:|https?:)|<foreignObject", re.I)


def is_num(x: object) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x >= 0


def check_layout(where: str, fig: dict, post: dict) -> list[Issue]:
    fields, bad = objs(where, "field", fig.get("fields"))
    total = fig.get("total")
    sizes = [f.get("size") for f in fields]
    out = list(chain(
        bad, count(where, "fields", fig.get("fields"), 1, 8),
        *(err(f"{where}: field '{f.get('label')}' needs a label and description") for f in fields
          if not (str(f.get("label") or "").strip() and str(f.get("description") or "").strip())),
        *(err(f"{where}: size must be a positive integer") for n in sizes
          if n is not None and not (isinstance(n, int) and not isinstance(n, bool) and n > 0)),
        check_source(where, fig, required=False),
        *(too_long(f"{where} field '{f.get('label')}'", "label", f.get("label"), 24) for f in fields),
    ))
    if total is None:
        return out
    if not isinstance(total, int) or isinstance(total, bool) or total <= 0:
        return out + err(f"{where}: total must be a positive integer")
    if any(n is None for n in sizes):
        return out + err(f"{where}: every field needs a size when total is set")
    if all(isinstance(n, int) for n in sizes) and sum(sizes) != total:
        out += err(f"{where}: field sizes sum to {sum(sizes)}, not total {total}")
    return out


def check_bars(where: str, fig: dict, post: dict) -> list[Issue]:
    items, bad = objs(where, "item", fig.get("items"))
    out = bad + count(where, "items", fig.get("items"), 1, 6)
    units = {i.get("unit") for i in items}
    if len(units) > 1:
        out += err(f"{where}: all items must share one unit, got {sorted(map(str, units))}")
    for i, it in enumerate(items):
        w = f"{where} item {i + 1}"
        out += list(chain(
            *(err(f"{w}: {k} is required") for k in ("label", "before", "after", "unit") if not str(it.get(k) or "").strip()),
            *(err(f"{w}: {k} must be a number >= 0 or [lo, hi] with lo <= hi") for k in ("before_n", "after_n")
              if not (is_num(it.get(k)) or (isinstance(it.get(k), list) and len(it[k]) == 2 and all(map(is_num, it[k])) and it[k][0] <= it[k][1]))),
            too_long(w, "unit", it.get("unit"), 12),
            check_source(w, it, required=True),
        ))
    return out


def check_table(where: str, fig: dict, post: dict) -> list[Issue]:
    cols = fig.get("columns")
    rows, bad = objs(where, "row", fig.get("rows"))
    n = len(cols) if isinstance(cols, list) else 0
    out = bad + count(where, "columns", cols, 2, 5) + count(where, "rows", fig.get("rows"), 1, 8)
    for i, r in enumerate(rows):
        w = f"{where} row {i + 1}"
        cells = r.get("cells")
        out += list(chain(
            err(f"{w}: has {len(cells) if isinstance(cells, list) else 0} cells, expected {n}") if not isinstance(cells, list) or len(cells) != n else [],
            check_source(w, r, required=not fig.get("source")),
        ))
    return out + check_source(where, fig, required=False)


def check_timeline(where: str, fig: dict, post: dict) -> list[Issue]:
    events, bad = objs(where, "event", fig.get("events"))
    out = bad + count(where, "events", fig.get("events"), 2, 8)
    for i, e in enumerate(events):
        w = f"{where} event {i + 1}"
        out += list(chain(
            *(err(f"{w}: {k} is required") for k in ("when", "label") if not str(e.get(k) or "").strip()),
            too_long(w, "when", e.get("when"), 20),
            check_source(w, e, required=True),
        ))
    return out


SVG_TAGS = {"svg", "g", "rect", "circle", "ellipse", "line", "polyline", "polygon", "path", "text", "tspan", "title", "desc"}
SVG_ATTRS = {"x", "y", "x1", "y1", "x2", "y2", "cx", "cy", "r", "rx", "ry", "width", "height", "d", "points", "transform",
             "viewBox", "fill", "stroke", "stroke-width", "stroke-dasharray", "stroke-linecap", "stroke-linejoin", "opacity",
             "fill-opacity", "stroke-opacity", "font-size", "font-weight", "font-family", "text-anchor", "dominant-baseline",
             "class", "id", "role", "aria-label", "xmlns", "preserveAspectRatio"}
BAD_VALUE = re.compile(r"url\(|javascript:|data:|@import|expression\(", re.I)


def check_svg(where: str, svg: str) -> list[Issue]:
    """Allowlist gate: UNSAFE_SVG is only a prefilter; the parsed tree must use allowed elements/attributes."""
    if UNSAFE_SVG.search(svg):
        return err(f"{where}: svg contains unsafe active content")
    # the parser drops these before the allowlist sees them, but the page's HTML parser would not
    if re.search(r"<[!?]", svg):
        return err(f"{where}: svg must not contain comments, CDATA, processing instructions or DOCTYPE ('<!' or '<?')")
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as e:
        return err(f"{where}: svg is not well-formed XML ({e})")
    out: list[Issue] = []
    for el in root.iter():
        tag = el.tag.rsplit("}", 1)[-1] if isinstance(el.tag, str) else str(el.tag)
        if tag not in SVG_TAGS or (el is root and tag != "svg"):
            out += err(f"{where}: svg element <{tag}> is not allowed (root must be svg)")
        for k, val in el.attrib.items():
            name = k.rsplit("}", 1)[-1]
            if name not in SVG_ATTRS:
                out += err(f"{where}: svg attribute '{name}' is not allowed")
            if BAD_VALUE.search(html.unescape(val)):
                out += err(f"{where}: svg attribute '{name}' has an unsafe value")
    return out


def check_custom(where: str, fig: dict, post: dict) -> list[Issue]:
    svg = fig.get("svg")
    return list(chain(
        warn(f"{where}: custom figure used"),
        err(f"{where}: svg must be a non-empty string") if not isinstance(svg, str) or not svg.strip()
        else check_svg(where, svg),
        check_source(where, fig, required=False),
    ))


FIGURE_CHECKS.update(layout=check_layout, bars=check_bars, table=check_table, timeline=check_timeline, custom=check_custom)


def validate(post: dict) -> list[Issue]:
    return check_post(post) + (check_system(post) if "system" in post else [])


def _words_only(text: str) -> str:
    # quote marks, dashes, markdown and line breaks differ between copies of a post; words don't
    return " ".join(re.findall(r"[a-z0-9]+", html.unescape(str(text)).lower()))


def _sources(node: object, path: str):
    if isinstance(node, dict):
        if isinstance(node.get("evidence"), str):
            yield path, node
        for k, v in node.items():
            yield from _sources(v, f"{path}.{k}" if path else k)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _sources(v, f"{path}[{i}]")


def check_evidence(post: dict, source_text: str) -> list[Issue]:
    """Error for every quoted evidence (not marked paraphrase) whose words aren't in the saved post."""
    text = f" {_words_only(source_text)} "
    issues: list[Issue] = []
    for where, src in _sources(post, ""):
        if src.get("paraphrase") is True:
            continue
        # "…" or "..." marks a cut: each piece must appear, in order
        pos = 0
        for piece in filter(None, (_words_only(p) for p in re.split(r"…|\.\.\.", src["evidence"]))):
            pos = text.find(f" {piece} ", pos)
            if pos < 0:
                issues += err(f"{where}: evidence not found in the source text: \"{src['evidence']}\"")
                break
    return issues
