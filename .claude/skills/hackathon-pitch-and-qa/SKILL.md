---
name: hackathon-pitch-and-qa
description: "MANDATORY: Invoke automatically whenever the user asks to create presentation slides, presentation.html, a pitch script, speaker handoffs, an architecture slide, judge Q&A answers, or presentation rehearsal notes for the hackathon. Trigger immediately for: pitch deck, stage presentation, demo narration script, Top 10 / Top 5 judging prep, or anticipating tough technical judge questions."
---

# Hackathon Stage Pitch & Q&A Builder (Domain-Agnostic)

Between `5:30 PM` and `7:30 PM`, Top 10 teams present in 120 minutes (~10-12 minutes total per team including Q&A and laptop swap). Build a crisp **6-minute presentation + live demo** (scalable once organizers confirm exact timing at `5:00 PM`) grounded strictly in what the team actually built and measured.

## 1. The 5-Slide + Live Demo Blueprint
Keep it to **5 clean slides maximum** (high contrast, max 15-20 words per slide, huge numbers readable from the back row). Build an offline-ready `presentation.html` or clean slides + PDF backup.

1. **Slide 1: The Hook & Problem (`0:00 - 0:45`, Fatema)**
   - Open directly on the concrete problem and stakes (not team bios or a list of libraries).
   - One crisp line stating what the project does (`Turns X into Y`).
2. **Slide 2: Why Existing Approaches Fall Short (`0:45 - 1:20`, Fatema)**
   - One concrete bottleneck or failure mode in the status quo, and the core engineering insight behind our solution.
3. **LIVE DEMO (`1:20 - 3:40`, Abrar drives, Fatema narrates)**
   - Switch straight to the live running project (`125%` zoom, already warmed up).
   - Walk through the Hero Case + the Hard/Edge Case showing real output and live metrics.
   - Keep `DEMO_BACKUP.mp4` paused behind the window in case venue Wi-Fi drops.
4. **Slide 3: System Architecture & Engineering Depth (`3:40 - 4:35`, Abrar)**
   - One crisp diagram (max 6 boxes) showing the actual components, data flow, and technical differentiator built today.
   - Mention sponsor tools/infra naturally only where genuinely used.
5. **Slide 4: Real Validation & Numbers (`4:35 - 5:20`, Salma)**
   - Present exact measured numbers from our actual tests/benchmarks (accuracy, runtime `ms`, test pass rate, baseline improvement, resource efficiency). Never invent or inflate metrics.
6. **Slide 5: Impact, Feasibility & Close (`5:20 - 6:00`, Salma)**
   - Who uses this next, realistic deployment/scaling path, and immediate next milestone.
   - Close cleanly: *"Thank you. We are ready for your questions."* Leave Slide 3 (Architecture) or the live demo visible during Q&A.

## 2. Project-Specific Judge Q&A Sheet (`docs/QA_CHEATSHEET.md`)
Generate concise, honest, code-grounded answers tailored to what was ACTUALLY built, covering:
1. **Core differentiation:** Why this design beats simpler or naive alternatives (cite actual test/benchmark evidence).
2. **Reliability & edge cases:** How errors, noisy inputs, or failure modes are handled (and offer to test a live case if appropriate).
3. **Honest scope boundary:** Clearly state what is 100% live end-to-end vs. any external dependency scoped/mocked for the 7-hour window.
4. **Performance, cost & scale:** Cite real measured runtime/latency/resource usage and the clean scaling path.
5. **Missing features / roadmap:** Never say *"we ran out of time."* Frame as *"We prioritized solving the core bottleneck end-to-end in 7 hours; architecturally, feature X plugs cleanly into [module Y] next."*

## 3. Rehearsal Rules (`4:45 - 5:25 PM`)
- Do **3 timed dry runs** with a stopwatch, testing the HDMI hookup, `125%` zoom, and Abrar/Fatema/Salma speaker handoffs.
- Keep all slide copy clean of buzzword fluff and em dashes.

## Skill Pairing
- Pair with global skills `stageshow` (for live interactive browser `presentation.html` decks) or `mck-ppt-design` / `power-design` (for PowerPoint slides).
