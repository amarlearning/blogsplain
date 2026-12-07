// sequence: what happens in order between 2–5 parties. Actors are columns with a lifeline;
// each message is one row, so labels never share a row and cannot overlap each other.
(() => {
  const S = '.fig[data-type="sequence"]';
  const WIDE = { font: 13, ch: 7.5, maxW: 820, minGap: 150, maxGap: 230, headMax: 150 };
  const NARROW = { font: 12, ch: 6.9, w: 440, headMax: 128 };   // ch: v1 CH_LABEL (px per char at 12px Inter), scaled for 13px
  const LINE = 16, PAD = 8, HEAD_TOP = 4, ROW_GAP = 14, MOVE = { duration: 500, easing: "ease-in-out" };

  document.head.insertAdjacentHTML("beforeend", `<style>
  ${S} svg { margin: 0 auto; }
  ${S} .actor rect { fill: var(--white); stroke: var(--line-strong); }
  ${S} .actor text { font-weight: 600; fill: var(--ink); }
  ${S} .lifeline { stroke: var(--ink-20); stroke-dasharray: 3 4; }
  ${S} .msg path.line { fill: none; stroke: var(--ink-60); stroke-width: 1.6; }
  ${S} .msg.return path.line { stroke-dasharray: 6 4; }
  ${S} .msg.inferred path.line { stroke: var(--ink-40); stroke-dasharray: 2 4; stroke-linecap: round; opacity: .7; }
  ${S} .msg .lbl-bg { fill: var(--white); }
  ${S} .msg.inferred .lbl-bg { stroke: var(--ink-20); stroke-dasharray: 3 3; }
  ${S} .msg text { font-weight: 500; fill: var(--ink-95); }
  ${S} .msg.return text, ${S} .msg.inferred text { fill: var(--graphite); }
  ${S} .msg.note .lbl-bg { fill: var(--note); }
  ${S} .msg.note text { fill: var(--ink); }
  ${S} .msg.note.inferred .lbl-bg { fill: var(--canvas); stroke: var(--ink-40); }
  ${S} .dot { fill: var(--blue); }
  </style>`);

  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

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
  // text block centred on cx; font shrinks only if the block would not fit the frame
  const textSvg = (lines, cx, top, font, ch, W) => {
    const size = Math.min(font, font * (W - 4 - 2 * PAD) / (longest(lines) * ch));
    return `<text x="${cx}" y="${top}" text-anchor="middle" style="font-size:${size.toFixed(1)}px">${lines.map((l, i) =>
      `<tspan x="${cx}" dy="${i ? LINE : LINE - 1}">${esc(l)}</tspan>`).join("")}</text>`;
  };

  // actor names: shrink only when the rendered text is wider than its box
  const fitHeads = (svg, room, font) => svg.querySelectorAll(".actor text").forEach((t) => {
    t.style.fontSize = `${font}px`;
    const w = Math.max(...[...t.children].map((s) => s.getComputedTextLength()));
    if (w > room) t.style.fontSize = `${Math.max(9, font * room / w).toFixed(1)}px`;
  });

  const layout = (fig, narrow) => {
    const n = fig.actors.length, idx = Object.fromEntries(fig.actors.map((a, i) => [a.id, i]));
    const C = narrow ? NARROW : WIDE;
    let W, headW, gap;
    if (narrow) {
      W = C.w;
      headW = Math.min(C.headMax, (W - 8 - (n - 1) * 4) / n);
      gap = (W - headW - 8) / (n - 1);
    } else {
      // lanes wide enough for the longest one-lane label, within the card
      const oneLane = fig.messages.filter((m) => Math.abs(idx[m.from] - idx[m.to]) === 1).map((m) => m.label.length * C.ch + 2 * PAD + 24);
      gap = Math.max(C.minGap, Math.min(C.maxGap, ...oneLane));
      headW = Math.min(C.headMax, gap - 20);
      gap = Math.min(gap, (C.maxW - headW - 8) / (n - 1));
      W = (n - 1) * gap + headW + 8;
    }
    const x = (id) => 4 + headW / 2 + idx[id] * gap;
    const heads = fig.actors.map((a) => {
      const lines = wrap(a.label, headW - 2 * PAD, C.ch);
      return { a, lines, x: x(a.id) };
    });
    const headH = Math.max(...heads.map((h) => h.lines.length)) * LINE + 2 * PAD + 2;
    let y = HEAD_TOP + headH + 18;
    const rows = fig.messages.map((m, i) => {
      const x1 = x(m.from), x2 = x(m.to), span = Math.abs(x2 - x1);
      const lines = wrap(m.label, Math.max(span, m.kind === "note" ? gap : 0) - 2 * PAD - 8, C.ch);
      const w = Math.min(W - 4, longest(lines) * C.ch + 2 * PAD), h = lines.length * LINE + 6;
      const cx = Math.max(2 + w / 2, Math.min(W - 2 - w / 2, (x1 + x2) / 2));
      const row = { m, i, x1, x2, cx, w, h, lines, top: y };
      if (m.kind === "note") { row.w = Math.max(w, span + 24); y += h + ROW_GAP; }
      else { row.ay = y + h + 4; y = row.ay + ROW_GAP + 4; }
      return row;
    });
    return { C, W, H: y + 8, headW, headH, heads, rows };
  };

  const defsSvg = (pre, W, H, rows) => {
    const marker = (id, color, open) => `<marker id="${pre}${id}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">`
      + (open ? `<path d="M1,1 L9,5 L1,9" style="fill:none;stroke:${color};stroke-width:1.6"/>` : `<path d="M0,0 L10,5 L0,10 z" style="fill:${color}"/>`) + `</marker>`;
    // one reveal mask per arrow: stroke-dashoffset draws it in, dashes and head included
    const masks = rows.filter((r) => r.m.kind !== "note").map((r) =>
      `<mask id="${pre}m${r.i}" maskUnits="userSpaceOnUse" x="0" y="0" width="${W}" height="${H}"><path class="reveal" d="M${r.x1},${r.ay} L${r.x2},${r.ay}" pathLength="1" stroke-dasharray="1 1" stroke="#fff" stroke-width="14"/></mask>`).join("");
    return `<defs>${marker("arrow", "rgba(0,0,0,.6)")}${marker("open", "rgba(0,0,0,.6)", true)}${marker("arrow-faint", "rgba(0,0,0,.4)")}${marker("open-faint", "rgba(0,0,0,.4)", true)}${masks}</defs>`;
  };

  const msgSvg = (r, L, pre) => {
    const { m } = r, inferred = m.confidence === "inferred";
    const cls = ["msg", m.kind, inferred && "inferred"].filter(Boolean).join(" ");
    const bg = (rx) => `<rect class="lbl-bg" x="${r.cx - r.w / 2}" y="${r.top}" width="${r.w}" height="${r.h}" rx="${rx}"/>`;
    const text = textSvg(r.lines, r.cx, r.top, L.C.font, L.C.ch, L.W);
    const title = `<title>${esc(`${m.label}${inferred ? " (inferred)" : ""}`)}</title>`;
    if (m.kind === "note") return `<g class="${cls}" data-i="${r.i}">${title}${bg(Math.min(r.h / 2, 12))}${text}</g>`;
    const head = `${m.kind === "async" ? "open" : "arrow"}${inferred ? "-faint" : ""}`;
    const dir = Math.sign(r.x2 - r.x1);
    return `<g class="${cls}" data-i="${r.i}">${title}
      <g mask="url(#${pre}m${r.i})"><path class="line" d="M${r.x1 + dir * 2},${r.ay} L${r.x2 - dir * 1},${r.ay}" marker-end="url(#${pre}${head})"/></g>
      ${bg(6)}${text}</g>`;
  };

  FIGURES.sequence = (fig, ctx) => {
    const L = layout(fig, matchMedia("(max-width: 900px)").matches);
    const pre = `s${ctx.index}-`, { C, W, H } = L;
    const label = new Map(fig.actors.map((a) => [a.id, a.label]));
    const aria = `Sequence: ${fig.messages.map((m, i) => m.kind === "note"
      ? `${i + 1}. note on ${label.get(m.from)}: ${m.label}`
      : `${i + 1}. ${label.get(m.from)} to ${label.get(m.to)} (${m.kind}): ${m.label}`).join("; ")}`;

    const html = `<svg viewBox="0 0 ${W} ${H}" style="max-width:${W}px" role="img" aria-label="${esc(aria)}">`
      + defsSvg(pre, W, H, L.rows)
      + L.heads.map((h) => `<line class="lifeline" x1="${h.x}" y1="${HEAD_TOP + L.headH}" x2="${h.x}" y2="${H - 6}"/>`).join("")
      + L.heads.map((h) => `<g class="actor"><rect x="${h.x - L.headW / 2}" y="${HEAD_TOP}" width="${L.headW}" height="${L.headH}" rx="8"/>
        ${textSvg(h.lines, h.x, HEAD_TOP + (L.headH - h.lines.length * LINE) / 2 - 3, C.font, C.ch, Infinity)}</g>`).join("")
      + L.rows.map((r) => msgSvg(r, L, pre)).join("")
      + `<circle class="dot" r="4" cx="0" cy="0" style="opacity:0"/></svg>`;

    let fontsHooked = false;
    return {
      html,
      frames: fig.messages.length,
      show(root, frame, animate) {
        const svg = root.querySelector("svg"), dot = svg.querySelector(".dot");
        const fit = () => fitHeads(svg, L.headW - 8, C.font);
        fit();
        if (!fontsHooked) { fontsHooked = true; document.fonts.ready.then(fit); }   // re-measure once the web font is in
        svg.getAnimations({ subtree: true }).forEach((a) => a.cancel());
        svg.querySelectorAll(".msg").forEach((g) => { g.style.opacity = +g.dataset.i <= frame ? 1 : 0; });
        svg.querySelectorAll(".reveal").forEach((p) => { p.style.strokeDashoffset = "0px"; });
        dot.style.opacity = 0;
        if (!animate) return;
        const r = L.rows[frame], g = svg.querySelector(`.msg[data-i="${frame}"]`);
        g.animate([{ opacity: 0 }, { opacity: 1 }], MOVE);
        if (r.m.kind === "note") return;
        svg.querySelector(`#${pre}m${frame} .reveal`).animate([{ strokeDashoffset: "1px" }, { strokeDashoffset: "0px" }], MOVE);
        dot.animate([
          { transform: `translate(${r.x1}px,${r.ay}px)`, opacity: 1 },
          { transform: `translate(${r.x2}px,${r.ay}px)`, opacity: 1, offset: 0.9 },
          { transform: `translate(${r.x2}px,${r.ay}px)`, opacity: 0 },
        ], MOVE);
      },
    };
  };
})();
