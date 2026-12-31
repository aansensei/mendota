"""Verify the live card, sunrise/sunset, Tokyo TZ, reduced motion, and Bo swim-up."""

from __future__ import annotations

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading

from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parents[1]
SITE_DIR = ROOT_DIR / "site"
OUT_DIR = ROOT_DIR / "screenshots"
SWIM_WIDTHS = [(320, 640), (390, 844), (768, 1024), (1024, 768), (1397, 860)]


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        del format, args


def _serve(directory: Path) -> tuple[ThreadingHTTPServer, int]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(_QuietHandler, directory=str(directory)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, int(server.server_address[1])


def _mock_page(browser, base_url: str, data: dict, fake_iso: str, vw: int, vh: int, tz: str = "America/Chicago", reduced: str = "no-preference"):
    ctx = browser.new_context(viewport={"width": vw, "height": vh}, timezone_id=tz, reduced_motion=reduced)
    page = ctx.new_page()
    page.clock.install(time=fake_iso)
    body = json.dumps(data)
    page.route("**/data.json", lambda route: route.fulfill(status=200, content_type="application/json", body=body))
    page.goto(base_url, wait_until="networkidle")
    page.wait_for_timeout(320)
    return ctx, page


def _check_card_modes(browser, base_url: str, base_data: dict, issues: list[str]) -> None:
    ctx, pg = _mock_page(browser, base_url, base_data, "2026-12-30T20:00:00Z", 1397, 860, tz="Asia/Tokyo")
    txt = pg.evaluate("() => ({ cls: document.body.className, c: document.getElementById('clock-line').textContent, t: document.getElementById('today-temp-line').textContent, g: document.getElementById('guess-line').textContent, m: document.getElementById('meta-line').textContent, still: !!document.getElementById('still-water-btn') })")
    print("Open day (Tokyo TZ):", txt)
    if txt["still"] or "is-day" not in txt["cls"] or "2:00 PM" not in txt["c"] or "high 33°F, low 26°F" not in txt["t"] or "in 18 days" not in txt["g"] or "Lake status checked Dec 30." not in txt["m"]:
        issues.append(f"Open day card fail: {txt}")
    pg.screenshot(path=str(OUT_DIR / "card-day-1397.png"))
    ctx.close()

    ctx, pg = _mock_page(browser, base_url, base_data, "2026-12-30T23:00:00Z", 375, 812)
    m = pg.evaluate("() => { const t = document.getElementById('status-tag').getBoundingClientRect(); const b = document.getElementById('bo-button').getBoundingClientRect(); return { cls: document.body.className, pct: Number((t.height / 812 * 100).toFixed(1)), cardH: Math.round(t.height), overlapBo: t.bottom > b.top }; }")
    print("Night 375x812:", m)
    if "is-night" not in m["cls"] or m["pct"] > 40 or m["overlapBo"]:
        issues.append(f"Night 375 card fail: {m}")
    pg.screenshot(path=str(OUT_DIR / "card-night-375.png"))
    ctx.close()

    for vw, vh, iso, name in [(375, 812, "2026-12-30T20:00:00Z", "card-day-375.png"), (1397, 860, "2026-12-30T23:00:00Z", "card-night-1397.png")]:
        ctx, pg = _mock_page(browser, base_url, base_data, iso, vw, vh)
        pg.screenshot(path=str(OUT_DIR / name))
        ctx.close()

    past_d = {**base_data, "checked_at": "2027-01-19T12:00:00-06:00"}
    ctx, pg = _mock_page(browser, base_url, past_d, "2027-01-19T18:00:00Z", 1397, 860)
    g_past = pg.locator("#guess-line").text_content()
    print("Past guess:", g_past)
    if g_past != "Guess was Jan 17. Still open.":
        issues.append(f"Past guess fail: {g_past}")
    ctx.close()

    stale_d = {**base_data, "checked_at": "2026-12-20T12:00:00-06:00"}
    ctx, pg = _mock_page(browser, base_url, stale_d, "2026-12-30T20:00:00Z", 1397, 860)
    st = pg.evaluate("() => ({ a: document.getElementById('answer-text').textContent, c: document.getElementById('clock-line').textContent, tH: document.getElementById('today-temp-line').hidden, gH: document.getElementById('guess-line').hidden })")
    print("Stale card:", st)
    if st["a"] != "Not sure." or "Madison now:" not in st["c"] or not st["tH"] or not st["gH"]:
        issues.append(f"Stale card fail: {st}")
    ctx.close()

    froz_d = {**base_data, "state": "frozen", "state_since": "2026-12-27", "checked_at": "2026-12-30T12:00:00-06:00"}
    ctx, pg = _mock_page(browser, base_url, froz_d, "2026-12-30T20:00:00Z", 1397, 860)
    fz = pg.evaluate("() => ({ a: document.getElementById('answer-text').textContent, g: document.getElementById('guess-line').textContent, wH: document.getElementById('frozen-warn').hidden })")
    print("Frozen card:", fz)
    if "Yes. Frozen." not in fz["a"] or "3\u00a0days" not in fz["a"] or "Froze December 27." not in fz["g"] or fz["wH"]:
        issues.append(f"Frozen card fail: {fz}")
    ctx.close()


def _check_swim_and_reduced(browser, base_url: str, base_data: dict, issues: list[str]) -> None:
    for vw, vh in SWIM_WIDTHS:
        ctx, pg = _mock_page(browser, base_url, base_data, "2026-12-30T20:00:00Z", vw, vh)
        pg.evaluate("() => window.scrollTo({ top: 1000, behavior: 'instant' })")
        pg.wait_for_timeout(300)
        res = pg.evaluate("""() => {
            const btns = [...document.querySelectorAll('.bo-swim-btn')].filter(b => b.getBoundingClientRect().width > 0 && b.getBoundingClientRect().height > 0);
            const zones = [...document.querySelectorAll('.zone-inner, .sign-assembly, .paper-tag')];
            const bad = [];
            for (const b of btns) {
                const br = b.getBoundingClientRect();
                if (br.width < 44 || br.height < 44) bad.push('small:' + b.className);
                for (const z of zones) {
                    const zr = z.getBoundingClientRect();
                    if (!(br.right <= zr.left || br.left >= zr.right || br.bottom <= zr.top || br.top >= zr.bottom)) bad.push('overlap:' + b.className);
                }
            }
            return { visibleBtns: btns.length, bad };
        }""")
        print(f"Swim buttons w={vw}: {res}")
        if res["visibleBtns"] < 1 or res["bad"]:
            issues.append(f"Swim overlap at {vw}: {res}")
        ctx.close()

    ctx, pg = _mock_page(browser, base_url, base_data, "2026-12-30T20:00:00Z", 1397, 860)
    pg.evaluate("() => window.scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' })")
    pg.wait_for_timeout(350)
    pg.locator("#bo-diver").click()
    for idx, wait in enumerate((120, 320, 360), start=1):
        pg.wait_for_timeout(wait)
        pg.screenshot(path=str(OUT_DIR / f"swim-up-{idx}.png"))
    pg.wait_for_timeout(1200)
    arr = pg.evaluate("() => ({ y: Math.round(window.scrollY), focused: document.activeElement?.id || '' })")
    print("Swim-up arrival:", arr)
    if arr["y"] > 5 or arr["focused"] != "bo-button":
        issues.append(f"Swim arrival fail: {arr}")
    pg.locator("#bo-button").click()
    outline = pg.evaluate("() => getComputedStyle(document.getElementById('bo-button')).outlineStyle")
    if outline != "none":
        issues.append(f"Unexpected outline on Bo click: {outline}")
    pg.evaluate("() => window.scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' })")
    pg.wait_for_timeout(200)
    pg.locator("#bo-diver").click()
    pg.wait_for_timeout(160)
    pg.keyboard.press("Escape")
    y_stop = pg.evaluate("() => Math.round(window.scrollY)")
    pg.wait_for_timeout(350)
    y_after = pg.evaluate("() => Math.round(window.scrollY)")
    print("Escape interrupt:", y_stop, "->", y_after)
    if y_after < 50 or abs(y_after - y_stop) > 4:
        issues.append(f"Interrupt fail: {y_stop} -> {y_after}")
    ctx.close()

    ctx, pg = _mock_page(browser, base_url, base_data, "2026-12-30T20:00:00Z", 1397, 860, reduced="reduce")
    pg.evaluate("() => window.scrollTo({ top: 1400, behavior: 'instant' })")
    pg.wait_for_timeout(200)
    anim = pg.evaluate("() => getComputedStyle(document.querySelector('.snow-far')).animationName")
    pg.locator("#bo-diver").click()
    pg.wait_for_timeout(120)
    rm = pg.evaluate("() => ({ y: Math.round(window.scrollY), focused: document.activeElement?.id || '' })")
    print("Reduced motion:", anim, rm)
    if anim != "none" or rm["y"] != 0 or rm["focused"] != "bo-button":
        issues.append(f"Reduced motion fail: anim={anim} rm={rm}")
    ctx.close()


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    server, port = _serve(SITE_DIR)
    base_url = f"http://127.0.0.1:{port}/index.html"
    base_data = json.loads((SITE_DIR / "data.json").read_text(encoding="utf-8"))
    issues: list[str] = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            _check_card_modes(browser, base_url, base_data, issues)
            _check_swim_and_reduced(browser, base_url, base_data, issues)
            browser.close()
    finally:
        server.shutdown()
    if issues:
        print("ISSUES:", "; ".join(issues)); raise SystemExit(1)
    print("Verification passed.")


if __name__ == "__main__":
    main()
