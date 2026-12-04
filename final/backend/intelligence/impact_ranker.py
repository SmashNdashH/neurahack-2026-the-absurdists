import math
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from sklearn.linear_model import Ridge

from ..observability import metrics

_SITE_WEIGHT = {"hospital": 28.0, "clinic": 20.0, "school": 14.0, "other": 8.0}
_FEATURE_NAMES = ["nrw_excess_norm", "critical_site_norm", "population_norm", "sla_urgency_norm"]


def _build_impact_model() -> Ridge:
    """
    Interpretable CPU Ridge regression model calibrated on operational impact features:
    [nrw_mid_kl_day/150, site_weight/40, population/60000, sla_urgency_0_1].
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


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return round(2.0 * r * math.asin(min(1.0, math.sqrt(a))), 2)


def evaluate_impact_ranker(
    dma_master: List[Dict[str, Any]],
    critical_sites: List[Dict[str, Any]],
    temporal_out: Dict[str, Dict[str, Any]],
    hydraulic_out: Dict[str, Dict[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    """
    Role 4: Operational Impact & Critical-Site Priority Ranker (sklearn Ridge + factor attributions).
    """
    t0 = time.perf_counter()
    sites_by_dma: Dict[str, List[Dict[str, Any]]] = {}
    for s in critical_sites:
        sites_by_dma.setdefault(s["dma_id"], []).append(s)

    coefs = _IMPACT_MODEL.coef_
    intercept = float(_IMPACT_MODEL.intercept_)
    weights_dict = {name: round(float(w), 2) for name, w in zip(_FEATURE_NAMES, coefs)}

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

        f_vec = np.array([min(1.2, nrw_mid / 150.0), site_pts / 40.0, min(1.2, pop / 60000.0), sla_urgency], dtype=float)
        score = float(np.clip(_IMPACT_MODEL.predict(f_vec.reshape(1, -1))[0], 5.0, 99.0))
        contributions = {
            name: round(float(f_val * w_val), 2)
            for name, f_val, w_val in zip(_FEATURE_NAMES, f_vec, coefs)
        }
        contributions["intercept"] = round(intercept, 2)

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
                "ridge_feature_weights": weights_dict,
                "factor_contributions": contributions,
                "model_type": "sklearn.Ridge(alpha=0.15) + scipy.optimize.milp",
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


def _crew_compatibility_bonus(crew_type: str, pattern: str) -> float:
    if crew_type == "acoustic_survey" and pattern in ("physical_leak_onset", "combined_leak_and_heat_surge"):
        return 10.0
    if crew_type == "pressure_survey" and pattern in ("stale_sensor_degraded", "physical_leak_onset"):
        return 6.0
    if crew_type == "excavation_repair":
        return 4.0
    return 0.0


def allocate_crews(
    ranked_items: List[Dict[str, Any]],
    crews: List[Dict[str, Any]],
    dma_master: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Constrained Binary Integer Linear Programming (MILP) crew dispatch recommender using
    `scipy.optimize.milp` (HiGHS solver).
    Maximizes:
      sum_{c, d} x_{c, d} * (priority_score_d + 0.15 * nrw_mid_d + compat_bonus_{c, d} - 0.65 * travel_km_{c, d})
    Subject to:
      - Crew shift capacity: sum_d x_{c, d} <= max_jobs_per_shift_c
      - At most one crew per DMA: sum_c x_{c, d} <= 1
      - Safety policy exclusions: never auto-assigns billing artifacts, report-only conflicts, or normal DMAs.
    """
    t0 = time.perf_counter()
    available = [dict(c, allocated_jobs=0) for c in crews if c["status"] == "available"]
    busy = [c["crew_id"] for c in crews if c["status"] == "busy"]
    off_shift = [c["crew_id"] for c in crews if c["status"] == "off_shift"]

    # Build zone centroid lookup for true Haversine crew travel distance
    zone_coords: Dict[str, List[Tuple[float, float]]] = {}
    source_dmas = dma_master if dma_master else ranked_items
    for d in source_dmas:
        zc = d.get("zone_code")
        lat, lon = d.get("centroid_lat"), d.get("centroid_lon")
        if zc and lat is not None and lon is not None:
            zone_coords.setdefault(zc, []).append((float(lat), float(lon)))
    zone_centroid: Dict[str, Tuple[float, float]] = {
        zc: (
            float(np.mean([p[0] for p in pts])),
            float(np.mean([p[1] for p in pts])),
        )
        for zc, pts in zone_coords.items()
    }

    eligible_items: List[Dict[str, Any]] = []
    policy_excluded_count = 0

    for item in ranked_items:
        pattern = item["pattern_type"]
        conflict = item["conflict_detected"]
        score = item["priority_score"]

        if pattern == "billing_batch_artifact":
            policy_excluded_count += 1
            item["crew_allocation"] = {
                "status": "monitor_only",
                "assigned_crew_id": None,
                "slot_label": "No field crew (billing/meter audit)",
                "next_step": "Meter/billing audit team - verify batch readings before any field action",
                "travel_km": None,
                "milp_utility": 0.0,
            }
            continue

        if pattern == "report_driven_suspicion" or (conflict and pattern != "combined_leak_and_heat_surge"):
            policy_excluded_count += 1
            item["crew_allocation"] = {
                "status": "verification_first",
                "assigned_crew_id": None,
                "slot_label": "Hold crew - verify reports first",
                "next_step": "Verification-first: callback reporters & spot-check local valve/gauge before dispatching crew",
                "travel_km": None,
                "milp_utility": 0.0,
            }
            continue

        if pattern in ("normal", "normalized", "heat_demand_surge") and score < 40.0:
            policy_excluded_count += 1
            item["crew_allocation"] = {
                "status": "monitor_only",
                "assigned_crew_id": None,
                "slot_label": "Routine monitoring",
                "next_step": "Continue automated telemetry monitoring; no crew dispatch needed",
                "travel_km": None,
                "milp_utility": 0.0,
            }
            continue

        eligible_items.append(item)

    n_c = len(available)
    n_d = len(eligible_items)
    total_cap = sum(int(c.get("max_jobs_per_shift") or 2) for c in available)

    assignment_map: Dict[str, Tuple[int, float, float]] = {}  # dma_id -> (crew_idx, utility, travel_km)
    solver_status = "NO_ELIGIBLE_DEMAND" if n_d == 0 else "NO_AVAILABLE_CREWS"
    objective_value = 0.0
    total_nrw_relief = 0.0
    total_travel_km = 0.0

    if n_c > 0 and n_d > 0:
        num_vars = n_c * n_d
        utilities = np.zeros((n_c, n_d), dtype=float)
        distances = np.zeros((n_c, n_d), dtype=float)

        for ci, crew in enumerate(available):
            base_zone = crew.get("base_zone_code") or "GUL"
            c_lat, c_lon = zone_centroid.get(base_zone, (23.7563, 90.3689))
            for di, item in enumerate(eligible_items):
                d_lat = float(item.get("centroid_lat") or 23.7563)
                d_lon = float(item.get("centroid_lon") or 90.3689)
                dist_km = _haversine_km(c_lat, c_lon, d_lat, d_lon)
                distances[ci, di] = dist_km
                nrw_mid = float(item["role_scores"]["impact_ranker"].get("signals", {}).get("nrw_mid_kl_day", 0.0))
                compat = _crew_compatibility_bonus(crew.get("crew_type", ""), item["pattern_type"])
                # Utility strictly prioritizes high priority_score & NRW relief while penalizing unnecessary travel
                u = float(item["priority_score"]) + 0.15 * nrw_mid + compat - 0.65 * dist_km
                utilities[ci, di] = round(max(1.0, u), 3)

        # Objective: minimize -utility^T x
        c_vec = -utilities.reshape(num_vars)
        integrality = np.ones(num_vars, dtype=int)
        bounds = Bounds(lb=np.zeros(num_vars), ub=np.ones(num_vars))

        # Constraint rows: (1) crew capacity rows, (2) single-crew-per-DMA rows
        A_rows = []
        ub_rows = []
        for ci, crew in enumerate(available):
            row = np.zeros(num_vars, dtype=float)
            row[ci * n_d : (ci + 1) * n_d] = 1.0
            A_rows.append(row)
            ub_rows.append(float(int(crew.get("max_jobs_per_shift") or 2)))
        for di in range(n_d):
            row = np.zeros(num_vars, dtype=float)
            for ci in range(n_c):
                row[ci * n_d + di] = 1.0
            A_rows.append(row)
            ub_rows.append(1.0)

        constraints = LinearConstraint(np.vstack(A_rows), lb=np.zeros(len(ub_rows)), ub=np.array(ub_rows))
        res = milp(c=c_vec, integrality=integrality, bounds=bounds, constraints=constraints)

        if res.success and res.x is not None:
            solver_status = "OPTIMAL"
            x_mat = np.rint(res.x).reshape((n_c, n_d))
            for di, item in enumerate(eligible_items):
                assigned_crews = np.where(x_mat[:, di] > 0.5)[0]
                if len(assigned_crews) > 0:
                    ci = int(assigned_crews[0])
                    u_val = float(utilities[ci, di])
                    d_km = float(distances[ci, di])
                    assignment_map[item["dma_id"]] = (ci, u_val, d_km)
                    objective_value += u_val
                    total_travel_km += d_km
                    total_nrw_relief += float(
                        item["role_scores"]["impact_ranker"].get("signals", {}).get("nrw_mid_kl_day", 0.0)
                    )
        else:
            solver_status = f"FALLBACK_GREEDY({res.message})"
            for di, item in enumerate(eligible_items):
                for ci, crew in enumerate(available):
                    if crew["allocated_jobs"] < int(crew.get("max_jobs_per_shift") or 2):
                        assignment_map[item["dma_id"]] = (ci, float(utilities[ci, di]), float(distances[ci, di]))
                        break

    # Materialize slot assignments in rank order so Slot 1/2 matches Rank #1, Slot 2/2 matches Rank #2
    for item in eligible_items:
        dma_id = item["dma_id"]
        if dma_id in assignment_map:
            ci, u_val, dist_km = assignment_map[dma_id]
            crew = available[ci]
            crew["allocated_jobs"] += 1
            slot_num = crew["allocated_jobs"]
            max_slots = int(crew.get("max_jobs_per_shift") or 2)
            if item["degraded_mode"] or item["review_required"]:
                item["crew_allocation"] = {
                    "status": "verification_first",
                    "assigned_crew_id": crew["crew_id"],
                    "slot_label": f"Tentative {crew['crew_id']} Slot {slot_num}/{max_slots} (Pending Human Review)",
                    "next_step": "Human review required first (stale/degraded feed) -> confirm acoustic survey dispatch",
                    "travel_km": dist_km,
                    "milp_utility": round(u_val, 2),
                }
            else:
                item["crew_allocation"] = {
                    "status": "recommended_dispatch",
                    "assigned_crew_id": crew["crew_id"],
                    "slot_label": f"{crew['crew_id']} Slot {slot_num}/{max_slots} ({crew['crew_type'].replace('_', ' ').title()}, {dist_km} km)",
                    "next_step": "Acoustic crew - verify leak location before excavation",
                    "travel_km": dist_km,
                    "milp_utility": round(u_val, 2),
                }
        else:
            item["crew_allocation"] = {
                "status": "queued_next_shift",
                "assigned_crew_id": None,
                "slot_label": f"Queued - Night crew capacity full ({total_cap}/{total_cap} slots allocated by MILP)",
                "next_step": "Queue for next shift (CREW-D1/D2 day shift) unless coordinator escalates",
                "travel_km": None,
                "milp_utility": 0.0,
            }

    solve_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "available_now": available,
        "busy_now": busy,
        "off_shift": off_shift,
        "optimization": {
            "solver": "scipy.optimize.milp (HiGHS)",
            "status": solver_status,
            "objective_value": round(objective_value, 2),
            "total_expected_nrw_relief_kl_day": round(total_nrw_relief, 1),
            "total_travel_km": round(total_travel_km, 2),
            "solve_time_ms": solve_ms,
            "available_crew_capacity": total_cap,
            "assigned_slots": len(assignment_map),
            "eligible_candidates": n_d,
            "policy_excluded_dmas": policy_excluded_count,
        },
    }
