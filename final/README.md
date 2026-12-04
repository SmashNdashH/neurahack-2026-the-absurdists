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
- **Operator Command Workbench UI:** `http://localhost:3000`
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

# 1. Automated end-to-end test suite (16 tests covering ingest, Scenarios A-E/BC, holdout, MILP, ablation proof, What-If simulator, bulk CSV upload, live Banglish NLP, cases, resilience, PII)
python tests/test_platform.py
# Or inside Docker:
docker compose exec backend pytest -v tests/test_platform.py

# 2. Pre-submission rubric & hygiene audit (static + live API check)
python scripts/pre_submission_audit.py --live http://127.0.0.1:8000

# 3. Concurrency load test (start backend first on port 8000)
python load_test/run_load_test.py --url http://127.0.0.1:8000 --requests 200
```

---

## Required Deliverable Index
- **Architecture & Resilience Design:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and interactive offline SVG [docs/architecture_diagram.html](docs/architecture_diagram.html)
- **Data Methodology & Extended History Note:** [docs/DATA_NOTE.md](docs/DATA_NOTE.md)
- **Responsible-Design & Human Boundaries Note:** [docs/RESPONSIBLE_DESIGN.md](docs/RESPONSIBLE_DESIGN.md)
- **Load Test Method & Results:** [docs/LOAD_TEST_REPORT.md](docs/LOAD_TEST_REPORT.md)
- **Shared API Contract:** [schema/contract.json](schema/contract.json)
- **Stage Pitch Deck & Demo Runbooks:** [docs/presentation.html](docs/presentation.html), [docs/DEMO_RUNBOOK.md](docs/DEMO_RUNBOOK.md), [docs/QA_CHEATSHEET.md](docs/QA_CHEATSHEET.md)
