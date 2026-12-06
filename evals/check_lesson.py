#!/usr/bin/env python3
"""Code checks for one blogsplain eval run (layer 1 of the evals).

    python3 evals/check_lesson.py <run-outputs-dir> <post-text-file> [--json]

<post-text-file> is our own copy of the post (fetched independently of the run),
so a run can't pass by checking against a source.txt it wrote itself.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.look import CHROME, faults  # noqa: E402

SKIP_KEYS = {"terms", "example", "evidence", "url", "published", "id", "anchor", "caption_note", "section", "author"}
# "terms": definitions are general knowledge ("p99 = 99 of every 100"), not claims about the post
NUM_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")


def norm(n: str) -> str:
    return n.replace(",", "").rstrip(".")


def lesson_numbers(node, path="") -> list[tuple[str, str]]:
    """(path, number) for every number the lesson states as fact: skips quotes, illustrations and flow figures."""
    out: list[tuple[str, str]] = []
    if isinstance(node, dict):
        if node.get("illustrative") is True or node.get("type") == "flow":
            return out
        if re.search(r"chart|diagram|image", str(node.get("caption_note", "")), re.I):
            return out  # ponytail: values taken from the post's images can't be in its text: check those by hand
        for k, v in node.items():
            if k in SKIP_KEYS:
                continue
            out += lesson_numbers(v, f"{path}.{k}")  # strings only: bar lengths (after_n...) are drawn from the labelled string
    elif isinstance(node, list):
        for i, v in enumerate(node):
            out += lesson_numbers(v, f"{path}[{i}]")
    elif isinstance(node, str):
        # "about 300ms" is a value read off a chart (SKILL.md step 1), never one quoted from the text
        out += [(path, m.group()) for m in NUM_RE.finditer(node)
                if not re.search(r"\b(about|around|roughly)\s+$", node[:m.start()], re.I)]
    return out


def check(outputs: Path, post_text: str) -> list[dict]:
    lessons = [p for p in outputs.glob("*.json") if p.name != "metrics.json"]
    results = []

    def add(text, passed, evidence):
        results.append({"text": text, "passed": bool(passed), "evidence": evidence})

    add("A lesson JSON and HTML page were produced", lessons and list(outputs.glob("*.html")),
        f"json: {[p.name for p in lessons]}, html: {[p.name for p in outputs.glob('*.html')]}")
    if not lessons:
        return results
    path = lessons[0]
    post = json.loads(path.read_text(encoding="utf-8"))

    with_source = outputs / "_truth.txt"
    with_source.write_text(post_text, encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "scripts/render.py"), str(path), "--check", "--source", str(with_source)],
                       capture_output=True, text=True)
    with_source.unlink()
    out = (r.stdout + r.stderr).strip()
    add("render.py --check passes with 0 errors against our own copy of the post", r.returncode == 0,
        "\n".join(out.splitlines()[-8:]))

    truth = {norm(n) for n in NUM_RE.findall(post_text)}
    # ponytail: single digits skipped (step labels, "2 servers" in prose); catches made-up multi-digit numbers only
    missing = [(p, n) for p, n in lesson_numbers(post) if len(norm(n)) > 1 and norm(n) not in truth]
    add("Every multi-digit number stated as fact appears in the post", not missing,
        "; ".join(f"{n} at {p}" for p, n in missing[:10]) or "all found")

    if CHROME:
        found = faults(path)
        add("look.py finds no layout faults (failed figures, sideways scroll, overlaps, hidden labels) at 1280px and 500px",
            not found, "\n".join(found[:10]) or "none")
    return results


if __name__ == "__main__":
    res = check(Path(sys.argv[1]), Path(sys.argv[2]).read_text(encoding="utf-8"))
    if "--json" in sys.argv:
        print(json.dumps(res, indent=2))
    else:
        for r in res:
            print(("PASS " if r["passed"] else "FAIL ") + r["text"] + "\n     " + r["evidence"].replace("\n", "\n     "))
