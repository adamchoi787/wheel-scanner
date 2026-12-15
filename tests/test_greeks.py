"""Sanity checks for the Black-Scholes helpers and the IV Rank cache."""
import math

import pytest

from wheel import greeks
from wheel.greeks import IVRankCache, compute_delta, compute_theta


def test_put_delta_is_between_minus_one_and_zero():
    d = compute_delta(S=100, K=100, t=45 / 365, r=0.04, sigma=0.30)
    assert -1.0 < d < 0.0


def test_atm_put_delta_matches_closed_form():
    S, K, t, r, sigma = 100.0, 100.0, 45 / 365, 0.04, 0.30
    d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * t) / (sigma * math.sqrt(t))
    expected = 0.5 * (1 + math.erf(d1 / math.sqrt(2))) - 1  # N(d1) - 1
    assert compute_delta(S, K, t, r, sigma) == pytest.approx(expected, abs=1e-6)


def test_deeper_otm_put_has_smaller_absolute_delta():
    near = compute_delta(S=100, K=95, t=45 / 365, r=0.04, sigma=0.30)
    far = compute_delta(S=100, K=85, t=45 / 365, r=0.04, sigma=0.30)
    assert abs(far) < abs(near)


def test_put_theta_is_negative():
    assert compute_theta(S=100, K=95, t=45 / 365, r=0.04, sigma=0.30) < 0


@pytest.fixture
def cache(tmp_path, monkeypatch):
    monkeypatch.setattr(greeks, "_CACHE_PATH", tmp_path / "iv_cache.json")
    return IVRankCache()


def test_iv_rank_is_none_until_enough_readings(cache):
    cache._data["XYZ"] = {f"2026-01-{d:02d}": 0.2 + d / 100 for d in range(1, 20)}
    assert cache.get_rank("XYZ") is None


def test_iv_rank_scales_current_reading_between_min_and_max(cache):
    days = [f"2026-{m:02d}-{d:02d}" for m in (1, 2) for d in range(1, 29)]
    cache._data["XYZ"] = {day: 0.20 for day in days}
    cache._data["XYZ"][days[0]] = 0.10  # window minimum
    cache._data["XYZ"][days[1]] = 0.50  # window maximum
    cache._data["XYZ"][days[-1]] = 0.30  # latest reading
    assert cache.get_rank("XYZ") == pytest.approx(50.0)


def test_cache_round_trips_to_disk(cache):
    cache.update("XYZ", 0.25)
    cache.save()
    assert IVRankCache()._data["XYZ"]
