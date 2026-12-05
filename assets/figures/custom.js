// custom: the escape hatch. The validator has allowlisted the SVG (no scripts, handlers or links);
// here it is parsed as XML, its ids are prefixed so they can't collide with other figures, and it gets
// role="img" plus an aria-label (the step takeaway) when it has none. CSS scales it to the figure width.
(() => {
  FIGURES.custom = (fig, ctx) => {
    const doc = new DOMParser().parseFromString(fig.svg, "image/svg+xml"), svg = doc.documentElement;
    if (doc.querySelector("parsererror") || svg.localName !== "svg") throw new Error("custom svg could not be parsed");
    // the HTML parser reads comments, PIs and CDATA differently from XML, so markup could hide in them
    const it = doc.createNodeIterator(svg, NodeFilter.SHOW_COMMENT | NodeFilter.SHOW_PROCESSING_INSTRUCTION | NodeFilter.SHOW_CDATA_SECTION);
    const drop = []; for (let n; (n = it.nextNode());) drop.push(n);
    drop.forEach((n) => n.remove());
    const pre = ctx.index < 0 ? "sb-" : `s${ctx.index}-`;
    svg.querySelectorAll("[id]").forEach((el) => { el.id = pre + el.id; });
    // without a viewBox the drawing would not scale with the card
    const w = parseFloat(svg.getAttribute("width")), h = parseFloat(svg.getAttribute("height"));
    if (!svg.hasAttribute("viewBox") && w > 0 && h > 0) svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
    svg.removeAttribute("width"); svg.removeAttribute("height");
    // natural size, never blown up past it: cap at the drawing's own width, scale down to the card
    const vb = (svg.getAttribute("viewBox") || "").trim().split(/[\s,]+/).map(Number);
    const nat = vb.length === 4 && vb[2] > 0 ? vb[2] : w;
    svg.setAttribute("style", `display:block;width:100%;height:auto;margin:0 auto${nat > 0 ? `;max-width:${nat}px` : ""}`);
    svg.setAttribute("role", "img");
    if (!svg.getAttribute("aria-label")) svg.setAttribute("aria-label", ctx.step ? ctx.step.takeaway : "Custom figure");
    return { html: new XMLSerializer().serializeToString(svg), frames: 1, show() {} };
  };
})();
