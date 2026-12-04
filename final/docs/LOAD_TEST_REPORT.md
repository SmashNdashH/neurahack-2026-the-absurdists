# Load Test Method & Results (NRW Command Platform)

**Run Timestamp (UTC):** `2026-12-04T06:57:41Z`  
**Target Base URL:** `http://localhost:8000`  
**Runner:** `python final/load_test/run_load_test.py` (`httpx.AsyncClient` bounded concurrency semaphore, CPU-only, zero GPU)  
**Evaluated Paths (Dual-Mode Benchmark):**
- `GET /api/queue`: Steady-state mutation-versioned cached queue (atomically invalidated on every ingest, scenario replay, case transition, or resilience toggle).
- `GET /api/queue?fresh=true`: Forced cold full-pipeline recompute (SQLite WAL read + all 4 CPU intelligence roles + HiGHS MILP + Fusion Policy + EN/BN alerts on every request).

## Concurrency Results

| Endpoint | Concurrency | Requests | Throughput (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) | Error Rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `/api/queue` | 10 | 200 | 288.7 | 28.89 | 57.94 | 70.28 | 147.70 | 0.00% |
| `/api/queue` | 25 | 200 | 217.8 | 83.98 | 269.17 | 374.95 | 521.26 | 0.00% |
| `/api/queue` | 50 | 200 | 187.0 | 172.01 | 716.34 | 935.23 | 996.62 | 0.00% |
| `/api/queue?fresh=true` | 10 | 100 | 15.3 | 566.18 | 1243.84 | 2455.83 | 3067.85 | 0.00% |
| `/api/map` | 25 | 100 | 164.8 | 146.11 | 184.77 | 200.45 | 207.49 | 0.00% |
| `/health` | 50 | 100 | 150.1 | 159.18 | 585.48 | 643.51 | 650.47 | 0.00% |

## Key Engineering Takeaways
- **Zero Errors Under Load:** SQLite WAL mode plus mutation-versioned caching sustains 10-50 concurrent control-room clients at high throughput with `0.00%` error rate, while `?fresh=true` benchmarks the honest cold CPU ML/NLP/MILP pipeline.
- **How to Reproduce:** Start the stack (`docker compose up --build` or `uvicorn backend.main:app --port 8000`) and run `python load_test/run_load_test.py --url http://127.0.0.1:8000`.
