import math

import pytest

from experiment_lab import Inputs, PlanError, achieved_power, plan, window_check

BASE = Inputs(metric="binary", base=10, lift=10, traffic=5000, arms=1, alpha=0.05,
              power=0.8, correction="bonf", rho=0, cycle=7, sd=20)


def test_default_onboarding_plan():
    r = plan(BASE)
    assert 14700 <= r.n <= 14800
    assert r.total == r.n * 2
    assert r.enrollment_days == 6
    assert r.days == 7  # observation minimum sets runtime


def test_achieved_power_meets_target():
    assert achieved_power(BASE, plan(BASE).n) >= 0.79999


def test_cuped_reduces_sample():
    assert plan(BASE.with_(rho=0.5)).n <= math.ceil(plan(BASE).n * 0.75)


@pytest.mark.parametrize("change", [{"arms": 3}, {"power": 0.9}, {"lift": 5}])
def test_harder_designs_need_more_users(change):
    assert plan(BASE.with_(**change)).n > plan(BASE).n


def test_continuous_metric():
    assert plan(BASE.with_(metric="continuous", base=100, sd=20)).n == 63


@pytest.mark.parametrize("bad", [{"base": 99}, {"traffic": 0}, {"rho": 1},
                                 {"alpha": 0.6}, {"arms": 0}, {"sd": 0, "metric": "continuous"}])
def test_invalid_inputs_raise(bad):
    with pytest.raises(PlanError):
        plan(BASE.with_(**bad))


def test_window_check():
    r = plan(BASE)
    assert window_check(BASE, r, 14)[0] == "Fits your 14-day deadline"
    verdict, reason = window_check(BASE, r, 5)
    assert verdict == "2 days past your deadline"
    assert "longer than your deadline" in reason
