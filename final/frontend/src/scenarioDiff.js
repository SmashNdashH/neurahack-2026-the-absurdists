const CREW_LABELS = {
  recommended_dispatch: "crew recommended",
  verification_first: "hold crew, verify first",
  queued_next_shift: "queued for next shift",
  monitor_only: "monitor only",
};

const PATTERN_LABELS = {
  physical_leak_onset: "leak onset pattern",
  billing_batch_artifact: "billing batch artifact",
  report_driven_suspicion: "report-driven suspicion",
  heat_demand_surge: "heat demand surge",
  combined_leak_and_heat_surge: "leak plus heat surge",
  normal: "normal baseline",
  normalized: "back to normal",
};

const words = (s) => String(s || "").replace(/_/g, " ");

// Compares two queue snapshots and returns one entry per DMA whose rank, band, pattern or policy changed.
export function diffQueues(before = [], after = []) {
  const prev = new Map(before.map((it) => [it.dma_id, it]));
  const changes = [];
  for (const it of after) {
    const p = prev.get(it.dma_id);
    if (!p) continue;
    const notes = [];
    if (p.priority_band !== it.priority_band) notes.push(`${p.priority_band} to ${it.priority_band}`);
    if (p.pattern_type !== it.pattern_type) notes.push(PATTERN_LABELS[it.pattern_type] || words(it.pattern_type));
    if (!p.conflict_detected && it.conflict_detected) notes.push("signal conflict");
    if (p.conflict_detected && !it.conflict_detected) notes.push("conflict cleared");
    if (!p.degraded_mode && it.degraded_mode) notes.push(`${words(it.sensor_status)} feed, needs verification`);
    if (p.degraded_mode && !it.degraded_mode) notes.push("feed restored");
    const crewNow = it.crew_allocation?.status;
    if (crewNow && p.crew_allocation?.status !== crewNow) notes.push(CREW_LABELS[crewNow] || words(crewNow));
    if (it.active_case_status && p.active_case_status !== it.active_case_status) notes.push(`case ${words(it.active_case_status)}`);
    const scoreDelta = Math.round((it.priority_score - p.priority_score) * 10) / 10;
    if (p.rank !== it.rank || notes.length > 0 || Math.abs(scoreDelta) >= 5) {
      // knockOn: a one-place shift with no policy note and a small score change, usually pushed by another DMA's move.
      const knockOn = notes.length === 0 && Math.abs(scoreDelta) < 5 && Math.abs(it.rank - p.rank) === 1;
      changes.push({ dmaId: it.dma_id, from: p.rank, to: it.rank, scoreDelta, notes, knockOn });
    }
  }
  return changes.sort((a, b) => a.to - b.to);
}
