import sys
from pathlib import Path

import yaml

from .models import ScanConfig

_CONFIG_PATH = Path(__file__).parent.parent / "config.yaml"


def load() -> ScanConfig:
    if not _CONFIG_PATH.exists():
        sys.exit(f"config.yaml not found at {_CONFIG_PATH}")

    with _CONFIG_PATH.open() as f:
        raw = yaml.safe_load(f)

    try:
        scan = raw["scan"]
        filters = raw["filters"]
        universe = raw["universe"]
        risk = raw["risk"]
        output = raw["output"]

        return ScanConfig(
            tickers=universe["tickers"],
            min_options_volume=filters.get("min_options_volume", 500),
            target_dte=scan["target_dte"],
            dte_window=scan["dte_window"],
            delta_min=scan["delta_min"],
            delta_max=scan["delta_max"],
            min_annualized_yield=scan["min_annualized_yield"],
            min_open_interest=scan.get("min_open_interest", 100),
            skip_earnings_in_window=filters.get("skip_earnings_in_window", True),
            risk_free_rate=risk["risk_free_rate"],
            sort_by=output.get("sort_by", "annualized_yield"),
            show_research_prompts=output.get("show_research_prompts", True),
        )
    except KeyError as e:
        sys.exit(f"config.yaml is missing required key: {e}")
