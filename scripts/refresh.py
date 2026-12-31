"""Fetch Lake Mendota status, history, temperatures, and 14-day forecast into site/data.json."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from model import compute_winter_temps, dedupe_winters, guess_freeze
from parsers import parse_forecast, parse_history, parse_status, winter_start_year

STATUS_URL = "https://climatology.nelson.wisc.edu/are-madisons-lakes-frozen/"
HISTORY_URL = (
    "https://climatology.nelson.wisc.edu/first-order-station-climate-data/"
    "madison-climate/lake-ice/history-of-ice-freezing-and-thawing-on-lake-mendota/"
)
WEATHER_URL = (
    "https://archive-api.open-meteo.com/v1/archive"
    "?latitude=43.10&longitude=-89.41&daily=temperature_2m_mean"
    "&timezone=America%2FChicago&start_date={start}&end_date={end}"
)
FORECAST_URL = (
    "https://api.open-meteo.com/v1/forecast"
    "?latitude=43.10&longitude=-89.41"
    "&daily=temperature_2m_max,temperature_2m_min,weather_code,sunrise,sunset"
    "&forecast_days=14&timezone=America%2FChicago"
)
USER_AGENT = "lake-page-refresh"
CLIMATOLOGY_DELAY_S = 10
PAGE_TIMEOUT_S = 30
WEATHER_TIMEOUT_S = 90
FORECAST_TIMEOUT_S = 30
STALE_MAX_HOURS = 48


def madison_now() -> datetime:
    """Return current Madison local time without relying on system tzdata."""
    utc_now = datetime.now(timezone.utc)
    year = utc_now.year
    march_first = date(year, 3, 1)
    dst_start = date(year, 3, 8 + (6 - march_first.weekday()) % 7)
    nov_first = date(year, 11, 1)
    dst_end = date(year, 11, 1 + (6 - nov_first.weekday()) % 7)
    local_cst = utc_now.astimezone(timezone(timedelta(hours=-6)))
    in_dst = dst_start <= local_cst.date() < dst_end
    return utc_now.astimezone(timezone(timedelta(hours=-5 if in_dst else -6))).replace(microsecond=0)


def is_stale_checked_at(checked_at_iso: str, now_utc: datetime, max_age_hours: float = STALE_MAX_HOURS) -> bool:
    """Return True when checked_at is older than max_age_hours."""
    checked = datetime.fromisoformat(checked_at_iso)
    if checked.tzinfo is None:
        checked = checked.replace(tzinfo=timezone.utc)
    age_hours = (now_utc.astimezone(timezone.utc) - checked.astimezone(timezone.utc)).total_seconds() / 3600.0
    return age_hours > max_age_hours


def _fetch_text(url: str, timeout_s: int) -> str:
    """Download a UTF-8 response using the lake-page-refresh User-Agent."""
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=timeout_s) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _fetch_forecast_optional() -> list[dict[str, str | float | int]] | None:
    """Fetch 14-day forecast, returning None instead of failing refresh on error."""
    try:
        raw = _fetch_text(FORECAST_URL, FORECAST_TIMEOUT_S)
        return parse_forecast(json.loads(raw))
    except (URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Warning: forecast fetch skipped: {exc}", file=sys.stderr)
        return None


def build_data_payload(
    status_html: str,
    history_html: str,
    weather_json: dict,
    checked_at: datetime,
    forecast_rows: list[dict[str, str | float | int]] | None = None,
) -> dict:
    """Combine parsed status, history, temperatures, guess, and optional forecast."""
    status = parse_status(status_html)
    history = parse_history(history_html)
    temps = compute_winter_temps(weather_json)
    guess = guess_freeze(history, temps, str(status["season"]), checked_at.date(), str(status["state"]), status["state_since"])
    payload: dict = {
        "checked_at": checked_at.isoformat(),
        "season": status["season"],
        "state": status["state"],
        "state_since": status["state_since"],
        "guess": guess,
        "past": sorted(dedupe_winters(history), key=lambda row: str(row["winter"])),
    }
    if forecast_rows:
        payload["forecast"] = forecast_rows
    return payload


def _write_json_atomic(path: Path, payload: dict) -> None:
    """Atomically write formatted JSON to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    tmp_path.replace(path)


def main() -> None:
    """Fetch sources and atomically update site/data.json."""
    root_dir = SCRIPT_DIR.parents[0]
    out_path = root_dir / "site" / "data.json"
    source_name = "status"
    try:
        status_html = _fetch_text(STATUS_URL, PAGE_TIMEOUT_S)
        status = parse_status(status_html)
        time.sleep(CLIMATOLOGY_DELAY_S)

        source_name = "history"
        history_html = _fetch_text(HISTORY_URL, PAGE_TIMEOUT_S)
        parse_history(history_html)

        checked_at = madison_now()
        end_day = min(checked_at.date(), date(winter_start_year(str(status["season"])), 12, 31))
        source_name = "open-meteo"
        weather_json = json.loads(_fetch_text(WEATHER_URL.format(start="1941-11-01", end=end_day.isoformat()), WEATHER_TIMEOUT_S))
        forecast_rows = _fetch_forecast_optional()

        payload = build_data_payload(status_html, history_html, weather_json, checked_at, forecast_rows)
        _write_json_atomic(out_path, payload)
        count = len(payload.get("forecast", []))
        print(f"Updated {out_path} ({payload['season']} {payload['state']}, guess {payload['guess']['date']} [{payload['guess']['rule']}], forecast={count})")
    except (URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Refresh failed at source '{source_name}': {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
