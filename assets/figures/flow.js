// flow: where load goes. Sources on the left, an optional `via` in the middle, targets on the right
// (top to bottom on phones). It loops: dots carry the pattern. Paused (off-screen, reduced motion,
// before start) the same dots hold still at a moment that already tells the story.
// The "Illustration, not measured" tag belongs to the shell, not to this renderer.
(() => {
  const S = '.fig[data-type="flow"]';
  const WIDE = { W: 760, boxW: 168, viaW: 200, font: 13, ch: 7.5, pad: 8 };
  const NARROW = { W: 440, cellMax: 132, viaW: 240, font: 12, ch: 6.9, pad: 6, gapY: 52 };
  const LINE = 16, GAP = 12, LANE_H = 24, SLOT = 15;
  const LEG = 0.8, PASS = 0.2;   // seconds: one edge, and the hidden hop through the middle box

  document.head.insertAdjacentHTML("beforeend", `<style>
  ${S} svg { margin: 0 auto; }
  ${S} .edge { fill: none; stroke: var(--ink-20); stroke-width: 1.6; }
  ${S} .edge.hot { stroke: var(--coral); stroke-width: 2.2; }
  ${S} .edge.idle { stroke: var(--line-strong); }
  ${S} .node rect.box { fill: var(--white); stroke: var(--line-strong); }
  ${S} .node.via rect.box { fill: var(--canvas); }
  ${S} .node text { font-weight: 500; fill: var(--ink); }
  ${S} .node rect.box.hot { fill: var(--coral); stroke: var(--coral); }
  ${S} .node.hot text { fill: #fff; font-weight: 600; }
  ${S} .node.idle { opacity: .55; }
  ${S} .lane { fill: var(--white); stroke: var(--line-strong); }
  ${S} .hub { fill: var(--ink-40); }
  ${S} .dot { fill: var(--blue); opacity: 0; }
  </style>`);

  // one line if it fits `room`, else two lines split at the space nearest the middle
  const wrap = (text, room, ch) => {
    const t = String(text);
    if (t.length * ch <= room) return [t];
    const spaces = [...t.matchAll(/ /g)].map((m) => m.index);
    if (!spaces.length) return [t];
    const at = spaces.reduce((b, i) => (Math.abs(i - t.length / 2) < Math.abs(b - t.length / 2) ? i : b));
    return [t.slice(0, at), t.slice(at + 1)];
  };

  // ---- layout: boxes plus the anchor points edges and dots use ----
  const layout = (fig, narrow) => {
    const C = narrow ? NARROW : WIDE, { W, pad } = C;
    const ns = fig.sources.length, nt = fig.targets.length;
    const hasBox = !!fig.via || fig.pattern === "queue";          // a queue needs somewhere to wait, label or not
    const laneH = hasBox && (fig.pattern === "queue" || fig.pattern === "fan_in") ? LANE_H : 0;
    const cell = (n) => (narrow ? Math.min(C.cellMax, (W - 8 - (n - 1) * 6) / n) : C.boxW);
    const lines = (items, w) => items.map((it) => wrap(it.label, w - 2 * pad, C.ch));
    const srcLines = lines(fig.sources, cell(ns)), tgtLines = lines(fig.targets, cell(nt));
    const viaLines = fig.via ? wrap(fig.via.label, C.viaW - 2 * pad, C.ch) : [];
    const nodeH = Math.max(...[...srcLines, ...tgtLines].map((l) => l.length)) * LINE + 16;
    const viaH = hasBox ? (viaLines.length ? viaLines.length * LINE + 16 : 8) + laneH : 0;
    const node = (it, ls, x, y, w, kind) => ({ id: it.id, label: it.label, lines: ls, x, y, w, h: nodeH, kind });
    let H, srcs, tgts, via;
    if (narrow) {
      const row = (items, ls, y, kind) => {
        const w = cell(items.length), x0 = (W - (items.length * w + (items.length - 1) * 6)) / 2;
        return items.map((it, i) => node(it, ls[i], x0 + i * (w + 6), y, w, kind));
      };
      const viaY = 4 + nodeH + C.gapY, tgtY = viaY + viaH + C.gapY;
      srcs = row(fig.sources, srcLines, 4, "source");
      tgts = row(fig.targets, tgtLines, tgtY, "target");
      via = { x: (W - C.viaW) / 2, y: viaY, w: C.viaW, h: viaH };
      H = tgtY + nodeH + 4;
    } else {
      const colH = (n) => n * nodeH + (n - 1) * GAP;
      H = Math.max(colH(ns), colH(nt), viaH) + 16;
      const col = (items, ls, x, kind) => items.map((it, i) => node(it, ls[i], x, (H - colH(items.length)) / 2 + i * (nodeH + GAP), C.boxW, kind));
      srcs = col(fig.sources, srcLines, 8, "source");
      tgts = col(fig.targets, tgtLines, W - 8 - C.boxW, "target");
      via = { x: (W - C.viaW) / 2, y: (H - viaH) / 2, w: C.viaW, h: viaH };
    }
    srcs.forEach((n) => { n.out = narrow ? { x: n.x + n.w / 2, y: n.y + n.h } : { x: n.x + n.w, y: n.y + n.h / 2 }; });
    tgts.forEach((n) => { n.in = narrow ? { x: n.x + n.w / 2, y: n.y } : { x: n.x, y: n.y + n.h / 2 }; });
    const mid = { x: via.x + via.w / 2, y: via.y + via.h / 2 };
    const hub = hasBox
      ? { box: { ...via, lines: viaLines, laneH }, in: narrow ? { x: mid.x, y: via.y } : { x: via.x, y: mid.y }, out: narrow ? { x: mid.x, y: via.y + via.h } : { x: via.x + via.w, y: mid.y } }
      : { box: null, in: mid, out: mid };
    // waiting places: queue slots inside the box lane (front nearest the exit), or a cluster at the hub point
    const laneY = via.y + via.h - LANE_H / 2;
    hub.slot = (k) => (laneH ? { x: via.x + via.w - 18 - k * SLOT, y: laneY } : { x: mid.x, y: mid.y + k * 9 });
    hub.wait = (i, m) => (laneH ? { x: mid.x + (i - (m - 1) / 2) * 9, y: laneY } : { x: mid.x + (narrow ? (i - (m - 1) / 2) * 9 : 0), y: mid.y + (narrow ? 0 : (i - (m - 1) / 2) * 9) });
    hub.merge = laneH ? { x: mid.x, y: laneY } : mid;
    return { C, W, H, narrow, srcs, tgts, hub };
  };

  // ---- geometry: smooth cubic along the flow direction ----
  const curve = (p, q, narrow) => {
    if (narrow) { const k = (q.y - p.y) / 2; return [p, { x: p.x, y: p.y + k }, { x: q.x, y: q.y - k }, q]; }
    const k = (q.x - p.x) / 2; return [p, { x: p.x + k, y: p.y }, { x: q.x - k, y: q.y }, q];
  };
  const at = ([a, b, c, d], t) => {
    const u = 1 - t, w = [u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t];
    return { x: w[0] * a.x + w[1] * b.x + w[2] * c.x + w[3] * d.x, y: w[0] * a.y + w[1] * b.y + w[2] * c.y + w[3] * d.y };
  };
  const d = ([a, b, c, e]) => `M${a.x},${a.y} C${b.x},${b.y} ${c.x},${c.y} ${e.x},${e.y}`;

  // ---- dot timelines: a list of [seconds, x, y, opacity] per dot, turned into keyframes ----
  const trip = () => {
    const pts = [];
    const api = {
      pts,
      // travel along a cubic from t0 to t1, visible
      along(cv, t0, t1) { for (let i = 0; i <= 10; i++) { const p = at(cv, i / 10); pts.push([t0 + (t1 - t0) * i / 10, p.x, p.y, i === 0 ? 0 : 1]); } return api; },
      // sit (or appear) at p from t0 until t1
      hold(p, t0, t1, o = 1) { pts.push([t0, p.x, p.y, o], [t1, p.x, p.y, o]); return api; },
      // vanish at t (hidden hop, merge, arrival)
      fade(t) { const [, x, y] = pts[pts.length - 1]; pts.push([t, x, y, 0]); return api; },
    };
    return api;
  };
  const keyframes = (pts, T) => {
    const tr = ([, x, y]) => `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`;
    const first = pts[0], last = pts[pts.length - 1];
    return [{ offset: 0, transform: tr(first), opacity: 0 },
      ...pts.map((p) => ({ offset: Math.min(1, p[0] / T), transform: tr(p), opacity: p[3] })),
      { offset: 1, transform: tr(last), opacity: 0 }];
  };

  // each pattern returns { T: cycle seconds, still: the paused moment, dots: [{ pts, phase, big }] }
  const PATTERNS = {
    stream(L, toTarget) {
      const { srcs, tgts, hub, narrow } = L, k = toTarget.length, iv = 0.35, T = k * iv;
      const dots = toTarget.map((j, i) => {
        const s = srcs[i % srcs.length], t = tgts[j], a = curve(s.out, hub.in, narrow), b = curve(hub.out, t.in, narrow);
        const tr = trip().along(a, 0, LEG);
        if (hub.box) tr.fade(LEG + 0.01).hold(hub.out, LEG + PASS, LEG + PASS, 0);
        tr.along(b, LEG + (hub.box ? PASS : 0), 2 * LEG + (hub.box ? PASS : 0)).fade(2 * LEG + PASS + 0.1);
        return { pts: tr.pts, phase: (T - i * iv) % T };
      });
      return { T, still: 0.25, dots };
    },
    spread(L) { const nt = L.tgts.length; return PATTERNS.stream(L, Array.from({ length: nt * Math.ceil(6 / nt) }, (_, i) => i % nt)); },
    hot(L, fig) { const j = Math.max(0, L.tgts.findIndex((t) => t.id === fig.hot)); return PATTERNS.stream(L, Array(6).fill(j)); },
    fan_in(L) {
      const { srcs, tgts, hub, narrow } = L, m = Math.max(srcs.length, 3), P = 0.25 * (m - 1) + 2 * LEG + 1.2;
      const dots = tgts.flatMap((t, c) => {
        const t0 = c * P, merge = t0 + 0.25 * (m - 1) + LEG + 0.4;
        const ins = Array.from({ length: m }, (_, i) => {
          const s = srcs[i % srcs.length], w = hub.wait(i, m), go = t0 + 0.25 * i;
          const tr = trip().along(curve(s.out, hub.in, narrow), go, go + LEG);
          if (hub.box) tr.fade(go + LEG + 0.01);
          return { pts: tr.hold(w, go + LEG + 0.05, merge).fade(merge + 0.1).pts };
        });
        const out = trip().hold(hub.merge, merge, merge + 0.15);
        if (hub.box) out.fade(merge + 0.2).hold(hub.out, merge + 0.25, merge + 0.25, 0);
        out.along(curve(hub.out, t.in, narrow), merge + 0.25, merge + 0.25 + LEG).fade(merge + 0.35 + LEG);
        return [...ins, { pts: out.pts, big: true }];
      });
      return { T: tgts.length * P, still: 0.25 * (m - 1) + LEG - 0.1, dots };
    },
    fan_out(L) {
      const { srcs, tgts, hub, narrow } = L, P = 2 * LEG + PASS + 0.8;
      const dots = srcs.flatMap((s, c) => {
        const t0 = c * P, split = t0 + LEG + (hub.box ? PASS : 0);
        const inn = trip().along(curve(s.out, hub.in, narrow), t0, t0 + LEG).fade(t0 + LEG + 0.05);
        return [{ pts: inn.pts }, ...tgts.map((t) => ({
          pts: trip().hold(hub.out, split, split, 0).along(curve(hub.out, t.in, narrow), split, split + LEG).fade(split + LEG + 0.1).pts }))];
      });
      return { T: srcs.length * P, still: LEG + PASS + LEG / 2, dots };
    },
    // arrivals come faster than departures, so the line in the box grows, then drains
    queue(L) {
      const { srcs, tgts, hub, narrow } = L, N = 6;
      const arr = Array.from({ length: N }, (_, i) => 0.45 * i + LEG);
      const dep = arr.reduce((acc, a, i) => [...acc, i ? Math.max(a + 0.4, acc[i - 1] + 0.95) : a + 0.6], []);
      const dots = arr.map((a, i) => {
        const s = srcs[i % srcs.length], t = tgts[i % tgts.length];
        const ahead = (time) => dep.filter((x, j) => j < i && x <= time).length;   // dots ahead that have left by `time`
        const tr = trip().along(curve(s.out, hub.in, narrow), a - LEG, a).fade(a + 0.01);
        let k = i - ahead(a);
        tr.hold(hub.slot(k), a + 0.1, a + 0.1);
        dep.slice(0, i).filter((x) => x > a).forEach((x) => { tr.hold(hub.slot(k), x, x); k -= 1; tr.hold(hub.slot(k), x + 0.2, x + 0.2); });
        tr.hold(hub.slot(0), dep[i], dep[i]).fade(dep[i] + 0.05).hold(hub.out, dep[i] + 0.1, dep[i] + 0.1, 0);
        tr.along(curve(hub.out, t.in, narrow), dep[i] + 0.1, dep[i] + 0.1 + LEG).fade(dep[i] + 0.2 + LEG);
        return { pts: tr.pts };
      });
      return { T: dep[N - 1] + LEG + 0.6, still: 3.0, dots };
    },
  };

  const WORDS = {
    spread: () => "requests spread evenly across the targets",
    hot: (hot) => `every request lands on ${hot}`,
    fan_in: () => "many requests merge into one",
    fan_out: () => "one request splits into one per target",
    queue: () => "requests wait in line before they are handled",
  };

  // shrink a label only when the rendered text is wider than its box
  const fit = (svg, font) => svg.querySelectorAll(".node").forEach((g) => {
    const t = g.querySelector("text"), room = +g.querySelector("rect.box").getAttribute("width") - 8;
    t.style.fontSize = `${font}px`;
    const w = Math.max(...[...t.children].map((s) => s.getComputedTextLength()));
    if (w > room) t.style.fontSize = `${Math.max(8, font * room / w).toFixed(1)}px`;
  });

  FIGURES.flow = (fig, ctx) => {
    const { esc } = ctx;
    const L = layout(fig, matchMedia("(max-width: 900px)").matches);
    const { C, W, H, srcs, tgts, hub, narrow } = L, pre = `s${ctx.index}-`;
    const hotIdx = fig.pattern === "hot" ? Math.max(0, tgts.findIndex((t) => t.id === fig.hot)) : -1;
    const plan = PATTERNS[fig.pattern](L, fig);

    const text = (lines, cx, cy) => `<text text-anchor="middle" style="font-size:${C.font}px">${lines.map((l, i) =>
      `<tspan x="${cx}" y="${cy + (i - (lines.length - 1) / 2) * LINE}" dominant-baseline="central">${esc(l)}</tspan>`).join("")}</text>`;
    const nodeSvg = (n, i) => {
      const hot = n.kind === "target" && hotIdx >= 0 && (i === hotIdx ? "hot" : "idle");
      return `<g class="node ${n.kind} ${hot || ""}" data-id="${esc(n.id)}"><title>${esc(n.label)}</title>
        <rect class="box ${hot === "hot" ? "hot" : ""}" x="${n.x}" y="${n.y}" width="${n.w}" height="${n.h}" rx="8"/>${text(n.lines, n.x + n.w / 2, n.y + n.h / 2)}</g>`;
    };
    const box = hub.box;
    const viaSvg = !box ? `<circle class="hub" cx="${hub.in.x}" cy="${hub.in.y}" r="3"/>`
      : (fig.via ? `<g class="node via" data-id="${esc(fig.via.id)}"><title>${esc(fig.via.label)}</title>
          <rect class="box" x="${box.x}" y="${box.y}" width="${box.w}" height="${box.h}" rx="8"/>${text(box.lines, box.x + box.w / 2, box.y + (box.h - box.laneH) / 2)}</g>`
        : `<rect class="lane" x="${box.x}" y="${box.y}" width="${box.w}" height="${box.h}" rx="8"/>`)
        + (box.laneH ? `<rect class="lane" x="${box.x + 8}" y="${box.y + box.h - box.laneH + 2}" width="${box.w - 16}" height="${box.laneH - 6}" rx="${(box.laneH - 6) / 2}"/>` : "");
    const arrow = (cls) => `marker-end="url(#${pre}arrow${cls === "hot" ? "-hot" : ""})"`;
    const edges = srcs.map((s) => `<path class="edge" d="${d(curve(s.out, hub.in, narrow))}" ${box ? arrow() : ""}/>`).join("")
      + tgts.map((t, i) => {
        const cls = hotIdx < 0 ? "" : i === hotIdx ? "hot" : "idle";
        return `<path class="edge ${cls}" d="${d(curve(hub.out, t.in, narrow))}" ${arrow(cls)}/>`;
      }).join("");
    const marker = (id, color, size) => `<marker id="${pre}${id}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="${size}" markerHeight="${size}" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" style="fill:${color}"/></marker>`;
    const names = (items) => items.map((x) => x.label).join(", ");
    const aria = `Illustration: ${names(fig.sources)} to ${fig.via ? `${fig.via.label} to ` : ""}${names(fig.targets)}; ${WORDS[fig.pattern](hotIdx >= 0 ? fig.targets[hotIdx].label : "")}.`;

    const html = `<svg viewBox="0 0 ${W} ${H}" style="max-width:${W}px" role="img" aria-label="${esc(aria)}">`
      + `<defs>${marker("arrow", "rgba(0,0,0,.3)", 7)}${marker("arrow-hot", "#f64932", 5)}</defs>`
      + edges + viaSvg + srcs.map(nodeSvg).join("") + tgts.map(nodeSvg).join("")
      + plan.dots.map((p) => `<circle class="dot" r="${p.big ? 6 : 4}" cx="0" cy="0"/>`).join("")
      + `</svg>`;

    // animations are made once per drawn svg and held on the still moment; start plays them, stop holds them again
    let svg = null, anims = [];
    const hold = () => anims.forEach((a) => { a.pause(); a.currentTime = plan.still * 1000; });
    const wire = (root) => {
      const s = root.querySelector("svg");
      if (s === svg) return;
      svg = s;
      const fitNow = () => fit(s, C.font);
      fitNow(); document.fonts.ready.then(fitNow);   // re-measure once the web font is in
      anims = [...s.querySelectorAll(".dot")].map((el, i) => {
        const p = plan.dots[i], a = el.animate(keyframes(p.pts, plan.T), { duration: plan.T * 1000, iterations: Infinity, delay: -(p.phase || 0) * 1000 });
        return a;
      });
      hold();
    };

    return {
      html,
      frames: 1,
      loop: true,
      show(root) { wire(root); },
      start(root) { wire(root); anims.forEach((a) => a.play()); },
      // paused anywhere in the cycle the frame could be empty (mid-merge, mid-split), so stop lands on the still moment
      stop(root) { wire(root); hold(); },
    };
  };
})();
