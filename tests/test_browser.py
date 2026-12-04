"""Browser smoke tests: render lessons and load them in headless Chrome.

Results come back through document.title: a probe script appended to the page
collects the figure state once window.__lessonReady is set.
"""
import html
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts import render as renderer

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "lesson-all-figures.json"
MAC_CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
CHROME = str(MAC_CHROME) if MAC_CHROME.exists() else shutil.which("google-chrome")
REGISTERED = {p.stem for p in (ROOT / "assets" / "figures").glob("*.js") if p.name != "_registry.js"}

PROBE = """<script>
(() => {
  const figs = [...document.querySelectorAll(".fig")].map((f) => {
    const card = f.closest(".fig-card");
    const err = f.querySelector(".fig-error");
    return { type: f.dataset.type, ready: f.classList.contains("ready"), error: err ? err.textContent : null,
             frame: +f.dataset.frame, frames: +f.dataset.frames,
             controls: !!card.querySelector(".fig-controls:not([hidden])"),
             count: (card.querySelector(".fig-controls output") || {}).textContent || "" };
  });
  const out = window.__lessonReady
    ? { figs, steps: POST.steps.length + (POST.scoreboard ? 1 : 0), scrollWidth: document.documentElement.scrollWidth, innerWidth,
        extra: window.__probe ? window.__probe() : null }
    : { error: window.__err || "not ready" };
  document.title = "RESULT:" + JSON.stringify(out);
})();
</script>"""
CATCH = "<script>window.addEventListener('error', (e) => { window.__err = String(e.message); });</script>"


def lessons():
    """The fixture plus every example already on schema v2."""
    examples = [p for p in sorted((ROOT / "references").glob("example-*.json"))
                if json.loads(p.read_text(encoding="utf-8")).get("schema_version") == "2"]
    return [FIXTURE, *examples]


def load(path: Path, *flags: str, figures_js: str | None = None, probe: str = "") -> dict:
    post = json.loads(path.read_text(encoding="utf-8"))
    page = renderer.render(post, renderer.TEMPLATE.read_text(encoding="utf-8"),
                           renderer.load_figures_js() if figures_js is None else figures_js)
    page = page.replace("<head>", "<head>" + CATCH, 1).replace("</body>", probe + PROBE + "</body>", 1)
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "page.html"
        out.write_text(page, encoding="utf-8")
        dom = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={d}/profile",
                              "--window-size=1280,900", *flags, "--dump-dom", out.as_uri()],
                             capture_output=True, text=True, timeout=90).stdout
    m = re.search(r"<title>RESULT:(.*?)</title>", dom, re.S)
    if not m:
        raise AssertionError(f"{path.name}: no probe result in DOM")
    result = json.loads(html.unescape(m.group(1)))
    if "error" in result:
        raise AssertionError(f"{path.name}: page did not initialise: {result['error']}")
    return result


@unittest.skipUnless(CHROME, "Google Chrome not found")
class BrowserTests(unittest.TestCase):
    def test_every_figure_renders(self):
        for path in lessons():
            with self.subTest(path.name):
                r = load(path)
                self.assertEqual(len(r["figs"]), r["steps"])
                for f in r["figs"]:
                    if f["type"] in REGISTERED:
                        self.assertTrue(f["ready"], f)
                        self.assertIsNone(f["error"], f)
                    else:
                        self.assertEqual(f["error"], f"no renderer for {f['type']}")
                self.assertEqual(sum(f["ready"] for f in r["figs"]), sum(f["type"] in REGISTERED for f in r["figs"]))

    def test_examples_have_no_horizontal_overflow(self):
        for path in lessons():
            with self.subTest(path.name):
                r = load(path, "--window-size=500,900")
                self.assertLessEqual(r["scrollWidth"], r["innerWidth"])

    def test_reduced_motion_shows_final_frames(self):
        for path in lessons():
            with self.subTest(path.name):
                r = load(path, "--force-prefers-reduced-motion")
                for f in r["figs"]:
                    self.assertEqual(f["frame"], f["frames"] - 1, f)


# Stub renderers: every type gets 3 frames; "table" throws, to exercise the error path.
STUBS = """const FIGURES = {};
for (const t of ["architecture", "sequence", "flow", "states", "layout", "bars", "timeline", "custom"])
  FIGURES[t] = (fig, ctx) => ({ html: `<svg viewBox="0 0 10 10"><text>${ctx.esc(t)}</text></svg>`, frames: 3,
    show(root, frame) { root.dataset.shown = frame; } });
FIGURES.table = () => { throw new Error("boom"); };"""
CLICK = """<script>window.__probe = () => {
  const card = document.querySelectorAll(".fig-card")[1];
  card.querySelector('[data-act="next"]').click();
  const afterNext = card.querySelector(".fig").dataset.frame;
  card.querySelector('[data-act="back"]').dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight", bubbles: true }));
  return { afterNext, afterArrow: card.querySelector(".fig").dataset.frame };
};</script>"""


@unittest.skipUnless(CHROME, "Google Chrome not found")
class ControllerTests(unittest.TestCase):
    def test_controls_step_frames_and_errors_show(self):
        r = load(FIXTURE, figures_js=STUBS, probe=CLICK)
        table = [f for f in r["figs"] if f["type"] == "table"]
        self.assertEqual([f["error"] for f in table], ["boom"])
        others = [f for f in r["figs"] if f["type"] != "table"]
        self.assertTrue(all(f["ready"] and f["controls"] and f["frames"] == 3 for f in others), others)
        self.assertEqual(r["extra"], {"afterNext": "1", "afterArrow": "2"})

    def test_reduced_motion_lands_on_last_frame(self):
        r = load(FIXTURE, "--force-prefers-reduced-motion", figures_js=STUBS)
        ok = [f for f in r["figs"] if f["ready"]]
        self.assertTrue(ok and all(f["frame"] == 2 and f["count"] == "3 / 3" for f in ok), ok)


if __name__ == "__main__":
    unittest.main()
