"""Browser smoke tests: render lessons and load them in headless Chrome.

Results come back through document.title: a probe script appended to the page
collects the figure state once window.__lessonReady is set.
"""
from __future__ import annotations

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


def lessons():
    """The fixture plus every example already on schema v2."""
    examples = [p for p in sorted((ROOT / "references").glob("example-*.json"))
                if json.loads(p.read_text(encoding="utf-8")).get("schema_version") == "2"]
    return [FIXTURE, *examples]


def load(path: Path, *flags: str, figures_js: str | None = None, probe: str = "", wait_ms: int = 0) -> dict:
    """wait_ms > 0 lets timers and IntersectionObserver run (virtual time) before the probe reads the page."""
    post = json.loads(path.read_text(encoding="utf-8"))
    page = renderer.render(post, renderer.TEMPLATE.read_text(encoding="utf-8"),
                           renderer.load_figures_js() if figures_js is None else figures_js)
    # use the installed Inter (CI installs it) instead of racing a Google Fonts download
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
                self.assertLessEqual(r["scrollWidth"], r["clientWidth"])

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


# Arrow keys must keep stepping after the focused Back/Next button is disabled at an end.
KEYS = """<script>addEventListener("load", async () => {
  const card = document.querySelectorAll(".fig-card")[1], fig = card.querySelector(".fig");
  const frame = () => new Promise((ok) => setTimeout(ok, 100));
  const press = async (key) => { (document.activeElement || document.body).dispatchEvent(new KeyboardEvent("keydown", { key, bubbles: true })); await frame(); };
  // headless Chrome skips the focus fixup that drops a disabled button's focus to <body>, so check the cause:
  // focus must stay inside the card on an element that is not disabled.
  const state = () => ({ frame: fig.dataset.frame, focusUsable: card.contains(document.activeElement) && !document.activeElement.disabled });
  card.querySelector('[data-act="next"]').focus();
  for (const k of ["ArrowRight", "ArrowRight", "ArrowRight"]) await press(k);
  const atEnd = state();
  for (const k of ["ArrowLeft", "ArrowLeft", "ArrowLeft"]) await press(k);
  window.__keys = { atEnd, atStart: state() };
});
window.__probe = () => window.__keys || null;</script>"""

# The scoreboard loops and its start() and stop() both throw; the architecture figure below must still autoplay.
BAD_LOOP = STUBS + """
FIGURES.bars = () => ({ html: "<svg></svg>", frames: 1, loop: true, show() {},
  start() { throw new Error("start boom"); }, stop() { throw new Error("stop boom"); } });"""


@unittest.skipUnless(CHROME, "Google Chrome not found")
class ControllerIsolationTests(unittest.TestCase):
    def test_arrow_keys_survive_disabled_end_buttons(self):
        r = load(FIXTURE, figures_js=STUBS, probe=KEYS, wait_ms=1500)
        self.assertEqual(r["extra"], {"atEnd": {"frame": "2", "focusUsable": True},
                                      "atStart": {"frame": "0", "focusUsable": True}})

    def test_throwing_loop_does_not_stop_other_figures(self):
        r = load(FIXTURE, "--window-size=1280,2400", figures_js=BAD_LOOP, wait_ms=3000)
        bars, arch = r["figs"][0], r["figs"][1]
        self.assertEqual(bars["error"], "start boom")
        self.assertEqual(arch["type"], "architecture")
        self.assertEqual(arch["frame"], 2, arch)


# Architecture: nodes open a detail card on Enter, Escape closes it; ids carry the step index; dots start paused.
ARCH = """<script>window.__probe = () => {
  const fig = document.querySelector('.fig[data-type="architecture"]'), svg = fig.querySelector("svg");
  const node = fig.querySelector('.node[data-id="db"]'), detail = fig.querySelector(".detail");
  const key = (el, k) => el.dispatchEvent(new KeyboardEvent("keydown", { key: k, bubbles: true }));
  node.focus(); key(node, "Enter");
  const opened = !detail.hidden && detail.textContent.includes("Message store");
  key(detail.querySelector("button"), "Escape");
  return { opened, closed: detail.hidden, focusBack: document.activeElement === node,
           paused: svg.animationsPaused(), dots: fig.querySelectorAll(".dot").length,
           ids: [...svg.querySelectorAll("[id]")].map((e) => e.id),
           focus: fig.querySelectorAll(".node.focus").length, dim: fig.querySelectorAll(".node.dim").length,
           dimInferredOk: (() => { const ns = [...fig.querySelectorAll(".node")], op = (n) => +getComputedStyle(n).opacity;
             const a = ns[0], b = ns[1], was = [a.getAttribute("class"), b.getAttribute("class")];
             a.style.transition = b.style.transition = "none"; a.setAttribute("class", "node dim"); b.setAttribute("class", "node dim inferred");
             const ok = op(b) <= op(a); a.setAttribute("class", was[0]); b.setAttribute("class", was[1]); return ok; })(),
           dashed: fig.querySelectorAll(".edge.inferred").length, callouts: fig.querySelectorAll(".callout").length };
};</script>"""


