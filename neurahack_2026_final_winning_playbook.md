# NSUCEC NeuraHack 2026 Final Round: Complete Winning Playbook

**Team:** The Absurdists (Abrar Mohammed Tanzim Alam, Fatema, Salma Hossain)  
**Event:** BYD Presents NSUCEC NeuraHack 2026, Final Round  
**Date & Venue:** Friday, 4 December 2026 | North South University Campus, Bashundhara R/A, Dhaka-1229  
**Prelim Standing:** Kaggle Private `#2 / 163` (`0.99532`) | Official Rank `#15 / 163` (`0.92532` after uniform `-0.07000` rule-first penalty)  
**Target Today:** Top 35 -> **Top 10 Finalists (5:00 PM)** -> **Top 5 Podium (8:00 PM)**

---

> [!CAUTION]
> **URGENT CHECKS BEFORE YOU LEAVE FOR NSU (BY 7:30 AM)**
> 1. **Puku Enrollment Form (All 3 Members Separately):** The official deadline was **3 December 2026, 10:00 PM** via [https://forms.gle/3fkpsyRT8PUgbHoQ7](https://forms.gle/3fkpsyRT8PUgbHoQ7). Confirm right now in your team group chat that **Abrar, Fatema, and Salma ALL submitted it individually**. If anyone missed it, submit the form immediately and alert the organizers at **8:00 AM check-in** so they can provision the seat before 9:00 AM.
> 2. **Valid University Student ID Card (MANDATORY):** Every team member must bring a physical valid student ID for gate verification and entry. No ID means entry trouble.
> 3. **At Least One Power Strip per Team (MANDATORY):** Bring a 4-to-6 socket extension/multi-plug strip so all 3 laptops and phones charge continuously for 12 hours.
> 4. **Install Puku CLI Before Leaving:** Abrar's laptop already has `Node v26.13.0` and `npm 11.6.2`, and `puku-cli` is **not installed yet**. Run `npm install -g @puku/puku-cli` before leaving so you do not fight campus Wi-Fi at 9:00 AM.
> 5. **Mobile Hotspot Backup:** Have at least two phones with 5+ GB mobile data charged up (with power bank) in case campus Wi-Fi saturates during API calls, cloud deployments, or the live stage demo.

---

## 1. Operational Guide to the Finalists' Email

### 1.1 Event Metadata & Sponsor Intelligence

From the official email (`NSU CEC NeuraHack 2026 Finalists' Guide and Essential Instructions.eml`) and attached official banner:

| Role | Organization | Strategic Signal for Today |
|---|---|---|
| **Organizer** | North South University Computer & Engineering Club (NSUCEC) | Strict on compliance, academic honesty, reproducibility, and genuine ML/AI execution (proven by Prelims verification). |
| **Title Sponsor** | **BYD** | Global EV, battery, smart mobility, and clean energy leader. Expect judging appreciation for practical real-world industrial, climate, mobility, or Bangladesh-scale impact. |
| **AI & Tech Partner** | **Poridhi.io** | Cloud-native hands-on lab, DevOps, system design, and AI engineering platform. Strong focus on real engineering architecture, clean cloud execution, and zero-fluff systems. |
| **AI Platform Partner** | **Puku** (`Puku CLI` & `Puku Editor`) | Poridhi's AI-native coding ecosystem. Finalists get direct access; expect either a Poridhi/Puku lab environment or strong appreciation for clean integration with Puku tooling. |
| **Cloud Infra Partner** | **Ashen Arc** | Cloud hosting/infrastructure partner. Clean deployment, containerization, latency metrics, and real hosted endpoints will impress technical judges. |
| **Media & Beverage** | Daily Ittefaq, Infogram, Jhalmuri | Stage pitches will be photographed/covered; visual clarity and punchy storytelling matter on stage. |

### 1.2 Official Schedule & What the Timings Reveal

| Time (BST) | Official Milestone | Team Action & Tactical Meaning |
|---|---|---|
| **8:00 AM - 8:30 AM** | Participant Entry & Check-in | Arrive by 8:05 AM with Student IDs + power strip. Confirm Puku access for all 3 members at the help desk if needed. |
| **9:00 AM** | Seated at Designated Arena | Plug in power strip, connect Wi-Fi + test mobile hotspot, open Puku Editor / `puku-cli` / Claude Code, test API keys and GitHub connectivity. |
| **9:30 AM** | **Competition Starts** | Problem statement drops. **Do NOT code for the first 20-25 minutes**; run `/hackathon-scope-and-rubric` to dissect the rubric and lock scope. |
| **4:30 PM** | **Competition Ends (Exact 7-Hour Window)** | Hard submission deadline. Target **submission locked by 4:15 PM** with backup demo video already recorded by 4:00 PM. |
| **5:00 PM** | **Top 10 Results Published** | **CRITICAL CLUE:** Only **30 minutes** separate `4:30 PM` end from `5:00 PM` Top 10! See forensic analysis below. |
| **5:30 PM - 7:30 PM** | **Finalist Presentations (Top 10 Teams)** | 120 minutes for 10 teams = **10-12 minutes total per team** (expect ~6-7 min pitch + live demo, 3-4 min Q&A, 1-2 min laptop switch). |
| **8:00 PM** | **Top 5 Teams Announcement** | Top 5 podium winners revealed. |
| **8:00 PM Onwards** | Prize Giving Ceremony | Celebrate! |

> [!IMPORTANT]
> **Decoding the 30-Minute Gap (`4:30 PM End -> 5:00 PM Top 10`):**  
> Judges cannot deeply read 35 messy codebases in 30 minutes. That 30-minute turnaround means Top 10 selection almost certainly uses one (or a combination) of three mechanisms:
> 1. **Automated Evaluation / Leaderboard Scoring** (an eval suite, benchmark metric, test cases, or automated grader executed on submissions before 4:30 PM).
> 2. **Rolling Mentor / Booth Checkpoints** during the afternoon (`2:00 PM - 4:30 PM`) where judges inspect teams live while you build.
> 3. **Fast-Pass Artifact Triage** (checking live deployed URL + crisp README + short architecture summary + working demo).
>
> **How to beat ALL THREE simultaneously:** Have a **working end-to-end prototype by 11:30 AM**, keep the demo runnable at all times from `1:30 PM` onward (for rolling judges), hit every automated/rubric metric cleanly without hacks, and submit a crystal-clear `README.md` + live endpoint by `4:15 PM`.

### 1.3 Complete Puku CLI & Puku Editor Setup and Usage Guide

The Finalists' Guide explicitly states that finalists receive access to **Puku CLI** and **Puku Editor** (built by **Poridhi.io**, AI & Tech Partner). Here is exactly what each tool is and how to set up and use both without wasting competition minutes.

#### A. Step 1: Verify Enrollment & Credentials (Do Before 9:00 AM)
1. Confirm each of Abrar, Fatema, and Salma submitted [https://forms.gle/3fkpsyRT8PUgbHoQ7](https://forms.gle/3fkpsyRT8PUgbHoQ7) with the exact email address used for NeuraHack registration.
2. Check your email inbox (and Spam/Promotions) for activation links, Poridhi.io lab invites, or Puku access tokens sent after enrollment.
3. Log in to [https://poridhi.io](https://poridhi.io) in Chrome before 9:00 AM so any provisioned competition lab or token appears immediately.

#### B. Step 2: Using Puku Editor (Browser / Cloud IDE inside Poridhi Labs)
* **What it is:** An AI-native code editor forked from VS Code and embedded directly inside **Poridhi Labs** (`poridhi.io`). It provides deep semantic codebase understanding and context-aware generation without needing a heavy local editor install (*"No setup. No installations. Just open your lab and start building faster"*).
* **How to use it today:**
  1. Sign in to your enrolled Poridhi.io account and open the assigned NeuraHack 2026 Final workspace/lab (if provided at the venue).
  2. Use Puku Editor directly in the browser when working inside Poridhi's cloud environment, inspecting lab-hosted datasets/services, or verifying that your submission runs cleanly in the sponsor's cloud sandbox.
  3. Treat it like VS Code: standard keyboard shortcuts, integrated terminal, semantic file search, and inline AI edits work out of the box.

#### C. Step 3: Installing & Using Puku CLI (`@puku/puku-cli`) Locally
* **What it is:** A terminal-based agentic coding and DevOps/SRE assistant (`@puku/puku-cli`) built around task-driven agent loops (**plan -> edit -> validate**), codebase analysis, debugging, Docker/container handling, log inspection, and cloud operations.
* **Install locally on Windows PowerShell (do this before heading to NSU):**
  ```powershell
  npm install -g @puku/puku-cli
  ```
* **Verify installation & launch:**
  ```powershell
  puku-cli --version
  puku-cli
  ```
  *(On first launch, follow the interactive login/token prompt using the Poridhi/Puku credentials from your enrollment email or venue briefing. If `puku-cli` expects Linux sandbox utilities like `bubblewrap` on a specific mode, fall back immediately to WSL2 or the browser-based Poridhi Lab terminal inside Puku Editor.)*
* **Best ways to use Puku CLI during the 7-hour sprint:**
  * **Infra, Docker & Deployment:** Ask `puku-cli` to scaffold `Dockerfile`, `docker-compose.yml`, healthcheck scripts, reverse proxy configs, or debug Ashen Arc / cloud deployment errors (its sweet spot as a Poridhi DevOps-native tool).
  * **Second-Opinion Debugging & Refactoring:** If Claude Code hits a rate limit or gets stuck on a bug, drop into `puku-cli` with the exact error trace for a fresh agent loop.
  * **Sponsor Alignment:** If the Final prompt requires or rewards building/running inside Puku CLI / Puku Editor, keep your main workspace synced via Git so all 3 teammates can switch effortlessly between local Claude Code, `puku-cli`, and Puku Editor without losing work.

### 1.4 Physical Packing Checklist (Pack Tonight!)

- [ ] **Valid NSU / University Student ID Cards** (Abrar, Fatema, Salma)
- [ ] **1 Power Strip / Multi-Plug Extension** (4-6 sockets, tested working!)
- [ ] **3 Laptops + 3 Chargers** (charged 100% overnight)
- [ ] **Mobile Hotspot Phones + Power Bank + USB Tethering Cable** (USB tether is faster and avoids 2.4 GHz arena Wi-Fi interference!)
- [ ] **HDMI Adapter / USB-C Hub** (critical for plugging smoothly into the auditorium projector at `5:30 PM`!)
- [ ] **Pre-installed Local Dev Tools:** `Node v26.13.0`, `npm 11.6.2`, `@puku/puku-cli`, Python + `uv`/`venv`, `git`, `claude` CLI, `ffmpeg` (for backup demo video), OBS or Windows Snipping Tool / Game Bar (`Win+Alt+R`) tested for screen recording.
- [ ] **Water bottle & light snacks** (Friday includes Jummah prayer break window around 1:00 PM - 2:00 PM; plan your team's rotation and food early so momentum never stalls!).

---

## 2. Groundbreaking Global AI Hackathon Winners (2025-2026)

A deep survey of recent flagship AI hackathons in the US and globally (Anthropic/Claude, Google DeepMind & Google Cloud Gemini, TreeHacks, HackMIT, Cal Hacks / UC Berkeley, OpenAI/ElevenLabs/Cursor/Vercel, Meta Llama, and Mistral/Lablab/Devpost) reveals a decisive generational shift.

**In 2023-2024, chatbot wrappers won. In 2025-2026, chatbot wrappers lose in the first 30 seconds.** Winners solve a **hyper-specific, painful real-world workflow** using **multimodal / non-chat UX, structured agent orchestration, local domain knowledge packs, deterministic verifiers, and physical or live-tool execution**.

### 2.1 Anthropic / Claude Hackathons (Opus 4.6, Opus 4.7, Claude Code, Cerebral Valley)

| Winner | Event & Creator | Core Problem Solved | Architecture & Technical Moat | Why Judges Picked It |
|---|---|---|---|---|
| **CrossBeam** (1st Place) | Anthropic Built with Opus 4.6 (Mike Brown, attorney with zero professional coding background) | Over 90% of California ADU building permits get rejected with costly correction letters, delaying builds by months. | Users upload 30+ page architectural PDF blueprints + city correction letters. Vision reads every page, cross-references **28 structured local files of CA Government Code** plus live web city ordinances, and generates ready-to-submit compliance response packets. | Hyper-specific, high-dollar real pain point; structured local domain library instead of generic LLM memory; outputs a verifiable legal artifact, not a chat reply. |
| **MedKit** (Gold / 1st Place) | Anthropic x Cerebral Valley Built with Opus 4.7 (Bedirhan Keskin, doctor-turned-engineer, Istanbul) | Medical students lack safe, realistic practice taking patient histories and ordering diagnostic labs before touching real patients. | Voice-based clinical simulator: students interview an AI patient, order labs, form differential diagnoses, and get an **automated clinical-reasoning score audited against peer-reviewed medical guidelines**. | Voice-first non-chat UX + deterministic rubric scoring against clinical standards + unmistakable domain credibility. |
| **Wrench Board** (Silver / 2nd Place) | Anthropic x Cerebral Valley Built with Opus 4.7 (Alexis Chapellier, ex-microsoldering technician, France) | Diagnosing faults on complex PCBs requires cross-referencing dense circuit schematics against physical board test points. | AI diagnostic workbench that ingests circuit schematics and interactively maps likely component failure points and probing steps for board-level electronics repair. | Deep vertical tool for a real craft; turns dense visual schematics into guided actionable diagnostics. |
| **Zenith Chat / PMF Probe** (Winner) | Anthropic x Forum Ventures (Affaan Mustafa, solo dev) | Rapid end-to-end startup product validation and build velocity. | Built a complete startup toolkit and multi-agent harness in **8 hours** via Claude Code with zero hand-typed lines, using modular `CLAUDE.md` rules, `/plan` + `/tdd` + `/security-scan` commands, and isolated sub-agents (spawning open-source *Everything Claude Code / ECC*). | Proved disciplined multi-agent orchestration + custom skills deliver production-grade velocity in a single day. |

### 2.2 Google DeepMind & Google Cloud Gemini Hackathons (2025-2026)

| Winner | Event & Creator | Core Problem Solved | Architecture & Technical Moat | Why Judges Picked It |
|---|---|---|---|---|
| **Prometheus** (1st Place) | Sketch & Search Hackathon (Google DeepMind x Qdrant x Freepik; Harry Kabodha) | Biologists struggle to communicate complex 3D protein mechanisms visually for papers and pitch decks. | Ingests raw **PDB molecular structure files** -> Gemini interprets protein domains, active sites, and flexible regions to script shot prompts -> **Qdrant vector memory** preserves visual consistency -> generative image/video stitching outputs a structure-faithful "mechanism trailer." | Raw scientific file in -> cinematic, scientifically faithful video out; chained multimodal + vector consistency pipeline. |
| **AuraRoom** (1st Place) | GLITCH @ UCLA x Google DeepMind (Sejal Daterao & Harsha Vardhan) | Adjusting room ambiance manually breaks social flow. | **Zero-input ambient atmosphere AI**: continuously streams room video + audio into Gemini, temporally smooths collective mood signals, dynamically composes matching music via **Lyria**, generates room visuals via **Imagen**, and uses sparse voice intervention only when atmosphere needs a shift. | Pure **Zero-UI / ambient computing** (no text box at all!); tight temporal signal smoothing + multi-model sensory fusion. |
| **drone-copilot** (Global Showcase) | Gemini Live Agent Challenge / Google Cloud Next (Bryen Param; alongside Jeremiah Somoine) | Text interfaces fail for real-time physical control tasks. | Built with **Gemini Live API + Agent Development Kit (ADK)**: streams live multimodal perception into an agent loop that translates intent directly into real-time physical drone flight commands. | Broke out of the browser entirely; live low-latency multimodal perception -> real-world actuation. |
| **CogniPath** (1st Place) | Google Cloud Gemini Hackathon (EMEA) | Neurodivergent children (including children with autism) need adaptive, sensory-friendly learning with parent visibility. | Gemini generates interactive adaptive stories with real-time emotional/comprehension feedback loops paired with a dedicated **parent analytics dashboard**. | Deep human empathy + dual-persona value (engaging child experience + measurable parent metrics). |
| **Gemini Radio** (2nd Place) | Google Cloud Gemini Hackathon (EMEA) | Rural/low-connectivity communities are locked out of digital news and weather alerts. | Converts **handwritten postal letters** into localized AI audio podcast episodes for low-connectivity communities. | Unforgettable offline-to-AI bridge; high social impact with immediate clarity in a 15-second pitch. |
| **Stanford x DeepMind** (Trend) | Stanford x DeepMind Hackathon (VC track up to \$5M seed checks) | Solo designers and non-engineers shipping complete mobile/web apps in hours. | Google AI Studio code-gen + Gemini multimodal pipelines focused obsessively on UX craft and tight vertical validation. | Proved polish, speed, and real user insight beat raw algorithmic complexity when VCs judge. |

### 2.3 Flagship US University Hackathons (TreeHacks, HackMIT, Cal Hacks, UC Berkeley)

| Winner | Event & Creator | Core Problem Solved | Architecture & Technical Moat | Why Judges Picked It |
|---|---|---|---|---|
| **Shepherd** (Grand Prize) | TreeHacks 2026, Stanford (Tony Wang, Arjun Oberoi, Shane Mion, Anthony Chukhlov) | Standard white canes only detect ground-level obstacles within arm's reach. | **Motorized smart cane** using real-time computer vision to detect hazards ahead and physically steer the visually impaired user around obstacles. | Tangible, visceral live demo (judges see physical steering happen in real time) + massive human impact. |
| **HiveMind** / **Hearti** / **OmNom** | TreeHacks 2025, Stanford (Samarth Shiramshetty et al.) | Distributed agent coordination (`HiveMind`), VLM congenital heart disease screening (`Hearti`), autonomous campus food delivery (`OmNom`). | Specialized domain VLMs (`Hearti`) and closed-loop robotics (`OmNom`) targeting verifiable high-stakes metrics. | Measurable domain performance instead of toy demos. |
| **Peel** (Grand Prize / 1st Overall) | HackMIT 2026 (Leo Pozhenko / RIT & team) | Counterfeit pharmaceuticals kill hundreds of thousands annually, especially where lab testing is unavailable. | Low-cost **phone-attached optical dissolution tester** + **AI evidence engine** that compares real-time dissolution curves to verify whether a pill is authentic or fake. | Clever hardware-software fusion solving a life-or-death global problem for pennies; instant scientific proof on stage. |
| **FaceTimeOS** (1st Place Grand Prize) | Cal Hacks 12.0 (Dylan Lu & team) | Operating your computer remotely without clunky remote-desktop apps. | Voice AI agent controlling macOS natively **through a live FaceTime call** (call your own Mac and tell it to run tasks). | Instant 10-second "Wait, it actually does THAT?!" jaw-drop factor using an interface everyone already owns. |
| **SiliconYOLO** (1st Place) | UC Berkeley AI Hackathon (June 2026) | Edge neural inference consumes too much power and silicon cost. | Baked a pre-trained neural network directly into silicon/hardware logic to slash power and processor cost. | Deep systems/hardware moat that 99% of teams cannot replicate with API calls alone. |
| **Disaster Rescue Comms** (Record 6-Award Sweep) | Cal Hacks 13.0, Oct 2026 (Boris Nezlobin, Brendan Giang, Jerry Yan, David Wu) | During disasters, emergency comms fragment and rescue teams lack coordinated routing. | Disaster emergency-response communication + rescue-route coordination platform combining multi-source scraping (Apify), agent reasoning (Anthropic), and cloud dispatch (Microsoft). | Swept **6 awards simultaneously** (Best Social Impact + Anthropic, Microsoft, Apify) by aligning one unified real-world crisis workflow cleanly with multiple sponsor tracks! |

### 2.4 OpenAI, ElevenLabs, Cursor & Vercel Ecosystems (2025-2026)

| Winner | Event / Ecosystem | Core Problem Solved | Architecture & Technical Moat | Why Judges Picked It |
|---|---|---|---|---|
| **Gibberlink** (Global Grand Prize, Viral) | ElevenLabs Global Hackathon | When two AI voice agents call each other (e.g., booking a hotel), speaking slow English wastes bandwidth, latency, and tokens. | Two ElevenLabs + LLM voice agents talk normally until they detect the other side is also an AI, then **autonomously switch to `ggwave` high-speed acoustic data tones** (sounding like a sci-fi dial-up handshake) to finish the booking in milliseconds! | **The ultimate 30-second viral demo**: audio-visual surprise, genuine engineering insight (80% latency/compute reduction), unforgettable story. |
| **Second Sight** (Top Winner) | OpenAI + ElevenLabs / AI Tinkerers | Visually impaired users need real-time eyes-free environmental awareness. | Real-time computer vision + OpenAI reasoning + spatial audio voice guidance for hands-free navigation. | Zero-screen accessibility + live low-latency multimodal execution. |
| **VoicePilot & Stateful Game Masters** | ElevenHacks (Cursor + OpenAI + ElevenLabs + Vercel/v0) | Stateless chat breaks complex browser tasks and interactive worlds. | Deterministic **JSON state machines** driven by LLM function calls + low-latency TTS + Vercel edge deployment + generative UI (`v0`). | Explicit state management + slick edge-deployed UI that never loses context. |

### 2.5 Meta Llama, Mistral AI, Lablab.ai & Devpost Winners (2025-2026)

| Winner | Event / Ecosystem | Core Problem Solved | Architecture & Technical Moat | Why Judges Picked It |
|---|---|---|---|---|
| **OrgLens** (Grand Prize) | Meta LlamaCon | Large orgs waste days trying to find "who knows why this service works this way." | React/Tailwind + Django + Llama: ingests **Jira, GitHub, Slack, internal docs** -> builds an **Organizational Knowledge Graph** -> creates contextual "digital twins" of engineers queryable via tool-calling. | Background ingestion -> structured Knowledge Graph -> function-calling agents (NOT a generic document chat). |
| **OpenGlass** | Meta Llama / Devpost | Always-on wearable AI kills battery and swamps cloud Vision APIs. | **Edge-to-cloud multimodal triage**: lightweight camera stream -> local frame deduplication/filtering & compression -> Vision-Language Model multimodal RAG triggers actions. | Solved the real engineering bottleneck (bandwidth + redundant frames) before calling the VLM. |
| **CurePharma AI** | Mistral / Llama / Lablab.ai | Low-bandwidth, multilingual healthcare regions struggle with messy handwritten prescriptions and hallucination risk. | **Localized Hybrid RAG**: WhatsApp/voice/handwritten OCR input -> sparse (BM25) + dense (FAISS/Chroma) retrieval over verified medical registries -> **JSON-constrained generation + secondary validator** before displaying clinical advice. | Directly relevant to Bangladesh! Handles noisy local inputs, privacy/low bandwidth, hybrid retrieval, and strict anti-hallucination guardrails. |

---

### 2.6 The Universal 2026 Winning Architecture Blueprint

Across every single hackathon above, winning software systems converge on one clean, defensible architecture:

```mermaid
flowchart TD
    IN["Messy Real-World Input (PDF, Audio, Image, Repo, Stream, Bangladesh Data)"] --> PRE["Deterministic Preprocessing & Triage (OCR, Chunking, Signal Smoothing)"]
    PRE --> COORD["Coordinator Agent (Plans, Routes, Maintains Explicit JSON State)"]
    COORD --> SUB1["Specialist Agent A (Extraction / Vision / Analysis)"]
    COORD --> SUB2["Specialist Agent B (Domain Retrieval / Graph / Tool Calls)"]
    SUB2 <--> KB["Structured Domain Knowledge Pack (Local Docs, Hybrid RAG, Knowledge Graph, Live APIs)"]
    SUB1 --> VER["Deterministic Verifier & Guardrail Layer (Schema Validation, Citations, Policy/Math Check, Confidence Score)"]
    SUB2 --> VER
    VER -->|"Fail / Low Confidence"| COORD
    VER -->|"Pass (Streaming SSE)"| UI["Actionable Non-Chat UI (Structured Artifact, Visual Diff, Citation Highlight, One-Click Action)"]
    VER --> MET["Live Observability Strip (Latency ms, Verifier Pass Rate, Hallucination Guard, Cost)"]
```

### 2.7 What Loses vs. What Wins in 2026

| Dimension | What Loses (Bottom 70%) | What Wins (Top 5 Podium) |
|---|---|---|
| **Problem Scope** | "An AI assistant for students / healthcare / productivity" | One painful, quantifiable workflow (e.g., ADU permit rejection letters, counterfeit pill dissolution curves, disaster rescue routing). |
| **Interface** | Empty chat box waiting for the judge to type a prompt | Drop in a messy real artifact (or stream live audio/data) -> structured dashboard, highlighted citations, action buttons, or physical/voice output. |
| **AI Depth** | Single API prompt call (`system + user -> markdown`) | Coordinator + Specialist agents, explicit JSON state machine, hybrid RAG or knowledge graph, **deterministic verifier/critic** catching errors before UI render. |
| **Evaluation / Proof** | "Look, the LLM gave a nice answer!" | **Live quantified proof**: benchmark table, verifier catch rate, latency (`ms`), held-out validation metric, or live side-by-side baseline comparison (Raw LLM vs. Our System). |
| **Reliability** | Live API stalls, crashes on campus Wi-Fi, shows blank screen | SSE streaming, loading skeletons, strict timeouts, pre-loaded realistic demo fixtures, and a silent fallback + 60-second backup video. |
| **Sponsor Fit** | Ignores sponsor tech or bolts on a fake logo | Cleanly runs/deploys on sponsor tools (**Puku CLI/Editor**, **Ashen Arc**, **Poridhi** stack) and ties impact naturally to **BYD** / real-world scale if relevant. |

---

## 3. Dual-Track NSUCEC Strategy (Zero-Penalty Execution)

Because NSUCEC has not revealed whether the 7-hour Final is **(Track A) an open/themed AI Product & Agent Hackathon** or **(Track B) a timed ML/AI Evaluation & Modeling Challenge** (or a **Hybrid** combining an eval suite + live demo pitch), use this exact decision tree at **9:30 AM**:

```mermaid
flowchart LR
    P["9:30 AM Problem Statement Drops"] --> Q{"Does it have a Hidden Test / Automated Metric?"}
    Q -->|"No: Open / Themed AI Product Build"| A["TRACK A: Agentic Product & System Build"]
    Q -->|"Yes: Dataset / Eval Benchmark Only"| B["TRACK B: Pure ML / LLM Benchmark Pipeline"]
    Q -->|"Both: Eval Suite + Demo App"| C["TRACK C: Hybrid (Track B Core Engine + Track A Thin Polish UI)"]
```

### 3.1 Track A: AI Product / Multi-Agent / Full-Stack Hackathon (Most Likely)

Given **Puku CLI / Editor**, **Ashen Arc** (Cloud Infra), **Poridhi.io** (DevOps/Systems), and **Top 10 Live Presentations**, Track A or Track C is highly likely.
1. **Pick a Razor-Sharp Vertical & Non-Chat UX:** Never submit a generic chat window. Make the main screen an operational workbench: left side = messy real input (Bangla/English document, live audio/image, sensor/route map, codebase, or enterprise data); middle = live agent reasoning pipeline showing Coordinator -> Specialists -> Verifier executing in real time; right side = structured, exportable, citation-backed output with a live action button.
2. **Build One Genuine Technical Moat (Pick 1-2, Not 5):**
   * **Deterministic Verifier + Self-Correction Loop:** Primary agent generates structured JSON -> programmatic validator (math, schema, citation grounding, policy rules) checks it -> if violated, routes exact error back to agent for auto-repair. Show a live counter: *"Verifier caught and fixed 2 hallucinations in 1.4s."*
   * **Hybrid Local Knowledge Graph / RAG:** Combine BM25/keyword + vector search (or lightweight SQLite FTS5 + embeddings / NetworkX graph) over a curated local domain rulebook (just like *CrossBeam*'s 28 law files or *OrgLens*'s knowledge graph).
   * **Multimodal / Zero-Input / Voice / Bangladesh-Native Edge:** Handle messy Banglish/Bangla text, voice notes, images/PDFs, or low-bandwidth workflows seamlessly (like *CurePharma AI* and *Gemini Radio*).
   * **Live Baseline Comparison Toggle:** Add a single switch or side-by-side tab comparing **Vanilla Prompt Baseline** (shows where raw LLM fails/hallucinates) vs. **Our Verified Multi-Agent System** (shows exact accuracy/latency win). Judges LOVE verifiable proof!
3. **Deploy Cleanly:** Deploy frontend + backend (or Docker container via Ashen Arc / Vercel / Render / cloud lab) so judges can click a live URL, while keeping a local full-stack mirror ready in case arena Wi-Fi hiccups.

### 3.2 Track B / Track C: Timed ML / NLP / Multimodal / Benchmark Challenge

> [!WARNING]
> **NEVER FORGET OUR PRELIMS FORENSIC LESSON (`-0.07000` Flat Penalty)**  
> In Prelims, The Absurdists finished **Kaggle Private `#2 / 163` (`0.99532`)**, yet took an exact **`-0.07000`** flat penalty (identical to 7 of 8 surviving teams in Kaggle Private Top 11), dropping to Official `#15 (0.92532)`, while pure ML/transformer/LLM teams maxed out around `0.97543`, took **`0.00000` penalty**, and swept Official `#1-#13`. Meanwhile Kaggle `#1`, `#8`, and `#9` were eliminated entirely during verification.

If today's Final includes an automated evaluation dataset or benchmark:
1. **Put Genuine End-to-End ML / Pretrained Transformers / Permitted LLMs in Charge:** NEVER let dataset-tuned regex rules or phrasing hacks act as the primary predictor. Even if regexes add `+0.02` raw score, a `-0.05` to `-0.07` organizer penalty wipes out the gain.
2. **Zero Test-Set-Mined Artifacts in Code:** Never embed test-derived gibberish wordlists, test-mined template regexes, or hardcoded test cases inside submitted code.
3. **Minimal, Universal Preprocessing Only:** Stick to domain-general normalization (Unicode NFKC, whitespace cleanup) and indisputable schema constraints (e.g., strict JSON/type validity).
4. **Group / Scenario-Held-Out Validation from Hour 1:** Validate on unseen scenarios/domains so your local CV measures true generalization, and log exact numbers in a clean ablation table for your `5:30 PM` presentation!
5. **Keep Our Winning Compliance Hygiene:** Clean reproducible pipeline, single official team account, zero AI traces or em dashes in deliverables, honest declarations matching exact executed models/flags, and a clean inference function for unseen test inputs.

---

## 4. The 7-Hour Sprint Battle Plan (`9:30 AM - 4:30 PM`)

Seven hours (`420 minutes`) vanishes instantly if you over-scope. Follow the **25% Rule**: a working end-to-end vertical slice MUST run on screen by **11:30 AM** (2 hours in).

```mermaid
flowchart LR
    P1["9:30 - 9:55 AM (25m) Scope, Rubric & Contract"] --> P2["9:55 - 11:30 AM (95m) E2E Vertical Slice (25% Rule)"]
    P2 --> P3["11:30 AM - 2:00 PM (150m) Core Technical Moat + Eval Metrics"]
    P3 --> P4["2:00 - 3:30 PM (90m) FEATURE FREEZE: UI Polish, Fallbacks & Deploy"]
    P4 --> P5["3:30 - 4:15 PM (45m) CODE FREEZE: Stress Test, 60s Video, Submit"]
    P5 --> P6["4:15 - 5:30 PM (75m) Slides, Pitch Script & Rehearsal"]
```

### 4.1 Minute-by-Minute Checkpoints

| Window | Phase | Mandatory Exit Gate (Do NOT Move On Without It) |
|---|---|---|
| **9:30 - 9:55 AM** | **Dissect & Lock Scope** | Read every line of the Final prompt & rubric. Run `/hackathon-scope-and-rubric`. Lock **1 target persona**, **1 Golden Path flow**, **1 core technical moat**, **exact API JSON contract**, and **Git branches**. |
| **9:55 - 11:30 AM** | **Vertical Slice (The 25% Rule)** | **HARD GATE:** Real messy input goes into UI -> hits live backend/agent -> returns real structured JSON -> renders on screen end-to-end. Ugly UI is totally fine at 11:30 AM; broken pipeline is NOT. |
| **11:30 AM - 1:00 PM** | **Build the Technical Moat** | Add the multi-agent specialist loop / hybrid RAG / knowledge graph / ML model / deterministic verifier. Run first quantitative benchmark (Baseline vs. Our System). |
| **1:00 - 2:00 PM** | **Jummah / Lunch Rotation + Hardening** | Stagger breaks so the build never pauses. Complete core moat, add streaming responses (SSE) + real-time step visualizer, lock quantitative metrics table. |
| **2:00 PM SHARP** | **FEATURE FREEZE** | **ZERO new features after 2:00 PM.** Everything after 2:00 PM makes the Golden Path look extraordinary and unbreakable. |
| **2:00 - 3:30 PM** | **Polish, Defensive AI & Deploy** | Invoke `/hackathon-unbreakable-demo` + `improve-ui` / `emil-design-eng`. Pre-load 3 realistic one-click demo scenarios (zero empty states!). Add timeout/retry fallbacks + silent cached demo fallback mode. Deploy live URL & verify in Puku/cloud environment. |
| **3:30 PM SHARP** | **CODE FREEZE** | Tag `git tag v1-final-freeze`. Only critical bug fixes allowed after 3:30 PM. Run `break-ui` / end-to-end smoke test on both Wi-Fi and hotspot. |
| **3:30 - 4:00 PM** | **Submission Docs & 60s Backup Video** | Write crisp zero-slop `README.md` (problem, architecture diagram, metrics table, setup/live URL). Record a clean **60-second screen capture** of the full Golden Path working (`Win+Alt+R` or OBS -> compress with `ffmpeg-skill` if needed). |
| **4:00 - 4:15 PM** | **Submit Early & Verify** | Submit all required links/repos/ZIPs **15 minutes early** (never gamble on a 4:29 PM upload crash!). Verify submitted repo/URL opens cleanly in an Incognito browser window. |
| **4:15 - 5:30 PM** | **Stage Deck & Rehearsal** | Run `/hackathon-pitch-and-qa` (paired with `stageshow` / `mck-ppt-design`). Build crisp 5-slide deck (`presentation.html` or PowerPoint/PDF backup), time **3 full dry runs** with a stopwatch, prepare Q&A answers. |

### 4.2 Parallel 3-Person Role Split (Zero Merge Conflicts)

| Team Member | Primary Ownership | Dedicated Directory / Boundary | Pitch Stage Role (5:30 PM) |
|---|---|---|---|
| **Abrar** | **System Architect, AI/Agent/ML Core & Integration Lead** | `backend/` (`agents/`, `verifier/`, `eval/`, API endpoints) + Git merge coordination + Puku/cloud deployment | **Live Demo Driver + Technical Moat & Deep Q&A** (drives the screen smoothly while explaining architecture, verifier, and benchmark numbers) |
| **Fatema** | **Frontend Workbench, UX Craft & Visual Storytelling** | `frontend/` (React/Next.js/Vite UI, streaming pipeline visualizer, one-click demo presets, comparison view, `presentation.html` / deck polish) | **The Hook, User Story & Live Walkthrough Narrator** (opens with visceral problem + walks judges through the 30-second "Aha!" moment) |
| **Salma** | **Domain Data, Grounding Pack, Evaluation & QA/Pitch Ops** | `data/` (curated domain knowledge pack, realistic Bangladesh/domain test fixtures, evaluation script comparing Baseline vs. System, `README.md`, 60s backup video, judge Q&A sheet) | **Impact, Validation Metrics & Roadmap / Q&A** (presents real numbers, business/social impact, and closes strong) |

> [!TIP]
> **Contract-First Rule (10:15 AM):** Before Fatema builds UI components and Abrar wires agents, write ONE shared `schema/contract.json` (exact request & response payloads + SSE event types). Fatema builds immediately against a mock JSON matching `contract.json` while Abrar builds the real engine, so integration at `11:15 AM` takes 5 minutes instead of 2 hours!

---

## 5. Engineering the Unbreakable Live Demo

Judges in a 35-team arena are exhausted by `5:30 PM`. A simpler product that works effortlessly on stage beats a complex masterpiece that hangs on a spinner every single time.

### 5.1 The 30-Second "Aha!" Rule
Never spend the first 60 seconds showing a signup form, a login screen, an empty dashboard, or a settings page.
* **Boot straight into the live workspace** with zero auth gate.
* Provide **3 one-click realistic sample buttons** at the top (e.g., *"Case 1: High-Stakes Edge Case"*, *"Case 2: Noisy Real-World Input"*, *"Case 3: Adversarial Trap that Breaks Raw LLMs"*), PLUS allow judges to type/upload their own input live if they ask!
* Within **30 seconds** of switching from slides to the app, judges must see:
  1. Messy input enters ->
  2. Live agent stages light up cleanly (`Ingesting -> Retrieving Domain Rules -> Verifier Checking -> Complete`) ->
  3. Rich structured output + inline citations + verifier badge + measurable delta appear on screen.

### 5.2 Defensive AI Engineering (Campus Wi-Fi Proofing)
1. **Stream Everything:** Use Server-Sent Events (SSE) or progressive status steps so the screen moves within `300 ms` of clicking Run. Dead static screens feel broken after 2 seconds.
2. **Strict Timeouts + Fast Fallback Model:** Cap every LLM call at `12-15s` with automatic retry/fallback to a faster model so one slow upstream call never stalls the stage demo.
3. **Structured Output Enforced:** Always request strict JSON schema / Pydantic validation, with deterministic JSON repair on parse failure so the UI NEVER renders raw markdown errors or `undefined`.
4. **Silent Cache / Demo-Resilience Switch:** If the live API returns 429/503 or campus Wi-Fi dies during your 6-minute slot, gracefully replay a verified cached response from your own real run (labeled transparently if asked: *"We cached a fallback from our live run in case auditorium Wi-Fi drops"*).
5. **Pre-Recorded 60-Second Backup Video:** Saved locally on the desktop (`DEMO_BACKUP.mp4`) and opened in a paused media player tab before walking on stage. Zero panic if the network goes down.

---

## 6. Winning the Top 10 -> Top 5 Stage Pitch (`5:30 PM - 7:30 PM`)

Ten finalist teams present in 120 minutes (`5:30 PM - 7:30 PM`), meaning roughly **10-12 minutes total per team** (check the exact timer organizers announce at `5:00 PM` and scale proportionally!). Target **6 minutes of razor-sharp presentation + live demo** so you NEVER get cut off by the buzzer and leave generous room for confident Q&A.

### 6.1 The 5-Slide + Live Demo Script (6 Minutes Total)

| Segment | Duration | Speaker | Exact Content & Goal |
|---|---|---|---|
| **Slide 1: The Visceral Hook** | `0:00 - 0:45` (45s) | **Fatema** | Do NOT open with *"Hello, we are Team The Absurdists, our tech stack is..."* Start immediately with a concrete human pain point + 1 bold statistic that makes every judge nod. Introduce the product name in one crisp sentence. |
| **Slide 2: Why Existing AI Fails Here** | `0:45 - 1:20` (35s) | **Fatema** | Show 1 concrete example of a vanilla LLM / status quo failing catastrophically on this problem (hallucination, missing local rules, manual bottleneck). State the core insight behind your approach. |
| **LIVE DEMO (Golden Path)** | `1:20 - 3:40` (140s) | **Abrar drives, Fatema narrates** | Switch cleanly to the live app (already loaded in fullscreen, zoomed `125%` for back-row judges!). Run **Case 1 (Core Workflow)** + **Case 2 (Adversarial/Baseline Comparison)** showing the Verifier catching and fixing a real mistake live. |
| **Slide 3: Architecture & Technical Moat** | `3:40 - 4:35` (55s) | **Abrar** | Show ONE clean architecture diagram (max 6 boxes). Highlight why this is NOT a wrapper: Coordinator + Specialist agents, structured domain knowledge, deterministic verifier, clean Puku/cloud deployment. |
| **Slide 4: Quantified Proof & Evaluation** | `4:35 - 5:20` (45s) | **Salma** | Show real numbers from your test suite: **Baseline vs. Our System** (accuracy / verifier pass rate / latency / cost per run). Judges remember hard numbers more than adjectives. |
| **Slide 5: Real-World Impact & Close** | `5:20 - 6:00` (40s) | **Salma** | Who adopts this tomorrow, measurable ROI (time/money/lives saved), immediate next milestone. End cleanly with *"Thank you, we are ready for your questions"* (leave Slide 3 Architecture or Live App up during Q&A). |

### 6.2 Judge Q&A Power Answers

| Likely Judge Question | Winning Answer Pattern |
|---|---|
| *"Why can't someone just paste this into ChatGPT / Claude?"* | *"We actually benchmarked raw GPT/Claude on our test set (show Slide 4): it failed X% of cases due to [missing local policy / hallucinated numbers / unstructured output]. Our [Verifier + Domain Knowledge Pack + Tool Loop] drops that failure rate from X% to Y% deterministically."* |
| *"How do you prevent hallucinations?"* | *"Three layers: grounded retrieval with inline source citations, strict JSON schema enforcement, and a deterministic verifier pass that checks [math/rules/citations] and auto-corrects before anything renders to the user."* |
| *"Did you build all of this in 7 hours? What is live vs. mocked?"* | Be 100% honest and crisp: *"The entire [ingestion, agent loop, verifier, and UI] is 100% live right now. To fit the 7-hour window safely, we scoped external integration X to a realistic fixture dataset while keeping the adapter interface production-ready."* |
| *"Why didn't you include feature Z?"* | NEVER say *"We didn't have time."* Say: *"That is our exact next milestone. For this 7-hour sprint we focused on solving the primary bottleneck [X] end-to-end; architecturally, feature Z plugs directly into our [Y] interface without changing the core loop."* |
| *"What about latency, API cost, and scaling in Bangladesh?"* | Give exact measured latency (`ms`) and token cost per transaction from your telemetry strip, plus how your tiered routing (fast small model for extraction/triage, frontier model only for hard reasoning + caching) keeps per-request cost minimal. |

---

## 7. Your 5 Custom Claude Code Skills (Installed Locally for Today)

Five project-local skills are pre-installed in `c:\Users\abrar\Downloads\The Absurdists\.claude\skills\` (excluded locally via `.git/info/exclude` so they stay available to Claude Code today without ever leaking AI traces into your GitHub repo or final ZIP!):

| Sprint Window | Skill Name | Trigger / Purpose | Pairs Well With (Your Global Skills) |
|---|---|---|---|
| **9:30 - 9:55 AM** | `hackathon-scope-and-rubric` | Dissects the Final prompt & rubric, rejects chatbot-wrapper traps, locks a winning vertical + technical moat + `contract.json` + 3-person split, enforces NSUCEC zero-penalty rules. | `graphify` (if given a starter repo) |
| **9:55 AM - 3:30 PM** | `hackathon-7hr-sprint-architect` | Drives the 7-hour build with Coordinator+Specialist+Verifier blueprints, defensive AI engineering (SSE streaming, strict JSON, timeouts, fallback cache), and strict `11:30 AM` / `2:00 PM` / `3:30 PM` gates. | `modern-web-guidance`, `vercel-react-best-practices` |
| **All Day (Setup & Submit)** | `puku-and-final-ops` | Exact Puku CLI (`@puku/puku-cli`) & Puku Editor (Poridhi) commands, Ashen Arc / cloud hygiene, zero-AI-trace pre-submission audit, single-account verification, and clean packaging. | `antislop` rules |
| **2:00 - 4:15 PM** | `hackathon-unbreakable-demo` | Builds the 30-second "Aha!" Golden Path UI, pre-loaded realistic demo cases, Baseline-vs-System comparison view, campus-Wi-Fi resilience, and 60-second backup video protocol. | `improve-ui`, `emil-design-eng`, `break-ui`, `ffmpeg-skill` |
| **4:15 - 5:30 PM** | `hackathon-pitch-and-qa` | Generates the 5-slide stage deck (`presentation.html` or slides), 6-minute Abrar/Fatema/Salma script, architecture diagram, and tough technical Judge Q&A prep. | `stageshow`, `mck-ppt-design`, `power-design` |

---

## 8. Verified Postmortem Mechanics & 7-Hour Calibration (Cross-Checked From `Hackathon_Winners_Context.md`)

Independent cross-checks of recent verified winning repos and author postmortems highlight 6 domain-agnostic engineering levers worth stealing today (regardless of whether the Final is software/systems, mobility/optimization, CV/ML, or AI/agentic):

| Verified Winner | Key Engineering Trick (Verified Source) | How to Apply in a 7-Hour Sprint |
|---|---|---|
| **Conductr** (Anthropic Opus 4.6 Special Prize, ~4,800 LOC) | **Timescale Decoupling** (*"The engine never waits for the AI"*): Micro (~15 ms deterministic C/WASM loop) -> Meso (~4 s analyzer) -> Macro (~8 s async cloud steering). | Never block fast UI/streaming/control loops on slow API or compute calls; keep local state smooth while slow work streams asynchronously. |
| **bedroom-agent** (Mistral NYC 2026 #1 + NVIDIA On-Device) | **"Propose, Policy Gate, Then Read-Back Verify"**: deterministic gates (cooldowns, circuit breakers, budgets) + post-action verification reads caught **23% silent failures across 718 real plans** even when target APIs returned `200 OK`. | Add programmatic post-action checks or output verification and log exact silent failures caught for your evaluation slide. |
| **Elisa** (Anthropic #2) & **UnityQuest** (Mistral #1) & **LACUNA** (Mistral NYC #3) | **Clean Intermediate Representation**: visual blocks -> typed `NuggetSpec` JSON DAG (`Elisa`); raw game memory -> `32x64` ASCII grid (`UnityQuest`); 10-language embeddings -> Procrustes-aligned 3D terrain (`LACUNA`). | Convert messy inputs into one clean, inspectable intermediate schema or visual map so both implementation and demo stay crystal clear. |
| **CrossBeam** (Anthropic #1) & **SalesShortcut** (Google ADK Grand Prize) | **Decouple Heavy Jobs From HTTP Timeouts**: thin frontend separated from persistent worker/orchestrator + live Realtime/WebSocket state sync. | Push slow multi-step jobs off blocking request handlers into a persistent worker streaming live status over SSE/WebSockets. |
| **bedroom-agent**, **LACUNA**, **L'invite parfaite** | **Reproducible Eval Harness**: 15 scenario evals + 114 unit tests (`bedroom-agent`); 3-model side-by-side embedding benchmark (`LACUNA`); automated test-suite scoring (`L'invite parfaite`). | Ship a compact 10-case `eval/` script outputting real measured metrics (pass rate, latency `ms`, baseline delta). |
| **ControlAnything** (Meta Global AI 2026 #1 Indie, 5,367 entries) | **Live Hardware/Real-World Dogfooding**: SAM 3.1 + live generated Node.js device connectors verified across real MIDI/BLE devices (881 acknowledged moves). | Test against messy real-world fixtures rather than sanitized toy inputs. |

> [!WARNING]
> **7-Hour Calibration Rule:** `CrossBeam` and `Elisa` had **6 days**, `ControlAnything` had **9 days**, `SalesShortcut` had **6 weeks**, and `bedroom-agent` / `LACUNA` had **24-48 hours**. Today is **7 hours (`9:30 AM - 4:30 PM`)**. Steal **1-2 mechanisms** above; NEVER copy multi-service / 34-agent / 39,000-LOC scale. Follow `Conductr`'s lean discipline: one razor-sharp working engine plus one unmistakable technical trick.
