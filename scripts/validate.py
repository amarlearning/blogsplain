#!/usr/bin/env python3
"""Validate a blog-visual v2 lesson post. Figure-type checks register in FIGURE_CHECKS."""
from __future__ import annotations

import re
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


def check_figure(where: str, fig: object, post: dict) -> list[Issue]:
    if not isinstance(fig, dict):
        return err(f"{where}: figure must be an object")
    check = FIGURE_CHECKS.get(fig.get("type"))
    if not check:
        return err(f"{where}: figure type '{fig.get('type')}' is not supported")
    return check(where, fig, post)


def check_term(i: int, t: dict) -> list[Issue]:
    where = f"term {i + 1}"
    return list(chain(
        *(err(f"{where}: {k} is required") for k in ("term", "plain") if not t.get(k)),
        check_source(where, t, required=True),
    ))


def check_step(i: int, s: dict, post: dict) -> list[Issue]:
    where = f"step '{s.get('id', i + 1)}'"
    return list(chain(
        err(f"{where}: id must match {ID_RE.pattern}") if not ID_RE.match(str(s.get("id", ""))) else [],
        err(f"{where}: kind '{s.get('kind')}' not in {sorted(STEP_KINDS)}") if s.get("kind") not in STEP_KINDS else [],
        err(f"{where}: takeaway is required") if not s.get("takeaway") else too_long(where, "takeaway", s["takeaway"], 110),
        err(f"{where}: explain is required") if not s.get("explain") else [],
        warn(f"{where}: explain is {words(s.get('explain', ''))} words (limit 80)") if words(s.get("explain", "")) > 80 else [],
        err(f"{where}: link must be 'so', 'but' or null") if s.get("link") not in LINKS else [],
        warn(f"{where}: link ('so' or 'but') missing") if i > 0 and not s.get("link") else [],
        too_long(where, "caption_note", s.get("caption_note"), 80),
        err(f"{where}: illustrative must be true or false") if "illustrative" in s and not isinstance(s["illustrative"], bool) else [],
        check_source(where, s, required=False),
        check_figure(where, s.get("figure"), post) if "figure" in s else err(f"{where}: exactly one figure is required"),
    ))


def check_post(post: dict) -> list[Issue]:
    meta = post.get("post") or {}
    terms = post.get("terms") or []
    steps = post.get("steps") or []
    ids = [s.get("id") for s in steps]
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
        *(warn(f"steps '{a.get('id')}' and '{b.get('id')}' use the same figure") for a, b in zip(steps, steps[1:])
          if a.get("figure") is not None and a.get("figure") == b.get("figure")),
        *(err(f"{k} must be a list of strings") for k in ("takeaways", "unknowns")
          if k in post and not (isinstance(post[k], list) and all(isinstance(x, str) for x in post[k]))),
        [] if sb is None else err("scoreboard must be a bars figure") if not isinstance(sb, dict) or sb.get("type") != "bars"
        else check_figure("scoreboard", sb, post),
    ))


def validate(post: dict) -> list[Issue]:
    return check_post(post)
