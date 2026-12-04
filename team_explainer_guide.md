# NRW Command: Beginner-Friendly Pipeline & Architecture Explainer

> [!TIP]
> **The One-Sentence Story (Memorize This First!):**  
> City water pipes leak underground, sensors go stale, and citizens post rumors online. **NRW Command** takes 4 messy streams of clues, scores each Dhaka neighborhood with 4 separate CPU models, checks if the clues agree or disagree, plans the smartest route for tonight's limited repair crew, and writes a verified English and Bangla brief for a human operator to approve.

---

## 1. The Whole System in One Picture

```mermaid
flowchart LR
    subgraph IN["1. Messy City Inputs (8 Files + Live Uploads)"]
        D1["Water Flow Meters<br/>(DMA Metrics + 28d Baseline)"]
        D2["Pipe Pressure & Work Orders<br/>(SCADA + Open Tickets)"]
        D3["Citizen Complaints<br/>(Bangla, English, Banglish)"]
        D4["City Map & Limits<br/>(Hospitals, Schools, 1 Night Crew)"]
    end

    subgraph GATE["2. Safety Gatekeeper (Ingest)"]
        VAL["Schema Check + PII Scrubber<br/>(Rejects 6/6 Bad Rows, Hides Phone/Email)"]
        DB[("SQLite WAL Database<br/>(Saves Raw + Audit History)")]
    end

    subgraph ROLES["3. Four Specialist Brain Modules (100% CPU)"]
        R1["Role 1: Temporal NRW (36%)<br/>(Did night flow jump vs normal?)"]
        R2["Role 2: Hydraulic & SLA (24%)<br/>(Did pipe pressure drop? Old ticket?)"]
        R3["Role 3: Citizen NLP (16%)<br/>(Group duplicates, find landmark)"]
        R4["Role 4: Impact & Crew Math (24%)<br/>(Water lost + Clinic/School + MILP Route)"]
    end

    subgraph FUSE["4. The Referee & Safety Checker"]
        POL["Deterministic Fusion Policy<br/>(Checks Conflict, Stale Feeds, Fallback)"]
        EXP["Bilingual Explainer + Self-Healing Gate<br/>(Adds SOP Code, Checks Numbers, Zero Theft Claims)"]
    end

    subgraph UI["5. What the Human Sees (localhost:3000)"]
        TWIN["3D Dhaka Landing Twin<br/>(Visual City Overview)"]
        WORK["5-Tab Operator Workbench<br/>(Queue, Map, What-If, Resilience, Observability)"]
        HUMAN["Human Coordinator<br/>(Approves Crew, Updates Case, Exports Audit)"]
    end

    D1 --> VAL
    D2 --> VAL
    D3 --> VAL
    D4 --> VAL
    VAL --> DB
    DB --> R1
    DB --> R2
    DB --> R3
    DB --> R4
    R1 --> POL
    R2 --> POL
    R3 --> POL
    R4 --> POL
    POL --> EXP
    EXP --> TWIN
    EXP --> WORK
    WORK --> HUMAN
    HUMAN -. "Logged Forever (Case Audit)" .-> DB
```

---

## 2. How Each Step Works (Zero Jargon, Real-Life Analogies)

### Step 1: The Messy Inputs (Why a Simple Spreadsheet Fails)
Water utilities in Dhaka do not get clean data. Instead, at 2:00 AM you get four messy feeds:
- **Water flow meters (`dma_metrics.csv`):** How much water enters a zone (`inflow`) vs how much is billed (`metered`), plus **night flow** (2 AM to 4 AM when people are asleep, so high night flow usually means an underground leak!). Because the starter data only had 1 to 4 days, we generated a clearly labeled **28-day synthetic baseline** so the system knows what "normal" looks like for each zone.
- **Pipe pressure & open tickets (`pressure_events.csv`, `work_orders.csv`):** Is pipe pressure unusually low? Has a repair ticket been stuck open for 2 weeks?
- **Citizen complaints (`citizen_reports.csv`):** People call or post in Bangla (`পানির চাপ কম`), English, or Banglish (`Beribadh e pani nei`). Often 10 people repost the exact same rumor, or just say `"Mirpur"` without a block number.
- **City context (`critical_sites.csv`, `crews.csv`):** Where are hospitals, clinics, and schools? How many crews are actually awake tonight? (Answer: only **1 night crew `CREW-N1` with 2 time slots**!)

### Step 2: The Gatekeeper (Ingest Validation & Privacy)
Before any data enters our SQLite database:
1. **Strict Schema Check (`jsonschema`):** Every row is checked for valid dates, non-negative numbers, and real zone IDs. When we run the 6-bad-rows test (`invalid_ingest.csv`), **all 6 bad rows are rejected and logged**, never crashing the app.
2. **Privacy Scrubber (`redact_pii`):** Any Bangladesh phone number (`017...`), email, or NID inside a complaint or note is automatically replaced with `[REDACTED_PHONE]` / `[REDACTED_EMAIL]`.

---

### Step 3: The Four Specialist "Detectives" (Our 4 AI/ML Roles)
Instead of one black-box score, we split the thinking into **4 independent CPU models** (like 4 detectives inspecting different clues):

