import { queryActiveBo, queryBoRig, spawnSplashBubbles, updateActiveBo, updateDiverBo } from "./bo-rig.js";
import { initSwimUp } from "./swim-up.js";

function setupIntersectionPauses() {
  if (!("IntersectionObserver" in window)) return;
  const io = new IntersectionObserver((entries) => {
    for (const entry of entries) entry.target.classList.toggle("is-offscreen", !entry.isIntersecting);
  }, { rootMargin: "120px 0px" });
  document.querySelectorAll("[data-observe-zone]").forEach((z) => io.observe(z));
}

function setupGustLoop(state) {
  const rig = document.getElementById("forecast-rig");
  if (!rig) return;
  const trigger = () => {
    if (!state.reduced && !rig.closest(".is-offscreen")) {
      rig.classList.add("is-gusting");
      window.setTimeout(() => rig.classList.remove("is-gusting"), 1150);
    }
    window.setTimeout(trigger, 6800 + Math.random() * 4200);
  };
  window.setTimeout(trigger, 3600);
}

function updateDiver(els, sy, t, state) {
  if (!els.diver) return;
  els.diver.classList.toggle("is-visible", sy > state.lakeTop - 360);
  const nearBed = sy >= state.maxScroll - 140;
  if (nearBed !== state.lastNearBed && els.diverSwim && els.diverRest) {
    state.lastNearBed = nearBed;
    els.diverSwim.style.display = nearBed ? "none" : "block";
    els.diverRest.style.display = nearBed ? "block" : "none";
  }
  const pitch = nearBed ? 0 : (state.scrollDir > 0 ? 10 : -14);
  const targetY = nearBed ? 120 : (sy / state.maxScroll) * 180;
  state.diverY += (targetY - state.diverY) * 0.08;
  els.diver.style.transform = `translate3d(0, ${(state.diverY + Math.sin(t * 1.4) * 8).toFixed(1)}px, 0) scaleX(${nearBed ? 1 : state.scrollDir}) rotate(${pitch}deg)`;
  if (els.laneOtter) {
    els.laneOtter.style.transform = `translate3d(${(Math.sin(t * 0.65) * 32).toFixed(1)}px, ${(Math.sin(t * 1.6) * 5).toFixed(1)}px, 0) scaleX(${state.scrollDir})`;
  }
}

function bindMotionEvents(els, state, measure) {
  const onPointer = (ev) => {
    state.targetX = Math.max(-1, Math.min(1, (ev.clientX / state.winW) * 2 - 1));
    state.targetY = Math.max(-1, Math.min(1, (ev.clientY / state.winH) * 2 - 1));
  };
  window.addEventListener("pointermove", (ev) => { if (ev.pointerType !== "touch") onPointer(ev); }, { passive: true });
  window.addEventListener("pointerdown", onPointer, { passive: true });
  window.addEventListener("resize", measure, { passive: true });
  window.addEventListener("scroll", () => {
    const y = window.scrollY || 0;
    if (Math.abs(y - state.scrollY) > 2) state.scrollDir = y >= state.scrollY ? 1 : -1;
    state.scrollY = y;
    if (state.reduced && els.diver) els.diver.classList.toggle("is-visible", y > state.lakeTop - 360);
  }, { passive: true });
  const boBtn = document.getElementById("bo-button");
  if (boBtn) {
    boBtn.addEventListener("click", () => {
      const now = performance.now();
      const mode = state.reactIdx % 3;
      state.reactIdx += 1;
      if (mode === 0) { state.spinStart = now; state.spinUntil = now + 720; }
      else if (mode === 1) spawnSplashBubbles();
      else state.happyUntil = now + 1500;
    });
  }
}

function makeMotionState(reduced) {
  return {
    reduced, targetX: 0, targetY: 0, curX: 0, curY: 0,
    nextBlink: 2200, blinkUntil: 0, nextTwitch: 3200, twitchUntil: 0,
    happyUntil: 0, spinUntil: 0, spinStart: 0, reactIdx: 0,
    scrollY: window.scrollY || 0, scrollDir: 1, diverY: 0, lastNearBed: null,
    winW: window.innerWidth || 1, winH: window.innerHeight || 1, lakeTop: 620, maxScroll: 2000,
  };
}

function stepFrame(els, state, now) {
  if (state.reduced) return;
  state.curX += (state.targetX - state.curX) * 0.08;
  state.curY += (state.targetY - state.curY) * 0.08;
  const t = now * 0.001;
  if (els.rig && state.scrollY < 760) updateActiveBo(els.rig, now, t, state);
  else if (now > state.nextBlink) { state.blinkUntil = now + 180; state.nextBlink = now + 2400 + Math.random() * 3200; }
  updateDiverBo(els.diverRig, now, t, state);
  updateDiverBo(els.laneRig, now, t, state);
  if (state.scrollY < 620) {
    const py = Math.min(state.scrollY, 520);
    for (const el of els.parallax) el.style.transform = `translateY(${(py * Number(el.dataset.parallax || 0)).toFixed(1)}px)`;
  }
  updateDiver(els, state.scrollY, t, state);
}

export function initMotion() {
  const reducedQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
  const diver = document.getElementById("bo-diver");
  const laneOtter = document.querySelector(".bo-lane-otter");
  const els = {
    diver, diverSwim: diver ? diver.querySelector(".bo-diver-swim") : null,
    diverRest: diver ? diver.querySelector(".bo-diver-rest") : null,
    laneOtter, diverRig: queryBoRig(diver ? diver.querySelector(".bo-diver-swim") : null),
    laneRig: queryBoRig(laneOtter), lakeStart: document.getElementById("lake-start"),
    parallax: [...document.querySelectorAll("[data-parallax]")], rig: queryActiveBo(),
  };
  const state = makeMotionState(reducedQuery.matches);
  reducedQuery.addEventListener("change", (ev) => { state.reduced = ev.matches; });
  const measure = () => {
    state.winW = Math.max(1, window.innerWidth); state.winH = Math.max(1, window.innerHeight);
    state.lakeTop = els.lakeStart ? els.lakeStart.offsetTop : 620;
    state.maxScroll = Math.max(1, document.documentElement.scrollHeight - state.winH);
    els.rig = queryActiveBo();
  };
  measure(); setupIntersectionPauses(); setupGustLoop(state); bindMotionEvents(els, state, measure); initSwimUp(reducedQuery);
  const tick = (now) => { stepFrame(els, state, now); window.requestAnimationFrame(tick); };
  window.requestAnimationFrame(tick);
}
