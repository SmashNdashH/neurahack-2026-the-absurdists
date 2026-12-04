import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

from ..config import DB_PATH, DEFAULT_AS_OF_TS, SAMPLES_DIR, SCENARIOS_DIR
from ..db import (
    _DB_LOCK,
    bump_state_version,
    clear_all_tables,
    fetch_all,
    fetch_one,
    get_connection,
    init_db,
    record_active_scenario,
    set_state,
)
from ..observability import metrics, redact_pii, utc_now_iso
from ..resilience import resilience
from .baseline_gen import generate_extended_baseline
from .validators import (
    clean_nullable_str,
    normalize_and_validate_citizen_report,
    normalize_and_validate_dma_metric,
    normalize_and_validate_pressure_event,
    normalize_and_validate_work_order,
    parse_float,
    parse_int,
    validate_json_schema,
)


def _read_csv(path: Path) -> List[Dict[str, str]]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _record_rejection(conn, source_file: str, row_number: int, raw_row: Dict[str, Any], errors: List[str]) -> Dict[str, Any]:
    safe_raw = {k: redact_pii(str(v)) for k, v in raw_row.items()}
    ts = utc_now_iso()
    conn.execute(
        "INSERT INTO ingest_rejections(ts, source_file, row_number, raw_row, errors) VALUES (?, ?, ?, ?, ?)",
        (ts, source_file, row_number, json.dumps(safe_raw, ensure_ascii=False), json.dumps(errors)),
    )
    metrics.inc_ingest(rejected=1)
    metrics.log_event(
        "WARN",
        "ingest",
        "row_rejected",
        {"source_file": source_file, "row_number": row_number, "errors": errors, "dma_id": safe_raw.get("dma_id", "")},
    )
    return {"row_number": row_number, "raw_row": safe_raw, "errors": errors}


def _known_dmas(conn) -> Set[str]:
    return {r["dma_id"] for r in conn.execute("SELECT dma_id FROM dma_master").fetchall()}


def ingest_metrics_csv(
    csv_path: Path,
    source_tag: str = "starter",
    db_path: Path = DB_PATH,
    is_synthetic: int = 0,
) -> Tuple[int, List[Dict[str, Any]]]:
    rows = _read_csv(csv_path)
    accepted = 0
    rejected: List[Dict[str, Any]] = []
    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            known = _known_dmas(conn)
            for idx, raw in enumerate(rows, start=2):
                rec, errs = normalize_and_validate_dma_metric(raw, known)
                if errs or rec is None:
                    rejected.append(_record_rejection(conn, csv_path.name, idx, raw, errs))
                    continue
                conn.execute(
                    """
                    INSERT INTO dma_metrics(
                        dma_id, ts, metered_consumption_kl, night_flow_kl_h, inflow_kl,
                        data_quality_flags, ground_truth_tag, is_synthetic_baseline, overlay_ts, source_tag
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)
                    ON CONFLICT(dma_id, ts, source_tag) DO UPDATE SET
                        metered_consumption_kl=excluded.metered_consumption_kl,
                        night_flow_kl_h=excluded.night_flow_kl_h,
                        inflow_kl=excluded.inflow_kl,
                        data_quality_flags=excluded.data_quality_flags,
                        ground_truth_tag=excluded.ground_truth_tag
                    """,
                    (
                        rec["dma_id"],
                        rec["ts"],
                        rec["metered_consumption_kl"],
                        rec["night_flow_kl_h"],
                        rec["inflow_kl"],
                        json.dumps(rec["data_quality_flags"]),
                        rec["ground_truth_tag"],
                        is_synthetic,
                        source_tag,
                    ),
                )
                accepted += 1
            conn.commit()
        finally:
            conn.close()
    if accepted:
        bump_state_version()
        metrics.inc_ingest(accepted=accepted)
        metrics.log_event("INFO", "ingest", "metrics_ingested", {"file": csv_path.name, "accepted": accepted, "rejected": len(rejected)})
    return accepted, rejected


