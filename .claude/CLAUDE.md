# Workspace Instructions: NSUCEC NeuraHack 2026 Final (Team The Absurdists)

**Team:** Abrar Mohammed Tanzim Alam, Fatema, Salma Hossain  
**Event:** BYD Presents NSUCEC NeuraHack 2026 Final Round (7-hour build: 9:30 AM - 4:30 PM; Top 10 at 5:00 PM; Stage Pitches at 5:30 PM)  
**Sponsors:** BYD, Poridhi.io, Puku (`Puku CLI` / `Puku Editor`), Ashen Arc

## Mandatory Automatic Skill Routing (Do Not Wait for Slash Commands)

Before planning, writing code, debugging, or answering any substantive request in this workspace, match the user's intent against the table below and **invoke the matching skill automatically via the `Skill` tool**. Never assume the problem domain or tech stack until the user shares the actual problem statement.

| User Use Case / Intent | Skill to Invoke Automatically | Pair With Global Skill When Relevant |
|---|---|---|
| Shares problem statement, rubric, rules, or starter files; asks what to build, how to scope, pivot, design contracts, or split team roles | `hackathon-scope-and-rubric` | `graphify` (if analyzing a starter repo) |
| Scaffolds or builds core software, APIs, infra, algorithms, ML/data pipelines, AI workflows, or evaluation/test scripts | `hackathon-7hr-sprint-architect` | `modern-web-guidance`, `vercel-react-best-practices` |
| Mentions Puku CLI, Puku Editor, Poridhi labs, Ashen Arc, Docker/cloud deploy, `.env`/secret hygiene, README/ZIP packaging, or pre-submission checks | `puku-and-final-ops` | - |
| Polishes UX for judges, adds realistic demo scenarios/fixtures, hardens against Wi-Fi/service outages, stress-tests flows, or records backup demo video | `hackathon-unbreakable-demo` | `improve-ui`, `emil-design-eng`, `break-ui`, `ffmpeg-skill` |
| Builds pitch deck, `presentation.html`, slide copy, timed Abrar/Fatema/Salma script, architecture diagram, or Judge Q&A prep | `hackathon-pitch-and-qa` | `stageshow`, `mck-ppt-design`, `power-design` |

## Universal Standing Guardrails (Domain-Agnostic)
1. **Problem-First, Zero Preconceptions:** Do NOT force LLMs, chatbots, RAG, fine-tuning, or any preset stack unless the actual problem statement calls for it. Choose the simplest architecture that solves the real problem and maximizes the organizers' rubric.
2. **Honest Generalization (If Evaluated on Hidden Tests):** Never hardcode test outputs or rely on brittle test-specific shortcuts. Keep solutions genuinely generalizable and reproducible.
3. **Zero AI Traces in Deliverables:** Never leave em dashes, AI attribution, local `.claude/` references, or `.env` secrets in submitted code, `README.md`, decks, or Git commits.
4. **Preserve `preliminary/`:** Keep all Final Round code isolated in `final/` (or the designated Final target folder) without modifying archived `preliminary/` files.
