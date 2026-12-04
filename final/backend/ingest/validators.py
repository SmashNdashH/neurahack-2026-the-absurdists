import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

from jsonschema import Draft202012Validator, FormatChecker

from ..config import ALLOWED_QUALITY_FLAGS, SCHEMAS_DIR
from ..observability import redact_pii


def is_valid_utc_iso(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    s = value.strip()
    if not (s.endswith("Z") or "+" in s[10:] or "-" in s[10:]):
        return False
    try:
        datetime.fromisoformat(s.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def _make_format_checker() -> FormatChecker:
    checker = FormatChecker()

    @checker.checks("date-time")
    def _check_datetime(val: Any) -> bool:
        if not isinstance(val, str):
            return True
        return is_valid_utc_iso(val)

    return checker


_FORMAT_CHECKER = _make_format_checker()


@lru_cache(maxsize=16)
def load_validator(schema_name: str) -> Draft202012Validator:
    schema_path = SCHEMAS_DIR / f"{schema_name}.schema.json"
    with open(schema_path, encoding="utf-8") as f:
        schema = json.load(f)
    return Draft202012Validator(schema, format_checker=_FORMAT_CHECKER)


def clean_nullable_str(val: Any) -> str | None:
    if val is None:
        return None
    s = str(val).strip()
    if s == "" or s.lower() == "null" or s.lower() == "none":
        return None
    return s


def parse_float(val: Any, field_name: str, required: bool = True) -> Tuple[float | None, str | None]:
    if val is None or str(val).strip() == "" or str(val).strip().lower() == "null":
        if required:
            return None, f"missing required numeric field '{field_name}'"
        return None, None
    try:
        return float(str(val).strip()), None
    except ValueError:
        return None, f"field '{field_name}' is not a valid number: {val!r}"


def parse_int(val: Any, field_name: str, required: bool = False) -> Tuple[int | None, str | None]:
    if val is None or str(val).strip() == "" or str(val).strip().lower() == "null":
        if required:
            return None, f"missing required integer field '{field_name}'"
        return None, None
    try:
        return int(float(str(val).strip())), None
    except ValueError:
        return None, f"field '{field_name}' is not a valid integer: {val!r}"


def parse_quality_flags(raw: Any) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    if isinstance(raw, list):
        tokens = [str(x).strip() for x in raw if str(x).strip()]
    else:
        s = clean_nullable_str(raw)
        if not s:
            return [], ["missing required 'data_quality_flags'"]
        tokens = [tok.strip() for tok in s.split("|") if tok.strip()]
    if not tokens:
        errors.append("empty 'data_quality_flags'")
    for tok in tokens:
        if tok not in ALLOWED_QUALITY_FLAGS:
            errors.append(f"invalid data_quality_flag '{tok}' (allowed: {sorted(ALLOWED_QUALITY_FLAGS)})")
    return tokens, errors


def validate_json_schema(schema_name: str, record: Dict[str, Any]) -> List[str]:
    validator = load_validator(schema_name)
    errs: List[str] = []
    for err in sorted(validator.iter_errors(record), key=lambda e: list(e.path)):
        path = ".".join(str(p) for p in err.path) or "(root)"
        errs.append(f"schema[{schema_name}] {path}: {err.message}")
    return errs


def normalize_and_validate_dma_metric(
    raw_row: Dict[str, Any], known_dmas: Set[str]
) -> Tuple[Dict[str, Any] | None, List[str]]:
    errors: List[str] = []
    dma_id = clean_nullable_str(raw_row.get("dma_id"))
    if not dma_id:
        errors.append("missing required 'dma_id'")
    elif known_dmas and dma_id not in known_dmas:
        errors.append(f"unknown dma_id '{dma_id}' not present in dma_master")

    ts = clean_nullable_str(raw_row.get("ts"))
    if not ts or not is_valid_utc_iso(ts):
        errors.append(f"invalid UTC ISO-8601 timestamp 'ts': {raw_row.get('ts')!r}")

    metered, e1 = parse_float(raw_row.get("metered_consumption_kl"), "metered_consumption_kl", required=True)
    night_flow, e2 = parse_float(raw_row.get("night_flow_kl_h"), "night_flow_kl_h", required=True)
    inflow, e3 = parse_float(raw_row.get("inflow_kl"), "inflow_kl", required=True)
    for e in (e1, e2, e3):
        if e:
            errors.append(e)

    flags, flag_errs = parse_quality_flags(raw_row.get("data_quality_flags"))
    errors.extend(flag_errs)

    if errors:
        return None, errors

    record = {
        "dma_id": dma_id,
        "ts": ts,
        "metered_consumption_kl": metered,
        "night_flow_kl_h": night_flow,
        "inflow_kl": inflow,
        "data_quality_flags": flags,
        "ground_truth_tag": clean_nullable_str(raw_row.get("ground_truth_tag")),
    }
    schema_errs = validate_json_schema("dma_metrics", record)
    if schema_errs:
        return None, schema_errs
    return record, []


def normalize_and_validate_citizen_report(raw_row: Dict[str, Any]) -> Tuple[Dict[str, Any] | None, List[str]]:
    errors: List[str] = []
    report_id = clean_nullable_str(raw_row.get("report_id"))
    ts = clean_nullable_str(raw_row.get("ts"))
    channel = clean_nullable_str(raw_row.get("channel"))
    text = clean_nullable_str(raw_row.get("text"))
    language = clean_nullable_str(raw_row.get("language")) or "mixed"
    lat, e_lat = parse_float(raw_row.get("lat"), "lat", required=False)
    lon, e_lon = parse_float(raw_row.get("lon"), "lon", required=False)
    for e in (e_lat, e_lon):
        if e:
            errors.append(e)
    if not report_id:
        errors.append("missing required 'report_id'")
    if not ts or not is_valid_utc_iso(ts):
        errors.append(f"invalid UTC timestamp 'ts': {raw_row.get('ts')!r}")
    if not text:
        errors.append("missing required 'text'")
    if errors:
        return None, errors

    record = {
        "report_id": report_id,
        "ts": ts,
        "channel": channel,
        "text": redact_pii(text),
        "language": language,
        "landmark": clean_nullable_str(raw_row.get("landmark")),
        "dma_id_hint": clean_nullable_str(raw_row.get("dma_id_hint")),
        "lat": lat,
        "lon": lon,
        "duplicate_of": clean_nullable_str(raw_row.get("duplicate_of")),
    }
    schema_errs = validate_json_schema("citizen_reports", record)
    if schema_errs:
        return None, schema_errs
    return record, []


def normalize_and_validate_work_order(
    raw_row: Dict[str, Any], known_dmas: Set[str]
) -> Tuple[Dict[str, Any] | None, List[str]]:
    errors: List[str] = []
    wo_id = clean_nullable_str(raw_row.get("wo_id"))
    dma_id = clean_nullable_str(raw_row.get("dma_id"))
    opened_at = clean_nullable_str(raw_row.get("opened_at"))
    wo_type = clean_nullable_str(raw_row.get("type"))
    status = clean_nullable_str(raw_row.get("status"))
    priority_hint = clean_nullable_str(raw_row.get("priority_hint")) or "medium"
    sla, e_sla = parse_float(raw_row.get("sla_hours_remaining"), "sla_hours_remaining", required=False)
    if e_sla:
        errors.append(e_sla)
    if not dma_id or (known_dmas and dma_id not in known_dmas):
        errors.append(f"unknown or missing dma_id: {dma_id!r}")
    if not opened_at or not is_valid_utc_iso(opened_at):
        errors.append(f"invalid opened_at timestamp: {opened_at!r}")
    if errors:
        return None, errors

    record: Dict[str, Any] = {
        "wo_id": wo_id,
        "dma_id": dma_id,
        "opened_at": opened_at,
        "type": wo_type,
        "status": status,
        "priority_hint": priority_hint,
        "sla_hours_remaining": sla if sla is not None else 48.0,
        "assignee_role": clean_nullable_str(raw_row.get("assignee_role")),
        "closed_at": clean_nullable_str(raw_row.get("closed_at")),
        "resolution_code": clean_nullable_str(raw_row.get("resolution_code")),
        "notes": clean_nullable_str(raw_row.get("notes")),
    }
    schema_errs = validate_json_schema("work_orders", record)
    if schema_errs:
        return None, schema_errs
    return record, []


def normalize_and_validate_pressure_event(
    raw_row: Dict[str, Any], known_dmas: Set[str]
) -> Tuple[Dict[str, Any] | None, List[str]]:
    errors: List[str] = []
    dma_id = clean_nullable_str(raw_row.get("dma_id"))
    if not dma_id or (known_dmas and dma_id not in known_dmas):
        errors.append(f"unknown or missing dma_id: {dma_id!r}")
    pressure_kpa, e_p = parse_float(raw_row.get("pressure_kpa"), "pressure_kpa", required=True)
    if e_p:
        errors.append(e_p)
    if errors:
        return None, errors

    record = {
        "event_id": clean_nullable_str(raw_row.get("event_id")),
        "dma_id": dma_id,
        "ts_start": clean_nullable_str(raw_row.get("ts_start")),
        "ts_end": clean_nullable_str(raw_row.get("ts_end")),
        "severity": clean_nullable_str(raw_row.get("severity")),
        "pressure_kpa": pressure_kpa,
        "sensor_id": clean_nullable_str(raw_row.get("sensor_id")) or f"SNS-{dma_id[-3:]}",
        "feed_status": clean_nullable_str(raw_row.get("feed_status")) or "live",
    }
    schema_errs = validate_json_schema("pressure_events", record)
    if schema_errs:
        return None, schema_errs
    return record, []