@unittest.skipUnless(CHROME, "Google Chrome not found")
class ArchitectureTests(unittest.TestCase):
    def test_detail_card_ids_and_paused_loop(self):
        r = load(FIXTURE, probe=ARCH)
        i = next(n for n, s in enumerate(json.loads(FIXTURE.read_text(encoding="utf-8"))["steps"]) if s["figure"]["type"] == "architecture")
        self.assertEqual(r["extra"], {"opened": True, "closed": True, "focusBack": True, "paused": True, "dots": 6,
                                      "ids": [f"s{i}-arrow", f"s{i}-arrow-hot"], "focus": 1, "dim": 3, "dimInferredOk": True, "dashed": 1, "callouts": 1})


# Sequence: one row per message; frames step forward and back; labels never overlap or leave the frame.
SEQ = """<script>window.__probe = () => {
  const fig = document.querySelector('.fig[data-type="sequence"]'), card = fig.closest(".fig-card"), svg = fig.querySelector("svg");
  const click = (act, times) => { for (let i = 0; i < times; i++) card.querySelector(`[data-act="${act}"]`).click(); };
  const shown = () => [...fig.querySelectorAll(".msg")].filter((g) => g.style.opacity === "1").length;
  const box = (el) => el.getBoundingClientRect();
  const hit = (a, b) => a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5;
  const inside = (a, b) => a.left >= b.left - 0.5 && a.right <= b.right + 0.5 && a.top >= b.top - 0.5 && a.bottom <= b.bottom + 0.5;
  const start = shown();
  click("next", 3); const fwd = [fig.dataset.frame, shown()];
  click("back", 2); const back = [fig.dataset.frame, shown()];
  const labels = [...fig.querySelectorAll(".msg text")].map(box), heads = [...fig.querySelectorAll(".actor rect")].map(box);
  const frame = box(svg);
  return { start, fwd, back,
           kinds: ["call", "return", "async", "note"].map((k) => fig.querySelectorAll(`.msg.${k}`).length),
           inferred: fig.querySelectorAll(".msg.inferred").length,
           ids: [...svg.querySelectorAll("[id]")].map((e) => e.id),
           overlaps: labels.flatMap((a, i) => [...labels.slice(i + 1), ...heads].filter((b) => hit(a, b))).length,
           outside: [...labels, ...heads].filter((a) => !inside(a, frame)).length,
           headTextOut: [...fig.querySelectorAll(".actor")].filter((g) => !inside(box(g.querySelector("text")), box(g.querySelector("rect")))).length };
};</script>"""


@unittest.skipUnless(CHROME, "Google Chrome not found")
class SequenceTests(unittest.TestCase):
    def test_frames_kinds_and_label_layout(self):
        i = next(n for n, s in enumerate(json.loads(FIXTURE.read_text(encoding="utf-8"))["steps"]) if s["figure"]["type"] == "sequence")
        for width in (1280, 500):
            with self.subTest(width=width):
                r = load(FIXTURE, f"--window-size={width},900", probe=SEQ)["extra"]
                ids = r.pop("ids")
                self.assertTrue(ids and all(x.startswith(f"s{i}-") for x in ids), ids)
                self.assertEqual(r, {"start": 1, "fwd": ["3", 4], "back": ["1", 2], "kinds": [3, 3, 1, 1], "inferred": 2,
                                     "overlaps": 0, "outside": 0, "headTextOut": 0})


