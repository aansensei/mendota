import { queryBoRig, spawnSplashBubbles, updateDiverBo } from "./bo-rig.js";

function spawnRunnerBubble(host) {
  if (!host) return;
  const dot = document.createElement("span");
  dot.className = "runner-bubble";
  dot.style.left = `${34 + Math.random() * 34}%`;
  dot.style.top = `${56 + Math.random() * 24}%`;
  host.appendChild(dot);
  window.setTimeout(() => dot.remove(), 760);
}

function finishTrip(state, runner, bubbles, arrived) {
  state.active = false;
  if (state.raf) window.cancelAnimationFrame(state.raf);
  state.raf = 0;
  document.body.classList.remove("is-swimming-up");
  if (runner) runner.classList.remove("is-swimming");
  if (bubbles) bubbles.innerHTML = "";
  if (arrived) {
    spawnSplashBubbles();
    const topBo = document.getElementById("bo-button");
    if (topBo) topBo.focus({ preventScroll: true });
  }
}

export function initSwimUp(reducedQuery) {
  const runner = document.getElementById("swim-runner");
  const bubbles = document.getElementById("runner-bubbles");
  const runnerRig = queryBoRig(runner ? runner.querySelector(".swim-runner-otter") : null);
  const state = { active: false, raf: 0, startY: 0, startMs: 0, durMs: 900, lastBubble: 0 };

  const cancel = () => {
    if (state.active) finishTrip(state, runner, bubbles, false);
  };

  window.addEventListener("wheel", cancel, { passive: true });
  window.addEventListener("touchstart", cancel, { passive: true });
  window.addEventListener("keydown", (ev) => {
    if (["Escape", "ArrowUp", "ArrowDown", "PageUp", "PageDown", "Space", "Home", "End"].includes(ev.key)) cancel();
  });

  const startTrip = (ev) => {
    ev.stopPropagation();
    if (reducedQuery.matches) {
      window.scrollTo({ top: 0, behavior: "instant" });
      const topBo = document.getElementById("bo-button");
      if (topBo) topBo.focus({ preventScroll: true });
      return;
    }
    cancel();
    state.active = true;
    state.startY = window.scrollY || 0;
    if (state.startY <= 2) { finishTrip(state, runner, bubbles, true); return; }
    state.startMs = performance.now();
    state.durMs = Math.min(1800, Math.max(650, state.startY * 0.45));
    document.body.classList.add("is-swimming-up");
    if (runner) runner.classList.add("is-swimming");

    const step = (now) => {
      if (!state.active) return;
      const p = Math.min(1, (now - state.startMs) / state.durMs);
      const ease = p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
      window.scrollTo({ top: state.startY * (1 - ease), behavior: "instant" });
      if (runner) runner.style.transform = `translate3d(${(Math.sin(p * 14) * 14).toFixed(1)}px, ${(-(ease * (window.innerHeight * 0.16))).toFixed(1)}px, 0)`;
      if (runnerRig) updateDiverBo(runnerRig, now, now * 0.0032, { blinkUntil: 0 });
      if (now - state.lastBubble > 95) { state.lastBubble = now; spawnRunnerBubble(bubbles); }
      if (p < 1) state.raf = window.requestAnimationFrame(step);
      else finishTrip(state, runner, bubbles, true);
    };
    state.raf = window.requestAnimationFrame(step);
  };

  document.querySelectorAll(".bo-swim-btn").forEach((btn) => btn.addEventListener("click", startTrip));
}
