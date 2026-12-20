from __future__ import annotations

import math
from typing import Any, Callable

import numpy as np


Model = Callable[[list[int], list[float], list[int]], list[float]]


def _metrics(actual: list[float], predicted: list[float]) -> dict[str, float | None]:
    a = np.asarray(actual, dtype=float)
    p = np.asarray(predicted, dtype=float)

    if len(a) == 0 or len(a) != len(p):
        raise ValueError("Validation arrays must have equal non-zero lengths")

    errors = a - p
    nonzero = np.abs(a) > 1e-9

    return {
        "mae": float(np.mean(np.abs(errors))),
        "rmse": float(np.sqrt(np.mean(np.square(errors)))),
        "mape_pct": (
            float(np.mean(np.abs(errors[nonzero] / a[nonzero])) * 100)
            if np.any(nonzero) else None
        ),
    }


def _linear(years: list[int], values: list[float], future: list[int]) -> list[float]:
    x = np.asarray(years, dtype=float)
    y = np.asarray(values, dtype=float)

    if len(x) < 2:
        return [float(y[-1])] * len(future)

    slope, intercept = np.polyfit(x, y, 1)
    return [float(slope * year + intercept) for year in future]


def _quadratic(years: list[int], values: list[float], future: list[int]) -> list[float]:
    if len(years) < 3:
        return _linear(years, values, future)

    coefficients = np.polyfit(
        np.asarray(years, dtype=float),
        np.asarray(values, dtype=float),
        2,
    )
    return [float(np.polyval(coefficients, year)) for year in future]


def _exponential(years: list[int], values: list[float], future: list[int]) -> list[float]:
    if len(values) < 2 or any(value <= 0 for value in values):
        raise ValueError("Exponential trend requires at least two positive observations")

    coefficients = np.polyfit(
        np.asarray(years, dtype=float),
        np.log(np.asarray(values, dtype=float)),
        1,
    )

    predictions = [
        math.exp(float(np.clip(np.polyval(coefficients, year), -700, 700)))
        for year in future
    ]

    if not all(math.isfinite(value) for value in predictions):
        raise ValueError("Exponential model produced non-finite predictions")

    return predictions


def _moving_average(years: list[int], values: list[float], future: list[int]) -> list[float]:
    estimate = float(np.mean(values[-min(3, len(values)):]))
    return [estimate] * len(future)


def _damped_trend(years: list[int], values: list[float], future: list[int]) -> list[float]:
    if len(values) < 2:
        return [float(values[-1])] * len(future)

    changes = np.diff(np.asarray(values, dtype=float))
    recent_change = float(np.mean(changes[-min(3, len(changes)):]))
    result = []
    total_change = 0.0

    for step in range(1, len(future) + 1):
        total_change += recent_change * (0.8 ** step)
        result.append(float(values[-1] + total_change))

    return result


def _naive(years: list[int], values: list[float], future: list[int]) -> list[float]:
    return [float(values[-1])] * len(future)


_MODELS: dict[str, Model] = {
    "Linear Trend": _linear,
    "Quadratic Trend": _quadratic,
    "Exponential Trend": _exponential,
    "Moving Average": _moving_average,
    "Damped Trend": _damped_trend,
}


def _walk_forward(
    model: Model,
    years: list[int],
    values: list[float],
) -> tuple[list[float], list[float], list[dict[str, float | int]]]:
    actual = []
    predicted = []
    observations = []

    for index in range(2, len(values)):
        try:
            estimate = model(
                years[:index],
                values[:index],
                [years[index]],
            )[0]
        except (ValueError, ArithmeticError, np.linalg.LinAlgError, IndexError):
            continue

        if math.isfinite(estimate):
            a = float(values[index])
            p = float(estimate)

            actual.append(a)
            predicted.append(p)
            observations.append({
                "year": int(years[index]),
                "actual": a,
                "predicted": p,
                "absolute_error": abs(a - p),
            })

    return actual, predicted, observations


def _prediction_range(
    forecast: list[float],
    validation_errors: list[float],
) -> dict[str, list[float] | str | None]:
    """
    Approximate empirical error bands.

    Uses the 90th percentile of absolute chronological validation errors.
    This is an indicative range, not a calibrated statistical interval.
    """
    if not validation_errors:
        return {
            "lower": [],
            "upper": [],
            "method": "Unavailable: insufficient validation errors",
        }

    errors = np.asarray(validation_errors, dtype=float)
    margin = float(np.percentile(np.abs(errors), 90))

    return {
        "lower": [float(value - margin) for value in forecast],
        "upper": [float(value + margin) for value in forecast],
        "method": "90th percentile absolute walk-forward error; indicative, not statistically calibrated",
        "error_margin": margin,
    }


