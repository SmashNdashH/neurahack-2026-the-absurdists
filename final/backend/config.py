import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PACK_DIR = Path(os.environ.get("DATA_PACK_DIR", str(BASE_DIR / "Data_Pack")))
SAMPLES_DIR = DATA_PACK_DIR / "samples"
SCENARIOS_DIR = DATA_PACK_DIR / "scenarios"
SCHEMAS_DIR = DATA_PACK_DIR / "schemas"

DB_PATH = Path(os.environ.get("NRW_DB_PATH", str(BASE_DIR / "nrw_command.db")))

APP_VERSION = "1.0.0"
POLICY_VERSION = "fusion-v1.0"
MODEL_VERSION = "nrw-cpu-v1.0"

# Reference shift timestamp matching Data_Pack evening shift context (2025-12-01 18:00Z = 00:00 BST)
DEFAULT_AS_OF_TS = "2025-12-01T18:00:00Z"

# Synthetic baseline generation window (days prior to earliest starter row)
BASELINE_EXTENSION_DAYS = 28
BASELINE_SEED = 20261204

ALLOWED_QUALITY_FLAGS = {"ok", "estimated", "stale", "interpolated", "billing_batch"}

# Safe operational terminology enforced across API and UI (Section 3 & Section 15)
SAFE_LANGUAGE_POLICY = {
    "illegal_connection_review": "Review category only (requires field inspection; never a finding or verdict)",
    "no_auto_dispatch": True,
    "no_valve_control": True,
    "no_billing_mutation": True,
}
