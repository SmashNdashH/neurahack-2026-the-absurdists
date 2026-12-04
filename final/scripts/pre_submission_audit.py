"""
Automated Pre-Submission Hygiene, Rubric, and Live Verification Gate for NRW Command.

Usage:
  python final/scripts/pre_submission_audit.py
  python final/scripts/pre_submission_audit.py --live http://127.0.0.1:8000

Checks:
  1. Required files, Data_Pack integrity, schemas, and documentation deliverables
  2. Static zero-leakage check (inference roles & fusion never read `ground_truth_tag`)
  3. Zero em dashes (U+2014) across source, UI, and documentation
  4. Zero AI/local-tool config traces in tracked deliverables
  5. Stray non-submission artifact check (*.eml, local *.db files inside final/)
  6. Optional live API & scenario verification across A, B, C, BC, D, E, 6/6 invalid ingest,
     MILP OPTIMAL, 4-role ablation proof, 100% offline holdout F1, and What-If simulator
"""
import argparse
import re
import sys
from pathlib import Path
from typing import List, Tuple

import httpx

FINAL_DIR = Path(__file__).resolve().parent.parent

REQUIRED_PATHS = [
    "README.md",
    "docker-compose.yml",
    "Dockerfile.backend",
    "Dockerfile.frontend",
    ".dockerignore",
    "schema/contract.json",
    "docs/ARCHITECTURE.md",
    "docs/DATA_NOTE.md",
    "docs/RESPONSIBLE_DESIGN.md",
    "docs/LOAD_TEST_REPORT.md",
    "docs/architecture_diagram.html",
    "docs/presentation.html",
    "docs/QA_CHEATSHEET.md",
    "docs/DEMO_RUNBOOK.md",
    "backend/main.py",
    "backend/cli.py",
    "backend/fusion/policy.py",
    "backend/intelligence/temporal_nrw.py",
    "backend/intelligence/hydraulic_stress.py",
    "backend/intelligence/citizen_nlp.py",
    "backend/intelligence/impact_ranker.py",
    "backend/intelligence/validation.py",
    "tests/test_platform.py",
    "load_test/run_load_test.py",
    "load_test/latest_load_test.json",
    "Data_Pack/samples/dma_master.csv",
    "Data_Pack/samples/dma_metrics.csv",
    "Data_Pack/samples/citizen_reports.csv",
    "Data_Pack/samples/work_orders.csv",
    "Data_Pack/samples/pressure_events.csv",
    "Data_Pack/samples/critical_sites.csv",
    "Data_Pack/samples/crews.csv",
    "Data_Pack/samples/landmark_gazetteer.csv",
    "Data_Pack/samples/dma_boundaries.geojson",
    "Data_Pack/samples/invalid_ingest.csv",
    "Data_Pack/samples/holdout_injection.csv",
]

INFERENCE_FILES = [
    "backend/intelligence/temporal_nrw.py",
    "backend/intelligence/hydraulic_stress.py",
    "backend/intelligence/citizen_nlp.py",
    "backend/intelligence/impact_ranker.py",
    "backend/fusion/policy.py",
]

FORBIDDEN_TRACE_PATTERNS = [
    re.compile(r"\.claude[/\\]", re.IGNORECASE),
    re.compile(r"\.puku-cli[/\\]", re.IGNORECASE),
    re.compile(r"FINAL_HANDOFF\.md", re.IGNORECASE),
    re.compile(r"\bclaude\s+code\b", re.IGNORECASE),
    re.compile(r"\bantigravity\b", re.IGNORECASE),
]

SCAN_EXTENSIONS = {".py", ".js", ".jsx", ".css", ".html", ".md", ".json", ".yml"}
SKIP_DIR_PARTS = {"node_modules", "dist", "Data_Pack", "__pycache__", ".pytest_cache", ".git"}