# Shared geometry for the figure probes below.
GEOM = """const box = (el) => el.getBoundingClientRect();
const hit = (a, b) => a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5;
const inside = (a, b) => a.left >= b.left - 0.5 && a.right <= b.right + 0.5 && a.top >= b.top - 0.5 && a.bottom <= b.bottom + 0.5;
const overlaps = (els) => { const r = els.map(box); return r.flatMap((a, i) => r.slice(i + 1).filter((b) => hit(a, b))).length; };
const mount = (type, fig, index) => {
  const root = document.createElement("div"); root.className = "fig"; root.dataset.type = type;
  root.style.width = document.querySelector(".fig").clientWidth + "px";
  document.body.appendChild(root);
  const r = FIGURES[type](fig, { post: POST, step: null, index, esc, srcHtml: (s) => srcHtml(s, POST), accent });
  root.innerHTML = r.html; r.show(root, 0, false);
  return { r, root, svg: root.querySelector("svg") };
};"""


# Architecture sizing and bounds: node labels render at 12–14px whatever the layer count, width or motion setting; callouts
# (two stacked above a top-row node, two below a bottom-row node) stay inside the SVG; a layer with no shown
# component gets no lane; positions stay fixed across figures.
ARCH_FIT = "<script>" + GEOM + """
window.__probe = () => {
  const label = (t) => +(t.getScreenCTM().a * parseFloat(getComputedStyle(t).fontSize)).toFixed(1);
  const sizes = [...document.querySelectorAll('.fig[data-type="architecture"] .node .label')].map(label);
  const two = (on) => [{ on, kind: "note", text: "first callout" }, { on, kind: "problem", text: "second callout" }];
  const fixture = POST.system && POST.system.components.some((c) => c.id === "clients");
  const below = fixture && mount("architecture", { type: "architecture", show: ["clients", "api", "cache", "db"],
    edges: [{ from: "api", to: "db" }, { from: "clients", to: "api" }], callouts: [...two("db"), ...two("clients")] }, 104);
  const part = fixture && mount("architecture", { type: "architecture", show: ["clients", "api"], edges: [{ from: "clients", to: "api" }] }, 105);
  const svgs = [...document.querySelectorAll('.fig[data-type="architecture"] svg')];
  const pos = (svg, id) => svg.querySelector(`.node[data-id="${id}"]`).getAttribute("transform");
  return { sizes,
    calloutsOut: svgs.flatMap((svg) => [...svg.querySelectorAll(".callout rect")].filter((c) => !inside(box(c), box(svg)))).length,
    ...(fixture && { callouts: below.svg.querySelectorAll(".callout").length,
      lanes: part.svg.querySelectorAll(".lane").length,
      titles: [...part.svg.querySelectorAll(".layer-title")].map((t) => t.textContent),
      fixed: pos(part.svg, "api") === pos(below.svg, "api") }) };
};</script>"""


@unittest.skipUnless(CHROME, "Google Chrome not found")
class ArchitectureLayoutTests(unittest.TestCase):
    def test_label_size_callout_bounds_and_empty_lanes(self):
        for path in lessons():
            for width, *flags in ((1366,), (500,), (1366, "--force-prefers-reduced-motion")):
                with self.subTest(path.name, width=width, flags=flags):
                    r = load(path, f"--window-size={width},900", *flags, probe=ARCH_FIT)["extra"]
                    for size in r["sizes"]:
                        self.assertTrue(11.5 <= size <= 15, r["sizes"])
                    self.assertEqual(r["calloutsOut"], 0)
                    if path == FIXTURE:
                        self.assertEqual(r["callouts"], 4)
                        self.assertEqual((r["lanes"], r["titles"], r["fixed"]), (2, ["Clients", "Services"], True))

