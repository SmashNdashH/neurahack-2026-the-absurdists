import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import numpy as np
from sklearn.linear_model import HuberRegressor

from ..observability import metrics

_SEVERITY_WEIGHT = {"high": 46.0, "medium": 30.0, "low": 12.0}
_PRIORITY_HINT_WEIGHT = {"high": 22.0, "medium": 13.0, "low": 6.0}


def _build_pressure_demand_model() -> HuberRegressor:
    """
    Robust Huber regression model of expected normal DMA hydraulic pressure (kPa)
    as a function of hydraulic friction load:
      [inflow_kl / pipe_km_est, night_flow_kl_h / pipe_km_est]
    Higher normal demand density causes modest expected head loss (~170-150 kPa);
    large negative residuals (observed << expected) indicate abnormal pressure drop
    consistent with main leaks or valve obstructions rather than routine demand friction.
    """
    X_hyd = np.array(
        [
            [25.0, 0.9],
            [35.0, 1.2],
            [45.0, 1.5],
            [55.0, 1.8],
            [65.0, 2.2],
            [75.0, 2.6],
            [85.0, 3.0],
            [95.0, 3.4],
        ],
        dtype=float,
    )
    y_kpa = np.array([176.0, 171.0, 166.0, 162.0, 158.0, 154.0, 150.0, 147.0], dtype=float)
    model = HuberRegressor(epsilon=1.35, alpha=0.01)
    model.fit(X_hyd, y_kpa)
    return model


_PRESSURE_DEMAND_MODEL = _build_pressure_demand_model()


