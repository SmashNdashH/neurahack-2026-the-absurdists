import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Box,
  Check,
  CheckCircle2,
  Copy,
  Droplets,
  FileJson,
  Loader2,
  MapPin,
  Pause,
  Play,
  Radio,
  RotateCcw,
  ShieldAlert,
  SlidersHorizontal,
  Users,
  X,
} from "lucide-react";
import { api, downloadCaseAudit } from "./api.js";
import { diffQueues } from "./scenarioDiff.js";
import DhakaMap from "./components/DhakaMap.jsx";
import MetricsChart from "./components/MetricsChart.jsx";
import CasePanel from "./components/CasePanel.jsx";
import ResilienceTab from "./components/ResilienceTab.jsx";
import ObservabilityTab from "./components/ObservabilityTab.jsx";
import FusionPipelineDiagram from "./components/FusionPipelineDiagram.jsx";
import RoleEvidence from "./components/RoleEvidence.jsx";
import ScenarioDiffStrip from "./components/ScenarioDiffStrip.jsx";
import WhatIfTab from "./components/WhatIfTab.jsx";

const TABS = [
  { id: "queue", label: "Priority Queue & Evidence", Icon: Activity },
  { id: "map", label: "Dhaka DMA Map", Icon: MapPin },
  { id: "resilience", label: "Resilience & Chaos Lab", Icon: ShieldAlert },
  { id: "observability", label: "Observability & Load Test", Icon: CheckCircle2 },
  { id: "whatif", label: "What-If Simulator", Icon: SlidersHorizontal },
];
const TAB_IDS = TABS.map((t) => t.id);

const SCENARIOS = [
  { id: "A", label: "A: Billing Spike" },
  { id: "B", label: "B: Report Flood" },
  { id: "C", label: "C: Stale Pressure" },
  { id: "BC", label: "B+C Combined" },
  { id: "D", label: "D: Heat + Leak" },
  { id: "E", label: "E: Case Closure" },
];

// DMA to open after each replay so the inspector lands on the zone the scenario is about.
const SCENARIO_FOCUS = { A: "DMA-JTR-002", B: "DMA-DHN-003", C: "DMA-GUL-014", BC: "DMA-GUL-014", E: "DMA-GUL-014", D: "DMA-MDP-007" };

// Band cut-offs from the fusion policy, drawn as the warning and danger levels on every gauge.
const WARNING_LEVEL = 48;
const DANGER_LEVEL = 72;

// River gauge: water up to the score, amber above the warning level, red above danger. Decorative: score and band are text beside it.
function Gauge({ score }) {
  const s = Math.max(0.1, Math.min(100, score));
  const at = (v) => `${((v / s) * 100).toFixed(1)}%`;
  let fill = "var(--water)";
  if (s > DANGER_LEVEL) {
    fill = `linear-gradient(to right, var(--water) ${at(WARNING_LEVEL)}, var(--high) ${at(WARNING_LEVEL)} ${at(DANGER_LEVEL)}, var(--critical) ${at(DANGER_LEVEL)})`;
  } else if (s > WARNING_LEVEL) {
    fill = `linear-gradient(to right, var(--water) ${at(WARNING_LEVEL)}, var(--high) ${at(WARNING_LEVEL)})`;
  }
  return (
    <div className="gauge" aria-hidden="true">
      <span className="gauge-fill" style={{ inlineSize: `${s}%`, background: fill }} />
      <span className="gauge-mark" style={{ insetInlineStart: `${WARNING_LEVEL}%` }} />
      <span className="gauge-mark danger" style={{ insetInlineStart: `${DANGER_LEVEL}%` }} />
    </div>
  );
}

// Native focusgroup handles arrow keys on the tablist; older engines get the small fallback below.
const HAS_FOCUSGROUP = Object.hasOwn(HTMLElement.prototype, "focusGroup");

// Clipboard write with a last-resort fallback for plain-http LAN addresses, where navigator.clipboard is missing.
async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const previousFocus = document.activeElement;
    const field = Object.assign(document.createElement("textarea"), { value: text });
    field.setAttribute("readonly", "");
    field.style.cssText = "position:fixed;inset-block-start:0;opacity:0";
    document.body.append(field);
    field.select();
    try {
      return document.execCommand("copy");
    } finally {
      field.remove();
      previousFocus?.focus({ preventScroll: true });
    }
  }
}

