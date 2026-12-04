# NSUCEC NeuraHack 2026: Team The Absurdists

Workspace repository for **Team The Absurdists** competing in **BYD Presents NSUCEC NeuraHack 2026**.

## Final Round Submission (`final/`): NRW Command

**NRW Command** is a 100% CPU-only **Water Loss & Leak Prioritization Command Platform** for Dhaka utility control rooms:
- **4 Meaningful CPU Intelligence Roles + Deterministic Fusion Policy:** Temporal NRW (STL + MAD + CUSUM + Page-Hinkley + IsolationForest + Bootstrap 90% CI), Hydraulic & SLA Stress (`HuberRegressor` + staleness decay), Multilingual Bangla/English/Banglish Citizen NLP (`TfidfVectorizer` + `LogisticRegression` + Cosine-Graph Union-Find dedup + PII redaction), and Impact & Constrained Crew Optimizer (`Ridge` + HiGHS `scipy.optimize.milp`).
- **Unified 3D Digital Twin + 5-Tab Operator Workbench:** Interactive 3D Dhaka landing page (`/`), ranked Priority Queue with river-level gauges, Case Inspector with grounded English/Bangla alerts + SOP grounding (`SOP-NRW-*`) + Post-Generation Self-Healing Read-Back Verifier, Dhaka DMA Map with MILP routes, What-If Policy & Crew Simulator, Resilience & Chaos Lab, and Observability & Ablation Proof.
- **Verified Evidence:** `19/19` automated tests passing inside Docker, `100%` offline accuracy / `1.00` Macro-F1 (zero `ground_truth_tag` leakage), `4/4` live leave-one-role-out ablation verified, `0.00%` error rate across 900 concurrency load-test requests (`289 req/s` cached, `15.3 req/s` forced fresh), and `10/10 PASS` pre-submission rubric & hygiene audit.

### One-Command Launch (Docker Compose)
```bash
cd final
docker compose up --build
```
- **Platform UI (3D Landing + Live Workbench):** `http://localhost:3000`
- **Backend OpenAPI Docs & Health:** `http://localhost:8000/docs` | `http://localhost:8000/health` | `http://localhost:8000/metrics`

### Final Round Documentation Index
- **Full Setup, CLI & Deliverables Guide:** [final/README.md](final/README.md)
- **Architecture & Resilience:** [final/docs/ARCHITECTURE.md](final/docs/ARCHITECTURE.md) | [final/docs/architecture_diagram.html](final/docs/architecture_diagram.html) | [final/docs/architecture_diagram.pdf](final/docs/architecture_diagram.pdf)
- **Data Methodology & Responsible Design:** [final/docs/DATA_NOTE.md](final/docs/DATA_NOTE.md) | [final/docs/RESPONSIBLE_DESIGN.md](final/docs/RESPONSIBLE_DESIGN.md)
- **Load Test Report:** [final/docs/LOAD_TEST_REPORT.md](final/docs/LOAD_TEST_REPORT.md)
- **Pitch Deck, Backup Video & Study Guide:** [final/docs/presentation.html](final/docs/presentation.html) | [final/docs/The_Absurdists_Pitch_Deck.pdf](final/docs/The_Absurdists_Pitch_Deck.pdf) | [final/docs/DEMO_BACKUP.mp4](final/docs/DEMO_BACKUP.mp4) | [final/docs/team_beginner_explainer_diagram.html](final/docs/team_beginner_explainer_diagram.html) | [final/docs/DEMO_RUNBOOK.md](final/docs/DEMO_RUNBOOK.md) | [final/docs/QA_CHEATSHEET.md](final/docs/QA_CHEATSHEET.md)

---

## Preliminary Round (`preliminary/`)

- **ScamShield BD** (multilingual fraud classification): **2nd place (`#2 / 163` teams)** (`0.99526` public score).
- See [preliminary/README.md](preliminary/README.md) for architecture details, validation metrics, random seeds, and reproduction steps.

## Excluded from Git

Local `.env` files, working notes, database snapshots, and Python/Node build caches are excluded via `.gitignore`.
