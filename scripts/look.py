#!/usr/bin/env python3
"""Look at a rendered lesson in headless Chrome, at desktop and phone width, and list layout faults.

Usage:
    python look.py post.json

Reports, per width: a figure that failed to draw, a page that scrolls sideways, text that
overlaps other text, text hidden under a box or label pill, text cut off at a figure's edge, and two
arrows that meet a box at the same point.
Figures are checked on the frame they settle on (reduced motion), not mid-animation.
Exit code 0: no faults. 1: faults found. 2: no Chrome on this machine, so nothing was checked.
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import render as renderer  # noqa: E402

MAC_CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
CHROME = str(MAC_CHROME) if MAC_CHROME.exists() else next(
    filter(None, map(shutil.which, ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"))), None)
WIDTHS = {"desktop": 1280, "phone": 500}   # headless Chrome won't lay out narrower than ~500px

# Results come back through document.title: this script runs once window.__lessonReady is set.
PROBE = """<script>
setTimeout(() => {
  const figs = [...document.querySelectorAll(".fig")].map((f) => {
    const card = f.closest(".fig-card");
    const err = f.querySelector(".fig-error");
    return { type: f.dataset.type, ready: f.classList.contains("ready"), error: err ? err.textContent : null,
             frame: +f.dataset.frame, frames: +f.dataset.frames,
             controls: !!card.querySelector(".fig-controls:not([hidden])"),
             count: (card.querySelector(".fig-controls output") || {}).textContent || "" };
  });
  const out = window.__lessonReady
    ? { figs, steps: POST.steps.length + (POST.scoreboard ? 1 : 0),
        scrollWidth: document.documentElement.scrollWidth, clientWidth: document.documentElement.clientWidth,
        extra: window.__probe ? window.__probe() : null }
    : { error: window.__err || "not ready" };
  document.title = "RESULT:" + JSON.stringify(out);
}, WAIT);
</script>"""
CATCH = "<script>window.addEventListener('error', (e) => { window.__err = String(e.message); });</script>"

# text vs text, text under a solid shape (node box, callout, edge-label pill), text outside its svg
OVERLAP = """<script>window.__probe = () => {
  const out = [], hit = (A, B) => Math.min(A.right, B.right) - Math.max(A.left, B.left) > 3 && Math.min(A.bottom, B.bottom) - Math.max(A.top, B.top) > 3;
  const shown = (el) => { const s = getComputedStyle(el); return s.opacity !== "0" && s.visibility !== "hidden" && s.display !== "none"; };
  const say = (t) => JSON.stringify(t.textContent.trim().slice(0, 40));
  document.querySelectorAll(".fig").forEach((fig, i) => {
    const svg = fig.querySelector("svg"); if (!svg) return;
    const S = svg.getBoundingClientRect(), step = `step ${i + 1} (${fig.dataset.type})`;
    const texts = [...svg.querySelectorAll("text")].filter((t) => t.textContent.trim() && shown(t))
      .map((t) => [t, t.getBoundingClientRect()]).filter(([, b]) => b.width > 0);
    const solids = [...svg.querySelectorAll(".callout rect, .node rect.box, .elabel-bg")].filter(shown).map((r) => [r, r.getBoundingClientRect()]);
    texts.forEach(([t, b], a) => {
      if (b.left < S.left - 1 || b.right > S.right + 1 || b.top < S.top - 1 || b.bottom > S.bottom + 1) out.push(`${step}: ${say(t)} is cut off at the figure's edge`);
      texts.slice(a + 1).forEach(([u, c]) => hit(b, c) && out.push(`${step}: ${say(t)} overlaps ${say(u)}`));
      solids.forEach(([r, R]) => !r.parentNode.contains(t) && hit(b, R) && out.push(`${step}: ${say(t)} is hidden under ${r.closest("g").className.baseVal.trim() || "a box"} ${say(r.parentNode.querySelector("text") || r)}`));
    });
    // two arrows meeting a box at one point read as one arrow
    const ends = [...svg.querySelectorAll(".edge path")].flatMap((e) => [0, e.getTotalLength()].map((l) => e.getPointAtLength(l)));
    ends.forEach((p, a) => ends.slice(a + 1).some((q) => Math.hypot(p.x - q.x, p.y - q.y) < 2)
      && out.push(`${step}: two arrows meet a box at the same point (${Math.round(p.x)}, ${Math.round(p.y)})`));
  });
  return out;
};</script>"""


def load(path: Path, *flags: str, figures_js: str | None = None, probe: str = "", wait_ms: int = 0) -> dict:
    """Render the lesson, open it in headless Chrome and return what PROBE saw.
    wait_ms > 0 lets timers and IntersectionObserver run (virtual time) before the probe reads the page."""
    post = json.loads(path.read_text(encoding="utf-8"))
    page = renderer.render(post, renderer.TEMPLATE.read_text(encoding="utf-8"),
                           renderer.load_figures_js() if figures_js is None else figures_js)
    # use the installed Inter (if any) instead of racing a Google Fonts download
    page = re.sub(r'<link href="https://fonts\.googleapis[^>]*>', "", page)
    page = page.replace("<head>", "<head>" + CATCH, 1).replace("</body>", probe + PROBE.replace("WAIT", str(wait_ms)) + "</body>", 1)
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "page.html"
        out.write_text(page, encoding="utf-8")
        dom = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={d}/profile",
                              "--window-size=1280,900", *flags,
                              *([f"--virtual-time-budget={wait_ms + 2000}"] if wait_ms else []), "--dump-dom", out.as_uri()],
                             capture_output=True, text=True, timeout=90).stdout
    m = re.search(r"<title>RESULT:(.*?)</title>", dom, re.S)
    if not m:
        raise AssertionError(f"{path.name}: no probe result in DOM")
    result = json.loads(html.unescape(m.group(1)))
    if "error" in result:
        raise AssertionError(f"{path.name}: page did not initialise: {result['error']}")
    return result


def faults(path: Path) -> list[str]:
    out = []
    for name, width in WIDTHS.items():
        try:
            r = load(path, f"--window-size={width},900", "--force-prefers-reduced-motion", probe=OVERLAP)
        except AssertionError as e:
            return [f"{name}: {e}"]
        out += [f"{name}: step {i + 1} ({f['type']}) did not draw: {f['error'] or 'not ready'}"
                for i, f in enumerate(r["figs"]) if not f["ready"] or f["error"]]
        if r["scrollWidth"] > r["clientWidth"]:
            out.append(f"{name}: the page scrolls sideways ({r['scrollWidth']}px wide in a {r['clientWidth']}px window)")
        out += [f"{name}: {x}" for x in dict.fromkeys(r["extra"])]
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 1 or argv[0] in ("-h", "--help"):
        print(__doc__, file=sys.stderr)
        return 0 if argv[:1] in (["-h"], ["--help"]) else 2
    if not CHROME:
        print("no Chrome or Chromium found: nothing checked. Open the HTML yourself, or say in the "
              "delivery note that the figures weren't looked at.", file=sys.stderr)
        return 2
    found = faults(Path(argv[0]))
    for f in found:
        print(f"FAULT  {f}", file=sys.stderr)
    print(f"{len(found)} layout fault(s) at {' and '.join(f'{n} ({w}px)' for n, w in WIDTHS.items())}", file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
