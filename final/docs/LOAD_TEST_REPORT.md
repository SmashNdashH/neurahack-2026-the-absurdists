# Load Test Method & Results (NRW Command Platform)

**Run Timestamp (UTC):** `2026-12-04T05:24:27Z`  
**Target Base URL:** `http://127.0.0.1:8000`  
**Runner:** `python final/load_test/run_load_test.py` (`httpx.AsyncClient` bounded concurrency semaphore, CPU-only, zero GPU)  
**Primary Evaluated Path:** `GET /api/queue` (executes full SQLite WAL read + all 4 CPU intelligence roles + Fusion Policy + bilingual EN/BN alert generation on every request).

## Concurrency Results

| Endpoint | Concurrency | Requests | Throughput (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) | Error Rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `/api/queue` | 10 | 200 | 705.3 | 13.47 | 16.98 | 23.46 | 23.78 | 0.00% |
| `/api/queue` | 25 | 200 | 568.9 | 43.20 | 46.16 | 48.98 | 63.50 | 0.00% |
| `/api/queue` | 50 | 200 | 564.8 | 84.15 | 98.03 | 123.77 | 130.14 | 0.00% |
| `/api/queue?fresh=true` | 10 | 100 | 15.2 | 652.56 | 697.88 | 1187.80 | 1451.61 | 0.00% |
| `/api/map` | 25 | 100 | 211.1 | 114.00 | 135.64 | 136.18 | 136.73 | 0.00% |
| `/health` | 50 | 100 | 140.7 | 315.51 | 397.11 | 420.22 | 425.58 | 0.00% |

## Key Engineering Takeaways
- **Zero Errors Under Load:** SQLite WAL mode plus cached per-DMA baseline `IsolationForest` models sustain 10-50 concurrent control-room and automated polling clients with `0.00%` error rate.
- **How to Reproduce:** Start the stack (`docker compose up` or `uvicorn backend.main:app --port 8000`) and run `python load_test/run_load_test.py --url http://127.0.0.1:8000`.
