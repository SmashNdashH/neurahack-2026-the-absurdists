import time
from typing import Any, Dict, List

import numpy as np
from sklearn.linear_model import Ridge

from ..observability import metrics

_SITE_WEIGHT = {"hospital": 28.0, "clinic": 20.0, "school": 14.0, "other": 8.0}


def _build_impact_model() -> Ridge:
    """
    Lightweight interpretable CPU Ridge regression model calibrated on operational impact
    features: [nrw_mid_kl_day/150, site_weight/40, population/60000, sla_urgency_0_1].
    Never uses dataset ground_truth_tag.
    """
    X_cal = np.array(
        [
            [0.0, 0.0, 0.2, 0.0],
            [0.0, 0.5, 0.5, 0.2],
            [0.2, 0.4, 0.6, 0.4],
            [0.4, 0.85, 0.7, 0.75],
            [0.9, 0.35, 0.9, 0.55],
            [1.0, 1.0, 1.0, 1.0],
            [0.0, 0.7, 0.8, 0.6],
            [0.6, 0.2, 0.5, 0.3],
        ],
        dtype=float,
    )
    y_cal = np.array([8.0, 28.0, 46.0, 78.0, 84.0, 98.0, 42.0, 62.0], dtype=float)
    model = Ridge(alpha=0.15)
    model.fit(X_cal, y_cal)
    return model


_IMPACT_MODEL = _build_impact_model()


