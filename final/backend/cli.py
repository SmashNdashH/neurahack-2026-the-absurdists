import argparse
import csv
import json
import sys
from pathlib import Path

from .config import DB_PATH, SAMPLES_DIR
from .db import fetch_all, get_connection, _DB_LOCK
from .fusion.policy import compute_fused_queue
from .ingest.loader import load_baseline_data, replay_scenario, run_invalid_ingest_test
from .intelligence.validation import get_intelligence_validation_report


def _run_holdout_eval() -> dict:
    """
    Offline self-test using Data_Pack/samples/holdout_injection.csv.
    Supplies complete metric records from each DMA's baseline metered/inflow anchors,
    runs the Temporal NRW + Fusion pipeline WITHOUT exposing ground_truth_tag, and
    checks whether DMA-BRD-005 (positive leak) is flagged while DMA-UTT-011 (negative control) stays normal.
    """
    load_baseline_data(db_path=DB_PATH, extend_history=True)
    holdout_path = SAMPLES_DIR / "holdout_injection.csv"
    with open(holdout_path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    expected = {}
    with _DB_LOCK:
        conn = get_connection(DB_PATH)
        try:
            for r in rows:
                dma_id = r["dma_id"].strip()
                nf_new = float(r["night_flow_kl_h"])
                expected[dma_id] = r["ground_truth_tag"].strip()
                prev = conn.execute(
                    "SELECT metered_consumption_kl, night_flow_kl_h, inflow_kl FROM dma_metrics WHERE dma_id = ? ORDER BY ts DESC LIMIT 1",
                    (dma_id,),
                ).fetchone()
                prev_met = float(prev["metered_consumption_kl"])
                prev_nf = float(prev["night_flow_kl_h"])
                prev_inf = float(prev["inflow_kl"])
                # Physical continuity: excess night flow over 24h adds to daily inflow
                delta_nf = max(0.0, nf_new - prev_nf)
                new_inflow = round(prev_inf + delta_nf * 16.0, 2)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO dma_metrics(
                        dma_id, ts, metered_consumption_kl, night_flow_kl_h, inflow_kl,
                        data_quality_flags, ground_truth_tag, is_synthetic_baseline, source_tag
                    ) VALUES (?, ?, ?, ?, ?, '["ok"]', NULL, 0, 'holdout_eval')
                    """,
                    (dma_id, r["ts"].strip(), prev_met, nf_new, new_inflow),
                )
            conn.commit()
        finally:
            conn.close()

    queue = compute_fused_queue(db_path=DB_PATH)
    by_dma = {it["dma_id"]: it for it in queue["items"]}
    checks = []
    all_pass = True
    for dma_id, gt in expected.items():
        pred = by_dma[dma_id]["pattern_type"]
        passed = (pred == "physical_leak_onset") if gt == "physical_leak_onset" else (pred in ("normal", "normalized"))
        if not passed:
            all_pass = False
        checks.append(
            {
                "dma_id": dma_id,
                "ground_truth_tag": gt,
                "predicted_pattern": pred,
                "rank": by_dma[dma_id]["rank"],
                "priority_score": by_dma[dma_id]["priority_score"],
                "passed": passed,
            }
        )
    # Restore clean baseline after offline holdout check
    load_baseline_data(db_path=DB_PATH, extend_history=True)
    return {"all_passed": all_pass, "checks": checks}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m backend.cli", description="NRW Command CLI for loading Data_Pack and replaying scenarios.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("load", help="Reset database and load baseline Data_Pack + 28-day extended history")

    p_rep = sub.add_parser("replay", help="Replay scenario A, B, C, D, E, or BC")
    p_rep.add_argument("--scenario", required=True, choices=["A", "B", "C", "D", "E", "BC", "a", "b", "c", "d", "e", "bc"])
    p_rep.add_argument("--reset", action="store_true", help="Reset to baseline before replaying")

    sub.add_parser("invalid-test", help="Run samples/invalid_ingest.csv through validator and print rejected rows")
    sub.add_parser("holdout-eval", help="Run offline validation against samples/holdout_injection.csv")
    sub.add_parser("validate", help="Run full offline F1, role-ablation proof, and MILP crew check")
    sub.add_parser("queue", help="Print current fused priority queue summary")

    args = parser.parse_args(argv)

    if args.cmd == "load":
        print(json.dumps(load_baseline_data(db_path=DB_PATH, extend_history=True), indent=2))
        return 0
    if args.cmd == "replay":
        res = replay_scenario(args.scenario, reset_first=args.reset, db_path=DB_PATH)
        q = compute_fused_queue(db_path=DB_PATH)
        print(json.dumps({"replay": res, "top_4": [
            {
                "rank": x["rank"], "dma_id": x["dma_id"], "score": x["priority_score"],
                "pattern": x["pattern_type"], "confidence": x["confidence_label"],
                "degraded": x["degraded_mode"], "conflict": x["conflict_detected"],
                "review_required": x["review_required"], "crew": x["crew_allocation"]["slot_label"],
            }
            for x in q["items"][:4]
        ]}, indent=2))
        return 0
    if args.cmd == "invalid-test":
        print(json.dumps(run_invalid_ingest_test(db_path=DB_PATH), indent=2))
        return 0
    if args.cmd == "holdout-eval":
        res = _run_holdout_eval()
        print(json.dumps(res, indent=2))
        return 0 if res["all_passed"] else 1
    if args.cmd == "validate":
        rep = get_intelligence_validation_report(db_path=DB_PATH)
        print(json.dumps(rep, indent=2))
        return 0 if (rep["offline_evaluation"]["all_holdout_passed"] and rep["role_ablation_proof"]["all_roles_meaningful"]) else 1
    if args.cmd == "queue":
        q = compute_fused_queue(db_path=DB_PATH)
        for x in q["items"]:
            print(
                f"#{x['rank']} {x['dma_id']} ({x['dma_name']}) | score={x['priority_score']} | "
                f"pattern={x['pattern_type']} | conf={x['confidence_label']}({x['confidence_score']}) | "
                f"degraded={x['degraded_mode']} | conflict={x['conflict_detected']} | {x['crew_allocation']['slot_label']}"
            )
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
