# System Architecture: NRW Command Platform

**Architecture Flow:** `Data_Pack Ingest -> 4 CPU Intelligence Roles -> Deterministic Fusion Policy -> FastAPI + SQLite WAL -> Operator Workbench UI -> Observability & Load Testing`

```mermaid
flowchart TD
    DP["Data_Pack Feeds (8 CSVs, GeoJSON, Scenarios A-E & B+C)"] --> VAL["Ingest & Schema Validator (jsonschema Draft-2020-12, UTC check, FK check, PII Redaction)"]
    VAL -->|"Invalid Rows (invalid_ingest.csv)"| REJ["ingest_rejections Table + Structured WARN Logs"]
    VAL -->|"Valid Rows"| DB["SQLite WAL Store (Original Starter Rows + Labeled 28d Synthetic Baseline)"]

    DB --> R1["Role 1: Temporal NRW Anomaly (STL-DoW, MAD-Z, CUSUM, Page-Hinkley Onset, IsolationForest, Bootstrap 90% CI)"]
    DB --> R2["Role 2: Hydraulic & Work-Order Stress (Huber Pressure-vs-Demand Residual, Sensor Freshness, Open WO SLA)"]
    DB --> R3["Role 3: Citizen Reports NLP (BN/EN/Banglish Lexicon, TF-IDF + LogisticRegression, Cosine-Graph Union-Find Dedup)"]
    DB --> R4["Role 4: Impact & Crew Optimizer (sklearn Ridge Attribution + scipy.optimize.milp HiGHS with Haversine Travel)"]

    R1 --> FUS["Dedicated Fusion Policy Layer (Conflict Resolution, Per-DMA Degraded Mode, Fallback Ranker, Role Ablation Proof)"]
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

2. **Four Distinct CPU Intelligence Roles & Live Validation (`backend/intelligence/`):**
   - **Role 1 (`temporal_nrw.py`):** Additive day-of-week seasonal-trend decomposition (STL-style median profile), robust MAD Z-scores, one-sided CUSUM drift, Page-Hinkley change-point onset timestamping, cached 4D `IsolationForest`, and empirical bootstrap 90% confidence intervals (`B=200`) for daily excess NRW loss. Never reads `ground_truth_tag`.
   - **Role 2 (`hydraulic_stress.py`):** `sklearn.linear_model.HuberRegressor` pressure-vs-demand friction residual model, sensor freshness decay (`live`/`stale`/`offline`), and open work-order age & SLA urgency.
   - **Role 3 (`citizen_nlp.py`):** Cross-lingual Bangla/English/Banglish canonicalizer, trained `TfidfVectorizer(char_wb 2-4) + LogisticRegression` multilingual intent classifier, cosine-similarity graph Union-Find connected-component deduplication, and gazetteer ambiguity guard (flags bare `"Mirpur"` for operator review).
   - **Role 4 (`impact_ranker.py`):** Interpretable `sklearn.linear_model.Ridge(alpha=0.15)` feature attributions paired with a true Binary Integer Linear Program (`scipy.optimize.milp` HiGHS solver) that allocates available shift crews maximizing priority and expected NRW relief minus Haversine travel distance while enforcing shift capacity and policy exclusions.
   - **Live Role-Ablation & Offline Evaluation (`validation.py`, `GET /api/intelligence/validation`):** Runs leave-one-role-out shadow ablations proving mathematically (Kendall-tau and score deltas) that all 4 roles drive priority rankings, alongside strictly offline accuracy/Macro-F1 metrics on starter + holdout rows.
   - **Interactive Diagram:** See self-contained offline SVG visual at `final/docs/architecture_diagram.html`.

3. **Dedicated Fusion Policy & Fallback (`backend/fusion/policy.py`):**
   - Follows *"models propose, deterministic policy decides"*:
     - **Report Flood vs Flat SCADA (Scenario B):** Caps hydraulic confidence, sets `conflict_detected=true` and `review_required=true`, and mandates `verification_first` instead of dispatching scarce acoustic crews.
     - **Stale / Offline Pressure Feed (Scenario C):** Retains last-known readings and original observation timestamps, records overlay timestamp, enables per-DMA `degraded_mode`, caps confidence (`low`/`medium`, never `high`), and forbids auto-dispatch.
     - **Billing Batch Artifact (Scenario A):** Detects negative apparent loss (`inflow_kl - metered_consumption_kl < 0`) with `billing_batch` flag and suppresses excavation priority in favor of meter/billing audit.
     - **Multi-Cause Overlap (Scenario D):** Separates daytime heat consumption uplift from persistent night-flow physical loss in the operator brief.
     - **Case Closure Recovery (Scenario E):** Merges closure update preserving the existing owner, records immutable audit history, ingests normalized metrics, and recomputes rankings.
     - **Model Service Unavailable / DB Outage:** Switches seamlessly to a deterministic Fallback Ranker (`manual_review_required=true`) or last-known-good cached read-only snapshot (blocking unsafe writes with HTTP `503`).

4. **What-If Policy Simulation & Bulk CSV Ingest (`backend/fusion/policy.py`, `backend/main.py`):**
   - `POST /api/queue/simulate` executes read-only shadow simulations with custom 4-role weights, simulated extra night acoustic crews (`0..3`), or disabled roles, returning side-by-side rank deltas, Kendall-tau correlation vs production, and HiGHS MILP NRW relief deltas with zero DB or cache mutation.
   - `POST /api/ingest/upload` validates bulk UTF-8 CSV telemetry or citizen reports through the identical Draft-2020-12 schema, foreign-key, and PII-redaction pipeline, logging rejected rows cleanly without halting ingest.

5. **Deployment & Observability:**
   - Packaged via `docker-compose.yml` (`backend` Python 3.12 + FastAPI/Uvicorn on `:8000`, `frontend` React/Vite production build served via Nginx reverse proxy on `:3000`).
   - Exposes self-documenting `/`, component-level `/health`, Prometheus `/metrics`, live `/api/intelligence/validation`, PII-redacted `/api/logs`, and an automated rubric audit (`scripts/pre_submission_audit.py`).
