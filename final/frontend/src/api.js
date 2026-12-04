const API_BASE = import.meta.env.VITE_API_BASE || "";

async function req(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { raw: text };
  }
  if (!res.ok) {
    // FastAPI validation errors carry a list of {loc, msg}; show the messages, not "[object Object]".
    const detail = Array.isArray(data?.detail) ? data.detail.map((d) => d.msg).join("; ") : data?.detail;
    throw new Error(detail || `HTTP ${res.status} on ${path}`);
  }
  return data;
}

export const api = {
  getHealth: () => req("/health"),
  getQueue: () => req("/api/queue"),
  getDmaDetail: (dmaId) => req(`/api/dmas/${encodeURIComponent(dmaId)}`),
  getMap: () => req("/api/map"),
  getCases: () => req("/api/cases"),
  createCase: (payload) => req("/api/cases", { method: "POST", body: JSON.stringify(payload) }),
  updateCase: (woId, payload) =>
    req(`/api/cases/${encodeURIComponent(woId)}`, { method: "PATCH", body: JSON.stringify(payload) }),
  getCaseAudit: (woId) => req(`/api/cases/${encodeURIComponent(woId)}/audit`),
  replayScenario: (scenarioId, resetFirst = false) =>
    req(`/api/scenarios/${encodeURIComponent(scenarioId)}/replay`, {
      method: "POST",
      body: JSON.stringify({ reset_first: resetFirst }),
    }),
  resetBaseline: () => req("/api/scenarios/reset", { method: "POST" }),
  runInvalidIngestTest: () => req("/api/ingest/invalid-test", { method: "POST" }),
  ingestCustomRecords: (payload) =>
    req("/api/ingest/records", { method: "POST", body: JSON.stringify(payload) }),
  getResilience: () => req("/api/resilience"),
  setResilience: (payload) =>
    req("/api/resilience", { method: "POST", body: JSON.stringify(payload) }),
  getObservability: () => req("/api/observability/summary"),
  getIntelligenceValidation: () => req("/api/intelligence/validation"),
  // Read-only: recomputes the queue and crew plan with other weights or crews, writes nothing.
  simulateQueue: (payload) => req("/api/queue/simulate", { method: "POST", body: JSON.stringify(payload) }),
  // Writes accepted rows to the shared database; Baseline Reset removes them.
  uploadCsv: (payload) => req("/api/ingest/upload", { method: "POST", body: JSON.stringify(payload) }),
  getPrometheusText: async () => {
    const res = await fetch(`${API_BASE}/metrics`);
    return res.text();
  },
};

// Fetches the immutable audit export for one case and saves it as <wo_id>_audit.json.
export async function downloadCaseAudit(woId) {
  const data = await api.getCaseAudit(woId);
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
  const link = Object.assign(document.createElement("a"), { href: url, download: `${woId}_audit.json` });
  document.body.append(link);
  link.click();
  link.remove();
  // Revoking in the same tick can cancel the download in some browsers.
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  const n = data.audit_trail?.length ?? 0;
  return `Saved ${woId}_audit.json (${n} audit ${n === 1 ? "entry" : "entries"}).`;
}
