---
name: hackathon-scope-and-rubric
description: "MANDATORY: Invoke automatically FIRST whenever the user shares a hackathon problem statement, rubric, rules, theme, starter repo, or dataset, asks what to build, pitches an idea, asks how to plan/scope/split team tasks, or considers pivoting. Do NOT write application code before running this skill. Trigger immediately for: problem statement analysis, idea brainstorming, rubric breakdown, MVP scoping, interface contract design, team role split, or choosing the right architecture for the actual prompt."
---

# Hackathon Scope & Rubric Strategist (First 25 Minutes)

Execute this protocol immediately when the Final Round problem statement is released. Do NOT assume the domain, stack, or AI paradigm in advance, and do NOT write application code until the exit artifacts below are locked.

## Step 1: Read & Classify the ACTUAL Problem (5 Minutes)
Read every line of the prompt, constraints, deliverables, sponsor tooling (BYD, Poridhi.io, Puku, Ashen Arc), and judging rubric. Identify what is actually being asked without forcing preconceptions:
- **Open-ended or themed software/AI build** (product, workflow tool, web/mobile app, multimodal system, agentic system)
- **Systems / Cloud / DevOps / Engineering build** (distributed service, API, infra, real-time pipeline, tooling)
- **Algorithmic / Optimization / Simulation / Domain modeling** (routing, scheduling, EV/energy, finance, graph, IoT)
- **Data / ML / CV / NLP / Evaluation benchmark** (model training, inference, or scoring on a hidden test set)
- **Hybrid** (automated test suite or scored benchmark PLUS interactive demo and presentation)

Note every **hard requirement** (required tech, forbidden APIs, submission format, team constraints, evaluation metric) vs. **open design choices**.

## Step 2: Pick the Right Architecture for THIS Problem (Zero Forced Buzzwords)
Match the solution strictly to the problem and rubric:
- Only use LLMs/agents if the problem genuinely requires language reasoning, unstructured extraction, or orchestration. Do not bolt an LLM onto a pure math, systems, CV, or deterministic engineering problem.
- **If the prompt IS an open AI/software product:** Avoid thin generic chat boxes. Favor a focused, high-friction workflow where messy real input turns into a structured, verifiable, actionable outcome with measurable proof (e.g., programmatic validation, grounded references, or before-vs-after metrics).
- **If the prompt IS a scored dataset/benchmark:** Prioritize genuine end-to-end generalization over brittle dataset-specific shortcuts or hardcoded heuristics (in Prelims, rule-first test tuning cost a flat `-0.07000` rubric penalty while clean generalizable pipelines took `0.00000`). Set up realistic held-out validation from Hour 1.
- **If the prompt IS systems/cloud/engineering:** Prioritize working correctness, clean architecture, measurable latency/throughput/reliability, and live observability.

### 7-Hour Calibration Rule (Steal Mechanisms, Never Multi-Week Scale)
Winning multi-day/multi-week projects (*CrossBeam*, *Elisa*, *ControlAnything*, *SalesShortcut*) had 6 days to 6 weeks; today is **7 hours (`9:30 AM - 4:30 PM`)**. Pick **at most 1-2 high-leverage engineering mechanisms** that directly fit the prompt (e.g., decoupled fast/slow loop, deterministic policy + read-back verification, clean JSON/visual intermediate spec, or an automated 10-case eval harness) and keep total scope lean (no multi-service sprawl or 10+ agent graphs).

## Step 3: Brutal "Grill Me" Scoping (10 Minutes)
Challenge the team on 5 crisp questions before locking scope:
1. **Rubric Alignment:** Which 2 criteria carry the highest weight, and how does our core technical piece win them cleanly?
2. **The 30-Second Proof:** What single concrete result or interaction proves our solution works within 30 seconds?
3. **The 25% Rule (`11:30 AM` Gate):** Can a real, unmocked end-to-end vertical slice run in 95 minutes? If not, cut secondary features right now.
4. **The `4:30 PM -> 5:00 PM` Cutoff:** Only 30 minutes sit between competition end and Top 10 announcement. Make sure our deliverable is dead-easy to score under automated grading, rapid booth inspection, OR fast README/demo triage.
5. **Parallelism Check:** Can Abrar, Fatema, and Salma work on separate modules simultaneously with minimal merge friction?

## Step 4: Output the 4 Mandatory Exit Artifacts (Within 25 Minutes)
1. `docs/SCOPE.md` (max 1 page):
   - Exact problem & target user/use case (2 sentences).
   - Single core end-to-end flow (3 numbered steps).
   - Core technical differentiator (1-2 real engineering strengths, matched strictly to the prompt).
   - Explicit **OUT OF SCOPE (DO NOT BUILD)** list (login/auth unless required, settings pages, secondary features).
   - Rubric checklist mapping every requirement to an owner.
2. `schema/contract.json` (or interface spec): Exact input/output payload or module interface so frontend, backend/core engine, and data/testing teams build in parallel immediately.
3. **3-Person Parallel Split (Adapt to the Problem):**
   - **Abrar:** Core engine / primary backend / algorithm or model pipeline / deployment & Git integration.
   - **Fatema:** Frontend / interactive workbench / visualization / visual presentation craft (or second core module if CLI/backend-only).
   - **Salma:** Data / test cases / evaluation & benchmark suite / `README.md` / QA & backup demo capture.
4. **Hard Timebox Lock:** `11:30 AM` E2E Working Slice | `2:00 PM` Feature Freeze | `3:30 PM` Code Freeze | `4:00 PM` Backup Video | `4:15 PM` Early Submission.
