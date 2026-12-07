"""Small, explicit regression metric utilities for experiment reports."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class MetricResult:
    value: float
    status: str = "ok"


def _arrays(actual, predicted) -> tuple[np.ndarray, np.ndarray]:
    y = np.asarray(actual, dtype="float64")
    p = np.asarray(predicted, dtype="float64")
    if y.ndim != 1 or p.ndim != 1:
        raise ValueError("actual and predicted must be one-dimensional")
    if len(y) == 0:
        raise ValueError("actual and predicted cannot be empty")
    if len(y) != len(p):
        raise ValueError("actual and predicted must have equal lengths")
    if not np.isfinite(y).all() or not np.isfinite(p).all():
        raise ValueError("actual and predicted must contain only finite values")
    return y, p


def mae(actual, predicted) -> MetricResult:
    y, p = _arrays(actual, predicted)
    return MetricResult(float(np.mean(np.abs(y - p))))


def rmse(actual, predicted) -> MetricResult:
    y, p = _arrays(actual, predicted)
    return MetricResult(float(np.sqrt(np.mean((y - p) ** 2))))


def wape(actual, predicted) -> MetricResult:
    y, p = _arrays(actual, predicted)
    denominator = float(np.sum(np.abs(y)))
    if denominator == 0.0:
        return MetricResult(float("nan"), "undefined_zero_actual_denominator")
    return MetricResult(float(np.sum(np.abs(y - p)) / denominator * 100.0))


def r2(actual, predicted) -> MetricResult:
    y, p = _arrays(actual, predicted)
    denominator = float(np.sum((y - np.mean(y)) ** 2))
    if denominator == 0.0:
        return MetricResult(float("nan"), "undefined_zero_actual_variance")
    return MetricResult(float(1.0 - np.sum((y - p) ** 2) / denominator))
