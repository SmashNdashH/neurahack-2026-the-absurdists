import React from "react";

const BAND_COLORS = {
  critical: { fill: "#ef4444", stroke: "#991b1b" },
  high: { fill: "#f59e0b", stroke: "#92400e" },
  medium: { fill: "#3b82f6", stroke: "#1e40af" },
  low: { fill: "#10b981", stroke: "#065f46" },
};

const SITE_SHAPES = {
  hospital: { color: "#dc2626", label: "H" },
  clinic: { color: "#0284c7", label: "C" },
  school: { color: "#7c3aed", label: "S" },
  other: { color: "#475569", label: "O" },
};

export default function DhakaMap({ mapData, selectedDmaId, onSelectDma }) {
  if (!mapData || !mapData.dmas || mapData.dmas.length === 0) {
    return <p className="small-muted">Loading spatial DMA telemetry...</p>;
  }

  // Project Dhaka lat/lon cleanly into SVG coordinates (100% offline-safe, zero tile failures)
  const lats = mapData.dmas.map((d) => d.lat);
  const lons = mapData.dmas.map((d) => d.lon);
  const minLat = Math.min(...lats) - 0.02;
  const maxLat = Math.max(...lats) + 0.02;
  const minLon = Math.min(...lons) - 0.02;
  const maxLon = Math.max(...lons) + 0.02;

  const W = 760;
  const H = 480;
  const PAD = 42;

  const project = (lat, lon) => {
    const x = PAD + ((lon - minLon) / Math.max(0.001, maxLon - minLon)) * (W - PAD * 2);
    const y = H - PAD - ((lat - minLat) / Math.max(0.001, maxLat - minLat)) * (H - PAD * 2);
    return [x, y];
  };

  const features = mapData.geojson?.features || [];

  return (
    <div className="card">
      <div className="card-title">
        <span>Dhaka Utility DMA Spatial Command Map (GeoJSON Polygons + All 8 DMAs + Critical Sites)</span>
        <span className="small-muted">Click any zone to inspect evidence</span>
      </div>

      <figure style={{ margin: 0 }}>
        <svg
          role="img"
          aria-label="Interactive spatial map of 8 Dhaka DMAs showing priority bands, official GeoJSON boundaries, degraded sensors, and critical sites"
          viewBox={`0 0 ${W} ${H}`}
          style={{
            width: "100%",
            height: "auto",
            background: "#f8fafc",
            border: "1px solid #cbd5e1",
            borderRadius: "8px",
            display: "block",
          }}
        >
          <title>Dhaka Utility DMA Spatial Priority Map</title>

          {/* Subtle lat/lon reference grid */}
          {[0.2, 0.4, 0.6, 0.8].map((f) => (
            <g key={f} stroke="#e2e8f0" strokeWidth="1" strokeDasharray="4 4">
              <line x1={PAD} y1={PAD + f * (H - PAD * 2)} x2={W - PAD} y2={PAD + f * (H - PAD * 2)} />
              <line x1={PAD + f * (W - PAD * 2)} y1={PAD} x2={PAD + f * (W - PAD * 2)} y2={H - PAD} />
            </g>
          ))}

          {/* Official GeoJSON polygons (expanded slightly visually so they read clearly on city scale) */}
          {features.map((feat, idx) => {
            const dmaId = feat.properties?.dma_id;
            const band = feat.properties?.priority_band || "low";
            const col = BAND_COLORS[band] || BAND_COLORS.low;
            const ring = feat.geometry?.coordinates?.[0] || [];
            const pts = ring.map(([lon, lat]) => project(lat, lon).join(",")).join(" ");
            return (
              <polygon
                key={dmaId || idx}
                points={pts}
                fill={col.fill}
                fillOpacity="0.28"
                stroke={col.stroke}
                strokeWidth="2.5"
                style={{ cursor: "pointer" }}
                onClick={() => dmaId && onSelectDma(dmaId)}
              />
            );
          })}

          {/* All 8 DMAs */}
          {mapData.dmas.map((d) => {
            const [cx, cy] = project(d.lat, d.lon);
            const col = BAND_COLORS[d.priority_band] || BAND_COLORS.low;
            const isSel = d.dma_id === selectedDmaId;
            const r = d.priority_band === "critical" ? 24 : d.priority_band === "high" ? 20 : 16;
            return (
              <g
                key={d.dma_id}
                style={{ cursor: "pointer" }}
                onClick={() => onSelectDma(d.dma_id)}
              >
                {/* Outer zone halo */}
                <circle
                  cx={cx}
                  cy={cy}
                  r={r + 12}
                  fill={col.fill}
                  fillOpacity={isSel ? 0.24 : 0.1}
                  stroke={d.degraded_mode ? "#9333ea" : col.stroke}
                  strokeWidth={isSel ? 3 : 1.5}
                  strokeDasharray={d.has_official_polygon ? "none" : "5 3"}
                />
                {/* Core DMA marker */}
                <circle
                  cx={cx}
                  cy={cy}
                  r={r}
                  fill={col.fill}
                  stroke={isSel ? "#0f172a" : "#ffffff"}
                  strokeWidth={isSel ? 3 : 2}
                />
                <text
                  x={cx}
                  y={cy + 4}
                  textAnchor="middle"
                  fill="#ffffff"
                  fontSize="12"
                  fontWeight="800"
                >
                  #{d.rank}
                </text>
                {/* Label pill */}
                <rect
                  x={cx + r + 6}
                  y={cy - 18}
                  width="156"
                  height="36"
                  rx="6"
                  fill="#ffffff"
                  fillOpacity="0.95"
                  stroke={isSel ? "#0284c7" : "#cbd5e1"}
                  strokeWidth={isSel ? 2 : 1}
                />
                <text x={cx + r + 12} y={cy - 3} fontSize="11" fontWeight="700" fill="#0f172a">
                  {d.dma_id} ({d.priority_score})
                </text>
                <text x={cx + r + 12} y={cy + 11} fontSize="9.5" fill="#475569">
                  {d.name.slice(0, 22)} {d.degraded_mode ? "[STALE]" : d.conflict_detected ? "[CONFLICT]" : ""}
                </text>
              </g>
            );
          })}

          {/* Critical sites pins */}
          {(mapData.critical_sites || []).map((s) => {
            const [sx, sy] = project(s.lat, s.lon);
            const st = SITE_SHAPES[s.site_type] || SITE_SHAPES.other;
            return (
              <g key={s.site_id} onClick={() => onSelectDma(s.dma_id)} style={{ cursor: "pointer" }}>
                <rect
                  x={sx - 9}
                  y={sy - 28}
                  width="18"
                  height="18"
                  rx="4"
                  fill={st.color}
                  stroke="#ffffff"
                  strokeWidth="1.5"
                />
                <text x={sx} y={sy - 15} textAnchor="middle" fontSize="10" fontWeight="800" fill="#ffffff">
                  {st.label}
                </text>
              </g>
            );
          })}
        </svg>

        <figcaption className="meta-row" style={{ marginTop: "10px", justifyContent: "space-between" }}>
          <div className="meta-row">
            <span className="pill pill-critical">Critical</span>
            <span className="pill pill-high">High</span>
            <span className="pill pill-medium">Medium</span>
            <span className="pill pill-low">Low / Normal</span>
            <span className="pill pill-degraded">Purple Ring = Stale/Offline Sensor</span>
          </div>
          <div className="meta-row">
            <span className="pill pill-slate">H = Hospital</span>
            <span className="pill pill-slate">C = Clinic</span>
            <span className="pill pill-slate">S = School</span>
            <span className="pill pill-slate">Solid = Official GeoJSON Polygon</span>
          </div>
        </figcaption>
      </figure>
    </div>
  );
}
