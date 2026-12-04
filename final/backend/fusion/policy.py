import copy
import json
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.stats import kendalltau

from ..config import DB_PATH, DEFAULT_AS_OF_TS, MODEL_VERSION, POLICY_VERSION
from ..db import fetch_all, get_active_scenarios, get_state, get_state_version
from ..intelligence.citizen_nlp import evaluate_citizen_nlp
from ..intelligence.explainer import build_bilingual_explanation
from ..intelligence.hydraulic_stress import evaluate_hydraulic_stress
from ..intelligence.impact_ranker import (
    allocate_crews,
    evaluate_impact_ranker,
    fallback_deterministic_score,
)
from ..intelligence.temporal_nrw import evaluate_temporal_nrw
from ..observability import metrics
from ..resilience import resilience

BASE_WEIGHTS = {
    "temporal_nrw": 0.36,
    "hydraulic_stress": 0.24,
    "citizen_nlp": 0.16,
    "impact_ranker": 0.24,
}

ROLE_LABELS = {
    "temporal_nrw": "Temporal NRW Drift",
    "hydraulic_stress": "Hydraulic & SLA Stress",
    "citizen_nlp": "Citizen Report Cluster",
    "impact_ranker": "Impact & Critical Sites",
}


_QUEUE_CACHE_LOCK = threading.Lock()
_QUEUE_CACHE: Dict[Tuple[Any, ...], Dict[str, Any]] = {}


