# Next-Hackathon Winning Playbook (Battle-Tested After NeuraHack 2026)

Built directly from the lessons of **NSUCEC NeuraHack 2026** (#2 / 163 in Preliminary Round, full end-to-end CPU platform shipped in Final Round) so **tomorrow's hackathon** converts strong engineering into a **Top-3 / 1st-place finish**.

---

## 1. The 3 Hard Rules That Decide Table Judging

### Rule 1: Win the First 5 Seconds Visually (The "Stop-Walking" Hook)
In a noisy hackathon hall, judges give your screen **5 seconds** before deciding whether you feel like a finalist or an average dashboard.
- **Do NOT build a muted, generic gray corporate dashboard.** Even if your backend is brilliant, flat gray cards look forgettable from 4 feet away.
- **Pick ONE bold, unforgettable visual centerpiece in Minute 15:**
  - **Geospatial / City / Ops track:** Use a **real live street map** (Google Maps API, Mapbox GL, or MapLibre + live Carto/OSM tiles) with **live moving markers, pulsing heat/radar halos, animated route lines, and real Street View / satellite toggle**.
  - **Consumer / Creative / DevTools track:** Choose a **high-personality art direction** nobody else in the room has (tactile 8-bit / arcade telemetry, crisp dark mission-control glass HUD, or kinetic interactive canvas with live real-time stream counters).
- **Guardrail for UI polish passes:** Never let a late CSS clean-up pass mute your hero contrast or turn your bold centerpiece into dull neutral grays. Keep contrast sharp and visual drama alive!

### Rule 2: The Whiteboard Ownership Rule (Zero Black-Box Jargon)
AI agents can write 6 advanced ML algorithms in 10 minutes, but **if a teammate hesitates when a judge asks "how does that model work?", you lose the table interview immediately**.
- **Choose 2 to 3 clean, intuitive models** that every single teammate can draw on a napkin and explain in **20 seconds of plain English**:
  - Good: *Rolling 28-day median baseline + anomaly score*, *Linear/Ridge regression residual*, *TF-IDF + Cosine similarity deduplication*, *Greedy or Integer Linear crew routing*.
  - Dangerous if un-rehearsed: Stacking 8 textbook acronyms (`STL`, `MAD`, `Page-Hinkley`, `CUSUM`, `IsolationForest`, `HuberRegressor`, `HiGHS MILP`, `NFKC`) without drilling simple spoken translations first!
- **Every technical feature gets a 1-sentence "Say This Out Loud" line** written into a team crib sheet the moment it is built (not 10 minutes before judging!).

### Rule 3: The 90-Minute Hard Code Freeze (Non-Negotiable!)
Most teams lose in the last 2 hours because they keep adding invisible backend tests and micro-tweaks instead of practicing the pitch.
- **Freeze ALL feature coding 90 minutes before judging starts.**
- Spend the final 90 minutes strictly on:
  1. **3 full timed mock table demos** (3 min live walkthrough + 2 min hostile judge Q&A, rotating who answers!).
  2. **Recording a 60-90s continuous live-motion backup video** (`Playwright` or `OBS`, edge-to-edge 1080p).
  3. **Packaging every exact deliverable** requested by the organizer form (public GitHub + public Google Drive folder verified in Incognito!).

---

## 2. Sprint Timeline for Tomorrow's Hackathon

| Window | Primary Focus | Hard Exit Gate (Do Not Move On Until Done) |
|---|---|---|
| **0% - 10%** | Read Problem Statement & Rubric Weights | Lock 1-sentence pitch, 1 **5-Second Visual Wow** centerpiece, simple 2-3 model stack, and exact team lanes (Driver / Storyteller / Q&A). |
| **10% - 35%** | **Wow Frontend + Live Map / Visual Centerpiece FIRST** | Real interactive map/canvas/bold UI rendering live data on screen with zero dead cards. |
| **35% - 65%** | Core Backend + Simple Explainable AI + DB + Scenarios | End-to-end real data flow working, 1-click scenario/demo buttons wired, Docker Compose up. |
| **65% - 80%** | Proof Layer (Tests, Load Test, Resilience, Architecture PDF) | Automated tests pass, live fault/bad-data button works, crisp 1-page Architecture PDF + 5-slide Pitch Deck ready. |
| **80% - 100%** | **HARD CODE FREEZE: Rehearsal, Video & Submission** | 3 mock table interviews finished, `DEMO_BACKUP.mp4` verified, GitHub & Google Drive tested in Incognito, submitted 15 min early! |

---

## 3. The 8 Table-Judge Questions to Fill In & Drill Before Judging

Fill in **2 plain-English sentences** for each of these 8 questions right at the 90-minute freeze mark (zero buzzwords allowed!):

1. **Architecture in 20 seconds:** *"Data enters at X -> validated/cleaned by Y -> scored by our [2-3 simple models] -> checked by our rule layer -> shown on the live UI where a human approves action Z."*
2. **Database & bulk scale:** *"We use [SQLite WAL / Postgres] right now with strict row validation and upsert so bad rows never crash good rows and re-uploads never duplicate. For city/production scale, our DB layer is isolated in one module so we swap to [Postgres + TimescaleDB / Redis] without changing our models or UI."*
3. **Exact AI/ML roles (plain English):** Name each model + the 1 simple question it answers + how you prove it actually matters (e.g., live ablation or toggling it off).
4. **Language / messy input / out-of-scope handling:** How do you handle typos, mixed languages, missing fields, or totally weird/out-of-scope inputs safely without making a wrong decision?
5. **Where are the demo scenarios / edge cases?** Know the exact button to click for every judge test case (and what changes on screen!).
6. **Where does the human take action?** Show the exact panel where a human assigns, edits, or approves with an audit trail.
7. **Deployment & post-launch monitoring (CI/CD):** Point to `docker compose up`, `/health`, `/metrics`, and state the 3-step production plan: *GitHub Actions runs tests before building Docker -> deploy to staging with `/health` check -> Prometheus/Grafana alerts on errors, latency, stale data, and false-positive drift.*
8. **Why is yours better than a naive baseline / raw ChatGPT prompt?** Speed, offline/local reliability, grounded numbers (zero hallucination), deterministic safety rules, and real operational constraints.

---

## 4. Reusing Your 24 Installed Skills Tomorrow (10-Second Setup)

All 24 skills from this repository are stored cleanly in `.claude/skills/`. To copy them straight into tomorrow's new hackathon folder in PowerShell:

```powershell
$NEW_REPO = "C:\Path\To\Tomorrows_Hackathon"
New-Item -ItemType Directory -Force -Path "$NEW_REPO\.claude" | Out-Null
Copy-Item -Recurse -Force "C:\Users\abrar\Downloads\The Absurdists\.claude\skills" "$NEW_REPO\.claude\skills"
```
*(If using Puku CLI tomorrow too, copy the exact same folder to `"$NEW_REPO\.puku-cli\skills"`.)*

### Best Skills to Invoke Tomorrow (and When)
- **Hour 0:** `hackathon-7hr-sprint-architect` + `hackathon-scope-and-rubric` (map rubric points to deliverables in 5 minutes).
- **Hours 1-3 (Visual Wow):** `frontend-design` + `ui-ux-pro-max` + `taste-skill` (tell the agent explicitly: **"Keep a bold, memorable visual centerpiece like live Google Maps / MapLibre or distinctive high-contrast aesthetic; do NOT mute it into flat gray!"**).
- **Hours 3-5 (Visual Proof):** `diagram-design` (clean 1-page SVG/PDF architecture poster) + `slides` (5-slide zero-overflow 16:9 HTML/PDF deck).
- **Final 90 Minutes:** `hackathon-unbreakable-demo` + `hackathon-pitch-and-qa` (build the plain-English spoken Q&A card + rehearse live!).

---

## 5. Pre-Submission Sanity Checklist (5 Minutes)
- [ ] Repo is **Public** on GitHub and `git status` is clean (`0 ahead / 0 behind`).
- [ ] Zero secrets committed (`.env`, API keys, `.eml` personal emails stay in `.gitignore`).
- [ ] Google Drive folder matches the **exact named items** on the submission form (e.g., `Architecture Diagram`, `Synthetic Data`, `Pitch Deck`, `Demo Video`) and is set to **Anyone with the link -> Viewer**.
- [ ] Both GitHub and Google Drive links opened and verified inside an **Incognito** browser window!
- [ ] Live laptop demo reset to clean baseline, zoom set to `125%`, bookmarks bar hidden (`Ctrl+Shift+B`), Do Not Disturb ON, backup video minimized behind Chrome.
