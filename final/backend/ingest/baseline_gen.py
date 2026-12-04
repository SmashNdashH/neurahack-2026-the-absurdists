import hashlib
import math
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

import numpy as np

from ..config import BASELINE_EXTENSION_DAYS, BASELINE_SEED


def generate_extended_baseline(
    starter_metrics: List[Dict[str, Any]],
    days: int = BASELINE_EXTENSION_DAYS,
    seed: int = BASELINE_SEED,
) -> List[Dict[str, Any]]:
    """
    Extends each DMA's starter history backwards by `days` daily rows so temporal
    models (CUSUM, rolling median/MAD, IsolationForest) have a full 28-day baseline.

    Design invariants (Section 12 & Data_Pack/README.md):
    1. Starter rows are NEVER altered; generated rows end strictly 1 day before each
       DMA's earliest starter observation.
    2. Anchor values come strictly from each DMA's earliest starter row (never future
       leak/artifact rows and never reading `ground_truth_tag`).
    3. Generated rows preserve physical invariants:
       - smooth weekly seasonality (+/- 1.5% Friday/Saturday Dhaka utility cycle)
       - small bounded Gaussian jitter (~1.2%)
       - positive steady apparent loss (inflow_kl - metered_consumption_kl)
       - night_flow_kl_h strictly < inflow_kl / 24.0
    4. Every generated row is explicitly labeled `is_synthetic_baseline = 1` and
       `source_tag = 'synthetic_baseline'`.
    """
    by_dma: Dict[str, List[Dict[str, Any]]] = {}
    for row in starter_metrics:
        by_dma.setdefault(row["dma_id"], []).append(row)

    generated: List[Dict[str, Any]] = []
    for dma_id, rows in sorted(by_dma.items()):
        rows_sorted = sorted(rows, key=lambda r: r["ts"])
        anchor = rows_sorted[0]
        anchor_dt = datetime.fromisoformat(anchor["ts"].replace("Z", "+00:00")).astimezone(timezone.utc)

        base_metered = float(anchor["metered_consumption_kl"])
        base_night = float(anchor["night_flow_kl_h"])
        base_inflow = float(anchor["inflow_kl"])
        base_loss = max(2.0, base_inflow - base_metered)

        # Deterministic per-DMA RNG derived from global seed + dma_id
        digest = int(hashlib.sha256(f"{seed}:{dma_id}".encode("utf-8")).hexdigest()[:8], 16)
        rng = np.random.default_rng(digest)

        for offset in range(days, 0, -1):
            day_dt = anchor_dt - timedelta(days=offset)
            # Mild weekly periodicity (Fri/Sat in Bangladesh = weekday 4, 5)
            weekday = day_dt.weekday()
            weekly_factor = 1.0 + (0.014 if weekday in (4, 5) else -0.004)
            harmonic = 0.008 * math.sin(2.0 * math.pi * offset / 7.0)

            metered = round(base_metered * (weekly_factor + harmonic + rng.normal(0.0, 0.011)), 2)
            metered = max(10.0, metered)

            loss = round(max(2.0, base_loss * (1.0 + rng.normal(0.0, 0.06))), 2)
            inflow = round(metered + loss, 2)

            night_flow = round(base_night * (1.0 + 0.005 * math.cos(2.0 * math.pi * offset / 7.0) + rng.normal(0.0, 0.015)), 2)
            # Enforce README invariant: night_flow_kl_h < inflow_kl / 24
            max_allowed_nf = round((inflow / 24.0) - 0.2, 2)
            night_flow = max(0.5, min(night_flow, max_allowed_nf))

            generated.append(
                {
                    "dma_id": dma_id,
                    "ts": day_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "metered_consumption_kl": metered,
                    "night_flow_kl_h": night_flow,
                    "inflow_kl": inflow,
                    "data_quality_flags": ["ok"],
                    "ground_truth_tag": None,
                    "is_synthetic_baseline": 1,
                    "source_tag": "synthetic_baseline",
                }
            )
    return generated
