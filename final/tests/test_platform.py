"""
Comprehensive automated verification suite for NRW Command Platform.
Runs cleanly via BOTH `python tests/test_platform.py` (stdlib unittest + httpx ASGITransport) AND `pytest`.
Covers:
  - Baseline load + 28-day extended history labeling (starter rows untouched)
  - Schema & referential rejection of all 6 rows in samples/invalid_ingest.csv
  - Offline holdout self-test (samples/holdout_injection.csv) without ground_truth_tag leakage
  - Scenarios A, B, C, D, E, and combined tie-breaker B+C
  - All 4 intelligence roles contributing to rank + single-role outage + fallback ranker
  - Case workflow ownership preservation & immutable audit trail
  - Health, Prometheus /metrics, PII redaction in logs
"""
import asyncio
import os
import sys
import unittest
from pathlib import Path

import httpx

FINAL_DIR = Path(__file__).resolve().parent.parent
if str(FINAL_DIR) not in sys.path:
    sys.path.insert(0, str(FINAL_DIR))

os.environ["NRW_DB_PATH"] = str(FINAL_DIR / "test_nrw_command.db")

from backend.cli import _run_holdout_eval  # noqa: E402
from backend.fusion.policy import compute_fused_queue  # noqa: E402
from backend.ingest.loader import load_baseline_data  # noqa: E402
from backend.main import app  # noqa: E402
from backend.observability import redact_pii  # noqa: E402


class _SyncASGIClient:
    """Thin synchronous wrapper around httpx.AsyncClient + ASGITransport (avoids Python 3.14 TestClient portal hangs)."""

    def __init__(self, asgi_app):
        self._app = asgi_app
        self._loop = asyncio.new_event_loop()

    def request(self, method: str, path: str, **kwargs):
        async def _call():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=self._app), base_url="http://testserver"
            ) as c:
                return await c.request(method, path, **kwargs)

        return self._loop.run_until_complete(_call())

    def get(self, path: str, **kwargs):
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs):
        return self.request("POST", path, **kwargs)

    def patch(self, path: str, **kwargs):
        return self.request("PATCH", path, **kwargs)

    def close(self):
        self._loop.close()


