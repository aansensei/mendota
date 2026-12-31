import { addCrystalMark, buildLegend, wireTableToggle } from "./chart-kit.js";
import { DATE_FMT, buildLegendCrystal, createSvgEl, daysAfterDec1, formatOffsetLabel, parseIsoUtc } from "./dom.js";

function addFishStrip(shell) {
  const old = shell.querySelector(".fish-strip");
  if (old) old.remove();
  const strip = document.createElement("div");
  strip.className = "fish-strip";
  strip.setAttribute("aria-hidden", "true");
  const svg = createSvgEl("svg", { viewBox: "0 0 880 34", style: "height:28px;margin-bottom:4px;overflow:visible" });
  for (const [fx, fy, dir, cls] of [[96, 16, 1, "swim-fish"], [360, 14, 1, "swim-fish"], [720, 18, -1, "swim-fish-slow"]]) {
    const g = createSvgEl("g", { class: cls });
    const shape = createSvgEl("g", { transform: `translate(${fx} ${fy}) scale(${dir} 1)` });
    shape.appendChild(createSvgEl("path", { d: "M-12 0 Q-2 -8 11 0 Q-2 8 -12 0 M-11 0 L-19 -6 L-17 0 L-19 6 Z", fill: "#8BC6D5", opacity: 0.78 }));
    shape.appendChild(createSvgEl("circle", { cx: 6, cy: -1.5, r: 1.2, fill: "#082A36" }));
    g.appendChild(shape);
    svg.appendChild(g);
  }
  strip.appendChild(svg);
  shell.prepend(strip);
}

function drawFrameAndAxes(svg, width, height, padL, padR, padT, padB, xFor, yFor, narrow) {
  svg.appendChild(createSvgEl("rect", { x: padL - 2, y: padT - 6, width: width - padL - padR + 4, height: height - padT - padB + 12, rx: 6, fill: "#0B3947", stroke: "#CFEFF4", "stroke-width": 2.6 }));
  for (let i = 0; i < (narrow ? 6 : 11); i += 1) {
    const ix = padL + 16 + i * ((width - padL - padR - 32) / (narrow ? 5 : 10));
    svg.appendChild(createSvgEl("path", { d: `M${ix - 3} ${padT - 6} L${ix} ${padT + 2 + (i % 3) * 3} L${ix + 3} ${padT - 6} Z`, fill: "#CFEFF4", opacity: 0.55 }));
  }
  for (const [off, label] of [[0, "Dec 1"], [31, "Jan 1"], [62, "Feb 1"], [90, "Mar 1"]]) {
    const py = yFor(off);
    svg.appendChild(createSvgEl("line", { x1: padL, y1: py, x2: width - padR, y2: py, stroke: "#8BC6D5", opacity: 0.22 }));
    const t = createSvgEl("text", { x: padL - 8, y: py + 5, "text-anchor": "end", fill: "#CFEFF4", "font-size": narrow ? 14 : 17, "font-weight": 800 });
    t.textContent = label;
    svg.appendChild(t);
  }
  const yrTicks = narrow ? [1860, 1940, 2020] : [1860, 1900, 1940, 1980, 2020];
  for (const yr of yrTicks) {
    const t = createSvgEl("text", { x: xFor(yr), y: height - 10, "text-anchor": "middle", fill: "#CFEFF4", "font-size": narrow ? 14 : 17, "font-weight": 800 });
    t.textContent = String(yr);
    svg.appendChild(t);
  }
}

function plotHistorySeries(svg, valid, xFor, yFor, tooltip, narrow) {
  valid.forEach((pt, idx) => {
    addCrystalMark(svg, xFor(pt.year), yFor(pt.offset), narrow ? 4.3 : 4.9, `${pt.winter}: froze ${formatOffsetLabel(pt.offset, pt.year)}${pt.days ? `, ${pt.days} days` : ""}`, tooltip, idx, false);
  });
  const lineParts = [];
  for (let i = 29; i < valid.length; i += 1) {
    const win = valid.slice(i - 29, i + 1).map((item) => item.offset).sort((a, b) => a - b);
    lineParts.push(`${i === 29 ? "M" : "L"}${xFor(valid[i].year).toFixed(1)} ${yFor((win[14] + win[15]) * 0.5).toFixed(1)}`);
  }
  const medPath = lineParts.join("");
  svg.appendChild(createSvgEl("path", { d: medPath, fill: "none", stroke: "#FCE29C", "stroke-width": 3.2, "stroke-linecap": "round", "stroke-linejoin": "round" }));
  svg.appendChild(createSvgEl("path", { d: medPath, fill: "none", stroke: "#F7FBFC", "stroke-width": 3.8, "stroke-linecap": "round", "stroke-dasharray": "28 900", class: "median-glint-path" }));
}

export function renderHistoryChart(data) {
  const host = document.getElementById("history-chart");
  host.innerHTML = "";
  addFishStrip(document.getElementById("history-shell"));
  const valid = data.past.filter((row) => Boolean(row.freeze)).map((row) => ({ ...row, year: Number(row.winter.slice(0, 4)), offset: daysAfterDec1(row.freeze, Number(row.winter.slice(0, 4))) })).sort((a, b) => a.year - b.year);
  if (!valid.length) return;
  const narrow = window.innerWidth <= 620;
  const [width, height, padL, padR, padT, padB] = narrow ? [300, 256, 56, 14, 22, 42] : [720, 300, 74, 14, 22, 42];
  const minYr = valid[0].year;
  const maxYr = valid[valid.length - 1].year;
  const xFor = (yr) => padL + ((yr - minYr) / Math.max(1, maxYr - minYr)) * (width - padL - padR);
  const yFor = (off) => padT + ((99 - off) / 115) * (height - padT - padB);
  const svg = createSvgEl("svg", { viewBox: `0 0 ${width} ${height}`, role: "group", "aria-label": "Freeze dates per winter since 1855 with 30-winter rolling median" });
  drawFrameAndAxes(svg, width, height, padL, padR, padT, padB, xFor, yFor, narrow);
  plotHistorySeries(svg, valid, xFor, yFor, document.getElementById("history-tooltip"), narrow);
  document.getElementById("history-summary").textContent = `${valid.length} winters with recorded freeze dates, plotted with a 30-winter rolling median line.`;
  host.appendChild(svg);
  const lineSw = createSvgEl("svg", { viewBox: "0 0 22 14", "aria-hidden": "true" });
  lineSw.appendChild(createSvgEl("line", { x1: 1, y1: 7, x2: 21, y2: 7, stroke: "#FCE29C", "stroke-width": 3.2, "stroke-linecap": "round" }));
  buildLegend(document.getElementById("history-legend"), [[buildLegendCrystal("#EBF9FC"), "Main freeze date", false], [lineSw, "30-winter median", false]]);
  wireTableToggle("history-table-btn", "history-table-wrap", ["Winter", "Main freeze", "Thaw", "Days"], valid.slice().reverse().map((r) => [r.winter, r.freeze ? DATE_FMT.format(parseIsoUtc(r.freeze)) : "-", r.thaw ? DATE_FMT.format(parseIsoUtc(r.thaw)) : "-", r.days ? String(r.days) : "-"]));
}