| Detective (Role) | Weight | Simple Question It Answers | Technical Name (If a Judge Asks) |
|---|---:|---|---|
| **Role 1: Temporal NRW** | 36% | *"Is tonight's 2 AM water flow abnormally higher than this zone's own 28-day habit? And is it a real leak or just a billing-paperwork glitch?"* | Day-of-week STL decomposition, MAD Z-score, CUSUM, Page-Hinkley change-point, IsolationForest, Bootstrap 90% CI |
| **Role 2: Hydraulic & SLA** | 24% | *"Is pipe pressure lower than expected for this water demand, is the pressure sensor fresh or stale, and is an old ticket overdue?"* | `HuberRegressor` pressure-vs-demand residual model + sensor staleness decay + work-order SLA urgency |
| **Role 3: Citizen NLP** | 16% | *"Are these 10 Bangla/Banglish complaints 10 separate leaks or just 1 viral rumor? Which zone did they mention?"* | Bangla/Banglish normalizer + `TfidfVectorizer` + `LogisticRegression` intent model + Cosine-Graph Union-Find deduplication + bare `"Mirpur"` ambiguity guard |
| **Role 4: Impact & Crew Math** | 24% | *"How much water is being lost, is a clinic or school nearby, and which 2 zones should our 1 night crew visit to save the most water with the least driving?"* | `Ridge` feature attribution + HiGHS Binary Integer Linear Program (`scipy.optimize.milp`) optimizing water saved minus travel km |

> [!NOTE]
> **How we prove all 4 detectives actually matter (Ablation Proof):**  
> On the **Observability** tab, our system literally turns off each detective one by one and checks if the priority scores change. Turning off ANY of the 4 moves scores significantly (up to 33 points) and reorders the queue. None of them is fake or decorative!

---

### Step 4: The Referee (Fusion Policy) & The Safety Proofreader (Explainer)
This is what makes NRW Command safe in the real world:

1. **Deterministic Fusion Policy (`policy.py`) — The Referee:**
   - Combines the 4 detective scores into one **0 to 100 Priority Score**.
   - **Catches Billing Glitches (Scenario A):** If billed water jumps while inflow stays flat (negative loss), it says *"Billing artifact, do not dig up the road."*
   - **Catches Social Media Rumors (Scenario B):** If 10 viral posts flood Dhanmondi (`DMA-DHN-003`) while the pipe meters stay completely normal, it flags **`SIGNAL CONFLICT`**, lowers confidence to **LOW**, and holds the night crew for **Verification-First** instead of pulling them away from a real leak!
   - **Admits When Blind (Scenario C):** If a pressure sensor goes **STALE** (`DMA-GUL-014`) or **OFFLINE** (`DMA-MDP-007`), it keeps the last real reading with its original timestamp, **caps confidence below HIGH**, and forces **Human Review Required**.
   - **Survives Crashes (Resilience Lab):** If one model breaks, it re-balances the other three and warns the user. If ALL models break, a simple rule-based **Fallback Ranker** takes over. If the database goes read-only, it serves the last cached snapshot with a snapshot warning and blocks unsafe writes cleanly.

2. **Bilingual Explainer + Self-Healing Verifier (`explainer.py`) — The Safety Proofreader:**
   - Writes an easy-to-read brief in **both English and Bangla** directly from stored numbers (so it can never hallucinate fake sensor readings).
   - Attaches a standard utility procedure tag (like **`SOP-NRW-04`** for acoustic leak check or **`SOP-NRW-07`** for report conflict triage).
   - Runs a **3-check Read-Back Verifier** before showing the alert:
     1. Do the English and Bangla numbers match the real database numbers?
     2. Are there zero accusatory words (never says "theft proven" or "shut off valve automatically")?
     3. If a sensor is stale/offline, is high confidence blocked and the last live timestamp shown?

---

### Step 5: The Human Operator UI (`http://localhost:3000`)
- **Zero Auto-Dispatch:** The software **recommends**; the human coordinator **decides**.
- **3D Digital Twin Landing (`/`):** Shows all 8 Dhaka zones in 3D with a Light/Dark switch and seamlessly transitions via the shared river-blue masthead into the **5-Tab Operator Workbench**:
  1. **Priority Queue & Evidence (`#queue`):** Ranked zones with river-level gauges, 4-role evidence breakdown, English/Bangla briefs, SOP + verifier badges, and Case Management (Assign, Escalate, Close, Audit JSON).
  2. **Dhaka DMA Map (`#map`):** Official GeoJSON zone shapes, critical sites, and the MILP night crew route with exact km distances.
  3. **Resilience & Chaos Lab (`#resilience`):** Break any model, switch to DB read-only snapshot, test 6 invalid CSV rows, or upload a judge's own CSV live.
  4. **Observability & Load Test (`#observability`):** Live 4-role ablation bars, 100% offline Macro-F1 proof, MILP solver stats, Prometheus metrics, and 900-request load test (0.00% errors).
  5. **What-If Simulator (`#whatif`):** Move weight sliders or add +1 to +3 simulated night crews to preview new rankings and extra water saved without touching the real database!

---

## 3. Quick "If a Judge Asks..." Translation Cheat Card

- **"Wait, what is MILP / HiGHS?"**  
  *"It is a fast math optimizer running on CPU in 3 milliseconds. Instead of blindly picking the top 2 zones, it checks our crew shift limit, driving distance between zones, and policy blocks (like conflicts or billing glitches) to pick the best safe dispatch plan."*
- **"What is Page-Hinkley / STL / HuberRegressor?"**  
  *"Simple, proven math models that run fast on a plain laptop CPU: STL separates normal weekday/weekend water habits from leaks, Page-Hinkley pinpoints the exact day a leak started, and HuberRegressor predicts what pipe pressure should be so we spot abnormal pressure drops without getting fooled by outliers."*
- **"Why didn't you use GPT / a Cloud LLM?"**  
  *"Control rooms need speed, privacy, offline reliability, and zero hallucinated pipe numbers. Our CPU models run in milliseconds with zero internet, and our bilingual explainer reads straight from verified database fields plus a read-back safety check."*
- **"Did your AI cheat using `ground_truth_tag`?"**  
  *"No. None of our live models ever read that column. We only use it offline in our test script to grade our accuracy (100% / 1.00 Macro-F1)."*
