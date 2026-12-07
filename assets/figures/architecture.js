// architecture: which parts exist and who calls whom. Ported from the v1 stage engine.
// A box keeps its slot within its layer; only the layers a figure shows take space.
(() => {
  const NODE_W = 176, NODE_H = 64;
  const H = { gapMain: 104, gapCross: 56, padX: 24, top: 104, padB: 28 };   // layers as columns (desktop)
  const V = { gapMain: 96, gapCross: 20, padX: 20, top: 52, padB: 36 };    // layers as rows (phones); padB fits a callout below the last row
  const CH_LABEL = 6.9, CH_CALLOUT = 7.2; // approx px per char at 12px Inter
  const LANE_PAD = 14;
  const LABEL_PX = 14, SUB_PX = 12, MIN_LABEL_PX = 12;   // the svg never upscales; below 12px labels the rows layout takes over
  const calloutW = (text) => text.length * CH_CALLOUT + 22;
  const CALLOUT_MAX_W = calloutW("x".repeat(32));
  const S = '.fig[data-type="architecture"]';

  document.head.insertAdjacentHTML("beforeend", `<style>
  ${S} .lane { fill: var(--canvas); }
  ${S} .layer-title { font: 600 12px/1 var(--sans); fill: var(--stone); paint-order: stroke; stroke-width: 6px; stroke-linejoin: round; }
  ${S} .node { transition: opacity var(--ease); cursor: pointer; }
  ${S} .node.dim { opacity: .5; }
  ${S} .node rect.box { fill: var(--white); stroke: var(--line-strong); stroke-width: 1; transition: fill var(--ease), stroke var(--ease); }
  ${S} .node:hover rect.box { stroke: var(--ink-40); }
  ${S} .node.focus rect.box { fill: var(--sky-tint); stroke: var(--blue); stroke-width: 2; }
  ${S} .node:focus { outline: none; }
  ${S} .node:focus-visible rect.box { stroke: var(--blue); stroke-width: 2.5; }
  ${S} .node.inferred rect.box { stroke-dasharray: 2 4; stroke-linecap: round; stroke: var(--ink-40); }
  ${S} .node.inferred:not(.dim) { opacity: .7; }
  ${S} > svg { margin: 0 auto; }
  ${S} .node .label { font: 600 ${LABEL_PX}px/1 var(--sans); fill: var(--ink); letter-spacing: -.01em; }
  ${S} .node .sub { font: 400 ${SUB_PX}px/1 var(--sans); fill: var(--stone); }
  ${S} .edge path { fill: none; stroke: var(--ink-20); stroke-width: 1.6; }
  ${S} .edge.inferred path { stroke-dasharray: 2 4; stroke-linecap: round; opacity: .7; }
  ${S} .edge.hot path { stroke: var(--blue); stroke-width: 2; }
  ${S} .edge .elabel { font: 500 12px/1 var(--sans); fill: var(--ink-60); }
  ${S} .edge .elabel-bg { fill: var(--white); stroke: var(--line-strong); }
  ${S} .dot { fill: var(--blue); }
  ${S} .callout text { font: 600 12px/1 var(--sans); fill: var(--ink); }
  ${S} .callout.problem rect { fill: var(--problem); }
  ${S} .callout.problem text { fill: #fff; }
  ${S} .callout.fix rect { fill: var(--peach); }
  ${S} .callout.note rect { fill: var(--note); }
  ${S} .detail { position: absolute; left: 16px; right: 16px; bottom: 16px; max-width: 520px; background: var(--ink); color: #fff; font-size: 14px; line-height: 1.5; padding: 16px 20px; border-radius: 12px; }
  ${S} .detail[hidden] { display: none; }
  ${S} .detail button { float: right; margin: -4px -8px 0 12px; border: 0; background: rgba(255,255,255,.12); color: #fff; border-radius: 4px; padding: 4px 8px; font: 500 12px/1 var(--sans); cursor: pointer; }
  ${S} .detail p { margin: 6px 0 0; color: rgba(255,255,255,.8); }
  ${S} .detail em { color: var(--peach); font-style: normal; }
  @media (prefers-reduced-motion: reduce) { ${S} .dot { display: none; } }
  </style>`);

  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const overlapArea = (r, s) => Math.max(0, Math.min(r.x + r.w, s.x + s.w) - Math.max(r.x, s.x)) * Math.max(0, Math.min(r.y + r.h, s.y + s.h) - Math.max(r.y, s.y));
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

  // ---- layout. "h": layers are columns; "v": layers are rows. Only the layers a figure shows take a row
  // (or column), in their order; a box keeps its slot within its layer, so it moves only when a layer
  // before it is left out ----
  const layout = (sys, dir, keep) => {
    const g = dir === "h" ? H : V;
    const groups = sys.layers.map((_, i) => sys.components.filter((c) => c.layer === i));
    const most = Math.max(1, ...groups.map((c) => c.length));
    const span = (n, size) => n * size + (n - 1) * g.gapCross;
    const crossSize = dir === "h" ? NODE_H : NODE_W, mainSize = dir === "h" ? NODE_W : NODE_H;
    const mainTotal = keep.length * mainSize + (keep.length - 1) * g.gapMain;
    const slot = (li) => keep.indexOf(li);
    // phones: never narrower than the longest callout (32 chars), nodes centred
    const width = dir === "h" ? g.padX * 2 + mainTotal : Math.max(g.padX * 2 + span(most, NODE_W), CALLOUT_MAX_W + 8);
    const crossStart = dir === "h" ? g.top : (width - span(most, NODE_W)) / 2;
    const pos = Object.fromEntries(groups.flatMap((grp, li) => grp.map((c, ri) => {
      const main = (dir === "h" ? g.padX : g.top) + slot(li) * (mainSize + g.gapMain);
      const cross = crossStart + (span(most, crossSize) - span(grp.length, crossSize)) / 2 + ri * (crossSize + g.gapCross);
      return [c.id, dir === "h" ? { x: main, y: cross } : { x: cross, y: main }];
    })));
    const height = dir === "h" ? g.top + span(most, NODE_H) + g.padB : g.top + mainTotal + g.padB;
    const lanes = sys.layers.map((_, li) => {
      const i = slot(li);
      return dir === "h"
        ? { x: g.padX + i * (NODE_W + g.gapMain) - LANE_PAD, y: 12, w: NODE_W + LANE_PAD * 2, h: height - 24, tx: g.padX + i * (NODE_W + g.gapMain) + NODE_W / 2, ty: 36, anchor: "middle" }
        : { x: 6, y: g.top + i * (NODE_H + g.gapMain) - LANE_PAD, w: width - 12, h: NODE_H + LANE_PAD * 2, tx: 14, ty: g.top + i * (NODE_H + g.gapMain) - LANE_PAD - 10, anchor: "start" };
    });
    return { dir, width, height, pos, lanes };
  };
  const cache = new WeakMap();   // post → { "h:0,2": layout, ... }
  const layoutFor = (post, dir, keep) => {
    const c = cache.get(post) || {}, k = `${dir}:${keep}`;
    if (!c[k]) { c[k] = layout(post.system, dir, keep); cache.set(post, c); }
    return c[k];
  };

  // ---- edge geometry: smooth cubic between layers, side-curve within a layer ----
  const vertical = (a, b, dir) => (dir === "h") === (dir === "h" ? a.x === b.x : a.y === b.y);   // curve runs top↔bottom
  // the sides of the two boxes an edge leaves and enters
  const sidesOf = (a, b, dir) => vertical(a, b, dir)
    ? (b.y > a.y ? ["bottom", "top"] : ["top", "bottom"])
    : (b.x > a.x ? ["right", "left"] : ["left", "right"]);
  // arrows on one side of a box each get their own point, spread evenly (k / (n + 1) along the side) and
  // ordered by where the other end sits, so they neither pile up nor cross at the box
  const ports = (edges, L) => {
    const at = new Map(), off = edges.map(() => []);
    edges.forEach((e, i) => sidesOf(L.pos[e.from], L.pos[e.to], L.dir).forEach((side, end) => {
      const key = `${end ? e.to : e.from}\n${side}`, other = L.pos[end ? e.from : e.to];
      at.set(key, [...(at.get(key) || []), { i, end, side, other }]);
    }));
    at.forEach((list) => {
      const along = list[0].side === "top" || list[0].side === "bottom", len = along ? NODE_W : NODE_H;
      list.sort((p, q) => along ? p.other.x - q.other.x : p.other.y - q.other.y)
        .forEach((p, k) => { off[p.i][p.end] = (len * (k + 1)) / (list.length + 1); });
    });
    return off;
  };
  const edgePath = (a, b, dir, [oa, ob] = []) => {
    if (vertical(a, b, dir)) {
      const sameLayer = a.x === b.x && dir === "h", down = b.y > a.y;
      const x1 = a.x + (oa ?? NODE_W / 2), x2 = b.x + (ob ?? NODE_W / 2);
      const y1 = down ? a.y + NODE_H : a.y, y2 = down ? b.y : b.y + NODE_H, k = (y2 - y1) / 2, bow = sameLayer ? 34 : 0;
      return `M${x1},${y1} C${x1 + bow},${y1 + k} ${x2 + bow},${y2 - k} ${x2},${y2}`;
    }
    const sameLayer = a.y === b.y && dir === "v", right = b.x > a.x;
    const y1 = a.y + (oa ?? NODE_H / 2), y2 = b.y + (ob ?? NODE_H / 2);
    const x1 = right ? a.x + NODE_W : a.x, x2 = right ? b.x : b.x + NODE_W, k = (x2 - x1) / 2, bow = sameLayer ? 30 : 0;
    return `M${x1},${y1} C${x1 + k},${y1 - bow} ${x2 - k},${y2 - bow} ${x2},${y2}`;
  };

  // point on a cubic bezier "M x0,y0 C x1,y1 x2,y2 x3,y3" at t
  const bezierAt = (d, t) => {
    const [x0, y0, x1, y1, x2, y2, x3, y3] = d.match(/-?[\d.]+/g).map(Number);
    const u = 1 - t, a = u * u * u, b = 3 * u * u * t, c = 3 * u * t * t, e = t * t * t;
    return { x: a * x0 + b * x1 + c * x2 + e * x3, y: a * y0 + b * y1 + c * y2 + e * y3 };
  };

  const samples = (d) => Array.from({ length: 25 }, (_, i) => bezierAt(d, i / 24));
  // a label sits beside its line with an 8px gap, never on it, so the line stays traceable: beside a vertical
  // stretch, above or below a horizontal one. First spot that hits nothing (boxes, other labels, any line) and
  // stays inside the frame; otherwise the least-bad one
  const GAP = 8;
  const placeLabel = (d, text, obstacles, lines, L) => {
    const w = text.length * CH_LABEL + 16, h = 22;
    const spots = [0.5, 0.36, 0.64, 0.26, 0.74, 0.18, 0.82].flatMap((t) => {
      const p = bezierAt(d, t), q = bezierAt(d, Math.min(1, t + 0.02)), steep = Math.abs(q.y - p.y) > Math.abs(q.x - p.x);
      const side = [{ x: p.x + GAP, y: p.y - h / 2 }, { x: p.x - GAP - w, y: p.y - h / 2 }];
      // above or below, nudged sideways or a row further out when a box is in the way
      const over = [0, 1, 2].flatMap((k) => [0, -50, 50].flatMap((dx) =>
        [{ x: p.x - w / 2 + dx, y: p.y - GAP - h - 22 * k }, { x: p.x - w / 2 + dx, y: p.y + GAP + 22 * k }]));
      return (steep ? [...side, ...over] : [...over, ...side])
        .map((r) => ({ x: clamp(r.x, 2, L.width - w - 2), y: clamp(r.y, 2, L.height - h - 2), w, h }));
    });
    // last resort, where the gap between boxes is too small: on the line, its pill masking the stroke
    const on = [0.5, 0.36, 0.64].map((t) => { const p = bezierAt(d, t); return { x: clamp(p.x - w / 2, 2, L.width - w - 2), y: clamp(p.y - h / 2, 2, L.height - h - 2), w, h }; });
    const near = (r, pts) => pts.filter((p) => p.x > r.x - 5 && p.x < r.x + r.w + 5 && p.y > r.y - 5 && p.y < r.y + r.h + 5).length;
    const own = samples(d);
    // covering a box, title or label is worst, then touching its own line, then crossing another
    const cost = (r) => 100 * obstacles.reduce((sum, o) => sum + overlapArea(r, o), 0) + 1000 * near(r, own) + 300 * near(r, lines);
    spots.push(...on);
    return spots.find((r) => cost(r) === 0) || spots.reduce((best, r) => (cost(r) < cost(best) ? r : best));
  };

  // callouts sit next to their component, on the cheapest spot: covering a lane title, box, edge label or
  // other callout costs most, drifting a row away from the box next, then covering an edge's end (phones:
  // edges meet a box at its top and bottom centre), then sliding sideways. A callout right above or below another
  // box reads as that box's, so that space costs like an obstacle. The frame grows to fit, so only the sides are clamped.
  const calloutBoxes = (callouts, L, edges, ds, obstacles, shown) => callouts.reduce((placed, c) => {
    const p = L.pos[c.on], w = calloutW(c.text), h = 22;
    const linked = (up) => edges.some((e) => {
      const o = e.from === c.on ? e.to : e.to === c.on ? e.from : null;
      return o && (up ? L.pos[o].y < p.y : L.pos[o].y > p.y);
    });
    // every edge between rows leaves the bottom of the upper box and enters the top of the lower one
    const ends = L.dir !== "v" ? [] : edges.flatMap((e, i) => {
      if (L.pos[e.from].y === L.pos[e.to].y) return [];
      const [x0, y0, , , , , x3, y3] = ds[i].match(/-?[\d.]+/g).map(Number), down = y3 > y0;
      return [{ x: x0 - 3, y: down ? y0 : y0 - 40, w: 6, h: 40 }, { x: x3 - 3, y: down ? y3 - 40 : y3, w: 6, h: 40 }];
    });
    const theirs = shown.filter((id) => id !== c.on).map((id) => ({ x: L.pos[id].x, y: L.pos[id].y - 34, w: NODE_W, h: NODE_H + 68 }));
    const belowFirst = L.dir === "v" && linked(true) && !linked(false);
    const hard = [...obstacles, ...placed];
    // centred, flush with either side of the box, or just clear of something in the way (a lane title, say)
    const xs = [p.x + NODE_W / 2 - w / 2, p.x, p.x + NODE_W - w, p.x - w / 2, p.x + NODE_W - w / 2,
      ...hard.flatMap((o) => [o.x + o.w + 6, o.x - w - 6])].map((x) => clamp(x, 2, L.width - w - 2));
    const ys = [0, 1, 2, 3].flatMap((j) => (belowFirst ? [1, 0] : [0, 1]).map((below) => ({ j, y: below ? p.y + NODE_H + 6 + j * 26 : p.y - 28 - j * 26 })));
    const spots = ys.flatMap(({ j, y }) => xs.map((x) => ({ c, x, y, w, h, j })));
    const cost = (r) => 10 * hard.reduce((s, o) => s + overlapArea(r, o), 0) + 200 * r.j
      + [...ends, ...theirs].reduce((s, o) => s + overlapArea(r, o), 0) + Math.abs(r.x + w / 2 - p.x - NODE_W / 2) / 2;
    return [...placed, spots.reduce((best, r) => (cost(r) < cost(best) ? r : best))];
  }, []);

  // ---- svg fragments; ids carry the step index so figures on one page never collide ----
  const nodeSvg = (c, p, cls) => `
    <g class="node ${cls}" data-id="${esc(c.id)}" transform="translate(${p.x},${p.y})" role="button" tabindex="0" aria-label="Show details for ${esc(c.label)}">
      <rect class="box" width="${NODE_W}" height="${NODE_H}" rx="10"/>
      <circle cx="20" cy="${NODE_H / 2}" r="5" style="fill:var(--k-${esc(c.kind)})"/>
      <text class="label" x="34" y="${c.sublabel ? 28 : 37}">${esc(c.label)}</text>
      ${c.sublabel ? `<text class="sub" x="34" y="47">${esc(c.sublabel)}</text>` : ""}
    </g>`;

  const edgeSvg = (e, i, d, lbl, pre) => {
    const dots = e.animate ? [0, 0.55, 1.1].map((t) =>
      `<circle class="dot" r="4"><animateMotion dur="1.65s" begin="${-(t + i * 0.2)}s" repeatCount="indefinite" path="${d}"/></circle>`).join("") : "";
    return `
      <g class="edge ${e.confidence === "inferred" ? "inferred" : ""} ${e.animate ? "hot" : ""}">
        <path d="${d}" marker-end="url(#${pre}arrow${e.animate ? "-hot" : ""})"/>
        ${dots}
        ${lbl ? `<rect class="elabel-bg" x="${lbl.x}" y="${lbl.y}" width="${lbl.w}" height="${lbl.h}" rx="${lbl.h / 2}"/>
        <text class="elabel" x="${lbl.x + lbl.w / 2}" y="${lbl.y + 15}" text-anchor="middle">${esc(e.label)}</text>` : ""}
      </g>`;
  };

  const edgesSvg = (edges, ds, L, obstacles, pre) => edges.reduce((acc, e, i) => {
    const d = ds[i], lines = ds.filter((_, j) => j !== i).flatMap(samples);
    const lbl = e.label ? placeLabel(d, e.label, [...obstacles, ...acc.placed], lines, L) : null;
    return { svg: acc.svg + edgeSvg(e, i, d, lbl, pre), placed: lbl ? [...acc.placed, lbl] : acc.placed };
  }, { svg: "", placed: [] });

  const calloutSvg = ({ c, x, y, w, h }) => `<g class="callout ${esc(c.kind)}"><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${h / 2}"/>
    <text x="${x + w / 2}" y="${y + 15}" text-anchor="middle">${esc(c.text)}</text></g>`;

  const defsSvg = (pre) => {
    const marker = (id, color) => `<marker id="${pre}${id}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" style="fill:${color}"/></marker>`;
    return `<defs>${marker("arrow", "rgba(0,0,0,.3)")}${marker("arrow-hot", "#2563eb")}</defs>`;
  };

  // long labels: shrink the font in one step so the text fits inside the box. Text width scales with font size, so
  // one measure gives the width at full size (a measure-and-retry loop never sees its change under reduced motion,
  // where every property transitions); re-running after the web font loads can grow a label back.
  const fitNodeText = (svg) => svg.querySelectorAll(".node text").forEach((t) => {
    const room = NODE_W - 34 - 10, base = t.classList.contains("sub") ? SUB_PX : LABEL_PX;
    const full = (t.getComputedTextLength() * base) / parseFloat(getComputedStyle(t).fontSize);
    t.style.fontSize = full > room ? `${Math.max(9, Math.floor((base * room) / full * 2) / 2)}px` : "";
  });

  FIGURES.architecture = (fig, ctx) => {
    const sys = ctx.post.system;
    const pre = `s${ctx.index}-`;
    const show = new Set(fig.show), focus = new Set(fig.focus || []);
    const comps = sys.components.filter((c) => show.has(c.id));
    const shownLayers = new Set(comps.map((c) => c.layer));
    const keep = sys.layers.map((_, i) => i).filter((i) => shownLayers.has(i));
    let L = layoutFor(ctx.post, matchMedia("(max-width: 900px)").matches ? "v" : "h", keep);
    const edges = fig.edges || [];
    const cls = (c) => [focus.has(c.id) && "focus", focus.size && !focus.has(c.id) && "dim", c.confidence === "inferred" && "inferred"].filter(Boolean).join(" ");

    const build = () => {
      const nodeBoxes = comps.map((c) => ({ ...L.pos[c.id], w: NODE_W, h: NODE_H }));
      const titleBoxes = L.lanes.map((l, i) => {
        const w = sys.layers[i].length * CH_CALLOUT + 8;   // + slack: the estimate runs short on wide glyphs
        return { x: l.anchor === "middle" ? l.tx - w / 2 : l.tx, y: l.ty - 13, w, h: 17 };
      }).filter((_, i) => shownLayers.has(i));
      const off = ports(edges, L), ds = edges.map((x, i) => edgePath(L.pos[x.from], L.pos[x.to], L.dir, off[i]));
      // edge labels first: they must sit by their curve, while a callout has spots all round its box
      const e = edgesSvg(edges, ds, L, [...nodeBoxes, ...titleBoxes], pre);
      const callouts = calloutBoxes(fig.callouts || [], L, edges, ds, [...nodeBoxes, ...titleBoxes, ...e.placed], comps.map((c) => c.id));
      // grow the frame to fit stacked callouts
      const top = Math.min(0, ...callouts.map((b) => b.y - 4)), bottom = Math.max(L.height, ...callouts.map((b) => b.y + b.h + 4));
      return `<svg viewBox="0 ${top} ${L.width} ${bottom - top}" style="max-width:${L.width}px" role="group" aria-label="${esc(`Architecture: ${comps.map((c) => c.label).join(", ")}`)}">`
        + defsSvg(pre)
        + L.lanes.map((l, i) => !shownLayers.has(i) ? "" : `<rect class="lane" x="${l.x}" y="${l.y}" width="${l.w}" height="${l.h}" rx="12"/>`).join("")
        + `<g class="edges">${e.svg}</g>`
        // titles after the edges, with a halo in the colour behind them, so a line passing through never crosses the words
        + L.lanes.map((l, i) => !shownLayers.has(i) ? "" : `<text class="layer-title" x="${l.tx}" y="${l.ty}" text-anchor="${l.anchor}"
          style="stroke:var(--${L.dir === "v" ? "white" : "canvas"})">${esc(sys.layers[i])}</text>`).join("")
        + comps.map((c) => nodeSvg(c, L.pos[c.id], cls(c))).join("")
        + `<g class="callouts">${callouts.map(calloutSvg).join("")}</g>`
        + `</svg><aside class="detail" hidden aria-live="polite"></aside>`;
    };
    const html = build();

    let wired = null;
    const wire = (root) => {
      let svg = root.querySelector("svg");
      if (wired === svg) return svg;
      // columns that would shrink labels below MIN_LABEL_PX give way to the rows layout
      const w = svg.getBoundingClientRect().width;
      if (L.dir === "h" && w > 0 && w * LABEL_PX < L.width * MIN_LABEL_PX) {
        L = layoutFor(ctx.post, "v", keep);
        root.innerHTML = build();
        svg = root.querySelector("svg");
      }
      const detail = root.querySelector(".detail");
      wired = svg;
      svg.pauseAnimations();   // loops start paused; the controller starts them when on screen
      fitNodeText(svg);
      document.fonts.ready.then(() => fitNodeText(svg));   // re-fit once the web font is in
      let opener = null;
      const hide = () => { detail.hidden = true; detail.innerHTML = ""; if (opener) opener.focus(); opener = null; };
      const open = (node) => {
        const c = comps.find((x) => x.id === node.dataset.id);
        opener = node;
        detail.innerHTML = `<button type="button" aria-label="Close component details">Close</button><strong>${esc(c.label)}</strong>${c.confidence === "inferred" ? " <em>(inferred)</em>" : ""}<p>${esc(c.detail || "No additional detail provided.")}</p>`;
        detail.hidden = false;
      };
      svg.addEventListener("click", (ev) => { const node = ev.target.closest(".node"); if (node) open(node); });
      svg.addEventListener("keydown", (ev) => {
        const node = ev.target.closest(".node");
        if (node && (ev.key === "Enter" || ev.key === " ")) { ev.preventDefault(); open(node); }
        else if (ev.key === "Escape" && !detail.hidden) hide();
      });
      detail.addEventListener("click", (ev) => { if (ev.target.closest("button")) hide(); });
      detail.addEventListener("keydown", (ev) => { if (ev.key === "Escape") hide(); });
      return svg;
    };

    return {
      html,
      frames: 1,
      loop: edges.some((e) => e.animate),
      show(root) { wire(root); },
      start(root) { wire(root).unpauseAnimations(); },
      stop(root) { wire(root).pauseAnimations(); },
    };
  };
})();
