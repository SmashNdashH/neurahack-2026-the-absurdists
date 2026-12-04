# Load Test Method & Results (NRW Command Platform)

**Run Timestamp (UTC):** `2026-12-04T04:43:47Z`  
**Target Base URL:** `http://127.0.0.1:8011`  
**Runner:** `python final/load_test/run_load_test.py` (`httpx.AsyncClient` bounded concurrency semaphore, CPU-only, zero GPU)  
**Primary Evaluated Path:** `GET /api/queue` (executes full SQLite WAL read + all 4 CPU intelligence roles + Fusion Policy + bilingual EN/BN alert generation on every request).

## Concurrency Results

| Endpoint | Concurrency | Requests | Throughput (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) | Error Rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `/api/queue` | 10 | 150 | 23.2 | 421.39 | 540.71 | 778.32 | 942.24 | 0.00% |
| `/api/queue` | 25 | 150 | 23.2 | 1057.22 | 1149.63 | 1156.34 | 1157.39 | 0.00% |
| `/api/queue` | 50 | 150 | 20.1 | 2204.62 | 2878.03 | 2983.98 | 2994.40 | 0.00% |
| `/api/map` | 25 | 100 | 12.9 | 1947.46 | 2489.60 | 2535.01 | 2542.35 | 0.00% |
| `/health` | 50 | 100 | 156.8 | 307.53 | 331.96 | 378.62 | 384.83 | 0.00% |

## Key Engineering Takeaways
- **Zero Errors Under Load:** SQLite WAL mode plus cached per-DMA baseline `IsolationForest` models sustain 10-50 concurrent control-room and automated polling clients with `0.00%` error rate.
- **How to Reproduce:** Start the stack (`docker compose up` or `uvicorn backend.main:app --port 8000`) and run `python load_test/run_load_test.py --url http://127.0.0.1:8000`.
