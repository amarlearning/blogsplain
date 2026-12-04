// layout: how a key, ID or record is built. A track of bands (one per field, high bits on the left),
// per-bit cells above it when every field is sized in bits and the whole is ≤ 128 bits, and one row per
// field with its position in the whole and its description. Frame k reveals fields 0..k.
(() => {
  const S = '.fig[data-type="layout"]';

  document.head.insertAdjacentHTML("beforeend", `<style>
  ${S} .lay [data-f] { transition: opacity 500ms ease-in-out, transform 500ms ease-in-out; }
  ${S} .lay.still [data-f] { transition: none; }
  ${S} .lay-ruler { display: flex; justify-content: space-between; font: 500 12px/1 var(--sans); color: var(--stone); margin-bottom: 6px; font-variant-numeric: tabular-nums; }
  ${S} .lay-cells { display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: var(--gap); margin-bottom: 8px; }
  ${S} .lay-cells i { height: 18px; border-radius: 2px; background: var(--acc); }
  ${S} .lay-track { display: flex; gap: 2px; border-radius: 8px; overflow: hidden; }
  ${S} .lay-band { flex: var(--w) 1 0; min-width: 52px; display: flex; flex-direction: column; justify-content: space-between; gap: 6px; padding: 12px; min-height: 76px; background: var(--acc); color: var(--ink); }
  ${S} .lay-band.dark { color: #fff; }
  ${S} .lay-band b { font: 700 16px/1.2 var(--sans); letter-spacing: -.011em; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  ${S} .lay-band span { font: 500 13px/1 var(--sans); opacity: .8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  ${S} .lay-cells i.off, ${S} .lay-band.off { opacity: .12; }
  ${S} .lay-fields { list-style: none; margin: 16px 0 0; padding: 0; }
  ${S} .lay-field { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 3fr); gap: 4px 24px; align-items: start; padding: 14px 0; border-top: 1px solid var(--line); }
  ${S} .lay-field.off { opacity: 0; transform: translateY(8px); }
  ${S} .lay-pos { position: relative; height: 10px; margin-top: 6px; border-radius: 9999px; background: var(--canvas); overflow: hidden; }
  ${S} .lay-pos i { position: absolute; top: 0; bottom: 0; border-radius: 9999px; background: var(--acc); }
  ${S} .lay-field h4 { font: 600 16px/1.3 var(--sans); color: var(--ink); margin: 0; }
  ${S} .lay-field .range { font-size: 13px; color: var(--stone); margin-top: 2px; font-variant-numeric: tabular-nums; }
  ${S} .lay-field p { margin: 4px 0 0; font-size: 15px; line-height: 1.5; color: var(--graphite); }
  @media (max-width: 900px) {
    ${S} .lay-band { min-width: 0; padding: 10px 6px; min-height: 60px; }
    ${S} .lay-band b { font-size: 13px; }
    ${S} .lay-cells i { height: 12px; }
    ${S} .lay-field { grid-template-columns: minmax(0, 1fr); }
  }
  </style>`);

  FIGURES.layout = (fig, ctx) => {
    const { esc } = ctx, n = fig.fields.length;
    const sized = fig.fields.every((f) => f.size), total = sized ? fig.fields.reduce((t, f) => t + f.size, 0) : n;
    const bits = sized && fig.fields.every((f) => f.unit === "bits") && total <= 128;
    // offsets from the high end; unsized fields are one equal slot each
    let hi = total;
    const fields = fig.fields.map((f, i) => {
      const w = sized ? f.size : 1, top = hi - 1;
      hi -= w;
      const [acc, dark] = ctx.accent(i);
      return { f, i, w, top, low: hi, left: (100 * (total - top - 1)) / total, width: (100 * w) / total, acc, dark };
    });
    const sizeText = (f) => (f.size ? `${f.size}${f.unit ? ` ${esc(f.unit)}` : ""}` : "");
    const rangeText = (s) => (bits ? `${s.w} bits, positions ${s.top} to ${s.low}` : sizeText(s.f));

    const html = `<div class="lay" role="group" aria-label="${esc(`Layout: ${fig.fields.map((f) => `${f.label}${f.size ? ` (${f.size}${f.unit ? ` ${f.unit}` : ""})` : ""}`).join(", ")}`)}">`
      + (bits ? `<div class="lay-ruler" aria-hidden="true"><span>Bit ${total - 1}</span><span>${total} bits</span><span>Bit 0</span></div>`
        + `<div class="lay-cells" style="--n:${total};--gap:${total > 64 ? 1 : 2}px" aria-hidden="true">${fields.flatMap((s) =>
          Array.from({ length: s.w }, () => `<i data-f="${s.i}" style="--acc:${s.acc}"></i>`)).join("")}</div>` : "")
      + `<div class="lay-track" aria-hidden="true">${fields.map((s) =>
        `<div class="lay-band${s.dark ? " dark" : ""}" data-f="${s.i}" style="--w:${s.w};--acc:${s.acc}" title="${esc(s.f.label)}"><b>${esc(s.f.label)}</b>${s.f.size ? `<span>${sizeText(s.f)}</span>` : ""}</div>`).join("")}</div>`
      + `<ol class="lay-fields">${fields.map((s) => `<li class="lay-field" data-f="${s.i}" data-label="${esc(s.f.label)}" style="--acc:${s.acc}">
          <div class="lay-pos" aria-hidden="true"><i style="left:${s.left}%;width:${s.width}%"></i></div>
          <div><h4>${esc(s.f.label)}</h4>${rangeText(s) ? `<div class="range">${rangeText(s)}</div>` : ""}<p>${esc(s.f.description)}</p></div>
        </li>`).join("")}</ol></div>`;

    return {
      html,
      frames: n,
      show(root, frame, animate) {
        const lay = root.querySelector(".lay");
        lay.classList.toggle("still", !animate);
        lay.querySelectorAll("[data-f]").forEach((el) => el.classList.toggle("off", +el.dataset.f > frame));
      },
    };
  };
})();
