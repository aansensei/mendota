import { DATE_FMT, DATE_LONG_FMT, DATE_YEAR_FMT, celsiusToFahrenheit, daysAfterDec1, parseIsoUtc } from "./dom.js";

const SCO_URL = "https://climatology.nelson.wisc.edu/are-madisons-lakes-frozen/";
const STALE_LIMIT_HOURS = 48;
const TZ = "America/Chicago";

export function isLocalhostDev() {
  const host = window.location.hostname;
  return host === "localhost" || host === "127.0.0.1";
}

export function isStaleData(checkedAtIso, nowMs = Date.now()) {
  const parsedMs = Date.parse(checkedAtIso || "");
  return !Number.isFinite(parsedMs) || (nowMs - parsedMs) / 3600000 > STALE_LIMIT_HOURS;
}

export function getMadisonParts(nowDate = new Date()) {
  const dateFmt = new Intl.DateTimeFormat("en-US", { timeZone: TZ, weekday: "short", month: "short", day: "numeric" });
  const isoFmt = new Intl.DateTimeFormat("en-CA", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" });
  const clockFmt = new Intl.DateTimeFormat("en-US", { timeZone: TZ, hour: "numeric", minute: "2-digit", hour12: true });
  const hmFmt = new Intl.DateTimeFormat("en-GB", { timeZone: TZ, hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false });
  const hmParts = Object.fromEntries(hmFmt.formatToParts(nowDate).map((p) => [p.type, p.value]));
  const hour = Number(hmParts.hour) % 24;
  const hhmm = `${String(hour).padStart(2, "0")}:${hmParts.minute}`;
  return {
    isoDate: isoFmt.format(nowDate),
    hhmm,
    hour,
    second: Number(hmParts.second) || 0,
    clockText: `${dateFmt.format(nowDate)} \u00b7 ${clockFmt.format(nowDate)}`,
  };
}

export function isMadisonNight(nowDate, data) {
  const parts = getMadisonParts(nowDate);
  const fc = Array.isArray(data?.forecast) ? data.forecast.find((r) => r.date === parts.isoDate) : null;
  if (fc && fc.sunrise && fc.sunset) return parts.hhmm < fc.sunrise || parts.hhmm >= fc.sunset;
  return parts.hour >= 22 || parts.hour < 6;
}

export function formatGuessLine(guessIso, madisonTodayIso) {
  const diff = Math.round((parseIsoUtc(guessIso).getTime() - parseIsoUtc(madisonTodayIso).getTime()) / 86400000);
  const guessText = DATE_FMT.format(parseIsoUtc(guessIso));
  if (diff > 1) return `Guess: ${guessText}, in ${diff} days`;
  if (diff === 1) return `Guess: ${guessText}, tomorrow`;
  if (diff === 0) return `Guess: ${guessText}, today`;
  return `Guess was ${guessText}. Still open.`;
}

export function resolveViewState(data, params, nowDate = new Date()) {
  const devMode = isLocalhostDev();
  const forcedState = devMode ? params.get("state") : null;
  const forcedTime = devMode ? params.get("time") : null;
  const isStale = isStaleData(data.checked_at, nowDate.getTime());
  const todayIso = data.checked_at.slice(0, 10);
  const startYear = Number(data.season.slice(0, 4));
  const todayOffset = daysAfterDec1(todayIso, startYear);
  const guessOffset = daysAfterDec1(data.guess.date, startYear);
  let viewState = data.state;
  if (forcedState && ["open", "soon", "frozen", "thawed"].includes(forcedState)) viewState = forcedState;
  else if (isStale) viewState = "open";
  else if (data.state === "open" && guessOffset - todayOffset <= 7) viewState = "soon";
  const isNight = forcedTime === "night" ? true : (forcedTime === "day" ? false : isMadisonNight(nowDate, data));
  return { viewState, isNight, isStale, forcedTime, todayIso, startYear, todayOffset, guessOffset };
}

function setStaleMeta(metaEl, checkedIso) {
  metaEl.textContent = "";
  const formatted = Number.isFinite(Date.parse(checkedIso)) ? DATE_YEAR_FMT.format(parseIsoUtc(checkedIso)) : "recently";
  metaEl.append(`This page has not updated since ${formatted}. Check the `);
  const link = document.createElement("a");
  link.href = SCO_URL;
  link.textContent = "State Climatology Office";
  metaEl.append(link, ".");
}

function applyDayNight(isNight) {
  document.body.classList.remove("is-day", "is-night");
  document.body.classList.add(isNight ? "is-night" : "is-day");
  const themeMeta = document.getElementById("theme-color-meta");
  if (themeMeta) themeMeta.setAttribute("content", isNight ? "#122B45" : "#BFE3EE");
}

function updateLiveCardLines(data, resolved, nowDate = new Date()) {
  const parts = getMadisonParts(nowDate);
  const clockEl = document.getElementById("clock-line");
  if (clockEl) clockEl.textContent = `Madison now: ${parts.clockText}`;
  const todayEl = document.getElementById("today-temp-line");
  const guessEl = document.getElementById("guess-line");
  const fc = Array.isArray(data.forecast) ? data.forecast.find((r) => r.date === parts.isoDate) : null;
  if (todayEl) {
    todayEl.hidden = resolved.isStale || !fc;
    if (!todayEl.hidden) todayEl.textContent = `Today: high ${celsiusToFahrenheit(fc.high_c)}°F, low ${celsiusToFahrenheit(fc.low_c)}°F`;
  }
  if (guessEl) {
    guessEl.hidden = resolved.isStale;
    if (!resolved.isStale) {
      guessEl.textContent = resolved.viewState === "frozen"
        ? `Froze ${DATE_LONG_FMT.format(parseIsoUtc(data.state_since || data.guess.date))}.`
        : formatGuessLine(data.guess.date, parts.isoDate);
    }
  }
  if (!resolved.forcedTime) applyDayNight(isMadisonNight(nowDate, data));
}

export function updateTagAndTheme(data, resolved, nowDate = new Date()) {
  document.body.classList.remove("state-open", "state-soon", "state-frozen", "state-thawed");
  document.body.classList.add(`state-${resolved.viewState}`);
  applyDayNight(resolved.isNight);
  const checked = DATE_FMT.format(parseIsoUtc(resolved.todayIso));
  const answerEl = document.getElementById("answer-text");
  const metaEl = document.getElementById("meta-line");
  const warnEl = document.getElementById("frozen-warn");
  if (resolved.isStale) {
    answerEl.textContent = "Not sure.";
    setStaleMeta(metaEl, data.checked_at);
    warnEl.hidden = true;
  } else if (resolved.viewState === "frozen") {
    const sinceIso = data.state_since || data.guess.date;
    const days = Math.max(0, daysAfterDec1(resolved.todayIso, resolved.startYear) - daysAfterDec1(sinceIso, resolved.startYear));
    answerEl.innerHTML = `Yes. Frozen. <span style="white-space:nowrap;font-size:0.54em;font-weight:700;color:#2f5466">(${days}&nbsp;${days === 1 ? "day" : "days"})</span>`;
    metaEl.textContent = `Lake status checked ${checked}.`;
    warnEl.hidden = false;
  } else {
    answerEl.textContent = resolved.viewState === "soon" ? "Not yet. Any day now." : (resolved.viewState === "thawed" ? "Thawed." : "Not yet.");
    metaEl.textContent = `Lake status checked ${checked}.`;
    warnEl.hidden = true;
  }
  updateLiveCardLines(data, resolved, nowDate);
  const miss = String(Math.round(Number(data.guess.typical_miss_days || 8)));
  document.getElementById("method-miss").textContent = miss;
  document.getElementById("disclaimer-miss").textContent = miss;
}

export function startLiveClock(data, resolved) {
  const tick = () => {
    const now = new Date();
    updateLiveCardLines(data, resolved, now);
    const delayMs = Math.max(1000, (60 - getMadisonParts(now).second) * 1000 + 80);
    window.setTimeout(tick, delayMs);
  };
  window.setTimeout(tick, Math.max(1000, (60 - getMadisonParts(new Date()).second) * 1000 + 80));
}

export function computeRecords(pastRows) {
  const withFreeze = pastRows.filter((r) => Boolean(r.freeze)).map((r) => ({ ...r, offset: daysAfterDec1(r.freeze, Number(r.winter.slice(0, 4))) }));
  const withDays = pastRows.filter((r) => typeof r.days === "number");
  if (!withFreeze.length) return [];
  return {
    earliest: withFreeze.reduce((a, b) => (b.offset < a.offset ? b : a)),
    latest: withFreeze.reduce((a, b) => (b.offset > a.offset ? b : a)),
    longest: withDays.length ? withDays.reduce((a, b) => (b.days > a.days ? b : a)) : null,
    shortest: withDays.length ? withDays.reduce((a, b) => (b.days < a.days ? b : a)) : null,
  };
}