# Flow: every pattern builds through the real renderer; dots sit along the paths while paused;
# start/stop drive the same animations (never doubled); labels stay in their boxes.
FLOW = "<script>" + GEOM + """
window.__probe = () => {
  const fixture = document.querySelector('.fig[data-type="flow"]'), card = fixture.closest(".fig-card");
  const n = (k, label) => Array.from({ length: k }, (_, i) => ({ id: `n${i}`, label: `${label} ${i + 1}` }));
  const figs = {
    spread: { sources: n(8, "Client"), targets: n(8, "Shard") },
    hot: { sources: n(3, "Reader"), targets: n(3, "Node") },
    fan_in: { sources: n(4, "Duplicate request"), targets: n(1, "Database"), via: { id: "v", label: "Request coalescer" } },
    fan_out: { sources: n(1, "Publisher"), targets: n(5, "Subscriber"), via: { id: "v", label: "Fan-out worker" } },
    queue: { sources: n(3, "Producer"), targets: n(2, "Consumer"), via: { id: "v", label: "Kafka topic with a long name" } },
  };
  const out = { fixture: { tagsInFig: fixture.querySelectorAll(".tag").length, footTag: (card.querySelector(".fig-foot .tag") || {}).textContent || "",
                           hot: [...fixture.querySelectorAll(".box.hot")].map((b) => b.closest("[data-id]").dataset.id),
                           anims: [...new Set(fixture.querySelector("svg").getAnimations({ subtree: true }).map((a) => a.playState))] } };
  Object.entries(figs).forEach(([pattern, f], k) => {
    const { r, root, svg } = mount("flow", { type: "flow", pattern, ...f }, 90 + k);
    const anims = () => svg.getAnimations({ subtree: true });
    const state = (s) => anims().length > 0 && anims().every((a) => a.playState === s);
    const dots = [...svg.querySelectorAll(".dot")];
    const shown = dots.filter((d) => +getComputedStyle(d).opacity > 0.5);
    const paused0 = state("paused"), count = anims().length;
    r.start(root); r.start(root);
    const running = state("running"), countAfter = anims().length;
    r.stop(root); const stopped = state("paused");
    r.start(root); const resumed = state("running"); r.stop(root);
    // stop at ten points across the cycle (mid-merge, mid-split, empty gaps included): the still frame is never empty
    const shownNow = () => dots.filter((d) => +getComputedStyle(d).opacity > 0.5).length;
    const emptyAfterStop = Array.from({ length: 10 }, (_, j) => {
      r.start(root);
      anims().forEach((a) => { a.currentTime = a.effect.getTiming().duration * j / 10; });
      r.stop(root);
      return shownNow();
    }).filter((x) => x === 0).length;
    const srcs = [...svg.querySelectorAll('.node.source rect.box')].map(box), tgts = [...svg.querySelectorAll('.node.target rect.box')].map(box);
    out[pattern] = {
      frames: r.frames, loop: r.loop, paused0, running, stopped, resumed, doubled: countAfter !== count,
      dotsShown: shown.length > 0, emptyAfterStop, dotsOut: shown.filter((d) => !inside(box(d), box(svg))).length,
      ids: [...svg.querySelectorAll("[id]")].every((e) => e.id.startsWith(`s${90 + k}-`)),
      textOut: [...svg.querySelectorAll(".node")].filter((g) => !inside(box(g.querySelector("text")), box(g.querySelector("rect.box")))).length,
      boxOverlap: overlaps([...svg.querySelectorAll(".node rect.box")]),
      order: matchMedia("(max-width: 900px)").matches ? Math.max(...srcs.map((b) => b.bottom)) < Math.min(...tgts.map((b) => b.top))
                                                   : Math.max(...srcs.map((b) => b.right)) < Math.min(...tgts.map((b) => b.left)),
      hot: [...svg.querySelectorAll(".box.hot")].map((b) => b.closest("[data-id]").dataset.id),
    };
  });
  return out;
};</script>"""


@unittest.skipUnless(CHROME, "Google Chrome not found")
class FlowTests(unittest.TestCase):
    def test_patterns_loop_snapshot_and_layout(self):
        for width in (1280, 500):
            with self.subTest(width=width):
                r = load(FIXTURE, f"--window-size={width},900", probe=FLOW)["extra"]
                fixture = r.pop("fixture")
                fixture.pop("anims")   # running or paused depends on scroll; see the next test
                self.assertEqual(fixture, {"tagsInFig": 0, "footTag": "Illustration, not measured", "hot": ["n1"]})
                for pattern, got in r.items():
                    with self.subTest(pattern=pattern):
                        self.assertEqual(got, {"frames": 1, "loop": True, "paused0": True, "running": True, "stopped": True, "resumed": True,
                                               "doubled": False, "dotsShown": True, "emptyAfterStop": 0, "dotsOut": 0, "ids": True, "textOut": 0, "boxOverlap": 0,
                                               "order": True, "hot": ["n0"] if pattern == "hot" else []})

    def test_loops_on_screen_and_holds_still_under_reduced_motion(self):
        # a 6000px window puts every figure on screen, so the controller starts the loop unless motion is reduced
        on = load(FIXTURE, "--window-size=1280,6000", probe=FLOW, wait_ms=1500)["extra"]["fixture"]
        still = load(FIXTURE, "--force-prefers-reduced-motion", "--window-size=1280,6000", probe=FLOW, wait_ms=1500)["extra"]["fixture"]
        self.assertEqual((on["anims"], still["anims"]), (["running"], ["paused"]))


