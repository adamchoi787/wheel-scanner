#!/usr/bin/env python3
"""
Wheel Scanner — entry point.
Usage: python scanner.py
All settings are controlled via config.yaml.
"""
import logging
import sys

from wheel import config, display, scan, universe
from wheel.greeks import IVRankCache


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
        datefmt="%H:%M:%S",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("scanner.log", mode="a"),
        ],
    )

    cfg = config.load()
    iv_cache = IVRankCache()

    tickers = universe.resolve(cfg.tickers, cfg.min_options_volume)
    if not tickers:
        logging.getLogger(__name__).error("No tickers passed the universe filter. Exiting.")
        sys.exit(1)

    candidates = scan.scan_all(tickers, cfg, iv_cache)
    iv_cache.save()

    display.render_results(candidates, cfg)


if __name__ == "__main__":
    main()
