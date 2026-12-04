import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Copy,
  Droplets,
  MapPin,
  Radio,
  RotateCcw,
  ShieldAlert,
  Users,
} from "lucide-react";
import { api } from "./api.js";
import DhakaMap from "./components/DhakaMap.jsx";
import MetricsChart from "./components/MetricsChart.jsx";
import CasePanel from "./components/CasePanel.jsx";
import ResilienceTab from "./components/ResilienceTab.jsx";
import ObservabilityTab from "./components/ObservabilityTab.jsx";
import FusionPipelineDiagram from "./components/FusionPipelineDiagram.jsx";

const TABS = [
  { id: "queue", label: "Priority Queue & Evidence" },
  { id: "map", label: "Dhaka DMA Map" },
  { id: "resilience", label: "Resilience & Chaos Lab" },
  { id: "observability", label: "Observability & Load Test" },
];

const SCENARIOS = [
  { id: "A", label: "A: Billing Spike" },
  { id: "B", label: "B: Report Flood" },
  { id: "C", label: "C: Stale Pressure" },
  { id: "BC", label: "B+C Combined" },
  { id: "D", label: "D: Heat + Leak" },
  { id: "E", label: "E: Case Closure" },
];

export default function App() {
  const [activeTab, setActiveTab] = useState("queue");
  const [operatorRole, setOperatorRole] = useState("control_room_coordinator");
  const [alertLang, setAlertLang] = useState("en");

  const [queueData, setQueueData] = useState(null);
  const [prevRanks, setPrevRanks] = useState({});
  const [selectedDmaId, setSelectedDmaId] = useState(null);
  const [dmaDetail, setDmaDetail] = useState(null);
  const [mapData, setMapData] = useState(null);
  const [health, setHealth] = useState(null);
  const [resilienceState, setResilienceState] = useState({
    model_service_down: false,
    disabled_roles: [],
    db_read_only_snapshot: false,
  });
  const [obsData, setObsData] = useState(null);

  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState(null);

  const notify = useCallback((msg, isError = false) => {
    setToast({ msg, isError });
  }, []);

  const refreshAll = useCallback(async (preferredDma = null) => {
    try {
      const [q, m, h, r, o] = await Promise.all([
        api.getQueue(),
        api.getMap(),
        api.getHealth(),
        api.getResilience(),
        api.getObservability(),
      ]);
      setQueueData(q);
      setMapData(m);
      setHealth(h);
      setResilienceState(r);
      setObsData(o);

      const targetDma = preferredDma || selectedDmaId || q.items?.[0]?.dma_id;
      if (targetDma) {
        setSelectedDmaId(targetDma);
        const det = await api.getDmaDetail(targetDma);
        setDmaDetail(det);
      }
    } catch (err) {
      notify(`Backend sync warning: ${err.message}`, true);
    }
  }, [selectedDmaId, notify]);

  useEffect(() => {
    refreshAll();
  }, []);

  const handleSelectDma = async (dmaId) => {
    setSelectedDmaId(dmaId);
    try {
      const det = await api.getDmaDetail(dmaId);
      setDmaDetail(det);
    } catch (err) {
      notify(`Could not load details for ${dmaId}: ${err.message}`, true);
    }
  };

  const handleReplay = async (scenarioId) => {
    setBusy(true);
    try {
      if (queueData?.items) {
        const snap = {};
        queueData.items.forEach((it) => { snap[it.dma_id] = it.rank; });
        setPrevRanks(snap);
      }
      const resetFirst = scenarioId !== "E";
      const res = await api.replayScenario(scenarioId, resetFirst);
      notify(res.summary);
      const focusDma =
        scenarioId === "A"
          ? "DMA-JTR-002"
          : scenarioId === "B"
          ? "DMA-DHN-003"
          : scenarioId === "C" || scenarioId === "E"
          ? "DMA-GUL-014"
          : scenarioId === "D"
          ? "DMA-MDP-007"
          : res.queue?.items?.[0]?.dma_id;
      await refreshAll(focusDma);
    } catch (err) {
      notify(`Scenario replay failed: ${err.message}`, true);
    } finally {
      setBusy(false);
    }
  };

  const handleReset = async () => {
    setBusy(true);
    try {
      setPrevRanks({});
      await api.resetBaseline();
      notify("Reset to clean Data_Pack baseline + 28-day extended synthetic history.");
      await refreshAll("DMA-MDP-007");
    } catch (err) {
      notify(`Reset failed: ${err.message}`, true);
    } finally {
      setBusy(false);
    }
  };

  const handleQuickInvalidTest = async () => {
    setBusy(true);
    try {
      const res = await api.runInvalidIngestTest();
      notify(`Validated invalid_ingest.csv: ${res.rejected_rows}/${res.total_rows} malformed rows rejected & logged (0 accepted).`);
      setActiveTab("observability");
      await refreshAll();
    } catch (err) {
      notify(`Invalid ingest test error: ${err.message}`, true);
    } finally {
      setBusy(false);
    }
  };

  const copyAlert = (text) => {
    navigator.clipboard?.writeText(text).then(() => notify("Alert text copied to clipboard."));
  };

  const selectedItem =
    queueData?.items?.find((it) => it.dma_id === selectedDmaId) || queueData?.items?.[0] || null;

  const availCrews = queueData?.crew_summary?.available_now || [];
  const activeScenarios = queueData?.active_scenarios || [];

  return (
    <div>
      <a href="#main-content" className="skip-link visually-hidden">
        Skip to main content
      </a>

      <header className="cmd-header">
        <div className="cmd-header-top">
          <div className="brand">
            <span className="brand-mark" aria-hidden="true">
              <Droplets size={20} />
            </span>
            <div>
              <h1>NRW Command</h1>
              <div className="brand-sub">
                Dhaka Utility Water Loss &amp; Leak Prioritization Workbench
              </div>
            </div>
          </div>

          <div className="status-cluster">
            <span
              className={`pill ${
                queueData?.global_ingest_status === "ok" ? "pill-header-ok" : "pill-header-warn"
              }`}
            >
              <Radio size={12} aria-hidden="true" />
              INGEST: {(queueData?.global_ingest_status || "loading").toUpperCase()}
            </span>

            {queueData?.fallback_ranker_active && (
              <span className="pill pill-critical">FALLBACK RANKER ACTIVE</span>
            )}

            <span className="pill pill-slate" style={{ background: "#1e293b", color: "#e2e8f0", borderColor: "#475569" }}>
              <Users size={12} aria-hidden="true" />
              Night Crews: {availCrews.length} Free ({availCrews.map((c) => c.crew_id).join(", ") || "None"}) |{" "}
              {(queueData?.crew_summary?.busy_now || []).length} Busy
            </span>

            <label htmlFor="role-select" className="visually-hidden">
              Operator role view
            </label>
            <select
              id="role-select"
              value={operatorRole}
              onChange={(e) => setOperatorRole(e.target.value)}
              style={{
                background: "#1e293b",
                color: "#f8fafc",
                border: "1px solid #475569",
                borderRadius: "6px",
                padding: "4px 8px",
                fontSize: "0.78rem",
              }}
            >
              <option value="control_room_coordinator">View: Control Room Coordinator</option>
              <option value="crew_lead_night">View: Night Crew Lead</option>
              <option value="nrw_analyst">View: NRW Analyst</option>
            </select>
          </div>
        </div>

        {/* One-Click Scenario Replay Strip */}
        <div className="scenario-bar" role="toolbar" aria-label="Scenario replay controls">
          <span className="scenario-label">Scenarios:</span>
          <button type="button" className="btn btn-dark" onClick={handleReset} disabled={busy}>
            <RotateCcw size={13} aria-hidden="true" />
            Baseline Reset
          </button>
          {SCENARIOS.map((sc) => {
            const isAct =
              sc.id === "BC"
                ? activeScenarios.includes("B") && activeScenarios.includes("C")
                : activeScenarios.includes(sc.id);
            return (
              <button
                key={sc.id}
                type="button"
                className={`btn btn-dark ${isAct ? "active" : ""}`}
                onClick={() => handleReplay(sc.id)}
                disabled={busy}
              >
                {sc.label}
              </button>
            );
          })}
          <button type="button" className="btn btn-dark" onClick={handleQuickInvalidTest} disabled={busy}>
            <ShieldAlert size={13} aria-hidden="true" />
            Test Invalid Ingest (6 Bad Rows)
          </button>
        </div>
      </header>

      {/* Accessible Single-Row Tablist (modern-web-guidance: focusgroup + aria-selected + border indicator) */}
      <div
        className="tablist-bar"
        role="tablist"
        aria-label="Platform views"
        {...{ focusgroup: "tablist nomemory" }}
      >
        {TABS.map((t) => {
          const isSel = activeTab === t.id;
          return (
            <button
              key={t.id}
              id={`tab-${t.id}`}
              type="button"
              role="tab"
              aria-selected={isSel ? "true" : "false"}
              {...(isSel ? { focusgroupstart: "" } : {})}
              className="tab-btn"
              onClick={() => setActiveTab(t.id)}
            >
              {t.id === "queue" && <Activity size={15} aria-hidden="true" />}
              {t.id === "map" && <MapPin size={15} aria-hidden="true" />}
              {t.id === "resilience" && <ShieldAlert size={15} aria-hidden="true" />}
              {t.id === "observability" && <CheckCircle2 size={15} aria-hidden="true" />}
              {t.label}
            </button>
          );
        })}
      </div>

      <main id="main-content" tabIndex={-1} className="main-wrap">
        {toast && (
          <div
            role={toast.isError ? "alert" : "status"}
            aria-live={toast.isError ? "assertive" : "polite"}
            className={toast.isError ? "banner-alert" : "banner-toast"}
          >
            <span>{toast.msg}</span>
            <button type="button" className="btn" onClick={() => setToast(null)}>
              Dismiss
            </button>
          </div>
        )}

        {/* TAB 1: PRIORITY QUEUE & EVIDENCE */}
        <div role="tabpanel" aria-labelledby="tab-queue" hidden={activeTab !== "queue"}>
          {queueData && (
            <div className="split-grid">
              {/* LEFT: RANKED QUEUE */}
              <div className="card">
                <div className="card-title">
                  <span>Ranked DMA Priority Queue ({queueData.items.length} DMAs)</span>
                  <span className="small-muted">Policy: {queueData.policy_version}</span>
                </div>

                <ul className="queue-list">
                  {queueData.items.map((item) => {
                    const isSel = selectedItem && selectedItem.dma_id === item.dma_id;
                    const oldRank = prevRanks[item.dma_id];
                    const rankDiff = oldRank ? oldRank - item.rank : 0;
                    return (
                      <li key={item.dma_id}>
                        <button
                          type="button"
                          className={`queue-item-btn band-${item.priority_band} ${isSel ? "selected" : ""}`}
                          onClick={() => handleSelectDma(item.dma_id)}
                        >
                          <div className="queue-top">
                            <div className="queue-title-block">
                              <span className="rank-badge">#{item.rank}</span>
                              <div style={{ minWidth: 0 }}>
                                <strong>{item.dma_id}</strong>{" "}
                                {rankDiff > 0 && (
                                  <span className="pill delta-up" title={`Moved up from #${oldRank}`}>
                                    +{rankDiff}
                                  </span>
                                )}
                                {rankDiff < 0 && (
                                  <span className="pill delta-down" title={`Moved down from #${oldRank}`}>
                                    {rankDiff}
                                  </span>
                                )}
                                <div className="small-muted">{item.dma_name}</div>
                              </div>
                            </div>
                            <div style={{ textAlign: "right", flexShrink: 0 }}>
                              <div className="score-big">{item.priority_score}</div>
                              <span className={`pill pill-${item.priority_band}`}>
                                {item.priority_band}
                              </span>
                            </div>
                          </div>

                          <div className="meta-row">
                            <span className="pill pill-slate">{item.pattern_label}</span>
                            <span
                              className={`pill ${
                                item.confidence_label === "high"
                                  ? "pill-low"
                                  : item.confidence_label === "medium"
                                  ? "pill-high"
                                  : "pill-critical"
                              }`}
                            >
                              Conf: {item.confidence_label.toUpperCase()} ({Math.round(item.confidence_score * 100)}%)
                            </span>
                            {item.degraded_mode && (
                              <span className="pill pill-degraded">
                                {item.sensor_status.toUpperCase()} ({item.staleness_minutes}m)
                              </span>
                            )}
                            {item.conflict_detected && (
                              <span className="pill pill-high">SIGNAL CONFLICT</span>
                            )}
                            {item.review_required && (
                              <span className="pill pill-critical">REVIEW REQUIRED</span>
                            )}
                          </div>

                          <div className="small-muted" style={{ marginTop: "6px" }}>
                            <strong>Crew:</strong> {item.crew_allocation.slot_label} |{" "}
                            <strong>NRW:</strong> {item.nrw_band_kl_day}
                            {item.active_case_id && (
                              <> | <strong>Case:</strong> {item.active_case_id} ({item.active_case_status})</>
                            )}
                          </div>

                          {/* Explicit 4-Role Factor Breakdown Bars */}
                          <div className="factor-bars">
                            {item.ranking_factors.map((f, i) => (
                              <div key={i} className="factor-mini">
                                <div style={{ display: "flex", justifyContent: "space-between" }}>
                                  <span>{f.name.split(" ")[0]}</span>
                                  <strong>+{f.contribution}</strong>
                                </div>
                                <div className="bar-track">
                                  <div
                                    className="bar-fill"
                                    style={{ width: `${Math.min(100, (f.contribution / 35) * 100)}%` }}
                                  />
                                </div>
                              </div>
                            ))}
                          </div>
                        </button>
                      </li>
                    );
                  })}
                </ul>
              </div>

              {/* RIGHT: DEEP INSPECTOR, BILINGUAL ALERT & CASE WORKFLOW */}
              {selectedItem && (
                <div className="card">
                  <div className="card-title">
                    <span>
                      Case Inspector: {selectedItem.dma_id} ({selectedItem.dma_name})
                    </span>
                    <div className="meta-row" style={{ marginTop: 0 }}>
                      <button
                        type="button"
                        className={`btn ${alertLang === "en" ? "btn-primary" : ""}`}
                        onClick={() => setAlertLang("en")}
                      >
                        English Brief
                      </button>
                      <button
                        type="button"
                        className={`btn ${alertLang === "bn" ? "btn-primary" : ""}`}
                        onClick={() => setAlertLang("bn")}
                      >
                        বাংলা অ্যালার্ট
                      </button>
                      <button
                        type="button"
                        className="btn"
                        onClick={() => copyAlert(alertLang === "en" ? selectedItem.alert_en : selectedItem.alert_bn)}
                        aria-label="Copy operational alert"
                      >
                        <Copy size={13} aria-hidden="true" />
                      </button>
                    </div>
                  </div>

                  {/* Live 4-Role -> Fusion Policy Signal Flow Visual */}
                  <FusionPipelineDiagram
                    item={selectedItem}
                    fallbackActive={Boolean(queueData?.fallback_ranker_active)}
                  />

                  {/* Unresolved Ambiguous Location Queue (if any) */}
                  {queueData?.unresolved_reports?.length > 0 && (
                    <div className="banner-toast" style={{ marginBottom: "10px", background: "#fef4df", borderColor: "#f2ca7d", color: "#7a4900" }}>
                      <span>
                        <strong>{queueData.unresolved_reports.length} ambiguous report(s) flagged for location review</strong> (not guessed):{" "}
                        {queueData.unresolved_reports.map((u) => `${u.report_id} ("${u.landmark || u.text.slice(0, 24)}")`).join(", ")}
                      </span>
                    </div>
                  )}

                  {/* Conflict / Degraded Alert Banner */}
                  {(selectedItem.conflict_detected || selectedItem.degraded_mode) && (
                    <div className="banner-alert" style={{ marginBottom: "10px" }}>
                      <div style={{ display: "flex", alignItems: "center", gap: "6px", fontWeight: 700 }}>
                        <AlertTriangle size={15} aria-hidden="true" />
                        Fusion Policy Caveat &amp; Uncertainty Disclosure
                      </div>
                      {selectedItem.conflict_summary && (
                        <p style={{ margin: "4px 0 0" }}>{selectedItem.conflict_summary}</p>
                      )}
                      {selectedItem.caveats.map((c, idx) => (
                        <p key={idx} style={{ margin: "4px 0 0" }}>
                          &bull; {c}
                        </p>
                      ))}
                    </div>
                  )}

                  {/* Grounded Bilingual Operational Alert */}
                  <div
                    className={`alert-box ${alertLang === "bn" ? "bn" : ""}`}
                    lang={alertLang === "bn" ? "bn" : "en"}
                  >
                    {alertLang === "en" ? selectedItem.alert_en : selectedItem.alert_bn}
                  </div>

                  {/* 4 Distinct Intelligence Roles Breakdown */}
                  <div className="roles-grid">
                    {Object.entries(selectedItem.role_scores).map(([roleKey, rData]) => (
                      <div key={roleKey} className={`role-box ${rData.available ? "" : "down"}`}>
                        <div className="queue-top">
                          <strong style={{ fontSize: "0.82rem" }}>{roleKey}</strong>
                          <span className={`pill ${rData.available ? "pill-medium" : "pill-critical"}`}>
                            {rData.available ? `${rData.score} / 100` : "DOWN"}
                          </span>
                        </div>
                        <p className="small-muted" style={{ margin: "5px 0 0" }}>
                          {rData.summary}
                        </p>
                      </div>
                    ))}
                  </div>

                  {/* Alternatives Considered & Human Boundary */}
                  <div
                    className="section-gap"
                    style={{
                      background: "#f8fafc",
                      border: "1px solid #e2e8f0",
                      borderRadius: "8px",
                      padding: "10px 12px",
                    }}
                  >
                    <div style={{ fontSize: "0.82rem", fontWeight: 700, marginBottom: "4px" }}>
                      Human Decision Required (No Auto-Dispatch)
                    </div>
                    <p className="small-muted" style={{ margin: "0 0 8px", color: "#0f172a" }}>
                      {selectedItem.human_decision_required}
                    </p>
                    <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "#475569" }}>
                      Alternatives Considered &amp; Trade-Offs:
                    </div>
                    <ul className="small-muted" style={{ margin: "4px 0 0", paddingLeft: "18px" }}>
                      {selectedItem.alternatives_considered.map((alt, i) => (
                        <li key={i}>{alt}</li>
                      ))}
                    </ul>
                  </div>

                  {/* 28-Day Extended Baseline + Observed Night Flow Chart */}
                  {dmaDetail?.metrics_history && (
                    <div className="section-gap">
                      <h3 style={{ fontSize: "0.88rem", margin: "0 0 6px" }}>
                        Temporal Baseline &amp; Recent Observations (28d Synthetic + Starter/Scenario Rows)
                      </h3>
                      <MetricsChart history={dmaDetail.metrics_history} dmaId={selectedItem.dma_id} />
                    </div>
                  )}

                  {/* Deduplicated Citizen Reports Table */}
                  {dmaDetail?.citizen_reports && dmaDetail.citizen_reports.length > 0 && (
                    <div className="section-gap">
                      <div
                        tabIndex={0}
                        role="region"
                        aria-label={`Citizen reports for ${selectedItem.dma_id}`}
                        className="table-wrapper"
                      >
                        <table className="data-table">
                          <caption>
                            Citizen Reports ({dmaDetail.citizen_reports.length} raw -&gt;{" "}
                            {dmaDetail.citizen_reports.filter((r) => !r.is_duplicate).length} unique cluster roots)
                          </caption>
                          <thead>
                            <tr>
                              <th scope="col">ID / Channel</th>
                              <th scope="col">Message (BN/EN/Banglish)</th>
                              <th scope="col">Resolution</th>
                              <th scope="col">Dedup Status</th>
                            </tr>
                          </thead>
                          <tbody>
                            {dmaDetail.citizen_reports.map((rep) => (
                              <tr key={rep.report_id}>
                                <td>
                                  <strong>{rep.report_id}</strong>
                                  <div className="small-muted">{rep.channel} | {rep.detected_language}</div>
                                </td>
                                <td lang={rep.detected_language === "bn" ? "bn" : "en"}>
                                  {rep.text}
                                  <div className="small-muted">Intent: {rep.detected_intent}</div>
                                </td>
                                <td>
                                  <code>{rep.resolution_method}</code>
                                </td>
                                <td>
                                  <span className={`pill ${rep.is_duplicate ? "pill-high" : "pill-low"}`}>
                                    {rep.is_duplicate ? `DUP -> ${rep.cluster_root_id}` : "UNIQUE ROOT"}
                                  </span>
                                  <div className="small-muted">{rep.dedup_reason}</div>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  )}

                  {/* Case Workflow & Audit Trail */}
                  <CasePanel
                    dmaId={selectedItem.dma_id}
                    workOrders={dmaDetail?.work_orders || []}
                    operatorRole={operatorRole}
                    onRefresh={() => refreshAll(selectedItem.dma_id)}
                    onNotify={notify}
                  />
                </div>
              )}
            </div>
          )}
        </div>

        {/* TAB 2: DHAKA DMA MAP */}
        <div role="tabpanel" aria-labelledby="tab-map" hidden={activeTab !== "map"}>
          <DhakaMap
            mapData={mapData}
            selectedDmaId={selectedDmaId}
            onSelectDma={(id) => {
              handleSelectDma(id);
              setActiveTab("queue");
            }}
          />
        </div>

        {/* TAB 3: RESILIENCE & CHAOS LAB */}
        <div role="tabpanel" aria-labelledby="tab-resilience" hidden={activeTab !== "resilience"}>
          <ResilienceTab
            health={health}
            resilienceState={resilienceState}
            onRefresh={() => refreshAll(selectedDmaId)}
            onNotify={notify}
          />
        </div>

        {/* TAB 4: OBSERVABILITY & LOAD TEST */}
        <div role="tabpanel" aria-labelledby="tab-observability" hidden={activeTab !== "observability"}>
          <ObservabilityTab obsData={obsData} onRefresh={() => refreshAll(selectedDmaId)} />
        </div>
      </main>
    </div>
  );
}