# States: frames walk the states up to `current`; back-transitions arc; inferred draws dotted; labels never collide.
STATES = "<script>" + GEOM + """
window.__probe = () => {
  const fig = document.querySelector('.fig[data-type="states"]'), card = fig.closest(".fig-card"), svg = fig.querySelector("svg");
  const on = (root) => [...root.querySelectorAll(".state.on")].map((g) => g.dataset.id);
  const note = (root) => (root.querySelector(".state-note") || {}).textContent || "";
  const click = (act) => card.querySelector(`[data-act="${act}"]`).click();
  const layout = (root) => {
    const s = root.querySelector("svg"), labels = [...s.querySelectorAll(".lbl-bg")], boxes = [...s.querySelectorAll(".state rect.box")];
    return { overlaps: overlaps([...labels, ...boxes]), outside: [...labels, ...boxes].filter((e) => !inside(box(e), box(s))).length,
             textOut: [...s.querySelectorAll(".state")].filter((g) => !inside(box(g.querySelector("text")), box(g.querySelector("rect.box")))).length,
             maxLines: Math.max(...[...s.querySelectorAll(".state text")].map((t) => t.querySelectorAll("tspan").length)) };
  };
  const start = { frame: fig.dataset.frame, on: on(fig) };
  click("back"); click("back"); click("next");
  const stepped = { frame: fig.dataset.frame, on: on(fig), note: note(fig) };
  const fixture = { start, stepped, ...layout(fig), back: svg.querySelectorAll(".trans.back").length, inferred: svg.querySelectorAll(".trans.inferred").length,
                    dotted: !["", "none"].includes(getComputedStyle(svg.querySelector(".trans.inferred path")).strokeDasharray),
                    ids: [...svg.querySelectorAll("[id]")].every((e) => e.id.startsWith(`s${fig.closest(".fig-card").dataset.i}-`)) };
  const six = ["Dual writes to both clusters", "Backfill old messages", "Shadow reads compared", "Reads from the new cluster", "Old cluster read-only", "Decommissioned"]
    .map((label, i) => ({ id: `s${i}`, label }));
  const T = (from, to, label, confidence) => ({ from, to, label, ...(confidence ? { confidence } : {}) });
  const big = { type: "states", states: six, current: "s3", transitions: [T("s0", "s1", "writes verified"), T("s1", "s2", "backfill complete for every channel"),
    T("s2", "s3", "no mismatches"), T("s3", "s4", "a week clean"), T("s4", "s5", "after 30 days"), T("s3", "s2", "error rate up", "inferred"),
    T("s2", "s0", "data loss found", "inferred"), T("s1", "s3", "skip shadow")] };
  const m = mount("states", big, 95);
  const noCurrent = mount("states", { ...big, current: undefined }, 96);
  return { fixture, big: { frames: m.r.frames, last: (m.r.show(m.root, m.r.frames - 1, false), on(m.root)), ...layout(m.root) }, noCurrent: noCurrent.r.frames };
};</script>"""


@unittest.skipUnless(CHROME, "Google Chrome not found")
class StatesTests(unittest.TestCase):
    def test_frames_current_arcs_and_label_layout(self):
        for width in (1280, 500):
            with self.subTest(width=width):
                r = load(FIXTURE, f"--window-size={width},900", probe=STATES)["extra"]
                self.assertEqual(r["fixture"], {"start": {"frame": "0", "on": ["fill"]},
                                                "stepped": {"frame": "1", "on": ["shadow"], "note": "Reads go to both; answers are compared."},
                                                "overlaps": 0, "outside": 0, "textOut": 0, "maxLines": 1, "back": 1, "inferred": 1,
                                                "dotted": True, "ids": True})
                self.assertEqual(r["big"], {"frames": 4, "last": ["s3"], "overlaps": 0, "outside": 0, "textOut": 0, "maxLines": 2})
                self.assertEqual(r["noCurrent"], 6)

    def test_reduced_motion_lands_on_current(self):
        r = load(FIXTURE, "--force-prefers-reduced-motion", probe=STATES)["extra"]
        self.assertEqual(r["fixture"]["start"], {"frame": "2", "on": ["on"]})


