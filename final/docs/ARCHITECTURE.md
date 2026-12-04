# System Architecture: NRW Command Platform

**Architecture Flow:** `Data_Pack Ingest -> 4 CPU Intelligence Roles -> Deterministic Fusion Policy -> FastAPI + SQLite WAL -> Operator Workbench UI -> Observability & Load Testing`

```mermaid
flowchart TD
    DP["Data_Pack Feeds (8 CSVs, GeoJSON, Scenarios A-E & B+C)"] --> VAL["Ingest & Schema Validator (jsonschema Draft-2020-12, UTC check, FK check, PII Redaction)"]
    VAL -->|"Invalid Rows (invalid_ingest.csv)"| REJ["ingest_rejections Table + Structured WARN Logs"]
    VAL -->|"Valid Rows"| DB["SQLite WAL Store (Original Starter Rows + Labeled 28d Synthetic Baseline)"]

    DB --> R1["Role 1: Temporal NRW Anomaly (28d Median/MAD, CUSUM Drift, IsolationForest, Billing/Heat Artifact Signatures)"]
    DB --> R2["Role 2: Hydraulic & Work-Order Stress (Pressure kPa, Sensor Freshness, Open WO Age & SLA)"]
    DB --> R3["Role 3: Citizen Reports NLP (BN/EN/Banglish Norm, Gazetteer Resolution, 2-Stage TF-IDF Dedup)"]
    DB --> R4["Role 4: Impact & Crew Ranker (sklearn Ridge + Critical Sites + CREW-N1 Capacity Allocator)"]

    R1 --> FUS["Dedicated Fusion Policy Layer (Conflict Resolution, Per-DMA Degraded Mode, Fallback Ranker)"]
    R2 --> FUS
    R3 --> FUS
    R4 --> FUS

    FUS --> EXP["Grounded Bilingual Explainer (English Brief + Bangla Alert Bound to Stored Metrics)"]
    EXP --> API["FastAPI REST + Pure ASGI Observability Middleware"]
    API --> UI["Operator Command Workbench (Priority Queue, Spatial Map, Case Workflow & Audit, Resilience Controls)"]
    API --> OBS["Observability (/health, Prometheus /metrics, PII-Redacted /api/logs, Concurrency Load Test)"]
```

## Component Boundaries & Resilience Behavior

1. **Ingest & Validation (`backend/ingest/`):**
   - Validates incoming metrics, citizen reports, work orders, pressure events, and scenario JSONs against official `Data_Pack/schemas/*.schema.json`.
   - Normalizes CSV-to-schema differences (pipe-separated `data_quality_flags`, literal `"null"` strings in `assignee_role`) and verifies `dma_id` foreign keys against `dma_master.csv`.
   - Rejects malformed records cleanly without halting ingest, persisting each rejection with row number and exact error reasons in `ingest_rejections`.

2. **Four Distinct CPU Intelligence Roles (`backend/intelligence/`):**
   - Each role is an isolated Python module with its own input/output schema and independent p95 latency instrumentation (`nrw_role_p95_latency_ms`).
   - Any single role can be toggled down live in the Resilience Lab; the Fusion Policy automatically re-normalizes weights across the remaining active roles, lowers confidence, and surfaces an explicit signal-gap caveat.

3. **Dedicated Fusion Policy & Fallback (`backend/fusion/policy.py`):**
   - Follows *"models propose, deterministic policy decides"*:
     - **Report Flood vs Flat SCADA (Scenario B):** Caps hydraulic confidence, sets `conflict_detected=true` and `review_required=true`, and mandates `verification_first` instead of dispatching scarce acoustic crews.
     - **Stale / Offline Pressure Feed (Scenario C):** Retains last-known readings and original observation timestamps, records overlay timestamp, enables per-DMA `degraded_mode`, caps confidence (`low`/`medium`, never `high`), and forbids auto-dispatch.
     - **Billing Batch Artifact (Scenario A):** Detects negative apparent loss (`inflow_kl - metered_consumption_kl < 0`) with `billing_batch` flag and suppresses excavation priority in favor of meter/billing audit.
     - **Multi-Cause Overlap (Scenario D):** Separates daytime heat consumption uplift from persistent night-flow physical loss in the operator brief.
     - **Case Closure Recovery (Scenario E):** Merges closure update preserving the existing owner, records immutable audit history, ingests normalized metrics, and recomputes rankings.
     - **Model Service Unavailable / DB Outage:** Switches seamlessly to a deterministic Fallback Ranker (`manual_review_required=true`) or last-known-good cached read-only snapshot (blocking unsafe writes with HTTP `503`).

4. **Deployment & Observability:**
   - Packaged via `docker-compose.yml` (`backend` Python 3.12 + FastAPI/Uvicorn on `:8000`, `frontend` React/Vite production build served via Nginx reverse proxy on `:3000`).
   - Exposes component-level `/health`, Prometheus `/metrics`, and PII-redacted `/api/logs`.
