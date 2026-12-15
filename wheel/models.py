from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass
class TradeCandidate:
    ticker: str
    price: float
    strike: float
    expiry: str
    dte: int
    delta: float
    theta_per_day: float
    implied_vol: float
    iv_rank: Optional[float]        # None until cache has 30+ days
    annualized_yield: float         # percent
    premium: float
    open_interest: int
    is_red_day: bool
    earnings_warning: bool          # earnings fall inside expiry window
    earnings_date: Optional[date]


@dataclass
class ScanConfig:
    # universe
    tickers: list[str]
    min_options_volume: int

    # option targeting
    target_dte: int
    dte_window: int
    delta_min: float
    delta_max: float

    # filters
    min_annualized_yield: float
    min_open_interest: int
    skip_earnings_in_window: bool

    # market
    risk_free_rate: float

    # output
    sort_by: str
    show_research_prompts: bool
