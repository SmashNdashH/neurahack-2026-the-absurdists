---
name: hackathon-7hr-sprint-architect
description: "MANDATORY: Invoke automatically BEFORE scaffolding or coding the core software, backend, frontend, APIs, algorithms, cloud/DevOps services, ML/data pipelines, AI workflows, or evaluation/test scripts for the hackathon project. Trigger immediately for: scaffolding project structure, building the vertical slice, choosing clean simple architecture, adding reliability/error handling, running validation/benchmarks, or deciding whether to add a feature mid-sprint."
---

# Hackathon 7-Hour Sprint Architect (Domain-Agnostic Execution)

Build reliable, high-scoring engineering deliverables inside a strict 7-hour window (`9:30 AM - 4:30 PM`). Adapt the technical stack strictly to the problem defined in `docs/SCOPE.md`; never force an unnecessary framework or AI pattern.

## Universal Sprint Guardrails
1. **No Over-Engineering:** Unless the prompt requires them, skip user auth/login walls, complex database migrations, premature microservices, and heavy boilerplate. Pick the fastest reliable stack that fits the task (e.g., FastAPI/Express/Go/Python scripts, SQLite or in-memory state, React/Vite/Next.js + Tailwind, or clean reproducible notebooks/CLI).
2. **25% Rule First (`11:30 AM` Hard Gate):** Build the thinnest complete end-to-end vertical slice BEFORE adding depth or polish: `Real Input -> Core Processing Engine -> Real Output`. Ugly and working at `11:30 AM` beats half-built and ambitious at `3:00 PM`.
3. **Hand-Audit the Core 20%:** Scaffold boilerplate rapidly, but carefully inspect and test the core 20% that determines correctness and score (the core algorithm, business logic, data schema, model/prompt pipeline, or API contract).
4. **Quantified Proof Built In:** Create a small reproducible test/eval script (`eval/` or `tests/`) that measures real numbers relevant to the problem (accuracy, latency `ms`, pass rate, throughput, cost, or before-vs-after improvement) so judges see hard evidence instead of hand-waving.
5. **Enforce Freezes Strictly:**
   - **After `2:00 PM` (Feature Freeze):** Do not add new features. Focus strictly on hardening the core flow, edge cases, metrics, deployment, and presentation polish.
   - **After `3:30 PM` (Code Freeze):** Only critical bug fixes allowed.

## Conditional Architecture Patterns (Use ONLY What Fits the Prompt)
- **Web / Full-Stack / Product App:** Thin REST/SSE API + strict schema validation (`Pydantic`/`Zod`) + responsive UI built against `schema/contract.json` + live healthcheck (`/health`).
- **Systems / Cloud / DevOps / Tooling:** Clean CLI or containerized service (`Dockerfile`), deterministic automated test suite, live metrics/logs endpoint, reproducible one-command run script.
- **ML / CV / Data / Optimization:** Clean reproducible data split (group/scenario held-out validation, zero leakage), fast working baseline by `11:00 AM`, disciplined single-variable experiment log (`Experiment | Metric | Delta | Runtime | Kept?`), zero brittle hardcoded test shortcuts.
- **LLM / Multimodal / Agentic (ONLY if the prompt involves AI generation/reasoning):** Isolate task steps cleanly, enforce strict structured JSON outputs, add programmatic verification/guardrails (schema, math, citation, or policy assertions with at most 1 bounded retry), stream progress states (`SSE`), and cap upstream calls with `12-15s` timeouts + fallback handling.

## Proven Winning Engineering Primitives (Domain-Agnostic: Pick 1-2 That Fit the Prompt)
Distilled from verified 2025-2026 flagship hackathon winners (*Conductr*, *bedroom-agent*, *CrossBeam*, *Elisa*, *LACUNA*, *UnityQuest*); apply ONLY the 1-2 that directly solve the bottleneck in `docs/SCOPE.md`:
1. **Timescale Decoupling ("Engine Never Waits for the Slow Layer"):** Split fast deterministic UI/control/streaming loops (milliseconds) from periodic metric summarization (seconds) and async slow compute/API calls so latency stays invisible to the user.
2. **Propose -> Policy Gate -> Post-Action Read-Back Verify:** Never trust a raw model prediction OR a bare API `200 OK`. Enforce deterministic policy gates (cooldowns, budgets, schema/bounds checks) and read back actual state/citations to catch silent failures programmatically.
3. **Clean Intermediate Representation:** Translate messy raw inputs or complex workflows into one structured, inspectable intermediate spec (typed JSON DAG, spatial/grid abstraction, or interactive visual map) that simplifies code and makes the live demo immediately clear.
4. **Decouple Heavy Jobs From Request Timeouts:** Never run multi-step or slow tasks inside blocking HTTP request handlers or fragile polling loops; push heavy jobs into a persistent worker streaming live progress over SSE/WebSockets.
5. **10-Case Automated Eval Harness:** Ship a small reproducible test/benchmark script (`eval/`) comparing your approach against a baseline or scenario suite (pass rate, latency `ms`, silent failures caught) so judges see hard numbers instead of one lucky click.

## Universal Defensive Engineering (Never Crash During Judging)
- Handle timeouts, malformed inputs, and external API/network failures gracefully (never expose raw `500` stack traces or infinite loading spinners).
- Keep all external config in `.env` (never hardcoded) with clear `.env.example`.
- Commit working milestones cleanly so you can roll back in 5 seconds if an experiment breaks the build.

## Skill Pairing
- For frontend HTML/CSS/React tasks, pair with global skills `modern-web-guidance` and `vercel-react-best-practices`.
- Once the core feature set is frozen (`2:00 PM`), transition cleanly to `hackathon-unbreakable-demo`.
