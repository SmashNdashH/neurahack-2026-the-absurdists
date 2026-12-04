# Prestigious US AI & FAANG Hackathon Winners — Architecture & Stack Reference (2023–2026)

> **Context for Antigravity Agent:** This reference synthesizes 19 verified winning and Top-5 submissions across flagship US Anthropic, Mistral, Meta, and Google hackathons. Use these verified stacks, architectural mechanisms, and judging levers when designing, scoping, or implementing hackathon projects.

## Core Architectural Rules (What Consistently Wins Top 5)

1. **Decouple LLM Latency from Real-Time Loops:** Never block audio, UI, or hardware control on a cloud LLM call. Run a deterministic local loop (C/WASM, local small model, or phrase fast-path) while cloud models steer asynchronously.
2. **Enforce Deterministic Verification Gates:** Never trust a raw LLM output or API `200 OK`. Add post-action sensor/state reads, adversarial critic/contradiction agents, or human-in-the-loop conflict flags.
3. **Dogfood on Real, Messy Inputs:** Validate against real public documents, live physical hardware (MIDI, BLE, ESP32, Quest 3), or co-design with real end users rather than toy prompts.
4. **Translate Around Modality Limits:** When a model lacks native vision or OS control, map the environment into a format the model handles reliably (ASCII spatial grids, Blockly-to-JSON DAG specs, XML tool wrappers).
5. **Showcase the Host Platform's Native Primitives:** Align the core architecture with the sponsor's flagship SDKs—Claude Agent SDK (Anthropic), quantized edge/fine-tunes (Mistral), Quest WebXR/SAM/Llama (Meta), and ADK/A2A/Cloud Run/Workspace (Google).

## Summary Matrix of #1 & Grand Prize Winners

| Project | Hackathon & Placement | Core Stack | Key Engineering Trick |
| :--- | :--- | :--- | :--- |
| **CrossBeam** | Anthropic Built with Opus 4.6 (2026) — 1st ($50k credits) | Claude Opus 4.6, Claude Agents SDK, Next.js, Cloud Run, Vercel Sandbox, Supabase | Persistent Cloud Run orchestrator + ephemeral Vercel Sandboxes running 5 parallel compliance sub-agents for 10–30 min runs. |
| **bedroom-agent** | Mistral Worldwide NYC (2026) — 1st & NVIDIA On-Device | Ministral 3B (4-bit GGUF), llama.cpp, Jetson Orin Nano 8GB, FastAPI, Home Assistant, MQTT | Deterministic policy gate + post-action verification reads that caught silent failures in 23% of 718 plans despite `OK` responses. |
| **UnityQuest / DOOM** | Mistral AI SF (2024) — 1st Fine-Tune Track | Fine-tuned Mistral-7B, Fireworks AI, ViZDoom, C++, Python, Hugging Face | Converted ViZDoom internal object/wall buffers into `32x64` ASCII grids so a text-only LLM played Doom in real time. |
| **L'invite parfaite** | Mistral AI SF (2024) — 1st API Track | mistral-large, Next.js, Python, Flask, semantic similarity scoring | Test-driven prompt optimizer that scores outputs against expected suites and feeds failures back to rewrite system prompts. |
| **OpenGlass** | Meta Llama 3 SF (2024) — 1st ($3k + AWS + Ray-Bans) | Llama 3 (Groq), Moondream 1.8B (Ollama), ESP32-S3 Sense, Expo React Native | Sub-$25 clip-on glasses camera streams to local Moondream for continuous text memory, queried via Llama 3 on Groq + TTS. |
| **ControlAnything** | Meta Global AI (2026) — 1st Indie (5,367 entries) | SAM 3.1, Muse Spark 1.3, Muse Voice, Quest 3 WebXR, Three.js, Node.js, MIDI/BLE | Muse Spark coding agent writes, deploys, and hardware-tests a Node.js connector, returning a 3D AR control surface in Quest 3. |
| **SalesShortcut** | Google Cloud ADK (2025) — Grand Prize ($50k pool) | Google ADK, A2A SDK, Vertex AI, 5 Cloud Run microservices, Pub/Sub, ElevenLabs, Twilio | Orchestrated 34 agents across 5 microservices over A2A with ADK lifecycle hooks and Gmail/Pub/Sub event-driven outreach. |
| **Nested** | Google AI Hackathon (2024) — 1st Overall ($10k) | Gemini API, React, TypeScript, Material UI, Flask, Firebase, Google Maps/Takeout | Ingests Google Takeout & Maps history into an editable relocation profile with intelligent backoff retries for concurrent calls. |
| **Jayu** | Gemini API Dev Competition (2024) — Best Overall | Gemini 1.5 Flash & 1.5 Pro, Python, local gesture & audio libs, ElevenLabs | OS-level desktop assistant isolating local webcam gesture tracking from cloud inference; sends screen grabs only on command. |

