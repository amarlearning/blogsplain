// timeline: events across weeks or years, in the post's order and words. Wide: an axis with a dot per
// event, `when` above and `label` below, one equal column each (text wraps inside its column, so labels
// cannot overlap). The axis sits in the middle grid row under every column. Below 900px: a vertical list.
(() => {
  const S = '.fig[data-type="timeline"]';

  document.head.insertAdjacentHTML("beforeend", `<style>
  ${S} .tl { list-style: none; margin: 0; padding: 8px 0 4px; display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); grid-template-rows: auto 22px auto; column-gap: 10px; position: relative; }
  ${S} .tl::before { content: ""; grid-row: 2; grid-column: 1 / -1; align-self: center; height: 2px; background: var(--ink-20); border-radius: 9999px; }
  ${S} .tl-ev { grid-row: 1 / 4; display: grid; grid-template-rows: subgrid; text-align: center; overflow-wrap: anywhere; }
  ${S} .tl-when { align-self: end; padding-bottom: 6px; font: 600 14px/1.3 var(--sans); color: var(--ink); font-variant-numeric: tabular-nums; }
  ${S} .tl-dot { place-self: center; width: 12px; height: 12px; border-radius: 50%; background: var(--blue); box-shadow: 0 0 0 3px var(--white); }
  ${S} .tl-label { padding-top: 6px; font-size: 14px; line-height: 1.4; color: var(--graphite); }
  @media (max-width: 900px) {
    ${S} .tl { display: block; padding: 4px 0; }
    ${S} .tl::before { content: none; }
    ${S} .tl-ev { display: grid; grid-template-columns: 12px minmax(0, 1fr); grid-template-rows: auto auto; column-gap: 12px; text-align: left; position: relative; padding-bottom: 14px; }
    ${S} .tl-ev:not(:last-child)::before { content: ""; position: absolute; left: 5px; top: 12px; bottom: -2px; width: 2px; background: var(--ink-20); }
    ${S} .tl-dot { grid-row: 1; grid-column: 1; place-self: start; margin-top: 4px; position: relative; }
    ${S} .tl-when { grid-row: 1; grid-column: 2; padding: 0; }
    ${S} .tl-label { grid-row: 2; grid-column: 2; padding: 2px 0 0; }
  }
  </style>`);

  FIGURES.timeline = (fig, ctx) => {
    const { esc } = ctx;
    const html = `<ol class="tl" style="--n:${fig.events.length}">${fig.events.map((e, i) =>
      `<li class="tl-ev" style="grid-column:${i + 1}" title="${esc(`Source: ${e.source.section}, “${e.source.evidence}”`)}"><span class="tl-when">${esc(e.when)}</span><span class="tl-dot" aria-hidden="true"></span><span class="tl-label">${esc(e.label)}</span></li>`).join("")}</ol>`;
    return { html, frames: 1, show() {} };
  };
})();
