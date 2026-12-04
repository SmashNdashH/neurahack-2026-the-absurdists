# Stage Pitch Script & Judge Q&A Cheat Sheet (Team The Absurdists)

**Platform:** NRW Command (Water Loss & Leak Prioritization Command Platform)  
**Speakers:** Fatema (Hook & Live Demo Narration) | Abrar (Live Demo Driver & System Architecture) | Salma (Validation Numbers, Impact & Close)  
**Target Length:** 6 minutes total (scalable to 4-5 min if organizers tighten stage time)

---

## 1. Timed 6-Minute Presentation & Live Demo Runbook

### Slide 1: The Hook & Problem (`0:00 - 0:45`, Fatema)
- **Say:** "Every night in Dhaka, a water utility control room has only one available night acoustic crew, two shift slots, and eight zones throwing noisy, contradictory alerts at once: flow meters, pressure drops, overdue work orders, and Bangla and Banglish citizen complaints."
- **One-line pitch:** "NRW Command turns noisy, delayed, and conflicting utility feeds into a verified, human-approved crew priority queue with grounded English and Bangla briefs, running 100% on CPU."

### Slide 2: Why Naive Alerts Fail (`0:45 - 1:20`, Fatema)
- **Say:** "A naive threshold alarm fails in three real ways we see in utility data: first, a billing batch spike makes apparent loss go negative and triggers fake leak alarms; second, a viral social-media complaint flood tries to pull scarce night crews away from a real underground main leak; third, when a pressure sensor goes stale or offline, standard dashboards either crash or keep showing false high confidence."
- **Insight:** "Our design rule is: **models propose, deterministic policy decides, and humans own every dispatch**."

### LIVE DEMO (`1:20 - 3:40`, Abrar drives at 125% browser zoom, Fatema narrates)
1. **Baseline Hero View (`http://localhost:3000`):**
   - Point out Rank #1 (`DMA-MDP-007`) and Rank #2 (`DMA-GUL-014`) taking `CREW-N1` Slots 1/2 and 2/2 via HiGHS MILP optimization (`187.3 kL/day` expected NRW relief, `5.59 km` Haversine travel).
   - Click `DMA-GUL-014` -> show the 28-day dashed synthetic baseline vs solid observations, 4-role fusion flow diagram, and grounded **Bangla operational alert** with Bangla numerals.
2. **Hard Case 1 - Scenario B (Citizen Report Flood vs Flat SCADA):**
   - Click **Scenario B** in the top replay bar.
   - Show `DMA-DHN-003` jump up with a yellow **`CONFLICT`** badge (`report_driven_suspicion`, `10+` raw reports clustered down to unique clusters via TF-IDF + Cosine Graph, **Low confidence**, **`Hold crew - verify reports first`**), while verified physical leaks stay #1 and #2.
3. **Hard Case 2 - Scenario C (Stale & Offline Pressure Feed -> Combined B+C Tie-Breaker!):**
   - Click **Scenario C** (layering B+C simultaneously).
   - Show `DMA-GUL-014` (`STALE`) and `DMA-MDP-007` (`OFFLINE`) enter per-DMA **DEGRADED MODE** with last-known readings retained, original `2025-12-01T00:00:00Z` observation timestamps preserved, confidence capped below High, and `Human Review Required` enforced, while `DMA-DHN-003` stays `LIVE`.
4. **Human Case Ownership & Resilience Lab (`30 sec`):**
   - Open Case Management -> transition a work order and show the immutable audit trail preserving owner history.
   - Switch to **Observability & Load Test** -> show the live **4-Role Ablation Proof**, **100% Offline Accuracy / 1.00 Macro-F1**, **HiGHS MILP `OPTIMAL`**, and **0.00% load-test error rate**.

### Slide 3: System Architecture & Meaningful AI/ML (`3:40 - 4:35`, Abrar)
- Walk left-to-right across the 4 independent CPU intelligence roles:
  1. **Role 1 (Temporal NRW):** Day-of-week STL seasonal decomposition, MAD Z-scores, CUSUM, Page-Hinkley leak-onset change-point, IsolationForest, and empirical bootstrap 90% CI (`B=200`).
  2. **Role 2 (Hydraulic & SLA):** `HuberRegressor` pressure-vs-demand friction residual model, sensor staleness decay, and open work-order SLA urgency.
  3. **Role 3 (Multilingual Citizen NLP):** Bangla/Banglish cross-lingual normalizer, trained TF-IDF + LogisticRegression intent classifier, cosine-graph Union-Find deduplication, and bare-`"Mirpur"` ambiguity guard.
  4. **Role 4 (Impact & MILP Crew Optimizer):** `Ridge` factor attribution plus `scipy.optimize.milp` (HiGHS) binary integer program optimizing crew dispatch under shift capacity, Haversine distance, and safety exclusions.
- Emphasize: **Dedicated Fusion Policy Gate** resolves conflicts and single-role outages cleanly; `docker compose up --build` launches the entire CPU-only stack reproducibly.

