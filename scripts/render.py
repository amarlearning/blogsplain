#!/usr/bin/env python3
"""Validate a blog-visual post JSON and render it into one self-contained HTML page.

Usage:
    python render.py post.json            # validate, then write post.html next to it
    python render.py post.json -o out.html
    python render.py post.json --check    # validate only

Exit code 1 if validation finds errors. Warnings are printed but do not block.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from itertools import chain
from pathlib import Path
from typing import Iterable

SCHEMA_VERSION = "1"
COMPONENT_KINDS = {"client", "lb", "service", "worker", "cache", "queue", "database", "storage", "external"}
STAGE_KINDS = {"context", "before", "breaking_point", "change", "after", "deep_dive"}
EDGE_STYLES = {"sync", "async", "replication", "migration"}
CALLOUT_KINDS = {"problem", "fix", "note"}
CONFIDENCE = {"stated", "inferred"}
OUTCOME_TRENDS = {"improved", "neutral", "tradeoff"}
MECHANISM_TYPES = {"fan_in"}
VISUAL_TYPES = {"architecture", "comparison", "bitfield"}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "template.html"
PLACEHOLDER = "/*__POST_JSON__*/null"

Issue = tuple[str, str]  # (level, message) where level is "error" | "warn"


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
    missing = [k for k in ("section", "evidence") if not str(src.get(k, "")).strip()]
    if missing:
        return err(f"{where}: missing source.{', source.'.join(missing)}") if required else []
    issues: list[Issue] = []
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


def check_confidence(where: str, item: dict) -> list[Issue]:
    conf = item.get("confidence", "stated")
    if conf not in CONFIDENCE:
        return err(f"{where}: confidence '{conf}' not in {sorted(CONFIDENCE)}")
    # inferred items still need a pointer to the passage that implies them
    return check_source(where, item, required=True)


def check_post(post: dict) -> list[Issue]:
    meta = post.get("post") or {}
    visual_type = post.get("visual_type", "architecture")
    return list(chain(
        err(f"schema_version must be '{SCHEMA_VERSION}'") if str(post.get("schema_version")) != SCHEMA_VERSION else [],
        err(f"visual_type '{visual_type}' not in {sorted(VISUAL_TYPES)}") if visual_type not in VISUAL_TYPES else [],
        *(err(f"post.{k} is required") for k in ("title", "company", "url") if not meta.get(k)),
        err("post.url must start with http") if meta.get("url") and not str(meta["url"]).startswith("http") else [],
        err("hook is required") if not post.get("hook") else [],
        warn(f"hook is {words(post.get('hook', ''))} words (limit 30)") if words(post.get("hook", "")) > 30 else [],
        err("tldr needs 1–5 bullets") if not 1 <= len(post.get("tldr") or []) <= 5 else [],
        *(warn(f"tldr bullet is {words(t)} words (limit 25): '{str(t)[:40]}…'") for t in post.get("tldr") or [] if words(t) > 25),
        err(f"post.highlight '{meta['highlight']}' is not in post.title") if meta.get("highlight") and meta["highlight"] not in str(meta.get("title", "")) else [],
        warn(f"problem is {words(post['problem'])} words (limit 90)") if words(post.get("problem", "")) > 90 else [],
        warn("no problem: comparison and bitfield pages read thin without the situation that forced the work")
        if visual_type != "architecture" and not post.get("problem") else [],
        err("layers must be a non-empty list") if visual_type == "architecture" and not post.get("layers") else [],
    ))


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


def check_edge(where: str, e: dict, shown: set[str]) -> list[Issue]:
    w = f"{where} edge {e.get('from')}→{e.get('to')}"
    return list(chain(
        *(err(f"{w}: '{e.get(k)}' is not in show") for k in ("from", "to") if e.get(k) not in shown),
        err(f"{w}: style '{e.get('style')}' not in {sorted(EDGE_STYLES)}") if e.get("style", "sync") not in EDGE_STYLES else [],
        too_long(w, "label", e.get("label"), 20),
        check_confidence(w, e),
    ))


def check_mechanism(where: str, mechanism: object) -> list[Issue]:
    if not isinstance(mechanism, dict):
        return err(f"{where}: mechanism must be an object")
    return list(chain(
        err(f"{where}: mechanism.type '{mechanism.get('type')}' not in {sorted(MECHANISM_TYPES)}")
        if mechanism.get("type") not in MECHANISM_TYPES else [],
        *(err(f"{where}: mechanism.{field} is required") for field in ("title", "input", "process", "output") if not mechanism.get(field)),
        check_source(f"{where} mechanism", mechanism, required=True),
    ))


def check_stage(s: dict, ids: set[str]) -> list[Issue]:
    where = f"stage '{s.get('id', '?')}'"
    show = s.get("show") or []
    shown = set(show)
    return list(chain(
        err(f"{where}: kind '{s.get('kind')}' not in {sorted(STAGE_KINDS)}") if s.get("kind") not in STAGE_KINDS else [],
        err(f"{where}: title is required") if not s.get("title") else [],
        too_long(where, "title", s.get("title"), 60),
        err(f"{where}: narrative is required") if not s.get("narrative") else [],
        warn(f"{where}: narrative is {words(s.get('narrative', ''))} words (limit 80)") if words(s.get("narrative", "")) > 80 else [],
        *(err(f"{where}: show has unknown id '{i}'") for i in show if i not in ids),
        *(err(f"{where}: focus '{i}' is not in show") for i in s.get("focus") or [] if i not in shown),
        warn(f"{where}: no focus") if not s.get("focus") else [],
        warn(f"{where}: shows {len(show)} components but no edges") if len(show) > 1 and not s.get("edges") else [],
        *(check_edge(where, e, shown) for e in s.get("edges") or []),
        check_mechanism(where, s["mechanism"]) if "mechanism" in s else [],
        *(err(f"{where}: callout target '{c.get('on')}' is not in show") for c in s.get("callouts") or [] if c.get("on") not in shown),
        *(err(f"{where}: callout kind '{c.get('kind')}' not in {sorted(CALLOUT_KINDS)}") for c in s.get("callouts") or [] if c.get("kind") not in CALLOUT_KINDS),
        *(too_long(where, "callout text", c.get("text"), 32) for c in s.get("callouts") or []),
        *(check_source(f"{where} metric '{m.get('label')}'", m, required=True) for m in s.get("metrics") or []),
        check_source(where, s, required=False),
    ))


def check_story(post: dict) -> list[Issue]:
    stages = post.get("stages") or []
    comps = post.get("components") or []
    ids = [c.get("id") for c in comps]
    shown_anywhere = set(chain.from_iterable(s.get("show") or [] for s in stages))
    kinds = {s.get("kind") for s in stages}
    stage_ids = [s.get("id") for s in stages]
    return list(chain(
        err(f"need 3–8 stages, found {len(stages)}") if not 3 <= len(stages) <= 8 else [],
        *(err(f"duplicate component id '{i}'") for i in sorted({i for i in ids if ids.count(i) > 1})),
        *(err(f"duplicate stage id '{i}'") for i in sorted({i for i in stage_ids if stage_ids.count(i) > 1})),
        *(err(f"component '{i}' is never shown in any stage") for i in ids if i not in shown_anywhere),
        warn("no breaking_point stage — is there really no problem in this story?") if "breaking_point" not in kinds else [],
        warn("no after stage — readers want to see where it ended up") if "after" not in kinds else [],
    ))


def check_outcomes(post: dict) -> list[Issue]:
    outcomes = post.get("outcomes")
    if outcomes is None:
        return []
    if not isinstance(outcomes, dict):
        return err("outcomes must be an object")
    items = outcomes.get("items") or []
    issues = list(chain(
        err("outcomes.title is required") if not outcomes.get("title") else [],
        err("outcomes.summary is required") if not outcomes.get("summary") else [],
        err("outcomes.items needs 1–4 comparisons") if not 1 <= len(items) <= 4 else [],
    ))
    for item in items:
        where = f"outcome '{item.get('label', '?')}'"
        issues += list(chain(
            err(f"{where}: label is required") if not item.get("label") else [],
            err(f"{where}: before is required") if not item.get("before") else [],
            err(f"{where}: after is required") if not item.get("after") else [],
            err(f"{where}: trend '{item.get('trend')}' not in {sorted(OUTCOME_TRENDS)}")
            if item.get("trend") and item["trend"] not in OUTCOME_TRENDS else [],
            check_source(where, item, required=True),
        ))
    return issues


def check_visual(post: dict) -> list[Issue]:
    visual_type = post.get("visual_type", "architecture")
    if visual_type == "architecture":
        return []
    visual = post.get("visual")
    if not isinstance(visual, dict):
        return err("visual must be an object")
    issues = list(chain(
        err("visual.title is required") if not visual.get("title") else [],
        err("visual.summary is required") if not visual.get("summary") else [],
    ))
    if visual_type == "comparison":
        items = visual.get("items")
        if not isinstance(items, list) or not 2 <= len(items) <= 6:
            return issues + err("visual.items needs 2–6 comparisons")
        for item in items:
            if not isinstance(item, dict):
                issues += err("comparison item must be an object")
                continue
            where = f"comparison item '{item.get('label', '?')}'"
            issues += list(chain(
                *(err(f"{where}: {field} is required") for field in ("label", "description", "best_for") if not item.get(field)),
                *(err(f"{where}: metric.{k} is required") for k in ("value", "label") if "metric" in item and not (item["metric"] or {}).get(k)),
                too_long(where, "metric.value", (item.get("metric") or {}).get("value"), 14),
                too_long(where, "example", item.get("example"), 140),
                check_source(where, item, required=True),
            ))
    if visual_type == "bitfield":
        total_bits, segments = visual.get("total_bits"), visual.get("segments")
        if not isinstance(total_bits, int) or total_bits <= 0:
            issues += err("visual.total_bits must be a positive integer")
        if not isinstance(segments, list) or not 2 <= len(segments) <= 8:
            return issues + err("visual.segments needs 2–8 segments")
        for segment in segments:
            if not isinstance(segment, dict):
                issues += err("bitfield segment must be an object")
                continue
            where = f"bitfield segment '{segment.get('label', '?')}'"
            issues += list(chain(
                *(err(f"{where}: {field} is required") for field in ("label", "description") if not segment.get(field)),
                err(f"{where}: bits must be a positive integer") if not isinstance(segment.get("bits"), int) or segment["bits"] <= 0 else [],
                check_source(where, segment, required=True),
            ))
        if isinstance(total_bits, int) and all(isinstance(s, dict) and isinstance(s.get("bits"), int) for s in segments):
            if sum(s["bits"] for s in segments) != total_bits:
                issues += err("visual.segments bits must add up to visual.total_bits")
    return issues


def validate(post: dict) -> list[Issue]:
    visual_type = post.get("visual_type", "architecture")
    n_layers = len(post.get("layers") or [])
    ids = {c.get("id") for c in post.get("components") or []}
    return list(chain(
        check_post(post),
        *(check_component(c, n_layers) for c in post.get("components") or []) if visual_type == "architecture" else [],
        *(check_stage(s, ids) for s in post.get("stages") or []) if visual_type == "architecture" else [],
        check_story(post) if visual_type == "architecture" else [],
        check_visual(post),
        check_outcomes(post),
    ))


def render(post: dict, template: str) -> str:
    # "</" inside a <script> would end it early; JSON allows the escaped form.
    payload = json.dumps(post, ensure_ascii=False).replace("</", "<\\/")
    title = post["post"]["title"].replace("&", "&amp;").replace("<", "&lt;")
    return template.replace(PLACEHOLDER, payload).replace("{{TITLE}}", title)


def report(issues: Iterable[Issue]) -> int:
    issues = list(issues)
    for level, msg in issues:
        print(f"{'ERROR' if level == 'error' else 'warn '}  {msg}", file=sys.stderr)
    errors = sum(1 for level, _ in issues if level == "error")
    warns = len(issues) - errors
    print(f"{errors} error(s), {warns} warning(s)", file=sys.stderr)
    return errors


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("post", type=Path)
    ap.add_argument("-o", "--out", type=Path)
    ap.add_argument("--check", action="store_true", help="validate only")
    args = ap.parse_args(argv)

    try:
        post = json.loads(args.post.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"ERROR  {args.post} is not valid JSON: {e}", file=sys.stderr)
        return 1

    if report(validate(post)):
        return 1
    if args.check:
        return 0

    out = args.out or args.post.with_suffix(".html")
    out.write_text(render(post, TEMPLATE.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"wrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
