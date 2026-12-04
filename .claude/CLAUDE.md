# Workspace Instructions: NSUCEC NeuraHack 2026 Final (Team The Absurdists)

**Team:** Abrar Mohammed Tanzim Alam, Fatema, Salma Hossain  
**Event:** BYD Presents NSUCEC NeuraHack 2026 Final Round (7-hour build: 10:00 AM - 5:00 PM; Lunch strictly 2:00 PM - 2:30 PM at Cafeteria; Top 10 Presentations immediately after judging)  
**Sponsors:** BYD, Poridhi.io, Puku (`Puku CLI` / `Puku Editor`), Ashen Arc

## MANDATORY MULTI-AGENT HANDOFF PROTOCOL (`FINAL_HANDOFF.md`)

**Antigravity** and **Claude Code Pro** are collaborating in parallel on this repository. To prevent merge/file conflicts and keep both agents synchronized:
1. **AT THE START OF EVERY REPLY / TURN:** Read `FINAL_HANDOFF.md` at the workspace root before touching any file or proposing work. Respect the **Active File Locks** and **Parallel Lane Assignments**.
2. **BEFORE EDITING FILES:** Claim your target files in `FINAL_HANDOFF.md` (Section 3: Active Locks) if working outside your default lane, and NEVER edit a file currently locked by the other agent.
3. **AT THE END OF EVERY FINISHED TASK:** Update `FINAL_HANDOFF.md` with:
   - Exact timestamp (BST) & agent name (`Claude Code Pro` or `Antigravity`)
   - Files created/modified & verification results (`vite build`, `pytest`, Docker, etc.)
   - Updated status of tasks, released locks, and any requests for the other agent in Section 5.
   - Always give Abrar copy-paste `git add / commit / push` commands (NEVER run `git commit` or `git push` unprompted; NEVER track `FINAL_HANDOFF.md`, `.claude/`, or `.puku-cli/` on `main`).
4. **STYLE RULES (BOTH AGENTS):** Start every reply to the user with `Abrar,`. Never use em dashes anywhere in replies, code, UI copy, or docs. Zero AI traces in tracked files.

## Mandatory Automatic Skill Routing (Do Not Wait for Slash Commands)

Before planning, writing code, debugging, or answering any substantive request in this workspace, match the user's intent against the table below and **invoke the matching skill automatically via the `Skill` tool**. Never assume the problem domain or tech stack until the user shares the actual problem statement.

| User Use Case / Intent | Skill to Invoke Automatically | Pair With Global Skill When Relevant |
|---|---|---|
| Shares problem statement, rubric, rules, or starter files; asks what to build, how to scope, pivot, design contracts, or split team roles | `hackathon-scope-and-rubric` | `graphify` (if analyzing a starter repo) |
| Scaffolds or builds core software, APIs, infra, algorithms, ML/data pipelines, AI workflows, or evaluation/test scripts | `hackathon-7hr-sprint-architect` | `spec-driven-development`, `api-and-interface-design`, `test-driven-development`, `performance-optimization`, `observability-and-instrumentation`, `security-and-hardening`, `ponytail` |
| Mentions Puku CLI, Puku Editor, Poridhi labs, Ashen Arc, Docker/cloud deploy, `.env`/secret hygiene, README/ZIP packaging, or pre-submission checks | `puku-and-final-ops` | `code-review-and-quality` |
| Polishes UX for judges, adds realistic demo scenarios/fixtures, hardens against Wi-Fi/service outages, stress-tests flows, or records backup demo video | `hackathon-unbreakable-demo` | `frontend-design`, `impeccable`, `taste-skill`, `ui-ux-pro-max`, `design-system`, `frontend-ui-engineering`, `accessibility-engineering` |
| Builds pitch deck, `presentation.html`, slide copy, timed Abrar/Fatema/Salma script, architecture diagram, or Judge Q&A prep | `hackathon-pitch-and-qa` | `diagram-design`, `slides`, `planning-and-task-breakdown` |

## Universal Standing Guardrails (Domain-Agnostic)
1. **Problem-First, Zero Preconceptions:** Do NOT force LLMs, chatbots, RAG, fine-tuning, or any preset stack unless the actual problem statement calls for it. Choose the simplest architecture that solves the real problem and maximizes the organizers' rubric.
2. **Honest Generalization (If Evaluated on Hidden Tests):** Never hardcode test outputs or rely on brittle test-specific shortcuts. Keep solutions genuinely generalizable and reproducible.
3. **Zero AI Traces in Deliverables:** Never leave em dashes, AI attribution, local `.claude/` references, or `.env` secrets in submitted code, `README.md`, decks, or Git commits.
4. **Preserve `preliminary/`:** Keep all Final Round code isolated in `final/` (or the designated Final target folder) without modifying archived `preliminary/` files.
