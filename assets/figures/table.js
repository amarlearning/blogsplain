// table: options and trade-offs as a Notion-style database. One row per option, its source under
// the first cell; below 900px every row becomes a card with the column names as labels.
(() => {
  const S = '.fig[data-type="table"]';

  document.head.insertAdjacentHTML("beforeend", `<style>
  ${S} .tbl-row { display: grid; grid-template-columns: var(--cols); }
  ${S} .tbl-row > * { padding: 14px 16px; border-top: 1px solid var(--line); font-size: 15px; line-height: 1.5; color: var(--graphite); overflow-wrap: anywhere; }
  ${S} .tbl-row > * + * { border-left: 1px solid var(--line); }
  ${S} .tbl-row > :first-child { font-weight: 600; color: var(--ink); }
  ${S} .tbl-head > * { border-top: 0; padding-top: 8px; padding-bottom: 8px; font: 500 13px/1.4 var(--sans); color: var(--stone); background: #fbfbfa; }
  ${S} .tbl-head > :first-child { font-weight: 500; color: var(--stone); }
  ${S} .tbl-row .src { margin-top: 6px; font-weight: 400; }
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
    const cols = `minmax(0, 1fr) repeat(${n - 1}, minmax(0, 1.3fr))`;
    const html = `<div class="tbl" role="table" style="--cols:${cols}">`
      + `<div class="tbl-row tbl-head" role="row">${fig.columns.map((c) => `<div role="columnheader">${esc(c)}</div>`).join("")}</div>`
      + fig.rows.map((r) => `<div class="tbl-row" role="row">${r.cells.map((c, j) =>
        `<div role="cell"><span class="k" aria-hidden="true">${esc(fig.columns[j])}</span>${esc(c)}${j === 0 ? ctx.srcHtml(r.source) : ""}</div>`).join("")}</div>`).join("")
      + `</div>`;
    return { html, frames: 1, show() {} };
  };
})();
