"""Statistical engine for Experiment Lab.

Fixed-horizon, two-sided tests with equal allocation and independent users.
See docs/methodology.md for formulas, assumptions and limitations.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from statistics import NormalDist

_N = NormalDist()


class PlanError(ValueError):
    """Raised when inputs cannot produce a valid plan."""


@dataclass(frozen=True)
class Inputs:
    metric: str = "binary"        # "binary" or "continuous"
    base: float = 10.0            # baseline conversion (%) or baseline mean
    lift: float = 10.0            # relative minimum detectable lift (%)
    traffic: int = 5000           # eligible users per day
    arms: int = 1                 # treatment arms (control is extra)
    alpha: float = 0.05           # two-sided significance level
    power: float = 0.80           # target power
    correction: str = "bonf"      # "bonf" or "none"
    rho: float = 0.0              # CUPED pre-period correlation
    cycle: int = 7                # minimum observation window (days)
    sd: float = 20.0              # standard deviation (continuous only)

    def with_(self, **changes) -> "Inputs":
        return replace(self, **changes)


@dataclass(frozen=True)
class Plan:
    n: int            # users per arm
    total: int        # users across all arms
    days: int         # calendar days
    enrollment_days: int
    alpha_per_comparison: float
    sparse: bool      # low expected event counts (binary only)


@dataclass(frozen=True)
class _Terms:
    alpha: float
    delta: float
    v0: float
    v1: float
    z_alpha: float
    p0: float
    p1: float


def _validate(p: Inputs) -> None:
    for name in ("base", "lift", "alpha", "power", "rho", "sd"):
        if not math.isfinite(getattr(p, name)):
            raise PlanError("Enter finite numeric values.")
    if p.metric not in ("binary", "continuous"):
        raise PlanError("Metric must be binary or continuous.")
    if p.correction not in ("bonf", "none"):
        raise PlanError("Correction must be Bonferroni or none.")
    checks = [
        (p.base > 0, "Baseline must be above zero."),
        (p.lift > 0, "Lift to detect must be above zero."),
        (isinstance(p.traffic, int) and p.traffic >= 1, "Eligible users per day must be a whole number of at least 1."),
        (isinstance(p.arms, int) and 1 <= p.arms <= 20, "Treatment arms must be a whole number from 1 to 20."),
        (0.0001 <= p.alpha < 0.5, "Significance level must be between 0.01% and 49.99%."),
        (0.5 < p.power < 0.9999, "Power must be above 50% and below 99.99%."),
        (0 <= p.rho <= 0.95, "CUPED correlation must be between 0 and 0.95."),
        (isinstance(p.cycle, int) and p.cycle >= 1, "Minimum run must be at least 1 day."),
    ]
    for ok, message in checks:
        if not ok:
            raise PlanError(message)


def _terms(p: Inputs) -> _Terms:
    _validate(p)
    alpha = p.alpha / (p.arms if p.correction == "bonf" else 1)
    shrink = 1 - p.rho ** 2  # CUPED variance reduction
    if p.metric == "binary":
        p0 = p.base / 100
        delta = p0 * p.lift / 100
        p1 = p0 + delta
        if p0 >= 1 or p1 >= 1:
            raise PlanError("Baseline and target conversion must be below 100%.")
        pooled = (p0 + p1) / 2
        v0 = 2 * pooled * (1 - pooled)
        v1 = p0 * (1 - p0) + p1 * (1 - p1)
    else:
        if p.sd <= 0:
            raise PlanError("Standard deviation must be positive.")
        p0 = p1 = 0.0
        delta = p.base * p.lift / 100
        v0 = v1 = 2 * p.sd ** 2
    return _Terms(alpha, delta, v0 * shrink, v1 * shrink,
                  _N.inv_cdf(1 - alpha / 2), p0, p1)


def plan(p: Inputs) -> Plan:
    """Users per arm, total users and runtime for a design."""
    t = _terms(p)
    z_power = _N.inv_cdf(p.power)
    n = max(2, math.ceil(((t.z_alpha * math.sqrt(t.v0) + z_power * math.sqrt(t.v1)) / t.delta) ** 2))
    total = n * (p.arms + 1)
    enrollment = math.ceil(total / p.traffic)
    sparse = p.metric == "binary" and min(
        n * t.p0, n * (1 - t.p0), n * t.p1, n * (1 - t.p1)
    ) < 10
    return Plan(n, total, max(p.cycle, enrollment), enrollment, t.alpha, sparse)


def achieved_power(p: Inputs, n: float) -> float:
    """Power at n users per arm, counting both tails."""
    t = _terms(p)
    signal = t.delta * math.sqrt(n)
    sd1 = math.sqrt(t.v1)
    crit = t.z_alpha * math.sqrt(t.v0)
    return _N.cdf((signal - crit) / sd1) + _N.cdf((-signal - crit) / sd1)


def window_check(p: Inputs, result: Plan, window_days: int) -> tuple[str, str]:
    """Verdict and explanation for a decision window."""
    gap = result.days - window_days
    verdict = (
        f"{gap:,} day{'s' if gap != 1 else ''} past your deadline"
        if gap > 0 else f"Fits your {window_days:,}-day deadline"
    )
    e = result.enrollment_days
    reason = f"Enrollment needs {e:,} day{'s' if e != 1 else ''} at your current traffic. "
    if p.cycle > window_days:
        reason += "The minimum run alone is longer than your deadline."
    elif gap > 0:
        reason += (f"To finish on time, enroll at least {math.ceil(result.total / window_days):,} "
                   "eligible users per day, or revisit the detectable lift.")
    elif p.cycle > e:
        reason += f"The {p.cycle}-day minimum run sets the runtime."
    else:
        reason += "Traffic, not the minimum run, sets the runtime."
    return verdict, reason
