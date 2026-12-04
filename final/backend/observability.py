import json
import re
import threading
import time
from collections import deque
from datetime import datetime, timezone
from typing import Any, Dict, List

_PHONE_RE = re.compile(r"(?:\+?880|0)1[3-9]\d{8}\b|\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_NID_RE = re.compile(r"\b(?:NID|nid)[:\s#]*\d{10,17}\b")


def redact_pii(text: str) -> str:
    """Scrubs potential phone numbers, emails, and national IDs from log output."""
    if not text:
        return text
    cleaned = _PHONE_RE.sub("[REDACTED_PHONE]", text)
    cleaned = _EMAIL_RE.sub("[REDACTED_EMAIL]", cleaned)
    cleaned = _NID_RE.sub("[REDACTED_ID]", cleaned)
    return cleaned


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class MetricsRegistry:
    """Thread-safe lightweight metrics store exporting Prometheus text format and JSON summaries."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.started_at = time.time()
        self.http_requests_total: Dict[str, int] = {}
        self.http_errors_total: Dict[str, int] = {}
        self.http_latencies_ms: Dict[str, deque] = {}
        self.role_latencies_ms: Dict[str, deque] = {}
        self.ingest_accepted_total: int = 0
        self.ingest_rejected_total: int = 0
        self.fusion_runs_total: int = 0
        self.fusion_conflicts_total: int = 0
        self.fallback_runs_total: int = 0
        self.case_transitions_total: int = 0
        self.degraded_dma_gauge: int = 0
        self.logs: deque = deque(maxlen=400)

    def log_event(self, level: str, component: str, event: str, details: Dict[str, Any] | None = None) -> Dict[str, Any]:
        safe_details: Dict[str, Any] = {}
        for k, v in (details or {}).items():
            if isinstance(v, str):
                safe_details[k] = redact_pii(v)
            else:
                safe_details[k] = v
        entry = {
            "ts": utc_now_iso(),
            "level": level.upper(),
            "component": component,
            "event": event,
            "details": safe_details,
        }
        with self._lock:
            self.logs.appendleft(entry)
        return entry

    def record_http(self, path: str, status_code: int, latency_ms: float) -> None:
        with self._lock:
            self.http_requests_total[path] = self.http_requests_total.get(path, 0) + 1
            if status_code >= 400:
                self.http_errors_total[path] = self.http_errors_total.get(path, 0) + 1
            buf = self.http_latencies_ms.setdefault(path, deque(maxlen=2000))
            buf.append(round(latency_ms, 3))

    def record_role_latency(self, role_name: str, latency_ms: float) -> None:
        with self._lock:
            buf = self.role_latencies_ms.setdefault(role_name, deque(maxlen=500))
            buf.append(round(latency_ms, 3))

    def inc_ingest(self, accepted: int = 0, rejected: int = 0) -> None:
        with self._lock:
            self.ingest_accepted_total += accepted
            self.ingest_rejected_total += rejected

    def record_fusion(self, conflict_count: int, degraded_count: int, used_fallback: bool) -> None:
        with self._lock:
            self.fusion_runs_total += 1
            self.fusion_conflicts_total += conflict_count
            self.degraded_dma_gauge = degraded_count
            if used_fallback:
                self.fallback_runs_total += 1

    def inc_case_transition(self) -> None:
        with self._lock:
            self.case_transitions_total += 1

    @staticmethod
    def _percentiles(values: List[float]) -> Dict[str, float]:
        if not values:
            return {"count": 0, "p50_ms": 0.0, "p95_ms": 0.0, "p99_ms": 0.0, "max_ms": 0.0}
        arr = sorted(values)
        n = len(arr)
        def pct(p: float) -> float:
            idx = min(n - 1, max(0, int(round((p / 100.0) * (n - 1)))))
            return round(arr[idx], 2)
        return {
            "count": n,
            "p50_ms": pct(50),
            "p95_ms": pct(95),
            "p99_ms": pct(99),
            "max_ms": round(arr[-1], 2),
        }

    def get_recent_logs(self, limit: int = 100, component: str | None = None) -> List[Dict[str, Any]]:
        with self._lock:
            items = list(self.logs)
        if component:
            items = [x for x in items if x["component"] == component]
        return items[:limit]

    def summary(self) -> Dict[str, Any]:
        with self._lock:
            http_stats = {
                path: {
                    "requests": self.http_requests_total.get(path, 0),
                    "errors": self.http_errors_total.get(path, 0),
                    **self._percentiles(list(buf)),
                }
                for path, buf in self.http_latencies_ms.items()
            }
            role_stats = {
                role: self._percentiles(list(buf))
                for role, buf in self.role_latencies_ms.items()
            }
            return {
                "uptime_sec": round(time.time() - self.started_at, 1),
                "ingest_accepted_total": self.ingest_accepted_total,
                "ingest_rejected_total": self.ingest_rejected_total,
                "fusion_runs_total": self.fusion_runs_total,
                "fusion_conflicts_total": self.fusion_conflicts_total,
                "fallback_runs_total": self.fallback_runs_total,
                "case_transitions_total": self.case_transitions_total,
                "degraded_dma_count": self.degraded_dma_gauge,
                "http_endpoints": http_stats,
                "intelligence_roles_ms": role_stats,
            }

    def render_prometheus(self) -> str:
        snap = self.summary()
        lines = [
            "# HELP nrw_uptime_seconds Platform uptime in seconds",
            "# TYPE nrw_uptime_seconds gauge",
            f"nrw_uptime_seconds {snap['uptime_sec']}",
            "# HELP nrw_ingest_accepted_total Total valid records ingested",
            "# TYPE nrw_ingest_accepted_total counter",
            f"nrw_ingest_accepted_total {snap['ingest_accepted_total']}",
            "# HELP nrw_ingest_rejected_total Total invalid records rejected",
            "# TYPE nrw_ingest_rejected_total counter",
            f"nrw_ingest_rejected_total {snap['ingest_rejected_total']}",
            "# HELP nrw_fusion_runs_total Total fusion ranking evaluations",
            "# TYPE nrw_fusion_runs_total counter",
            f"nrw_fusion_runs_total {snap['fusion_runs_total']}",
            "# HELP nrw_fusion_conflicts_total Cross-signal conflicts detected by fusion policy",
            "# TYPE nrw_fusion_conflicts_total counter",
            f"nrw_fusion_conflicts_total {snap['fusion_conflicts_total']}",
            "# HELP nrw_fallback_runs_total Evaluations served by fallback ranker",
            "# TYPE nrw_fallback_runs_total counter",
            f"nrw_fallback_runs_total {snap['fallback_runs_total']}",
            "# HELP nrw_case_transitions_total Operator case lifecycle transitions",
            "# TYPE nrw_case_transitions_total counter",
            f"nrw_case_transitions_total {snap['case_transitions_total']}",
            "# HELP nrw_degraded_dmas Current number of DMAs in degraded/stale mode",
            "# TYPE nrw_degraded_dmas gauge",
            f"nrw_degraded_dmas {snap['degraded_dma_count']}",
        ]
        lines.append("# HELP nrw_http_requests_total HTTP requests by path")
        lines.append("# TYPE nrw_http_requests_total counter")
        for path, st in snap["http_endpoints"].items():
            safe_path = json.dumps(path)
            lines.append(f"nrw_http_requests_total{{path={safe_path}}} {st['requests']}")
            lines.append(f"nrw_http_errors_total{{path={safe_path}}} {st['errors']}")
            lines.append(f"nrw_http_p95_latency_ms{{path={safe_path}}} {st['p95_ms']}")
        for role, st in snap["intelligence_roles_ms"].items():
            safe_role = json.dumps(role)
            lines.append(f"nrw_role_p95_latency_ms{{role={safe_role}}} {st['p95_ms']}")
        return "\n".join(lines) + "\n"


metrics = MetricsRegistry()
