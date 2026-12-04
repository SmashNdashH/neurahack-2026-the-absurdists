import React, { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { api } from "../api.js";

export default function ObservabilityTab({ obsData, onRefresh }) {
  const [promText, setPromText] = useState("");

  useEffect(() => {
    api.getPrometheusText().then(setPromText).catch(() => {});
  }, [obsData]);

  const m = obsData?.metrics || {};
  const loadTest = obsData?.load_test_results;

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
          <div className="kpi-lbl">Degraded DMAs</div>
          <div className="kpi-val" style={{ color: "#9333ea" }}>{m.degraded_dma_count ?? 0}</div>
        </div>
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
