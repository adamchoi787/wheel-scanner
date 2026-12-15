"""Black-Scholes Greeks and IV Rank cache management."""
import json
import logging
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

from py_vollib.black_scholes.greeks.analytical import delta, theta

logger = logging.getLogger(__name__)

_CACHE_PATH = Path(__file__).parent.parent / "data" / "iv_cache.json"
_MIN_DAYS_FOR_RANK = 30


def compute_delta(S: float, K: float, t: float, r: float, sigma: float) -> Optional[float]:
    """Analytical put delta. Returns None on math error."""
    try:
        return float(delta("p", S, K, t, r, sigma))
    except Exception as exc:
        logger.debug("delta compute failed S=%.2f K=%.2f sigma=%.4f: %s", S, K, sigma, exc)
        return None


def compute_theta(S: float, K: float, t: float, r: float, sigma: float) -> Optional[float]:
    """Put theta in dollars per day. py_vollib already divides by 365 internally."""
    try:
        return float(theta("p", S, K, t, r, sigma))
    except Exception as exc:
        logger.debug("theta compute failed: %s", exc)
        return None


class IVRankCache:
    """
    Stores one ATM IV reading per ticker per day in a local JSON file.
    IV Rank = (current_iv - min) / (max - min) over the cached window, which is
    pruned to the last 365 days. It approaches a true 52-week IV Rank only once
    a year of readings exists. Returns None until MIN_DAYS_FOR_RANK readings exist.
    """

    def __init__(self) -> None:
        self._data: dict[str, dict[str, float]] = self._load()

    def update(self, ticker: str, iv: float) -> None:
        today = date.today().isoformat()
        if ticker not in self._data:
            self._data[ticker] = {}
        self._data[ticker][today] = round(iv, 6)
        self._prune_old_entries(ticker)

    def get_rank(self, ticker: str) -> Optional[float]:
        observations = self._data.get(ticker, {})
        if len(observations) < _MIN_DAYS_FOR_RANK:
            return None
        values = list(observations.values())
        low, high = min(values), max(values)
        current = values[-1]
        if high == low:
            return None
        return round((current - low) / (high - low) * 100, 1)

    def save(self) -> None:
        _CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        with _CACHE_PATH.open("w") as f:
            json.dump(self._data, f, indent=2)

    def _load(self) -> dict[str, dict[str, float]]:
        if not _CACHE_PATH.exists():
            return {}
        try:
            with _CACHE_PATH.open() as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError) as exc:
            logger.warning("IV cache unreadable, starting fresh: %s", exc)
            return {}

    def _prune_old_entries(self, ticker: str) -> None:
        cutoff = (datetime.now().date() - timedelta(days=365)).isoformat()
        self._data[ticker] = {
            d: v for d, v in self._data[ticker].items() if d >= cutoff
        }