def _iter_deliverable_files():
    for p in FINAL_DIR.rglob("*"):
        if not p.is_file():
            continue
        if any(part in SKIP_DIR_PARTS for part in p.parts):
            continue
        if p.suffix.lower() not in SCAN_EXTENSIONS:
            continue
        # Exclude this audit script itself from forbidden-pattern self-matching
        if p.resolve() == Path(__file__).resolve():
            continue
        yield p


def check_required_files() -> Tuple[bool, str]:
    missing = [rel for rel in REQUIRED_PATHS if not (FINAL_DIR / rel).exists()]
    if missing:
        return False, f"Missing {len(missing)} required file(s): {', '.join(missing)}"
    return True, f"All {len(REQUIRED_PATHS)} required deliverables and Data_Pack files present"


def check_zero_ground_truth_leakage() -> Tuple[bool, str]:
    leaks: List[str] = []
    # Strip comments/docstrings naively by checking actual code lines referencing ground_truth_tag as key/attr
    code_ref = re.compile(r"""(\[["']ground_truth_tag["']\]|\.get\(\s*["']ground_truth_tag["']|row\.ground_truth_tag)""")
    for rel in INFERENCE_FILES:
        text = (FINAL_DIR / rel).read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), start=1):
            if code_ref.search(line):
                leaks.append(f"{rel}:{lineno}")
    if leaks:
        return False, f"Inference ground_truth_tag read detected at: {', '.join(leaks)}"
    return True, f"Zero ground_truth_tag reads across all {len(INFERENCE_FILES)} live inference & fusion modules"


def check_em_dashes() -> Tuple[bool, str]:
    hits: List[str] = []
    for p in _iter_deliverable_files():
        text = p.read_text(encoding="utf-8", errors="ignore")
        if "\u2014" in text:
            hits.append(str(p.relative_to(FINAL_DIR)))
    if hits:
        return False, f"Em dash (U+2014) found in {len(hits)} file(s): {', '.join(hits[:8])}"
    return True, "Zero em dashes (U+2014) across all code, UI, and documentation"


def check_ai_traces() -> Tuple[bool, str]:
    hits: List[str] = []
    for p in _iter_deliverable_files():
        text = p.read_text(encoding="utf-8", errors="ignore")
        for pat in FORBIDDEN_TRACE_PATTERNS:
            if pat.search(text):
                hits.append(f"{p.relative_to(FINAL_DIR)} ({pat.pattern})")
                break
    if hits:
        return False, f"Tool/handoff traces found in: {', '.join(hits[:8])}"
    return True, "Zero AI/handoff config traces across all deliverables"


def check_stray_packaging_files() -> Tuple[bool, str]:
    strays: List[str] = []
    for p in FINAL_DIR.iterdir():
        if p.is_file() and (p.suffix.lower() in {".eml", ".db", ".db-wal", ".db-shm"} or p.name.endswith(".zip")):
            strays.append(p.name)
    if strays:
        return False, f"Remove before ZIP packaging (gitignored locally): {', '.join(sorted(strays))}"
    return True, "No stray .eml, .db, or archive files in final/ root"


