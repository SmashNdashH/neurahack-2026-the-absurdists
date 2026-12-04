import React, { useState } from "react";
import { Download, CheckCircle2, AlertTriangle, PlusCircle } from "lucide-react";
import { api } from "../api.js";

const ROLES = [
  "crew_lead_night",
  "crew_lead_day",
  "zone_engineer_mirpur",
  "meter_audit_team",
  "control_room_coordinator",
];

export default function CasePanel({ dmaId, workOrders, operatorRole, onRefresh, onNotify }) {
  const [statusMap, setStatusMap] = useState({});
  const [ownerMap, setOwnerMap] = useState({});
  const [resMap, setResMap] = useState({});
  const [notesMap, setNotesMap] = useState({});
  const [busyId, setBusyId] = useState(null);
  const [creating, setCreating] = useState(false);

  const handleTransition = async (wo) => {
    const newStatus = statusMap[wo.wo_id] || (wo.status === "open" ? "assigned" : "in_progress");
    const newOwner = ownerMap[wo.wo_id] !== undefined ? ownerMap[wo.wo_id] : wo.assignee_role || "crew_lead_night";
    setBusyId(wo.wo_id);
    try {
      await api.updateCase(wo.wo_id, {
        status: newStatus,
        assignee_role: newOwner || null,
        actor: operatorRole,
        resolution_code: newStatus === "closed" ? resMap[wo.wo_id] || "leak_repaired" : null,
        notes: notesMap[wo.wo_id] || `Updated to ${newStatus} by ${operatorRole}`,
      });
      onNotify(`Case ${wo.wo_id} transitioned to '${newStatus}' (owner: ${newOwner || "unassigned"}) and logged in audit trail.`);
      await onRefresh();
    } catch (err) {
      onNotify(`Case update blocked: ${err.message}`, true);
    } finally {
      setBusyId(null);
    }
  };

  const handleCreateCase = async () => {
    setCreating(true);
    try {
      const res = await api.createCase({
        dma_id: dmaId,
        type: "suspected_leak",
        priority_hint: "high",
        assignee_role: "crew_lead_night",
        actor: operatorRole,
        notes: `Opened human-owned investigation case for ${dmaId} via Operator Workbench`,
      });
      onNotify(`Opened new case ${res.case.wo_id} assigned to crew_lead_night.`);
      await onRefresh();
    } catch (err) {
      onNotify(`Could not create case: ${err.message}`, true);
    } finally {
      setCreating(false);
    }
  };

  const handleExportAudit = async (woId) => {
    try {
      const data = await api.getCaseAudit(woId);
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${woId}_audit.json`;
      a.click();
      URL.revokeObjectURL(url);
      onNotify(`Exported immutable audit trail for ${woId}.`);
    } catch (err) {
      onNotify(`Export failed: ${err.message}`, true);
    }
  };

  return (
    <div className="section-gap">
      <div className="card-title">
        <span>Human-Owned Case Workflow &amp; Audit Trail ({dmaId})</span>
        <button type="button" className="btn btn-primary" onClick={handleCreateCase} disabled={creating}>
          <PlusCircle size={14} aria-hidden="true" />
          {creating ? "Opening..." : "Open Investigation Case"}
        </button>
      </div>

      {(!workOrders || workOrders.length === 0) ? (
        <p className="small-muted">
          No active work orders on {dmaId}. Click "Open Investigation Case" to assign an owner and start an audit trail.
        </p>
      ) : (
        workOrders.map((wo) => (
          <div
            key={wo.wo_id}
            style={{
              border: "1px solid #cbd5e1",
              borderRadius: "8px",
              padding: "12px",
              marginBottom: "10px",
              background: "#f8fafc",
            }}
          >
            <div className="queue-top">
              <div>
                <strong>{wo.wo_id}</strong>{" "}
                <span className="pill pill-slate">{wo.type}</span>{" "}
                <span
                  className={`pill ${
                    wo.status === "closed"
                      ? "pill-low"
                      : wo.status === "escalated"
                      ? "pill-critical"
                      : "pill-high"
                  }`}
                >
                  {wo.status}
                </span>
                {wo.type === "illegal_connection_review" && (
                  <span className="pill pill-degraded" style={{ marginLeft: "6px" }}>
                    Review category only (never a verdict)
                  </span>
                )}
              </div>
              <button type="button" className="btn" onClick={() => handleExportAudit(wo.wo_id)}>
                <Download size={13} aria-hidden="true" />
                Export Audit JSON
              </button>
            </div>

            <div className="meta-row small-muted">
              <span>Owner: <strong>{wo.assignee_role || "Unassigned"}</strong></span>
              <span>| Opened: {wo.opened_at}</span>
              <span>| SLA remaining: {wo.sla_hours_remaining}h</span>
              {wo.resolution_code && <span>| Resolution: <strong>{wo.resolution_code}</strong></span>}
            </div>
            {wo.notes && <p className="small-muted" style={{ margin: "6px 0 0" }}>Notes: {wo.notes}</p>}

            {/* Lifecycle Action Controls */}
            <div className="form-grid">
              <div className="field">
                <label htmlFor={`st-${wo.wo_id}`}>Next Status</label>
                <select
                  id={`st-${wo.wo_id}`}
                  value={statusMap[wo.wo_id] || (wo.status === "open" ? "assigned" : wo.status === "assigned" ? "in_progress" : "closed")}
                  onChange={(e) => setStatusMap({ ...statusMap, [wo.wo_id]: e.target.value })}
                >
                  <option value="assigned">assigned (Assign Crew)</option>
                  <option value="in_progress">in_progress (Acknowledge / Act)</option>
                  <option value="escalated">escalated (Escalate)</option>
                  <option value="closed">closed (Resolve &amp; Close)</option>
                  <option value="open">open (Reopen)</option>
                </select>
              </div>
              <div className="field">
                <label htmlFor={`ow-${wo.wo_id}`}>Case Owner</label>
                <select
                  id={`ow-${wo.wo_id}`}
                  value={ownerMap[wo.wo_id] !== undefined ? ownerMap[wo.wo_id] : wo.assignee_role || "crew_lead_night"}
                  onChange={(e) => setOwnerMap({ ...ownerMap, [wo.wo_id]: e.target.value })}
                >
                  {ROLES.map((r) => (
                    <option key={r} value={r}>{r}</option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label htmlFor={`rs-${wo.wo_id}`}>Resolution (if closing)</label>
                <select
                  id={`rs-${wo.wo_id}`}
                  value={resMap[wo.wo_id] || "leak_repaired"}
                  onChange={(e) => setResMap({ ...resMap, [wo.wo_id]: e.target.value })}
                >
                  <option value="leak_repaired">leak_repaired</option>
                  <option value="false_positive_billing">false_positive_billing</option>
                  <option value="verified_normal">verified_normal</option>
                  <option value="escalated_field">escalated_field</option>
                </select>
              </div>
              <div className="field">
                <label htmlFor={`nt-${wo.wo_id}`}>Audit Note</label>
                <input
                  id={`nt-${wo.wo_id}`}
                  type="text"
                  placeholder="Acoustic verification update..."
                  value={notesMap[wo.wo_id] || ""}
                  onChange={(e) => setNotesMap({ ...notesMap, [wo.wo_id]: e.target.value })}
                />
              </div>
            </div>

            <div style={{ marginTop: "8px", display: "flex", justifyContent: "flex-end" }}>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => handleTransition(wo)}
                disabled={busyId === wo.wo_id}
              >
                <CheckCircle2 size={14} aria-hidden="true" />
                {busyId === wo.wo_id ? "Saving..." : "Apply Transition & Record Audit"}
              </button>
            </div>

            {/* Audit Trail Table */}
            {wo.audit && wo.audit.length > 0 && (
              <div
                tabIndex={0}
                role="region"
                aria-label={`Audit history for ${wo.wo_id}`}
                className="table-wrapper"
                style={{ marginTop: "10px", maxBlockSize: "170px" }}
              >
                <table className="data-table">
                  <caption>Immutable Case Audit History ({wo.audit.length} entries)</caption>
                  <thead>
                    <tr>
                      <th scope="col">Time (UTC)</th>
                      <th scope="col">Actor</th>
                      <th scope="col">Transition</th>
                      <th scope="col">Owner</th>
                      <th scope="col">Notes</th>
                    </tr>
                  </thead>
                  <tbody>
                    {wo.audit.map((a) => (
                      <tr key={a.id}>
                        <td>{a.ts.slice(0, 19)}Z</td>
                        <td>{a.actor}</td>
                        <td>
                          {a.from_status ? `${a.from_status} -> ` : ""}
                          <strong>{a.to_status}</strong>
                        </td>
                        <td>{a.assignee_role || "unassigned"}</td>
                        <td>{a.notes}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        ))
      )}
    </div>
  );
}
