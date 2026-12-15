"""Tests for strike selection and the at-the-money IV reading (no network calls)."""
import pandas as pd

from wheel.models import ScanConfig
from wheel.scan import _atm_implied_vol, _find_best_strike


def make_config(**overrides) -> ScanConfig:
    values = dict(
        tickers=["XYZ"],
        min_options_volume=0,
        target_dte=45,
        dte_window=14,
        delta_min=-0.35,
        delta_max=-0.25,
        min_annualized_yield=0.0,
        min_open_interest=100,
        skip_earnings_in_window=True,
        risk_free_rate=0.04,
        sort_by="annualized_yield",
        show_research_prompts=False,
    )
    values.update(overrides)
    return ScanConfig(**values)


def make_chain() -> pd.DataFrame:
    strikes = [80, 85, 90, 93, 95, 97, 100]
    return pd.DataFrame(
        {
            "strike": strikes,
            "impliedVolatility": [0.30] * len(strikes),
            "openInterest": [500] * len(strikes),
            "bid": [0.5, 0.9, 1.6, 2.2, 2.8, 3.5, 4.6],
            "ask": [0.6, 1.0, 1.8, 2.4, 3.0, 3.7, 4.8],
        }
    )


def test_picks_strike_closest_to_minus_030_delta():
    best = _find_best_strike(make_chain(), price=100.0, t=45 / 365, config=make_config(), ticker="XYZ")
    assert best is not None
    strike, delta, _theta, premium, _iv, _oi = best
    assert -0.35 <= delta <= -0.25
    assert strike == 95
    assert premium == 2.9  # mid of bid and ask


def test_skips_strikes_below_min_open_interest():
    chain = make_chain()
    chain["openInterest"] = 10
    assert _find_best_strike(chain, 100.0, 45 / 365, make_config(), "XYZ") is None


def test_skips_strikes_with_no_market():
    chain = make_chain()
    chain["bid"] = 0
    assert _find_best_strike(chain, 100.0, 45 / 365, make_config(), "XYZ") is None


def test_atm_iv_uses_strike_nearest_spot():
    chain = make_chain()
    chain.loc[chain["strike"] == 100, "impliedVolatility"] = 0.42
    assert _atm_implied_vol(chain, price=99.0) == 0.42


def test_atm_iv_none_when_no_valid_quotes():
    chain = make_chain()
    chain["impliedVolatility"] = 0.0
    assert _atm_implied_vol(chain, price=100.0) is None
