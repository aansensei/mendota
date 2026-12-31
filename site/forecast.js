import {
  DATE_FMT,
  WEEKDAY_FMT,
  celsiusToFahrenheit,
  createSvgEl,
  parseIsoUtc,
  showTooltip,
} from "./dom.js";

function weatherKind(code) {
  if (code === 0 || code === 1) return "clear";
  if (code === 2) return "partly";
  if (code === 3 || code === 45 || code === 48) return "cloud";
  if ((code >= 71 && code <= 77) || code === 85 || code === 86) return "snow";
  return "rain";
}

function weatherLabel(code) {
  const kind = weatherKind(code);
  if (kind === "clear") return "Clear";
  if (kind === "partly") return "Partly cloudy";
  if (code === 45 || code === 48) return "Fog";
  if (kind === "cloud") return "Cloudy";
  if (kind === "snow") return "Snow";
  return "Rain";
}

function buildSunGroup(cx, cy, r) {
  const g = createSvgEl("g", { class: "wx-sun-rays" });
  for (let i = 0; i < 8; i += 1) {
    const a = (i * Math.PI) / 4;
    g.appendChild(createSvgEl("line", {
      x1: (cx + Math.cos(a) * (r + 2)).toFixed(1),
      y1: (cy + Math.sin(a) * (r + 2)).toFixed(1),
      x2: (cx + Math.cos(a) * (r + 5.2)).toFixed(1),
      y2: (cy + Math.sin(a) * (r + 5.2)).toFixed(1),
      stroke: "#D47A1F",
      "stroke-width": 1.8,
      "stroke-linecap": "round",
    }));
  }
  return g;
}

function buildCloudPath(svg, yShift = 0, fill = "#7C9CAA") {
  svg.appendChild(createSvgEl("path", {
    d: `M6 ${18 + yShift} H22 A4.5 4.5 0 0 0 21 ${9 + yShift} A5.5 5.5 0 0 0 11 ${9 + yShift} A4 4 0 0 0 6 ${18 + yShift} Z`,
    fill,
    stroke: "#14303F",
    "stroke-width": 1.1,
    "stroke-linejoin": "round",
  }));
}

function buildWeatherIcon(code, isFreezing) {
  const svg = createSvgEl("svg", { viewBox: "0 0 28 28", "aria-hidden": "true" });
  const kind = weatherKind(code);
  if (kind === "clear") {
    svg.appendChild(buildSunGroup(14, 14, 5.2));
    svg.appendChild(createSvgEl("circle", { cx: 14, cy: 14, r: 5.2, fill: "#F4B942", stroke: "#B35F17", "stroke-width": 1.2 }));
  } else if (kind === "partly") {
    svg.appendChild(buildSunGroup(11, 10, 4.0));
    svg.appendChild(createSvgEl("circle", { cx: 11, cy: 10, r: 4.0, fill: "#F4B942" }));
    buildCloudPath(svg, 4, "#C6DCE4");
  } else if (kind === "cloud") {
    buildCloudPath(svg, 1, "#8BAAB6");
  } else if (kind === "snow") {
    buildCloudPath(svg, -3, "#9ABAC6");
    svg.appendChild(createSvgEl("circle", { cx: 10, cy: 19, r: 1.7, fill: "#2A8FA8", class: "wx-flake-a" }));
    svg.appendChild(createSvgEl("circle", { cx: 17, cy: 19, r: 1.7, fill: "#2A8FA8", class: "wx-flake-b" }));
  } else {
    buildCloudPath(svg, -3, "#6F94A2");
    svg.appendChild(createSvgEl("line", { x1: 10, y1: 18, x2: 8.5, y2: 24, stroke: "#2A8FA8", "stroke-width": 1.8, "stroke-linecap": "round" }));
    svg.appendChild(createSvgEl("line", { x1: 17, y1: 18, x2: 15.5, y2: 24, stroke: "#2A8FA8", "stroke-width": 1.8, "stroke-linecap": "round" }));
  }
  if (isFreezing && kind !== "snow") {
    svg.appendChild(createSvgEl("circle", { cx: 23, cy: 5, r: 1.4, fill: "#2A8FA8", class: "wx-flake-a" }));
  }
  return svg;
}

