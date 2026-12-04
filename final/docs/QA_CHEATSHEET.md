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
*Click-by-click version with timings and recovery steps: `docs/DEMO_RUNBOOK.md`.*
1. **Baseline Hero View (`http://localhost:3000`):**
   - Point out Rank #1 (`DMA-MDP-007`) and Rank #2 (`DMA-GUL-014`) taking `CREW-N1` Slots 1/2 and 2/2 via HiGHS MILP optimization (`187.3 kL/day` expected NRW relief, `5.59 km` Haversine travel). On the **Dhaka DMA Map** tab the same plan is drawn as a route from the CREW-N1 base with its km label.
   - Click `DMA-GUL-014` -> show the 28-day dashed synthetic baseline vs solid observations, 4-role fusion flow diagram, and grounded **Bangla operational alert** with Bangla numerals.
2. **Hard Case 1 - Scenario B (Citizen Report Flood vs Flat SCADA):**
   - Click **Scenario B** in the top replay bar.
   - The change strip under the tabs names every DMA that moved and why. Show `DMA-DHN-003` jump up with a yellow **`CONFLICT`** badge (`report_driven_suspicion`, `10+` raw reports clustered down to unique clusters via TF-IDF + Cosine Graph, **Low confidence**, **`Hold crew - verify reports first`**), while verified physical leaks stay #1 and #2.
3. **Hard Case 2 - Scenario C (Stale & Offline Pressure Feed -> Combined B+C Tie-Breaker!):**
   - Click **B+C Combined** (every replay except E resets first, so clicking C after B would drop B).
   - Show `DMA-GUL-014` (`STALE`) and `DMA-MDP-007` (`OFFLINE`) enter per-DMA **DEGRADED MODE** with last-known readings retained, original `2025-12-01T00:00:00Z` observation timestamps preserved, confidence capped below High, and `Human Review Required` enforced, while `DMA-DHN-003` stays `LIVE`.
4. **Human Case Ownership & Resilience Lab (`30 sec`):**
   - Open Case Management -> transition a work order and show the immutable audit trail preserving owner history.
   - Switch to **Observability & Load Test** -> show the live **4-Role Ablation Proof**, **100% Offline Accuracy / 1.00 Macro-F1**, **HiGHS MILP `OPTIMAL`**, and **0.00% load-test error rate**.

### Slide 3: System Architecture & Meaningful AI/ML (`3:40 - 4:35`, Abrar)
- The slide shows one diagram: four roles feed the fusion policy (weights 36/24/16/24%), which sends dispatchable DMAs to the MILP night crew plan and holds conflicting or stale ones as "verify first"; the coordinator decides on both. Walk it left to right; the detail per role, if asked:
  1. **Role 1 (Temporal NRW):** Day-of-week STL seasonal decomposition, MAD Z-scores, CUSUM, Page-Hinkley leak-onset change-point, IsolationForest, and empirical bootstrap 90% CI (`B=200`).
  2. **Role 2 (Hydraulic & SLA):** `HuberRegressor` pressure-vs-demand friction residual model, sensor staleness decay, and open work-order SLA urgency.
  3. **Role 3 (Multilingual Citizen NLP):** Bangla/Banglish cross-lingual normalizer, trained TF-IDF + LogisticRegression intent classifier, cosine-graph Union-Find deduplication, and bare-`"Mirpur"` ambiguity guard.
  4. **Role 4 (Impact & MILP Crew Optimizer):** `Ridge` factor attribution plus `scipy.optimize.milp` (HiGHS) binary integer program optimizing crew dispatch under shift capacity, Haversine distance, and safety exclusions.
- Emphasize: **Dedicated Fusion Policy Gate** resolves conflicts and single-role outages cleanly; `docker compose up --build` launches the entire CPU-only stack reproducibly.

### Slide 4: Measured Validation & Performance (`4:35 - 5:20`, Salma)
- Cite exact verified numbers only:
  - **19 / 19** automated tests passing inside Docker (Scenarios A, B, C, D, E, combined B+C, sequential A->E replay + WAL persistence, 6/6 invalid ingest + partial holdout CSV rejections, PII redaction, case audit, all 3 resilience modes, What-If simulator, self-healing SOP explainer + `rank_frozen_at`, adversarial 4xx checks).
  - **100% Accuracy & 1.00 Macro-F1** strictly offline across 17 causal starter rows + 2 holdout controls (`DMA-BRD-005` leak caught at `PH=15.66`, `DMA-UTT-011` stayed normal at `PH=0.0`), zero `ground_truth_tag` leakage.
  - **Live Role-Ablation Sensitivity Proof:** removing any one role moves priority scores (baseline swings `-33.0`, `-18.8`, `+3.9`, `-7.7` pts for Roles 1 to 4); Roles 1, 3 and 4 also reorder the queue (`Kendall tau` down to `0.786` without Role 4). The numbers are computed live on the current queue, so after a scenario replay read them off the Observability tab.
  - **Concurrency Load Test (`0.00%` error rate across 900 requests):** `289 req/s` (`p95=58 ms`) cached steady-state @ 10 conc, `187 req/s` @ 50 conc, and `15.3 req/s` (`p95=1244 ms`) on forced cold `?fresh=true` full ML/NLP/MILP recompute (Docker run, `LOAD_TEST_REPORT.md`).

