---
name: hackathon-unbreakable-demo
description: "MANDATORY: Invoke automatically whenever the user asks to polish the project for judges, harden or test the live demo, add demo presets/sample inputs, prepare a before-vs-after comparison, handle campus Wi-Fi/service outages, check projector readability, fix UI/runtime edge cases before presenting, or record a backup demo video. Trigger immediately for: demo prep, sample fixtures, offline/cached fallback mode, projector zoom, stress testing live flows, or recording DEMO_BACKUP.mp4."
---

# Unbreakable Hackathon Demo Hardener (Domain-Agnostic)

A simpler solution that runs flawlessly live beats an ambitious system that stalls or crashes in front of judges. Execute this checklist after the `2:00 PM` Feature Freeze.

## 1. The 30-Second Proof Checklist
Inspect the project as if you are a tired judge seeing it for the very first time:
- [ ] **Zero Friction Entry:** Open straight into the working app, dashboard, or CLI output (no unnecessary signup/login screens or empty blank canvases).
- [ ] **3 Pre-Loaded Realistic Scenarios:** Provide one-click sample inputs (or ready-to-run commands) covering:
  1. **Hero Case:** Shows the primary real-world value end-to-end in under 15 seconds.
  2. **Realistic Edge / Messy Case:** Proves robustness on realistic noisy or complex inputs.
  3. **Hard / Stress Case:** Highlights the core technical differentiator (e.g., catching an error, optimizing a tough constraint, handling a spike, or beating a naive baseline).
- [ ] **Live Custom Input Still Works:** Keep arbitrary user/judge input working in case a judge asks to test their own case live.
- [ ] **Projector Readability:** Verify UI or terminal output is crystal clear at **`125%` zoom** on a `1280x720` or `1920x1080` screen with zero clipped elements or unreadable tiny text.

## 2. Visible Engineering Proof
Make the technical substance visible during the demo without needing a slide to prove it:
- Show clear progress/execution states (never a dead frozen screen during long operations).
- Display real measured telemetry/validation metrics directly in the output or summary panel (e.g., runtime `ms`, validation checks passed, score/metric delta, throughput, or test pass count).
- Include a tangible outcome (rendered visualization, exported artifact, executed command, or live state change).

## 3. Campus Wi-Fi & Live-Stage Failure Proofing
Test these failure modes explicitly before `3:45 PM`:
1. **Network / Upstream Failure Test:** Simulate a dropped connection or slow external service and verify the app fails cleanly (clean error message or graceful cached/local fallback instead of crashing).
2. **Double-Trigger Guard:** Prevent broken state from rapid double clicks or overlapping requests.
3. **Warmup & Dual Runtime:** Have both the deployed URL (if hosted) and a verified local runtime ready before stepping on stage, and run 1 warmup pass 3 minutes before presenting.

## 4. The 60-Second Backup Video Protocol (Record at 4:00 PM Sharp)
Never step onto the stage without a local fallback recording:
1. Hide clutter (close extra tabs, hide bookmarks bar, turn on Do Not Disturb, zoom `125%`).
2. Record a clean **45-60 second continuous capture** (`Win+Alt+R` or OBS) running the full Golden Path end-to-end.
3. Save as `DEMO_BACKUP.mp4` on the Desktop (pair with global skill `ffmpeg-skill` if trimming/compressing is needed).
4. Keep `DEMO_BACKUP.mp4` open and paused at frame 1 behind your live window on stage so you can switch seamlessly if venue Wi-Fi drops.

## Skill Pairing
- Pair with global skills `improve-ui` / `emil-design-eng` for visual polish if the project has a web UI.
- Pair with global skill `break-ui` at Code Freeze (`3:30 PM`) to catch runtime/layout bugs before recording the backup video.
