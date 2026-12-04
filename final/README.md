# NRW Command: Water Loss & Leak Prioritization Command Platform

**Team:** The Absurdists (NSUCEC NeuraHack 2026 Final)  
**Compute:** 100% CPU-only (zero GPU required, zero external cloud API dependencies)

NRW Command helps city water utility control rooms (Dhaka WASA context) observe noisy, delayed, and conflicting utility feeds, fuse 4 distinct intelligence roles through a deterministic policy layer, prioritize scarce field crews with inspectable English and Bangla explanations, manage human-owned investigation cases with immutable audit trails, and degrade safely under telemetry or service faults.

---

## Quick Start (One-Command Reproducible Launch)

### Option A: Docker Compose (Recommended Clean-Machine Launch)
**Prerequisites:** Docker Desktop / Docker Engine with `docker compose`.

```bash
cd final
docker compose up --build
```
- **3D Digital Twin Landing & Operator Workbench UI:** `http://localhost:3000` (landing `/` transitions seamlessly into `/#queue`, `#map`, `#resilience`, `#observability`, `#whatif`)
- **FastAPI Backend & OpenAPI Docs:** `http://localhost:8000/docs`
- **Component Health Check:** `http://localhost:8000/health`
- **Prometheus Metrics:** `http://localhost:8000/metrics`

### Option B: Local Native Launch (Python 3.11+ & Node 20+)
```bash
# Terminal 1: Backend API (auto-loads Data_Pack + 28d synthetic baseline on startup)
cd final
pip install -r backend/requirements.txt
uvicorn backend.main:app --host 0.0.0.0 --port 8000

# Terminal 2: Operator Frontend
cd final/frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Loading `Data_Pack` & Replaying Scenarios (CLI or API/UI)

The backend automatically loads `final/Data_Pack/samples/` and generates the clearly labeled 28-day extended synthetic baseline on startup. You can also control everything from the **Top Scenario Replay Bar** in the UI, via REST API, or via the CLI:

```bash
cd final

# Reset database and reload baseline Data_Pack + 28-day extended history
python -m backend.cli load

# Print current ranked DMA priority queue
python -m backend.cli queue

# Replay Scenarios A, B, C, D, E, or combined tie-breaker BC
python -m backend.cli replay --scenario B --reset
python -m backend.cli replay --scenario C --reset
python -m backend.cli replay --scenario BC --reset

# Verify rejection and logging of all 6 malformed rows in samples/invalid_ingest.csv
python -m backend.cli invalid-test

# Run offline holdout self-test (samples/holdout_injection.csv, zero ground_truth leakage)
python -m backend.cli holdout-eval

# Run full offline F1, leave-one-role-out ablation proof, and MILP crew optimization check
python -m backend.cli validate
```

**REST API Equivalents:**
- `GET /` (self-documenting API index)
- `GET /api/queue` and `GET /api/prioritize` (live fused priority queue with SOP grounding, self-healing read-back audit, and `rank_frozen_at`)
- `GET /api/intelligence/validation` (live 4-role ablation proof, offline F1, and MILP crew telemetry)
- `POST /api/queue/simulate` (read-only What-If Policy Weight & Extra Night Crew Simulator)
- `POST /api/ingest/upload` (bulk UTF-8 CSV upload with schema validation, FK check, and PII redaction)
- `POST /api/scenarios/reset`
- `POST /api/scenarios/{A|B|C|D|E|BC}/replay` (`{"reset_first": true}`)
- `POST /api/ingest/invalid-test`
- `POST /api/resilience` (`{"model_service_down": true}` or `{"disabled_roles": ["citizen_nlp"]}` or `{"db_read_only_snapshot": true}`)

---

## Verification, Testing & Load Testing

```bash
cd final

# 1. Automated end-to-end test suite (19 tests covering ingest, Scenarios A-E/BC, sequential click-path + WAL persistence, holdout, MILP, ablation proof, What-If simulator, bulk CSV upload, self-healing SOP explainer, live Banglish NLP, cases, resilience, PII)
python tests/test_platform.py
# Or inside Docker:
docker compose exec backend pytest -v tests/test_platform.py

# 2. Pre-submission rubric & hygiene audit (static + live API check, 10/10 PASS)
python scripts/pre_submission_audit.py --live http://localhost:3000

# 3. Concurrency load test (start backend first on port 8000)
python load_test/run_load_test.py --url http://127.0.0.1:8000 --requests 200
```

---

## Required Deliverable Index (Section 13 Mapping)
1. **Working End-to-End Application:** `final/backend/` + `final/frontend/` (`http://localhost:3000`, 3D Digital Twin landing + 5-tab Operator Workbench)
2. **Setup & Deployment Instructions:** Quick Start above + [docker-compose.yml](docker-compose.yml) (`Dockerfile.backend`, `Dockerfile.frontend`)
3. **Architecture Diagram (`ingest -> roles -> fusion -> app -> monitoring`):** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), offline SVG [docs/architecture_diagram.html](docs/architecture_diagram.html), and printable [docs/architecture_diagram.pdf](docs/architecture_diagram.pdf)
4. **Evidence for 4 Intelligence Roles & Validation:** `GET /api/intelligence/validation`, `python -m backend.cli validate`, and [tests/test_platform.py](tests/test_platform.py) (`19/19` PASS)
5. **Operator UI (Queue, Map, Cases, Bilingual Explanations, What-If):** `final/frontend/src/` + `final/frontend/public/digital-twin.html`
6. **Data Note & Responsible-Design Note:** [docs/DATA_NOTE.md](docs/DATA_NOTE.md) and [docs/RESPONSIBLE_DESIGN.md](docs/RESPONSIBLE_DESIGN.md)
7. **Observability Evidence:** `GET /health`, `GET /metrics` (Prometheus), `GET /api/logs`, `GET /api/observability/summary`, and Observability UI tab
8. **Resilience Demonstration:** Live Resilience & Chaos Lab (`POST /api/resilience`, `POST /api/ingest/invalid-test`, `POST /api/ingest/upload`)
9. **Load-Test Method & Results:** [docs/LOAD_TEST_REPORT.md](docs/LOAD_TEST_REPORT.md) + [load_test/run_load_test.py](load_test/run_load_test.py) (`0.00%` error rate across 900 requests)
10. **Live Demo & Pitch Kit:** [docs/presentation.html](docs/presentation.html), printable 16:9 [docs/The_Absurdists_Pitch_Deck.pdf](docs/The_Absurdists_Pitch_Deck.pdf), 94-second 1080p live recording [docs/DEMO_BACKUP.mp4](docs/DEMO_BACKUP.mp4), plain-English visual walkthrough [docs/team_beginner_explainer_diagram.html](docs/team_beginner_explainer_diagram.html), [docs/DEMO_RUNBOOK.md](docs/DEMO_RUNBOOK.md), [docs/QA_CHEATSHEET.md](docs/QA_CHEATSHEET.md), [schema/contract.json](schema/contract.json)
