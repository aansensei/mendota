"""Statistical freeze-date model and walk-forward validation for Lake Mendota."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np

from ols import (
    WALK_END_WINTER,
    WALK_START_WINTER,
    summarize_errors,
    train_predict_both,
    train_predict_nov,
)
from parsers import date_from_dec1, days_after_dec1, winter_start_year


def compute_winter_temps(weather_json: dict) -> dict[int, tuple[float | None, float | None]]:
    """Compute mean air temp in C for Nov 1-30 and Dec 1-14 per winter start year."""
    daily = weather_json.get("daily", {})
    dates = daily.get("time", [])
    temps = daily.get("temperature_2m_mean", [])
    if not dates or len(dates) != len(temps):
        raise ValueError("Weather JSON missing daily time or temperature arrays")

    nov_buckets: dict[int, list[float]] = {}
    dec_buckets: dict[int, list[float]] = {}
    for iso_day, temp_c in zip(dates, temps):
        if temp_c is None:
            continue
        day_obj = date.fromisoformat(iso_day)
        if day_obj.month == 11:
            nov_buckets.setdefault(day_obj.year, []).append(float(temp_c))
        elif day_obj.month == 12 and day_obj.day <= 14:
            dec_buckets.setdefault(day_obj.year, []).append(float(temp_c))

    return {
        year: (
            float(np.mean(nov_buckets[year])) if len(nov_buckets.get(year, [])) >= 25 else None,
            float(np.mean(dec_buckets[year])) if len(dec_buckets.get(year, [])) >= 12 else None,
        )
        for year in sorted(set(nov_buckets) | set(dec_buckets))
    }


def dedupe_winters(history: list[dict[str, str | int | None]]) -> list[dict[str, str | int | None]]:
    """Keep one main freeze row per winter, preferring the latest entry with days recorded."""
    by_winter: dict[str, dict[str, str | int | None]] = {}
    for row in history:
        if not row.get("freeze"):
            continue
        winter = str(row["winter"])
        prev = by_winter.get(winter)
        if prev is None:
            by_winter[winter] = row
            continue
        has_days = row.get("days") is not None
        prev_days = prev.get("days") is not None
        if (has_days and not prev_days) or (has_days == prev_days and str(row["freeze"]) > str(prev["freeze"])):
            by_winter[winter] = row
    return list(by_winter.values())


def history_offsets(history: list[dict[str, str | int | None]]) -> list[tuple[int, int]]:
    """Return sorted (start_year, freeze_days_after_dec1) pairs with one freeze per winter."""
    pairs = [
        (winter_start_year(str(row["winter"])), days_after_dec1(date.fromisoformat(str(row["freeze"])), winter_start_year(str(row["winter"]))))
        for row in dedupe_winters(history)
    ]
    pairs.sort(key=lambda item: item[0])
    return pairs


def evaluate_walk_forward(
    history: list[dict[str, str | int | None]],
    temps_by_year: dict[int, tuple[float | None, float | None]],
    start_winter: int = WALK_START_WINTER,
    end_winter: int = WALK_END_WINTER,
) -> dict[str, dict[str, float]]:
    """Compute walk-forward MAE and within-7-days accuracy across test winters."""
    pairs = history_offsets(history)
    err_median: list[float] = []
    err_nov: list[float] = []
    err_both: list[float] = []

    for test_year in range(start_winter, end_winter + 1):
        match = [off for yr, off in pairs if yr == test_year]
        if not match:
            continue
        actual = match[0]
        prior = [(yr, off) for yr, off in pairs if yr < test_year]
        if len(prior) >= 30:
            err_median.append(abs(float(np.median([off for _, off in prior[-30:]])) - actual))
        nov_t, dec_t = temps_by_year.get(test_year, (None, None))
        if nov_t is None:
            continue
        pred_nov = train_predict_nov(prior, temps_by_year, nov_t)
        if pred_nov is not None:
            err_nov.append(abs(pred_nov - actual))
        if dec_t is not None:
            pred_both = train_predict_both(prior, temps_by_year, (nov_t, dec_t))
            if pred_both is not None:
                err_both.append(abs(pred_both - actual))

    return {
        "median_30": summarize_errors(err_median),
        "nov_only": summarize_errors(err_nov),
        "nov_and_dec14": summarize_errors(err_both),
    }


def compute_still_open_stats(
    history: list[dict[str, str | int | None]],
    start_year: int,
    today_offset: int,
) -> dict[str, str]:
    """Return 25th, 50th, and 75th percentile freeze dates of recent winters still open."""
    prior = [(yr, off) for yr, off in history_offsets(history) if yr < start_year]
    # Filter the last 50 winters to those that froze after today's offset.
    open_winters = [off for _, off in prior[-50:] if off > today_offset] or [off for _, off in prior[-50:]]
    q25, q50, q75 = np.percentile(open_winters, [25, 50, 75])
    return {
        "low": date_from_dec1(float(q25), start_year).isoformat(),
        "date": date_from_dec1(float(q50), start_year).isoformat(),
        "high": date_from_dec1(float(q75), start_year).isoformat(),
    }


def guess_freeze(
    history: list[dict[str, str | int | None]],
    temps_by_year: dict[int, tuple[float | None, float | None]],
    season: str,
    today: date,
    state: str,
    state_since: str | None = None,
) -> dict[str, str | float]:
    """Compute freeze guess date, range, rule, and typical miss for the active season."""
    start_year = winter_start_year(season)
    prior = [(yr, off) for yr, off in history_offsets(history) if yr < start_year]
    metrics = evaluate_walk_forward(history, temps_by_year, WALK_START_WINTER, min(WALK_END_WINTER, start_year - 1))
    typical_miss = metrics["nov_and_dec14"]["mae_days"]
    if state == "frozen" and state_since:
        return {"date": state_since, "low": state_since, "high": state_since, "rule": "frozen", "typical_miss_days": typical_miss}

    nov_t, dec_t = temps_by_year.get(start_year, (None, None))
    pred_both = train_predict_both(prior, temps_by_year, (nov_t, dec_t)) if (today >= date(start_year, 12, 15) and nov_t is not None and dec_t is not None) else None
    if pred_both is None:
        pred_date = date_from_dec1(float(np.median([off for _, off in prior[-30:]])), start_year)
        rule = "median"
    else:
        pred_date = date_from_dec1(pred_both, start_year)
        rule = "model"
    if pred_date <= today:
        return {**compute_still_open_stats(history, start_year, days_after_dec1(today, start_year)), "rule": "still_open", "typical_miss_days": typical_miss}
    spread_days = int(round(typical_miss))
    return {
        "date": pred_date.isoformat(),
        "low": (pred_date - timedelta(days=spread_days)).isoformat(),
        "high": (pred_date + timedelta(days=spread_days)).isoformat(),
        "rule": rule,
        "typical_miss_days": typical_miss,
    }