def _parse_ts(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(timezone.utc)


def evaluate_hydraulic_stress(
    dma_master: List[Dict[str, Any]],
    pressure_events: List[Dict[str, Any]],
    sensor_statuses: List[Dict[str, Any]],
    work_orders: List[Dict[str, Any]],
    as_of_ts: str,
    all_metrics: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Dict[str, Any]]:
    """
    Role 2: Hydraulic & Operational Work-Order Stress Intelligence.
    Evaluates:
      - Active/recent pressure drops (kPa)
      - Pressure-vs-demand residual anomalies via HuberRegressor
      - Sensor freshness (`live`/`stale`/`offline` and staleness minutes)
      - Open work-order age and SLA urgency
    """
    t0 = time.perf_counter()
    now_dt = _parse_ts(as_of_ts)

    sensors_by_dma: Dict[str, List[Dict[str, Any]]] = {}
    for s in sensor_statuses:
        sensors_by_dma.setdefault(s["dma_id"], []).append(s)

    events_by_dma: Dict[str, List[Dict[str, Any]]] = {}
    for ev in pressure_events:
        events_by_dma.setdefault(ev["dma_id"], []).append(ev)

    wos_by_dma: Dict[str, List[Dict[str, Any]]] = {}
    for wo in work_orders:
        wos_by_dma.setdefault(wo["dma_id"], []).append(wo)

    latest_metric_by_dma: Dict[str, Dict[str, Any]] = {}
    if all_metrics:
        for m in sorted(all_metrics, key=lambda r: (r["ts"], r["id"])):
            latest_metric_by_dma[m["dma_id"]] = m

    results: Dict[str, Dict[str, Any]] = {}
    for dma in dma_master:
        dma_id = dma["dma_id"]
        dma_sensors = sensors_by_dma.get(dma_id, [])
        dma_events = events_by_dma.get(dma_id, [])
        dma_wos = wos_by_dma.get(dma_id, [])
        latest_m = latest_metric_by_dma.get(dma_id)

        # Determine worst sensor health per DMA
        sensor_status = "live"
        sensor_id = f"SNS-{dma_id[-3:]}"
        last_live_at = as_of_ts
        overlay_ts = None
        staleness_min = 0

        if dma_sensors:
            order = {"offline": 2, "stale": 1, "live": 0}
            worst = max(dma_sensors, key=lambda s: order.get(s["feed_status"], 0))
            sensor_status = worst["feed_status"]
            sensor_id = worst["sensor_id"]
            last_live_at = worst["last_live_at"]
            overlay_ts = worst.get("overlay_ts")
            if sensor_status in ("stale", "offline"):
                delta_min = int(max(0.0, (now_dt - _parse_ts(last_live_at)).total_seconds() / 60.0))
                staleness_min = delta_min

        # Expected pressure from HuberRegressor pressure-vs-demand model
        pipe_km = max(1.0, float(dma.get("pipe_km_est") or 15.0))
        expected_kpa = None
        if latest_m is not None:
            inflow_density = float(latest_m["inflow_kl"]) / pipe_km
            nf_density = float(latest_m["night_flow_kl_h"]) / pipe_km
            expected_kpa = round(
                float(_PRESSURE_DEMAND_MODEL.predict(np.array([[inflow_density, nf_density]]))[0]),
                1,
            )

        # Pressure drop stress + pressure-vs-demand residual anomaly
        pressure_score = 0.0
        min_kpa = None
        active_events = 0
        for ev in dma_events:
            kpa = float(ev["pressure_kpa"])
            min_kpa = kpa if min_kpa is None else min(min_kpa, kpa)
            sev_pts = _SEVERITY_WEIGHT.get(ev["severity"], 10.0)
            is_open = ev.get("ts_end") is None
            if is_open:
                active_events += 1
                sev_pts *= 1.15
            kpa_drop = max(0.0, (165.0 - kpa) * 0.45)
            pressure_score = max(pressure_score, sev_pts + kpa_drop)

        pressure_residual_kpa = None
        pressure_demand_anomaly = False
        if min_kpa is not None and expected_kpa is not None:
            pressure_residual_kpa = round(min_kpa - expected_kpa, 1)
            if pressure_residual_kpa <= -18.0:
                pressure_demand_anomaly = True
                residual_bonus = min(8.0, abs(pressure_residual_kpa + 15.0) * 0.16)
                pressure_score = min(85.0, pressure_score + residual_bonus)

        # Open work-order stress (closed work orders drop cleanly to 0!)
        open_wos = [w for w in dma_wos if w["status"] != "closed"]
        wo_score = 0.0
        oldest_wo_days = 0.0
        min_sla_hours = None
        active_wo = None
        for wo in open_wos:
            age_days = max(0.0, (now_dt - _parse_ts(wo["opened_at"])).total_seconds() / 86400.0)
            oldest_wo_days = max(oldest_wo_days, age_days)
            sla = float(wo.get("sla_hours_remaining") or 72.0)
            min_sla_hours = sla if min_sla_hours is None else min(min_sla_hours, sla)
            hint_pts = _PRIORITY_HINT_WEIGHT.get(wo.get("priority_hint") or "medium", 10.0)
            age_pts = min(22.0, age_days * 1.6)
            sla_pts = max(0.0, min(20.0, (72.0 - sla) * 0.35))
            if wo.get("type") == "meter_audit":
                hint_pts *= 0.45
            candidate = hint_pts + age_pts + sla_pts
            if candidate > wo_score:
                wo_score = candidate
                active_wo = wo

        if active_wo is None and dma_wos:
            active_wo = sorted(dma_wos, key=lambda w: w["opened_at"], reverse=True)[0]

        raw_score = min(98.0, pressure_score + wo_score)
        freshness = 1.0 if sensor_status == "live" else (0.45 if sensor_status == "stale" else 0.20)

        parts: List[str] = []
        if min_kpa is not None:
            res_note = (
                f", residual {pressure_residual_kpa:+.0f} kPa vs demand model"
                if pressure_residual_kpa is not None
                else ""
            )
            parts.append(f"Pressure {min_kpa:.0f} kPa ({'ongoing' if active_events else 'recent'}{res_note})")
        else:
            parts.append(
                f"No pressure drop events (expected {expected_kpa:.0f} kPa)" if expected_kpa else "No recent pressure drop events"
            )
        if open_wos and active_wo:
            parts.append(
                f"{active_wo['wo_id']} open {oldest_wo_days:.0f}d (SLA {min_sla_hours:.0f}h, "
                f"owner: {active_wo['assignee_role'] or 'unassigned'})"
            )
        elif dma_wos and active_wo and active_wo["status"] == "closed":
            parts.append(f"{active_wo['wo_id']} closed ({active_wo.get('resolution_code') or 'resolved'})")
        if sensor_status != "live":
            parts.append(f"Sensor {sensor_id} {sensor_status.upper()} ({staleness_min} min delayed)")

        results[dma_id] = {
            "score": round(raw_score, 1),
            "available": True,
            "summary": "; ".join(parts),
            "signals": {
                "sensor_id": sensor_id,
                "sensor_status": sensor_status,
                "sensor_last_live_at": last_live_at,
                "sensor_overlay_ts": overlay_ts,
                "staleness_minutes": staleness_min,
                "hydraulic_freshness": freshness,
                "min_pressure_kpa": min_kpa,
                "expected_pressure_kpa": expected_kpa,
                "pressure_demand_residual_kpa": pressure_residual_kpa,
                "pressure_demand_anomaly": pressure_demand_anomaly,
                "active_pressure_events": active_events,
                "open_work_orders_count": len(open_wos),
                "oldest_open_wo_days": round(oldest_wo_days, 1),
                "min_sla_hours_remaining": min_sla_hours,
                "primary_work_order": active_wo,
                "model_type": "sklearn.HuberRegressor(pressure_vs_demand) + SLA",
            },
        }

    metrics.record_role_latency("hydraulic_stress", (time.perf_counter() - t0) * 1000.0)
    return results
