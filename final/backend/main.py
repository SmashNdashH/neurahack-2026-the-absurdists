import csv
import io
import json
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from .config import APP_VERSION, BASE_DIR, DB_PATH, MODEL_VERSION, POLICY_VERSION, SAMPLES_DIR
from .db import (
    _DB_LOCK,
    bump_state_version,
    fetch_all,
    fetch_one,
    get_active_scenarios,
    get_connection,
    get_state,
    init_db,
)
from .fusion.policy import compute_fused_queue, simulate_policy_what_if
from .intelligence.validation import get_intelligence_validation_report
from .ingest.loader import load_baseline_data, replay_scenario, run_invalid_ingest_test
from .ingest.validators import (
    normalize_and_validate_citizen_report,
    normalize_and_validate_dma_metric,
)
from .observability import metrics, redact_pii, utc_now_iso
from .resilience import resilience


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db(DB_PATH)
    existing = fetch_all("SELECT dma_id FROM dma_master", db_path=DB_PATH)
    if not existing:
        load_baseline_data(db_path=DB_PATH, extend_history=True)
    # Prime cached snapshot for read-only resilience fallback
    compute_fused_queue(db_path=DB_PATH)
    yield


app = FastAPI(
    title="NRW Command - Water Loss & Leak Prioritization Platform",
    version=APP_VERSION,
    description="Multi-signal NRW decision intelligence, conflict-aware fusion, case workflow, and observability API.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ObserveASGIMiddleware:
    """Pure ASGI observability middleware (zero BaseHTTPMiddleware stream overhead)."""

    def __init__(self, asgi_app):
        self.asgi_app = asgi_app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.asgi_app(scope, receive, send)
            return
        t0 = time.perf_counter()
        status_holder = [200]
        path = scope.get("path", "")

        async def _send(message):
            if message["type"] == "http.response.start":
                status_holder[0] = message["status"]
                latency_ms = (time.perf_counter() - t0) * 1000.0
                headers = list(message.get("headers", []))
                headers.append((b"x-process-time-ms", f"{latency_ms:.2f}".encode("ascii")))
                headers.append((b"x-policy-version", POLICY_VERSION.encode("ascii")))
                headers.append((b"x-model-version", MODEL_VERSION.encode("ascii")))
                message = {**message, "headers": headers}
            await send(message)

        await self.asgi_app(scope, receive, _send)
        latency_ms = (time.perf_counter() - t0) * 1000.0
        if not path.startswith("/metrics"):
            metrics.record_http(path, status_holder[0], latency_ms)


app.add_middleware(ObserveASGIMiddleware)


class CreateCaseRequest(BaseModel):
    dma_id: str
    type: str = Field(default="suspected_leak")
    priority_hint: str = Field(default="high")
    sla_hours_remaining: float = Field(default=24.0)
    assignee_role: Optional[str] = Field(default=None)
    actor: str = Field(default="control_room_coordinator")
    notes: Optional[str] = Field(default=None)


class UpdateCaseRequest(BaseModel):
    status: str
    assignee_role: Optional[str] = Field(default=None)
    actor: str = Field(default="control_room_coordinator")
    resolution_code: Optional[str] = Field(default=None)
    notes: Optional[str] = Field(default=None)


class ScenarioReplayRequest(BaseModel):
    reset_first: bool = False


class ResilienceUpdateRequest(BaseModel):
    model_service_down: Optional[bool] = None
    disabled_roles: Optional[List[str]] = None
    db_read_only_snapshot: Optional[bool] = None


class CustomIngestRequest(BaseModel):
    record_type: str = Field(description="dma_metric or citizen_report")
    records: List[Dict[str, Any]]


class CsvUploadRequest(BaseModel):
    record_type: str = Field(description="dma_metric or citizen_report")
    csv_text: str = Field(description="Raw UTF-8 CSV content with header row")
    filename: str = Field(default="uploaded.csv")


class SimulateQueueRequest(BaseModel):
    weights: Optional[Dict[str, float]] = Field(
        default=None,
        description="Optional custom weights for temporal_nrw, hydraulic_stress, citizen_nlp, impact_ranker",
    )
    extra_night_crews: int = Field(default=0, ge=0, le=3)
    disabled_roles: Optional[List[str]] = Field(default=None)


@app.get("/")
async def api_root() -> Dict[str, Any]:
    return {
        "service": "NRW Command - Water Loss & Leak Prioritization Platform API",
        "status": "ok",
        "version": APP_VERSION,
        "policy_version": POLICY_VERSION,
        "model_version": MODEL_VERSION,
        "operator_workbench_urls": {
            "dev_ui": "http://localhost:5173",
            "docker_ui": "http://localhost:3000",
        },
        "endpoints": {
            "interactive_swagger_docs": "/docs",
            "health": "/health",
            "prometheus_metrics": "/metrics",
            "priority_queue": "/api/queue",
            "what_if_policy_simulator": "/api/queue/simulate",
            "bulk_csv_upload_ingest": "/api/ingest/upload",
            "spatial_map": "/api/map",
            "cases": "/api/cases",
            "intelligence_validation_and_ablation": "/api/intelligence/validation",
            "observability_summary": "/api/observability/summary",
            "resilience_controls": "/api/resilience",
            "logs": "/api/logs",
        },
    }


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    faults = resilience.get_state()
    global_ingest = get_state("global_ingest_status", "ok", db_path=DB_PATH)
    disabled = set(faults["disabled_roles"])
    model_down = faults["model_service_down"]
    db_ro = faults["db_read_only_snapshot"]

    components = {
        "database": "read_only_snapshot" if db_ro else "ok",
        "ingest": global_ingest,
        "temporal_nrw": "down" if (model_down or "temporal_nrw" in disabled) else "ok",
        "hydraulic_stress": "down" if (model_down or "hydraulic_stress" in disabled) else "ok",
        "citizen_nlp": "down" if (model_down or "citizen_nlp" in disabled) else "ok",
        "impact_ranker": "down" if (model_down or "impact_ranker" in disabled) else "ok",
        "fusion_policy": "ok",
    }
    degraded = any(v != "ok" for v in components.values())
    return {
        "status": "degraded" if degraded else "ok",
        "version": APP_VERSION,
        "policy_version": POLICY_VERSION,
        "model_version": MODEL_VERSION,
        "fusion_method": "jev_structured_local_policy",
        "active_scenarios": get_active_scenarios(db_path=DB_PATH),
        "global_ingest_status": global_ingest,
        "fallback_ranker_active": model_down,
        "components": components,
        "uptime_sec": round(time.time() - metrics.started_at, 1),
    }


@app.get("/metrics", response_class=PlainTextResponse)
async def prometheus_metrics() -> str:
    return metrics.render_prometheus()


@app.get("/api/queue")
@app.get("/api/prioritize")
async def get_priority_queue(fresh: bool = False) -> Dict[str, Any]:
    return compute_fused_queue(db_path=DB_PATH, force_fresh=fresh)


@app.post("/api/queue/simulate")
async def simulate_queue_what_if(req: SimulateQueueRequest) -> Dict[str, Any]:
    return simulate_policy_what_if(
        db_path=DB_PATH,
        weights=req.weights,
        extra_night_crews=req.extra_night_crews,
        disabled_roles=req.disabled_roles,
    )


@app.get("/api/dmas/{dma_id}")
async def get_dma_detail(dma_id: str) -> Dict[str, Any]:
    dma = fetch_one("SELECT * FROM dma_master WHERE dma_id = ?", (dma_id,), db_path=DB_PATH)
    if not dma:
        raise HTTPException(status_code=404, detail=f"DMA '{dma_id}' not found")

    queue = compute_fused_queue(db_path=DB_PATH)
    ranked_item = next((it for it in queue["items"] if it["dma_id"] == dma_id), None)

    metrics_rows = fetch_all(
        """
        SELECT id, dma_id, ts, metered_consumption_kl, night_flow_kl_h, inflow_kl,
               data_quality_flags, is_synthetic_baseline, overlay_ts, source_tag
        FROM dma_metrics WHERE dma_id = ? ORDER BY ts ASC, id ASC
        """,
        (dma_id,),
        db_path=DB_PATH,
    )
    for row in metrics_rows:
        row["data_quality_flags"] = json.loads(row["data_quality_flags"])
        row["apparent_loss_kl"] = round(float(row["inflow_kl"]) - float(row["metered_consumption_kl"]), 2)
        row["is_synthetic_baseline"] = bool(row["is_synthetic_baseline"])

    pressure_rows = fetch_all(
        "SELECT * FROM pressure_events WHERE dma_id = ? ORDER BY ts_start DESC",
        (dma_id,),
        db_path=DB_PATH,
    )
    sensor_rows = fetch_all("SELECT * FROM sensor_status WHERE dma_id = ?", (dma_id,), db_path=DB_PATH)
    sites = fetch_all("SELECT * FROM critical_sites WHERE dma_id = ?", (dma_id,), db_path=DB_PATH)
    work_orders = fetch_all("SELECT * FROM work_orders WHERE dma_id = ? ORDER BY opened_at DESC", (dma_id,), db_path=DB_PATH)
    for wo in work_orders:
        wo["audit"] = fetch_all(
            "SELECT * FROM case_audit WHERE wo_id = ? ORDER BY id DESC",
            (wo["wo_id"],),
            db_path=DB_PATH,
        )

    dedup_reports = (
        ranked_item["role_scores"]["citizen_nlp"].get("signals", {}).get("reports", [])
        if ranked_item and ranked_item["role_scores"]["citizen_nlp"]["available"]
        else fetch_all("SELECT * FROM citizen_reports WHERE dma_id_hint = ? ORDER BY ts DESC", (dma_id,), db_path=DB_PATH)
    )

    return {
        "dma": dma,
        "ranked_summary": ranked_item,
        "metrics_history": metrics_rows,
        "pressure_events": pressure_rows,
        "sensors": sensor_rows,
        "critical_sites": sites,
        "citizen_reports": dedup_reports,
        "work_orders": work_orders,
    }


@app.get("/api/map")
async def get_map_data() -> Dict[str, Any]:
    queue = compute_fused_queue(db_path=DB_PATH)
    by_dma = {it["dma_id"]: it for it in queue["items"]}

    geojson_path = SAMPLES_DIR / "dma_boundaries.geojson"
    with open(geojson_path, encoding="utf-8") as f:
        geojson = json.load(f)

    polygon_dmas = set()
    for feat in geojson.get("features", []):
        d_id = feat.get("properties", {}).get("dma_id")
        if d_id in by_dma:
            polygon_dmas.add(d_id)
            it = by_dma[d_id]
            feat["properties"].update(
                {
                    "rank": it["rank"],
                    "priority_score": it["priority_score"],
                    "priority_band": it["priority_band"],
                    "pattern_type": it["pattern_type"],
                    "confidence_label": it["confidence_label"],
                    "degraded_mode": it["degraded_mode"],
                    "conflict_detected": it["conflict_detected"],
                    "has_official_polygon": True,
                }
            )

    sites = fetch_all("SELECT * FROM critical_sites", db_path=DB_PATH)
    return {
        "geojson": geojson,
        "dmas": [
            {
                "dma_id": it["dma_id"],
                "name": it["dma_name"],
                "zone_code": it["zone_code"],
                "lat": it["centroid_lat"],
                "lon": it["centroid_lon"],
                "rank": it["rank"],
                "priority_score": it["priority_score"],
                "priority_band": it["priority_band"],
                "pattern_type": it["pattern_type"],
                "pattern_label": it["pattern_label"],
                "confidence_label": it["confidence_label"],
                "confidence_score": it["confidence_score"],
                "degraded_mode": it["degraded_mode"],
                "sensor_status": it["sensor_status"],
                "conflict_detected": it["conflict_detected"],
                "has_official_polygon": it["dma_id"] in polygon_dmas,
            }
            for it in queue["items"]
        ],
        "critical_sites": sites,
    }


@app.get("/api/cases")
async def list_cases() -> Dict[str, Any]:
    wos = fetch_all("SELECT * FROM work_orders ORDER BY opened_at DESC", db_path=DB_PATH)
    for wo in wos:
        wo["audit"] = fetch_all(
            "SELECT * FROM case_audit WHERE wo_id = ? ORDER BY id DESC",
            (wo["wo_id"],),
            db_path=DB_PATH,
        )
    crews = fetch_all("SELECT * FROM crews ORDER BY crew_id", db_path=DB_PATH)
    return {"cases": wos, "crews": crews}


@app.post("/api/cases")
async def create_case(req: CreateCaseRequest) -> Dict[str, Any]:
    if resilience.get_state()["db_read_only_snapshot"]:
        raise HTTPException(status_code=503, detail="Database is in degraded read-only snapshot mode; writes paused safely.")

    dma = fetch_one("SELECT dma_id FROM dma_master WHERE dma_id = ?", (req.dma_id,), db_path=DB_PATH)
    if not dma:
        raise HTTPException(status_code=400, detail=f"Unknown dma_id '{req.dma_id}'")
    allowed_types = {"suspected_leak", "meter_audit", "pressure_survey", "illegal_connection_review"}
    if req.type not in allowed_types:
        raise HTTPException(status_code=400, detail=f"Invalid case type '{req.type}'")

    wo_id = f"WO-{uuid.uuid4().hex[:4].upper()}"
    ts = utc_now_iso()
    status = "assigned" if req.assignee_role else "open"
    safe_notes = redact_pii(req.notes or "")

    with _DB_LOCK:
        conn = get_connection(DB_PATH)
        try:
            conn.execute(
                """
                INSERT INTO work_orders(wo_id, dma_id, opened_at, type, status, priority_hint, sla_hours_remaining, assignee_role, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (wo_id, req.dma_id, ts, req.type, status, req.priority_hint, req.sla_hours_remaining, req.assignee_role, safe_notes),
            )
            conn.execute(
                """
                INSERT INTO case_audit(wo_id, ts, actor, action, from_status, to_status, assignee_role, resolution_code, notes)
                VALUES (?, ?, ?, 'created', NULL, ?, ?, NULL, ?)
                """,
                (wo_id, ts, redact_pii(req.actor), status, req.assignee_role, safe_notes or "Case opened by operator"),
            )
            conn.commit()
        finally:
            conn.close()

    bump_state_version()
    metrics.inc_case_transition()
    metrics.log_event("INFO", "cases", "case_created", {"wo_id": wo_id, "dma_id": req.dma_id, "status": status, "owner": req.assignee_role})
    wo = fetch_one("SELECT * FROM work_orders WHERE wo_id = ?", (wo_id,), db_path=DB_PATH)
    wo["audit"] = fetch_all("SELECT * FROM case_audit WHERE wo_id = ? ORDER BY id DESC", (wo_id,), db_path=DB_PATH)
    return {"case": wo}


@app.patch("/api/cases/{wo_id}")
async def update_case(wo_id: str, req: UpdateCaseRequest) -> Dict[str, Any]:
    if resilience.get_state()["db_read_only_snapshot"]:
        raise HTTPException(status_code=503, detail="Database is in degraded read-only snapshot mode; writes paused safely.")

    allowed_statuses = {"open", "assigned", "in_progress", "escalated", "closed"}
    if req.status not in allowed_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status '{req.status}'. Allowed: {sorted(allowed_statuses)}")

    existing = fetch_one("SELECT * FROM work_orders WHERE wo_id = ?", (wo_id,), db_path=DB_PATH)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Case '{wo_id}' not found")

    old_status = existing["status"]
    new_owner = req.assignee_role if req.assignee_role is not None else existing["assignee_role"]
    if isinstance(new_owner, str) and not new_owner.strip():
        new_owner = None
    if req.status == "assigned" and not new_owner:
        raise HTTPException(
            status_code=400,
            detail="Assigning a case requires a non-empty assignee_role owner.",
        )
    ts = utc_now_iso()
    closed_at = ts if req.status == "closed" else existing["closed_at"]
    res_code = req.resolution_code if req.resolution_code is not None else existing["resolution_code"]
    safe_notes = redact_pii(req.notes) if req.notes is not None else existing["notes"]

    with _DB_LOCK:
        conn = get_connection(DB_PATH)
        try:
            conn.execute(
                """
                UPDATE work_orders
                SET status = ?, assignee_role = ?, closed_at = ?, resolution_code = ?, notes = ?
                WHERE wo_id = ?
                """,
                (req.status, new_owner, closed_at, res_code, safe_notes, wo_id),
            )
            conn.execute(
                """
                INSERT INTO case_audit(wo_id, ts, actor, action, from_status, to_status, assignee_role, resolution_code, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    wo_id,
                    ts,
                    redact_pii(req.actor),
                    f"transition_{old_status}_to_{req.status}",
                    old_status,
                    req.status,
                    new_owner,
                    res_code,
                    safe_notes or f"Status changed to {req.status}",
                ),
            )
            conn.commit()
        finally:
            conn.close()

    bump_state_version()
    metrics.inc_case_transition()
    metrics.log_event(
        "INFO",
        "cases",
        "case_transition",
        {"wo_id": wo_id, "from": old_status, "to": req.status, "owner": new_owner, "actor": req.actor},
    )
    updated = fetch_one("SELECT * FROM work_orders WHERE wo_id = ?", (wo_id,), db_path=DB_PATH)
    updated["audit"] = fetch_all("SELECT * FROM case_audit WHERE wo_id = ? ORDER BY id DESC", (wo_id,), db_path=DB_PATH)
    return {"case": updated}


@app.get("/api/cases/{wo_id}/audit")
async def export_case_audit(wo_id: str) -> Dict[str, Any]:
    wo = fetch_one("SELECT * FROM work_orders WHERE wo_id = ?", (wo_id,), db_path=DB_PATH)
    if not wo:
        raise HTTPException(status_code=404, detail=f"Case '{wo_id}' not found")
    audit = fetch_all("SELECT * FROM case_audit WHERE wo_id = ? ORDER BY id ASC", (wo_id,), db_path=DB_PATH)
    return {
        "exported_at": utc_now_iso(),
        "policy_version": POLICY_VERSION,
        "case": wo,
        "audit_trail": audit,
    }


@app.post("/api/scenarios/{scenario_id}/replay")
async def api_replay_scenario(scenario_id: str, req: Optional[ScenarioReplayRequest] = None) -> Dict[str, Any]:
    if resilience.get_state()["db_read_only_snapshot"]:
        raise HTTPException(status_code=503, detail="Database is in degraded read-only snapshot mode.")
    try:
        res = replay_scenario(scenario_id, reset_first=(req.reset_first if req else False), db_path=DB_PATH)
        queue = compute_fused_queue(db_path=DB_PATH)
        return {**res, "queue": queue}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/scenarios/reset")
async def api_reset_baseline() -> Dict[str, Any]:
    counts = load_baseline_data(db_path=DB_PATH, extend_history=True)
    queue = compute_fused_queue(db_path=DB_PATH)
    return {"status": "reset_complete", "loaded_counts": counts, "queue": queue}


@app.post("/api/ingest/invalid-test")
async def api_run_invalid_ingest() -> Dict[str, Any]:
    return run_invalid_ingest_test(db_path=DB_PATH)


def _ingest_record_batch(
    record_type: str,
    records: List[Dict[str, Any]],
    source_file: str,
) -> Dict[str, Any]:
    known = {r["dma_id"] for r in fetch_all("SELECT dma_id FROM dma_master", db_path=DB_PATH)}
    accepted = 0
    rejected: List[Dict[str, Any]] = []

    with _DB_LOCK:
        conn = get_connection(DB_PATH)
        try:
            for idx, raw in enumerate(records, start=1):
                if record_type == "dma_metric":
                    rec, errs = normalize_and_validate_dma_metric(raw, known)
                    if errs or rec is None:
                        safe_raw = {k: redact_pii(str(v)) for k, v in raw.items()}
                        conn.execute(
                            "INSERT INTO ingest_rejections(ts, source_file, row_number, raw_row, errors) VALUES (?, ?, ?, ?, ?)",
                            (utc_now_iso(), source_file, idx, json.dumps(safe_raw), json.dumps(errs)),
                        )
                        metrics.inc_ingest(rejected=1)
                        metrics.log_event("WARN", "ingest", "api_record_rejected", {"source": source_file, "row": idx, "errors": errs})
                        rejected.append({"row": idx, "errors": errs})
                        continue
                    conn.execute(
                        """
                        INSERT INTO dma_metrics(dma_id, ts, metered_consumption_kl, night_flow_kl_h, inflow_kl, data_quality_flags, ground_truth_tag, is_synthetic_baseline, source_tag)
                        VALUES (?, ?, ?, ?, ?, ?, NULL, 0, 'api_live')
                        ON CONFLICT(dma_id, ts, source_tag) DO UPDATE SET
                            metered_consumption_kl=excluded.metered_consumption_kl,
                            night_flow_kl_h=excluded.night_flow_kl_h,
                            inflow_kl=excluded.inflow_kl,
                            data_quality_flags=excluded.data_quality_flags
                        """,
                        (rec["dma_id"], rec["ts"], rec["metered_consumption_kl"], rec["night_flow_kl_h"], rec["inflow_kl"], json.dumps(rec["data_quality_flags"])),
                    )
                    accepted += 1
                elif record_type == "citizen_report":
                    rec, errs = normalize_and_validate_citizen_report(raw)
                    if errs or rec is None:
                        safe_raw = {k: redact_pii(str(v)) for k, v in raw.items()}
                        conn.execute(
                            "INSERT INTO ingest_rejections(ts, source_file, row_number, raw_row, errors) VALUES (?, ?, ?, ?, ?)",
                            (utc_now_iso(), source_file, idx, json.dumps(safe_raw), json.dumps(errs)),
                        )
                        metrics.inc_ingest(rejected=1)
                        metrics.log_event("WARN", "ingest", "api_record_rejected", {"source": source_file, "row": idx, "errors": errs})
                        rejected.append({"row": idx, "errors": errs})
                        continue
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO citizen_reports(report_id, ts, channel, text, language, landmark, dma_id_hint, lat, lon, duplicate_of, source_tag)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'api_live')
                        """,
                        (rec["report_id"], rec["ts"], rec["channel"], redact_pii(rec["text"]), rec["language"], rec["landmark"], rec["dma_id_hint"], rec["lat"], rec["lon"], rec["duplicate_of"]),
                    )
                    accepted += 1
                else:
                    raise HTTPException(status_code=400, detail=f"Unsupported record_type '{record_type}'")
            conn.commit()
        finally:
            conn.close()

    if accepted:
        bump_state_version()
        metrics.inc_ingest(accepted=accepted)
    return {"accepted": accepted, "rejected": len(rejected), "rejections": rejected}


@app.post("/api/ingest/records")
async def api_ingest_records(req: CustomIngestRequest) -> Dict[str, Any]:
    if resilience.get_state()["db_read_only_snapshot"]:
        raise HTTPException(status_code=503, detail="Database is in degraded read-only snapshot mode.")
    return _ingest_record_batch(req.record_type, req.records, source_file="api_ingest")


@app.post("/api/ingest/upload")
async def api_upload_csv(req: CsvUploadRequest) -> Dict[str, Any]:
    if resilience.get_state()["db_read_only_snapshot"]:
        raise HTTPException(status_code=503, detail="Database is in degraded read-only snapshot mode.")
    cleaned_csv = (req.csv_text or "").lstrip("\ufeff").strip()
    if not cleaned_csv:
        raise HTTPException(status_code=400, detail="Empty csv_text payload")
    reader = csv.DictReader(io.StringIO(cleaned_csv))
    rows = [dict(r) for r in reader]
    if not rows:
        raise HTTPException(status_code=400, detail="CSV contained header only and zero data rows")
    res = _ingest_record_batch(req.record_type, rows, source_file=redact_pii(req.filename or "uploaded.csv"))
    queue = compute_fused_queue(db_path=DB_PATH)
    return {**res, "filename": req.filename, "total_rows": len(rows), "queue": queue}


@app.get("/api/resilience")
async def get_resilience() -> Dict[str, Any]:
    return resilience.get_state()


@app.post("/api/resilience")
async def set_resilience(req: ResilienceUpdateRequest) -> Dict[str, Any]:
    state = resilience.update(
        model_service_down=req.model_service_down,
        disabled_roles=req.disabled_roles,
        db_read_only_snapshot=req.db_read_only_snapshot,
    )
    metrics.log_event("WARN", "resilience", "fault_mode_updated", state)
    queue = compute_fused_queue(db_path=DB_PATH)
    return {"resilience": state, "queue": queue}


@app.get("/api/logs")
async def get_logs(limit: int = 80, component: Optional[str] = None) -> Dict[str, Any]:
    return {"logs": metrics.get_recent_logs(limit=limit, component=component)}


@app.get("/api/intelligence/validation")
async def get_intelligence_validation() -> Dict[str, Any]:
    return get_intelligence_validation_report(db_path=DB_PATH)


@app.get("/api/observability/summary")
async def observability_summary() -> Dict[str, Any]:
    rejections = fetch_all(
        "SELECT id, ts, source_file, row_number, raw_row, errors FROM ingest_rejections ORDER BY id DESC LIMIT 30",
        db_path=DB_PATH,
    )
    for r in rejections:
        r["raw_row"] = json.loads(r["raw_row"])
        r["errors"] = json.loads(r["errors"])

    load_test_json_path = BASE_DIR / "load_test" / "latest_load_test.json"
    load_test_results = None
    if load_test_json_path.exists():
        try:
            with open(load_test_json_path, encoding="utf-8") as f:
                load_test_results = json.load(f)
        except Exception:
            load_test_results = None

    return {
        "metrics": metrics.summary(),
        "recent_rejections": rejections,
        "recent_logs": metrics.get_recent_logs(limit=50),
        "load_test_results": load_test_results,
    }
