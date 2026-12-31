import { createSvgEl } from "./dom.js";
import { renderForecast } from "./forecast.js";
import { renderHistoryChart } from "./history.js";
import { initMotion } from "./motion.js";
import { renderLakeOverlays, renderRecords, renderTurnoverDiagram } from "./records.js";
import { renderFreezeRibbon } from "./ribbon.js";
import { resolveViewState, startLiveClock, updateTagAndTheme } from "./state.js";

function renderErrorScene(message) {
  const host = document.getElementById("load-state");
  if (!host) return;
  host.hidden = false;
  host.innerHTML = "";
  const box = document.createElement("div");
  box.className = "state-scene";
  const svg = createSvgEl("svg", { viewBox: "0 0 96 54", "aria-hidden": "true" });
  svg.appendChild(createSvgEl("path", { d: "M6 34 Q24 22 42 32 M56 32 Q74 22 90 34", stroke: "#CFEFF4", "stroke-width": 3, "stroke-linecap": "round", fill: "none" }));
  svg.appendChild(createSvgEl("circle", { cx: 49, cy: 32, r: 4, fill: "#E4683F" }));
  const p = document.createElement("p");
  p.textContent = message;
  const retry = document.createElement("button");
  retry.type = "button";
  retry.className = "kit-btn kit-btn-ice";
  retry.textContent = "Try again";
  retry.addEventListener("click", () => {
    host.hidden = true;
    initPage();
  });
  box.append(svg, p, retry);
  host.appendChild(box);
}

function wireResizeRedraw(data, resolved) {
  let prevNarrow = window.innerWidth <= 640;
  let timer = 0;
  window.addEventListener("resize", () => {
    window.clearTimeout(timer);
    timer = window.setTimeout(() => {
      const nextNarrow = window.innerWidth <= 640;
      if (nextNarrow !== prevNarrow) {
        prevNarrow = nextNarrow;
        renderFreezeRibbon(data, resolved);
        renderHistoryChart(data);
      }
    }, 180);
  });
}

async function initPage() {
  renderLakeOverlays();
  renderTurnoverDiagram();
  const params = new URLSearchParams(window.location.search);
  try {
    const resp = await fetch("./data.json", { cache: "no-store" });
    if (!resp.ok) {
      throw new Error(`HTTP ${resp.status}`);
    }
    const data = await resp.json();
    const resolved = resolveViewState(data, params);
    updateTagAndTheme(data, resolved);
    startLiveClock(data, resolved);
    renderForecast(data, resolved);
    renderFreezeRibbon(data, resolved);
    renderHistoryChart(data);
    renderRecords(data);
    wireResizeRedraw(data, resolved);
    initMotion();
  } catch (err) {
    const metaEl = document.getElementById("meta-line");
    const ansEl = document.getElementById("answer-text");
    if (ansEl) ansEl.textContent = "Offline.";
    if (metaEl) metaEl.textContent = "Could not load lake data right now.";
    renderErrorScene("Lake data did not load. Check your connection or try again.");
    initMotion();
    console.error(err);
  }
}

initPage();