// Screen reader announcement: ariaNotify where supported, otherwise the pre-rendered live region.
function announce(text, isError, liveRegion) {
  if (typeof document.ariaNotify === "function") {
    try {
      document.ariaNotify(text, { priority: isError ? "high" : "normal" });
    } catch {
      document.ariaNotify(text);
    }
    return;
  }
  if (!liveRegion) return;
  liveRegion.textContent = "";
  requestAnimationFrame(() => {
    liveRegion.textContent = text;
  });
}

export default function App() {
  const [activeTab, setActiveTab] = useState(() => {
    const fromHash = window.location.hash.slice(1);
    return TAB_IDS.includes(fromHash) ? fromHash : "queue";
  });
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
  const [loadError, setLoadError] = useState(null);

  const [busyAction, setBusyAction] = useState(null);
  const busy = busyAction !== null;
  const [toast, setToast] = useState(null);
  const [scenarioDiff, setScenarioDiff] = useState(null);
  const [copyStatus, setCopyStatus] = useState(null);
  const [motionPaused, setMotionPaused] = useState(false);

  const toastRef = useRef(null);
  const liveRef = useRef(null);
  const toastTriggerRef = useRef(null);
  const copyTimerRef = useRef(null);
  const lastCopyMsgRef = useRef("");

  const notify = useCallback((msg, isError = false) => {
    toastTriggerRef.current = document.activeElement;
    setToast({ msg, isError, id: Date.now() });
    announce(msg, isError, liveRef.current);
  }, []);

  // Show each new toast in the top layer (a manual popover never light-dismisses).
  useEffect(() => {
    const el = toastRef.current;
    if (!toast || !el) return;
    try {
      el.showPopover?.();
    } catch {
      // Already open or popover unsupported: it still renders as a fixed element.
    }
  }, [toast]);

  // Confirmations close after 6s unless hovered or focused; errors stay until dismissed.
  useEffect(() => {
    if (!toast || toast.isError) return undefined;
    let timer;
    const tick = () => {
      if (toastRef.current?.matches(":hover, :focus-within")) timer = setTimeout(tick, 1500);
      else setToast(null);
    };
    timer = setTimeout(tick, 6000);
    return () => clearTimeout(timer);
  }, [toast]);

  const dismissToast = () => {
    const hadFocus = toastRef.current?.contains(document.activeElement);
    setToast(null);
    if (hadFocus && toastTriggerRef.current?.isConnected) toastTriggerRef.current.focus({ preventScroll: true });
  };

  // Keep the open view in the URL so a refresh mid-demo returns to the same tab.
  useEffect(() => {
    window.history.replaceState(null, "", `#${activeTab}`);
  }, [activeTab]);

  // A typed or linked hash (#map, #observability) opens that tab without a reload.
  useEffect(() => {
    const onHash = () => {
      const id = window.location.hash.slice(1);
      if (TAB_IDS.includes(id)) setActiveTab(id);
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => () => clearTimeout(copyTimerRef.current), []);

  const refreshAll = useCallback(
    async (preferredDma = null) => {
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
        setLoadError(null);

        const targetDma = preferredDma || selectedDmaId || q.items?.[0]?.dma_id;
        if (targetDma) {
          setSelectedDmaId(targetDma);
          setDmaDetail(await api.getDmaDetail(targetDma));
        }
        return q;
      } catch (err) {
        setLoadError(err.message);
        notify(`Backend sync warning: ${err.message}`, true);
        return null;
      }
    },
    [selectedDmaId, notify]
  );

  useEffect(() => {
    refreshAll();
  }, []);

  const handleSelectDma = async (dmaId) => {
    setSelectedDmaId(dmaId);
    try {
      setDmaDetail(await api.getDmaDetail(dmaId));
    } catch (err) {
      notify(`Could not load details for ${dmaId}: ${err.message}`, true);
    }
  };

  const openDmaInQueue = (dmaId) => {
    handleSelectDma(dmaId);
    setActiveTab("queue");
  };

  const handleReplay = async (sc) => {
    const before = queueData?.items || [];
    setBusyAction(sc.id);
    try {
      if (before.length) setPrevRanks(Object.fromEntries(before.map((it) => [it.dma_id, it.rank])));
      const res = await api.replayScenario(sc.id, sc.id !== "E");
      notify(res.summary);
      const q = await refreshAll(SCENARIO_FOCUS[sc.id] || res.queue?.items?.[0]?.dma_id);
      if (q) setScenarioDiff({ label: `Scenario ${sc.label}`, changes: diffQueues(before, q.items) });
    } catch (err) {
      notify(`Scenario replay failed: ${err.message}`, true);
    } finally {
      setBusyAction(null);
    }
  };

  const handleReset = async () => {
    const before = queueData?.items || [];
    setBusyAction("reset");
    try {
      setPrevRanks({});
      await api.resetBaseline();
      notify("Reset to clean Data_Pack baseline + 28-day extended synthetic history.");
      const q = await refreshAll("DMA-MDP-007");
      if (q) setScenarioDiff({ label: "Baseline reset", changes: diffQueues(before, q.items) });
    } catch (err) {
      notify(`Reset failed: ${err.message}`, true);
    } finally {
      setBusyAction(null);
    }
  };

  const handleQuickInvalidTest = async () => {
    setBusyAction("invalid");
    try {
      const res = await api.runInvalidIngestTest();
      notify(`Validated invalid_ingest.csv: ${res.rejected_rows}/${res.total_rows} malformed rows rejected & logged (0 accepted).`);
      setActiveTab("observability");
      await refreshAll();
    } catch (err) {
      notify(`Invalid ingest test error: ${err.message}`, true);
    } finally {
      setBusyAction(null);
    }
  };

  const selectedItem =
    queueData?.items?.find((it) => it.dma_id === selectedDmaId) || queueData?.items?.[0] || null;

  const copyBrief = async () => {
    if (!selectedItem) return;
    const ok = await copyText(alertLang === "en" ? selectedItem.alert_en : selectedItem.alert_bn);
    let msg = ok ? "Copied" : "Copy failed";
    // A trailing no-break space makes a repeated message count as new, so VoiceOver reads it again.
    if (msg === lastCopyMsgRef.current) msg += " ";
    lastCopyMsgRef.current = msg;
    clearTimeout(copyTimerRef.current);
    setCopyStatus({ ok, msg });
    copyTimerRef.current = setTimeout(() => setCopyStatus(null), 2000);
  };

  const exportActiveAudit = async () => {
    const woId = selectedItem?.active_case_id;
    if (!woId) return;
    try {
      notify(await downloadCaseAudit(woId));
    } catch (err) {
      notify(`Audit export failed for ${woId}: ${err.message}`, true);
    }
  };

  // Roving focus fallback for engines without focusgroup: arrows move focus, Enter or Space selects.
  const onTabKeyDown = (e) => {
    if (HAS_FOCUSGROUP) return;
    const tabs = [...e.currentTarget.querySelectorAll('[role="tab"]')];
    const i = tabs.indexOf(document.activeElement);
    const next = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[e.key];
    if (i < 0 || next === undefined) return;
    e.preventDefault();
    tabs[(next + tabs.length) % tabs.length].focus();
  };

  const availCrews = queueData?.crew_summary?.available_now || [];
  const activeScenarios = queueData?.active_scenarios || [];

  return (
    <div data-motion={motionPaused ? "paused" : "playing"}>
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
              <div className="brand-sub">Dhaka Utility Water Loss &amp; Leak Prioritization Workbench</div>
            </div>
          </div>

          <div className="status-cluster">
            <span className={`pill ${queueData?.global_ingest_status === "ok" ? "pill-header-ok" : "pill-header-warn"}`}>
              <Radio size={12} aria-hidden="true" />
              INGEST: {(queueData?.global_ingest_status || "loading").toUpperCase()}
            </span>

            {queueData?.fallback_ranker_active && <span className="pill pill-critical">FALLBACK RANKER ACTIVE</span>}

            <span className="pill pill-header-neutral">
              <Users size={12} aria-hidden="true" />
              Night Crews: {availCrews.length} Free ({availCrews.map((c) => c.crew_id).join(", ") || "None"}) |{" "}
              {(queueData?.crew_summary?.busy_now || []).length} Busy
            </span>

            <label htmlFor="role-select" className="visually-hidden">
              Operator role view
            </label>
            <select
              id="role-select"
              className="role-select"
              value={operatorRole}
              onChange={(e) => setOperatorRole(e.target.value)}
            >
              <option value="control_room_coordinator">View: Control Room Coordinator</option>
              <option value="crew_lead_night">View: Night Crew Lead</option>
              <option value="nrw_analyst">View: NRW Analyst</option>
            </select>

            <a className="btn btn-dark" href="/digital-twin.html" title="Open the 3D Dhaka Digital Twin landing page">
              <Box size={14} aria-hidden="true" />
              3D Digital Twin
            </a>
          </div>
        </div>

        {/* One-click scenario replay strip */}
        <div className="scenario-bar" role="toolbar" aria-label="Scenario replay controls">
          <span className="scenario-label">Scenarios:</span>
          <button type="button" className="btn btn-dark" onClick={handleReset} disabled={busy} aria-busy={busyAction === "reset"}>
            {busyAction === "reset" ? (
              <Loader2 size={13} className="spin" aria-hidden="true" />
            ) : (
              <RotateCcw size={13} aria-hidden="true" />
            )}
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
                aria-pressed={isAct}
                aria-busy={busyAction === sc.id}
                onClick={() => handleReplay(sc)}
                disabled={busy}
              >
                {busyAction === sc.id && <Loader2 size={13} className="spin" aria-hidden="true" />}
                {sc.label}
              </button>
            );
          })}
          <button
            type="button"
            className="btn btn-dark"
            onClick={handleQuickInvalidTest}
            disabled={busy}
            aria-busy={busyAction === "invalid"}
          >
            {busyAction === "invalid" ? (
              <Loader2 size={13} className="spin" aria-hidden="true" />
            ) : (
              <ShieldAlert size={13} aria-hidden="true" />
            )}
            Test Invalid Ingest (6 Bad Rows)
          </button>
        </div>
      </header>

      <div className="tablist-bar">
        <div
          className="tablist"
          role="tablist"
          aria-label="Platform views"
          onKeyDown={onTabKeyDown}
          {...{ focusgroup: "tablist nomemory" }}
        >
          {TABS.map(({ id, label, Icon }) => {
            const isSel = activeTab === id;
            return (
              <button
                key={id}
                id={`tab-${id}`}
                type="button"
                role="tab"
                aria-selected={isSel ? "true" : "false"}
                tabIndex={HAS_FOCUSGROUP ? undefined : isSel ? 0 : -1}
                {...(isSel ? { focusgroupstart: "" } : {})}
                className="tab-btn"
                onClick={() => setActiveTab(id)}
              >
                <Icon size={15} aria-hidden="true" />
                {label}
              </button>
            );
          })}
        </div>
        <button type="button" className="btn motion-toggle" onClick={() => setMotionPaused((p) => !p)}>
          {motionPaused ? <Play size={13} aria-hidden="true" /> : <Pause size={13} aria-hidden="true" />}
          {motionPaused ? "Play motion" : "Pause motion"}
        </button>
      </div>

      <main id="main-content" tabIndex={-1} className="main-wrap">
        <ScenarioDiffStrip
          diff={scenarioDiff}
          selectedDmaId={selectedDmaId}
          onSelect={openDmaInQueue}
          onDismiss={() => setScenarioDiff(null)}
        />

        {/* TAB 1: PRIORITY QUEUE & EVIDENCE */}
        <div role="tabpanel" aria-labelledby="tab-queue" hidden={activeTab !== "queue"}>
          {!queueData && (
            <div className="card empty-state">
              {loadError ? (
                <>
                  <p>
                    <strong>Cannot reach the NRW Command backend.</strong>
                  </p>
                  <p className="small-muted">
                    The request failed with <code>{loadError}</code>. Check that the backend is running on port 8000, then
                    retry.
                  </p>
                  <button type="button" className="btn btn-primary" onClick={() => refreshAll()}>
                    <RotateCcw size={13} aria-hidden="true" />
                    Retry connection
                  </button>
                </>
              ) : (
                <p className="small-muted" style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}>
                  <Loader2 size={14} className="spin" aria-hidden="true" />
                  Loading the ranked DMA queue...
                </p>
              )}
            </div>
          )}

          {queueData && (
            <div className="split-grid">
              {/* LEFT: RANKED QUEUE */}
              <div className="card">
                <div className="card-title">
                  <h2 className="card-heading">Ranked DMA Priority Queue ({queueData.items.length} DMAs)</h2>
                  <span className="gauge-key">
                    <span>Warning {WARNING_LEVEL}</span>
                    <span className="danger">Danger {DANGER_LEVEL}</span>
                  </span>
                </div>
                <p className="small-muted" style={{ margin: "-6px 0 10px" }}>
                  Policy: {queueData.policy_version}
                </p>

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
                          aria-current={isSel ? "true" : undefined}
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
                              <span className={`pill pill-${item.priority_band}`}>{item.priority_band}</span>
                            </div>
                          </div>

                          <Gauge score={item.priority_score} />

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
                            {item.conflict_detected && <span className="pill pill-high">SIGNAL CONFLICT</span>}
                            {item.review_required && <span className="pill pill-critical">REVIEW REQUIRED</span>}
                          </div>

                          <div className="small-muted" style={{ marginTop: "6px" }}>
                            <strong>Crew:</strong> {item.crew_allocation.slot_label} | <strong>NRW:</strong>{" "}
                            {item.nrw_band_kl_day}
                            {item.active_case_id && (
                              <>
                                {" "}
                                | <strong>Case:</strong> {item.active_case_id} ({item.active_case_status})
                              </>
                            )}
                          </div>

                          {/* 4-role factor breakdown bars */}
                          <div className="factor-bars">
                            {item.ranking_factors.map((f, i) => (
                              <div key={i} className="factor-mini">
                                <div style={{ display: "flex", justifyContent: "space-between" }}>
                                  <span>{f.name.split(" ")[0]}</span>
                                  <strong>+{f.contribution}</strong>
                                </div>
                                <div className="bar-track">
                                  <div className="bar-fill" style={{ width: `${Math.min(100, (f.contribution / 35) * 100)}%` }} />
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

              {/* RIGHT: INSPECTOR, BILINGUAL BRIEF & CASE WORKFLOW */}
              {selectedItem && (
                <div className="card inspector">
                  <div className="card-title">
                    <h2 className="card-heading">
                      Case Inspector: {selectedItem.dma_id} ({selectedItem.dma_name})
                    </h2>
                    <div className="meta-row" style={{ marginTop: 0 }}>
                      <button
                        type="button"
                        className={`btn ${alertLang === "en" ? "btn-primary" : ""}`}
                        aria-pressed={alertLang === "en"}
                        onClick={() => setAlertLang("en")}
                      >
                        English Brief
                      </button>
                      <button
                        type="button"
                        lang="bn"
                        className={`btn ${alertLang === "bn" ? "btn-primary" : ""}`}
                        aria-pressed={alertLang === "bn"}
                        onClick={() => setAlertLang("bn")}
                      >
                        বাংলা অ্যালার্ট
                      </button>
                      <span className="copy-wrap">
                        <button type="button" className="btn" onClick={copyBrief}>
                          {copyStatus?.ok ? <Check size={13} aria-hidden="true" /> : <Copy size={13} aria-hidden="true" />}
                          Copy brief
                        </button>
                        <span role="status" className={`copy-status ${copyStatus && !copyStatus.ok ? "failed" : ""}`}>
                          {copyStatus?.msg || ""}
                        </span>
                      </span>
                      {selectedItem.active_case_id && (
                        <button type="button" className="btn" onClick={exportActiveAudit}>
                          <FileJson size={13} aria-hidden="true" />
                          Audit JSON ({selectedItem.active_case_id})
                        </button>
                      )}
                    </div>
                  </div>

                  {/* Live 4-role to fusion policy signal flow */}
                  <FusionPipelineDiagram item={selectedItem} fallbackActive={Boolean(queueData?.fallback_ranker_active)} />

                  {/* Unresolved ambiguous locations (flagged, never guessed) */}
                  {queueData?.unresolved_reports?.length > 0 && (
                    <div
                      className="banner-toast"
                      style={{ marginBottom: "10px", background: "#fdf1dc", borderColor: "#ecc27a", color: "#6f4100" }}
                    >
                      <span>
                        <strong>{queueData.unresolved_reports.length} ambiguous report(s) flagged for location review</strong>{" "}
                        (not guessed):{" "}
                        {queueData.unresolved_reports
                          .map((u) => `${u.report_id} ("${u.landmark || u.text.slice(0, 24)}")`)
                          .join(", ")}
                      </span>
                    </div>
                  )}

                  {/* Conflict / degraded disclosure */}
                  {(selectedItem.conflict_detected || selectedItem.degraded_mode) && (
                    <div className="banner-alert" style={{ marginBottom: "10px" }}>
                      <div style={{ display: "flex", alignItems: "center", gap: "6px", fontWeight: 700 }}>
                        <AlertTriangle size={15} aria-hidden="true" />
                        Fusion Policy Caveat &amp; Uncertainty Disclosure
                      </div>
                      {selectedItem.conflict_summary && <p style={{ margin: "4px 0 0" }}>{selectedItem.conflict_summary}</p>}
                      {selectedItem.caveats.map((c, idx) => (
                        <p key={idx} style={{ margin: "4px 0 0" }}>
                          &bull; {c}
                        </p>
                      ))}
                    </div>
                  )}

                  {/* Grounded bilingual operational brief */}
                  <div className={`alert-box ${alertLang === "bn" ? "bn" : ""}`} lang={alertLang === "bn" ? "bn" : "en"}>
                    {alertLang === "en" ? selectedItem.alert_en : selectedItem.alert_bn}
                  </div>

                  {/* SOP grounding + post-generation self-healing read-back verifier */}
                  {(selectedItem.sop_reference || selectedItem.self_healing_audit || selectedItem.rank_frozen_at) && (
                    <div className="meta-row" style={{ marginTop: "6px", marginBottom: "10px" }}>
                      {selectedItem.sop_reference && (
                        <span className="pill pill-slate" title={selectedItem.sop_reference.guidance}>
                          {selectedItem.sop_reference.sop_id}: {selectedItem.sop_reference.title}
                        </span>
                      )}
                      {selectedItem.self_healing_audit?.verified && (
                        <span className="pill pill-low">
                          Advisory checks: {(selectedItem.self_healing_audit.checks_passed || []).length}/3 (
                          {selectedItem.self_healing_audit.repairs_applied || 0} repairs)
                        </span>
                      )}
                      {selectedItem.rank_frozen_at && (
                        <span className="pill pill-degraded">
                          Pressure last live: {String(selectedItem.rank_frozen_at).slice(11, 16)} UTC
                        </span>
                      )}
                    </div>
                  )}

                  {/* Per-role model evidence */}
                  <RoleEvidence item={selectedItem} />

                  {/* Alternatives considered & human boundary */}
                  <div
                    className="section-gap"
                    style={{
                      background: "#f5f6f8",
                      borderLeft: "3px solid #1b5fae",
                      padding: "10px 12px",
                    }}
                  >
                    <div style={{ fontSize: "0.82rem", fontWeight: 700, marginBottom: "4px" }}>
                      Human Decision Required (No Auto-Dispatch)
                    </div>
                    <p className="small-muted" style={{ margin: "0 0 8px", color: "#0b1b2c" }}>
                      {selectedItem.human_decision_required}
                    </p>
                    <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "#46596d" }}>
                      Alternatives Considered &amp; Trade-Offs:
                    </div>
                    <ul className="small-muted" style={{ margin: "4px 0 0", paddingLeft: "18px" }}>
                      {selectedItem.alternatives_considered.map((alt, i) => (
                        <li key={i}>{alt}</li>
                      ))}
                    </ul>
                  </div>

                  {/* 28-day baseline + observed night flow */}
                  {dmaDetail?.metrics_history && (
                    <div className="section-gap">
                      <h3 style={{ fontSize: "0.88rem", margin: "0 0 6px" }}>
                        Temporal Baseline &amp; Recent Observations (28d Synthetic + Starter/Scenario Rows)
                      </h3>
                      <MetricsChart history={dmaDetail.metrics_history} dmaId={selectedItem.dma_id} />
                    </div>
                  )}

                  {/* Deduplicated citizen reports */}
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
                                  <div className="small-muted">
                                    {rep.channel} | {rep.detected_language}
                                  </div>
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

                  {/* Case workflow & audit trail */}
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
            queue={queueData}
            selectedDmaId={selectedDmaId}
            motionPaused={motionPaused}
            onSelectDma={openDmaInQueue}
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
        <div role="tabpanel" aria-labelledby="tab-whatif" hidden={activeTab !== "whatif"}>
          {activeTab === "whatif" && <WhatIfTab onSelectDma={openDmaInQueue} />}
        </div>

        <div role="tabpanel" aria-labelledby="tab-observability" hidden={activeTab !== "observability"}>
          <ObservabilityTab obsData={obsData} onRefresh={() => refreshAll(selectedDmaId)} />
        </div>
      </main>

      {/* Notifications: one named region; the live region is the fallback when ariaNotify is unavailable */}
      <div role="region" aria-label="Notifications">
        <p className="visually-hidden">Screen reader announcements</p>
        <div ref={liveRef} aria-live="polite" className="visually-hidden" />
        {toast && (
          <div key={toast.id} ref={toastRef} popover="manual" className={`toast ${toast.isError ? "toast-error" : ""}`}>
            {toast.isError ? <AlertTriangle size={16} aria-hidden="true" /> : <CheckCircle2 size={16} aria-hidden="true" />}
            <span>{toast.msg}</span>
            <button type="button" className="toast-close" onClick={dismissToast} aria-label="Dismiss notification">
              <X size={14} aria-hidden="true" />
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
