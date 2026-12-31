"""Unit, walk-forward, staleness, forecast, and build tests for Lake Mendota."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT_DIR / "scripts"
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import answers
import build
import model
import parsers
import refresh


def _load_fixtures():
    """Load trimmed status, history, weather, and forecast fixtures."""
    status_html = (FIXTURES_DIR / "status.html").read_text(encoding="utf-8")
    history_html = (FIXTURES_DIR / "history.html").read_text(encoding="utf-8")
    weather_json = json.loads((FIXTURES_DIR / "weather.json").read_text(encoding="utf-8"))
    forecast_json = json.loads((FIXTURES_DIR / "forecast.json").read_text(encoding="utf-8"))
    return status_html, history_html, weather_json, forecast_json


def test_parse_status_wordings() -> None:
    """Confirm all three accepted Lake Mendota status wordings parse cleanly."""
    base = "<h1>Madison Lake Ice Status (2026-2027 Season)</h1><p>Lake Mendota : {entry} Lake Monona : Open</p>"
    assert parsers.parse_status(base.format(entry="Open")) == {"season": "2026-27", "state": "open", "state_since": None}
    assert parsers.parse_status(base.format(entry="Frozen as of December 27")) == {
        "season": "2026-27", "state": "frozen", "state_since": "2026-12-27"
    }
    assert parsers.parse_status(base.format(entry="Open as of January 12")) == {
        "season": "2026-27", "state": "thawed", "state_since": "2027-01-12"
    }


def test_parse_status_rejects_unknown_wording() -> None:
    """Confirm unrecognized status wordings and broken HTML raise ValueError."""
    bad = "<p>Madison Lake Ice Status (2026-2027 Season) Lake Mendota : Slushy</p>"
    with pytest.raises(ValueError):
        parsers.parse_status(bad)
    with pytest.raises(ValueError):
        parsers.parse_status("<html><body>Empty page</body></html>")


def test_parse_history_year_rollover_and_dashes() -> None:
    """Confirm Aug-Dec use first year, Jan-Jul roll forward, and dashes become None."""
    dash_char = "\u2013"
    sample = f"""
    <table>
      <tr><th>Winter</th><th>Freeze-Over Date</th><th>Thaw Date</th><th>Days of Ice Cover</th></tr>
      <tr><td>2024-25</td><td>January 7</td><td>March 15</td><td>69</td></tr>
      <tr><td>1855-56</td><td>December 18</td><td>April 14</td><td>118</td></tr>
      <tr><td>1854-55</td><td>{dash_char}</td><td>-</td><td></td></tr>
    </table>
    """
    rows = parsers.parse_history(sample)
    assert rows[0] == {"winter": "2024-25", "freeze": "2025-01-07", "thaw": "2025-03-15", "days": 69}
    assert rows[1] == {"winter": "1855-56", "freeze": "1855-12-18", "thaw": "1856-04-14", "days": 118}
    assert rows[2] == {"winter": "1854-55", "freeze": None, "thaw": None, "days": None}


def test_parse_forecast_and_optional_omit() -> None:
    """Confirm 14-day forecast parses sunrise/sunset cleanly and omitting it works."""
    status_html, history_html, weather_json, forecast_json = _load_fixtures()
    fc_rows = parsers.parse_forecast(forecast_json)
    assert len(fc_rows) == 14
    assert {"date", "high_c", "low_c", "code", "sunrise", "sunset"}.issubset(fc_rows[0].keys())
    assert len(str(fc_rows[0]["sunrise"])) == 5 and len(str(fc_rows[0]["sunset"])) == 5

    payload_no_fc = refresh.build_data_payload(status_html, history_html, weather_json, datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc), None)
    assert "forecast" not in payload_no_fc

    with pytest.raises(ValueError):
        parsers.parse_forecast({"daily": {"time": ["2026-12-30"], "temperature_2m_max": []}})


def test_stale_checked_at_age_rule() -> None:
    """Confirm checked_at older than 48 hours flags stale while 47 hours stays fresh."""
    now_utc = datetime(2026, 12, 30, 18, 0, tzinfo=timezone.utc)
    fresh_iso = (now_utc - timedelta(hours=47)).isoformat()
    border_iso = (now_utc - timedelta(hours=48)).isoformat()
    stale_iso = (now_utc - timedelta(hours=48, minutes=1)).isoformat()
    assert refresh.is_stale_checked_at(fresh_iso, now_utc) is False
    assert refresh.is_stale_checked_at(border_iso, now_utc) is False
    assert refresh.is_stale_checked_at(stale_iso, now_utc) is True


def test_guess_rules_and_check_numbers() -> None:
    """Verify 172 winters, Jan 2 median, still_open, model guess, and 1975-2025 walk-forward."""
    _status_html, history_html, weather_json, _fc = _load_fixtures()
    history = parsers.parse_history(history_html)
    temps = model.compute_winter_temps(weather_json)
    pairs = model.history_offsets(history)

    assert len(pairs) == 172
    last30_med = parsers.date_from_dec1(float(np.median([off for _, off in pairs[-30:]])), 2026)
    assert last30_med == date(2027, 1, 2)

    walk = model.evaluate_walk_forward(history, temps, 1975, 2025)
    assert abs(walk["median_30"]["mae_days"] - 10.4) <= 0.3
    assert abs(walk["nov_only"]["mae_days"] - 10.3) <= 0.3
    assert abs(walk["nov_and_dec14"]["mae_days"] - 8.1) <= 0.3
    assert walk["median_30"]["within_7_pct"] == 45.0
    assert walk["nov_only"]["within_7_pct"] == 49.0
    assert walk["nov_and_dec14"]["within_7_pct"] == 59.0

    model_guess = model.guess_freeze(history, temps, "2026-27", date(2026, 12, 30), "open")
    assert model_guess["rule"] == "model"
    assert model_guess["date"] == "2027-01-17"
    assert model_guess["low"] == "2027-01-09"
    assert model_guess["high"] == "2027-01-25"

    still_open = model.compute_still_open_stats(history, 2026, parsers.days_after_dec1(date(2026, 12, 30), 2026))
    assert still_open == {"low": "2027-01-03", "date": "2027-01-08", "high": "2027-01-14"}
    assert model.guess_freeze(history, temps, "2026-27", date(2026, 12, 10), "open")["rule"] == "median"
    assert model.guess_freeze(history, temps, "2026-27", date(2027, 1, 20), "open")["rule"] == "still_open"
    assert model.guess_freeze(history, temps, "2026-27", date(2027, 1, 5), "frozen", "2026-12-27")["date"] == "2026-12-27"


def test_built_site_assets_and_rules() -> None:
    """Verify zero dup ids, removed still button, reduced-motion, and copy/CSS rules."""
    site_html = (ROOT_DIR / "site" / "index.html").read_text(encoding="utf-8")
    assert build.find_duplicate_ids(site_html) == []
    assert "still-water-btn" not in site_html
    assert "YOU GO ON THE ICE AT YOUR OWN RISK." in site_html
    assert "prefers-reduced-motion" in (ROOT_DIR / "src" / "motion.css").read_text(encoding="utf-8")
    assert "\u2014" not in site_html and "\u2013" not in site_html
    for src_file in list((ROOT_DIR / "src").glob("*.css")) + list((ROOT_DIR / "src").glob("*.js")):
        assert (ROOT_DIR / "site" / src_file.name).exists()
        text = src_file.read_text(encoding="utf-8")
        assert "\u2014" not in text and "\u2013" not in text
        assert "mendota-still-water" not in text
        if src_file.suffix == ".css":
            assert "text-transform" not in text
            assert "transition: all" not in text


def test_built_page_answers_without_javascript() -> None:
    """The static page carries the dated answer, canonical link, JSON-LD and questions."""
    site_html = (ROOT_DIR / "site" / "index.html").read_text(encoding="utf-8")
    assert "Checking" not in site_html.split("</header>")[0]
    assert '<link rel="canonical" href="https://aansensei.dev/mendota/">' in site_html
    assert "{{" not in site_html
    assert "does no tracking" not in site_html
    graph = json.loads(site_html.split('<script type="application/ld+json">')[1].split("</script>")[0])["@graph"]
    assert [node["@type"] for node in graph] == ["WebPage", "FAQPage"]
    assert len(graph[1]["mainEntity"]) == 30
    assert site_html.count('<details class="question">') == 6
    assert site_html.count("<h4>") == 30


@pytest.mark.parametrize("state, since", [("open", None), ("frozen", "2027-01-09"), ("thawed", "2027-03-20")])
def test_answers_for_every_lake_state(state: str, since: str | None) -> None:
    """The daily build writes every answer whatever the lake is doing."""
    data = json.loads((ROOT_DIR / "site" / "data.json").read_text(encoding="utf-8"))
    data.update(state=state, state_since=since)
    for rule in ("model", "still_open"):
        data["guess"]["rule"] = rule
        pairs = answers.build_answers(data)
        assert len({question for question, _ in pairs}) == 30
        assert all(text and "None" not in text for _, text in pairs)
