# Demo Runbook: NRW Command

Three scripts: a pre-flight check, a 90-second backup recording, and a 3-minute walk-up demo for judges at the table. The stage pitch timing and Q&A answers live in `QA_CHEATSHEET.md`.

## 1. Pre-flight (10 minutes before any demo)

1. Services up. From `final/`:
   ```powershell
   docker compose ps                      # backend "healthy", frontend "Up"
   curl.exe -s http://localhost:8000/health
   ```
   If either is down: `docker compose up -d` and wait for `healthy`.
2. Open Chrome at `http://localhost:3000/#queue`. Close other tabs, hide the bookmarks bar (`Ctrl+Shift+B`), turn on Windows Do Not Disturb.
3. Set browser zoom to **125%** (`Ctrl` + `+` until the zoom icon reads 125%).
4. Click **Baseline Reset** so every demo starts from the same queue: Rank #1 `DMA-MDP-007`, Rank #2 `DMA-GUL-014`, both on CREW-N1.
5. Do one warm-up pass of the script below, then click **Baseline Reset** again.

Shared backend: scenario buttons change the queue for everyone using `:3000` and `:5173`. Agree in the team chat before replaying anything, and finish every demo with **Baseline Reset**.

Useful direct links: `#queue`, `#map`, `#resilience`, `#observability`, `#whatif` after `http://localhost:3000/`.

Landing page: `http://localhost:3000/` (no `#`) opens the 3D landing page with the same river-blue masthead and tab strip as the workbench; its **Enter Live Command Platform** button (or any tab in the top strip) transitions smoothly into `/#queue`, `#map`, `#resilience`, `#observability`, or `#whatif` (and degrades cleanly offline with zero JS errors). Every `#queue`, `#map`, ... link above opens that workbench view directly.

3D view: **Open 3D Digital Twin** on the Dhaka DMA Map tab (or `http://localhost:3000/digital-twin.html#twin`) shows the same live queue as 3D beacons over Dhaka. Its scenario, fault, case and invalid-ingest controls act on the shared backend, exactly like the workbench buttons. The workbench header has a **3D Digital Twin** link back to it.

Look: the 3D page opens in Light. The **Light / Dark** switch (top right, and in the 3D page header) changes the page in place and remembers the choice in that browser. Pick one before recording the backup video and keep it for the stage. Opened as a plain file without the backend, it shows sample data and says so in its header.

## 2. 90-second backup recording (OBS)

**Setup (once):**
- OBS, Settings, Output: Recording Path `D:\NeuraHack_Backups`, Recording Format `Fragmented MP4` (survives a crash mid-recording).
- Settings, Video: Base and Output resolution `1920x1080`, 30 FPS.
- Sources: add **Window Capture** of the Chrome window (or Display Capture if the window option shows black).
- No OBS? `Win+Alt+R` starts and stops Xbox Game Bar recording; the file lands in `Videos\Captures`.

**Record:** run pre-flight, press **Start Recording**, follow the table, press **Stop Recording**, then rename the file to `DEMO_BACKUP.mp4` in `D:\NeuraHack_Backups\`. Play it once end to end to check it.

| Time | Click | What the viewer should see |
|---|---|---|
| 0:00 to 0:10 | Stay on **Priority Queue & Evidence** | Ranked queue: `DMA-MDP-007` #1 and `DMA-GUL-014` #2, both assigned CREW-N1 slots |
| 0:10 to 0:22 | Click `DMA-MDP-007`, scroll the Case Inspector to the four role panels | Page-Hinkley change onset, bootstrap 90% band, Huber pressure residual, Ridge attribution bar |
| 0:22 to 0:30 | Click **বাংলা অ্যালার্ট**, then **Copy brief** | The Bangla brief, then the "Copied" confirmation |
| 0:30 to 0:42 | Open the **Dhaka DMA Map** tab | Route from the CREW-N1 base to the dispatched DMAs with its km label, "Night crew plan" panel showing `OPTIMAL` |
| 0:42 to 0:58 | Click **B: Report Flood** | Change strip under the tabs names what moved; `DMA-DHN-003` shows `SIGNAL CONFLICT`, low confidence, crew held for verification |
| 0:58 to 1:12 | Click **B+C Combined** | Inspector opens `DMA-GUL-014` in degraded mode: stale feed, last reading kept with its timestamp, confidence capped, human review required |
| 1:12 to 1:24 | Open **Observability & Load Test** | Role-ablation bars (every role moves the scores), offline macro-F1 1.00, MILP `OPTIMAL` |
| 1:24 to 1:30 | Back to **Priority Queue & Evidence**, click **Audit JSON** | Toast confirms the audit file was saved |

After stopping: click **Baseline Reset**.

On stage, keep `DEMO_BACKUP.mp4` open and paused on its first frame behind the browser. If the live demo stalls for more than 5 seconds, `Alt+Tab` to it and press play; keep narrating the same script.

## 3. Three-minute walk-up demo (judges at the table)

Start from pre-flight state, but with the 3D landing page (`http://localhost:3000/`) on screen. One person drives (Abrar), one talks (Fatema or Salma); swap if a judge asks a technical question. Click **Enter Live Command Platform** as the hook line ends.

