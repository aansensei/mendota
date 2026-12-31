function setTransform(el, value, origin) {
  if (!el) return;
  if (origin) el.style.transformOrigin = origin;
  el.style.transform = value;
}

export function queryBoRig(container) {
  if (!container) return null;
  const pick = (part) => container.querySelector(`[data-part="${part}"]`);
  return {
    svg: container.querySelector("svg"),
    body: pick("body"),
    head: pick("head"),
    earL: pick("ear-left"),
    earR: pick("ear-right"),
    pupils: pick("pupils"),
    eyelids: pick("eyelids"),
    happy: pick("happy-lids"),
    whiskL: pick("whiskers-left"),
    whiskR: pick("whiskers-right"),
    tail: [pick("tail-1"), pick("tail-2"), pick("tail-3")],
    scarf: [pick("scarf-1"), pick("scarf-2"), pick("scarf-3")],
    isSleeping: container.classList.contains("bo-sleeping"),
  };
}

export function queryActiveBo() {
  const pose = [...document.querySelectorAll(".bo-pose")].find((el) => getComputedStyle(el).display !== "none");
  return queryBoRig(pose);
}

export function updateDiverBo(rig, now, t, state) {
  if (!rig) return;
  if (rig.eyelids) rig.eyelids.style.opacity = now < state.blinkUntil ? "1" : "0";
  setTransform(rig.head, `rotate(${(Math.sin(t * 1.4) * 2.5).toFixed(2)}deg)`, "0px 26px");
  rig.tail.forEach((seg, i) => setTransform(seg, `rotate(${(Math.sin(t * 3.1 - i * 0.7) * (5.5 + i * 2.8)).toFixed(2)}deg)`, "0px 0px"));
  rig.scarf.forEach((seg, i) => setTransform(seg, `rotate(${(Math.sin(t * 3.6 - i * 0.8) * (4.5 + i * 3.2)).toFixed(2)}deg)`, "0px 0px"));
}

export function spawnSplashBubbles() {
  const host = document.getElementById("bo-splash");
  if (!host) return;
  host.innerHTML = "";
  for (let i = 0; i < 8; i += 1) {
    const b = document.createElement("span");
    b.className = "bo-bubble-pop";
    b.style.left = `${22 + i * 7}%`;
    b.style.bottom = `${20 + (i % 3) * 14}%`;
    b.style.setProperty("--bx", `${(i - 3.5) * 12}px`);
    host.appendChild(b);
  }
  window.setTimeout(() => { host.innerHTML = ""; }, 920);
}

export function updateActiveBo(rig, now, t, state) {
  const breath = 1 + Math.sin(t * 2.1) * 0.018;
  setTransform(rig.body, `scale(1, ${breath.toFixed(4)})`, "50% 80%");
  setTransform(rig.head, `rotate(${(state.curX * 4.2 + Math.sin(t * 1.1) * 1.8).toFixed(2)}deg)`, "0px 26px");
  setTransform(rig.pupils, `translate(${(state.curX * 2.1).toFixed(2)}px, ${(state.curY * 1.5).toFixed(2)}px)`);
  setTransform(rig.whiskL, `rotate(${(Math.sin(t * 4.8) * 1.6).toFixed(2)}deg)`, "0px 14px");
  setTransform(rig.whiskR, `rotate(${(-Math.sin(t * 4.8 + 0.4) * 1.6).toFixed(2)}deg)`, "0px 14px");
  if (now > state.nextBlink) {
    state.blinkUntil = now + 150;
    state.nextBlink = now + 2600 + Math.random() * 3800;
  }
  if (now > state.nextTwitch) {
    state.twitchUntil = now + 280;
    state.nextTwitch = now + 3800 + Math.random() * 4400;
  }
  const twitch = now < state.twitchUntil ? Math.sin((state.twitchUntil - now) * 0.04) * 7 : 0;
  setTransform(rig.earL, `rotate(${(-twitch).toFixed(2)}deg)`, "-32px -6px");
  setTransform(rig.earR, `rotate(${twitch.toFixed(2)}deg)`, "32px -6px");
  if (!rig.isSleeping && rig.eyelids) rig.eyelids.style.opacity = now < state.blinkUntil ? "1" : "0";
  if (rig.happy) rig.happy.style.opacity = now < state.happyUntil ? "1" : "0";
  rig.tail.forEach((seg, i) => setTransform(seg, `rotate(${(Math.sin(t * 2.2 - i * 0.72) * (3.2 + i * 1.8)).toFixed(2)}deg)`, "0px 0px"));
  rig.scarf.forEach((seg, i) => setTransform(seg, `rotate(${(Math.sin(t * 2.9 - i * 0.85) * (3.5 + i * 2.4)).toFixed(2)}deg)`, "0px 0px"));
  if (rig.svg) {
    const spinDeg = now < state.spinUntil ? ((now - state.spinStart) / 720) * 360 : 0;
    rig.svg.style.transform = `translateY(${(Math.sin(t * 1.6) * 4).toFixed(1)}px) rotate(${spinDeg.toFixed(1)}deg)`;
  }
}