def check_live_api(base_url: str) -> List[Tuple[str, bool, str]]:
    out: List[Tuple[str, bool, str]] = []
    with httpx.Client(base_url=base_url.rstrip("/"), timeout=20.0, trust_env=False) as c:
        # Reset resilience faults and baseline first so health check evaluates a clean known baseline
        c.post("/api/resilience", json={"model_service_down": False, "disabled_roles": [], "db_read_only_snapshot": False})
        c.post("/api/scenarios/reset")

        r_root = c.get("/")
        r_health = c.get("/health")
        r_metrics = c.get("/metrics")
        ok_basic = (
            r_root.status_code == 200
            and r_health.status_code == 200
            and r_health.json().get("status") == "ok"
            and r_metrics.status_code == 200
            and "nrw_fusion_runs_total" in r_metrics.text
        )
        out.append(("Live /, /health, /metrics", ok_basic, f"root={r_root.status_code}, health={r_health.json().get('status')}"))

        # Verify baseline + validation proof
        val = c.get("/api/intelligence/validation").json()
        ok_val = (
            val["crew_milp_optimization"]["status"] == "OPTIMAL"
            and val["role_ablation_proof"]["all_roles_meaningful"] is True
            and val["offline_evaluation"]["all_holdout_passed"] is True
            and val["offline_evaluation"]["accuracy"] >= 0.95
        )
        out.append((
            "Live MILP + 4-Role Ablation + Offline F1",
            ok_val,
            f"MILP={val['crew_milp_optimization']['status']}, ablation={val['role_ablation_proof']['all_roles_meaningful']}, "
            f"acc={val['offline_evaluation']['accuracy']}, F1={val['offline_evaluation']['macro_f1']}",
        ))

        # Invalid ingest 6/6 rejected
        inv = c.post("/api/ingest/invalid-test").json()
        ok_inv = inv["total_rows"] == 6 and inv["accepted_rows"] == 0 and inv["rejected_rows"] == 6
        out.append(("Invalid Ingest Rejection (6/6)", ok_inv, f"accepted={inv['accepted_rows']}, rejected={inv['rejected_rows']}"))

        # Scenario B+C tie-breaker check
        bc = c.post("/api/scenarios/BC/replay", json={"reset_first": True}).json()
        by_dma = {it["dma_id"]: it for it in bc["queue"]["items"]}
        ok_bc = (
            by_dma["DMA-DHN-003"]["pattern_type"] == "report_driven_suspicion"
            and by_dma["DMA-DHN-003"]["degraded_mode"] is False
            and by_dma["DMA-GUL-014"]["degraded_mode"] is True
            and by_dma["DMA-MDP-007"]["degraded_mode"] is True
            and by_dma["DMA-MDP-007"]["confidence_label"] == "low"
        )
        out.append(("Combined Tie-Breaker Scenario B+C", ok_bc, f"DHN={by_dma['DMA-DHN-003']['pattern_type']}, GUL/MDP degraded=True"))

        # What-If Policy & Crew Simulator check
        sim = c.post("/api/queue/simulate", json={"extra_night_crews": 1}).json()
        ok_sim = sim["read_only_simulation"] is True and sim["simulated_milp_summary"]["available_crew_capacity"] == 4
        out.append(("What-If Policy & Crew Simulator", ok_sim, f"MILP={sim['simulated_milp_summary']['status']}, cap={sim['simulated_milp_summary']['available_crew_capacity']}"))

        # Clean reset for demo readiness
        c.post("/api/scenarios/reset")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Pre-submission rubric & hygiene audit for NRW Command")
    parser.add_argument("--live", default=None, help="Optional live base URL (e.g. http://127.0.0.1:8000)")
    args = parser.parse_args()

    checks = [
        ("Required Deliverables & Data_Pack", *check_required_files()),
        ("Zero ground_truth_tag Leakage", *check_zero_ground_truth_leakage()),
        ("Zero Em Dashes (U+2014)", *check_em_dashes()),
        ("Zero AI/Handoff Traces", *check_ai_traces()),
        ("Packaging Hygiene (No Stray .eml/.db)", *check_stray_packaging_files()),
    ]
    if args.live:
        checks.extend(check_live_api(args.live))

    hard_failures = 0
    warnings = 0
    print("=" * 72)
    print("NRW COMMAND - PRE-SUBMISSION RUBRIC & HYGIENE AUDIT")
    print("=" * 72)
    for name, ok, detail in checks:
        # Stray local files are WARN (only matter right before ZIP packaging; gitignored)
        if not ok and "Packaging Hygiene" in name:
            tag = "WARN"
            warnings += 1
        elif ok:
            tag = "PASS"
        else:
            tag = "FAIL"
            hard_failures += 1
        print(f"[{tag}] {name}: {detail}")
    print("=" * 72)
    print(f"Summary: {len(checks) - hard_failures - warnings} PASS, {warnings} WARN, {hard_failures} FAIL")
    return 0 if hard_failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
