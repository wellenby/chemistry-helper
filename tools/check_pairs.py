#!/usr/bin/env python3
"""Check all unordered analytical stock pairs at fixed dilution and temperature."""

from __future__ import annotations

import argparse
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chemistry.optics import tone
from chemistry.stocks import STOCK_MAP
from chemistry.thermo import _response
from chemistry.worker import Engine, calculate


def sweep(concentration, temperature):
    profiles = {tuple(sorted(s.components.items())): s.key for s in STOCK_MAP.values()}
    stats = Counter()
    engine = Engine()
    try:
        for a, b in itertools.combinations_with_replacement(profiles.values(), 2):
            args = (
                a,
                0 if a == "water" else concentration,
                25,
                b,
                0 if b == "water" else concentration,
                25,
                temperature,
            )
            try:
                result, _ = calculate(engine, args, False)
                _response(json.dumps([result, []], allow_nan=False), args, False)
                if abs(result["residual"]) > 1e-8:
                    raise ArithmeticError("Unexpected charge imbalance")
                for solution in (*result["feed"], result):
                    tone(solution["totals"], solution["species"])
                stats["phase separation"] += bool(result["phases"])
                stats["warnings"] += result["warnings"]
                stats["solved"] += 1
            except Exception as exc:
                raise RuntimeError(f"Failed on {a} + {b}") from exc
    finally:
        engine.close()
    print(f"{concentration} mol/L, {temperature} °C", dict(stats), flush=True)
    if stats["solved"] != len(profiles) * (len(profiles) + 1) // 2:
        raise RuntimeError("Pair count mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extended", action="store_true", help="Also test both temperature limits")
    options = parser.parse_args()
    sweep(0.001, 25)
    if options.extended:
        sweep(0.1, 5)
        sweep(0.1, 80)
