export const SVG_NS = "http://www.w3.org/2000/svg";

export const DATE_FMT = new Intl.DateTimeFormat("en-US", {
  month: "short",
  day: "numeric",
  timeZone: "UTC",
});

export const DATE_LONG_FMT = new Intl.DateTimeFormat("en-US", {
  month: "long",
  day: "numeric",
  timeZone: "UTC",
});

export const WEEKDAY_FMT = new Intl.DateTimeFormat("en-US", {
  weekday: "short",
  timeZone: "UTC",
});

export const DATE_YEAR_FMT = new Intl.DateTimeFormat("en-US", {
  month: "short",
  day: "numeric",
  year: "numeric",
  timeZone: "UTC",
});

export function createSvgEl(tag, attrs = {}) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [key, val] of Object.entries(attrs)) {
    el.setAttribute(key, String(val));
  }
  return el;
}

export function parseIsoUtc(isoDate) {
  return new Date(`${isoDate.slice(0, 10)}T12:00:00Z`);
}

export function daysAfterDec1(isoDate, startYear) {
  const dec1Ms = Date.UTC(startYear, 11, 1, 12, 0, 0);
  const targetMs = parseIsoUtc(isoDate).getTime();
  return Math.round((targetMs - dec1Ms) / 86400000);
}

export function formatOffsetLabel(offsetDays, startYear) {
  const dayDate = new Date(Date.UTC(startYear, 11, 1 + offsetDays, 12, 0, 0));
  return DATE_FMT.format(dayDate);
}

export function celsiusToFahrenheit(tempC) {
  return Math.round(tempC * 9 / 5 + 32);
}

export function sixArmCrystalPath(cx, cy, radius) {
  const parts = [];
  for (let i = 0; i < 6; i += 1) {
    const ang = (i * Math.PI) / 3 - Math.PI / 2;
    const x1 = cx + Math.cos(ang) * radius;
    const y1 = cy + Math.sin(ang) * radius;
    parts.push(`M${cx.toFixed(1)} ${cy.toFixed(1)}L${x1.toFixed(1)} ${y1.toFixed(1)}`);
  }
  return parts.join("");
}

export function buildLegendCrystal(color = "#CFEFF4") {
  const svg = createSvgEl("svg", { viewBox: "0 0 20 20", "aria-hidden": "true" });
  svg.appendChild(createSvgEl("path", {
    d: sixArmCrystalPath(10, 10, 7.2),
    stroke: color,
    "stroke-width": 2.1,
    "stroke-linecap": "round",
    fill: "none",
  }));
  svg.appendChild(createSvgEl("circle", { cx: 10, cy: 10, r: 2.0, fill: "#F7FBFC" }));
  return svg;
}

export function buildLegendFlag() {
  const svg = createSvgEl("svg", { viewBox: "0 0 20 20", "aria-hidden": "true" });
  svg.appendChild(createSvgEl("line", { x1: 5, y1: 3, x2: 5, y2: 18, stroke: "#F7FBFC", "stroke-width": 2, "stroke-linecap": "round" }));
  svg.appendChild(createSvgEl("path", { d: "M5 3 L17 7 L5 11 Z", fill: "#E4683F" }));
  return svg;
}

export function buildLegendLantern() {
  const svg = createSvgEl("svg", { viewBox: "0 0 20 20", "aria-hidden": "true" });
  svg.appendChild(createSvgEl("rect", { x: 6, y: 6, width: 8, height: 10, rx: 1.5, fill: "#FCE29C", stroke: "#33241C", "stroke-width": 1.4 }));
  svg.appendChild(createSvgEl("path", { d: "M4 6 H16 M5 16 H15 M7 6 Q10 2 13 6", stroke: "#33241C", "stroke-width": 1.6, fill: "none", "stroke-linecap": "round" }));
  return svg;
}

export function showTooltip(el, text) {
  el.hidden = false;
  el.textContent = text;
}
