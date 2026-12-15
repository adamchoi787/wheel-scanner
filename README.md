# Wheel Scanner

A quant finance learning project: a Python screener that pulls live option chains, prices them with Black-Scholes, and studies the cash-secured-put leg of **the Wheel**, a well-known options income strategy. I built it to learn options pricing, the Greeks and volatility measures by working with real market data.

> **Disclaimer:** This is an educational project. It does not connect to a broker or place trades, and nothing it prints is financial advice.

---

## The Strategy Being Studied

The Wheel has two phases:

1. **Cash-secured put (CSP):** sell a put below the current price and collect the premium. If the stock finishes above the strike, the put expires worthless and the seller keeps the premium. If it finishes below, the seller buys 100 shares at the strike.
2. **Covered call:** after assignment, sell a call above the cost basis. If the shares are called away, the cycle restarts.

Premiums are higher when implied volatility is high, and earnings announcements inside the option's life add jump risk that the model doesn't capture. This project focuses on screening for the first phase.

---

## What the Scanner Does

- **Universe:** about 80 liquid US stocks and ETFs, filtered live by minimum options volume
- **Delta targeting:** finds the put closest to **−0.30 delta** within a configurable range (−0.25 to −0.35)
- **Yield filter:** keeps contracts whose annualised premium yield is above a threshold (default 15%)
- **Earnings filter:** skips tickers with an earnings date before expiry
- **IV Rank:** keeps a local daily history of at-the-money implied volatility per ticker and ranks today's reading within it
- **Red-day flag:** marks tickers trading below their open, to test whether intraday weakness lifts option premiums
- **News-check questions:** prints questions about events the model cannot see (earnings, lawsuits, downgrades) for each candidate

---

## Quant Methods

| Method | Purpose |
|---|---|
| **Black-Scholes analytical delta** | Sensitivity of the put price to the stock price; used to pick the strike |
| **Black-Scholes analytical theta** | Time decay of the option's value per day |
| **Annualised yield** | `(premium / strike) × (365 / DTE) × 100`, so expiries of different lengths can be compared |
| **IV Rank** | `(current IV − min) / (max − min)` over the cached history (pruned to 365 days) |

**What delta does and doesn't tell you.** Under Black-Scholes, a −0.30 put delta is often read as roughly a 30% chance of finishing in the money, so about 70% of expiring worthless. That is a rough, risk-neutral approximation, not a real-world probability of profit. The premium is priced to compensate for the risk, so a high "win rate" is not an edge on its own: an occasional large loss can wipe out many small gains.

**IV Rank caveat.** The rank only covers the readings collected so far. It shows N/A until 30 daily readings exist and becomes a true 52-week IV Rank only after a year of runs.

---

## Sample Output

Output from a run on 20 May 2026, using Yahoo Finance data. IV Rank shows N/A until 30 days of readings are cached.

```
───────────────────────── Wheel Scanner — Cash-Secured Put Candidates ──────────────────────────

╭────────┬─────────┬─────────┬────────────┬─────┬────────┬────────┬─────────┬───────┬─────────┬───────╮
│ Ticker │   Price │  Strike │ Expiry     │ DTE │ Yield% │  Delta │ Theta/d │   IV% │ IV Rank │ Flags │
├────────┼─────────┼─────────┼────────────┼─────┼────────┼────────┼─────────┼───────┼─────────┼───────┤
│ RKLB   │  127.31 │  115.00 │ 2026-06-26 │  36 │   95.0 │ -0.312 │  -0.197 │ 103.1 │     N/A │ —     │
│ AMD    │  414.05 │  380.00 │ 2026-06-26 │  36 │   51.0 │ -0.293 │  -0.385 │  64.7 │     N/A │ —     │
│ HOOD   │   74.16 │   70.00 │ 2026-06-26 │  36 │   50.7 │ -0.331 │  -0.063 │  56.7 │     N/A │ ▼RED  │
│ MSTR   │  164.63 │  150.00 │ 2026-06-26 │  36 │   48.3 │ -0.280 │  -0.150 │  64.5 │     N/A │ —     │
│ COIN   │  193.45 │  175.00 │ 2026-06-26 │  36 │   47.8 │ -0.272 │  -0.177 │  65.9 │     N/A │ —     │
│ PLTR   │  135.26 │  127.00 │ 2026-06-26 │  36 │   35.3 │ -0.300 │  -0.092 │  47.6 │     N/A │ —     │
│ SOFI   │   15.23 │   14.00 │ 2026-06-26 │  36 │   34.8 │ -0.264 │  -0.011 │  51.2 │     N/A │ ▼RED  │
│ TSLA   │  404.11 │  380.00 │ 2026-06-26 │  36 │   31.3 │ -0.289 │  -0.242 │  42.7 │     N/A │ —     │
│ AAPL   │  298.97 │  290.00 │ 2026-06-26 │  36 │   17.4 │ -0.307 │  -0.097 │  23.7 │     N/A │ —     │
╰────────┴─────────┴─────────┴────────────┴─────┴────────┴────────┴─────────┴───────┴─────────┴───────╯

9 candidate(s) found. Sorted by: annualized_yield
```

In the terminal, Yield% is colour-coded green (≥15%) or bold green (≥25%). `▼RED` marks tickers trading below their open. The full run, including the news-check questions, is in [`sample_output/scan.txt`](sample_output/scan.txt).

---

## Tech Stack

| Component | Library / Tool |
|---|---|
| Language | Python 3.11 |
| Market data | `yfinance` (Yahoo Finance) |
| Greeks engine | `py_vollib` (analytical Black-Scholes) |
| Terminal UI | `rich` (colour-coded tables) |
| Configuration | `PyYAML` |
| Data science | `pandas`, `numpy`, `scipy` |
| Tests | `pytest` |

---

## Project Structure

```
wheel-scanner/
├── scanner.py          # entry point — run this
├── config.yaml         # all settings: universe, thresholds, filters
├── .env.example        # environment template (no keys required)
├── requirements.txt
├── tests/              # unit tests for the Greeks, IV Rank and strike selection
└── wheel/
    ├── models.py       # TradeCandidate and ScanConfig dataclasses
    ├── config.py       # load and validate config.yaml
    ├── universe.py     # resolve ticker list by options volume
    ├── market_data.py  # yfinance wrappers with typed returns
    ├── greeks.py       # Black-Scholes maths and rolling IV Rank cache
    ├── scan.py         # pure scan logic (no I/O)
    └── display.py      # rich terminal rendering
```

---

## Setup

```bash
# Clone
git clone https://github.com/adamchoi787/wheel-scanner.git
cd wheel-scanner

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run
python scanner.py
```

All settings are in `config.yaml`, so no code changes are needed. The scanner logs to `scanner.log` and prints results to the terminal.

Run the tests with:

```bash
pip install pytest
pytest
```

**IV Rank note:** the scanner stores one at-the-money IV reading per ticker per day in `data/iv_cache.json`. IV Rank shows `N/A` until 30 daily readings exist.

---

## Customisation

Edit `config.yaml` to change:
- **Universe:** add or remove tickers from the seed list
- **Delta range:** default `−0.25` to `−0.35`; widen it for more candidates
- **Minimum yield:** default `15%`
- **DTE target:** default `45 days`
- **Earnings filter:** set `skip_earnings_in_window: false` to flag these candidates instead of skipping them
- **Risk-free rate:** update `risk_free_rate` to match the current Fed Funds rate

---

## Licence

Released under the [MIT Licence](LICENSE).
