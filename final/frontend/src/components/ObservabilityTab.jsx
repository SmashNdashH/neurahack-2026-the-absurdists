import React, { useEffect, useState } from "react";
import { ArrowDown, ArrowUp, RefreshCw, Cpu, ShieldCheck } from "lucide-react";
import { api } from "../api.js";

// Diverging bars: each role's largest single-DMA score swing when that role is removed.
function AblationChart({ roles }) {
  const scale = Math.max(10, ...roles.map((r) => Math.abs(r.top_affected_score_shift)));
  return (
    <div>
      <ul className="abl-chart">
        {roles.map((r) => {
          const v = r.top_affected_score_shift;
          const width = `${(Math.abs(v) / scale) * 50}%`;
          return (
            <li key={r.role_key} className="abl-row">
              <div className="abl-name">
                {r.role_label}
                <span>{Math.round(r.configured_weight * 100)}% weight</span>
              </div>
              <div className="abl-track" aria-hidden="true">
                <span className={`abl-bar ${v < 0 ? "neg" : "pos"}`} style={{ width }} />
              </div>
              <div className="abl-val">
                {v < 0 ? <ArrowDown size={14} aria-hidden="true" /> : <ArrowUp size={14} aria-hidden="true" />}
                {v > 0 ? "+" : ""}
                {v}
              </div>
              <div className="abl-meta">
                {r.top_affected_dma} moves most. Mean shift {r.mean_abs_score_delta} pts across DMAs, {r.rank_changes_count} rank
                {r.rank_changes_count === 1 ? " change" : " changes"}, Kendall tau {Number(r.kendall_tau_vs_full).toFixed(3)}.
              </div>
            </li>
          );
        })}
      </ul>
      <div className="abl-axis" aria-hidden="true">
        <span />
        <span>
          <span>Score falls without role</span>
          <span>Score rises</span>
        </span>
        <span />
      </div>
    </div>
  );
}