# Bars: one shared scale; a range is a capped span, zero is a 2px stub; frame 0 hides the after bars;
# the exact strings sit inside the frame and never overlap each other, the item labels or the bars.
BARS = "<script>" + GEOM + """
window.__probe = () => {
  const T = (label, before, after, before_n, after_n) => ({ label, before, after, before_n, after_n, unit: "ms", source: { section: "Results", evidence: "e" } });
  const edge = { type: "bars", items: [
    T("p999 read latency during compaction storms", "between 40 and 125 ms", "about 25 ms", [40, 125], 25),
    T("Extra write latency", "0 ms", "0.4 ms", 0, 0.4),
    T("p99 read latency", "120 ms", "18 ms", 120, 18),
    T("Timeouts", "none", "none", 0, 0),
  ] };
  const geom = (svg) => {
    const vals = [...svg.querySelectorAll(".val")], labels = [...svg.querySelectorAll(".item-label")], bars = [...svg.querySelectorAll(".bar > rect")];
    return { outside: [...vals, ...labels].filter((e) => !inside(box(e), box(svg))).length, overlaps: overlaps([...vals, ...labels, ...bars]) };
  };
  const m = mount("bars", edge, 97), s = m.svg;
  const afterHidden = [...s.querySelectorAll(".bar.after")].every((g) => box(g).width < 1)
    && [...s.querySelectorAll(".val.after")].every((t) => getComputedStyle(t).opacity === "0");
  m.r.show(m.root, 1, false);
  const span = s.querySelector(".bar.range > rect");
  const fixture = [...document.querySelectorAll('.fig-card .fig[data-type="bars"] svg')].map(geom);
  return {
    frames: m.r.frames, afterHidden,
    ranges: s.querySelectorAll(".bar.range").length, caps: s.querySelectorAll(".bar.range .cap").length,
    spanFromLo: +span.getAttribute("x") > +s.querySelector(".axis").getAttribute("x1") + 1 && +span.getAttribute("width") > 2,
    stubs: [...s.querySelectorAll(".bar.zero > rect")].map((r) => [+r.getAttribute("width"), box(r).width > 1]),
    texts: [...s.querySelectorAll(".val")].map((t) => t.textContent),
    unit: [...s.querySelectorAll("text")].filter((t) => /\\bms\\b/.test(t.textContent) && !t.classList.contains("val")).length,
    ...geom(s), fixture,
  };
};</script>"""


@unittest.skipUnless(CHROME, "Google Chrome not found")
class BarsTests(unittest.TestCase):
    def test_range_zero_and_labels(self):
        for width in (1280, 500):
            with self.subTest(width=width):
                r = load(FIXTURE, f"--window-size={width},900", probe=BARS)["extra"]
                self.assertEqual(r.pop("fixture"), [{"outside": 0, "overlaps": 0}] * 2)
                self.assertEqual(r, {"frames": 2, "afterHidden": True, "ranges": 1, "caps": 2, "spanFromLo": True,
                                     "stubs": [[2, True], [2, True], [2, True]],
                                     "texts": ["between 40 and 125 ms", "about 25 ms", "0 ms", "0.4 ms", "120 ms", "18 ms", "none", "none"],
                                     "unit": 1, "outside": 0, "overlaps": 0})


# Layout: per-bit cells only for bits up to 128; positions high to low; each frame reveals one more field
# and stepping back hides the later ones again; the description sits with its field.
LAYOUT = "<script>" + GEOM + """
window.__probe = () => {
  const F = (label, size, unit) => ({ label, ...(size ? { size } : {}), ...(unit ? { unit } : {}), description: `about ${label}` });
  const off = (root) => [...root.querySelectorAll(".lay-field")].map((li) => li.classList.contains("off"));
  const bits = mount("layout", { type: "layout", total: 64, fields: [F("timestamp", 41, "bits"), F("shard id", 13, "bits"), F("sequence", 10, "bits")] }, 98);
  bits.r.show(bits.root, 2, false); const all = off(bits.root);
  bits.r.show(bits.root, 0, true); const back = off(bits.root);
  const cellsOff = bits.root.querySelectorAll(".lay-cells i.off").length;
  const bands = (root) => [...root.querySelectorAll(".lay-band")].map((b) => Math.round(box(b).width));
  const bytes = mount("layout", { type: "layout", fields: [F("key", 16, "bytes"), F("value", 48, "bytes")] }, 99);
  const wide = mount("layout", { type: "layout", total: 256, fields: [F("a", 128, "bits"), F("b", 128, "bits")] }, 100);
  const fig = document.querySelector('.fig[data-type="layout"]'), card = fig.closest(".fig-card");
  card.querySelector('[data-act="next"]').click(); const fwd = off(fig);
  card.querySelector('[data-act="back"]').click(); const fback = off(fig);
  const eq = bands(fig);
  return {
    frames: bits.r.frames, all, back, cells: bits.root.querySelectorAll(".lay-cells i").length, cellsOff,
    ranges: [...bits.root.querySelectorAll(".lay-field .range")].map((e) => e.textContent),
    descWithField: [...bits.root.querySelectorAll(".lay-field")].every((li) => li.textContent.includes(`about ${li.dataset.label}`)),
    bytesCells: bytes.root.querySelectorAll(".lay-cells i").length, bytesRanges: [...bytes.root.querySelectorAll(".lay-field .range")].map((e) => e.textContent),
    wideCells: wide.root.querySelectorAll(".lay-cells i").length,
    fixture: { fwd, fback, equal: Math.abs(eq[0] - eq[1]) <= 1 },
  };
};</script>"""