### Slide 4: Measured Validation & Performance (`4:35 - 5:20`, Salma)
- Cite exact verified numbers only:
  - **13 / 13** automated end-to-end tests passing (Scenarios A, B, C, D, E, combined B+C, 6/6 invalid ingest rejections, PII redaction, case audit, all 3 resilience modes).
  - **100% Accuracy & 1.00 Macro-F1** strictly offline across 17 causal starter rows + 2 holdout controls (`DMA-BRD-005` leak caught at `PH=15.66`, `DMA-UTT-011` stayed normal at `PH=0.0`), zero `ground_truth_tag` leakage.
  - **Live Role-Ablation Sensitivity Proof:** All 4 roles shift scores and rankings (`max swings -33.0, -18.8, -27.9, -7.7`; `Kendall tau` drops to `0.786` when Role 4 is ablated).
  - **Concurrency Load Test (`0.00%` error rate across 900 requests):** `705 req/s` (`p95=17 ms`) cached steady-state @ 10 conc, `565 req/s` @ 50 conc, and `15.2 req/s` (`p95=698 ms`) on forced cold `?fresh=true` full ML/NLP/MILP recompute.

### Slide 5: Responsible Ops, Deployment & Close (`5:20 - 6:00`, Salma)
- Safe wording only (`suspected loss`, `needs verification`, `unusual pattern`), zero theft accusations, zero auto-dispatch, zero valve or billing mutation, automatic BD phone/email/NID PII redaction.
- Ready for municipal control-room pilot: runs on standard commodity CPU servers via Docker Compose with Prometheus `/metrics` and `/health`.
- **Close:** "Thank you. We are ready for your questions." *(Keep Slide 3 or Live Demo on screen during Q&A.)*

---

## 2. Tough Judge Q&A Cheat Sheet

**Q1: How do we know your 4 intelligence roles actually drive priority and aren't decorative?**  
- **A:** "Open the Observability tab (or `GET /api/intelligence/validation`). We run a live Leave-One-Role-Out ablation shadow check on the current queue. Removing Role 1 shifts `DMA-MDP-007` by `-33.0` pts and changes 2 ranks; Role 2 shifts `DMA-GUL-014` by `-18.8` pts; Role 3 shifts `DMA-DHN-003` by `-27.9` pts and changes 2 ranks; Role 4 shifts 4 ranks (`Kendall tau = 0.786`). Every role is also independently toggleable down in our Resilience Lab."

**Q2: Did your model cheat by reading `ground_truth_tag`?**  
- **A:** "Never. Neither `temporal_nrw.py`, `hydraulic_stress.py`, `citizen_nlp.py`, `impact_ranker.py`, nor `fusion/policy.py` ever selects or reads `ground_truth_tag`. The column is only read strictly offline inside `validation.py` and `cli.py holdout-eval` to compute accuracy and Macro-F1 after inference completes."

**Q3: Why did you build a 28-day synthetic baseline, and did you alter the starter CSV rows?**  
- **A:** "Starter metrics only cover 1 to 4 days per DMA, which is too short for seasonal-trend decomposition, MAD scale, or IsolationForest fitting. We preserved all 17 starter rows byte-for-byte (`is_synthetic_baseline = 0`) and generated 28 prior days per DMA (`224` rows, fixed seed `20261204`) anchored strictly to each DMA's earliest starter row with physical invariants (`night_flow < inflow/24`, positive loss). In the UI chart, synthetic baseline points are visually dashed."

**Q4: What happens if a pressure sensor dies AND a citizen report flood hits at the same time (Scenario B + C)?**  
- **A:** "Our Fusion Policy tracks degradation strictly per DMA, not globally. In Scenario B+C, `DMA-GUL-014` (`stale`) and `DMA-MDP-007` (`offline`) enter per-DMA degraded mode retaining their original `2025-12-01T00:00:00Z` observation timestamps, capping confidence below high, and forcing human review. Meanwhile `DMA-DHN-003` stays `live`, deduplicates the report flood via TF-IDF cosine-graph clustering, flags the SCADA conflict, and holds crew dispatch for verification first."

**Q5: Why use `scipy.optimize.milp` (HiGHS) instead of just picking Top-2 DMAs?**  
- **A:** "When multiple crews exist across Dhaka zones with different shift capacities, crew types (`acoustic_survey` vs `pressure_survey` vs `meter_audit`), and travel distances, greedy top-K ignores crew-type compatibility and Haversine travel cost. HiGHS solves the exact binary integer program in `3.3 ms` on CPU, maximizes priority plus NRW relief minus travel penalty, and enforces hard policy exclusions so billing artifacts or unverified social bursts never receive a field crew."

**Q6: Why didn't you call a cloud LLM for Bangla alerts or NLP?**  
- **A:** "Two reasons: reliability and grounding. Cloud LLMs add network latency, cost, external data privacy risks, and hallucination risk on sensor numbers. Our trained CPU `TfidfVectorizer + LogisticRegression` handles Bangla/English/Banglish in under `8 ms`, and our grounded Bangla/English explainer binds every number directly to stored database metrics with zero hallucinated readings and 100% offline operation."

**Q7: What happens if the ML model service crashes or the database becomes read-only?**  
- **A:** "We built and tested three live resilience fault modes in the Resilience Lab: (1) single-role down automatically re-normalizes remaining role weights and adds a signal-gap caveat; (2) full model service down switches to our deterministic Fallback Ranker with mandatory manual review; (3) DB read-only outage serves the last-known-good cached queue snapshot while blocking unsafe case writes cleanly with HTTP `503`."

**Q8: How does this scale beyond 8 DMAs to all of Dhaka WASA (~140+ DMAs)?**  
- **A:** "All four roles are vectorized per DMA and run in ~25-30 ms total for 8 DMAs (~400 ms for 140 DMAs on a single CPU core, or sub-50 ms sharded across workers). For city-scale production, SQLite WAL swaps cleanly to PostgreSQL/TimescaleDB with Redis cache invalidation behind the exact same FastAPI + Prometheus + Docker service boundary."
