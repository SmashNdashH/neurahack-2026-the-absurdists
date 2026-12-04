# Data Methodology Note (NRW Command Platform)

## 1. Baseline Data Sources Loaded
All 8 baseline entities plus spatial boundaries from `Data_Pack/samples/` are ingested and validated against `Data_Pack/schemas/*.schema.json`:
- `dma_master.csv` (8 DMAs with centroids, population estimates, pipe lengths)
- `dma_metrics.csv` (17 starter rows: 4 days for `DMA-GUL-014`, `DMA-DHN-003`, `DMA-MDP-007`; 1 day for the remaining 5 DMAs)
- `citizen_reports.csv` (5 starter multilingual Bangla/English/Banglish complaints)
- `work_orders.csv` (4 starter work orders, converting literal `"null"` strings in `assignee_role` to `NULL`)
- `pressure_events.csv` (3 pressure events + live baseline sensor statuses seeded for all 8 DMAs)
- `critical_sites.csv` (5 hospitals, clinics, and schools)
- `crews.csv` (5 shift crews; evening shift has only `CREW-N1` available with `max_jobs_per_shift=2`, `CREW-N2` busy, day crews off-shift)
- `landmark_gazetteer.csv` (8 Dhaka landmarks with pipe-separated Bangla/English/Banglish aliases)
- `dma_boundaries.geojson` (official polygons for `DMA-GUL-014` and `DMA-MDP-007`; remaining 6 DMAs rendered as clearly labeled dashed centroid zones)

## 2. Extended 28-Day Synthetic Baseline Generation (`backend/ingest/baseline_gen.py`)
Because starter metrics span only 1 to 4 days per DMA, we extend each DMA backwards by **28 daily rows** (total `8 x 28 = 224` synthetic baseline rows) using a fixed deterministic seed (`BASELINE_SEED = 20261204`):
- **Original rows preserved untouched:** All 17 starter rows remain byte-for-byte unchanged (`is_synthetic_baseline = 0`, `source_tag = 'starter'`). Generated rows terminate 1 day before each DMA's earliest starter timestamp and are explicitly labeled `is_synthetic_baseline = 1`, `source_tag = 'synthetic_baseline'`.
- **Zero future leakage:** Each DMA's synthetic baseline is anchored strictly to its earliest starter observation (never future leak/artifact rows and never reading `ground_truth_tag`).
- **Physical invariants enforced:**
  - Mild Dhaka utility weekly modulation (`+1.4%` Fri/Sat, `-0.4%` Sun-Thu) plus low-amplitude Gaussian variation (`~1.1%` metered, `~1.5%` night flow).
  - Steady positive apparent loss (`inflow_kl - metered_consumption_kl >= 2.0 kL`).
  - `night_flow_kl_h < inflow_kl / 24.0` strictly enforced on every generated row.
- **Visual distinction:** In the Operator UI night-flow chart, synthetic baseline points render as a dashed reference curve separated cleanly from solid starter/scenario observations.

## 3. Data Quirks Handled Explicitly in Ingest
1. `data_quality_flags`: CSV tokens (e.g., `stale|estimated`) are split on `|` into JSON arrays validated against the schema enum.
2. `work_orders.csv` literal `"null"`: Normalized cleanly to `None` before schema validation and DB persistence.
3. Multilingual & mislabeled reports: Banglish messages tagged `en` (e.g., `"Mirpur 10 e shower e pani kom"`) are normalized via Unicode NFKC + Banglish lexical detection; negation phrasing (`"জলাবদ্ধতা না পানি নেই"`) is handled without misclassifying waterlogging.
4. Missing `dma_id_hint` / `lat` / `lon`: Resolved via `landmark_gazetteer.csv` alias lookup + fuzzy matching; ambiguous bare area names (e.g., `"Mirpur"` without sector/block) are flagged `needs_location_review` instead of guessed.
5. `duplicate_of` partial coverage: Explicit links are honored first, then TF-IDF char n-gram cosine similarity + 30-minute same-DMA intent clustering deduplicates unlabeled viral social bursts.
6. `invalid_ingest.csv`: Tested explicitly via CLI/API; all 6 invalid rows (negative consumption, bad timestamp, unknown DMA `DMA-XXX-999`, unknown flag `unknown_flag`, non-numeric `abc`, missing `dma_id`) are rejected and logged in `ingest_rejections`.
7. `ground_truth_tag` strict isolation: Stored only for offline self-evaluation and **never** read by any production intelligence role or fusion policy.

## 4. Offline Validation Results (`holdout_injection.csv` & Starter Causal Replay)
Using `python -m backend.cli holdout-eval` and `python -m backend.cli validate` (evaluating strictly offline with zero access to `ground_truth_tag` during inference):
- **Holdout Positive Control (`DMA-BRD-005`, `2025-12-02`, `night_flow_kl_h = 14.2` vs `8.5` baseline, `+67%`):** Correctly flagged **`physical_leak_onset`** (`Page-Hinkley = 15.66`, PASS).
- **Holdout Negative Control (`DMA-UTT-011`, `2025-12-02`, `night_flow_kl_h = 11.1` vs `11.2` baseline, `-0.9%`):** Correctly remained **`normal`** (`Page-Hinkley = 0.0`, PASS).
- **Causal Starter + Holdout Evaluation (19 total rows across 4 classes):** **`100%` accuracy** and **`1.00` Macro-F1** across `physical_leak_onset`, `billing_batch_artifact`, `heat_demand_surge`, and `normal`.
- **Live Leave-One-Role-Out Ablation Proof (`GET /api/intelligence/validation`):** Confirms quantitatively (`all_roles_meaningful = true`) that all 4 intelligence roles move priority scores and DMA rankings.

## 5. Assumptions & Honest Limitations
- All IDs, coordinates, and volumes in `Data_Pack/` are synthetic; thresholds and anomaly scores therefore evaluate **relative per-DMA drift** against each DMA's own 28-day median/MAD rather than absolute utility ratios.
- Extended history assumes stationary normal operation prior to the starter window; in a production utility deployment, real multi-month SCADA archives and seasonal rainfall/temperature covariates would replace synthetic priors.
- Only 2 of 8 DMAs ship with official polygons in `dma_boundaries.geojson`; the other 6 are plotted from `dma_master.csv` centroids with dashed visual indicators so operators can distinguish official polygons from centroid approximations.
