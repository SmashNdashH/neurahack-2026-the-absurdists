import React, { useState } from "react";
import { ShieldAlert, RotateCcw, AlertOctagon, CheckCircle2, Upload } from "lucide-react";
import { api } from "../api.js";

const ROLES = [
  { id: "temporal_nrw", label: "Role 1: Temporal / NRW Anomaly (CUSUM + IsolationForest)" },
  { id: "hydraulic_stress", label: "Role 2: Hydraulic & Work-Order Stress" },
  { id: "citizen_nlp", label: "Role 3: Citizen Reports Multilingual NLP & Dedup" },
  { id: "impact_ranker", label: "Role 4: Impact & Critical-Site Ranker (Ridge)" },
];

// Header row each record type expects, matching the starter files in Data_Pack/samples.
const CSV_HEADERS = {
  dma_metric: "dma_id,ts,metered_consumption_kl,night_flow_kl_h,inflow_kl,data_quality_flags",
  citizen_report: "report_id,ts,channel,text,language,landmark,dma_id_hint,lat,lon,duplicate_of",
};

// Judge CSV upload: every row is schema-checked; accepted rows go into the shared database and re-rank the queue.
function CsvUpload({ busy, setBusy, onRefresh, onNotify }) {
  const [recordType, setRecordType] = useState("dma_metric");
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);

  const upload = async (e) => {
    e.preventDefault();
    if (!file) return;
    setBusy(true);
    try {
      const res = await api.uploadCsv({ record_type: recordType, csv_text: await file.text(), filename: file.name });
      setResult(res);
      onNotify(`${res.filename}: ${res.accepted} of ${res.total_rows} rows accepted, ${res.rejected} rejected. Queue re-ranked.`);
      await onRefresh();
    } catch (err) {
      onNotify(`CSV upload failed: ${err.message}`, true);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="section-gap csv-upload" onSubmit={upload} style={{ borderTop: "1px solid #e1e5ea", paddingTop: "12px" }}>
      <div className="card-title">
        <span>Upload Your Own CSV</span>
      </div>
      <p className="small-muted" style={{ marginTop: 0 }}>
        Each row is checked against the ingest schema. Accepted rows are written to the shared database and re-rank the
        queue for everyone; click <strong>Baseline Reset</strong> afterwards to remove them.
      </p>
      <div className="form-grid">
        <div className="field">
          <label htmlFor="csv-type">Record type</label>
          <select id="csv-type" value={recordType} onChange={(e) => setRecordType(e.target.value)}>
            <option value="dma_metric">DMA metrics (night flow, consumption)</option>
            <option value="citizen_report">Citizen reports</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="csv-file">CSV file</label>
          <input id="csv-file" type="file" accept=".csv,text/csv" onChange={(e) => setFile(e.target.files?.[0] || null)} />
        </div>
      </div>
      <p className="small-muted">
        Expected header: <code>{CSV_HEADERS[recordType]}</code>
      </p>
      <div style={{ display: "flex", justifyContent: "flex-end" }}>
        <button type="submit" className="btn btn-primary" disabled={busy || !file} aria-busy={busy}>
          <Upload size={14} aria-hidden="true" />
          Upload CSV
        </button>
      </div>
      {result && (
        <div className="table-wrapper" tabIndex={0} role="region" aria-label="CSV upload result" style={{ marginTop: "10px" }}>
          <table className="data-table">
            <caption>
              {result.filename}: {result.accepted} of {result.total_rows} accepted, {result.rejected} rejected
            </caption>
            {result.rejections?.length > 0 && (
              <>
                <thead>
                  <tr>
                    <th scope="col">Row</th>
                    <th scope="col">Rejection reason</th>
                  </tr>
                </thead>
                <tbody>
                  {result.rejections.map((rej, i) => (
                    <tr key={i}>
                      <td>#{rej.row}</td>
                      <td>{rej.errors.join("; ")}</td>
                    </tr>
                  ))}
                </tbody>
              </>
            )}
          </table>
        </div>
      )}
    </form>
  );
}