def ingest_reports_csv(
    csv_path: Path, source_tag: str = "starter", db_path: Path = DB_PATH
) -> Tuple[int, List[Dict[str, Any]]]:
    rows = _read_csv(csv_path)
    accepted = 0
    rejected: List[Dict[str, Any]] = []
    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            for idx, raw in enumerate(rows, start=2):
                rec, errs = normalize_and_validate_citizen_report(raw)
                if errs or rec is None:
                    rejected.append(_record_rejection(conn, csv_path.name, idx, raw, errs))
                    continue
                conn.execute(
                    """
                    INSERT INTO citizen_reports(
                        report_id, ts, channel, text, language, landmark,
                        dma_id_hint, lat, lon, duplicate_of, source_tag
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(report_id) DO UPDATE SET
                        ts=excluded.ts, channel=excluded.channel, text=excluded.text,
                        language=excluded.language, landmark=excluded.landmark,
                        dma_id_hint=excluded.dma_id_hint, lat=excluded.lat, lon=excluded.lon,
                        duplicate_of=excluded.duplicate_of, source_tag=excluded.source_tag
                    """,
                    (
                        rec["report_id"],
                        rec["ts"],
                        rec["channel"],
                        rec["text"],
                        rec["language"],
                        rec["landmark"],
                        rec["dma_id_hint"],
                        rec["lat"],
                        rec["lon"],
                        rec["duplicate_of"],
                        source_tag,
                    ),
                )
                accepted += 1
            conn.commit()
        finally:
            conn.close()
    if accepted:
        bump_state_version()
        metrics.inc_ingest(accepted=accepted)
        metrics.log_event("INFO", "ingest", "reports_ingested", {"file": csv_path.name, "accepted": accepted, "rejected": len(rejected)})
    return accepted, rejected