function buildRopeSvg() {
  const svg = createSvgEl("svg", { class: "rope-svg", viewBox: "0 0 900 176", preserveAspectRatio: "none", "aria-hidden": "true" });
  svg.appendChild(createSvgEl("rect", { x: 10, y: 12, width: 22, height: 158, rx: 4, fill: "#4F3D31", stroke: "#33241C", "stroke-width": 2.4 }));
  svg.appendChild(createSvgEl("rect", { x: 10, y: 12, width: 8, height: 158, rx: 2, fill: "#6D5443", opacity: 0.6 }));
  svg.appendChild(createSvgEl("rect", { x: 868, y: 12, width: 22, height: 158, rx: 4, fill: "#4F3D31", stroke: "#33241C", "stroke-width": 2.4 }));
  svg.appendChild(createSvgEl("rect", { x: 868, y: 12, width: 8, height: 158, rx: 2, fill: "#6D5443", opacity: 0.6 }));
  svg.appendChild(createSvgEl("path", { d: "M12 14 Q21 4 30 14 Z M870 14 Q879 4 888 14 Z", fill: "#F7FBFC" }));
  svg.appendChild(createSvgEl("path", { d: "M28 38 Q450 64 872 38", stroke: "#33241C", "stroke-width": 5, fill: "none" }));
  svg.appendChild(createSvgEl("path", { d: "M28 37 Q450 63 872 37", stroke: "#9C7B5C", "stroke-width": 2.6, fill: "none" }));
  return svg;
}

function buildTagButton(row, idx, tooltip) {
  const dt = parseIsoUtc(row.date);
  const hiF = celsiusToFahrenheit(row.high_c);
  const loF = celsiusToFahrenheit(row.low_c);
  const isFreezing = row.high_c <= 0;
  const sagPx = Math.round(Math.sin((idx / 13) * Math.PI) * 10);

  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = isFreezing ? "fc-tag is-freezing" : "fc-tag";
  btn.style.marginTop = `${sagPx}px`;
  btn.style.animationDelay = `${(-idx * 0.37).toFixed(2)}s`;

  const daySpan = document.createElement("span");
  daySpan.className = "fc-day";
  daySpan.textContent = WEEKDAY_FMT.format(dt);
  const dateSpan = document.createElement("span");
  dateSpan.className = "fc-date";
  dateSpan.textContent = DATE_FMT.format(dt);
  const hiSpan = document.createElement("span");
  hiSpan.className = "fc-hi";
  hiSpan.textContent = `${hiF}°`;
  const loSpan = document.createElement("span");
  loSpan.className = "fc-lo";
  loSpan.textContent = `${loF}°`;

  btn.append(daySpan, dateSpan, buildWeatherIcon(row.code, isFreezing), hiSpan, loSpan);
  if (isFreezing) {
    const sr = document.createElement("span");
    sr.className = "sr-only";
    sr.textContent = " Stays below freezing all day.";
    btn.appendChild(sr);
  }
  const msg = `${WEEKDAY_FMT.format(dt)} ${DATE_FMT.format(dt)}: ${weatherLabel(row.code)}, ${hiF} °F / ${loF} °F (${row.high_c.toFixed(1)} °C / ${row.low_c.toFixed(1)} °C)${isFreezing ? ". Stays below freezing all day." : ""}`;
  btn.addEventListener("mouseenter", () => showTooltip(tooltip, msg));
  btn.addEventListener("focus", () => showTooltip(tooltip, msg));
  btn.addEventListener("click", () => showTooltip(tooltip, msg));
  return btn;
}

export function renderForecast(data, resolved) {
  const section = document.getElementById("forecast-section");
  const rows = Array.isArray(data.forecast)
    ? data.forecast.filter((row) => row.date >= resolved.todayIso).slice(0, 14)
    : [];
  if (resolved.isStale || !rows.length) {
    section.hidden = true;
    return;
  }
  section.hidden = false;
  const stage = document.getElementById("rope-stage");
  const tooltip = document.getElementById("forecast-tooltip");
  stage.innerHTML = "";
  stage.appendChild(buildRopeSvg());

  const grid = document.createElement("div");
  grid.className = "tags-row";
  let belowFreezing = 0;
  rows.forEach((row, idx) => {
    if (row.high_c <= 0) belowFreezing += 1;
    grid.appendChild(buildTagButton(row, idx, tooltip));
  });
  stage.appendChild(grid);

  const summaryEl = document.getElementById("forecast-summary");
  summaryEl.textContent = `${belowFreezing} of the next ${rows.length} days stay below freezing all day.`;
}