def forecast_series(
    years: list[int],
    values: list[float],
    horizon: int,
    label: str,
) -> dict[str, Any]:
    years = [int(year) for year in years]
    values = [float(value) for value in values]

    if len(years) != len(values) or len(values) < 2:
        raise ValueError(f"{label}: at least two historical observations are required")

    if isinstance(horizon, bool) or not isinstance(horizon, int) or horizon < 1:
        raise ValueError("Forecast horizon must be a positive integer")

    if not all(math.isfinite(value) for value in values):
        raise ValueError(f"{label}: historical values must be finite numbers")

    if any(years[i] >= years[i + 1] for i in range(len(years) - 1)):
        raise ValueError(f"{label}: years must be unique and in ascending order")

    future_years = list(range(years[-1] + 1, years[-1] + horizon + 1))

    forecasts: dict[str, list[float]] = {}
    scores: list[dict[str, Any]] = []
    validation_observations: dict[str, list[dict[str, float | int]]] = {}
    validation_errors: dict[str, list[float]] = {}

    for name, model in _MODELS.items():
        try:
            estimates = model(years, values, future_years)

            if len(estimates) != horizon:
                continue

            if not all(math.isfinite(value) for value in estimates):
                continue

            forecasts[name] = [float(value) for value in estimates]

            if len(values) >= 4:
                actual, predicted, observations = _walk_forward(model, years, values)

                if actual:
                    metrics = _metrics(actual, predicted)
                    errors = [
                        float(a - p) for a, p in zip(actual, predicted)
                    ]

                    validation_observations[name] = observations
                    validation_errors[name] = errors

                    scores.append({
                        "model": name,
                        **metrics,
                        "validation_points": len(actual),
                    })

        except (
            ValueError,
            ArithmeticError,
            np.linalg.LinAlgError,
            IndexError,
        ):
            continue

    if not forecasts:
        raise ValueError(
            f"{label}: no forecasting method could process the supplied history"
        )

    baseline_actual = []
    baseline_predicted = []
    baseline_observations = []
    baseline_mae = None

    if len(values) >= 4:
        baseline_actual, baseline_predicted, baseline_observations = _walk_forward(
            _naive, years, values
        )

        if baseline_actual:
            baseline_metrics = _metrics(baseline_actual, baseline_predicted)
            baseline_errors = [
                float(a - p)
                for a, p in zip(baseline_actual, baseline_predicted)
            ]

            forecasts["Naive last-value"] = _naive(
                years, values, future_years
            )
            validation_observations["Naive last-value"] = baseline_observations
            validation_errors["Naive last-value"] = baseline_errors

            scores.append({
                "model": "Naive last-value",
                **baseline_metrics,
                "validation_points": len(baseline_actual),
            })

            baseline_mae = baseline_metrics["mae"]

    if scores:
        best = min(
            scores,
            key=lambda row: (
                row["mae"],
                row["model"] != "Naive last-value",
            ),
        )
        selected = best["model"]
        selected_mae = best["mae"]

        if baseline_mae is not None and baseline_mae > 1e-12:
            improvement = (
                (baseline_mae - selected_mae) / baseline_mae
            ) * 100
        elif baseline_mae is not None:
            improvement = 0.0
        else:
            improvement = None

        reason = (
            f"Selected by chronological walk-forward MAE "
            f"({selected_mae:.4g}); naive baseline MAE "
            f"{baseline_mae:.4g}."
            if baseline_mae is not None
            else f"Selected by chronological walk-forward MAE ({selected_mae:.4g})."
        )
    else:
        selected = (
            "Linear Trend"
            if "Linear Trend" in forecasts
            else next(iter(forecasts))
        )
        improvement = None
        reason = (
            "Limited history: a baseline model was selected; "
            "model ranking is not reliable."
        )

    selected_forecast = forecasts[selected]
    selected_errors = validation_errors.get(selected, [])

    prediction_range = _prediction_range(
        selected_forecast,
        selected_errors,
    )

    warning_messages = []

    if len(values) < 5:
        warning_messages.append(
            "Fewer than five historical observations: forecasts and model rankings are highly uncertain."
        )

    if len(selected_errors) < 3:
        warning_messages.append(
            "Fewer than three chronological validation errors: prediction ranges are unreliable."
        )

    if baseline_mae is not None and selected_mae >= baseline_mae:
        warning_messages.append(
            "Selected model does not outperform the naive last-value baseline on validation MAE."
        )

    if selected == "Quadratic Trend":
        warning_messages.append(
            "Quadratic trend can extrapolate aggressively; review long-horizon forecasts."
        )

    if selected == "Exponential Trend":
        warning_messages.append(
            "Exponential trend assumes persistent proportional growth; review its economic plausibility."
        )

    return {
        "metric": label,
        "historical_years": years,
        "historical_values": values,
        "forecast_years": future_years,
        "forecast": selected_forecast,
        "selected_model": selected,
        "selection_reason": reason,
        "validation": sorted(scores, key=lambda row: row["mae"]),
        "validation_observations": validation_observations,
        "validation_method": "Expanding-window chronological one-step-ahead validation",
        "model_forecasts": forecasts,
        "available_models": list(forecasts),
        "data_warning": (
            " ".join(warning_messages) if warning_messages else None
        ),
        "baseline": {
            "model": "Naive last-value",
            "mae": baseline_mae,
            "validation_points": len(baseline_actual),
        },
        "relative_mae_improvement_pct": improvement,
        "prediction_range": prediction_range,
        "prediction_range_warning": (
            "Indicative historical-error range, not a statistically calibrated confidence interval."
        ),
    }
