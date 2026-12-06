// bars: numbers before vs after. One row per item, two bars on one shared scale from zero:
// grey before, accent after. A range [lo, hi] is a capped span; zero is a 2px stub.
// Frame 0 shows the before bars; frame 1 grows the after bars from zero (transform only).
(() => {
  const S = '.fig[data-type="bars"]';
  const WIDE = { W: 800, labelW: 200 }, NARROW = { W: 440, labelW: 0 };
  // VCH: width per value character at 13px; Inter semibold tabular digits run ~8.6px
  const BAR = 18, GAP = 6, ROW_GAP = 22, LINE = 18, HEAD = 34, VFONT = 13, VCH = 9, LFONT = 14, LCH = 8.4;
  const MOVE = { duration: 500, easing: "ease-in-out" };

  document.head.insertAdjacentHTML("beforeend", `<style>
  ${S} svg { margin: 0 auto; }
  ${S} .bar.before, ${S} .swatch.before { fill: #b9b6b2; stroke: #b9b6b2; }
  ${S} .bar.after, ${S} .swatch.after { fill: var(--signal-blue); stroke: var(--signal-blue); }
  ${S} .bar > rect { stroke: none; }
  ${S} .bar.range > rect { fill-opacity: .6; }
  ${S} .bar .cap { stroke-width: 2; }
  ${S} .axis { stroke: var(--ink-40); stroke-width: 1; }
  ${S} .item-label { font-weight: 600; fill: var(--ink); }
  ${S} .val { font-weight: 600; fill: var(--ink-95); font-variant-numeric: tabular-nums; }
  ${S} .val.before { fill: var(--graphite); }
  ${S} .key { font-weight: 500; fill: var(--graphite); }
  </style>`);

  const hiOf = (n) => (Array.isArray(n) ? n[1] : n);
  // words into lines no wider than `room`
  const wrap = (text, room, ch) => String(text).split(" ").reduce((lines, w) => {
    const last = lines[lines.length - 1];
    if (last && (last + " " + w).length * ch <= room) lines[lines.length - 1] = last + " " + w;
    else lines.push(w);
    return lines;
  }, []);

  const layout = (fig, narrow) => {
    const C = narrow ? NARROW : WIDE, W = C.W, x0 = narrow ? 2 : C.labelW + 16;
    const vals = fig.items.flatMap((it) => [it.before, it.after]);
    const valRoom = Math.max(...vals.map((v) => String(v).length * VCH)) + 10;
    // value strings sit after the bar end; if that leaves the bars too little room, they go under each bar
    const below = valRoom > (W - x0) * 0.45;
    const barMax = W - x0 - (below ? 4 : valRoom);
    const max = Math.max(...fig.items.flatMap((it) => [hiOf(it.before_n), hiOf(it.after_n)])) || 1;
    const x = (v) => x0 + (v / max) * barMax;
    let y = HEAD;
    const rows = fig.items.map((it) => {
      const lines = wrap(it.label, narrow ? W - 4 : C.labelW, LCH);
      const top = y, barTop = narrow ? y + lines.length * LINE + 4 : y;
      const barH = BAR + (below ? LINE : 0);
      const bars = ["before", "after"].map((k, j) => ({ k, n: it[`${k}_n`], s: it[k], y: barTop + j * (barH + GAP) }));
      const barsH = 2 * barH + GAP;
      y = narrow ? barTop + barsH + ROW_GAP : top + Math.max(barsH, lines.length * LINE) + ROW_GAP;
      return { it, lines, top, bars };
    });
    return { W, H: y - ROW_GAP + 8, x0, x, below, rows, narrow };
  };

  FIGURES.bars = (fig, ctx) => {
    const { esc } = ctx, L = layout(fig, matchMedia("(max-width: 900px)").matches);
    const { W, H, x0, x } = L, unit = fig.items[0].unit;
    const fmt = (n) => (Array.isArray(n) ? `${n[0]} to ${n[1]}` : n);
    const aria = `Before and after, in ${unit}: ${fig.items.map((it) => `${it.label}: ${it.before} before, ${it.after} after`).join("; ")}.`;

    const barSvg = (b) => {
      const range = Array.isArray(b.n), lo = range ? b.n[0] : 0, hi = hiOf(b.n);
      const a = x(lo), w = Math.max(2, x(hi) - a), cls = `bar ${b.k}${range ? " range" : ""}${hi === 0 ? " zero" : ""}`;
      const caps = range ? [a, a + w].map((cx) => `<line class="cap" x1="${cx}" y1="${b.y - 3}" x2="${cx}" y2="${b.y + BAR + 3}"/>`).join("") : "";
      const tx = L.below ? x0 : a + w + 6, ty = L.below ? b.y + BAR + LINE - 3 : b.y + BAR / 2;
      return `<g class="${cls}" style="transform-origin:${x0}px ${b.y}px"><title>${esc(`${b.k}: ${b.s} (${fmt(b.n)} ${unit})`)}</title>`
        + `<rect x="${a}" y="${b.y}" width="${w}" height="${BAR}" rx="${Math.min(3, w / 2)}"/>${caps}</g>`
        + `<text class="val ${b.k}" x="${tx}" y="${ty}" dominant-baseline="central" style="font-size:${VFONT}px">${esc(b.s)}</text>`;
    };
    const rowSvg = (r) => {
      const ly = r.top + (L.narrow ? 0 : 1);
      return `<text class="item-label" style="font-size:${LFONT}px">${r.lines.map((l, i) =>
        `<tspan x="0" y="${ly + i * LINE}" dominant-baseline="hanging">${esc(l)}</tspan>`).join("")}</text>`
        + r.bars.map(barSvg).join("");
    };
    const key = (cls, label, kx) => `<rect class="swatch ${cls}" x="${kx}" y="6" width="12" height="12" rx="2"/><text class="key" x="${kx + 18}" y="12" dominant-baseline="central" style="font-size:13px">${label}</text>`;
    const unitText = `Scale in ${esc(unit)}, from 0`;
    const firstBar = L.rows[0].bars[0].y, lastBar = L.rows[L.rows.length - 1].bars[1];

    const html = `<svg viewBox="0 0 ${W} ${H}" style="max-width:${W}px" role="img" aria-label="${esc(aria)}">`
      + key("before", "Before", 0) + key("after", "After", 84)
      + `<text class="key" x="${W}" y="12" text-anchor="end" dominant-baseline="central" style="font-size:13px">${unitText}</text>`
      + `<line class="axis" x1="${x0}" y1="${firstBar - 6}" x2="${x0}" y2="${lastBar.y + BAR + 6}"/>`
      + L.rows.map(rowSvg).join("") + `</svg>`;

    let last = -1;
    return {
      html,
      frames: 2,
      show(root, frame, animate) {
        const svg = root.querySelector("svg"), grown = frame >= 1;
        svg.getAnimations({ subtree: true }).forEach((a) => a.cancel());
        const bars = [...svg.querySelectorAll("g.bar.after")], vals = [...svg.querySelectorAll(".val.after")];
        bars.forEach((g) => { g.style.transform = grown ? "none" : "scaleX(0)"; });
        vals.forEach((t) => { t.style.opacity = grown ? 1 : 0; });
        if (animate && (last >= 1) !== grown) {
          const t = grown ? ["scaleX(0)", "scaleX(1)"] : ["scaleX(1)", "scaleX(0)"];
          bars.forEach((g) => g.animate([{ transform: t[0] }, { transform: t[1] }], MOVE));
          vals.forEach((v) => v.animate([{ opacity: grown ? 0 : 1 }, { opacity: grown ? 1 : 0 }], MOVE));
        }
        last = frame;
      },
    };
  };
})();
