"""Split OLS prediction and walk-forward metrics for Lake Mendota model."""

from __future__ import annotations

import numpy as np

FIRST_MODEL_WINTER = 1941
WALK_START_WINTER = 1975
WALK_END_WINTER = 2025


def fit_ols_predict(train_x: np.ndarray, train_y: np.ndarray, target_x: np.ndarray) -> float:
    """Fit ordinary least squares with intercept and predict target_x."""
    design = np.column_stack([np.ones(len(train_x)), train_x])
    coeffs, _, _, _ = np.linalg.lstsq(design, train_y, rcond=None)
    return float(np.dot(np.concatenate([[1.0], target_x]), coeffs))


def train_predict_both(
    prior: list[tuple[int, int]],
    temps_by_year: dict[int, tuple[float | None, float | None]],
    target_temps: tuple[float, float],
) -> float | None:
    """Fit OLS on Nov and Dec 1-14 means and predict freeze offset."""
    train = [
        (temps_by_year[yr][0], temps_by_year[yr][1], off)
        for yr, off in prior
        if yr >= FIRST_MODEL_WINTER
        and temps_by_year.get(yr, (None, None))[0] is not None
        and temps_by_year.get(yr, (None, None))[1] is not None
    ]
    if len(train) < 15:
        return None
    x_mat = np.array([[item[0], item[1]] for item in train], dtype=float)
    y_vec = np.array([item[2] for item in train], dtype=float)
    return fit_ols_predict(x_mat, y_vec, np.array(target_temps, dtype=float))


def train_predict_nov(
    prior: list[tuple[int, int]],
    temps_by_year: dict[int, tuple[float | None, float | None]],
    nov_temp: float,
) -> float | None:
    """Fit OLS on November mean temperature alone and predict freeze offset."""
    train = [
        (temps_by_year[yr][0], off)
        for yr, off in prior
        if yr >= FIRST_MODEL_WINTER and temps_by_year.get(yr, (None, None))[0] is not None
    ]
    if len(train) < 15:
        return None
    x_mat = np.array([[item[0]] for item in train], dtype=float)
    y_vec = np.array([item[1] for item in train], dtype=float)
    return fit_ols_predict(x_mat, y_vec, np.array([nov_temp], dtype=float))


def summarize_errors(errors: list[float]) -> dict[str, float]:
    """Return count, mean absolute error in days, and percent within 7 days."""
    arr = np.array(errors, dtype=float)
    return {
        "count": int(len(arr)),
        "mae_days": round(float(np.mean(arr)), 1),
        "within_7_pct": round(float(np.mean(arr <= 7.0) * 100.0), 0),
    }
