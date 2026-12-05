// states: phases and the moves between them (a migration, a failover). Boxes in a row (a two-column
// snake on phones); the next-state move is a straight arrow, a move back arcs below, a skip arcs above.
// Frame k highlights state k; with `current`, frames stop at it, so the last frame is where things are now.
(() => {
  const S = '.fig[data-type="states"]';
  const WIDE = { maxW: 820, boxMax: 180, font: 13, ch: 7.5, lfont: 12, lch: 6.9 };
  const NARROW = { W: 440, boxW: 150, font: 12, ch: 6.9, lfont: 11, lch: 6.4 };
  const LINE = 16, LL = 14, ARC_LBL = 140, MOVE = { duration: 500, easing: "ease-in-out" };

  document.head.insertAdjacentHTML("beforeend", `<style>
  ${S} svg { margin: 0 auto; }
  ${S} .state rect.box { fill: var(--white); stroke: var(--line-strong); }
  ${S} .state rect.hi { fill: var(--sky-tint); stroke: var(--blue); stroke-width: 2; opacity: 0; }
  ${S} .state text { font-weight: 600; fill: var(--ink); }
  ${S} .trans path { fill: none; stroke: var(--ink-60); stroke-width: 1.6; }
  ${S} .trans.inferred path { stroke: var(--ink-40); stroke-dasharray: 2 4; stroke-linecap: round; opacity: .7; }
  ${S} .tlbl .lbl-bg { fill: var(--white); }
  ${S} .tlbl.inferred .lbl-bg { stroke: var(--ink-20); stroke-dasharray: 3 3; }
  ${S} .tlbl text { font-weight: 500; fill: var(--ink-95); }
  ${S} .tlbl.inferred text { fill: var(--graphite); }
  ${S} .state-note { margin: 10px auto 0; min-height: 1.45em; font-size: 14px; line-height: 1.45; color: var(--graphite); text-align: center; max-width: 60ch; }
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
  const longest = (lines) => Math.max(...lines.map((l) => l.length));
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const overlapArea = (r, s) => Math.max(0, Math.min(r.x + r.w, s.x + s.w) - Math.max(r.x, s.x)) * Math.max(0, Math.min(r.y + r.h, s.y + s.h) - Math.max(r.y, s.y));
  const bez = ([a, b, c, d], t) => {
    const u = 1 - t, w = [u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t];
    return { x: w[0] * a.x + w[1] * b.x + w[2] * c.x + w[3] * d.x, y: w[0] * a.y + w[1] * b.y + w[2] * c.y + w[3] * d.y };
  };
  const cubicD = ([a, b, c, d]) => `M${a.x},${a.y} C${b.x},${b.y} ${c.x},${c.y} ${d.x},${d.y}`;

  // first spot along the curve that hits nothing; otherwise the least-bad one. Always inside the frame.
  const placeLabel = (cv, lbl, obstacles, W, H) => {
    const spots = [0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8].flatMap((t) => [[0, 0], [0, -24], [0, 24], [-44, 0], [44, 0], [0, -48], [0, 48]].map(([dx, dy]) => {
      const p = bez(cv, t);
      return { x: clamp(p.x - lbl.w / 2 + dx, 2, W - lbl.w - 2), y: clamp(p.y - lbl.h / 2 + dy, 2, H - lbl.h - 2) };
    }));
    const cost = (s) => obstacles.reduce((sum, o) => sum + overlapArea({ ...s, w: lbl.w, h: lbl.h }, o), 0);
    return spots.find((s) => cost(s) === 0) || spots.reduce((b, s) => (cost(s) < cost(b) ? s : b));
  };

  const layout = (fig, narrow) => {
    const C = narrow ? NARROW : WIDE, n = fig.states.length;
    const idx = Object.fromEntries(fig.states.map((s, i) => [s.id, i]));
    // the first i → i+1 move is the straight arrow; every other move is an arc
    const seen = new Set();
    const trans = fig.transitions.map((t, i) => {
      const a = idx[t.from], b = idx[t.to], fwd = b === a + 1 && !seen.has(a);
      if (fwd) seen.add(a);
      return { t, i, a, b, kind: fwd ? "fwd" : b <= a ? "back" : "skip" };
    });
    const arcs = trans.filter((r) => r.kind !== "fwd");
    const lblBox = (text, room) => {
      const lines = wrap(text, room, C.lch);
      return { lines, w: Math.min(room + 8, longest(lines) * C.lch + 14), h: lines.length * LL + 6 };
    };

    // one row of up to 4 (wide); otherwise a snake grid, 3 columns wide or 2 on phones
    const cols = narrow ? 2 : n <= 4 ? n : 3, rows = Math.ceil(n / cols);
    const gap = narrow ? C.W - 8 - 2 * C.boxW : 110, boxW = narrow ? C.boxW : Math.min(C.boxMax, (C.maxW - 8 - (cols - 1) * gap) / cols);
    const W = cols * boxW + (cols - 1) * gap + 8;
    const lines = fig.states.map((s) => wrap(s.label, boxW - 16, C.ch));
    const BH = Math.max(...lines.map((l) => l.length)) * LINE + 20;
    const pos = (i) => { const r = Math.floor(i / cols), k = i % cols, c = r % 2 ? cols - 1 - k : k; return { r, c, x: 4 + c * (boxW + gap) }; };
    const fwdH = Math.max(0, ...trans.filter((r) => r.kind === "fwd" && pos(r.a).r === pos(r.b).r).map((r) => lblBox(r.t.label, gap - 12).h));
    const fwdTop = Math.max(8, fwdH - BH / 2 + 10);
    if (rows > 1) {
      // room for arcs only where they run: between rows, or under the last row
      const lastRow = (r) => pos(r.a).r === rows - 1 && pos(r.b).r === rows - 1;
      const rowGap = 60 + (arcs.some((r) => !lastRow(r)) ? 44 : 0), rowY = (r) => fwdTop + r * (BH + rowGap);
      return finish({ C, W, H: rowY(rows - 1) + BH + (arcs.some(lastRow) ? 64 : 8), boxW, BH, gap, lines, pos, rowY, trans, lblBox, grid: true });
    }
    // one row: arcs nest, shorter spans closer to the row, so each apex label gets its own height
    const level = (kind) => arcs.filter((r) => r.kind === kind).sort((p, q) => Math.abs(p.b - p.a) - Math.abs(q.b - q.a)).forEach((r, k) => { r.level = k; });
    level("back"); level("skip");
    const depth = (k) => 34 + k * 44;
    const deepest = (kind) => Math.max(-1, ...arcs.filter((r) => r.kind === kind).map((r) => r.level));
    const top = Math.max(fwdTop, deepest("skip") >= 0 ? depth(deepest("skip")) + 24 : 0);
    const H = top + BH + (deepest("back") >= 0 ? depth(deepest("back")) + 24 : 8);
    return finish({ C, W, H, boxW, BH, gap, lines, pos, rowY: () => top, trans, lblBox, depth });
  };

  // geometry for boxes, arrows, arcs and their labels
  const finish = (L) => {
    const { W, H, boxW, BH, gap, pos, rowY, trans, lblBox, grid } = L;
    const boxes = L.lines.map((lines, i) => { const p = pos(i), y = rowY(p.r); return { ...p, y, w: boxW, h: BH, lines, cx: p.x + boxW / 2, cy: y + BH / 2 }; });
    const obstacles = boxes.map((b) => ({ x: b.x - 2, y: b.y - 2, w: b.w + 4, h: b.h + 4 }));
    const off = Math.min(24, boxW / 4);
    trans.filter((r) => r.kind === "fwd").forEach((r) => {
      const A = boxes[r.a], B = boxes[r.b];
      if (A.y === B.y) {                     // same row: straight across the gap, label above the arrow
        const dir = Math.sign(B.x - A.x), x1 = dir > 0 ? A.x + A.w : A.x, x2 = dir > 0 ? B.x : B.x + B.w;
        const lb = lblBox(r.t.label, gap - 12);
        r.d = `M${x1 + dir * 2},${A.cy} L${x2 - dir * 3},${A.cy}`;
        r.lbl = { ...lb, x: (x1 + x2) / 2 - lb.w / 2, y: A.cy - 5 - lb.h };
      } else {                               // grid: down to the next row, label beside the arrow, toward the middle
        const lb = lblBox(r.t.label, W / 2 - 24), mid = (A.y + A.h + B.y) / 2;
        r.d = `M${A.cx},${A.y + A.h + 2} L${B.cx},${B.y - 3}`;
        r.lbl = { ...lb, x: A.c ? A.cx - 10 - lb.w : A.cx + 10, y: mid - lb.h / 2 };
      }
      obstacles.push(r.lbl);
    });
    trans.filter((r) => r.kind !== "fwd").forEach((r) => {
      const A = boxes[r.a], B = boxes[r.b], s = r.kind === "back" ? -1 : 1;
      let cv;
      if (A.y === B.y) {                     // same row: back arcs dip below, skips rise above (grid: always below)
        const below = r.kind === "back" || grid, dep = grid ? 34 : L.depth(r.level), k = (below ? 1 : -1) * dep * 4 / 3;
        const y = below ? A.y + A.h : A.y, x1 = A.cx + s * off, x2 = B.cx - s * off;
        cv = [{ x: x1, y }, { x: x1, y: y + k }, { x: x2, y: y + k }, { x: x2, y }];
      } else {                               // grid, across rows: leave beside the straight arrows
        const down = B.y > A.y, p = { x: A.cx + s * off, y: down ? A.y + A.h : A.y }, q = { x: B.cx + s * off, y: down ? B.y : B.y + B.h };
        const k = (q.y - p.y) / 2;
        cv = [p, { x: p.x, y: p.y + k }, { x: q.x, y: q.y - k }, q];
      }
      r.d = cubicD(cv);
      const lb = lblBox(r.t.label, ARC_LBL);
      r.lbl = { ...lb, ...placeLabel(cv, lb, obstacles, W, H) };
      obstacles.push(r.lbl);
    });
    return { ...L, boxes };
  };

  const textSvg = (lines, cx, cy, font, lh) => `<text text-anchor="middle" style="font-size:${font}px">${lines.map((l, i) =>
    `<tspan x="${cx}" y="${cy + (i - (lines.length - 1) / 2) * lh}" dominant-baseline="central">${l}</tspan>`).join("")}</text>`;

  // shrink text only when the rendered line is wider than its box
  const fit = (svg, sel, font, pad) => svg.querySelectorAll(sel).forEach((g) => {
    const t = g.querySelector("text"), room = +g.querySelector("rect").getAttribute("width") - pad;
    t.style.fontSize = `${font}px`;
    const w = Math.max(...[...t.children].map((s) => s.getComputedTextLength()));
    if (w > room) t.style.fontSize = `${Math.max(8, font * room / w).toFixed(1)}px`;
  });

  FIGURES.states = (fig, ctx) => {
    const { esc } = ctx, pre = `s${ctx.index}-`;
    const L = layout(fig, matchMedia("(max-width: 900px)").matches);
    const { C, W, H, boxes } = L;
    const label = (id) => fig.states.find((s) => s.id === id).label;
    const hasNotes = fig.states.some((s) => s.note);
    const aria = `States: ${fig.states.map((s) => s.label).join(", ")}. Moves: ${fig.transitions.map((t) =>
      `${label(t.from)} to ${label(t.to)}, ${t.label}${t.confidence === "inferred" ? " (inferred)" : ""}`).join("; ")}.${fig.current ? ` Now: ${label(fig.current)}.` : ""}`;

    const marker = (id, color) => `<marker id="${pre}${id}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" style="fill:${color}"/></marker>`;
    const transSvg = (r) => {
      const inferred = r.t.confidence === "inferred", lb = r.lbl;
      return `<g class="trans ${r.kind}${inferred ? " inferred" : ""}"><title>${esc(`${label(r.t.from)} to ${label(r.t.to)}: ${r.t.label}${inferred ? " (inferred)" : ""}`)}</title>
        <path d="${r.d}" marker-end="url(#${pre}arrow${inferred ? "-faint" : ""})"/></g>`;
    };
    const lblSvg = (r) => `<g class="tlbl${r.t.confidence === "inferred" ? " inferred" : ""}"><rect class="lbl-bg" x="${r.lbl.x}" y="${r.lbl.y}" width="${r.lbl.w}" height="${r.lbl.h}" rx="6"/>
      ${textSvg(r.lbl.lines.map(esc), r.lbl.x + r.lbl.w / 2, r.lbl.y + r.lbl.h / 2, C.lfont, LL)}</g>`;
    const stateSvg = (b, i) => `<g class="state" data-id="${esc(fig.states[i].id)}" data-i="${i}"><title>${esc(fig.states[i].label)}</title>
      <rect class="box" x="${b.x}" y="${b.y}" width="${b.w}" height="${b.h}" rx="12"/><rect class="hi" x="${b.x}" y="${b.y}" width="${b.w}" height="${b.h}" rx="12"/>
      ${textSvg(b.lines.map(esc), b.cx, b.cy, C.font, LINE)}</g>`;

    const html = `<svg viewBox="0 0 ${W} ${H}" style="max-width:${W}px" role="img" aria-label="${esc(aria)}">`
      + `<defs>${marker("arrow", "rgba(0,0,0,.6)")}${marker("arrow-faint", "rgba(0,0,0,.4)")}</defs>`
      + L.trans.map(transSvg).join("") + boxes.map(stateSvg).join("") + L.trans.map(lblSvg).join("")
      + `</svg>${hasNotes ? `<p class="state-note" aria-live="polite"></p>` : ""}`;

    let svg = null, last = -1;
    const wire = (root) => {
      const s = root.querySelector("svg");
      if (s === svg) return s;
      svg = s; last = -1;
      const fitNow = () => { fit(s, ".state", C.font, 12); fit(s, ".tlbl", C.lfont, 6); };
      fitNow(); document.fonts.ready.then(fitNow);   // re-measure once the web font is in
      return s;
    };

    return {
      html,
      frames: fig.current ? fig.states.findIndex((s) => s.id === fig.current) + 1 : fig.states.length,
      show(root, frame, animate) {
        const s = wire(root), his = [...s.querySelectorAll(".state")];
        root.getAnimations({ subtree: true }).forEach((a) => a.cancel());
        his.forEach((g, i) => { g.classList.toggle("on", i === frame); g.querySelector(".hi").style.opacity = i === frame ? 1 : 0; });
        const note = root.querySelector(".state-note");
        if (note) note.textContent = fig.states[frame].note || "";
        if (animate && last !== frame) {
          his[frame].querySelector(".hi").animate([{ opacity: 0 }, { opacity: 1 }], MOVE);
          if (last >= 0) his[last].querySelector(".hi").animate([{ opacity: 1 }, { opacity: 0 }], MOVE);
          if (note) note.animate([{ opacity: 0 }, { opacity: 1 }], MOVE);
        }
        last = frame;
      },
    };
  };
})();
