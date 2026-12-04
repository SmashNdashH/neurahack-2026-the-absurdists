# Product

<!-- impeccable:product-schema 1 -->

Every fact below was inferred from the repository (`final/docs/`, `final/backend/`, the Final Round brief) without an interview round; the session ran unattended under a 2:00 PM feature freeze.

## Platform

web

## Users

Night-shift NRW (non-revenue water) coordinator at a Dhaka water utility control room, deciding at about 2 AM where one or two night crews go across eight DMAs (district metered areas). Secondary audience today: hackathon judges watching a projected demo at 125% zoom, and walking up to the laptop afterwards.

## Product Purpose

NRW Command ranks DMAs by suspected water loss from four kinds of evidence (night-flow drift, pressure stress, citizen reports in Bangla and English, impact on critical sites), plans tonight's crew run with a MILP, and holds conflicting or stale cases for verification. Success: the coordinator sends crews to real leaks first, never to a report flood or a dead sensor, and can explain every dispatch afterwards.

## Positioning

Models propose, a deterministic policy decides, and a human approves every dispatch. Four independent CPU roles feed one fusion policy with a conflict gate and a stale-feed cap; every recommendation carries its evidence, its confidence and an immutable audit trail.

## Operating Context

Control-room desk at night; shared backend; scenario replays (billing spike, report flood, stale pressure, heat plus leak, case closure); Resilience lab for chaos tests and invalid ingest; Observability tab with role ablation, offline evaluation and the MILP summary. Bangla alert brief copied to field crews.

## Capabilities and Constraints

- Live: ranked queue, case inspector with four role panels, Dhaka DMA map with the MILP route, scenario replays and diff strip, audit JSON export, Bangla and English brief, chaos lab, invalid-ingest test, ablation proof, read-only What-If simulator (`POST /api/queue/simulate`), bulk CSV ingest (`POST /api/ingest/upload`, mutates the shared DB).
- Never: theft verdicts, auto-dispatch, valve or billing control, high confidence on stale or offline feeds, reading `ground_truth_tag` at inference.
- Wording stays non-accusatory: "suspected loss", "needs verification", "unusual pattern".
- Every button, tab and label named in `final/docs/DEMO_RUNBOOK.md` must keep its text.

## Brand Commitments

Name: NRW Command. Bangla text is first-class (`lang="bn"`, Noto Sans Bengali).

## Evidence on Hand

Measured: 16/16 tests, offline macro-F1 1.00 on 19 labelled rows, 0.00% errors over 900 load-test requests, ablation swings -33.0 / -18.8 / +3.9 / -7.7 points, MILP OPTIMAL. Data is synthetic Dhaka DMA data; no real utility customers or deployments exist and none may be claimed.

## Product Principles

1. The coordinator decides; the screen recommends and shows why.
2. Doubt is visible: stale feeds, conflicts and low confidence are never dressed as certainty.
3. Every number on screen reruns from the repo.
4. Readable at 2 AM and on a projector.

## Accessibility & Inclusion

WCAG 2.2 AA: keyboard tabs, visible focus, aria-live toasts, reduced motion and a Pause motion control, Bangla rendered with the right font and language tag.