def load_baseline_data(db_path: Path = DB_PATH, extend_history: bool = True) -> Dict[str, Any]:
    """Loads all 8 Data_Pack/samples files + extends each DMA with a labeled 28-day baseline."""
    init_db(db_path)
    clear_all_tables(db_path)
    resilience.reset()

    counts: Dict[str, int] = {}
    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            # 1. dma_master.csv
            dma_rows = _read_csv(SAMPLES_DIR / "dma_master.csv")
            for raw in dma_rows:
                pop, _ = parse_int(raw.get("population_est"), "population_est")
                pipe, _ = parse_float(raw.get("pipe_km_est"), "pipe_km_est", required=False)
                lat, _ = parse_float(raw.get("centroid_lat"), "centroid_lat", required=True)
                lon, _ = parse_float(raw.get("centroid_lon"), "centroid_lon", required=True)
                rec = {
                    "dma_id": clean_nullable_str(raw.get("dma_id")),
                    "name": clean_nullable_str(raw.get("name")),
                    "zone_code": clean_nullable_str(raw.get("zone_code")),
                    "centroid_lat": lat,
                    "centroid_lon": lon,
                    "population_est": pop or 0,
                    "pipe_km_est": pipe or 0.0,
                    "parent_dma_id": clean_nullable_str(raw.get("parent_dma_id")),
                }
                errs = validate_json_schema("dma_master", rec)
                if errs:
                    _record_rejection(conn, "dma_master.csv", 0, raw, errs)
                    continue
                conn.execute(
                    """
                    INSERT INTO dma_master(dma_id, name, zone_code, centroid_lat, centroid_lon, population_est, pipe_km_est, parent_dma_id)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        rec["dma_id"], rec["name"], rec["zone_code"], rec["centroid_lat"],
                        rec["centroid_lon"], rec["population_est"], rec["pipe_km_est"], rec["parent_dma_id"],
                    ),
                )
            counts["dma_master"] = len(dma_rows)
            known = _known_dmas(conn)

            # 2. critical_sites.csv
            site_rows = _read_csv(SAMPLES_DIR / "critical_sites.csv")
            for raw in site_rows:
                lat, _ = parse_float(raw.get("lat"), "lat")
                lon, _ = parse_float(raw.get("lon"), "lon")
                rec = {
                    "site_id": clean_nullable_str(raw.get("site_id")),
                    "name": clean_nullable_str(raw.get("name")),
                    "site_type": clean_nullable_str(raw.get("site_type")),
                    "dma_id": clean_nullable_str(raw.get("dma_id")),
                    "lat": lat,
                    "lon": lon,
                }
                if not validate_json_schema("critical_sites", rec):
                    conn.execute(
                        "INSERT INTO critical_sites(site_id, name, site_type, dma_id, lat, lon) VALUES (?, ?, ?, ?, ?, ?)",
                        (rec["site_id"], rec["name"], rec["site_type"], rec["dma_id"], rec["lat"], rec["lon"]),
                    )
            counts["critical_sites"] = len(site_rows)

            # 3. crews.csv
            crew_rows = _read_csv(SAMPLES_DIR / "crews.csv")
            for raw in crew_rows:
                max_jobs, _ = parse_int(raw.get("max_jobs_per_shift"), "max_jobs_per_shift")
                rec = {
                    "crew_id": clean_nullable_str(raw.get("crew_id")),
                    "crew_name": clean_nullable_str(raw.get("crew_name")),
                    "crew_type": clean_nullable_str(raw.get("crew_type")),
                    "assignee_role": clean_nullable_str(raw.get("assignee_role")),
                    "shift": clean_nullable_str(raw.get("shift")),
                    "shift_start": clean_nullable_str(raw.get("shift_start")),
                    "shift_end": clean_nullable_str(raw.get("shift_end")),
                    "status": clean_nullable_str(raw.get("status")),
                    "base_zone_code": clean_nullable_str(raw.get("base_zone_code")),
                    "max_jobs_per_shift": max_jobs or 2,
                }
                if not validate_json_schema("crews", rec):
                    conn.execute(
                        """
                        INSERT INTO crews(crew_id, crew_name, crew_type, assignee_role, shift, shift_start, shift_end, status, base_zone_code, max_jobs_per_shift)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            rec["crew_id"], rec["crew_name"], rec["crew_type"], rec["assignee_role"],
                            rec["shift"], rec["shift_start"], rec["shift_end"], rec["status"],
                            rec["base_zone_code"], rec["max_jobs_per_shift"],
                        ),
                    )
            counts["crews"] = len(crew_rows)

            # 4. landmark_gazetteer.csv
            lm_rows = _read_csv(SAMPLES_DIR / "landmark_gazetteer.csv")
            for raw in lm_rows:
                lat, _ = parse_float(raw.get("lat"), "lat")
                lon, _ = parse_float(raw.get("lon"), "lon")
                rec = {
                    "landmark_id": clean_nullable_str(raw.get("landmark_id")),
                    "landmark": clean_nullable_str(raw.get("landmark")),
                    "aliases": clean_nullable_str(raw.get("aliases")) or "",
                    "dma_id": clean_nullable_str(raw.get("dma_id")),
                    "lat": lat,
                    "lon": lon,
                }
                if not validate_json_schema("landmark_gazetteer", rec):
                    conn.execute(
                        "INSERT INTO landmark_gazetteer(landmark_id, landmark, aliases, dma_id, lat, lon) VALUES (?, ?, ?, ?, ?, ?)",
                        (rec["landmark_id"], rec["landmark"], rec["aliases"], rec["dma_id"], rec["lat"], rec["lon"]),
                    )
            counts["landmark_gazetteer"] = len(lm_rows)

            # 5. pressure_events.csv + seed live sensor_status
            pe_rows = _read_csv(SAMPLES_DIR / "pressure_events.csv")
            for idx, raw in enumerate(pe_rows, start=2):
                rec, errs = normalize_and_validate_pressure_event(raw, known)
                if errs or rec is None:
                    _record_rejection(conn, "pressure_events.csv", idx, raw, errs)
                    continue
                conn.execute(
                    """
                    INSERT INTO pressure_events(event_id, dma_id, ts_start, ts_end, severity, pressure_kpa, sensor_id, feed_status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        rec["event_id"], rec["dma_id"], rec["ts_start"], rec["ts_end"],
                        rec["severity"], rec["pressure_kpa"], rec["sensor_id"], rec["feed_status"],
                    ),
                )
                conn.execute(
                    """
                    INSERT OR REPLACE INTO sensor_status(sensor_id, dma_id, feed_status, last_live_at, overlay_ts)
                    VALUES (?, ?, ?, ?, NULL)
                    """,
                    (rec["sensor_id"], rec["dma_id"], rec["feed_status"], DEFAULT_AS_OF_TS),
                )
            # Ensure every DMA has a baseline live sensor entry
            for d_id in sorted(known):
                existing = conn.execute("SELECT 1 FROM sensor_status WHERE dma_id = ?", (d_id,)).fetchone()
                if not existing:
                    conn.execute(
                        "INSERT INTO sensor_status(sensor_id, dma_id, feed_status, last_live_at, overlay_ts) VALUES (?, ?, 'live', ?, NULL)",
                        (f"SNS-{d_id.replace('DMA-', '')}", d_id, DEFAULT_AS_OF_TS),
                    )
            counts["pressure_events"] = len(pe_rows)

            # 6. work_orders.csv + initial audit records
            wo_rows = _read_csv(SAMPLES_DIR / "work_orders.csv")
            for idx, raw in enumerate(wo_rows, start=2):
                rec, errs = normalize_and_validate_work_order(raw, known)
                if errs or rec is None:
                    _record_rejection(conn, "work_orders.csv", idx, raw, errs)
                    continue
                conn.execute(
                    """
                    INSERT INTO work_orders(wo_id, dma_id, opened_at, type, status, priority_hint, sla_hours_remaining, assignee_role, closed_at, resolution_code, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        rec["wo_id"], rec["dma_id"], rec["opened_at"], rec["type"], rec["status"],
                        rec["priority_hint"], rec["sla_hours_remaining"], rec["assignee_role"],
                        rec["closed_at"], rec["resolution_code"], rec["notes"],
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO case_audit(wo_id, ts, actor, action, from_status, to_status, assignee_role, resolution_code, notes)
                    VALUES (?, ?, 'system_ingest', 'loaded_baseline', NULL, ?, ?, NULL, 'Loaded from Data_Pack/samples/work_orders.csv')
                    """,
                    (rec["wo_id"], rec["opened_at"], rec["status"], rec["assignee_role"]),
                )
            counts["work_orders"] = len(wo_rows)
            conn.commit()
        finally:
            conn.close()

    # 7. dma_metrics.csv (original rows first) + 28-day extended synthetic baseline
    starter_acc, _ = ingest_metrics_csv(SAMPLES_DIR / "dma_metrics.csv", source_tag="starter", db_path=db_path, is_synthetic=0)
    counts["dma_metrics_starter"] = starter_acc

    if extend_history:
        starter_rows = fetch_all("SELECT * FROM dma_metrics WHERE is_synthetic_baseline = 0", db_path=db_path)
        synthetic_rows = generate_extended_baseline(starter_rows)
        with _DB_LOCK:
            conn = get_connection(db_path)
            try:
                for rec in synthetic_rows:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO dma_metrics(
                            dma_id, ts, metered_consumption_kl, night_flow_kl_h, inflow_kl,
                            data_quality_flags, ground_truth_tag, is_synthetic_baseline, overlay_ts, source_tag
                        ) VALUES (?, ?, ?, ?, ?, ?, NULL, 1, NULL, 'synthetic_baseline')
                        """,
                        (
                            rec["dma_id"],
                            rec["ts"],
                            rec["metered_consumption_kl"],
                            rec["night_flow_kl_h"],
                            rec["inflow_kl"],
                            json.dumps(rec["data_quality_flags"]),
                        ),
                    )
                conn.commit()
            finally:
                conn.close()
        counts["dma_metrics_synthetic_baseline"] = len(synthetic_rows)
        metrics.inc_ingest(accepted=len(synthetic_rows))

    # 8. citizen_reports.csv
    rep_acc, _ = ingest_reports_csv(SAMPLES_DIR / "citizen_reports.csv", source_tag="starter", db_path=db_path)
    counts["citizen_reports"] = rep_acc

    bump_state_version()
    metrics.log_event("INFO", "ingest", "baseline_loaded", counts)
    return counts


def run_invalid_ingest_test(db_path: Path = DB_PATH) -> Dict[str, Any]:
    """Runs samples/invalid_ingest.csv through the strict validator; expects all bad rows rejected & logged."""
    csv_path = SAMPLES_DIR / "invalid_ingest.csv"
    accepted, rejected = ingest_metrics_csv(csv_path, source_tag="invalid_test", db_path=db_path, is_synthetic=0)
    return {
        "file": csv_path.name,
        "total_rows": accepted + len(rejected),
        "accepted_rows": accepted,
        "rejected_rows": len(rejected),
        "rejections": rejected,
    }


def _apply_scenario_c(db_path: Path = DB_PATH) -> Dict[str, Any]:
    path = SCENARIOS_DIR / "scenario_c_stale_pressure" / "pressure_feed_status.json"
    with open(path, encoding="utf-8") as f:
        payload = json.load(f)
    errs = validate_json_schema("pressure_feed_status", payload)
    if errs:
        raise ValueError(f"Scenario C JSON failed schema validation: {errs}")

    updated_sensors = 0
    updated_overlays = 0
    latest_overlay_ts = DEFAULT_AS_OF_TS

    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            conn.execute(
                "INSERT INTO system_state(key, value) VALUES ('global_ingest_status', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (payload["global_ingest_status"],),
            )
            for sensor in payload["sensors"]:
                conn.execute(
                    """
                    INSERT INTO sensor_status(sensor_id, dma_id, feed_status, last_live_at, overlay_ts)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(sensor_id) DO UPDATE SET
                        dma_id=excluded.dma_id,
                        feed_status=excluded.feed_status,
                        last_live_at=excluded.last_live_at,
                        overlay_ts=excluded.overlay_ts
                    """,
                    (
                        sensor["sensor_id"],
                        sensor["dma_id"],
                        sensor["feed_status"],
                        sensor["last_live_at"],
                        payload["dma_metric_overlay"][0]["ts"] if payload["dma_metric_overlay"] else DEFAULT_AS_OF_TS,
                    ),
                )
                # Keep pressure_events feed_status aligned for affected sensor/DMA
                conn.execute(
                    "UPDATE pressure_events SET feed_status = ? WHERE sensor_id = ? OR dma_id = ?",
                    (sensor["feed_status"], sensor["sensor_id"], sensor["dma_id"]),
                )
                updated_sensors += 1

            # Apply dma_metric_overlay flags WITHOUT overwriting last known values or original observation ts!
            for ov in payload["dma_metric_overlay"]:
                dma_id = ov["dma_id"]
                overlay_ts = ov["ts"]
                latest_overlay_ts = max(latest_overlay_ts, overlay_ts)
                latest_row = conn.execute(
                    "SELECT id, data_quality_flags FROM dma_metrics WHERE dma_id = ? ORDER BY ts DESC LIMIT 1",
                    (dma_id,),
                ).fetchone()
                if latest_row:
                    existing_flags = json.loads(latest_row["data_quality_flags"])
                    merged_flags = [f for f in existing_flags if f != "ok"]
                    for fl in ov["data_quality_flags"]:
                        if fl not in merged_flags:
                            merged_flags.append(fl)
                    conn.execute(
                        "UPDATE dma_metrics SET data_quality_flags = ?, overlay_ts = ? WHERE id = ?",
                        (json.dumps(merged_flags), overlay_ts, latest_row["id"]),
                    )
                    updated_overlays += 1
            conn.commit()
        finally:
            conn.close()

    set_state("as_of_ts", latest_overlay_ts, db_path)
    record_active_scenario("C", db_path)
    bump_state_version()
    metrics.inc_ingest(accepted=updated_sensors + updated_overlays)
    metrics.log_event(
        "WARN",
        "scenario",
        "scenario_c_replayed",
        {
            "global_ingest_status": payload["global_ingest_status"],
            "updated_sensors": updated_sensors,
            "updated_overlays": updated_overlays,
            "overlay_ts": latest_overlay_ts,
        },
    )
    return {
        "scenario_id": "C",
        "applied_files": ["pressure_feed_status.json"],
        "ingested_rows": updated_sensors + updated_overlays,
        "rejected_rows": 0,
        "summary": (
            "Applied Scenario C: DMA-GUL-014 marked stale (last live 14:32Z), DMA-MDP-007 marked offline "
            "(last live 10:05Z), DMA-DHN-003 remains live. Retained last known metric readings and original "
            "observation timestamps; lowered confidence and enabled per-DMA degraded mode."
        ),
    }


def _apply_scenario_e(db_path: Path = DB_PATH) -> Dict[str, Any]:
    wo_path = SCENARIOS_DIR / "scenario_e_case_closure" / "work_order_update.json"
    csv_path = SCENARIOS_DIR / "scenario_e_case_closure" / "dma_metrics_normalize.csv"
    with open(wo_path, encoding="utf-8") as f:
        upd = json.load(f)
    errs = validate_json_schema("work_order_update", upd)
    if errs:
        raise ValueError(f"Scenario E work_order_update failed validation: {errs}")

    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            existing = conn.execute("SELECT * FROM work_orders WHERE wo_id = ?", (upd["wo_id"],)).fetchone()
            if not existing:
                raise ValueError(f"Work order {upd['wo_id']} not found for Scenario E merge")
            old_status = existing["status"]
            preserved_owner = existing["assignee_role"]
            conn.execute(
                """
                UPDATE work_orders
                SET status = ?, closed_at = ?, resolution_code = ?, notes = ?
                WHERE wo_id = ?
                """,
                (
                    upd["status"],
                    upd.get("closed_at"),
                    upd.get("resolution_code"),
                    upd.get("notes"),
                    upd["wo_id"],
                ),
            )
            conn.execute(
                """
                INSERT INTO case_audit(wo_id, ts, actor, action, from_status, to_status, assignee_role, resolution_code, notes)
                VALUES (?, ?, 'scenario_e_replay', 'case_closed', ?, ?, ?, ?, ?)
                """,
                (
                    upd["wo_id"],
                    upd.get("closed_at") or utc_now_iso(),
                    old_status,
                    upd["status"],
                    preserved_owner,
                    upd.get("resolution_code"),
                    upd.get("notes"),
                ),
            )
            conn.commit()
        finally:
            conn.close()

    acc, rej = ingest_metrics_csv(csv_path, source_tag="scenario_e", db_path=db_path)
    record_active_scenario("E", db_path)
    bump_state_version()
    metrics.inc_case_transition()
    metrics.log_event(
        "INFO",
        "scenario",
        "scenario_e_replayed",
        {"wo_id": upd["wo_id"], "new_status": upd["status"], "normalized_rows": acc},
    )
    return {
        "scenario_id": "E",
        "applied_files": ["work_order_update.json", "dma_metrics_normalize.csv"],
        "ingested_rows": 1 + acc,
        "rejected_rows": len(rej),
        "summary": (
            f"Merged {upd['wo_id']} closure (preserving owner) into audit history and ingested "
            "normalized DMA-GUL-014 metrics (night flow 21.5 -> 18.9 kL/h); priority queue refreshed."
        ),
    }


def replay_scenario(scenario_id: str, reset_first: bool = False, db_path: Path = DB_PATH) -> Dict[str, Any]:
    sid = scenario_id.strip().upper()
    if reset_first:
        load_baseline_data(db_path=db_path, extend_history=True)

    if sid == "A":
        p = SCENARIOS_DIR / "scenario_a_billing_spike" / "dma_metrics_overlay.csv"
        acc, rej = ingest_metrics_csv(p, source_tag="scenario_a", db_path=db_path)
        record_active_scenario("A", db_path)
        return {
            "scenario_id": "A",
            "applied_files": [p.name],
            "ingested_rows": acc,
            "rejected_rows": len(rej),
            "summary": (
                "Replayed Scenario A on DMA-JTR-002 (metered consumption spiked to 612 kL while inflow stayed flat "
                "at 462 kL, producing -150 kL apparent loss with billing_batch flag). Classified as billing artifact, not physical leak."
            ),
        }

    if sid == "B":
        rep_p = SCENARIOS_DIR / "scenario_b_report_flood" / "citizen_reports_burst.csv"
        met_p = SCENARIOS_DIR / "scenario_b_report_flood" / "dma_metrics_overlay.csv"
        acc_r, rej_r = ingest_reports_csv(rep_p, source_tag="scenario_b", db_path=db_path)
        acc_m, rej_m = ingest_metrics_csv(met_p, source_tag="scenario_b", db_path=db_path)
        record_active_scenario("B", db_path)
        metrics.log_event("INFO", "scenario", "scenario_b_replayed", {"reports": acc_r, "metrics": acc_m})
        return {
            "scenario_id": "B",
            "applied_files": [rep_p.name, met_p.name],
            "ingested_rows": acc_r + acc_m,
            "rejected_rows": len(rej_r) + len(rej_m),
            "summary": (
                "Replayed Scenario B: ingested 10 Dhanmondi-27 citizen burst reports against flat DMA-DHN-003 SCADA "
                "metrics. Citizen NLP deduplicates burst and Fusion Policy triggers verification-first with lowered hydraulic confidence."
            ),
        }

    if sid == "C":
        return _apply_scenario_c(db_path=db_path)

    if sid in ("BC", "B+C"):
        res_b = replay_scenario("B", reset_first=False, db_path=db_path)
        res_c = _apply_scenario_c(db_path=db_path)
        return {
            "scenario_id": "BC",
            "applied_files": res_b["applied_files"] + res_c["applied_files"],
            "ingested_rows": res_b["ingested_rows"] + res_c["ingested_rows"],
            "rejected_rows": res_b["rejected_rows"] + res_c["rejected_rows"],
            "summary": (
                "Replayed combined tie-breaker Scenarios B + C on the same baseline: DMA-DHN-003 shows report-driven "
                "suspicion against live flat SCADA while DMA-GUL-014 (stale) and DMA-MDP-007 (offline) enter degraded mode."
            ),
        }

    if sid == "D":
        p = SCENARIOS_DIR / "scenario_d_combined_stress" / "dma_metrics_overlay.csv"
        acc, rej = ingest_metrics_csv(p, source_tag="scenario_d", db_path=db_path)
        record_active_scenario("D", db_path)
        return {
            "scenario_id": "D",
            "applied_files": [p.name],
            "ingested_rows": acc,
            "rejected_rows": len(rej),
            "summary": (
                "Replayed Scenario D on DMA-MDP-007: persistent night-flow leak (24.3 kL/h) overlaid with daytime "
                "heat demand surge (metered 598 kL, inflow 765 kL). Fusion emits combined multi-cause narrative."
            ),
        }

    if sid == "E":
        return _apply_scenario_e(db_path=db_path)

    raise ValueError(f"Unsupported scenario_id '{scenario_id}'. Expected one of: A, B, C, D, E, BC.")