### Slide 5: Responsible Ops, Deployment & Close (`5:20 - 6:00`, Salma)
- Safe wording only (`suspected loss`, `needs verification`, `unusual pattern`), zero theft accusations, zero auto-dispatch, zero valve or billing mutation, automatic BD phone/email/NID PII redaction.
- Ready for municipal control-room pilot: runs on standard commodity CPU servers via Docker Compose with Prometheus `/metrics` and `/health`.
- **Close:** "Thank you. We are ready for your questions." *(Keep Slide 3 or Live Demo on screen during Q&A.)*

---

## 2. Tough Judge Q&A Cheat Sheet

**Q1: How do we know your 4 intelligence roles actually drive priority and aren't decorative?**  
- **A:** "Open the Observability tab (or `GET /api/intelligence/validation`). We run a live Leave-One-Role-Out ablation on the current queue. At baseline, removing Role 1 moves `DMA-MDP-007` by `-33.0` pts and changes 2 ranks; Role 2 moves `DMA-GUL-014` by `-18.8` pts (scores only, no rank change); Role 3 moves `DMA-MDP-007` by `+3.9` pts and changes 2 ranks; Role 4 moves `DMA-JTR-002` by `-7.7` pts and changes 4 ranks (`Kendall tau = 0.786`). Every role can also be taken down on its own in our Resilience Lab."

**Q2: Did your model cheat by reading `ground_truth_tag`?**  
- **A:** "Never. Neither `temporal_nrw.py`, `hydraulic_stress.py`, `citizen_nlp.py`, `impact_ranker.py`, nor `fusion/policy.py` ever selects or reads `ground_truth_tag`. The column is only read strictly offline inside `validation.py` and `cli.py holdout-eval` to compute accuracy and Macro-F1 after inference completes."

**Q3: Why did you build a 28-day synthetic baseline, and did you alter the starter CSV rows?**  
- **A:** "Starter metrics only cover 1 to 4 days per DMA, which is too short for seasonal-trend decomposition, MAD scale, or IsolationForest fitting. We preserved all 17 starter rows byte-for-byte (`is_synthetic_baseline = 0`) and generated 28 prior days per DMA (`224` rows, fixed seed `20261204`) anchored strictly to each DMA's earliest starter row with physical invariants (`night_flow < inflow/24`, positive loss). In the UI chart, synthetic baseline points are visually dashed."

**Q4: What happens if a pressure sensor dies AND a citizen report flood hits at the same time (Scenario B + C)?**  
- **A:** "Our Fusion Policy tracks degradation strictly per DMA, not globally. In Scenario B+C, `DMA-GUL-014` (`stale`) and `DMA-MDP-007` (`offline`) enter per-DMA degraded mode retaining their original `2025-12-01T00:00:00Z` observation timestamps, capping confidence below high, and forcing human review. Meanwhile `DMA-DHN-003` stays `live`, deduplicates the report flood via TF-IDF cosine-graph clustering, flags the SCADA conflict, and holds crew dispatch for verification first."

**Q5: Why use `scipy.optimize.milp` (HiGHS) instead of just picking Top-2 DMAs?**  
- **A:** "When multiple crews exist across Dhaka zones with different shift capacities, crew types (`acoustic_survey` vs `pressure_survey` vs `meter_audit`), and travel distances, greedy top-K ignores crew-type compatibility and Haversine travel cost. HiGHS solves the exact binary integer program in milliseconds on CPU (1 to 15 ms across our runs), maximizes priority plus NRW relief minus travel penalty, and enforces hard policy exclusions so billing artifacts or unverified social bursts never receive a field crew."

**Q6: Why didn't you call a cloud LLM for Bangla alerts or NLP?**  
- **A:** "Two reasons: reliability and grounding. Cloud LLMs add network latency, cost, external data privacy risks, and hallucination risk on sensor numbers. Our trained CPU `TfidfVectorizer + LogisticRegression` handles Bangla/English/Banglish in under `8 ms`, and our grounded Bangla/English explainer (`explainer.py`) attaches SOP references (`SOP-NRW-*`) and runs a post-generation **Self-Healing Read-Back Verifier** that checks numeric grounding, strips punitive wording, and enforces degraded uncertainty caps + `rank_frozen_at` with 100% offline operation."

**Q7: What happens if the ML model service crashes or the database becomes read-only?**  
- **A:** "We built and tested three live resilience fault modes in the Resilience Lab: (1) single-role down automatically re-normalizes remaining role weights and adds a signal-gap caveat; (2) full model service down switches to our deterministic Fallback Ranker with mandatory manual review; (3) DB read-only outage serves the last-known-good cached queue snapshot while blocking unsafe case writes cleanly with HTTP `503`."

**Q8: How does this scale beyond 8 DMAs to all of Dhaka WASA?**  
- **A:** "A full recompute of all four roles, fusion and the MILP takes a median of 38 ms for our 8 DMAs on one CPU core, and the cached queue serves 289 req/s at 10 concurrent clients in Docker. The roles work per DMA, so cost grows with the DMA count, and the mutation-versioned cache means we only recompute when data changes. For city scale, SQLite WAL swaps to PostgreSQL/TimescaleDB with Redis cache invalidation behind the same FastAPI + Prometheus + Docker boundary; a citywide benchmark is the next measurement we would run."
