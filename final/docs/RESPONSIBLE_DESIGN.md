# Responsible-Design Note & Human Review Boundaries

## 1. Human-in-the-Loop Operational Boundaries
NRW Command is strictly a **decision-support platform**, never an autonomous control system:
- **No Auto-Dispatch:** Even for Rank #1 critical cases, the platform recommends a crew slot (`CREW-N1 Slot 1/2`) and requires a human coordinator to assign, acknowledge, escalate, or close the work order. Every state transition is recorded in an immutable `case_audit` table with actor identity, timestamp, and owner preservation.
- **No Valve or Billing Automation:** The platform exposes zero physical actuator endpoints, zero shutoff triggers, and zero customer billing adjustment hooks.
- **Mandatory Human Review on Uncertainty:** Whenever signals conflict (Scenario B report flood vs flat SCADA), telemetry goes stale/offline (Scenario C), an intelligence role is down, or the Fallback Ranker is active, the Fusion Policy forces `review_required = true`, caps confidence (`low`/`medium`, never `high`), and displays exact caveats with original observation timestamps.

## 2. Safe Language & Non-Punitive Framing
- Every UI label, API explanation, and bilingual Bangla alert strictly uses non-accusatory utility wording: **`suspected loss`**, **`needs verification`**, and **`unusual pattern`**.
- The schema category `illegal_connection_review` is explicitly labeled in both API and UI as **"Review category only (requires field inspection; never a finding or verdict)"**. The system never claims theft or illegal use.
- All bilingual English and Bangla alerts are template-grounded directly to stored database and fusion metrics, tagged with an operational SOP code (`SOP-NRW-01` through `SOP-NRW-14`), and checked by a post-generation **Self-Healing Read-Back Verifier** (`backend/intelligence/explainer.py::verify_and_self_heal_advisory`) that verifies numeric consistency, sanitizes any banned accusatory or autonomous-shutoff phrasing, and enforces capped confidence plus `rank_frozen_at` disclosure whenever telemetry is degraded.

## 3. Documented False Positives & Failure Modes
1. **Billing-Batch Artifacts (Scenario A & `DMA-DHN-003` Nov 30):** Batch meter reads inflate `metered_consumption_kl` without changing `inflow_kl`, driving apparent loss negative. Our temporal engine detects this signature explicitly, suppresses excavation priority, and routes to `meter_audit`.
2. **Heat Demand Surges (Scenario D & `DMA-MDP-007` Nov 29):** Hot weather raises daytime inflow and metered consumption together while minimum night flow stays flat. Our fusion engine separates heat demand from physical night-flow leaks to prevent false leak alarms (or provides a dual-cause narrative when both overlap).
3. **Viral Social-Media Bursts (Scenario B):** Duplicate social reposts can flood a ward feed even when live SCADA inflow and pressure are normal. Our two-stage deduplicator collapses duplicates and damps social-channel weight so verification callbacks happen before committing scarce night crews.
4. **Ambiguous Citizen Locations:** Broad area mentions without block/sector detail (e.g., `"Mirpur"` alone) are flagged `needs_location_review` rather than silently assigned to a random DMA.

## 4. Privacy & Log Hygiene
- Demo records use synthetic IDs only (`DMA-*`, `RPT-*`, `WO-*`, `SITE-*`).
- A regex-based PII redaction filter (`backend/observability.py::redact_pii`) automatically scrubs Bangladesh mobile numbers (`+8801...` / `01...`), email addresses, and NID strings from citizen report logs, case notes, and rejected-ingest records before persistence or log emission.
- Zero secrets or credentials are hard-coded in source files.