@unittest.skipUnless(CHROME, "Google Chrome not found")
class LayoutTests(unittest.TestCase):
    def test_cells_positions_and_back_stepping(self):
        for width in (1280, 500):
            with self.subTest(width=width):
                r = load(FIXTURE, f"--window-size={width},900", probe=LAYOUT)["extra"]
                self.assertEqual(r, {"frames": 3, "all": [False, False, False], "back": [False, True, True], "cells": 64, "cellsOff": 23,
                                     "ranges": ["41 bits, positions 63 to 23", "13 bits, positions 22 to 10", "10 bits, positions 9 to 0"],
                                     "descWithField": True, "bytesCells": 0, "bytesRanges": ["16 bytes", "48 bytes"], "wideCells": 0,
                                     "fixture": {"fwd": [False, False], "fback": [False, True], "equal": True}})


# Table, timeline, custom: escaped text, a source per row, stacked cards on phones; timeline labels never
# collide; the custom SVG gets role=img, an aria-label and prefixed ids.
OTHERS = "<script>" + GEOM + """
window.__probe = () => {
  const narrow = matchMedia("(max-width: 900px)").matches;
  const t = mount("table", { type: "table", columns: ["Option", "<b>Why</b>"], rows: [{ cells: ["<i>x</i>", "y"], source: { section: "S", evidence: "e" } }] }, 101);
  const table = document.querySelector('.fig[data-type="table"]');
  const t2 = mount("table", { type: "table", columns: ["A", "B"], source: { section: "F", evidence: "fe" },
    rows: [{ cells: ["a", "b"] }, { cells: ["c", "d"], source: { section: "S2", evidence: "e2", paraphrase: true } }] }, 106);
  const refs = [...t2.root.querySelectorAll(".tbl-row sup a")];
  const para = document.createElement("div");
  para.innerHTML = srcHtml({ section: "S", evidence: "said roughly this", paraphrase: true }, POST);
  const ev = (i) => ({ when: `March ${i + 1}, 2024`, label: `Step ${i + 1} of the long rollout plan`, source: { section: "S", evidence: "e" } });
  const tl = mount("timeline", { type: "timeline", events: Array.from({ length: 8 }, (_, i) => ev(i)) }, 102);
  const texts = [...tl.root.querySelectorAll(".tl-when, .tl-label")];
  const custom = document.querySelector('.fig[data-type="custom"] svg');
  const c2 = mount("custom", { type: "custom", svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10" aria-label="mine"><rect id="r" width="5" height="5"/></svg>' }, -1);
  const c3 = mount("custom", { type: "custom", svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 100"><rect width="400" height="100"/></svg>' }, 103);
  return {
    escaped: t.root.textContent.includes("<b>Why</b>") && t.root.textContent.includes("<i>x</i>") && !t.root.querySelector("b, i"),
    rowSources: [table.querySelectorAll(".tbl-row .src").length, table.querySelectorAll(".tbl-row sup a").length],
    refs: refs.map((a) => [a.textContent, a.title, a.getAttribute("href") === POST.post.url]),
    paraphrase: [para.textContent, !!para.querySelector("q")], headShown: getComputedStyle(table.querySelector(".tbl-head")).display !== "none",
    keysShown: getComputedStyle(table.querySelector(".tbl-row .k")).display !== "none",
    tlTexts: texts.length, tlOverlaps: overlaps(texts), tlOutside: texts.filter((e) => !inside(box(e), box(tl.root))).length,
    tlWhen: tl.root.querySelector(".tl-when").textContent,
    custom: [custom.getAttribute("role"), custom.getAttribute("aria-label") === POST.steps.find((s) => s.figure.type === "custom").takeaway, Math.round(box(custom).width) > 100],
    custom2: [c2.svg.getAttribute("aria-label"), c2.svg.querySelector("rect").id],
    custom3: Math.round(box(c3.svg).width),
    kHidden: table.querySelector(".tbl-row .k").getAttribute("aria-hidden"),
    narrow,
  };
};</script>"""


