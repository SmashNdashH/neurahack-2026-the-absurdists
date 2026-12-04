import React from "react";

// Same labels the fusion policy and ablation proof use, so every view names a role the same way.
const ROLES = [
  { key: "temporal_nrw", label: "Temporal NRW Drift" },
  { key: "hydraulic_stress", label: "Hydraulic & SLA Stress" },
  { key: "citizen_nlp", label: "Citizen Report Cluster" },
  { key: "impact_ranker", label: "Impact & Critical Sites" },
];

const FACTORS = [
  { key: "nrw_excess_norm", label: "NRW excess", color: "#0b6e75" },
  { key: "population_norm", label: "Population", color: "#3f9aa1" },
  { key: "sla_urgency_norm", label: "SLA urgency", color: "#86c3c8" },
  { key: "critical_site_norm", label: "Critical sites", color: "#b86e00" },
  { key: "intercept", label: "Base", color: "#9fb3bd" },
];

const fmt = (v, digits = 1) => (v === null || v === undefined || Number.isNaN(Number(v)) ? null : Number(v).toFixed(digits));
const signed = (v, digits = 1) => {
  const s = fmt(v, digits);
  return s !== null && Number(v) > 0 ? `+${s}` : s;
};

function temporalRows(s) {
  return [
    s.latest_night_flow_kl_h != null && [
      "Night flow vs seasonal expected",
      `${fmt(s.latest_night_flow_kl_h)} vs ${fmt(s.seasonal_expected_night_flow_kl_h)} kL/h (${signed(s.night_flow_uplift_pct)}%)`,
    ],
    [
      "Change onset (Page-Hinkley)",
      s.change_point_ts
        ? `${s.change_point_ts.slice(0, 10)}, PH ${fmt(s.page_hinkley_stat)}, CUSUM ${fmt(s.cusum_night_flow)}`
        : "No change point detected",
    ],
    s.nrw_excess_low_kl_day != null && [
      "Excess loss, bootstrap 90% CI",
      `${fmt(s.nrw_excess_low_kl_day)} to ${fmt(s.nrw_excess_high_kl_day)} kL/day (sd ${fmt(s.bootstrap_std_kl_day)})`,
    ],
    s.iforest_anomaly_score != null && ["IsolationForest score", fmt(s.iforest_anomaly_score, 2)],
  ];
}

function hydraulicRows(s) {
  const wo = s.primary_work_order;
  return [
    s.min_pressure_kpa != null && [
      "Pressure vs Huber expected",
      `${fmt(s.min_pressure_kpa, 0)} vs ${fmt(s.expected_pressure_kpa, 0)} kPa (${signed(s.pressure_demand_residual_kpa)}${
        s.pressure_demand_anomaly ? ", unusual" : ""
      })`,
    ],
    s.sensor_status && ["Sensor feed", `${s.sensor_id || "Sensor"} ${s.sensor_status}, ${s.staleness_minutes ?? 0} min stale`],
    wo && ["Open work order", `${wo.wo_id} ${wo.status}, ${fmt(s.min_sla_hours_remaining, 0)}h SLA left`],
  ];
}

function citizenRows(s) {
  const hasReports = Number(s.raw_report_count) > 0;
  return [
    [
      "Reports",
      hasReports
        ? `${s.raw_report_count} raw, ${s.unique_cluster_count} unique${s.duplicate_count ? `, ${s.duplicate_count} merged` : ""}`
        : "No citizen reports in window",
    ],
    hasReports && s.mean_intent_confidence != null && [
      "Intent confidence (LogReg)",
      `${Math.round(s.mean_intent_confidence * 100)}% mean`,
    ],
    hasReports && s.cluster_cohesion_score != null && ["Cluster cohesion (cosine)", fmt(s.cluster_cohesion_score, 2)],
    hasReports && s.channels && [
      "Channels",
      Object.entries(s.channels)
        .map(([ch, count]) => `${ch.replace(/_/g, " ")} ${count}`)
        .join(", "),
    ],
    s.is_burst && ["Burst", `Report burst, ${Math.round((s.social_share || 0) * 100)}% social`],
  ];
}

function impactRows(s, item) {
  const crew = item.crew_allocation || {};
  return [
    s.nrw_band_kl_day && ["NRW band", s.nrw_band_kl_day],
    s.critical_sites_text && ["Critical sites", s.critical_sites_text],
    crew.assigned_crew_id && [
      "Crew plan (MILP)",
      `${crew.assigned_crew_id}, ${fmt(crew.travel_km, 2)} km, utility ${fmt(crew.milp_utility)}`,
    ],
  ];
}

function Attribution({ contributions }) {
  const parts = FACTORS.map((f) => ({ ...f, value: Number(contributions?.[f.key] || 0) })).filter((f) => f.value > 0);
  const total = parts.reduce((sum, f) => sum + f.value, 0);
  if (!total) return null;
  return (
    <div>
      <div className="attr-bar" aria-hidden="true">
        {parts.map((f) => (
          <span key={f.key} style={{ width: `${(f.value / total) * 100}%`, background: f.color }} />
        ))}
      </div>
      <div className="attr-key">
        {parts.map((f) => (
          <span key={f.key}>
            <i className="swatch" style={{ background: f.color }} aria-hidden="true" />
            {f.label} {f.value.toFixed(1)}
          </span>
        ))}
      </div>
    </div>
  );
}

const ROW_BUILDERS = {
  temporal_nrw: temporalRows,
  hydraulic_stress: hydraulicRows,
  citizen_nlp: citizenRows,
  impact_ranker: impactRows,
};

export default function RoleEvidence({ item }) {
  return (
    <div className="roles-grid">
      {ROLES.map(({ key, label }) => {
        const role = item.role_scores?.[key];
        if (!role) return null;
        const signals = role.signals || {};
        const hasSignals = role.available && Object.keys(signals).length > 0;
        const rows = hasSignals ? ROW_BUILDERS[key](signals, item).filter(Boolean) : [];
        return (
          <section key={key} className={`role-box ${role.available ? "" : "down"}`} aria-label={`${label} evidence`}>
            <div className="role-head">
              <strong>{label}</strong>
              <span className={`pill ${role.available ? "pill-medium" : "pill-critical"}`}>
                {role.available ? `${role.score} / 100` : "DOWN"}
              </span>
            </div>
            {role.available && (
              <div className="role-meter" aria-hidden="true">
                <span style={{ width: `${Math.max(0, Math.min(100, role.score))}%` }} />
              </div>
            )}
            {rows.length > 0 ? (
              <dl className="sig-list">
                {rows.map(([term, value]) => (
                  <div key={term}>
                    <dt>{term}</dt>
                    <dd>{value}</dd>
                  </div>
                ))}
              </dl>
            ) : (
              <p className="small-muted" style={{ margin: "6px 0 0" }}>
                {role.summary}
              </p>
            )}
            {key === "impact_ranker" && hasSignals && (
              <div className="section-gap" style={{ marginTop: "8px" }}>
                <div className="small-muted" style={{ fontWeight: 600 }}>
                  Ridge factor attribution (score points)
                </div>
                <Attribution contributions={signals.factor_contributions} />
              </div>
            )}
            {hasSignals && (signals.model_type || signals.nlp_model) && (
              <p className="role-model">{signals.model_type || signals.nlp_model}</p>
            )}
          </section>
        );
      })}
    </div>
  );
}
