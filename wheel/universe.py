import logging
from typing import Optional

import yfinance as yf

logger = logging.getLogger(__name__)


def resolve(tickers: list[str], min_options_volume: int) -> list[str]:
    """Return tickers from the seed list that meet minimum options volume."""
    if min_options_volume <= 0:
        return tickers

    valid: list[str] = []
    for ticker in tickers:
        vol = _get_options_volume(ticker)
        if vol is None:
            logger.warning("%s: could not fetch options data, skipping", ticker)
            continue
        if vol >= min_options_volume:
            valid.append(ticker)
        else:
            logger.debug("%s: options volume %d below threshold %d", ticker, vol, min_options_volume)

    logger.info("Universe resolved: %d / %d tickers passed volume filter", len(valid), len(tickers))
    return valid


def _get_options_volume(ticker: str) -> Optional[int]:
    try:
        t = yf.Ticker(ticker)
        exps = t.options
        if not exps:
            return None
        # Sum volume across all strikes of the nearest expiry as a proxy
        chain = t.option_chain(exps[0])
        total = int(chain.puts["volume"].fillna(0).sum() + chain.calls["volume"].fillna(0).sum())
        return total
    except Exception as exc:
        logger.debug("%s: options volume fetch failed: %s", ticker, exc)
        return None
