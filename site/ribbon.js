import { addCrystalMark, buildLegend, wireTableToggle } from "./chart-kit.js";
import {
  DATE_FMT,
  buildLegendCrystal,
  buildLegendFlag,
  buildLegendLantern,
  createSvgEl,
  daysAfterDec1,
  formatOffsetLabel,
  parseIsoUtc,
} from "./dom.js";

const RIBBON_START = -16;
const RIBBON_END = 71;

function drawHorizontalPlank(svg, width, padX, axisY) {
  svg.appendChild(createSvgEl("rect", { x: padX - 10, y: axisY, width: width - padX * 2 + 20, height: 14, rx: 3, fill: "#4F3D31", stroke: "#33241C", "stroke-width": 1.6 }));
  svg.appendChild(createSvgEl("path", { d: `M${padX - 10} ${axisY + 2} Q${width * 0.5} ${axisY - 6} ${width - padX + 10} ${axisY + 2} Z`, fill: "#F7FBFC" }));
  for (let i = 0; i < 13; i += 1) {
    const ix = padX + i * ((width - padX * 2) / 12);
    svg.appendChild(createSvgEl("path", { d: `M${ix - 3} ${axisY + 13} L${ix} ${axisY + 20 + (i % 3) * 4} L${ix + 3} ${axisY + 13} Z`, fill: "#CFEFF4", opacity: 0.85 }));
  }
}

function drawWideMarks(svg, data, resolved, valid, tooltip, width, padX, axisY) {
  const xFor = (off) => padX + (Math.max(RIBBON_START, Math.min(RIBBON_END, off)) - RIBBON_START) / (RIBBON_END - RIBBON_START) * (width - padX * 2);
  drawHorizontalPlank(svg, width, padX, axisY);
  const showGuess = !resolved.isStale && resolved.viewState !== "frozen";
  if (showGuess) {
    const xLow = xFor(daysAfterDec1(data.guess.low, resolved.startYear));
    const xHigh = xFor(daysAfterDec1(data.guess.high, resolved.startYear));
    const xg = xFor(resolved.guessOffset);
    svg.appendChild(createSvgEl("rect", { x: xLow, y: axisY - 8, width: Math.max(8, xHigh - xLow), height: 14, rx: 6, fill: "#CFEFF4", opacity: 0.52 }));
    svg.appendChild(createSvgEl("path", { d: `M${xg - 18} ${axisY + 1} Q${xg} ${axisY - 16} ${xg + 18} ${axisY + 1} Z`, fill: "#F7FBFC" }));
    svg.appendChild(createSvgEl("line", { x1: xg, y1: axisY - 148, x2: xg, y2: axisY - 2, stroke: "#F7FBFC", "stroke-width": 2.6 }));
    svg.appendChild(createSvgEl("path", { d: `M${xg} ${axisY - 148} L${xg + 22} ${axisY - 140} L${xg} ${axisY - 132} Z`, fill: "#E4683F", class: "flag-cloth" }));
    const gt = createSvgEl("text", { x: Math.min(xg + 26, width - 58), y: axisY - 134, fill: "#FCE29C", "font-size": 17, "font-weight": 800 });
    gt.textContent = formatOffsetLabel(resolved.guessOffset, resolved.startYear);
    svg.appendChild(gt);
  }
  const bins = new Map();
  valid.forEach((row, idx) => {
    const yr = Number(row.winter.slice(0, 4));
    const off = daysAfterDec1(row.freeze, yr);
    const seen = bins.get(off) || 0;
    bins.set(off, seen + 1);
    addCrystalMark(svg, xFor(off), axisY - 12 - seen * 11, 4.9, `${row.winter}: froze ${formatOffsetLabel(off, yr)} (main freeze)`, tooltip, idx, true);
  });
  for (const [off, lbl] of [[-16, "Nov 15"], [0, "Dec 1"], [31, "Jan 1"], [62, "Feb 1"], [71, "Feb 10"]]) {
    const tx = xFor(off);
    const cx = Math.max(37, Math.min(width - 37, tx));
    const yo = off === 71 ? 26 : 0;
    svg.appendChild(createSvgEl("line", { x1: tx, y1: axisY + 14, x2: cx, y2: axisY + 26 + yo, stroke: "#33241C", "stroke-width": 1.6 }));
    svg.appendChild(createSvgEl("rect", { x: cx - 35, y: axisY + 24 + yo, width: 70, height: 24, rx: 4, fill: "#F7FBFC", stroke: "#33241C", "stroke-width": 1.4 }));
    const t = createSvgEl("text", { x: cx, y: axisY + 41 + yo, "text-anchor": "middle", fill: "#14303F", "font-size": 16, "font-weight": 800 });
    t.textContent = lbl;
    svg.appendChild(t);
  }
  const lx = xFor(resolved.todayOffset);
  svg.appendChild(createSvgEl("circle", { cx: lx, cy: axisY - 14, r: 16, fill: "#FCE29C", opacity: 0.24, class: "lantern-flame" }));
  svg.appendChild(createSvgEl("rect", { x: lx - 6.5, y: axisY - 22, width: 13, height: 16, rx: 2, fill: "#FCE29C", stroke: "#33241C", "stroke-width": 1.6, class: "lantern-flame" }));
  svg.appendChild(createSvgEl("path", { d: `M${lx - 9} ${axisY - 22} H${lx + 9} M${lx - 7.5} ${axisY - 6} H${lx + 7.5}`, stroke: "#33241C", "stroke-width": 2.1 }));
}

