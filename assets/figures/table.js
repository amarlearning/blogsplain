// table: options and trade-offs as a Notion-style database. One row per option; its source (or the figure's)
// is a numbered superscript link after the first cell. Below 900px every row becomes a card with the column names as labels.
(() => {
  const S = '.fig[data-type="table"]';

  document.head.insertAdjacentHTML("beforeend", `<style>
  ${S} .tbl-row { display: grid; grid-template-columns: var(--cols); }
  ${S} .tbl-row > * { padding: 14px 16px; border-top: 1px solid var(--line); font-size: 15px; line-height: 1.5; color: var(--graphite); overflow-wrap: anywhere; }
  ${S} .tbl-row > * + * { border-left: 1px solid var(--line); }
  ${S} .tbl-row > :first-child { font-weight: 600; color: var(--ink); }
  ${S} .tbl-head > * { border-top: 0; padding-top: 8px; padding-bottom: 8px; font: 500 13px/1.4 var(--sans); color: var(--stone); background: #fbfbfa; }
  ${S} .tbl-head > :first-child { font-weight: 500; color: var(--stone); }
  ${S} .ref { font: 500 11px/1 var(--sans); margin-left: 2px; }
  ${S} .ref a { color: var(--ink-60); text-decoration: none; }
  ${S} .ref a:hover { color: var(--blue); }
  ${S} .tbl-row .k { display: none; }
  @media (max-width: 900px) {
    ${S} .tbl-head { display: none; }
    ${S} .tbl-row { grid-template-columns: minmax(0, 1fr); padding: 10px 0; border-top: 1px solid var(--line); }
    ${S} .tbl-row:nth-child(2) { border-top: 0; }
    ${S} .tbl-row > * { border: 0 !important; padding: 4px 6px; }
    ${S} .tbl-row .k { display: block; font: 500 12px/1.4 var(--sans); color: var(--stone); margin-bottom: 2px; }
  }
  </style>`);

  FIGURES.table = (fig, ctx) => {
    const { esc } = ctx, n = fig.columns.length;
    // one number per distinct source, so rows sharing a source share its number
    const keys = [];
    const ref = (src) => {
      if (!src || !src.section) return "";
      const k = JSON.stringify(src), i = keys.includes(k) ? keys.indexOf(k) : keys.push(k) - 1;
      const title = `Source: ${src.section}, ${src.paraphrase ? `Paraphrase: ${src.evidence}` : `\u201c${src.evidence}\u201d`}`;
      const href = `${src.url || ctx.post.post.url}${src.anchor || ""}`;
      return `<sup class="ref"><a href="${esc(href)}" target="_blank" rel="noopener" title="${esc(title)}" aria-label="${esc(title)}">${i + 1}</a></sup>`;
    };
    const cols = `minmax(0, 1fr) repeat(${n - 1}, minmax(0, 1.3fr))`;
    const html = `<div class="tbl" role="table" style="--cols:${cols}">`
      + `<div class="tbl-row tbl-head" role="row">${fig.columns.map((c) => `<div role="columnheader">${esc(c)}</div>`).join("")}</div>`
      + fig.rows.map((r) => `<div class="tbl-row" role="row">${r.cells.map((c, j) =>
        `<div role="cell"><span class="k" aria-hidden="true">${esc(fig.columns[j])}</span>${esc(c)}${j === 0 ? ref(r.source || fig.source) : ""}</div>`).join("")}</div>`).join("")
      + `</div>`;
    return { html, frames: 1, show() {} };
  };
})();
