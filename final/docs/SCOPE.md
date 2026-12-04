# SCOPE: NRW Command (Water Loss & Leak Prioritization Platform)

**Team:** The Absurdists (Abrar, Fatema, Salma)  
**Target:** NSUCEC NeuraHack 2026 Final (7-hour build: 9:30 AM - 4:30 PM; CPU-only; 100-point rubric)

---

## 1. Core Problem & Operating Concept
City water utility coordinators (Dhaka WASA context) must prioritize scarce field crews (only 1 night acoustic crew `CREW-N1` available on shift) across overlapping, noisy, delayed, and conflicting feeds: DMA night-flow/inflow metrics, pressure sensor feeds, open work orders, and multilingual (Bangla/English/Banglish) citizen reports. **NRW Command** ingests and schema-validates all utility feeds, runs 4 distinct CPU-friendly intelligence roles through a deterministic Fusion Policy layer, surfaces conflict and staleness honestly with bounded confidence, and manages human-owned investigation cases with full auditability, observability, and load-tested deployment.

## 2. Exact 100-Point Rubric Mapping
| Rubric Dimension | Weight | How We Score Max Points |
|---|---:|---|
| **Intelligence & Fusion** | 25 | **4 distinct roles** (`temporal_nrw`, `hydraulic_stress`, `citizen_nlp`, `impact_ranker`) that ALL visibly contribute to rank + dedicated deterministic **Fusion Policy** resolving conflicts (`report_driven_suspicion`, `billing_batch_artifact`, `combined_leak_and_heat_surge`, per-DMA `stale`/`offline` degradation) + explicit `confidence` and `review_required`. |
| **Operator App & Case Workflow** | 20 | React Command Workbench: Ranked Queue with factor breakdown bars, Interactive Dhaka DMA Map (`dma_boundaries.geojson` + all 8 DMAs + `critical_sites.csv`), Deep Evidence Inspector (alternatives, disagreements, 28d chart, raw vs deduped reports, EN + Bangla alert), Full Case Lifecycle (`open -> assigned -> in_progress -> escalated / closed`) with owner preservation and exportable Audit Trail. |
| **Data Ingest & Scenarios** | 15 | Ingests ALL 8 starter CSVs + GeoJSON with `jsonschema` validation against `Data_Pack/schemas/`. Rejects and logs all 6 rows of `invalid_ingest.csv`. Extends metrics history to a clearly labeled **28-day baseline** (`is_synthetic_baseline=true`) while preserving all 17 starter rows untouched. Replays **Scenarios A, B, C, D, E, AND B+C combined** via CLI and API/UI. Passes `holdout_injection.csv` offline check without ever using `ground_truth_tag` in inference. |
| **Resilience & Safe Behavior** | 15 | Per-DMA degraded mode on stale/offline pressure feeds (retains last-known readings + original timestamps). Live interactive resilience toggles: (1) Primary Model Unavailable -> deterministic Fallback Ranker + `manual_review` flag; (2) Single Intelligence Role Down -> fuses remaining 3 roles & surfaces signal gap; (3) Invalid Ingest rejection + PII-redacted logs. Safe wording everywhere (`suspected_loss`, `needs_verification`, `unusual_pattern`; zero theft verdicts, zero auto-dispatch, zero valve/billing automation). |
| **Deployment, Observability & Load Test** | 15 | One-command `docker compose up --build` (verified on local Docker 29.3.0) + local script fallback. Live `/health`, Prometheus `/metrics`, structured PII-redacted `/api/logs`, in-UI Observability panel, and reproducible Python concurrency load test (`10`, `25`, `50` workers) reporting RPS, p50/p95/p99 latency, and error rate. |
| **Documentation & Understanding** | 10 | `README.md`, `docs/ARCHITECTURE.md`, `docs/DATA_NOTE.md`, `docs/RESPONSIBLE_DESIGN.md`, `docs/LOAD_TEST_REPORT.md` (clean, honest, zero AI traces). |

