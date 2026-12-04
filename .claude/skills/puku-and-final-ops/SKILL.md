---
name: puku-and-final-ops
description: "MANDATORY: Invoke automatically whenever the user mentions Puku, Puku CLI, Puku Editor, Poridhi, Ashen Arc, Docker/cloud deployment, environment setup, submission packaging, ZIP/repo upload, README writing, or pre-submission checks. Trigger immediately for: installing or debugging puku-cli, Poridhi lab setup, containerization, checking for leaked secrets or .env keys, auditing AI traces/em dashes, single-account verification, or final submission checklist."
---

# Puku Tooling & NeuraHack 2026 Final Operations

Operational runbook for today's NSUCEC NeuraHack 2026 Final (Friday, 4 December 2026 at NSU Campus; Sponsors: BYD, Poridhi.io, Puku, Ashen Arc).

## 1. Puku Ecosystem Quick Reference (`https://puku.sh`)

Puku AI (`puku.sh`, built by the Poridhi.io ecosystem) is an AI-native coding suite (similar to Cursor + Claude Code) sponsored for NeuraHack 2026 finalists.

### Puku Account & Plan Activation (`https://puku.sh/settings`)
- Check `https://puku.sh/settings` to confirm your account email matches the exact email submitted in the Puku enrollment form (`https://forms.gle/3fkpsyRT8PUgbHoQ7`) and that `Plan` has upgraded from `No Plan` to the sponsored hackathon tier (or an API key is provisioned under **API keys**).
- If `Plan` still shows `No Plan` at `8:00 AM` check-in, show your `puku.sh/settings` page to the organizers/Poridhi desk immediately.

### Puku Editor (`puku.sh` Desktop Download / Poridhi Lab)
- AI-native VS Code-based editor downloadable from the top-right **Download** button on `https://puku.sh/settings` (and also available inside Poridhi Labs when hosted).

### Puku CLI (`@puku/puku-cli`)
- Terminal AI coding assistant (Ink TUI, MCP support, bundled Windows sandbox `puku-win.exe`, requires Node >= 20.19).
- Already installed globally on Abrar's machine (`puku-cli.cmd` / `puku-cli.ps1`):
  ```powershell
  puku-cli
  ```
- **Best tactical uses during the sprint:**
  - Free sponsored AI coding firepower if Claude Code hits quota or is unavailable.
  - Generating/debugging `Dockerfile`, cloud configs, healthchecks, and quick terminal refactors.
  - Keeping your repo synced cleanly via Git if switching between Antigravity, Claude Code, Puku CLI, and Puku Editor.

## 2. Environment & Network Hygiene (9:00 AM Setup)
- Plug in the team power strip immediately; verify all 3 laptops charge.
- Keep a mobile phone ready for **USB tethering** (prefer USB tether over Wi-Fi hotspot in a crowded arena to avoid 2.4 GHz congestion).
- Never commit `.env` files, API keys (`GEMINI_API_KEY`, OpenAI/Anthropic/Puku tokens), or `.claude/` to Git. Verify `.env` is in `.gitignore` and `.claude/` is listed in `.git/info/exclude`.
- Keep all Final Round code cleanly inside a dedicated `final/` folder (or a fresh Final repo if organizers require one), leaving `preliminary/` untouched.

## 3. Mandatory Pre-Submission Compliance Audit (3:45 - 4:10 PM)
Run these checks BEFORE uploading any repo link, live URL, or submission ZIP (aim to submit by **4:15 PM**, 15 minutes before the **4:30 PM** hard close):

1. **Zero Secret Leaks:** Verify no API keys, bearer tokens, or `.env` secrets appear anywhere in tracked files, git history, frontend bundles (`VITE_*` / `NEXT_PUBLIC_*`), or ZIP contents.
2. **Zero AI Attribution & Slop Audit:**
   - Scan `README.md`, slide deck, comments, and submission forms for banned artifacts: em dashes, leftover prompt scaffolding, internal version jargon, or unrequested AI co-author lines in git commits.
   - Verify every claimed metric, model name, flag, and feature in `README.md` matches the exact executed code (learned from Prelims Section 15 verification).
3. **Single-Account & Reproducibility Check:**
   - Ensure all submitted code, notebooks, and repos use official team accounts (`Abrar`, `Fatema`, `Salma`) with zero stray external paths or hardcoded absolute local paths (`C:\Users\abrar\...`).
   - Verify a clean start command (`README.md` Quickstart) or live URL works in an **Incognito browser window**.
4. **Live Health & Submission Verification:**
   - Hit `/health` and run 1 full Golden Path request on the deployed URL.
   - Confirm the submission form/portal receipt screenshot is saved by `4:15 PM`.