**0:00 to 0:20, hook (talker):**
"One night crew, eight Dhaka zones, and signals that disagree at 2 AM. NRW Command ranks the zones and plans the crew run, and a coordinator approves every dispatch. It runs on a plain CPU."

**0:20 to 1:20, the hero case (driver shows, talker explains):**
- Queue: "Rank #1 is Mirpur-10, a suspected physical loss. Night flow is +55.8% above its 28-day baseline."
- Inspector: point at the four role panels. "Each of four independent models reads one kind of evidence: night flow drift, pressure against a Huber model, citizen reports in Bangla and English, and impact on critical sites."
- Map tab: "An integer program assigns tonight's two crew slots and draws the route. It is a recommendation; the coordinator confirms it."

**1:20 to 2:10, the hard case:**
- Click **B+C Combined**. "Now a flood of duplicate citizen reports hits one zone while a pressure sensor goes stale in another."
- Change strip: "This strip shows exactly what changed and why."
- Inspector on `DMA-GUL-014`: "The stale zone keeps its last reading with the original timestamp, confidence is capped, and a human must review it. The report flood is collapsed into one cluster and held for verification, so the crew is not pulled away from a real leak."

**2:10 to 2:45, proof (talker, driver on Observability):**
"Remove any one model and the scores move, up to 33 points, so none is decorative. Offline macro-F1 is 1.00 on 19 labelled rows the models never see at inference. 19 of 19 automated tests pass, and the load test had zero errors in 900 requests."

**2:45 to 3:00, close:**
- Click **Baseline Reset**.
- "Want to try it? We can push your own invalid file through the ingest check, or take any zone offline in the Resilience Lab."

**If a judge asks, show:**

| Question | Show |
|---|---|
| "Is the AI real or decorative?" | Observability tab, ablation bars and **Re-Run Ablation Proof** |
| "What if a model crashes?" | **Resilience & Chaos Lab**: take one role down, then the whole model service, and watch the fallback ranker |
| "What about bad data?" | **Test Invalid Ingest (6 Bad Rows)**: all 6 rejected with reasons. With the judge's own file: **Resilience & Chaos Lab**, **Upload CSV**, then **Baseline Reset** (accepted rows go into the shared database) |
| "What if you weighted reports higher, or had another crew?" | **What-If Simulator** tab: move a role weight or pick +1 crew; the table shows every rank change and the new crew plan. It is read-only, so nothing needs resetting |
| "Can I audit a decision?" | Case Inspector, **Audit JSON** |
| "Can I see it on the city?" | **Open 3D Digital Twin** from the map tab: drag to orbit, click a beacon to open its evidence |
| "Did you train on the answers?" | `QA_CHEATSHEET.md` Q2: `ground_truth_tag` is read only by the offline evaluation |

## 4. Recovery

| Symptom | Fix |
|---|---|
| "Cannot reach the NRW Command backend" banner | `docker compose up -d` in `final/`, then click **Retry connection** |
| Queue looks wrong or mid-scenario | **Baseline Reset** |
| Venue Wi-Fi drops | Nothing in the demo needs internet; the Anek Bangla font ships with the app. Carry on. |
| Laptop or browser freezes | Switch to `DEMO_BACKUP.mp4` and narrate over it |
| Map animation distracts on the projector | **Pause motion** button at the right of the tab bar |

## 5. Pitch deck controls (`presentation.html`)

Open `final/docs/presentation.html` in Chrome and press `F11` for full screen.

- Next: `Right`, `Down`, `Space`, `Page Down` (presenter clickers send this).
- Previous: `Left`, `Up`, `Page Up`. First and last slide: `Home`, `End`.
- `N` shows or hides the speaker cue strip with the speaker and timing for that slide.
- `#3` at the end of the address opens slide 3 directly; a refresh stays on the current slide.
- PDF backup: `Ctrl+P`, destination "Save as PDF", margins "None", background graphics on. Each slide prints as one 16:9 page.
