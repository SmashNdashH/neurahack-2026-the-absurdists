import React from "react";

const ROLE_META = [
  { key: "temporal_nrw", label: "Temporal NRW", y: 28 },
  { key: "hydraulic_stress", label: "Hydraulic & WO", y: 66 },
  { key: "citizen_nlp", label: "Citizen NLP", y: 104 },
  { key: "impact_ranker", label: "Impact Ranker", y: 142 },
];

export default function FusionPipelineDiagram({ item, fallbackActive }) {
  if (!item) return null;

  const gateStroke = item.degraded_mode
    ? "#6b3fa0"
    : item.conflict_detected
    ? "#b86e00"
    : fallbackActive
    ? "#c83e2b"
    : "#0b6e75";

  const gateLabel = fallbackActive
    ? "Fallback Ranker"
    : item.degraded_mode
    ? "Degraded Gate"
    : item.conflict_detected
    ? "Conflict Gate"
    : "Fusion Policy";

  const outStroke =
    item.crew_allocation?.status === "recommended_dispatch"
      ? "#0b6e75"
      : item.crew_allocation?.status === "verification_first"
      ? "#b86e00"
      : "#4b616e";

  const outShort =
    item.crew_allocation?.status === "recommended_dispatch"
      ? item.crew_allocation?.assigned_crew_id || "Dispatch Slot"
      : item.crew_allocation?.status === "verification_first"
      ? "Verify First"
      : item.crew_allocation?.status === "queued_next_shift"
      ? "Next Shift"
      : "Monitor Only";

  return (
    <figure style={{ margin: "0 0 12px" }}>
      <svg
        role="img"
        aria-label={`Live signal fusion diagram for ${item.dma_id} connecting four intelligence roles into ${gateLabel} and ${outShort}`}
        viewBox="0 0 680 170"
        style={{
          width: "100%",
          height: "auto",
          background: "#f7faf9",
          border: "1px solid #d4e1e6",
          borderRadius: "7px",
          display: "block",
        }}
      >
        <title>Live 4-Role Fusion Signal Flow ({item.dma_id})</title>

        {/* Left: 4 Intelligence Role Nodes + Animated Flow Lanes */}
        {ROLE_META.map((rm) => {
          const r = item.role_scores?.[rm.key];
          const isUp = r && r.available && !fallbackActive;
          const score = isUp ? r.score : 0;
          const lineColor = !isUp
            ? "#c83e2b"
            : item.conflict_detected && rm.key === "citizen_nlp"
            ? "#b86e00"
            : item.degraded_mode && rm.key === "hydraulic_stress"
            ? "#6b3fa0"
            : "#0b6e75";

          return (
            <g key={rm.key}>
              {/* Curved path from role into Fusion Policy Hub */}
              <path
                d={`M 185 ${rm.y} C 250 ${rm.y}, 260 85, 316 85`}
                fill="none"
                stroke={lineColor}
                strokeWidth={isUp ? 2.2 : 1.6}
                strokeOpacity={isUp ? 0.85 : 0.45}
                className={isUp ? "signal-flow-line" : ""}
                strokeDasharray={isUp ? "6 6" : "3 4"}
              />
              {/* Role Node Box */}
              <rect
                x="14"
                y={rm.y - 14}
                width="171"
                height="28"
                rx="5"
                fill={isUp ? "#ffffff" : "#fdebe8"}
                stroke={isUp ? "#c8d6dc" : "#eb9d92"}
                strokeWidth="1.2"
              />
              <circle cx="27" cy={rm.y} r="4" fill={isUp ? lineColor : "#c83e2b"} />
              <text x="38" y={rm.y + 4.5} fontSize="12.5" fontWeight="600" fill="#0e1d25">
                {rm.label}
              </text>
              <text
                x="177"
                y={rm.y + 4.5}
                textAnchor="end"
                fontSize="12.5"
                fontWeight="700"
                fill={isUp ? "#0b6e75" : "#c83e2b"}
              >
                {isUp ? score : "DOWN"}
              </text>
            </g>
          );
        })}

        {/* Center: Fusion Policy Decision Gate */}
        <rect
          x="316"
          y="46"
          width="156"
          height="78"
          rx="8"
          fill="#0c1b24"
          stroke={gateStroke}
          strokeWidth="2.5"
        />
        <text x="394" y="68" textAnchor="middle" fontSize="13" fontWeight="700" fill="#ffffff">
          {gateLabel}
        </text>
        <text x="394" y="90" textAnchor="middle" fontSize="18" fontWeight="700" fill="#7ce3eb">
          Score {item.priority_score}
        </text>
        <text x="394" y="108" textAnchor="middle" fontSize="10.5" fill="#b7ced9">
          Conf: {item.confidence_label} ({Math.round(item.confidence_score * 100)}%)
          {item.review_required ? " | Review" : ""}
        </text>

        {/* Flow line from Fusion Gate -> Operator Decision Output */}
        <line
          x1="472"
          y1="85"
          x2="518"
          y2="85"
          stroke={outStroke}
          strokeWidth="2.5"
          className="signal-flow-line"
        />

        {/* Right: Crew / Action Output Node */}
        <rect
          x="518"
          y="49"
          width="148"
          height="72"
          rx="8"
          fill="#ffffff"
          stroke={outStroke}
          strokeWidth="2"
        />
        <text x="592" y="71" textAnchor="middle" fontSize="11" fontWeight="600" fill="#4b616e">
          Human-Approved Action
        </text>
        <text x="592" y="92" textAnchor="middle" fontSize="14" fontWeight="700" fill="#0e1d25">
          {outShort}
        </text>
        <text x="592" y="110" textAnchor="middle" fontSize="11" fill="#4b616e">
          Rank #{item.rank} | {item.priority_band}
        </text>
      </svg>
    </figure>
  );
}