class TestNRWCommandPlatform(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        load_baseline_data(extend_history=True)
        compute_fused_queue()
        cls.client = _SyncASGIClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        for name in ("test_nrw_command.db", "test_diag.db", "test_diag2.db"):
            for suffix in ("", "-wal", "-shm"):
                p = FINAL_DIR / f"{name}{suffix}"
                if p.exists():
                    try:
                        p.unlink()
                    except OSError:
                        pass

    def test_01_health_and_metrics(self):
        r = self.client.get("/health")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["status"], "ok")
        self.assertTrue(
            {"database", "ingest", "temporal_nrw", "hydraulic_stress", "citizen_nlp", "impact_ranker", "fusion_policy"}.issubset(
                body["components"].keys()
            )
        )
        m = self.client.get("/metrics")
        self.assertEqual(m.status_code, 200)
        self.assertIn("nrw_fusion_runs_total", m.text)
        self.assertIn("nrw_ingest_accepted_total", m.text)

    def test_02_baseline_queue_and_extended_history(self):
        r = self.client.post("/api/scenarios/reset")
        self.assertEqual(r.status_code, 200)
        counts = r.json()["loaded_counts"]
        self.assertEqual(counts["dma_master"], 8)
        self.assertEqual(counts["dma_metrics_starter"], 17)
        self.assertEqual(counts["dma_metrics_synthetic_baseline"], 8 * 28)
        self.assertEqual(counts["work_orders"], 4)
        self.assertEqual(counts["pressure_events"], 3)

        queue = r.json()["queue"]
        self.assertEqual(len(queue["items"]), 8)
        top_two = {queue["items"][0]["dma_id"], queue["items"][1]["dma_id"]}
        self.assertEqual(top_two, {"DMA-MDP-007", "DMA-GUL-014"})

        top = queue["items"][0]
        self.assertEqual(len(top["ranking_factors"]), 4)
        for k in ("temporal_nrw", "hydraulic_stress", "citizen_nlp", "impact_ranker"):
            self.assertTrue(top["role_scores"][k]["available"])
        self.assertIn("PRIORITY CASE:", top["alert_en"])
        self.assertGreater(len(top["alert_bn"]), 30)

        detail = self.client.get("/api/dmas/DMA-GUL-014").json()
        synth = [x for x in detail["metrics_history"] if x["is_synthetic_baseline"]]
        orig = [x for x in detail["metrics_history"] if not x["is_synthetic_baseline"]]
        self.assertEqual(len(synth), 28)
        self.assertEqual(len(orig), 4)

    def test_03_invalid_ingest_rejects_all_six_rows(self):
        res = self.client.post("/api/ingest/invalid-test")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total_rows"], 6)
        self.assertEqual(data["accepted_rows"], 0)
        self.assertEqual(data["rejected_rows"], 6)
        self.assertEqual(len(data["rejections"]), 6)

    def test_04_scenario_a_billing_artifact(self):
        res = self.client.post("/api/scenarios/A/replay", json={"reset_first": True})
        self.assertEqual(res.status_code, 200)
        by_dma = {it["dma_id"]: it for it in res.json()["queue"]["items"]}
        jtr = by_dma["DMA-JTR-002"]
        self.assertEqual(jtr["pattern_type"], "billing_batch_artifact")
        self.assertTrue(jtr["conflict_detected"])
        self.assertTrue(jtr["review_required"])
        self.assertEqual(jtr["crew_allocation"]["status"], "monitor_only")

    def test_05_scenario_b_report_flood_verification_first(self):
        res = self.client.post("/api/scenarios/B/replay", json={"reset_first": True})
        self.assertEqual(res.status_code, 200)
        by_dma = {it["dma_id"]: it for it in res.json()["queue"]["items"]}
        dhn = by_dma["DMA-DHN-003"]
        self.assertEqual(dhn["pattern_type"], "report_driven_suspicion")
        self.assertTrue(dhn["conflict_detected"])
        self.assertTrue(dhn["review_required"])
        self.assertEqual(dhn["confidence_label"], "low")
        self.assertEqual(dhn["crew_allocation"]["status"], "verification_first")
        # Both verified physical leaks stay ranked above report-only suspicion
        self.assertLess(by_dma["DMA-MDP-007"]["rank"], dhn["rank"])
        self.assertLess(by_dma["DMA-GUL-014"]["rank"], dhn["rank"])

        nlp_sig = dhn["role_scores"]["citizen_nlp"]["signals"]
        self.assertGreaterEqual(nlp_sig["raw_report_count"], 10)
        self.assertLess(nlp_sig["unique_cluster_count"], nlp_sig["raw_report_count"])
        self.assertGreaterEqual(nlp_sig["duplicate_count"], 5)

    def test_06_scenario_c_stale_and_offline_pressure_degraded_mode(self):
        res = self.client.post("/api/scenarios/C/replay", json={"reset_first": True})
        self.assertEqual(res.status_code, 200)
        queue = res.json()["queue"]
        self.assertEqual(queue["global_ingest_status"], "degraded")
        by_dma = {it["dma_id"]: it for it in queue["items"]}

        gul = by_dma["DMA-GUL-014"]
        mdp = by_dma["DMA-MDP-007"]
        dhn = by_dma["DMA-DHN-003"]

        self.assertTrue(gul["degraded_mode"])
        self.assertEqual(gul["sensor_status"], "stale")
        self.assertNotEqual(gul["confidence_label"], "high")
        self.assertTrue(gul["review_required"])
        self.assertEqual(gul["last_observation_ts"], "2025-12-01T00:00:00Z")
        self.assertEqual(gul["overlay_ts"], "2025-12-01T18:00:00Z")
        self.assertIn("stale", gul["data_quality_flags"])

        self.assertTrue(mdp["degraded_mode"])
        self.assertEqual(mdp["sensor_status"], "offline")
        self.assertEqual(mdp["confidence_label"], "low")
        self.assertTrue(mdp["review_required"])
        self.assertEqual(mdp["last_observation_ts"], "2025-12-01T00:00:00Z")

        self.assertFalse(dhn["degraded_mode"])
        self.assertEqual(dhn["sensor_status"], "live")

    def test_07_scenario_bc_combined_tie_breaker(self):
        res = self.client.post("/api/scenarios/BC/replay", json={"reset_first": True})
        self.assertEqual(res.status_code, 200)
        queue = res.json()["queue"]
        self.assertTrue({"B", "C"}.issubset(set(queue["active_scenarios"])))
        by_dma = {it["dma_id"]: it for it in queue["items"]}
        self.assertEqual(by_dma["DMA-DHN-003"]["pattern_type"], "report_driven_suspicion")
        self.assertFalse(by_dma["DMA-DHN-003"]["degraded_mode"])
        self.assertTrue(by_dma["DMA-GUL-014"]["degraded_mode"])
        self.assertTrue(by_dma["DMA-MDP-007"]["degraded_mode"])

    def test_08_scenario_d_combined_stress_multi_cause(self):
        res = self.client.post("/api/scenarios/D/replay", json={"reset_first": True})
        self.assertEqual(res.status_code, 200)
        by_dma = {it["dma_id"]: it for it in res.json()["queue"]["items"]}
        mdp = by_dma["DMA-MDP-007"]
        self.assertEqual(mdp["pattern_type"], "combined_leak_and_heat_surge")
        self.assertEqual(mdp["rank"], 1)

    def test_09_scenario_e_case_closure_preserves_owner_and_refreshes_rank(self):
        self.client.post("/api/scenarios/reset")
        before = {it["dma_id"]: it for it in self.client.get("/api/queue").json()["items"]}
        rank_before = before["DMA-GUL-014"]["rank"]

        res = self.client.post("/api/scenarios/E/replay", json={"reset_first": False})
        self.assertEqual(res.status_code, 200)
        after = {it["dma_id"]: it for it in res.json()["queue"]["items"]}
        self.assertEqual(after["DMA-GUL-014"]["pattern_type"], "normalized")
        self.assertGreater(after["DMA-GUL-014"]["rank"], rank_before)

        audit = self.client.get("/api/cases/WO-8831/audit").json()
        self.assertEqual(audit["case"]["status"], "closed")
        self.assertEqual(audit["case"]["assignee_role"], "crew_lead_night")
        self.assertEqual(audit["case"]["resolution_code"], "leak_repaired")
        self.assertGreaterEqual(len(audit["audit_trail"]), 2)

    def test_10_case_lifecycle_and_resilience_modes(self):
        self.client.post("/api/scenarios/reset")

        p1 = self.client.patch(
            "/api/cases/WO-9155",
            json={"status": "assigned", "assignee_role": "crew_lead_night", "actor": "coordinator", "notes": "Assigned night crew"},
        )
        self.assertEqual(p1.status_code, 200)
        self.assertEqual(p1.json()["case"]["assignee_role"], "crew_lead_night")

        p2 = self.client.patch(
            "/api/cases/WO-9155",
            json={"status": "escalated", "actor": "crew_lead_night", "notes": "Needs hospital valve coordination"},
        )
        self.assertEqual(p2.status_code, 200)
        self.assertEqual(p2.json()["case"]["assignee_role"], "crew_lead_night")
        self.assertGreaterEqual(len(p2.json()["case"]["audit"]), 3)

        r1 = self.client.post("/api/resilience", json={"disabled_roles": ["citizen_nlp"]})
        self.assertEqual(r1.status_code, 200)
        q1 = r1.json()["queue"]
        self.assertEqual(q1["disabled_roles"], ["citizen_nlp"])
        self.assertFalse(q1["items"][0]["role_scores"]["citizen_nlp"]["available"])
        self.assertTrue(any("citizen_nlp" in c for c in q1["items"][0]["caveats"]))

        r2 = self.client.post("/api/resilience", json={"model_service_down": True, "disabled_roles": []})
        self.assertEqual(r2.status_code, 200)
        q2 = r2.json()["queue"]
        self.assertTrue(q2["fallback_ranker_active"])
        self.assertTrue(all(it["review_required"] for it in q2["items"]))

        self.client.post("/api/resilience", json={"model_service_down": False, "db_read_only_snapshot": True})
        q3 = self.client.get("/api/queue")
        self.assertEqual(q3.status_code, 200)
        self.assertTrue(q3.json()["degraded_db_snapshot"])
        w_fail = self.client.patch("/api/cases/WO-9155", json={"status": "closed", "actor": "coordinator"})
        self.assertEqual(w_fail.status_code, 503)

        self.client.post("/api/resilience", json={"model_service_down": False, "disabled_roles": [], "db_read_only_snapshot": False})

    def test_11_holdout_offline_validation_and_pii_redaction(self):
        res = _run_holdout_eval()
        self.assertTrue(res["all_passed"])
        self.assertIn("REDACTED_PHONE", redact_pii("Call 01712345678 immediately"))
        self.assertIn("REDACTED_EMAIL", redact_pii("Contact user@example.com"))

    def test_12_milp_crew_optimization_and_role_ablation_proof(self):
        self.client.post("/api/scenarios/reset")
        q = self.client.get("/api/queue").json()
        opt = q["crew_summary"]["optimization"]
        self.assertEqual(opt["solver"], "scipy.optimize.milp (HiGHS)")
        self.assertEqual(opt["status"], "OPTIMAL")
        self.assertEqual(opt["available_crew_capacity"], 2)
        self.assertEqual(opt["assigned_slots"], 2)
        self.assertGreaterEqual(opt["total_expected_nrw_relief_kl_day"], 50.0)

        # Verify Role 1 Page-Hinkley + Bootstrap CI, Role 2 Huber residual, Role 3 ML NLP, Role 4 Ridge attributions
        top = q["items"][0]
        self.assertEqual(top["role_scores"]["temporal_nrw"]["signals"]["ci_method"], "empirical_bootstrap_90pct_B200")
        self.assertIn("page_hinkley_stat", top["role_scores"]["temporal_nrw"]["signals"])
        self.assertIn("expected_pressure_kpa", top["role_scores"]["hydraulic_stress"]["signals"])
        self.assertIn("ridge_feature_weights", top["role_scores"]["impact_ranker"]["signals"])

        val_res = self.client.get("/api/intelligence/validation")
        self.assertEqual(val_res.status_code, 200)
        val = val_res.json()
        self.assertEqual(len(val["model_registry"]), 4)
        self.assertTrue(val["role_ablation_proof"]["all_roles_meaningful"])
        self.assertEqual(len(val["role_ablation_proof"]["roles"]), 4)
        self.assertTrue(val["offline_evaluation"]["all_holdout_passed"])
        self.assertGreaterEqual(val["offline_evaluation"]["accuracy"], 0.90)
        self.assertGreaterEqual(val["offline_evaluation"]["macro_f1"], 0.85)

    def test_13_live_banglish_and_ambiguous_mirpur_ingest(self):
        self.client.post("/api/scenarios/reset")
        payload = {
            "record_type": "citizen_report",
            "records": [
                {
                    "report_id": "CR-LIVE-BN1",
                    "ts": "2025-12-01T19:05:00Z",
                    "channel": "call_center",
                    "text": "Beribadh lane e pani kom, call 01799112233",
                    "language": "mixed",
                    "landmark": "Beribadh",
                },
                {
                    "report_id": "CR-LIVE-AMB",
                    "ts": "2025-12-01T19:06:00Z",
                    "channel": "social",
                    "text": "No water since afternoon near Mirpur area",
                    "language": "en",
                    "landmark": "Mirpur",
                },
            ],
        }
        r = self.client.post("/api/ingest/records", json=payload)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["accepted"], 2)

        q = self.client.get("/api/queue").json()
        unresolved_ids = {u["report_id"] for u in q["unresolved_reports"]}
        self.assertIn("CR-LIVE-AMB", unresolved_ids)

        gul = next(it for it in q["items"] if it["dma_id"] == "DMA-GUL-014")
        gul_reps = gul["role_scores"]["citizen_nlp"]["signals"]["reports"]
        live_rep = next((rep for rep in gul_reps if rep["report_id"] == "CR-LIVE-BN1"), None)
        self.assertIsNotNone(live_rep)
        self.assertEqual(live_rep["detected_language"], "banglish")
        self.assertGreaterEqual(live_rep["intent_confidence"], 0.5)
        self.assertNotIn("01799112233", live_rep["text"])

        # Restore clean baseline
        self.client.post("/api/scenarios/reset")

    def test_14_what_if_policy_weight_and_crew_simulator(self):
        self.client.post("/api/scenarios/reset")
        before = self.client.get("/api/queue").json()

        # Simulate heavily weighting citizen_nlp + adding 1 extra simulated night acoustic crew
        res = self.client.post(
            "/api/queue/simulate",
            json={
                "weights": {
                    "temporal_nrw": 0.15,
                    "hydraulic_stress": 0.15,
                    "citizen_nlp": 0.55,
                    "impact_ranker": 0.15,
                },
                "extra_night_crews": 1,
            },
        )
        self.assertEqual(res.status_code, 200)
        sim = res.json()
        self.assertTrue(sim["read_only_simulation"])
        self.assertEqual(sim["extra_night_crews"], 1)
        self.assertAlmostEqual(sum(sim["effective_weights"].values()), 1.0, places=2)
        self.assertEqual(sim["simulated_milp_summary"]["status"], "OPTIMAL")
        self.assertEqual(sim["simulated_milp_summary"]["available_crew_capacity"], 4)
        self.assertEqual(len(sim["items"]), 8)

        # Ensure live production queue was NOT mutated by shadow simulation
        after = self.client.get("/api/queue").json()
        self.assertEqual(
            [x["dma_id"] for x in before["items"]],
            [x["dma_id"] for x in after["items"]],
        )
        self.assertEqual(after["crew_summary"]["optimization"]["available_crew_capacity"], 2)

    def test_15_csv_text_bulk_upload_mixed_valid_and_invalid(self):
        self.client.post("/api/scenarios/reset")
        mixed_csv = (
            "dma_id,ts,metered_consumption_kl,night_flow_kl_h,inflow_kl,data_quality_flags\n"
            "DMA-BRD-005,2025-12-02T00:00:00Z,212.0,14.5,355.0,ok\n"
            "DMA-FAKE-999,2025-12-02T00:00:00Z,100.0,10.0,120.0,ok\n"
            "DMA-UTT-011,not-a-timestamp,-50.0,10.0,120.0,bad_flag\n"
        )
        res = self.client.post(
            "/api/ingest/upload",
            json={"record_type": "dma_metric", "csv_text": mixed_csv, "filename": "judge_mixed.csv"},
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total_rows"], 3)
        self.assertEqual(data["accepted"], 1)
        self.assertEqual(data["rejected"], 2)
        brd = next(it for it in data["queue"]["items"] if it["dma_id"] == "DMA-BRD-005")
        self.assertEqual(brd["pattern_type"], "physical_leak_onset")

        # Also test citizen_report CSV upload with PII redaction
        rep_csv = (
            "report_id,ts,channel,text,language,landmark,dma_id_hint,lat,lon,duplicate_of\n"
            "CR-CSV-1,2025-12-02T01:00:00Z,call_center,\"Beribadh e pani nei call 01811223344 or a@b.com\",mixed,Beribadh,,,,\n"
        )
        r2 = self.client.post(
            "/api/ingest/upload",
            json={"record_type": "citizen_report", "csv_text": rep_csv, "filename": "reports_live.csv"},
        )
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.json()["accepted"], 1)
        gul = next(it for it in r2.json()["queue"]["items"] if it["dma_id"] == "DMA-GUL-014")
        csv_rep = next(x for x in gul["role_scores"]["citizen_nlp"]["signals"]["reports"] if x["report_id"] == "CR-CSV-1")
        self.assertNotIn("01811223344", csv_rep["text"])
        self.assertNotIn("a@b.com", csv_rep["text"])
        self.assertIn("REDACTED_PHONE", csv_rep["text"])
        self.assertIn("REDACTED_EMAIL", csv_rep["text"])

        self.client.post("/api/scenarios/reset")

    def test_16_adversarial_edge_cases_and_audit_integrity(self):
        self.client.post("/api/scenarios/reset")
        # Root service index returns 200
        root = self.client.get("/")
        self.assertEqual(root.status_code, 200)
        self.assertIn("endpoints", root.json())

        # Invalid DMA, scenario, case, and empty CSV return clean 4xx (never 500)
        self.assertEqual(self.client.get("/api/dmas/DMA-NOPE-000").status_code, 404)
        self.assertEqual(self.client.post("/api/scenarios/ZZ/replay", json={"reset_first": False}).status_code, 400)
        self.assertEqual(self.client.patch("/api/cases/WO-DOES-NOT-EXIST", json={"status": "closed"}).status_code, 404)
        self.assertEqual(self.client.patch("/api/cases/WO-9155", json={"status": "hacked_status"}).status_code, 400)
        self.assertEqual(
            self.client.post("/api/ingest/upload", json={"record_type": "dma_metric", "csv_text": "   "}).status_code,
            400,
        )

        # Rapid sequential case transitions preserve owner and ordered audit history
        c = self.client.post(
            "/api/cases",
            json={
                "dma_id": "DMA-BRD-005",
                "type": "suspected_leak",
                "assignee_role": "crew_lead_night",
                "actor": "coordinator",
                "notes": "Contact 01755667788 at valve junction",
            },
        )
        self.assertEqual(c.status_code, 201 if c.status_code == 201 else 200)
        wo_id = c.json()["case"]["wo_id"]
        self.assertNotIn("01755667788", c.json()["case"]["notes"])

        for st in ("in_progress", "escalated", "closed"):
            u = self.client.patch(f"/api/cases/{wo_id}", json={"status": st, "actor": "crew_lead_night"})
            self.assertEqual(u.status_code, 200)
            self.assertEqual(u.json()["case"]["assignee_role"], "crew_lead_night")

        audit = self.client.get(f"/api/cases/{wo_id}/audit").json()
        self.assertEqual(len(audit["audit_trail"]), 4)
        self.assertEqual(audit["case"]["status"], "closed")
        self.client.post("/api/scenarios/reset")

    def test_17_self_healing_explainer_sop_and_rank_frozen(self):
        from backend.intelligence.explainer import verify_and_self_heal_advisory

        self.client.post("/api/scenarios/reset")
        # Verify /api/prioritize alias + SOP grounding + clean self-healing audit on baseline
        p = self.client.get("/api/prioritize")
        self.assertEqual(p.status_code, 200)
        q = p.json()
        self.assertEqual(q["fusion_method"], "jev_structured_local_policy")
        gul = next(it for it in q["items"] if it["dma_id"] == "DMA-GUL-014")
        self.assertEqual(gul["sop_reference"]["sop_id"], "SOP-NRW-04")
        self.assertTrue(gul["self_healing_audit"]["verified"])
        self.assertEqual(gul["self_healing_audit"]["repairs_applied"], 0)
        self.assertIsNone(gul["rank_frozen_at"])

        # Replay Scenario C and verify rank_frozen_at ("2025-12-01T14:32:00Z" -> 14:32 UTC)
        rc = self.client.post("/api/scenarios/C/replay", json={"reset_first": True}).json()
        gul_c = next(it for it in rc["queue"]["items"] if it["dma_id"] == "DMA-GUL-014")
        self.assertEqual(gul_c["rank_frozen_at"], "2025-12-01T14:32:00Z")
        self.assertIn("rank frozen 14:32 UTC", gul_c["alert_en"])

        # Adversarial fault injection into self-healing verifier: drifted metric + banned theft claim + stale high-confidence
        corrupted_en = "Illegal use proven with high confidence."
        corrupted_bn = "এলাকায় চুরি প্রমাণিত এবং আস্থা উচ্চ।"
        healed_en, healed_bn, heal_audit = verify_and_self_heal_advisory(
            corrupted_en, corrupted_bn, gul_c, gul_c["sop_reference"]
        )
        self.assertGreaterEqual(heal_audit["repairs_applied"], 5)
        self.assertNotIn("Illegal use proven", healed_en)
        self.assertNotIn("high confidence", healed_en.lower())
        self.assertIn("rank frozen 14:32 UTC", healed_en)
        self.assertNotIn("চুরি প্রমাণিত", healed_bn)
        self.assertNotIn("আস্থা উচ্চ", healed_bn)
        self.client.post("/api/scenarios/reset")

    def test_18_csv_upload_raw_invalid_ingest_and_partial_holdout(self):
        self.client.post("/api/scenarios/reset")
        data_pack = Path(__file__).resolve().parent.parent / "Data_Pack" / "samples"

        # 1) Upload raw samples/invalid_ingest.csv verbatim through POST /api/ingest/upload
        invalid_csv = (data_pack / "invalid_ingest.csv").read_text(encoding="utf-8")
        r1 = self.client.post(
            "/api/ingest/upload",
            json={"record_type": "dma_metric", "csv_text": invalid_csv, "filename": "invalid_ingest.csv"},
        )
        self.assertEqual(r1.status_code, 200)
        d1 = r1.json()
        self.assertEqual(d1["total_rows"], 6)
        self.assertEqual(d1["accepted"], 0)
        self.assertEqual(d1["rejected"], 6)
        self.assertEqual(len(d1["rejections"]), 6)

        # 2) Upload partial-column samples/holdout_injection.csv (missing metered/inflow/flags + extra column)
        holdout_csv = (data_pack / "holdout_injection.csv").read_text(encoding="utf-8")
        r2 = self.client.post(
            "/api/ingest/upload",
            json={"record_type": "dma_metric", "csv_text": holdout_csv, "filename": "holdout_injection.csv"},
        )
        self.assertEqual(r2.status_code, 200)
        d2 = r2.json()
        self.assertEqual(d2["total_rows"], 2)
        self.assertEqual(d2["accepted"], 0)
        self.assertEqual(d2["rejected"], 2)
        for rej in d2["rejections"]:
            self.assertTrue(len(rej["errors"]) >= 1)

        self.client.post("/api/scenarios/reset")

    def test_19_sequential_scenario_click_path_and_wal_persistence(self):
        # Full judge click-path: Baseline -> A -> B -> C -> D -> E -> Reset WITHOUT reset_first
        r0 = self.client.post("/api/scenarios/reset")
        self.assertEqual(r0.status_code, 200)

        for sc_id in ("A", "B", "C", "D", "E"):
            resp = self.client.post(f"/api/scenarios/{sc_id}/replay", json={"reset_first": False})
            self.assertEqual(resp.status_code, 200, f"Sequential replay failed on scenario {sc_id}")
            q = resp.json()["queue"]
            self.assertEqual(len(q["items"]), 8)
            self.assertIn(sc_id, q["active_scenarios"])

        # Confirm B conflict + C degraded survived cumulative click-through
        q_all = self.client.get("/api/queue").json()
        dhn = next(it for it in q_all["items"] if it["dma_id"] == "DMA-DHN-003")
        gul = next(it for it in q_all["items"] if it["dma_id"] == "DMA-GUL-014")
        self.assertTrue(dhn["conflict_detected"])
        self.assertTrue(gul["degraded_mode"])

        # Write a case and verify SQLite WAL persistence via an independent fresh DB connection
        created = self.client.post(
            "/api/cases",
            json={
                "dma_id": "DMA-UTT-011",
                "type": "suspected_leak",
                "assignee_role": "control_room_coordinator",
                "actor": "test_19_wal",
                "notes": "Sequential WAL persistence verification",
            },
        )
        self.assertIn(created.status_code, (200, 201))
        wo_id = created.json()["case"]["wo_id"]

        from backend.db import fetch_one

        persisted = fetch_one(
            "SELECT wo_id, status FROM work_orders WHERE wo_id = ?",
            (wo_id,),
            db_path=Path(os.environ["NRW_DB_PATH"]),
        )
        self.assertIsNotNone(persisted)
        self.assertEqual(persisted["wo_id"], wo_id)

        # Clean reset restores baseline cleanly
        r_end = self.client.post("/api/scenarios/reset")
        self.assertEqual(r_end.status_code, 200)
        self.assertEqual(r_end.json()["queue"]["active_scenarios"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
