import copy
import threading
from typing import Any, Dict, List, Optional

VALID_ROLES = {"temporal_nrw", "hydraulic_stress", "citizen_nlp", "impact_ranker"}


class ResilienceController:
    """Holds live chaos/failure simulation state and last known good snapshot for degraded read-only fallback."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.model_service_down: bool = False
        self.disabled_roles: List[str] = []
        self.db_read_only_snapshot: bool = False
        self._cached_queue: Optional[Dict[str, Any]] = None

    def get_state(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "model_service_down": self.model_service_down,
                "disabled_roles": list(self.disabled_roles),
                "db_read_only_snapshot": self.db_read_only_snapshot,
                "has_cached_snapshot": self._cached_queue is not None,
            }

    def cache_key(self) -> tuple:
        with self._lock:
            return (self.model_service_down, tuple(self.disabled_roles), self.db_read_only_snapshot)

    def update(
        self,
        model_service_down: Optional[bool] = None,
        disabled_roles: Optional[List[str]] = None,
        db_read_only_snapshot: Optional[bool] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            if model_service_down is not None:
                self.model_service_down = bool(model_service_down)
            if disabled_roles is not None:
                self.disabled_roles = sorted(r for r in set(disabled_roles) if r in VALID_ROLES)
            if db_read_only_snapshot is not None:
                self.db_read_only_snapshot = bool(db_read_only_snapshot)
            return {
                "model_service_down": self.model_service_down,
                "disabled_roles": list(self.disabled_roles),
                "db_read_only_snapshot": self.db_read_only_snapshot,
                "has_cached_snapshot": self._cached_queue is not None,
            }

    def cache_key(self) -> tuple:
        with self._lock:
            return (self.model_service_down, tuple(self.disabled_roles), self.db_read_only_snapshot)

    def reset(self) -> Dict[str, Any]:
        return self.update(model_service_down=False, disabled_roles=[], db_read_only_snapshot=False)

    def save_snapshot(self, queue_payload: Dict[str, Any]) -> None:
        with self._lock:
            self._cached_queue = copy.deepcopy(queue_payload)

    def get_snapshot(self) -> Optional[Dict[str, Any]]:
        with self._lock:
            return copy.deepcopy(self._cached_queue) if self._cached_queue else None


resilience = ResilienceController()