export default function ResilienceTab({ health, resilienceState, onRefresh, onNotify }) {
  const [invalidRes, setInvalidRes] = useState(null);
  const [customText, setCustomText] = useState("Beribadh road e panir chap onek kom, WASA line check koren");
  const [customLandmark, setCustomLandmark] = useState("Beribadh");
  const [customChannel, setCustomChannel] = useState("call_center");
  const [customOut, setCustomOut] = useState(null);
  const [busy, setBusy] = useState(false);

  const submitCustomReport = async (overrideText, overrideLandmark, overrideChannel) => {
    setBusy(true);
    try {
      const id = `RPT-LIVE-${Math.floor(1000 + Math.random() * 9000)}`;
      const res = await api.ingestCustomRecords({
        record_type: "citizen_report",
        records: [
          {
            report_id: id,
            ts: "2025-12-01T17:45:00Z",
            channel: overrideChannel || customChannel,
            text: overrideText || customText,
            language: "mixed",
            landmark: overrideLandmark !== undefined ? overrideLandmark : customLandmark,
            dma_id_hint: null,
          },
        ],
      });
      setCustomOut({ id, ...res });
      onNotify(
        res.accepted > 0
          ? `Ingested live report ${id} (no dma_id_hint supplied -> resolved by Citizen NLP gazetteer).`
          : `Rejected report ${id}: ${res.rejections?.[0]?.errors?.join("; ")}`
      );
      await onRefresh();
    } catch (err) {
      onNotify(`Custom ingest failed: ${err.message}`, true);
    } finally {
      setBusy(false);
    }
  };

  const toggleModelDown = async () => {
    setBusy(true);
    try {
      const next = !resilienceState.model_service_down;
      await api.setResilience({ model_service_down: next });
      onNotify(
        next
          ? "Simulated Primary Model Service Unavailable -> Deterministic Fallback Ranker + manual review flag active."
          : "Primary intelligence services restored."
      );
      await onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const toggleDbSnapshot = async () => {
    setBusy(true);
    try {
      const next = !resilienceState.db_read_only_snapshot;
      await api.setResilience({ db_read_only_snapshot: next });
      onNotify(
        next
          ? "Simulated DB/Cache issue -> Serving last known cached snapshot in degraded read-only mode (writes return HTTP 503 safely)."
          : "Live SQLite WAL database access restored."
      );
      await onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const toggleRole = async (roleId) => {
    setBusy(true);
    try {
      const curr = new Set(resilienceState.disabled_roles || []);
      if (curr.has(roleId)) curr.delete(roleId);
      else curr.add(roleId);
      const nextList = Array.from(curr);
      await api.setResilience({ disabled_roles: nextList });
      onNotify(
        curr.has(roleId)
          ? `Simulated '${roleId}' DOWN -> Fusion Policy re-weighted remaining active roles and surfaced explicit signal gap.`
          : `Restored '${roleId}' intelligence role.`
      );
      await onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const resetAllFaults = async () => {
    setBusy(true);
    try {
      await api.setResilience({ model_service_down: false, disabled_roles: [], db_read_only_snapshot: false });
      onNotify("All simulated resilience faults cleared.");
      await onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const runInvalidIngest = async () => {
    setBusy(true);
    try {
      const res = await api.runInvalidIngestTest();
      setInvalidRes(res);
      onNotify(`Invalid ingest test complete: ${res.rejected_rows}/${res.total_rows} malformed rows rejected and logged.`);
      await onRefresh();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="split-grid">
      <div className="card">
        <div className="card-title">
          <h2 className="card-heading">Live Resilience &amp; Fault Injection Controls (Section 10 Demo)</h2>
          <button type="button" className="btn" onClick={resetAllFaults} disabled={busy}>
            <RotateCcw size={14} aria-hidden="true" />
            Clear All Faults
          </button>
        </div>

        <p className="small-muted" style={{ marginTop: 0 }}>
          Toggle any failure condition below and switch back to the Priority Queue or observe the live component health
          matrix on the right to verify safe degradation with zero crashes and no false high certainty.
        </p>

        <div className="section-gap">
          <button
            type="button"
            className={`btn ${resilienceState.model_service_down ? "btn-danger" : ""}`}
            style={{ width: "100%", justifyContent: "space-between", padding: "10px 12px", marginBottom: "8px" }}
            onClick={toggleModelDown}
            disabled={busy}
          >
            <span>
              <ShieldAlert size={15} aria-hidden="true" style={{ verticalAlign: "middle", marginRight: "6px" }} />
              Simulate Primary Model Service Unavailable (Fallback Ranker + Manual Review)
            </span>
            <span className={`pill ${resilienceState.model_service_down ? "pill-critical" : "pill-low"}`}>
              {resilienceState.model_service_down ? "FAULT ACTIVE" : "HEALTHY"}
            </span>
          </button>

          <button
            type="button"
            className={`btn ${resilienceState.db_read_only_snapshot ? "btn-danger" : ""}`}
            style={{ width: "100%", justifyContent: "space-between", padding: "10px 12px", marginBottom: "12px" }}
            onClick={toggleDbSnapshot}
            disabled={busy}
          >
            <span>
              <AlertOctagon size={15} aria-hidden="true" style={{ verticalAlign: "middle", marginRight: "6px" }} />
              Simulate DB/Cache Outage (Degraded Read-Only Cached Snapshot)
            </span>
            <span className={`pill ${resilienceState.db_read_only_snapshot ? "pill-critical" : "pill-low"}`}>
              {resilienceState.db_read_only_snapshot ? "SNAPSHOT MODE" : "LIVE WAL DB"}
            </span>
          </button>
        </div>

        <h3 style={{ fontSize: "0.86rem", margin: "12px 0 8px" }}>Single Intelligence Role Outage (Fuse Remaining Roles)</h3>
        {ROLES.map((r) => {
          const isDown = (resilienceState.disabled_roles || []).includes(r.id);
          return (
            <button
              key={r.id}
              type="button"
              className={`btn ${isDown ? "btn-danger" : ""}`}
              style={{ width: "100%", justifyContent: "space-between", padding: "8px 12px", marginBottom: "6px" }}
              onClick={() => toggleRole(r.id)}
              disabled={busy || resilienceState.model_service_down}
            >
              <span>{r.label}</span>
              <span className={`pill ${isDown ? "pill-critical" : "pill-low"}`}>
                {isDown ? "DOWN (GAP SURFACED)" : "ONLINE"}
              </span>
            </button>
          );
        })}

        <div className="section-gap" style={{ borderTop: "1px solid #e1e5ea", paddingTop: "12px" }}>
          <div className="card-title">
            <span>Live Citizen Report Ingest Tester (Test Gazetteer &amp; Ambiguity Live)</span>
          </div>
          <p className="small-muted" style={{ marginTop: 0 }}>
            Submit any Bangla, English, or Banglish complaint with no <code>dma_id_hint</code> to watch Citizen NLP
            resolve landmarks or flag ambiguous locations (such as bare &quot;Mirpur&quot;) for review.
          </p>
          <div className="meta-row" style={{ marginBottom: "8px" }}>
            <button
              type="button"
              className="btn"
              disabled={busy}
              onClick={() => {
                setCustomText("Beribadh road e panir chap kom, 01712345678 e call den");
                setCustomLandmark("Beribadh");
                submitCustomReport("Beribadh road e panir chap kom, 01712345678 e call den", "Beribadh", "call_center");
              }}
            >
              Preset: Banglish Beribadh + PII Redact
            </button>
            <button
              type="button"
              className="btn"
              disabled={busy}
              onClick={() => {
                setCustomText("Mirpur area te pani nai");
                setCustomLandmark("Mirpur");
                submitCustomReport("Mirpur area te pani nai", "Mirpur", "social");
              }}
            >
              Preset: Ambiguous &quot;Mirpur&quot; (Flagged Review)
            </button>
          </div>
          <div className="form-grid">
            <div className="field">
              <label htmlFor="live-rep-text">Report Text</label>
              <input
                id="live-rep-text"
                type="text"
                value={customText}
                onChange={(e) => setCustomText(e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="live-rep-lm">Landmark Hint</label>
              <input
                id="live-rep-lm"
                type="text"
                value={customLandmark}
                onChange={(e) => setCustomLandmark(e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="live-rep-ch">Channel</label>
              <select
                id="live-rep-ch"
                value={customChannel}
                onChange={(e) => setCustomChannel(e.target.value)}
              >
                <option value="call_center">call_center</option>
                <option value="app">app</option>
                <option value="ward_booth">ward_booth</option>
                <option value="social">social</option>
              </select>
            </div>
          </div>
          <div style={{ marginTop: "8px", display: "flex", justifyContent: "space-between", alignItems: "center", gap: "8px" }}>
            <span className="small-muted">
              {customOut && `Last live ingest (${customOut.id}): accepted=${customOut.accepted}, rejected=${customOut.rejected}`}
            </span>
            <button type="button" className="btn btn-primary" disabled={busy} onClick={() => submitCustomReport()}>
              Ingest &amp; Re-Rank Live
            </button>
          </div>
        </div>

        <div className="section-gap" style={{ borderTop: "1px solid #e1e5ea", paddingTop: "12px" }}>
          <div className="card-title">
            <span>Invalid Ingest Rejection Proof (`samples/invalid_ingest.csv`)</span>
            <button type="button" className="btn btn-primary" onClick={runInvalidIngest} disabled={busy}>
              Run 6 Bad Rows Test
            </button>
          </div>
          {invalidRes && (
            <div className="table-wrapper" tabIndex={0} role="region" aria-label="Invalid ingest rejections">
              <table className="data-table">
                <caption>
                  Result: {invalidRes.rejected_rows}/{invalidRes.total_rows} rejected, {invalidRes.accepted_rows} accepted
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Row</th>
                    <th scope="col">DMA ID</th>
                    <th scope="col">Rejection Reason</th>
                  </tr>
                </thead>
                <tbody>
                  {invalidRes.rejections.map((rej) => (
                    <tr key={rej.row_number}>
                      <td>#{rej.row_number}</td>
                      <td><code>{rej.raw_row.dma_id || "(empty)"}</code></td>
                      <td>{rej.errors.join("; ")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <CsvUpload busy={busy} setBusy={setBusy} onRefresh={onRefresh} onNotify={onNotify} />
      </div>

      <div className="card">
        <h2 className="card-title">Live Component Health Matrix (`/health`)</h2>
        {health && (
          <>
            <div className="kpi-grid">
              <div className="kpi-box">
                <div className="kpi-lbl">Overall Status</div>
                <div className="kpi-val">{health.status.toUpperCase()}</div>
              </div>
              <div className="kpi-box">
                <div className="kpi-lbl">Policy Version</div>
                <div className="kpi-val" style={{ fontSize: "1rem" }}>{health.policy_version}</div>
              </div>
              <div className="kpi-box">
                <div className="kpi-lbl">Model Version</div>
                <div className="kpi-val" style={{ fontSize: "1rem" }}>{health.model_version}</div>
              </div>
            </div>

            <div className="table-wrapper" tabIndex={0} role="region" aria-label="Component health status">
              <table className="data-table">
                <caption>Subsystem Health Probes</caption>
                <thead>
                  <tr>
                    <th scope="col">Component</th>
                    <th scope="col">State</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(health.components || {}).map(([comp, st]) => (
                    <tr key={comp}>
                      <td><code>{comp}</code></td>
                      <td>
                        <span className={`pill ${st === "ok" ? "pill-low" : "pill-critical"}`}>
                          {st === "ok" && <CheckCircle2 size={12} aria-hidden="true" />}
                          {st}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}

        <div className="section-gap">
          <h3 style={{ fontSize: "0.88rem", margin: "0 0 6px" }}>Responsible-Design Safety Guarantees</h3>
          <ul className="small-muted" style={{ margin: 0, paddingLeft: "18px" }}>
            <li><strong>No auto-dispatch:</strong> Every recommendation requires coordinator sign-off; degraded DMAs enforce explicit human review.</li>
            <li><strong>No punitive automation:</strong> Zero valve shutoffs, zero billing mutations, and zero theft/illegal-use verdicts.</li>
            <li><strong>Safe wording:</strong> Uses <em>suspected loss</em>, <em>needs verification</em>, and <em>unusual pattern</em> everywhere.</li>
            <li><strong>PII redaction:</strong> Phone numbers, email addresses, and NIDs are scrubbed before writing structured logs.</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