export default function ObservabilityTab({ obsData, onRefresh }) {
  const [promText, setPromText] = useState("");
  const [valData, setValData] = useState(null);
  const [valLoading, setValLoading] = useState(false);

  const loadValidation = () => {
    setValLoading(true);
    api
      .getIntelligenceValidation()
      .then(setValData)
      .catch(() => {})
      .finally(() => setValLoading(false));
  };

  useEffect(() => {
    api.getPrometheusText().then(setPromText).catch(() => {});
    loadValidation();
  }, [obsData]);

  const m = obsData?.metrics || {};
  const loadTest = obsData?.load_test_results;
  const milp = valData?.crew_milp_optimization;
  const ablation = valData?.role_ablation_proof;
  const offline = valData?.offline_evaluation;

  return (
    <div>
      <div className="kpi-grid">
        <div className="kpi-box">
          <div className="kpi-lbl">Uptime</div>
          <div className="kpi-val">{m.uptime_sec ?? 0}s</div>
        </div>
        <div className="kpi-box">
          <div className="kpi-lbl">Records Ingested</div>
          <div className="kpi-val">{m.ingest_accepted_total ?? 0}</div>
        </div>
        <div className="kpi-box">
          <div className="kpi-lbl">Invalid Rejected</div>
          <div className="kpi-val" style={{ color: "#dc2626" }}>{m.ingest_rejected_total ?? 0}</div>
        </div>
        <div className="kpi-box">
          <div className="kpi-lbl">Fusion Runs</div>
          <div className="kpi-val">{m.fusion_runs_total ?? 0}</div>
        </div>
        <div className="kpi-box">
          <div className="kpi-lbl">Conflicts Caught</div>
          <div className="kpi-val" style={{ color: "#d97706" }}>{m.fusion_conflicts_total ?? 0}</div>
        </div>
        <div className="kpi-box">
          <div className="kpi-lbl">Offline Macro-F1</div>
          <div className="kpi-val" style={{ color: "#0B6E75" }}>
            {offline ? `${(offline.macro_f1 * 100).toFixed(0)}%` : "..."}
          </div>
        </div>
      </div>

      {/* NEW: Meaningful AI / ML / NLP / Statistics / Optimization Validation Proof Card */}
      <div className="card" style={{ marginBottom: "14px" }}>
        <div className="card-title">
          <span style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}>
            <Cpu size={15} aria-hidden="true" />
            AI / ML / NLP / MILP Model Validation &amp; Live Role-Ablation Sensitivity Proof
          </span>
          <button type="button" className="btn" onClick={loadValidation} disabled={valLoading}>
            <RefreshCw size={13} aria-hidden="true" />
            {valLoading ? "Evaluating..." : "Re-Run Ablation Proof"}
          </button>
        </div>

        {valData ? (
          <div>
            <div className="split-grid" style={{ gap: "12px", marginBottom: "12px" }}>
              {/* Left: Live Role Ablation Sensitivity Proof */}
              <div>
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "6px" }}>
                  <h3 style={{ fontSize: "0.86rem", margin: 0 }}>
                    Live Role-Ablation Sensitivity Proof (Leave-One-Role-Out)
                  </h3>
                  <span className={`pill ${ablation?.all_roles_meaningful ? "pill-low" : "pill-high"}`}>
                    {ablation?.all_roles_meaningful ? "ALL 4 ROLES DRIVE RANK" : "CHECK ABLATION"}
                  </span>
                </div>
                <p className="small-muted" style={{ margin: "0 0 10px" }}>
                  Largest single-DMA priority score swing when each role is removed and the rest are re-fused.
                </p>
                <AblationChart roles={ablation?.roles || []} />
              </div>

              {/* Right: Offline Holdout + Starter F1 + MILP Crew Solver */}
              <div>
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "6px" }}>
                  <h3 style={{ fontSize: "0.86rem", margin: 0 }}>
                    Strictly Offline Classification Metrics (Zero Label Leakage)
                  </h3>
                  {offline && (
                    <span className="pill pill-low">
                      <ShieldCheck size={11} aria-hidden="true" style={{ marginRight: "3px" }} />
                      Acc {(offline.accuracy * 100).toFixed(0)}% | Holdout {offline.all_holdout_passed ? "2/2 PASS" : "FAIL"}
                    </span>
                  )}
                </div>
                <div className="table-wrapper" tabIndex={0} role="region" aria-label="Offline classification metrics">
                  <table className="data-table">
                    <caption>
                      {offline?.starter_rows_evaluated ?? 0} causal starter + {offline?.holdout_rows_evaluated ?? 0} holdout rows
                    </caption>
                    <thead>
                      <tr>
                        <th scope="col">Pattern Class</th>
                        <th scope="col">Precision</th>
                        <th scope="col">Recall</th>
                        <th scope="col">F1</th>
                        <th scope="col">Support</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(offline?.per_class_metrics || []).map((c) => (
                        <tr key={c.label}>
                          <td><code>{c.label}</code></td>
                          <td>{c.precision.toFixed(2)}</td>
                          <td>{c.recall.toFixed(2)}</td>
                          <td><strong>{c.f1.toFixed(2)}</strong></td>
                          <td>{c.support}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {milp && (
                  <div className="alert-box" style={{ marginTop: "8px", fontSize: "0.78rem" }}>
                    <strong>Constrained Crew Optimizer ({milp.solver}):</strong>{" "}
                    <span className="pill pill-low" style={{ marginLeft: "4px" }}>{milp.status}</span>
                    <div className="small-muted" style={{ marginTop: "4px" }}>
                      Objective: <strong>{milp.objective_value}</strong> | Assigned:{" "}
                      <strong>{milp.assigned_slots}/{milp.available_crew_capacity}</strong> shift slots | Expected NRW Relief:{" "}
                      <strong>{milp.total_expected_nrw_relief_kl_day} kL/day</strong> | Haversine Travel:{" "}
                      <strong>{milp.total_travel_km} km</strong> | Policy-Excluded DMAs: <strong>{milp.policy_excluded_dmas}</strong> | Solve:{" "}
                      <strong>{milp.solve_time_ms} ms</strong>
                    </div>
                  </div>
                )}
              </div>
            </div>

            <div className="table-wrapper" tabIndex={0} role="region" aria-label="CPU intelligence model registry">
              <table className="data-table">
                <caption>Active CPU-Only Model &amp; Algorithm Registry ({valData.model_version} / {valData.policy_version})</caption>
                <thead>
                  <tr>
                    <th scope="col">Intelligence Role</th>
                    <th scope="col">Statistical / ML / NLP / Optimization Methods</th>
                    <th scope="col">Budget</th>
                  </tr>
                </thead>
                <tbody>
                  {(valData.model_registry || []).map((reg) => (
                    <tr key={reg.role}>
                      <td><strong>{reg.title}</strong></td>
                      <td>{reg.methods}</td>
                      <td><code>{reg.runtime}</code></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ) : (
          <p className="small-muted">Loading live role-ablation proof, offline F1 matrix, and MILP crew telemetry...</p>
        )}
      </div>

      <div className="split-grid">
        <div className="card">
          <div className="card-title">
            <span>Intelligence Role &amp; API Latency Telemetry</span>
            <button type="button" className="btn" onClick={onRefresh}>
              <RefreshCw size={13} aria-hidden="true" />
              Refresh
            </button>
          </div>

          <div className="table-wrapper" tabIndex={0} role="region" aria-label="Intelligence role latencies">
            <table className="data-table">
              <caption>CPU Execution Latency per Intelligence Role (ms)</caption>
              <thead>
                <tr>
                  <th scope="col">Role</th>
                  <th scope="col">Runs</th>
                  <th scope="col">p50 (ms)</th>
                  <th scope="col">p95 (ms)</th>
                  <th scope="col">Max (ms)</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(m.intelligence_roles_ms || {}).map(([role, st]) => (
                  <tr key={role}>
                    <td><code>{role}</code></td>
                    <td>{st.count}</td>
                    <td>{st.p50_ms}</td>
                    <td><strong>{st.p95_ms}</strong></td>
                    <td>{st.max_ms}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="section-gap">
            <h3 style={{ fontSize: "0.9rem", margin: "0 0 8px" }}>Concurrency Load Test Results (`load_test/run_load_test.py`)</h3>
            {loadTest ? (
              <div className="table-wrapper" tabIndex={0} role="region" aria-label="Load test benchmark results">
                <table className="data-table">
                  <caption>Run at {loadTest.generated_at} ({loadTest.target_base_url})</caption>
                  <thead>
                    <tr>
                      <th scope="col">Path</th>
                      <th scope="col">Concurrency</th>
                      <th scope="col">RPS</th>
                      <th scope="col">p50</th>
                      <th scope="col">p95</th>
                      <th scope="col">p99</th>
                      <th scope="col">Errors</th>
                    </tr>
                  </thead>
                  <tbody>
                    {loadTest.tiers.map((t, idx) => (
                      <tr key={idx}>
                        <td><code>{t.path}</code></td>
                        <td>{t.concurrency}</td>
                        <td><strong>{t.rps}</strong></td>
                        <td>{t.p50_ms} ms</td>
                        <td>{t.p95_ms} ms</td>
                        <td>{t.p99_ms} ms</td>
                        <td>
                          <span className={`pill ${t.errors === 0 ? "pill-low" : "pill-critical"}`}>
                            {t.error_rate_pct}%
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="small-muted">
                Run <code>python load_test/run_load_test.py</code> against the live server to populate benchmark results here.
              </p>
            )}
          </div>

          <div className="section-gap">
            <h3 style={{ fontSize: "0.88rem", margin: "0 0 6px" }}>Live Prometheus `/metrics` Exposition</h3>
            <pre className="alert-box" style={{ maxHeight: "190px", overflow: "auto", fontSize: "0.73rem" }}>
              {promText || "Loading /metrics..."}
            </pre>
          </div>
        </div>

        <div className="card">
          <h2 className="card-title">Structured PII-Redacted Event &amp; Audit Logs (`/api/logs`)</h2>
          <div className="table-wrapper" tabIndex={0} role="region" aria-label="Structured operational logs" style={{ maxBlockSize: "340px" }}>
            <table className="data-table">
              <caption>Recent Ingest, Fusion, Case, and Resilience Events</caption>
              <thead>
                <tr>
                  <th scope="col">Time</th>
                  <th scope="col">Level</th>
                  <th scope="col">Component</th>
                  <th scope="col">Event &amp; Details</th>
                </tr>
              </thead>
              <tbody>
                {(obsData?.recent_logs || []).map((log, i) => (
                  <tr key={i}>
                    <td>{log.ts.slice(11, 19)}Z</td>
                    <td>
                      <span className={`pill ${log.level === "WARN" ? "pill-high" : "pill-slate"}`}>
                        {log.level}
                      </span>
                    </td>
                    <td><code>{log.component}</code></td>
                    <td>
                      <strong>{log.event}</strong>{" "}
                      <span className="small-muted">{JSON.stringify(log.details)}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="section-gap">
            <h3 style={{ fontSize: "0.88rem", margin: "0 0 6px" }}>Recent Rejected Ingest Rows</h3>
            {(obsData?.recent_rejections || []).length === 0 ? (
              <p className="small-muted">No rejected rows logged yet. Run the Invalid Ingest test to verify rejection logging.</p>
            ) : (
              <div className="table-wrapper" tabIndex={0} role="region" aria-label="Recent rejected rows" style={{ maxBlockSize: "200px" }}>
                <table className="data-table">
                  <caption>Logged Ingest Rejections</caption>
                  <thead>
                    <tr>
                      <th scope="col">Source</th>
                      <th scope="col">Row</th>
                      <th scope="col">Errors</th>
                    </tr>
                  </thead>
                  <tbody>
                    {obsData.recent_rejections.map((r) => (
                      <tr key={r.id}>
                        <td>{r.source_file}</td>
                        <td>#{r.row_number}</td>
                        <td>{r.errors.join("; ")}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
