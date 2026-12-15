"""Core scan logic. No I/O — pure data transformation."""
import logging
from datetime import datetime
from typing import Optional

from .greeks import IVRankCache, compute_delta, compute_theta
from .market_data import get_next_earnings, get_price_info, get_put_chain, get_target_expiry
from .models import ScanConfig, TradeCandidate

logger = logging.getLogger(__name__)


def scan_ticker(
    ticker: str,
    config: ScanConfig,
    iv_cache: IVRankCache,
) -> Optional[TradeCandidate]:
    """
    Scan a single ticker and return the best-matching trade candidate, or None.
    Best match = strike closest to -0.30 delta within the delta range.
    """
    price_info = get_price_info(ticker)
    if price_info is None:
        return None

    price = price_info["price"]
    is_red_day = price_info["is_red_day"]

    expiry_result = get_target_expiry(ticker, config.target_dte, config.dte_window)
    if expiry_result is None:
        logger.debug("%s: no expiry found near %d DTE", ticker, config.target_dte)
        return None
    expiry, dte = expiry_result
    t = dte / 365.0

    puts = get_put_chain(ticker, expiry)
    if puts is None or puts.empty:
        return None

    atm_iv = _atm_implied_vol(puts, price)
    if atm_iv is not None:
        iv_cache.update(ticker, atm_iv)
    iv_rank = iv_cache.get_rank(ticker)

    puts = puts[puts["strike"] < price].copy()

    # Earnings check
    earnings_date = get_next_earnings(ticker)
    expiry_dt = datetime.strptime(expiry, "%Y-%m-%d")
    earnings_warning = earnings_date is not None and earnings_date <= expiry_dt
    if config.skip_earnings_in_window and earnings_warning:
        logger.info("%s: skipped — earnings %s inside expiry window %s", ticker, earnings_date, expiry)
        return None

    best = _find_best_strike(puts, price, t, config, ticker)
    if best is None:
        return None

    strike, delta_val, theta_val, premium, iv, oi = best

    ann_yield = (premium / strike) * (365 / dte) * 100
    if ann_yield < config.min_annualized_yield:
        return None

    return TradeCandidate(
        ticker=ticker,
        price=round(price, 2),
        strike=strike,
        expiry=expiry,
        dte=dte,
        delta=round(delta_val, 3),
        theta_per_day=round(theta_val, 4) if theta_val is not None else 0.0,
        implied_vol=round(iv * 100, 1),
        iv_rank=iv_rank,
        annualized_yield=round(ann_yield, 1),
        premium=round(premium, 2),
        open_interest=int(oi),
        is_red_day=is_red_day,
        earnings_warning=earnings_warning,
        earnings_date=earnings_date.date() if earnings_date else None,
    )


def _atm_implied_vol(puts, price: float) -> Optional[float]:
    """Implied vol of the put whose strike is closest to the spot price."""
    valid = puts[puts["impliedVolatility"] > 0.01]
    if valid.empty:
        return None
    nearest = (valid["strike"] - price).abs().idxmin()
    return float(valid.loc[nearest, "impliedVolatility"])


def _find_best_strike(
    puts, price: float, t: float, config: ScanConfig, ticker: str
) -> Optional[tuple]:
    """Find the strike with delta closest to -0.30 within the configured delta range."""
    TARGET_DELTA = -0.30
    best_candidate = None
    best_distance = float("inf")

    for _, row in puts.iterrows():
        sigma = row.get("impliedVolatility", 0)
        if sigma <= 0.01:
            continue

        oi = row.get("openInterest", 0) or 0
        if oi < config.min_open_interest:
            continue

        bid = row.get("bid", 0) or 0
        ask = row.get("ask", 0) or 0
        if bid <= 0 or ask <= 0:
            continue

        d = compute_delta(price, row["strike"], t, config.risk_free_rate, sigma)
        if d is None:
            continue

        if not (config.delta_min <= d <= config.delta_max):
            continue

        distance = abs(d - TARGET_DELTA)
        if distance < best_distance:
            best_distance = distance
            th = compute_theta(price, row["strike"], t, config.risk_free_rate, sigma)
            premium = (bid + ask) / 2
            best_candidate = (row["strike"], d, th, premium, sigma, oi)

    if best_candidate is None:
        logger.debug("%s: no strike found in delta range [%.2f, %.2f]", ticker, config.delta_min, config.delta_max)

    return best_candidate


def scan_all(tickers: list[str], config: ScanConfig, iv_cache: IVRankCache) -> list[TradeCandidate]:
    """Scan all tickers and return sorted candidates."""
    results: list[TradeCandidate] = []

    for ticker in tickers:
        logger.info("Scanning %s...", ticker)
        candidate = scan_ticker(ticker, config, iv_cache)
        if candidate is not None:
            results.append(candidate)

    sort_key = {
        "annualized_yield": lambda c: c.annualized_yield,
        "delta": lambda c: abs(c.delta),
        "iv_rank": lambda c: (c.iv_rank or 0),
        "dte": lambda c: c.dte,
    }.get(config.sort_by, lambda c: c.annualized_yield)

    return sorted(results, key=sort_key, reverse=True)