function drawPhoneVertical(svg, data, resolved, valid, tooltip) {
  const yFor = (off) => 28 + (Math.max(RIBBON_START, Math.min(RIBBON_END, off)) - RIBBON_START) / (RIBBON_END - RIBBON_START) * 736;
  // Vertical snow-covered timber post keeps every crystal >=6px and shows all 5 date signs.
  svg.appendChild(createSvgEl("rect", { x: 76, y: 16, width: 12, height: 760, rx: 3, fill: "#4F3D31", stroke: "#33241C", "stroke-width": 1.6 }));
  svg.appendChild(createSvgEl("rect", { x: 84, y: 16, width: 5, height: 760, rx: 2, fill: "#F7FBFC", opacity: 0.9 }));
  const showGuess = !resolved.isStale && resolved.viewState !== "frozen";
  if (showGuess) {
    const yLo = yFor(daysAfterDec1(data.guess.low, resolved.startYear));
    const yHi = yFor(daysAfterDec1(data.guess.high, resolved.startYear));
    const yg = yFor(resolved.guessOffset);
    svg.appendChild(createSvgEl("rect", { x: 72, y: yLo, width: 20, height: Math.max(8, yHi - yLo), rx: 6, fill: "#CFEFF4", opacity: 0.5 }));
    svg.appendChild(createSvgEl("line", { x1: 88, y1: yg, x2: 196, y2: yg, stroke: "#F7FBFC", "stroke-width": 2.2 }));
    svg.appendChild(createSvgEl("path", { d: `M196 ${yg - 12} L218 ${yg - 4} L196 ${yg + 4} Z`, fill: "#E4683F", class: "flag-cloth" }));
    const gt = createSvgEl("text", { x: 224, y: yg + 1, fill: "#FCE29C", "font-size": 14, "font-weight": 800 });
    gt.textContent = formatOffsetLabel(resolved.guessOffset, resolved.startYear);
    svg.appendChild(gt);
  }
  const bins = new Map();
  valid.forEach((row, idx) => {
    const yr = Number(row.winter.slice(0, 4));
    const off = daysAfterDec1(row.freeze, yr);
    const seen = bins.get(off) || 0;
    bins.set(off, seen + 1);
    addCrystalMark(svg, 102 + seen * 17, yFor(off), 3.6, `${row.winter}: froze ${formatOffsetLabel(off, yr)} (main freeze)`, tooltip, idx, true);
  });
  for (const [off, lbl] of [[-16, "Nov 15"], [0, "Dec 1"], [31, "Jan 1"], [62, "Feb 1"], [71, "Feb 10"]]) {
    const ty = yFor(off);
    svg.appendChild(createSvgEl("line", { x1: 64, y1: ty, x2: 76, y2: ty, stroke: "#33241C", "stroke-width": 1.6 }));
    svg.appendChild(createSvgEl("rect", { x: 4, y: ty - 12, width: 62, height: 24, rx: 4, fill: "#F7FBFC", stroke: "#33241C", "stroke-width": 1.3 }));
    const t = createSvgEl("text", { x: 35, y: ty + 4.5, "text-anchor": "middle", fill: "#14303F", "font-size": 13, "font-weight": 800 });
    t.textContent = lbl;
    svg.appendChild(t);
  }
  const ly = yFor(resolved.todayOffset);
  svg.appendChild(createSvgEl("circle", { cx: 82, cy: ly, r: 14, fill: "#FCE29C", opacity: 0.28, class: "lantern-flame" }));
  svg.appendChild(createSvgEl("rect", { x: 75.5, y: ly - 8, width: 13, height: 16, rx: 2, fill: "#FCE29C", stroke: "#33241C", "stroke-width": 1.5, class: "lantern-flame" }));
}

export function renderFreezeRibbon(data, resolved) {
  const host = document.getElementById("freeze-ribbon");
  const tooltip = document.getElementById("ribbon-tooltip");
  const summary = document.getElementById("ribbon-summary");
  host.innerHTML = "";
  const narrow = window.innerWidth <= 640;
  const svg = createSvgEl("svg", { viewBox: narrow ? "0 0 320 790" : "0 0 720 278", role: "group", "aria-label": "Timeline of Lake Mendota freeze dates" });
  const showGuess = !resolved.isStale && resolved.viewState !== "frozen";
  if (resolved.viewState === "frozen" && !resolved.isStale) summary.textContent = `Declared frozen on ${DATE_FMT.format(parseIsoUtc(data.state_since || data.guess.date))}, shown alongside every winter since 1855.`;
  else if (resolved.isStale) summary.textContent = "Every past freeze date from 15 November to 10 February.";
  const valid = data.past.filter((row) => Boolean(row.freeze));
  if (narrow) drawPhoneVertical(svg, data, resolved, valid, tooltip);
  else drawWideMarks(svg, data, resolved, valid, tooltip, 720, 38, 186);
  host.appendChild(svg);
  buildLegend(document.getElementById("ribbon-legend"), [[buildLegendCrystal("#EBF9FC"), "Past winter", false], [buildLegendLantern(), "Today", false], [buildLegendFlag(), "Guess and range", !showGuess]]);
  wireTableToggle("ribbon-table-btn", "ribbon-table-wrap", ["Winter", "Main freeze"], valid.slice().reverse().map((r) => [r.winter, DATE_FMT.format(parseIsoUtc(r.freeze))]));
}
