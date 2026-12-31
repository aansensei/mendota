import { createSvgEl, showTooltip, sixArmCrystalPath } from "./dom.js";

export function buildLegend(target, items) {
  target.innerHTML = "";
  for (const [icon, label, hidden] of items) {
    if (hidden) continue;
    const span = document.createElement("span");
    span.className = "legend-item";
    span.append(icon, label);
    target.appendChild(span);
  }
}

export function wireTableToggle(btnId, wrapId, headers, rows) {
  const btn = document.getElementById(btnId);
  const wrap = document.getElementById(wrapId);
  const table = document.createElement("table");
  table.className = "data-table";
  const thead = document.createElement("thead");
  const htr = document.createElement("tr");
  for (const text of headers) {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = text;
    htr.appendChild(th);
  }
  thead.appendChild(htr);
  const tbody = document.createElement("tbody");
  for (const vals of rows) {
    const tr = document.createElement("tr");
    for (const val of vals) {
      const td = document.createElement("td");
      td.textContent = val;
      tr.appendChild(td);
    }
    tbody.appendChild(tr);
  }
  table.append(thead, tbody);
  wrap.innerHTML = "";
  wrap.appendChild(table);
  btn.onclick = () => {
    const open = wrap.hidden;
    wrap.hidden = !open;
    btn.setAttribute("aria-expanded", String(open));
    btn.textContent = open ? "Hide the numbers" : "Show the numbers";
  };
}

export function addCrystalMark(parent, cx, cy, r, label, tooltip, delayIdx, animated = true) {
  const g = createSvgEl("g", {
    role: "button",
    tabindex: 0,
    "aria-label": label,
    class: "crystal-hit",
    style: "cursor:pointer",
  });
  g.appendChild(createSvgEl("circle", { cx, cy, r: 12, fill: "transparent" }));
  const mark = createSvgEl("g", { class: animated ? "crystal-mark crystal-drop" : "crystal-mark" });
  if (animated) mark.style.animationDelay = `${Math.min(delayIdx * 0.008, 0.85).toFixed(3)}s`;
  const inner = createSvgEl("path", {
    d: sixArmCrystalPath(cx, cy, r),
    stroke: "#EBF9FC",
    "stroke-width": r <= 4.4 ? 1.25 : 1.65,
    "stroke-linecap": "round",
    class: delayIdx % 11 === 0 ? "crystal-glint" : "",
  });
  if (delayIdx % 11 === 0) inner.style.animationDelay = `${((delayIdx * 0.13) % 4).toFixed(2)}s`;
  mark.appendChild(inner);
  g.appendChild(mark);
  const fire = () => showTooltip(tooltip, label);
  g.addEventListener("mouseenter", fire);
  g.addEventListener("focus", fire);
  g.addEventListener("click", fire);
  g.addEventListener("keydown", (ev) => {
    if (ev.key === "Enter" || ev.key === " ") {
      ev.preventDefault();
      fire();
    }
  });
  parent.appendChild(g);
}
