#!/usr/bin/env python3
"""Validate a blogsplain lesson JSON and render it into one self-contained HTML page.

Usage:
    python render.py post.json            # validate, then write post.html next to it
    python render.py post.json -o out.html
    python render.py post.json --check    # validate only
    python render.py post.json --source post.source.txt  # also check quotes against the saved post

Exit code 1 if validation finds errors. Warnings are printed but do not block.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Iterable

sys.path.insert(0, str(Path(__file__).parent))
from validate import Issue, check_evidence, validate  # noqa: E402

ASSETS = Path(__file__).resolve().parent.parent / "assets"
TEMPLATE = ASSETS / "template.html"
FIGURES_DIR = ASSETS / "figures"
PLACEHOLDER = "/*__POST_JSON__*/null"
FIGURES_PLACEHOLDER = "/*__FIGURES__*/"
TITLE_PLACEHOLDER = "{{TITLE}}"
PLACEHOLDERS = re.compile("|".join(map(re.escape, (PLACEHOLDER, FIGURES_PLACEHOLDER, TITLE_PLACEHOLDER))))


def load_figures_js() -> str:
    files = sorted(FIGURES_DIR.glob("*.js"), key=lambda p: (p.name != "_registry.js", p.name))
    return "\n".join(p.read_text(encoding="utf-8") for p in files)


def render(post: dict, template: str, figures_js: str) -> str:
    if "</script" in figures_js.lower():
        raise ValueError("figure JS contains '</script', which would end the inline script early")
    # every "<" escaped, so no "</script" or "<!--" in a JSON string can change how the inline script parses
    payload = (json.dumps(post, ensure_ascii=False).replace("<", "\\u003c")
               .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))
    title = post["post"]["title"].replace("&", "&amp;").replace("<", "&lt;")
    values = {PLACEHOLDER: payload, FIGURES_PLACEHOLDER: figures_js, TITLE_PLACEHOLDER: title}
    # one pass: inserted text is never scanned again for placeholders
    return PLACEHOLDERS.sub(lambda m: values[m.group(0)], template)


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
    ap.add_argument("--source", type=Path, help="saved text of the post: every quoted evidence must appear in it")
    args = ap.parse_args(argv)

    try:
        post = json.loads(args.post.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"ERROR  {args.post} is not valid JSON: {e}", file=sys.stderr)
        return 1

    issues = validate(post)
    if args.source:
        issues += check_evidence(post, args.source.read_text(encoding="utf-8"))
    if report(issues):
        return 1
    if args.check:
        return 0

    out = args.out or args.post.with_suffix(".html")
    out.write_text(render(post, TEMPLATE.read_text(encoding="utf-8"), load_figures_js()), encoding="utf-8")
    print(f"wrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
