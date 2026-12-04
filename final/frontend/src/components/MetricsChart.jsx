import React from "react";

export default function MetricsChart({ history, dmaId }) {
  if (!history || history.length === 0) {
    return <p className="small-muted">No metric history available.</p>;
  }

  const W = 680;
  const H = 190;
  const PAD_L = 46;
  const PAD_R = 16;
  const PAD_T = 18;
  const PAD_B = 28;

  const nfVals = history.map((r) => Number(r.night_flow_kl_h));
  const minY = Math.max(0, Math.min(...nfVals) * 0.85);
  const maxY = Math.max(...nfVals) * 1.12;
  const spanY = Math.max(1, maxY - minY);

  const toX = (idx) => PAD_L + (idx / Math.max(1, history.length - 1)) * (W - PAD_L - PAD_R);
  const toY = (val) => H - PAD_B - ((val - minY) / spanY) * (H - PAD_T - PAD_B);

  const synthIdx = history.findLastIndex ? history.findLastIndex((r) => r.is_synthetic_baseline) : -1;
  const splitIdx = synthIdx >= 0 ? synthIdx : history.filter((r) => r.is_synthetic_baseline).length - 1;

  const synthPoints = history
    .slice(0, Math.max(0, splitIdx + 1))
    .map((r, i) => `${toX(i).toFixed(1)},${toY(Number(r.night_flow_kl_h)).toFixed(1)}`)
    .join(" ");

  const obsStart = Math.max(0, splitIdx);
  const obsPoints = history
    .slice(obsStart)
    .map((r, idx) => `${toX(obsStart + idx).toFixed(1)},${toY(Number(r.night_flow_kl_h)).toFixed(1)}`)
    .join(" ");

  const latest = history[history.length - 1];

  return (
    <figure style={{ margin: 0 }}>
      <svg
        role="img"
        aria-label={`Night flow trend for ${dmaId} showing 28-day synthetic baseline and starter/scenario observations`}
        viewBox={`0 0 ${W} ${H}`}
        style={{
          width: "100%",
          height: "auto",
          background: "#f3f7fb",
          border: "1px solid #dae3ed",
          borderRadius: "8px",
          display: "block",
        }}
      >
        <title>Night Flow History ({dmaId})</title>
        {/* Horizontal Y gridlines */}
        {[0, 0.5, 1].map((f) => {
          const val = minY + f * spanY;
          const y = toY(val);
          return (
            <g key={f}>
              <line x1={PAD_L} y1={y} x2={W - PAD_R} y2={y} stroke="#dae3ed" strokeWidth="1" />
              <text x={PAD_L - 6} y={y + 3} textAnchor="end" fontSize="12" fill="#46596d">
                {val.toFixed(1)}
              </text>
            </g>
          );
        })}

        {/* Synthetic vs observed boundary line */}
        {splitIdx >= 0 && (
          <line
            x1={toX(splitIdx)}
            y1={PAD_T}
            x2={toX(splitIdx)}
            y2={H - PAD_B}
            stroke="#8a9bb0"
            strokeDasharray="3 3"
          />
        )}

        {/* Dashed 28-day synthetic baseline */}
        {synthPoints && (
          <polyline
            fill="none"
            stroke="#46596d"
            strokeWidth="2"
            strokeDasharray="5 3"
            points={synthPoints}
          />
        )}

        {/* Solid observed starter + scenario observations */}
        {obsPoints && (
          <polyline fill="none" stroke="#1b5fae" strokeWidth="3" points={obsPoints} />
        )}

        {/* Dots on observed rows */}
        {history.map((r, i) => {
          if (r.is_synthetic_baseline) return null;
          const flags = r.data_quality_flags || [];
          const isStale = flags.includes("stale");
          const isBilling = flags.includes("billing_batch");
          const fill = isStale ? "#6b3fa0" : isBilling ? "#b06600" : "#c3312a";
          return (
            <circle
              key={r.id || i}
              cx={toX(i)}
              cy={toY(Number(r.night_flow_kl_h))}
              r="4.5"
              fill={fill}
              stroke="#ffffff"
              strokeWidth="1.5"
            />
          );
        })}

        <text x={PAD_L} y={H - 8} fontSize="12" fill="#46596d">
          {history[0].ts.slice(0, 10)} (28d synthetic baseline)
        </text>
        <text x={W - PAD_R} y={H - 8} textAnchor="end" fontSize="12" fontWeight="700" fill="#0b1b2c">
          Latest: {latest.ts.slice(0, 16)}Z ({latest.night_flow_kl_h} kL/h | Loss {latest.apparent_loss_kl} kL)
        </text>
      </svg>
      <figcaption className="small-muted" style={{ marginTop: "4px" }}>
        Dashed line = labeled 28-day synthetic baseline (<code>is_synthetic_baseline=true</code>). Solid line &amp; dots =
        original starter and scenario observations (red = live, purple = stale overlay, amber = billing_batch).
      </figcaption>
    </figure>
  );
}