## 1. Anthropic Hackathons (5 Winners)

### CrossBeam (Mike Brown)
- **Award & Event:** 1st Place ($50,000 Claude API credits) — [Built with Opus 4.6: a Claude Code hackathon](https://www.google.com/search?q=https%3A%2F%2Fclaude.com%2Fresources%2Farticles%2Fmeet-the-winners-of-our-built-with-opus-4-6-claude-code-hackathon) (Anthropic x Cerebral Valley, Feb 10–16, 2026; 500 selected from ~13,000 applicants).
- **Links:** [GitHub](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FmikeOnBreeze%2Fcc-crossbeam) | [Cerebral Valley Gallery](https://www.google.com/search?q=https%3A%2F%2Fcerebralvalley.ai%2Fe%2Fclaude-code-hackathon%2Fhackathon%2Fgallery%2F54)
- **Stack:** Claude Opus 4.6 (vision + reasoning), Claude Agents SDK (`claude_code` preset), Next.js (Vercel), Express orchestrator (Google Cloud Run), Vercel Sandbox, Supabase (Postgres, Realtime, Storage), Python (61.2%), TypeScript (29.8%), JavaScript (6.5%).
- **Architecture:** Persistent Express orchestrator on Cloud Run avoids Vercel serverless timeouts on 10–30 minute runs and spawns ephemeral Vercel Sandboxes with filesystem access. Vision agents parse city correction letters and spatially index architectural blueprints; 5 parallel domain sub-agents (building, structural, site, energy, MEP) check California Government Code §§66310–66342 and flag conflicting outputs for human review.
- **Why It Won:** Built by a personal injury lawyer who wrote zero lines of code himself (using Claude Code against real permit binders from Placentia and Long Beach), cutting California ADU permit rework from weeks to ~20 minutes and earning real adoption in Laguna Beach and Buena Park.

### Elisa (Jon McBee)
- **Award & Event:** 2nd Place ($30,000 Claude API credits) — [Built with Opus 4.6](https://www.google.com/search?q=https%3A%2F%2Fclaude.com%2Fresources%2Farticles%2Fmeet-the-winners-of-our-built-with-opus-4-6-claude-code-hackathon) (Feb 10–16, 2026).
- **Links:** [GitHub](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2Fzoidbergclawd%2Felisa) | [Cerebral Valley Gallery](https://www.google.com/search?q=https%3A%2F%2Fcerebralvalley.ai%2Fe%2Fclaude-code-hackathon%2Fhackathon%2Fgallery%2F29) | [Getting Started Docs](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2Fzoidbergclawd%2Felisa%2Fblob%2Fmain%2Fdocs%2Fgetting-started.md)
- **Stack:** Claude Opus 4.6 via Claude Agent SDK, Electron desktop shell (IPC bridge), React SPA + Blockly visual editor (port 5173), Express (port 8000, REST + WebSockets), TypeScript, Python (`pytest`), Node.js 20+, `mpremote` for ESP32 hardware deployment.
- **Architecture:** Serializes 7 visual Blockly primitives (Goals, Requirements, Minions, Skills, Rules, Portals, Deployments) into a `NuggetSpec` JSON. A meta-planner decomposes it into a task DAG run across `PlanPhase -> ExecutePhase -> TestPhase -> DeployPhase` by Builder, Tester, and Reviewer agents, with a `TeachingEngine` and `NarratorService` streaming explanations and approval modals.
- **Why It Won:** Built solo in 30 hours (76 commits, 39,000+ LOC, 1,500+ tests) so the author's 12-year-old daughter could flash an ESP32 microcontroller for her science fair without touching a terminal.

### Conductr (Asep Bagja Priandana / Nanas Sound)
- **Award & Event:** Special Prize: Creative Exploration ($5,000 credits, Top 5) — [Built with Opus 4.6](https://www.google.com/search?q=https%3A%2F%2Fclaude.com%2Fresources%2Farticles%2Fmeet-the-winners-of-our-built-with-opus-4-6-claude-code-hackathon) (Feb 10–16, 2026).
- **Links:** [GitHub](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2Fnanassound%2Fconductr) | [Author Postmortem](https://www.google.com/search?q=https%3A%2F%2Fasepbagja.substack.com%2Fp%2Fi-won-anthropics-hackathon-by-building)
- **Stack:** Claude Opus 4.6 API (with local rule-based fallback), 1,134-line pure C sequencer (`libgenseq`) compiled to WebAssembly via Emscripten (`emcc`), 3,656-line vanilla JS + Vite frontend, Web MIDI API, Web Speech API, Three.js (`UnrealBloomPass`).
- **Architecture:** Decouples timing across 3 loops: (1) C/WASM generates deterministic notes every ~15 ms in ~3.6 KB static memory with zero heap allocation; (2) Performance Analyzer extracts density, velocity, pitch range, and silence ratio every ~4 s; (3) Opus 4.6 steers arrangement parameters for the *next* phrase every ~8 s without blocking audio.
- **Why It Won:** Made LLM latency musically invisible, delivering a playable zero-stutter MIDI/voice instrument with a reactive 3D cityscape in ~4,800 total LOC.

### ClaudeScholar
- **Award & Event:** Grand Prize Winner — [Anthropic Claude 2 Hackathon](https://www.google.com/search?q=https%3A%2F%2Fclaude2hackathon.devpost.com%2F) (SHACK15 SF / Cerebral Valley, Jul 29–30, 2023; 130 participants).
- **Links:** [Devpost](https://www.google.com/search?q=https%3A%2F%2Fdevpost.com%2Fsoftware%2Fclaudescholar) | [GitHub](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2Fsauhaardac%2Fbioclaude)
- **Stack:** Claude 2 API (XML tool definitions), Oloren Orchestrator, Next.js (Vercel), Python (Railway), PostgreSQL, AWS, RFDiffusion, DiffDock, PubMed search, CrEM, Mol* protein visualizer, EPAM Ketcher.
- **Architecture:** Wrapped complex computational biology pipelines inside Oloren Orchestrator and exposed them to Claude 2 via structured XML tool prompts so researchers upload PDB files and trigger protein design and docking via chat.
- **Why It Won:** Turned state-of-the-art structural biology models into a low-hallucination conversational workflow aligned with Claude 2's long-context strengths.

### Claude Cortex
- **Award & Event:** Winner — [Anthropic x USC Claude Hackathon](https://www.google.com/search?q=https%3A%2F%2Fanthropic-usc-hackathon.devpost.com%2Fproject-gallery) (May 3–5, 2025; 68 participants).
- **Links:** [Devpost](https://www.google.com/search?q=https%3A%2F%2Fdevpost.com%2Fsoftware%2Fclaude-cortex)
- **Stack:** Anthropic API + AWS Bedrock (Secure Mode), LangGraph, `browser-use`, FastAPI (Railway), Next.js + TailwindCSS (Vercel).
- **Architecture:** Master planning agent dynamically spawns specialist agents (Spend Analysis, Optimization, Forecasting, Workforce Impact) as LangGraph nodes; FastAPI executes them concurrently with `browser-use` live web validation before a Claude moderator synthesizes tradeoffs.
- **Why It Won:** Production-minded parallel orchestration, live web grounding, and an enterprise AWS Bedrock compliance toggle.

## 2. Mistral AI Hackathons (4 Winners)

### bedroom-agent
- **Award & Event:** 1st Prize (NYC) & NVIDIA On-Device Track Winner — [Mistral AI Worldwide Hackathon 2026 NYC](https://www.google.com/search?q=https%3A%2F%2Ftwyoon.com%2Fwritings%2Fmistral-worldwide-hackathon-2026-recap%2F) (Feb 28 – Mar 1, 2026).
- **Links:** [GitHub](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FRohithSurya) | [Hackathon Portal](https://www.google.com/search?q=https%3A%2F%2Fworldwide-hackathon.mistral.ai%2F)
- **Stack:** `Ministral 3B` (4-bit GGUF) via `llama.cpp` + CUDA, NVIDIA Jetson Orin Nano (8 GB), Docker Compose, GitHub Actions, Python, FastAPI, SQLite, Home Assistant, MQTT (`Zigbee2MQTT`), Zigbee mmWave/door sensors, `faster-whisper` + `Piper` via Wyoming/HomeKit.
- **Architecture:** 100% offline edge agent following "the LLM proposes, deterministic code decides": phrase fast-path -> constrained intent classifier -> policy-gated orchestrator with guest-mode gates, cooldowns, circuit breakers, and post-action verification reads (catching failures in 23% of 718 real plans even when Home Assistant returned `OK`), backed by 15 CI scenario evals and 114 unit tests.
- **Why It Won:** Proved measurable reliability and explicit safety guarantees on constrained physical hardware rather than a fragile cloud demo.

### LACUNA (Cross-Lingual Divergence Explorer)
- **Award & Event:** 3rd Place (NYC) — [Mistral AI Worldwide Hackathon 2026 NYC](https://www.google.com/search?q=https%3A%2F%2Ftwyoon.com%2Fwritings%2Fmistral-worldwide-hackathon-2026-recap%2F) (Feb 28 – Mar 1, 2026).
- **Links:** [GitHub](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FTheApexWu%2Flacuna) | [Team Portfolio](https://www.google.com/search?q=https%3A%2F%2Fsunnyson.dev%2F)
- **Stack:** `mistral-embed` (1024-dim), `mistral-large`, Next.js 16, React 19, TypeScript, Three.js + React Three Fiber + Drei, Tailwind CSS, Leva, Python (`numpy`, `scipy`, `scikit-learn`, `umap-learn`, `hdbscan`), Procrustes alignment, BGE-M3 & Cohere embed-v3 comparisons.
- **Architecture:** Embedded 43 Treaty of Versailles concepts across 10 languages, projected into 2D via UMAP (Procrustes-aligned to English), and applied HDBSCAN + k-NN density ratios to expose concepts that structurally disappear across languages, with live `/api/query` probes and `/api/interpret` explanations.
- **Why It Won:** Turned abstract multilingual AI bias into an interactive 3D auditing instrument with live probing and automated interpretation.

### UnityQuest / Mistral DOOM
- **Award & Event:** 1st Place: Model Fine-Tune Track ($3k + 1k Mistral credits) — [Mistral AI Hackathon SF](https://www.google.com/search?q=https%3A%2F%2Fmistralsf.devpost.com%2F) (SHACK15, Mar 23–24, 2024).
- **Links:** [Devpost Gallery](https://www.google.com/search?q=https%3A%2F%2Fmistralsf.devpost.com%2Fproject-gallery) | [Fireworks AI Write-Up](https://www.google.com/search?q=https%3A%2F%2Ffireworks.ai%2Fblog%2Fllm-play-doom-fine-tune-mistral) | [Hugging Face](https://www.google.com/search?q=https%3A%2F%2Fhuggingface.co%2FCV-Mistral-Hackathon)
- **Stack:** Fine-tuned `Mistral-7B`, Fireworks AI (fine-tuning + serving), Hugging Face datasets (`doom-mistral-final`), ViZDoom, C++, Python.
- **Architecture:** Extracted ViZDoom's internal object, floor, and wall buffers into a `32x64` ASCII grid encoding entities by first letter (`Z` for Zombieman), fine-tuned `Mistral-7B` on gameplay trajectories, and deployed on Fireworks AI minutes before judging.
- **Why It Won:** Bypassed `Mistral-7B`'s lack of native vision via an ASCII spatial representation trick for an unforgettable live 24-hour demo.

### L'invite parfaite ("the perfect prompt")
- **Award & Event:** 1st Place: Mistral API Track ($3k + 1k Mistral credits) — [Mistral AI Hackathon SF](https://www.google.com/search?q=https%3A%2F%2Fmistralsf.devpost.com%2F) (Mar 23–24, 2024).
- **Links:** [Devpost](https://www.google.com/search?q=https%3A%2F%2Fdevpost.com%2Fsoftware%2Fl-invite-parfaite-the-perfect-prompt)
- **Stack:** `mistral-large`, Next.js, Python, Flask, semantic similarity evaluation scoring.
- **Architecture:** Test-driven prompt optimizer where engineers define expected outputs via test suites; each iteration scores outputs with semantic similarity and feeds results back into `mistral-large` to automatically rewrite the system prompt.
- **Why It Won:** Solved universal manual prompt trial-and-error with a working end-to-end evaluation loop.

## 3. Meta Hackathons (5 Winners)

### OpenGlass
- **Award & Event:** 1st Place ($3k + $4k AWS credits + Meta Ray-Bans) — [Meta Llama 3 Hackathon SF](https://www.google.com/search?q=https%3A%2F%2Fai.meta.com%2Fblog%2Fllama-3-hackathon-recap-cerebral-valley%2F) (SHACK15, May 11–12, 2024).
- **Links:** [Devpost](https://www.google.com/search?q=https%3A%2F%2Fdevpost.com%2Fsoftware%2Fopenglass) | [GitHub](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FBasedHardware%2FOpenGlass)
- **Stack:** Meta Llama 3 on Groq, `moondream:1.8b-v2-fp16` via Ollama, OpenAI TTS, Seeed Studio XIAO ESP32S3 Sense (~$20–$25), 3D-printed mount, Arduino C/C++ (`OPI PSRAM`), TypeScript, React Native / Expo SDK v51.
- **Architecture:** Custom ESP32-S3 firmware streams frames from clip-on glasses to an Expo app where local Moondream builds continuous text memory; spoken questions query Llama 3 on Groq over that memory and return TTS audio.
- **Why It Won:** Working sub-$25 open-source AI wearable built in 24 hours and demoed live identifying fruit-bowl items and estimating calories.

### Deb8: Clash of the Models
- **Award & Event:** 2nd Place ($2k + $3k AWS credits) — [Meta Llama 3 Hackathon SF](https://www.google.com/search?q=https%3A%2F%2Fmetallama3.devpost.com%2F) (May 11–12, 2024).
- **Links:** [Devpost](https://www.google.com/search?q=https%3A%2F%2Fdevpost.com%2Fsoftware%2Fdeb8-clash-of-the-models)
- **Stack:** Meta Llama 3, Groq, Hugging Face, Replicate, ChatGPT-4 (benchmarking), Python, React, MongoDB, DigitalOcean.
- **Architecture:** Automated Karl Popper / Lincoln-Douglas debate arena across 100 topics (10 categories), with a third evaluator agent scoring debaters using the FLASK alignment skill-set metric.
- **Why It Won:** Replaced static multiple-choice evals with live adversarial argumentation exposing model reasoning styles and biases.

### Project AAA (Activation Ablation Augmentation)
- **Award & Event:** 3rd Place ($1k + $1k AWS credits) — [Meta Llama 3 Hackathon SF](https://www.google.com/search?q=https%3A%2F%2Fai.meta.com%2Fblog%2Fllama-3-hackathon-recap-cerebral-valley%2F) (May 11–12, 2024).
- **Links:** [Devpost](https://www.google.com/search?q=https%3A%2F%2Fdevpost.com%2Fsoftware%2Fproject-aaa)
- **Stack:** Meta Llama 3 8B and 70B, Python (direct activation and weight matrix manipulation).
- **Architecture:** Isolated a refusal direction vector `r` from harmful vs. harmless activations, orthogonalized embedding/attention/MLP weights via `W' = W - r r^T W` to neutralize refusals, and added target-format projections (`avg_projs`) to steer outputs into Morse code or JSON without retraining.
- **Why It Won:** Executed linear-algebraic mechanistic interpretability weight editing on 8B and 70B models within 24 hours.

### ControlAnything
- **Award & Event:** 1st Place: Indie Track (out of 5,367 submissions) — [Meta Global AI Developer Hackathon](https://www.google.com/search?q=https%3A%2F%2Fdev.meta.ai%2Fresources%2Fblog%2Fmeet-the-winners-of-the-meta-global-ai-developer-hackathon) (Oct 26 – Nov 4, 2026).
- **Links:** [GitHub](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FApolotary%2Fcontrolanything)
- **Stack:** SAM 3.1, Muse Spark 1.3, Muse Code (MCP), Muse Voice Transcribe, Muse Image, Quest 3 Passthrough & WebXR Hand Input API, Three.js, `@iwsdk/xr-input`, Node.js v22, WebSockets, `node:vm`, Web MIDI, BLE (`bleak`), Web Serial, AppleScript.
- **Architecture:** SAM 3.1 outlines physical electronics in Quest 3 passthrough while WebXR tracks 25-joint hand poses; pinching a device and speaking triggers a Muse Spark 1.3 coding agent on a paired Mac to write, deploy, and hardware-test a Node.js connector, returning a 3D AR control surface and sandboxed (<4 KB) JS worker.
- **Why It Won:** Proven live controlling an OP-1 Field synth over USB-MIDI, a DJI Osmo Mobile 4 gimbal over Bluetooth (881 acknowledged moves), Instagram Reels, and a WebGL synth.

### The Nanauts
- **Award & Event:** Winner: Best Immersive Experience Built with Immersive Web SDK — [Meta Horizon Start Developer Competition](https://www.google.com/search?q=https%3A%2F%2Fstart-developer-competition.devpost.com%2Fproject-gallery) (Nov 5 – Dec 9, 2025).
- **Links:** [Devpost](https://www.google.com/search?q=https%3A%2F%2Fdevpost.com%2Fsoftware%2Fnanauts)
- **Stack:** Meta Llama 3.3 (AWS serverless), Meta Immersive Web SDK (`iwsdk`), WebXR (Hand Tracking, Hit Test, Passthrough Camera Access, Scene Understanding), Web Audio API.
- **Architecture:** Builds a dynamic navmesh from Quest Scene Understanding so three robot explorers flock around physical furniture, uses Passthrough Camera Access for environment lighting, and calls serverless Llama 3.3 to evaluate speech intent and drive procedural Web Audio voices.
- **Why It Won:** Clean pivot from experimental SAM 3 camera limits to core WebXR APIs + Llama 3.3, shipped solo in three weeks.

## 4. Google Hackathons (5 Winners)

### SalesShortcut
- **Award & Event:** Grand Prize Winner ($50k pool, 10,379 participants) — [ADK Hackathon with Google Cloud](https://www.google.com/search?q=https%3A%2F%2Fgooglecloudmultiagents.devpost.com%2F) (May 12 – Jun 23, 2025).
- **Links:** [Devpost](https://www.google.com/search?q=https%3A%2F%2Fdevpost.com%2Fsoftware%2Fsalesshortcut)
- **Stack:** Google ADK (`google-adk`), Agent2Agent (`a2a-sdk`), Vertex AI, Gemini API, 5 Cloud Run microservices, Cloud Pub/Sub, Gmail Watcher, Google Maps & Workspace APIs, Firebase Studio, ElevenLabs, Twilio.
- **Architecture:** Orchestrated 34 distinct agents (21 `LLMAgent`s, 7 Sequential, 1 Parallel, 2 Custom, 1 Loop) across 5 Cloud Run microservices communicating over A2A with ADK lifecycle hooks, Parallel Fan-Out/Gather lead processing, and a WebSocket human-in-the-loop dashboard.
- **Why It Won:** Automated the full SDR lifecycle from Maps prospecting to voice calling and calendar booking in production microservices (later spinning out as a startup and landing an accepted PR to Google's ADK repo).

### Nested
- **Award & Event:** 1st Place Overall ($10,000, 15,495 participants) — [Google AI Hackathon](https://www.google.com/search?q=https%3A%2F%2Fgoogleai.devpost.com%2F) (Mar 18 – May 3, 2024).
- **Links:** [Devpost](https://www.google.com/search?q=https%3A%2F%2Fdevpost.com%2Fsoftware%2Fnested)
- **Stack:** Gemini API, TypeScript, React, Material UI, Python, Flask, Firebase (Auth & DB), Google OAuth, Google Takeout, Maps, Places, Geocoding, Distance Matrix, Drive & People APIs.
- **Architecture:** Ingests Google Takeout and Maps history to auto-generate an editable relocation profile, refined via A/B prompt testing in Google AI Studio with intelligent backoff retries for concurrent Gemini calls.
- **Why It Won:** Seamless Google account integration paired with a balanced UX combining AI inference and manual user editing.

### Jayu
- **Award & Event:** Best Overall App — [Google Gemini API Developer Competition](https://www.google.com/search?q=https%3A%2F%2Fdevelopers.googleblog.com%2Fannouncing-the-winners-of-the-gemini-api-developer-competition%2F) (May – Nov 21, 2024).
- **Links:** [GitHub](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FJonOuyang%2FGemini-Computer-Use) | [UCLA Profile](https://www.google.com/search?q=https%3A%2F%2Fsamueli.ucla.edu%2Fucla-computer-science-student-winner-of-google-ai-contest-dreams-big-of-building-more-intelligent-tools%2F)
- **Stack:** Gemini 1.5 Flash (text), Gemini 1.5 Pro (screen/image), Python, local webcam gesture-recognition and audio libraries (Windows/Linux x86), ElevenLabs (optional TTS).
- **Architecture:** OS-level desktop assistant summoned via voice or hand gestures; isolates local webcam gesture tracking from cloud inference so Gemini 1.5 Pro only analyzes screen captures when commanded.
- **Why It Won:** Direct desktop UI integration, multimodal screen understanding, and privacy-conscious separation of local sensing from cloud inference.

### ViddyScribe
- **Award & Event:** Best Web App — [Google Gemini API Developer Competition](https://www.google.com/search?q=https%3A%2F%2Fdevelopers.googleblog.com%2Fannouncing-the-winners-of-the-gemini-api-developer-competition%2F) (May – Nov 21, 2024).
- **Links:** [Chrome Blog](https://www.google.com/search?q=https%3A%2F%2Fdeveloper.chrome.com%2Fblog%2Fvideo-accessibility-gemini-competition) | [Project Page](https://www.google.com/search?q=https%3A%2F%2Fai.google.dev%2Fcompetition%2Fprojects%2Fviddyscribe%3Fhl%3Dth)
- **Stack:** Gemini 1.5 Pro, Web / Chrome platform, Text-to-Speech synthesis, timestamped video/audio alignment.
- **Architecture:** Chain-of-thought prompting on Gemini 1.5 Pro extracts video context and outputs schema-locked timestamps where TTS audio descriptions are inserted with still-frame pauses and smooth transitions.
- **Why It Won:** Co-designed directly with blind and visually impaired users to solve real gaps in existing captioning tools.

### TradeSage AI
- **Award & Event:** Winner (Honorable Mentions) — [ADK Hackathon with Google Cloud](https://www.google.com/search?q=https%3A%2F%2Fgooglecloudmultiagents.devpost.com%2Fproject-gallery) (May 12 – Jun 23, 2025).
- **Links:** [Devpost](https://www.google.com/search?q=https%3A%2F%2Fdevpost.com%2Fsoftware%2Ftradesage-ai)
- **Stack:** Google ADK, Vertex AI / Gemini, Agent Engine, Cloud Run, Cloud SQL (PostgreSQL + `pgvector`), FastAPI, Uvicorn, React, TypeScript, Alpha Vantage, Yahoo Finance, Financial Modeling Prep APIs.
- **Architecture:** Migrated from LangGraph to Google ADK to coordinate 6 agents (Hypothesis, Context, Research, Contradiction, Synthesis, Alert) with Cloud SQL `pgvector` RAG and multi-API fallbacks.
- **Why It Won:** Clean GCP microservices separation and an adversarial Research-vs-Contradiction agent pattern surfaced in a live confidence-scoring dashboard.