def evaluate_impact_ranker(
    dma_master: List[Dict[str, Any]],
    critical_sites: List[Dict[str, Any]],
    temporal_out: Dict[str, Dict[str, Any]],
    hydraulic_out: Dict[str, Dict[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    """
    Role 4: Operational Impact & Critical-Site Priority Ranker (sklearn Ridge + explicit factor breakdown).
    """
    t0 = time.perf_counter()
    sites_by_dma: Dict[str, List[Dict[str, Any]]] = {}
    for s in critical_sites:
        sites_by_dma.setdefault(s["dma_id"], []).append(s)

    results: Dict[str, Dict[str, Any]] = {}
    for dma in dma_master:
        dma_id = dma["dma_id"]
        sites = sites_by_dma.get(dma_id, [])
        site_pts = min(40.0, sum(_SITE_WEIGHT.get(s["site_type"], 6.0) for s in sites))

        t_sig = temporal_out.get(dma_id, {}).get("signals", {})
        h_sig = hydraulic_out.get(dma_id, {}).get("signals", {})

        nrw_low = float(t_sig.get("nrw_excess_low_kl_day", 0.0))
        nrw_high = float(t_sig.get("nrw_excess_high_kl_day", 0.0))
        nrw_mid = 0.5 * (nrw_low + nrw_high)

        pop = int(dma.get("population_est") or 0)
        sla_rem = h_sig.get("min_sla_hours_remaining")
        sla_urgency = max(0.0, min(1.0, (96.0 - float(sla_rem)) / 96.0)) if sla_rem is not None else 0.0

        features = np.array([[min(1.2, nrw_mid / 150.0), site_pts / 40.0, min(1.2, pop / 60000.0), sla_urgency]])
        score = float(np.clip(_IMPACT_MODEL.predict(features)[0], 5.0, 99.0))

        nrw_band = f"{nrw_low:.0f}-{nrw_high:.0f} kL/day" if nrw_high >= 5.0 else "0-5 kL/day (within baseline)"
        site_labels = [f"{s['name']} ({s['site_type']})" for s in sites]
        site_text = ", ".join(site_labels) if site_labels else "No registered critical sites"

        results[dma_id] = {
            "score": round(score, 1),
            "available": True,
            "summary": f"NRW band {nrw_band}; {len(sites)} critical site(s); pop {pop:,}",
            "signals": {
                "nrw_band_kl_day": nrw_band,
                "nrw_mid_kl_day": round(nrw_mid, 1),
                "critical_sites_score": round(site_pts, 1),
                "critical_sites": sites,
                "critical_sites_text": site_text,
                "population_est": pop,
                "sla_urgency_norm": round(sla_urgency, 2),
                "model_type": "sklearn.Ridge(alpha=0.15)",
            },
        }

    metrics.record_role_latency("impact_ranker", (time.perf_counter() - t0) * 1000.0)
    return results


def fallback_deterministic_score(
    dma: Dict[str, Any],
    latest_metric: Dict[str, Any] | None,
    open_wo_count: int,
    raw_report_count: int,
    critical_site_count: int,
) -> float:
    """
    Ultra-simple deterministic Fallback Ranker used ONLY when primary ML/intelligence
    services are simulated unavailable (Section 10 Resilience demo).
    """
    score = 15.0
    if latest_metric:
        loss = float(latest_metric["inflow_kl"]) - float(latest_metric["metered_consumption_kl"])
        if loss > 25.0:
            score += min(45.0, loss * 0.30)
        elif loss < 0.0:
            score -= 5.0
    score += min(15.0, open_wo_count * 12.0)
    score += min(12.0, raw_report_count * 2.0)
    score += min(10.0, critical_site_count * 5.0)
    return round(max(5.0, min(92.0, score)), 1)


def allocate_crews(ranked_items: List[Dict[str, Any]], crews: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Assigns recommended crew dispatch slots strictly respecting `crews.csv` shift availability
    and `max_jobs_per_shift`. Never auto-dispatches degraded/verification-only/artifact items.
    """
    available = [dict(c, allocated_jobs=0) for c in crews if c["status"] == "available"]
    busy = [c["crew_id"] for c in crews if c["status"] == "busy"]
    off_shift = [c["crew_id"] for c in crews if c["status"] == "off_shift"]

    for item in ranked_items:
        pattern = item["pattern_type"]
        degraded = item["degraded_mode"]
        conflict = item["conflict_detected"]
        score = item["priority_score"]

        if pattern == "billing_batch_artifact":
            item["crew_allocation"] = {
                "status": "monitor_only",
                "assigned_crew_id": None,
                "slot_label": "No field crew (billing/meter audit)",
                "next_step": "Meter/billing audit team - verify batch readings before any field action",
            }
            continue

        if pattern == "report_driven_suspicion" or (conflict and pattern != "combined_leak_and_heat_surge"):
            item["crew_allocation"] = {
                "status": "verification_first",
                "assigned_crew_id": None,
                "slot_label": "Hold crew - verify reports first",
                "next_step": "Verification-first: callback reporters & spot-check local valve/gauge before dispatching crew",
            }
            continue

        if pattern in ("normal", "normalized", "heat_demand_surge") and score < 40.0:
            item["crew_allocation"] = {
                "status": "monitor_only",
                "assigned_crew_id": None,
                "slot_label": "Routine monitoring",
                "next_step": "Continue automated telemetry monitoring; no crew dispatch needed",
            }
            continue

        # Eligible physical loss or high-priority investigation candidate
        allocated = None
        for crew in available:
            if crew["allocated_jobs"] < int(crew.get("max_jobs_per_shift") or 2):
                crew["allocated_jobs"] += 1
                allocated = crew
                break

        if allocated:
            slot_num = allocated["allocated_jobs"]
            max_slots = int(allocated.get("max_jobs_per_shift") or 2)
            if degraded or item["review_required"]:
                item["crew_allocation"] = {
                    "status": "verification_first",
                    "assigned_crew_id": allocated["crew_id"],
                    "slot_label": f"Tentative {allocated['crew_id']} Slot {slot_num}/{max_slots} (Pending Human Review)",
                    "next_step": "Human review required first (stale/degraded feed) -> confirm acoustic survey dispatch",
                }
            else:
                item["crew_allocation"] = {
                    "status": "recommended_dispatch",
                    "assigned_crew_id": allocated["crew_id"],
                    "slot_label": f"{allocated['crew_id']} Slot {slot_num}/{max_slots} ({allocated['crew_type'].replace('_', ' ').title()})",
                    "next_step": "Acoustic crew - verify leak location before excavation",
                }
        else:
            item["crew_allocation"] = {
                "status": "queued_next_shift",
                "assigned_crew_id": None,
                "slot_label": "Queued - Night crew capacity full (1/1 available crew full)",
                "next_step": "Queue for next shift (CREW-D1/D2 day shift) unless coordinator escalates",
            }

    return {
        "available_now": available,
        "busy_now": busy,
        "off_shift": off_shift,
    }