@unittest.skipUnless(CHROME, "Google Chrome not found")
class TableTimelineCustomTests(unittest.TestCase):
    def test_escaping_sources_and_narrow_layout(self):
        for width in (1280, 500):
            with self.subTest(width=width):
                r = load(FIXTURE, f"--window-size={width},900", probe=OTHERS)["extra"]
                narrow = r.pop("narrow")
                c3 = r.pop("custom3")
                self.assertLessEqual(c3, 400)
                self.assertGreater(c3, 100)
                self.assertEqual(r.pop("kHidden"), "true")
                self.assertEqual(narrow, width == 500)
                self.assertEqual(r, {"escaped": True, "rowSources": [0, 3],
                                     "refs": [["1", "Source: F, \u201cfe\u201d", True], ["2", "Source: S2, Paraphrase: e2", True]],
                                     "paraphrase": ["Source: S, Paraphrase: said roughly this", False], "headShown": not narrow, "keysShown": narrow,
                                     "tlTexts": 16, "tlOverlaps": 0, "tlOutside": 0, "tlWhen": "March 1, 2024",
                                     "custom": ["img", True, True], "custom2": ["mine", "sb-r"]})



# Validated-JSON injection: a payload forced past the validator into render() must stay inert text.
INJECT = """<script>window.__probe = () => ({ title: document.title, pwned: window.__pwned || 0,
  imgs: document.querySelectorAll(".fig img").length,
  explains: [...document.querySelectorAll(".explain")].map((e) => e.textContent) });</script>"""


def load_variant(edit, **kw) -> dict:
    post = json.loads(FIXTURE.read_text(encoding="utf-8"))
    edit(post)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "variant.json"
        path.write_text(json.dumps(post), encoding="utf-8")
        return load(path, probe=INJECT, wait_ms=800, **kw)


@unittest.skipUnless(CHROME, "Google Chrome not found")
class InjectionTests(unittest.TestCase):
    def test_custom_svg_comment_payload_does_not_run(self):
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><!--> <img/src="x"/onerror=window.__pwned=7331> -->'
               '<?x > <img/src="x"/onerror=window.__pwned=7332> ?><![CDATA[ <img/src="x"/onerror=window.__pwned=7333> ]]>'
               '<rect width="5" height="5"/></svg>')

        def edit(post):
            next(s for s in post["steps"] if s["figure"]["type"] == "custom")["figure"]["svg"] = svg
        r = load_variant(edit)
        self.assertEqual((r["extra"]["pwned"], r["extra"]["imgs"]), (0, 0))
        self.assertTrue(all(f["ready"] for f in r["figs"]), r["figs"])

    def test_title_and_text_placeholders_stay_literal(self):
        title = 'Reads"+(window.__pwned=9999)+"/*__FIGURES__*/'

        def edit(post):
            post["post"]["title"] = title
            post["steps"][0]["explain"] = "Before {{TITLE}} after."
        r = load_variant(edit)
        self.assertEqual(r["extra"]["pwned"], 0)
        self.assertEqual(r["extra"]["explains"][0], "Before {{TITLE}} after.")
        self.assertEqual(len(r["figs"]), r["steps"])
        self.assertTrue(r["extra"]["title"].startswith(title), r["extra"]["title"])

    def test_html_comment_open_in_text_does_not_blank_page(self):
        def edit(post):
            post["steps"][1]["explain"] = "HTML comments look like <!--<script> in old pages."
        r = load_variant(edit)
        self.assertEqual(len(r["figs"]), r["steps"])
        self.assertEqual(r["extra"]["explains"][1], "HTML comments look like <!--<script> in old pages.")


if __name__ == "__main__":
    unittest.main()
