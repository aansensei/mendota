import { DATE_FMT, parseIsoUtc } from "./dom.js";
import { computeRecords } from "./state.js";

function buildIceBlock(label, value, meta, tplId) {
  const block = document.createElement("article");
  block.className = "ice-block";
  const art = document.createElement("div");
  art.className = "chunk-art";
  art.setAttribute("aria-hidden", "true");
  const tpl = document.getElementById(tplId);
  if (tpl) art.appendChild(tpl.content.cloneNode(true));
  const glare = document.createElement("span");
  glare.className = "ice-glare";
  glare.setAttribute("aria-hidden", "true");
  const slip = document.createElement("div");
  slip.className = "paper-slip";
  const pLabel = document.createElement("p");
  pLabel.className = "slip-label";
  pLabel.textContent = label;
  const pVal = document.createElement("p");
  pVal.className = "slip-value";
  pVal.textContent = value;
  const pMeta = document.createElement("p");
  pMeta.className = "slip-meta";
  pMeta.textContent = meta;
  slip.append(pLabel, pVal, pMeta);
  block.append(art, slip, glare);
  return block;
}

export function renderRecords(data) {
  const grid = document.getElementById("records-grid");
  grid.innerHTML = "";
  const rec = computeRecords(data.past || []);
  if (!rec || !rec.earliest) return;
  const items = [
    ["Earliest freeze", DATE_FMT.format(parseIsoUtc(rec.earliest.freeze)), `${rec.earliest.winter} (main freeze of that winter)`, "tpl-chunk-a"],
    ["Latest freeze", DATE_FMT.format(parseIsoUtc(rec.latest.freeze)), `${rec.latest.winter} (main freeze of that winter)`, "tpl-chunk-b"],
    rec.longest ? ["Longest ice season", `${rec.longest.days} days`, `${rec.longest.winter} (${DATE_FMT.format(parseIsoUtc(rec.longest.freeze))} to ${DATE_FMT.format(parseIsoUtc(rec.longest.thaw))})`, "tpl-chunk-a"] : null,
    rec.shortest ? ["Shortest ice season", `${rec.shortest.days} days`, `${rec.shortest.winter} (${DATE_FMT.format(parseIsoUtc(rec.shortest.freeze))} to ${DATE_FMT.format(parseIsoUtc(rec.shortest.thaw))})`, "tpl-chunk-b"] : null,
  ].filter(Boolean);
  for (const [label, value, meta, tplId] of items) grid.appendChild(buildIceBlock(label, value, meta, tplId));
}

export function renderTurnoverDiagram() {
  // Painted art/turnover.svg and labels are inlined directly in src/index.html.
}

export function renderLakeOverlays() {
  const chunks = document.getElementById("floating-chunks");
  if (!chunks) return;
  chunks.innerHTML = "";
  const tpl = document.getElementById("tpl-chunk-a");
  for (const [left, top, w] of [[12, 14, 74], [34, 30, 56], [68, 12, 82], [86, 32, 60]]) {
    const box = document.createElement("span");
    box.className = "chunk-bob";
    box.style.cssText = `position:absolute;left:${left}%;top:${top}px;width:${w}px;height:${Math.round(w * 0.42)}px;display:block;`;
    if (tpl) box.appendChild(tpl.content.cloneNode(true));
    chunks.appendChild(box);
  }
}