def compute_fused_queue(
    db_path: Path = DB_PATH,
    force_fresh: bool = False,
    override_disabled_roles: Optional[set] = None,
    override_weights: Optional[Dict[str, float]] = None,
    extra_night_crews: int = 0,
    record_metrics: bool = True,
) -> Dict[str, Any]:
    """
    Dedicated Fusion Policy Layer:
      1. Runs all 4 enabled intelligence roles (handling disabled roles gracefully).
      2. Resolves cross-role conflicts (e.g., Scenario B report burst vs flat SCADA,
         Scenario A billing artifact, Scenario D multi-cause heat + leak).
      3. Enforces per-DMA degraded mode on stale/offline feeds (Scenario C).
      4. Falls back cleanly to deterministic Fallback Ranker when model_service_down=True
         or serves last known cached snapshot when db_read_only_snapshot=True.
      5. Uses mutation-versioned caching (invalidated on every ingest, replay, case edit,
         or resilience fault change) with `force_fresh=True` bypass for cold recompute benchmarks.
      6. Supports read-only shadow simulation (`override_weights`, `extra_night_crews`,
         `override_disabled_roles`) without mutating live DB, cache, or Prometheus counters.
    """
    is_shadow = (
        (override_disabled_roles is not None)
        or (override_weights is not None)
        or (extra_night_crews > 0)
    )
    faults = resilience.get_state()

    # Degraded DB read-only snapshot mode (Section 10)
    if faults["db_read_only_snapshot"] and not is_shadow:
        snap = resilience.get_snapshot()
        if snap is not None:
            snap["degraded_db_snapshot"] = True
            snap["global_ingest_status"] = "degraded"
            snap_ts = str(snap.get("generated_at") or utc_now_iso())
            caveat_en = f"DB/cache read-only snapshot active (cached ranking from {snap_ts}; verify live state)"
            caveat_bn = f"সতর্কতা: ডেটাবেস রিড-অনলি স্ন্যাপশট মোড চালু ({snap_ts} সময়ের ক্যাশড র‍্যাঙ্কিং); মাঠ পর্যায়ে পাঠানোর আগে লাইভ ডেটা যাচাই করুন।"
            for item in snap["items"]:
                item["review_required"] = True
                item["degraded_mode"] = True
                if item.get("confidence_label") == "high":
                    item["confidence_label"] = "medium"
                item["confidence_score"] = min(float(item.get("confidence_score", 0.5)), 0.65)
                if not any("read-only snapshot" in str(c).lower() for c in item["caveats"]):
                    item["caveats"].append(caveat_en)
                if item.get("alert_en"):
                    item["alert_en"] = item["alert_en"].replace(
                        "All primary telemetry feeds live", caveat_en
                    )
                    if "read-only snapshot" not in item["alert_en"].lower():
                        item["alert_en"] = f"{item['alert_en']}\nSnapshot Notice: {caveat_en}"
                if item.get("alert_bn") and "রিড-অনলি স্ন্যাপশট" not in item["alert_bn"]:
                    item["alert_bn"] = f"{item['alert_bn']} {caveat_bn}"
            return snap

    cache_k = (str(db_path), get_state_version(), resilience.cache_key())
    if not force_fresh and not is_shadow:
        with _QUEUE_CACHE_LOCK:
            cached = _QUEUE_CACHE.get(cache_k)
            if cached is not None:
                return copy.deepcopy(cached)

    dma_master = fetch_all("SELECT * FROM dma_master ORDER BY dma_id", db_path=db_path)
    all_metrics = fetch_all("SELECT * FROM dma_metrics ORDER BY dma_id, ts, id", db_path=db_path)
    pressure_events = fetch_all("SELECT * FROM pressure_events", db_path=db_path)
    sensor_statuses = fetch_all("SELECT * FROM sensor_status", db_path=db_path)
    work_orders = fetch_all("SELECT * FROM work_orders", db_path=db_path)
    reports = fetch_all("SELECT * FROM citizen_reports", db_path=db_path)
    critical_sites = fetch_all("SELECT * FROM critical_sites", db_path=db_path)
    crews = fetch_all("SELECT * FROM crews", db_path=db_path)
    if extra_night_crews > 0:
        sim_bases = ["MDP", "DHN", "JTR"]
        for k in range(min(3, int(extra_night_crews))):
            crews.append(
                {
                    "crew_id": f"CREW-SIM-{k + 1}",
                    "crew_name": f"Simulated Night Acoustic Crew {k + 1}",
                    "crew_type": "acoustic_survey",
                    "assignee_role": "crew_lead_night",
                    "shift": "night",
                    "status": "available",
                    "base_zone_code": sim_bases[k % len(sim_bases)],
                    "max_jobs_per_shift": 2,
                }
            )
    gazetteer = fetch_all("SELECT * FROM landmark_gazetteer", db_path=db_path)

    global_ingest_status = get_state("global_ingest_status", "ok", db_path=db_path)
    active_scenarios = get_active_scenarios(db_path=db_path)
    as_of_ts = get_state("as_of_ts", DEFAULT_AS_OF_TS, db_path=db_path)

    disabled_roles = (
        set(override_disabled_roles)
        if override_disabled_roles is not None
        else (set() if is_shadow else set(faults["disabled_roles"]))
    )
    use_fallback = False if is_shadow else bool(faults["model_service_down"])

    # Execute intelligence roles unless simulated down
    if use_fallback:
        temporal_out = {}
        hydraulic_out = {}
        nlp_bundle = {"per_dma": {}, "unresolved_reports": []}
        impact_out = {}
    else:
        temporal_out = (
            evaluate_temporal_nrw(dma_master, all_metrics)
            if "temporal_nrw" not in disabled_roles
            else {}
        )
        hydraulic_out = (
            evaluate_hydraulic_stress(
                dma_master, pressure_events, sensor_statuses, work_orders, as_of_ts, all_metrics=all_metrics
            )
            if "hydraulic_stress" not in disabled_roles
            else {}
        )
        nlp_bundle = (
            evaluate_citizen_nlp(dma_master, reports, gazetteer)
            if "citizen_nlp" not in disabled_roles
            else {"per_dma": {}, "unresolved_reports": []}
        )
        impact_out = (
            evaluate_impact_ranker(dma_master, critical_sites, temporal_out, hydraulic_out)
            if "impact_ranker" not in disabled_roles
            else {}
        )

    citizen_out = nlp_bundle["per_dma"]
    unresolved_reports = nlp_bundle["unresolved_reports"]

    # Index helper lookups for fallback & metadata
    latest_metric_by_dma: Dict[str, Dict[str, Any]] = {}
    for m in all_metrics:
        latest_metric_by_dma[m["dma_id"]] = m
    sites_by_dma: Dict[str, List[Dict[str, Any]]] = {}
    for s in critical_sites:
        sites_by_dma.setdefault(s["dma_id"], []).append(s)
    wos_by_dma: Dict[str, List[Dict[str, Any]]] = {}
    for w in work_orders:
        wos_by_dma.setdefault(w["dma_id"], []).append(w)
    sensors_by_dma: Dict[str, Dict[str, Any]] = {s["dma_id"]: s for s in sensor_statuses}
    raw_reports_by_dma: Dict[str, int] = {}
    for r in reports:
        if r.get("dma_id_hint"):
            raw_reports_by_dma[r["dma_id_hint"]] = raw_reports_by_dma.get(r["dma_id_hint"], 0) + 1

    configured_weights = dict(BASE_WEIGHTS)
    if override_weights:
        for role_k in BASE_WEIGHTS:
            if role_k in override_weights and override_weights[role_k] is not None:
                configured_weights[role_k] = max(0.0, float(override_weights[role_k]))
        if sum(configured_weights.values()) <= 0.0:
            configured_weights = dict(BASE_WEIGHTS)

    active_weight_sum = sum(w for role, w in configured_weights.items() if role not in disabled_roles) or 1.0

    items: List[Dict[str, Any]] = []
    conflict_count = 0
    degraded_count = 0

    for dma in dma_master:
        dma_id = dma["dma_id"]
        latest_m = latest_metric_by_dma.get(dma_id)
        dq_flags = (
            json.loads(latest_m["data_quality_flags"])
            if latest_m and isinstance(latest_m["data_quality_flags"], str)
            else (latest_m["data_quality_flags"] if latest_m else ["ok"])
        )
        overlay_ts = latest_m.get("overlay_ts") if latest_m else None
        latest_obs_ts = latest_m["ts"] if latest_m else as_of_ts

        # Build role_scores dictionary with explicit unavailable placeholders if a role is down
        def _role_entry(role_name: str, data_map: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
            if use_fallback or role_name in disabled_roles or dma_id not in data_map:
                reason = "Model service unavailable (fallback active)" if use_fallback else f"Role '{role_name}' simulated down"
                return {"score": 0.0, "available": False, "summary": reason, "signals": {}}
            return data_map[dma_id]

        r_temp = _role_entry("temporal_nrw", temporal_out)
        r_hyd = _role_entry("hydraulic_stress", hydraulic_out)
        r_nlp = _role_entry("citizen_nlp", citizen_out)
        r_imp = _role_entry("impact_ranker", impact_out)
        role_scores = {
            "temporal_nrw": r_temp,
            "hydraulic_stress": r_hyd,
            "citizen_nlp": r_nlp,
            "impact_ranker": r_imp,
        }

        # Determine sensor health & staleness even if hydraulic_stress is disabled
        sensor_row = sensors_by_dma.get(dma_id)
        sensor_status = r_hyd["signals"].get("sensor_status") if r_hyd["available"] else (
            sensor_row["feed_status"] if sensor_row else "live"
        )
        sensor_last_live = r_hyd["signals"].get("sensor_last_live_at") if r_hyd["available"] else (
            sensor_row["last_live_at"] if sensor_row else as_of_ts
        )
        staleness_min = int(r_hyd["signals"].get("staleness_minutes", 0))
        if not r_hyd["available"] and sensor_status in ("stale", "offline") and sensor_row:
            from datetime import datetime, timezone
            dt1 = datetime.fromisoformat(as_of_ts.replace("Z", "+00:00")).astimezone(timezone.utc)
            dt2 = datetime.fromisoformat(sensor_last_live.replace("Z", "+00:00")).astimezone(timezone.utc)
            staleness_min = int(max(0.0, (dt1 - dt2).total_seconds() / 60.0))

        degraded_mode = (sensor_status in ("stale", "offline")) or ("stale" in dq_flags) or ("estimated" in dq_flags)
        if degraded_mode:
            degraded_count += 1

        caveats: List[str] = []
        conflict_detected = False
        conflict_summary = None
        review_required = False

        if use_fallback:
            open_wos = [w for w in wos_by_dma.get(dma_id, []) if w["status"] != "closed"]
            priority_score = fallback_deterministic_score(
                dma,
                latest_m,
                len(open_wos),
                raw_reports_by_dma.get(dma_id, 0),
                len(sites_by_dma.get(dma_id, [])),
            )
            pattern_type = "stale_sensor_degraded" if degraded_mode else (
                "billing_batch_artifact" if (latest_m and (latest_m["inflow_kl"] - latest_m["metered_consumption_kl"]) < 0) else "physical_leak_onset" if priority_score >= 45 else "normal"
            )
            confidence_score = 0.35
            review_required = True
            caveats.append("Primary intelligence service unavailable: serving deterministic Fallback Ranker (manual review required)")
            ranking_factors = [
                {"name": "Fallback Deterministic Loss & WO Heuristic", "weight": 1.0, "contribution": priority_score}
            ]
        else:
            # Re-normalize active weights across available roles
            ranking_factors = []
            fused_score = 0.0
            for role_name, base_w in configured_weights.items():
                if role_name in disabled_roles:
                    ranking_factors.append({"name": f"{ROLE_LABELS[role_name]} (DOWN)", "weight": 0.0, "contribution": 0.0})
                    caveats.append(f"Signal gap: '{role_name}' role unavailable; fused remaining active roles")
                    continue
                eff_w = base_w / active_weight_sum
                contrib = role_scores[role_name]["score"] * eff_w
                fused_score += contrib
                ranking_factors.append(
                    {"name": ROLE_LABELS[role_name], "weight": round(eff_w, 3), "contribution": round(contrib, 1)}
                )

            t_pat = r_temp.get("pattern", "normal") if r_temp["available"] else "normal"
            nlp_burst = bool(r_nlp["signals"].get("is_burst")) if r_nlp["available"] else False
            raw_rep_cnt = int(r_nlp["signals"].get("raw_report_count", 0)) if r_nlp["available"] else 0
            uniq_rep_cnt = int(r_nlp["signals"].get("unique_cluster_count", 0)) if r_nlp["available"] else 0

            # Base confidence starts from active role coverage & signal agreement
            active_ratio = (4 - len(disabled_roles)) / 4.0
            confidence_score = 0.86 * active_ratio
            if disabled_roles:
                review_required = True
                confidence_score = min(confidence_score, 0.62)

            pattern_type = t_pat

            # --- DEDICATED CONFLICT RESOLUTION POLICY ---
            # Case 1: Billing batch artifact (Scenario A & baseline DMA-DHN-003 Nov 30)
            if t_pat == "billing_batch_artifact":
                conflict_detected = True
                conflict_summary = (
                    "Metered consumption spiked while inflow and night flow stayed flat (negative apparent loss): "
                    "classified as billing artifact, suppressing physical leak priority."
                )
                fused_score = min(fused_score, 26.0)
                confidence_score = min(confidence_score, 0.48)
                review_required = True
                caveats.append("Billing-batch artifact detected; do not dispatch excavation crew")

            # Case 2: Scenario B - Citizen report burst conflicts with flat SCADA / live pressure
            elif nlp_burst and r_temp["available"] and t_pat in ("normal", "normalized", "heat_demand_surge"):
                pattern_type = "report_driven_suspicion"
                conflict_detected = True
                conflict_summary = (
                    f"Conflict: citizen report burst ({raw_rep_cnt} raw -> {uniq_rep_cnt} unique) on {dma_id} "
                    f"contradicts flat SCADA night flow ({r_temp['signals'].get('night_flow_uplift_pct', 0):+.1f}%) "
                    f"and {sensor_status} pressure telemetry."
                )
                # Elevate enough to be visible for verification, but cap below verified physical leaks!
                fused_score = max(46.0, min(58.0, fused_score + 16.0))
                confidence_score = min(confidence_score, 0.42)
                review_required = True
                caveats.append("Signal conflict (report burst vs flat SCADA): verification-first policy active")

            # Case 3: Scenario D - Multi-cause heat demand + real physical leak
            elif t_pat == "combined_leak_and_heat_surge":
                conflict_detected = True
                conflict_summary = (
                    "Multi-cause overlap: elevated daytime metered consumption (heat demand surge) overlaps with "
                    "persistent night-flow physical loss; separating components in narrative."
                )
                fused_score = min(98.0, fused_score + 6.0)
                confidence_score = min(confidence_score, 0.76)

            # Case 4: Multi-role strong agreement bonus (leak + hydraulic/reports corroborate)
            elif t_pat == "physical_leak_onset":
                corroborating = 0
                if r_hyd["available"] and r_hyd["score"] >= 45.0:
                    corroborating += 1
                if r_nlp["available"] and raw_rep_cnt >= 1:
                    corroborating += 1
                if corroborating >= 1:
                    fused_score = min(97.0, fused_score + 4.5 * corroborating)
                    confidence_score = min(0.92, confidence_score + 0.04 * corroborating)

            # Case 5: Scenario E - Normalized after case closure / repair
            elif t_pat == "normalized":
                open_wo_exists = any(w["status"] != "closed" for w in wos_by_dma.get(dma_id, []))
                fused_score = min(fused_score, 22.0 if open_wo_exists else 11.5)

            priority_score = round(max(5.0, min(99.0, fused_score)), 1)

        # --- MANDATORY PER-DMA DEGRADED MODE POLICY (SCENARIO C) ---
        if degraded_mode:
            review_required = True
            if sensor_status == "offline":
                confidence_score = min(confidence_score, 0.42)
                caveats.append(
                    f"Pressure sensor offline since {sensor_last_live} ({staleness_min} min gap; "
                    f"overlay {overlay_ts or as_of_ts}; last reading retained from {latest_obs_ts})"
                )
            else:
                confidence_score = min(confidence_score, 0.52)
                caveats.append(
                    f"Pressure feed stale since {sensor_last_live} ({staleness_min} min delayed; "
                    f"flags={','.join(dq_flags)}; readings frozen from {latest_obs_ts})"
                )

        if conflict_detected:
            conflict_count += 1

        confidence_score = round(max(0.15, min(0.95, confidence_score)), 2)
        if confidence_score >= 0.75 and not degraded_mode:
            confidence_label = "high"
        elif confidence_score >= 0.50:
            confidence_label = "medium"
        else:
            confidence_label = "low"
            review_required = True

        if priority_score >= 72.0:
            priority_band = "critical"
        elif priority_score >= 48.0:
            priority_band = "high"
        elif priority_score >= 28.0:
            priority_band = "medium"
        else:
            priority_band = "low"

        # Build concise evidence bullets directly from computed signals
        evidence_bullets: List[str] = []
        if r_temp["available"]:
            evidence_bullets.append(r_temp["summary"])
        if r_hyd["available"]:
            evidence_bullets.append(r_hyd["summary"])
        if r_nlp["available"] and r_nlp["signals"].get("raw_report_count", 0) > 0:
            evidence_bullets.append(r_nlp["summary"])
        if r_imp["available"]:
            evidence_bullets.append(r_imp["summary"])
        if use_fallback:
            evidence_bullets.append("Computed by deterministic Fallback Ranker using apparent loss, open WOs, and critical sites")

        dma_wos = wos_by_dma.get(dma_id, [])
        open_wo = next((w for w in dma_wos if w["status"] != "closed"), None)
        primary_wo = open_wo or (dma_wos[0] if dma_wos else None)

        nrw_band = r_imp["signals"].get("nrw_band_kl_day", "0-5 kL/day") if r_imp["available"] else "Fallback estimate"
        dma_sites = sites_by_dma.get(dma_id, [])

        items.append(
            {
                "rank": 0,
                "dma_id": dma_id,
                "dma_name": dma["name"],
                "zone_code": dma["zone_code"],
                "centroid_lat": dma["centroid_lat"],
                "centroid_lon": dma["centroid_lon"],
                "population_est": dma["population_est"],
                "pipe_km_est": dma["pipe_km_est"],
                "priority_score": priority_score,
                "priority_band": priority_band,
                "pattern_type": pattern_type,
                "pattern_label": "",
                "confidence_score": confidence_score,
                "confidence_label": confidence_label,
                "review_required": review_required,
                "degraded_mode": degraded_mode,
                "sensor_status": sensor_status,
                "sensor_last_live_at": sensor_last_live,
                "rank_frozen_at": sensor_last_live if (degraded_mode and sensor_status in ("stale", "offline")) else None,
                "staleness_minutes": staleness_min,
                "last_observation_ts": latest_obs_ts,
                "overlay_ts": overlay_ts,
                "data_quality_flags": dq_flags,
                "conflict_detected": conflict_detected,
                "conflict_summary": conflict_summary,
                "role_scores": role_scores,
                "ranking_factors": ranking_factors,
                "nrw_band_kl_day": nrw_band,
                "critical_sites": dma_sites,
                "crew_allocation": {},
                "caveats": caveats,
                "alternatives_considered": [],
                "human_decision_required": "",
                "evidence_bullets": evidence_bullets,
                "alert_en": "",
                "alert_bn": "",
                "active_case_id": primary_wo["wo_id"] if primary_wo else None,
                "active_case_status": primary_wo["status"] if primary_wo else None,
                "active_case_owner": primary_wo["assignee_role"] if primary_wo else None,
            }
        )

    # Sort descending by priority_score (tie-break by confidence then dma_id)
    items.sort(key=lambda x: (-x["priority_score"], -x["confidence_score"], x["dma_id"]))
    for idx, item in enumerate(items, start=1):
        item["rank"] = idx

    # Allocate available crews via constrained MILP strictly respecting shift capacity
    crew_summary = allocate_crews(items, crews, dma_master=dma_master)

    # Generate grounded bilingual explanations + alternatives after final rank & crew slot are known
    for item in items:
        exp = build_bilingual_explanation(item)
        item["pattern_label"] = exp["pattern_label"]
        item["alert_en"] = exp["alert_en"]
        item["alert_bn"] = exp["alert_bn"]
        item["sop_reference"] = exp["sop_reference"]
        item["self_healing_audit"] = exp["self_healing_audit"]
        item["alternatives_considered"] = exp["alternatives_considered"]
        item["human_decision_required"] = exp["human_decision_required"]

    if record_metrics and not is_shadow:
        metrics.record_fusion(conflict_count=conflict_count, degraded_count=degraded_count, used_fallback=use_fallback)
        metrics.log_event(
            "INFO",
            "fusion",
            "queue_computed",
            {
                "top_dma": items[0]["dma_id"] if items else None,
                "top_score": items[0]["priority_score"] if items else 0.0,
                "conflicts": conflict_count,
                "degraded_dmas": degraded_count,
                "fallback": use_fallback,
                "disabled_roles": sorted(disabled_roles),
                "milp_status": crew_summary.get("optimization", {}).get("status"),
            },
        )

    payload = {
        "generated_at": as_of_ts,
        "policy_version": POLICY_VERSION,
        "model_version": MODEL_VERSION,
        "fusion_method": "jev_structured_local_policy",
        "global_ingest_status": "degraded" if (global_ingest_status != "ok" or degraded_count > 0 or use_fallback or disabled_roles) else "ok",
        "active_scenarios": active_scenarios,
        "fallback_ranker_active": use_fallback,
        "disabled_roles": sorted(disabled_roles),
        "degraded_db_snapshot": False,
        "crew_summary": crew_summary,
        "unresolved_reports": unresolved_reports,
        "items": items,
    }
    if not is_shadow:
        resilience.save_snapshot(payload)
        with _QUEUE_CACHE_LOCK:
            if len(_QUEUE_CACHE) > 8:
                _QUEUE_CACHE.clear()
            _QUEUE_CACHE[cache_k] = copy.deepcopy(payload)
    return payload


def simulate_policy_what_if(
    db_path: Path = DB_PATH,
    weights: Optional[Dict[str, float]] = None,
    extra_night_crews: int = 0,
    disabled_roles: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Read-only What-If Policy Weight & Crew Capacity Simulator.
    Computes side-by-side rank/score deltas, Kendall-tau correlation vs live production
    ranking, and HiGHS MILP NRW relief impact without modifying live state.
    """
    live_q = compute_fused_queue(db_path=db_path)
    live_by_dma = {it["dma_id"]: it for it in live_q["items"]}

    dis_set = set(disabled_roles or [])
    sim_q = compute_fused_queue(
        db_path=db_path,
        override_disabled_roles=dis_set,
        override_weights=weights,
        extra_night_crews=max(0, min(3, int(extra_night_crews))),
        record_metrics=False,
    )

    dma_ids = sorted(live_by_dma.keys())
    live_ranks = np.array([int(live_by_dma[d]["rank"]) for d in dma_ids], dtype=int)
    sim_by_dma = {it["dma_id"]: it for it in sim_q["items"]}
    sim_ranks = np.array([int(sim_by_dma[d]["rank"]) for d in dma_ids], dtype=int)

    tau_val, _ = kendalltau(live_ranks, sim_ranks)
    tau_clean = round(float(tau_val), 3) if not np.isnan(tau_val) else 1.0
    rank_changes = int(np.sum(live_ranks != sim_ranks))

    # Normalized effective weights used in the simulation
    raw_w = dict(BASE_WEIGHTS)
    if weights:
        for k in BASE_WEIGHTS:
            if k in weights and weights[k] is not None:
                raw_w[k] = max(0.0, float(weights[k]))
    if sum(raw_w.values()) <= 0.0:
        raw_w = dict(BASE_WEIGHTS)
    act_sum = sum(v for k, v in raw_w.items() if k not in dis_set) or 1.0
    eff_weights = {k: round((0.0 if k in dis_set else v / act_sum), 3) for k, v in raw_w.items()}

    diff_items = []
    for it in sim_q["items"]:
        live_it = live_by_dma[it["dma_id"]]
        diff_items.append(
            {
                "dma_id": it["dma_id"],
                "dma_name": it["dma_name"],
                "live_rank": live_it["rank"],
                "simulated_rank": it["rank"],
                "rank_delta": live_it["rank"] - it["rank"],
                "live_priority_score": live_it["priority_score"],
                "simulated_priority_score": it["priority_score"],
                "score_delta": round(it["priority_score"] - live_it["priority_score"], 1),
                "pattern_type": it["pattern_type"],
                "confidence_label": it["confidence_label"],
                "crew_allocation": it["crew_allocation"],
            }
        )

    live_opt = live_q.get("crew_summary", {}).get("optimization", {})
    sim_opt = sim_q.get("crew_summary", {}).get("optimization", {})
    relief_gain = round(
        float(sim_opt.get("total_expected_nrw_relief_kl_day", 0.0))
        - float(live_opt.get("total_expected_nrw_relief_kl_day", 0.0)),
        1,
    )

    return {
        "read_only_simulation": True,
        "effective_weights": eff_weights,
        "extra_night_crews": max(0, min(3, int(extra_night_crews))),
        "disabled_roles": sorted(dis_set),
        "kendall_tau_vs_live": tau_clean,
        "rank_changes_count": rank_changes,
        "live_milp_summary": live_opt,
        "simulated_milp_summary": sim_opt,
        "expected_nrw_relief_gain_kl_day": relief_gain,
        "items": diff_items,
    }