## 3. Core Technical Mechanisms (Calibrated for 7 Hours)
1. **Four Real CPU-Only Intelligence Roles (`backend/intelligence/`):**
   - `temporal_nrw.py`: 28-day per-DMA relative baseline + CUSUM night-flow/apparent-loss drift + `IsolationForest` anomaly score + deterministic artifact detector (negative apparent loss + `billing_batch` flag vs heat demand surge vs physical leak onset).
   - `hydraulic_stress.py`: Pressure event severity (`pressure_kpa`), sensor freshness (`live`/`stale`/`offline` & minutes since `last_live_at`), open work-order age & SLA urgency (`sla_hours_remaining`, handling literal `"null"` assignee).
   - `citizen_nlp.py`: Bangla/English/Banglish text normalization + `landmark_gazetteer.csv` alias matching + ambiguity flagging (`needs_location_review`) + 2-stage dedup (`duplicate_of` links + TF-IDF cosine + cross-lingual intent clustering within 30 min) + channel credibility weighting (`call_center`/`ward_booth`/`app` > viral `social` bursts).
   - `impact_ranker.py`: Transparent multi-criteria + sklearn weighted impact scorer incorporating estimated NRW band (`kL/day`), critical sites (`hospital` > `clinic` > `school`), population, SLA urgency, and **crew capacity allocation** (`crews.csv`: assigns `CREW-N1` up to `max_jobs_per_shift=2`, clearly marking remaining items `queued_next_shift`).
2. **Propose -> Policy Gate -> Honest Confidence (`backend/fusion/policy.py`):**
   - Combines the 4 role scores, explicitly detects cross-role conflict (e.g., Scenario B: high citizen reports vs flat SCADA -> lowers confidence, enforces `verification_first`, sets `review_required=true`), applies per-DMA degraded confidence caps (Scenario C), and switches seamlessly to a deterministic fallback ranker if models fail.
3. **Bilingual Grounded Explainer (`backend/intelligence/explainer.py`):**
   - Renders both English operator briefs and natural Bangla field alerts bound strictly to stored database/fusion metrics (never fabricates readings, never accuses theft).

## 4. Explicit OUT OF SCOPE (DO NOT BUILD)
- User authentication / login screens / RBAC signup flows (use a clean role-switcher pill: Coordinator / Crew Lead / NRW Analyst instead).
- Production SCADA/CIS connectors, valve shutoff controls, automatic billing adjustments, or real customer PII.
- Hydraulic pipe-network physics simulators (EPANET) or GPU model training.
- Chatbot widgets disconnected from the priority queue.
- External cloud LLM dependencies that could fail or rate-limit on campus Wi-Fi (all intelligence runs 100% locally on CPU in milliseconds!).

## 5. Parallel 3-Person Split (Zero Merge Conflicts)
| Owner | Directory & Responsibilities |
|---|---|
| **Abrar** | `final/backend/` (SQLite store, `jsonschema` ingest, 28d baseline generator, 4 intelligence roles, Fusion Policy, EN/BN explainer, FastAPI endpoints, Scenarios A-E & B+C, `/health`, `/metrics`, resilience toggles) + `Dockerfile` & `docker-compose.yml` + Git integration. |
| **Fatema** | `final/frontend/` (React + Vite + Tailwind + Leaflet/SVG Map built strictly against `final/schema/contract.json`: Priority Queue, Dhaka DMA Map, Case Inspector & Audit Trail, Scenario Replay Bar, Resilience Controls, Observability Panel). |
| **Salma** | `final/tests/` (`pytest` suite for `invalid_ingest.csv`, `holdout_injection.csv`, Scenarios A-E & B+C, resilience modes) + `final/load_test/run_load_test.py` + `final/docs/` (`DATA_NOTE.md`, `RESPONSIBLE_DESIGN.md`, `ARCHITECTURE.md`, `LOAD_TEST_REPORT.md`, `README.md`) + `4:00 PM` 60s backup demo video + `4:15 PM` pitch deck. |

## 6. Hard Checkpoints Today
- **11:30 AM (Vertical Slice Gate):** Baseline + 28d history loads, 4 roles + fusion rank all 8 DMAs, React UI shows ranked queue + case detail + Scenario B & C replay live.
- **1:00 PM (Full Core Gate):** Scenarios A-E + B+C, Map, Case Assign/Act/Close + Audit Trail, Bangla alerts, Resilience toggles, `invalid_ingest.csv` UI panel all working.
- **2:00 PM (FEATURE FREEZE):** Zero new features. Polish UI (`125%` zoom check), run `docker compose up --build`, run load test (`10`/`25`/`50` concurrency), run full `pytest` suite.
- **3:30 PM (CODE FREEZE):** Final bugfixes only, finish all 5 docs, verify clean-machine Docker launch.
- **4:00 PM:** Record 60s backup demo video (`DEMO_BACKUP.mp4`), run compliance/PII/zero-trace audit.
- **4:15 PM:** Submit early and prepare Top-10 -> Top-5 live pitch (rehearse both Scenario B and Scenario C replays!).
