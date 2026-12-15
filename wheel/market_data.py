import logging
from datetime import datetime
from typing import Optional

import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)


def get_price_info(ticker: str) -> Optional[dict]:
    """Return current price and whether today is a red day."""
    try:
        hist = yf.Ticker(ticker).history(period="2d")
        if hist.empty or len(hist) < 1:
            logger.warning("%s: empty price history", ticker)
            return None
        last = hist.iloc[-1]
        return {
            "price": float(last["Close"]),
            "is_red_day": float(last["Close"]) < float(last["Open"]),
        }
    except Exception as exc:
        logger.warning("%s: price fetch failed: %s", ticker, exc)
        return None


def get_target_expiry(ticker: str, target_dte: int, dte_window: int) -> Optional[tuple[str, int]]:
    """Return (expiry_date_str, dte) for the expiration closest to target_dte."""
    try:
        exps = yf.Ticker(ticker).options
        if not exps:
            return None

        now = datetime.now()
        best_exp: Optional[str] = None
        best_dte: Optional[int] = None
        best_diff = float("inf")

        for exp in exps:
            exp_date = datetime.strptime(exp, "%Y-%m-%d")
            dte = (exp_date - now).days
            diff = abs(dte - target_dte)
            if diff < best_diff and abs(dte - target_dte) <= dte_window:
                best_diff = diff
                best_exp = exp
                best_dte = dte

        return (best_exp, best_dte) if best_exp else None
    except Exception as exc:
        logger.warning("%s: options expiry fetch failed: %s", ticker, exc)
        return None


def get_put_chain(ticker: str, expiry: str) -> Optional[pd.DataFrame]:
    """Return the put option chain for a given expiry."""
    try:
        chain = yf.Ticker(ticker).option_chain(expiry)
        return chain.puts
    except Exception as exc:
        logger.warning("%s: option chain fetch failed for %s: %s", ticker, expiry, exc)
        return None


def get_next_earnings(ticker: str) -> Optional[datetime]:
    """Return the next earnings date, or None if unavailable."""
    try:
        cal = yf.Ticker(ticker).calendar
        if not isinstance(cal, dict):
            return None
        dates = cal.get("Earnings Date", [])
        if not dates:
            return None
        now = datetime.now().date()
        future = [d for d in dates if d > now]
        if not future:
            return None
        return datetime.combine(min(future), datetime.min.time())
    except Exception as exc:
        logger.debug("%s: earnings fetch failed: %s", ticker, exc)
        return None
