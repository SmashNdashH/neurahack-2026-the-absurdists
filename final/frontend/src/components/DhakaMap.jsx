import React from "react";
import { Box, Truck } from "lucide-react";

// Band colors mirror the --critical / --high / --medium / --low tokens in index.css.
const BAND = {
  critical: { fill: "#c3312a", stroke: "#8a1f19" },
  high: { fill: "#b06600", stroke: "#6f4100" },
  medium: { fill: "#3f4c5a", stroke: "#2c3742" },
  low: { fill: "#5f6b78", stroke: "#3d4650" },
};
const ACCENT = "#1b5fae";
const TENTATIVE = "#b06600";
const DEGRADED = "#6b3fa0";
const INK = "#0b1b2c";
const MUTED = "#46596d";

const SITES = {
  hospital: { color: "#0b1b2c", letter: "H", name: "Hospital" },
  clinic: { color: "#46596d", letter: "C", name: "Clinic" },
  school: { color: "#46596d", letter: "S", name: "School" },
  other: { color: "#46596d", letter: "O", name: "Other site" },
};

const W = 760;
const H = 450;
const PAD = 46;
const FALLBACK_BASE = [23.7563, 90.3689]; // the optimizer's default crew base
const ARROW_ID = "nrw-route-arrow";

const coreRadius = (band) => (band === "critical" ? 17 : band === "high" ? 15 : 13);
const HALO = 9;
const km = (v) => `${Number(v || 0).toFixed(2)} km`;
const prefersReducedMotion = () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

function rectHitsCircle(r, c) {
  const nx = Math.max(r.x, Math.min(c.x, r.x + r.w));
  const ny = Math.max(r.y, Math.min(c.y, r.y + r.h));
  return (nx - c.x) ** 2 + (ny - c.y) ** 2 < c.r ** 2;
}

const rectsOverlap = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

// Greedy placement in priority order: right, left, below, above; the first spot clear of markers, labels and edges wins.
// ponytail: four fixed candidates, no force layout; enough for 8 DMAs, revisit if the network grows past ~30 zones.
function placeLabels(labels, circles, fixed) {
  const placed = [...fixed];
  const out = {};
  for (const l of labels) {
    const gap = 6;
    const spots = [
      { x: l.cx + l.r + gap, y: l.cy - l.h / 2 },
      { x: l.cx - l.r - gap - l.w, y: l.cy - l.h / 2 },
      { x: l.cx - l.w / 2, y: l.cy + l.r + gap },
      { x: l.cx - l.w / 2, y: l.cy - l.r - gap - l.h },
    ].map((s) => ({ ...s, w: l.w, h: l.h }));
    let best = spots[0];
    let bestCost = Infinity;
    for (const s of spots) {
      let cost = 0;
      if (s.x < 4 || s.y < 4 || s.x + s.w > W - 4 || s.y + s.h > H - 4) cost += 8;
      for (const c of circles) if (c.id !== l.id && rectHitsCircle(s, c)) cost += 3;
      for (const p of placed) if (rectsOverlap(s, p)) cost += 4;
      if (cost < bestCost) {
        best = s;
        bestCost = cost;
      }
      if (cost === 0) break;
    }
    placed.push(best);
    out[l.id] = best;
  }
  return out;
}

export default function DhakaMap({ mapData, queue, selectedDmaId, motionPaused, onSelectDma }) {
  if (!mapData?.dmas?.length) {
    return <p className="small-muted">Loading spatial DMA telemetry...</p>;
  }

  const dmas = [...mapData.dmas].sort((a, b) => a.rank - b.rank);
  const lats = dmas.map((d) => d.lat);
  const lons = dmas.map((d) => d.lon);
  const minLat = Math.min(...lats) - 0.01;
  const maxLat = Math.max(...lats) + 0.01;
  const minLon = Math.min(...lons) - 0.02;
  const maxLon = Math.max(...lons) + 0.02;

  // Offline-safe projection of Dhaka lat/lon into SVG space (no map tiles to fail on venue Wi-Fi).
  const project = (lat, lon) => [
    PAD + ((lon - minLon) / Math.max(0.001, maxLon - minLon)) * (W - PAD * 2),
    H - PAD - ((lat - minLat) / Math.max(0.001, maxLat - minLat)) * (H - PAD * 2),
  ];
  const pos = Object.fromEntries(dmas.map((d) => [d.dma_id, project(d.lat, d.lon)]));

  // The optimizer measures crew travel from the centroid of each crew's base zone; mirror that here.
  const crews = queue?.crew_summary?.available_now || [];
  const baseOf = (zone) => {
    const inZone = dmas.filter((d) => d.zone_code === zone);
    if (!inZone.length) return project(...FALLBACK_BASE);
    const mean = (k) => inZone.reduce((sum, d) => sum + d[k], 0) / inZone.length;
    return project(mean("lat"), mean("lon"));
  };
  const bases = crews.map((c) => {
    const [x, y] = baseOf(c.base_zone_code || "GUL");
    const host = dmas.find((d) => Math.hypot(pos[d.dma_id][0] - x, pos[d.dma_id][1] - y) < 10);
    // A base that sits on a DMA marker gets its badge on the marker's lower-left edge.
    const offset = host ? (coreRadius(host.priority_band) + 4) * 0.72 : 0;
    return { crew: c, x, y, bx: x - offset, by: y + offset, hostId: host?.dma_id };
  });
  const hostedBases = {};
  for (const b of bases) if (b.hostId) (hostedBases[b.hostId] ||= []).push(b.crew.crew_id);
  const baseByCrew = Object.fromEntries(bases.map((b) => [b.crew.crew_id, b]));

  // One route per DMA that received a MILP crew slot, in rank order (slot 1 is the top-ranked assignment).
  const slotsUsed = {};
  const routes = (queue?.items || [])
    .filter((it) => baseByCrew[it.crew_allocation?.assigned_crew_id] && pos[it.dma_id])
    .map((it) => {
      const alloc = it.crew_allocation;
      const crewId = alloc.assigned_crew_id;
      slotsUsed[crewId] = (slotsUsed[crewId] || 0) + 1;
      const { x: sx, y: sy } = baseByCrew[crewId];
      const [dx, dy] = pos[it.dma_id];
      const len = Math.hypot(dx - sx, dy - sy);
      let d = null;
      let mid = null;
      let normal = null;
      if (len > 8) {
        // Short hops get a wider arc so the route stays visible between neighbouring markers.
        const bow = Math.max(24, Math.min(70, len * 0.45));
        normal = [(dy - sy) / len, -(dx - sx) / len];
        const cx = (sx + dx) / 2 + normal[0] * bow;
        const cy = (sy + dy) / 2 + normal[1] * bow;
        // End short of the marker so the arrowhead stays visible.
        const stop = coreRadius(it.priority_band) + 8;
        const ul = Math.hypot(dx - cx, dy - cy) || 1;
        const ex = dx - ((dx - cx) / ul) * stop;
        const ey = dy - ((dy - cy) / ul) * stop;
        d = `M ${sx.toFixed(1)} ${sy.toFixed(1)} Q ${cx.toFixed(1)} ${cy.toFixed(1)} ${ex.toFixed(1)} ${ey.toFixed(1)}`;
        mid = [0.25 * sx + 0.5 * cx + 0.25 * ex, 0.25 * sy + 0.5 * cy + 0.25 * ey];
      }
      return {
        dmaId: it.dma_id,
        name: it.dma_name,
        crewId,
        slot: slotsUsed[crewId],
        travelKm: alloc.travel_km,
        utility: alloc.milp_utility,
        tentative: alloc.status !== "recommended_dispatch",
        d,
        mid,
        normal,
      };
    });
  const routeByDma = Object.fromEntries(routes.map((r) => [r.dmaId, r]));
  const held = (queue?.items || []).filter(
    (it) =>
      !it.crew_allocation?.assigned_crew_id &&
      ["verification_first", "queued_next_shift"].includes(it.crew_allocation?.status)
  );

  // Critical sites sit within a few hundred metres of their DMA centroid, so they ride the marker's upper-left halo edge.
  const siteCount = {};
  const sites = (mapData.critical_sites || [])
    .filter((s) => pos[s.dma_id])
    .map((s) => {
      const host = dmas.find((d) => d.dma_id === s.dma_id);
      const i = (siteCount[s.dma_id] = (siteCount[s.dma_id] || 0) + 1) - 1;
      const angle = ((-120 - i * 36) * Math.PI) / 180;
      const r = coreRadius(host.priority_band) + HALO;
      const [cx, cy] = pos[s.dma_id];
      return { ...s, x: cx + Math.cos(angle) * r, y: cy + Math.sin(angle) * r, style: SITES[s.site_type] || SITES.other };
    });

  // Obstacles: DMA halos, crew base badges, site badges. Fixed rects: route distance pills.
  const circles = [
    ...dmas.map((d) => ({ id: d.dma_id, x: pos[d.dma_id][0], y: pos[d.dma_id][1], r: coreRadius(d.priority_band) + HALO })),
    ...bases.map((b) => ({ id: `base-${b.crew.crew_id}`, x: b.bx, y: b.by, r: 13 })),
    ...sites.map((s) => ({ id: s.site_id, x: s.x, y: s.y, r: 10 })),
  ];
  // Distance pill sits just outside the arc's apex, never on top of the moving route.
  const routePills = routes
    .filter((r) => r.mid)
    .map((r) => {
      const text = km(r.travelKm);
      const w = text.length * 7 + 18;
      const h = 22;
      const [nx, ny] = r.normal;
      const off = Math.abs(nx) * (w / 2 + 8) + Math.abs(ny) * (h / 2 + 8);
      const px = r.mid[0] + nx * off;
      const py = r.mid[1] + ny * off;
      return { id: r.dmaId, text, tentative: r.tentative, x: px - w / 2, y: py - h / 2, w, h };
    });

  const dmaLabels = dmas.map((d) => {
    const tag = d.degraded_mode ? "stale feed" : d.conflict_detected ? "conflict" : "";
    const name = d.name.length > 24 ? `${d.name.slice(0, 23)}.` : d.name;
    const route = routeByDma[d.dma_id];
    const baseOfCrews = hostedBases[d.dma_id] || [];
    const crewLine = [
      ...baseOfCrews.map((id) => `${id} base`),
      route && `${baseOfCrews.includes(route.crewId) ? "" : `${route.crewId} `}slot ${route.slot}${
        route.mid ? `, ${km(route.travelKm)}` : ""
      }${route.tentative ? ", pending review" : ""}`,
    ]
      .filter(Boolean)
      .join(", ");
    const widths = [`${d.dma_id}  ${d.priority_score}`.length * 7.2, `${name}  ${tag}`.length * 6, crewLine.length * 6.2];
    const [cx, cy] = pos[d.dma_id];
    return {
      id: d.dma_id,
      cx,
      cy,
      r: coreRadius(d.priority_band) + HALO,
      w: Math.max(...widths) + 16,
      h: crewLine ? 50 : 37,
      d,
      tag,
      name,
      crewLine,
      tentative: route?.tentative,
    };
  });
  // Only a base that is not on a DMA marker needs its own label; a hosted base is named in its DMA's label.
  const baseLabels = bases
    .filter((b) => !b.hostId)
    .map((b) => {
      const text = `${b.crew.crew_id} base`;
      return { id: `base-${b.crew.crew_id}`, cx: b.bx, cy: b.by, r: 13, w: text.length * 6.4 + 14, h: 20, text };
    });
  const spots = placeLabels([...dmaLabels, ...baseLabels], circles, routePills);

  const animate = !motionPaused && !prefersReducedMotion();
  const opt = queue?.crew_summary?.optimization;
  const busyCrews = queue?.crew_summary?.busy_now || [];
  const offShift = queue?.crew_summary?.off_shift || [];
  const features = mapData.geojson?.features || [];

  const selectOnKey = (e, id) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      onSelectDma(id);
    }
  };

  return (
    <div className="card">
      <div className="card-title">
        <h2 className="card-heading">Dhaka Utility DMA Spatial Command Map (GeoJSON Polygons + All 8 DMAs + Critical Sites)</h2>
        <span className="meta-row" style={{ marginTop: 0 }}>
          <span className="small-muted">Select any zone to inspect its evidence</span>
          {/* Same origin as the workbench, so the twin reads the same live queue through the /api proxy. */}
          <a className="btn" href="/digital-twin.html#twin" target="_blank" rel="noopener">
            <Box size={13} aria-hidden="true" />
            Open 3D Digital Twin
          </a>
        </span>
      </div>

      <div className="map-layout">
        <figure style={{ margin: 0 }}>
          <svg
            className="map-svg"
            viewBox={`0 0 ${W} ${H}`}
            aria-label="Map of 8 Dhaka DMAs with priority bands, crew dispatch routes, stale sensors and critical sites. Each zone is a button."
          >
            <title>Dhaka DMA priority map with MILP crew routes</title>
            <defs>
              <marker id={ARROW_ID} viewBox="0 0 10 10" refX="6" refY="5" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto">
                <path d="M 0 0 L 10 5 L 0 10 z" fill={ACCENT} />
              </marker>
              <marker id={`${ARROW_ID}-tentative`} viewBox="0 0 10 10" refX="6" refY="5" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto">
                <path d="M 0 0 L 10 5 L 0 10 z" fill={TENTATIVE} />
              </marker>
            </defs>

            {/* Reference grid */}
            {[0.2, 0.4, 0.6, 0.8].map((f) => (
              <g key={f} stroke="#e1e5ea" strokeWidth="1" strokeDasharray="4 4">
                <line x1={PAD} y1={PAD + f * (H - PAD * 2)} x2={W - PAD} y2={PAD + f * (H - PAD * 2)} />
                <line x1={PAD + f * (W - PAD * 2)} y1={PAD} x2={PAD + f * (W - PAD * 2)} y2={H - PAD} />
              </g>
            ))}

            {/* Official GeoJSON polygons */}
            {features.map((feat, idx) => {
              const dmaId = feat.properties?.dma_id;
              const col = BAND[feat.properties?.priority_band] || BAND.low;
              const ring = feat.geometry?.coordinates?.[0] || [];
              return (
                <polygon
                  key={dmaId || idx}
                  points={ring.map(([lon, lat]) => project(lat, lon).join(",")).join(" ")}
                  fill={col.fill}
                  fillOpacity="0.24"
                  stroke={dmaId === selectedDmaId ? INK : col.stroke}
                  strokeWidth="2.5"
                  style={{ cursor: "pointer" }}
                  onClick={() => dmaId && onSelectDma(dmaId)}
                />
              );
            })}

            {/* MILP crew dispatch routes (decorative here; the plan panel lists them as text) */}
            {routes
              .filter((r) => r.d)
              .map((r) => {
                const color = r.tentative ? TENTATIVE : ACCENT;
                return (
                  <g key={`route-${r.dmaId}`} aria-hidden="true">
                    <path d={r.d} fill="none" stroke="#ffffff" strokeWidth="9" strokeLinecap="round" opacity="0.9" />
                    <path
                      d={r.d}
                      fill="none"
                      stroke={color}
                      strokeWidth="3.6"
                      strokeLinecap="round"
                      className="route-line"
                      markerEnd={`url(#${r.tentative ? `${ARROW_ID}-tentative` : ARROW_ID})`}
                    />
                    {animate && (
                      <circle r="5.5" fill={color} stroke="#ffffff" strokeWidth="2">
                        <animateMotion dur="2.8s" repeatCount="indefinite" path={r.d} />
                      </circle>
                    )}
                  </g>
                );
              })}

            {/* DMA markers: keyboard reachable buttons */}
            {dmas.map((d) => {
              const [cx, cy] = pos[d.dma_id];
              const col = BAND[d.priority_band] || BAND.low;
              const isSel = d.dma_id === selectedDmaId;
              const r = coreRadius(d.priority_band);
              return (
                <g
                  key={d.dma_id}
                  className="dma-hit"
                  role="button"
                  tabIndex={0}
                  aria-label={`${d.dma_id} ${d.name}, rank ${d.rank}, ${d.priority_band} priority, score ${d.priority_score}${
                    d.degraded_mode ? ", stale sensor feed" : ""
                  }${d.conflict_detected ? ", signal conflict" : ""}`}
                  aria-pressed={isSel}
                  onClick={() => onSelectDma(d.dma_id)}
                  onKeyDown={(e) => selectOnKey(e, d.dma_id)}
                >
                  <circle
                    cx={cx}
                    cy={cy}
                    r={r + HALO}
                    fill={col.fill}
                    fillOpacity={isSel ? 0.24 : 0.1}
                    stroke={d.degraded_mode ? DEGRADED : col.stroke}
                    strokeWidth={d.degraded_mode ? 3 : isSel ? 2.5 : 1.5}
                    strokeDasharray={d.has_official_polygon ? "none" : "5 3"}
                  />
                  <circle cx={cx} cy={cy} r={r} fill={col.fill} stroke={isSel ? INK : "#ffffff"} strokeWidth={isSel ? 3 : 2} />
                  <text x={cx} y={cy + 4} textAnchor="middle" fill="#ffffff" fontSize="11.5" fontWeight="700">
                    #{d.rank}
                  </text>
                </g>
              );
            })}

            {/* Crew base badges */}
            {bases.map((b) => (
              <g key={`base-${b.crew.crew_id}`}>
                <title>{`${b.crew.crew_id} base (${b.crew.base_zone_code || "GUL"} zone)`}</title>
                <rect x={b.bx - 12} y={b.by - 12} width="24" height="24" rx="6" fill={INK} stroke="#ffffff" strokeWidth="2" />
                <Truck x={b.bx - 7.5} y={b.by - 7.5} width={15} height={15} color="#ffffff" strokeWidth={2.2} aria-hidden="true" />
              </g>
            ))}

            {/* Route distance pills */}
            {routePills.map((p) => (
              <g key={`pill-${p.id}`} aria-hidden="true">
                <rect x={p.x} y={p.y} width={p.w} height={p.h} rx="11" fill="#ffffff" stroke={p.tentative ? TENTATIVE : ACCENT} strokeWidth="1.5" />
                <text x={p.x + p.w / 2} y={p.y + 15} textAnchor="middle" fontSize="11.5" fontWeight="700" fill={p.tentative ? "#6f4100" : ACCENT}>
                  {p.text}
                </text>
              </g>
            ))}

            {/* DMA labels */}
            {dmaLabels.map((l) => {
              const s = spots[l.id];
              const isSel = l.id === selectedDmaId;
              return (
                <g key={`label-${l.id}`} aria-hidden="true" style={{ cursor: "pointer" }} onClick={() => onSelectDma(l.id)}>
                  <rect x={s.x} y={s.y} width={s.w} height={s.h} rx="6" fill="#ffffff" fillOpacity="0.96" stroke={isSel ? ACCENT : "#cbd2da"} strokeWidth={isSel ? 2 : 1} />
                  <text x={s.x + 8} y={s.y + 15} fontSize="12" fontWeight="700" fill={INK}>
                    {l.id}
                    <tspan fontWeight="600" fill={MUTED}>{`  ${l.d.priority_score}`}</tspan>
                  </text>
                  <text x={s.x + 8} y={s.y + 29} fontSize="10.5" fill={MUTED}>
                    {l.name}
                    {l.tag && <tspan fontWeight="700" fill={l.d.degraded_mode ? DEGRADED : "#6f4100"}>{`  ${l.tag}`}</tspan>}
                  </text>
                  {l.crewLine && (
                    <text x={s.x + 8} y={s.y + 43} fontSize="10.5" fontWeight="700" fill={l.tentative ? "#6f4100" : ACCENT}>
                      {l.crewLine}
                    </text>
                  )}
                </g>
              );
            })}

            {/* Crew base labels */}
            {baseLabels.map((l) => {
              const s = spots[l.id];
              return (
                <g key={`base-label-${l.id}`} aria-hidden="true">
                  <rect x={s.x} y={s.y} width={s.w} height={s.h} rx="5" fill={INK} />
                  <text x={s.x + s.w / 2} y={s.y + 14} textAnchor="middle" fontSize="10.5" fontWeight="700" fill="#ffffff">
                    {l.text}
                  </text>
                </g>
              );
            })}

            {/* Critical site badges on the host DMA's halo */}
            {sites.map((s) => (
              <g key={s.site_id} onClick={() => onSelectDma(s.dma_id)} style={{ cursor: "pointer" }}>
                <title>{`${s.name} (${s.style.name.toLowerCase()}, ${s.dma_id})`}</title>
                <rect x={s.x - 8} y={s.y - 8} width="16" height="16" rx="4" fill={s.style.color} stroke="#ffffff" strokeWidth="1.5" />
                <text x={s.x} y={s.y + 3.5} textAnchor="middle" fontSize="9.5" fontWeight="700" fill="#ffffff">
                  {s.style.letter}
                </text>
              </g>
            ))}
          </svg>
        </figure>

        <aside className="map-aside" aria-label="Night crew dispatch plan">
          <div>
            <h3>Night crew plan</h3>
            <p className="small-muted">Optimizer recommendation only. A coordinator confirms every dispatch.</p>
          </div>

          {opt && (
            <div>
              <dl className="opt-stats">
                <div>
                  <dt>Solver status</dt>
                  <dd>{opt.status}</dd>
                </div>
                <div>
                  <dt>Night slots used</dt>
                  <dd>
                    {opt.assigned_slots} of {opt.available_crew_capacity}
                  </dd>
                </div>
                <div>
                  <dt>Expected relief</dt>
                  <dd>{opt.total_expected_nrw_relief_kl_day} kL/day</dd>
                </div>
                <div>
                  <dt>Total travel</dt>
                  <dd>{km(opt.total_travel_km)}</dd>
                </div>
                <div>
                  <dt>Held by policy</dt>
                  <dd>{opt.policy_excluded_dmas} DMAs</dd>
                </div>
                <div>
                  <dt>Solve time</dt>
                  <dd>{opt.solve_time_ms} ms</dd>
                </div>
              </dl>
              <p className="small-muted" style={{ marginTop: "5px" }}>
                {opt.solver}: maximizes priority plus expected NRW relief minus Haversine travel.
              </p>
            </div>
          )}

          {routes.length > 0 ? (
            <ol className="slot-list" aria-label="Crew slots in dispatch order">
              {routes.map((r) => (
                <li key={r.dmaId}>
                  <button
                    type="button"
                    className="slot-btn"
                    aria-current={r.dmaId === selectedDmaId ? "true" : undefined}
                    onClick={() => onSelectDma(r.dmaId)}
                  >
                    <span className={`slot-num ${r.tentative ? "tentative" : ""}`} aria-hidden="true">
                      {r.slot}
                    </span>
                    <span className="slot-text">
                      <strong>{r.dmaId}</strong> {r.name}
                      <span className="small-muted" style={{ display: "block" }}>
                        {r.crewId} slot {r.slot}, {Number(r.travelKm) > 0 ? `${km(r.travelKm)} from base` : "inside the base zone"}, utility{" "}
                        {r.utility}
                        {r.tentative ? ", pending human review" : ""}
                      </span>
                    </span>
                  </button>
                </li>
              ))}
            </ol>
          ) : (
            <p className="small-muted">No crew slot is assigned in the current queue.</p>
          )}

          {held.length > 0 && (
            <div>
              <h4>Held back</h4>
              <ul className="slot-list">
                {held.map((it) => (
                  <li key={it.dma_id}>
                    <button
                      type="button"
                      className="slot-btn"
                      aria-current={it.dma_id === selectedDmaId ? "true" : undefined}
                      onClick={() => onSelectDma(it.dma_id)}
                    >
                      <span className="slot-text">
                        <strong>{it.dma_id}</strong>
                        <span className="small-muted" style={{ display: "block" }}>
                          {it.crew_allocation.slot_label}
                        </span>
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {(busyCrews.length > 0 || offShift.length > 0) && (
            <p className="small-muted">
              {busyCrews.length > 0 && <>Busy: {busyCrews.join(", ")}. </>}
              {offShift.length > 0 && <>Off shift: {offShift.join(", ")}.</>}
            </p>
          )}

          <div>
            <h4>Legend</h4>
            <ul className="legend">
              <li>
                {["critical", "high", "medium", "low"].map((b) => (
                  <span key={b} style={{ display: "inline-flex", alignItems: "center", gap: "4px", marginRight: "6px" }}>
                    <svg width="12" height="12" aria-hidden="true">
                      <circle cx="6" cy="6" r="5.5" fill={BAND[b].fill} />
                    </svg>
                    {b[0].toUpperCase() + b.slice(1)}
                  </span>
                ))}
              </li>
              <li>
                <svg width="30" height="12" aria-hidden="true">
                  <line x1="1" y1="6" x2="22" y2="6" stroke={ACCENT} strokeWidth="3" strokeDasharray="7 4" />
                  <path d="M 21 1 L 29 6 L 21 11 z" fill={ACCENT} />
                </svg>
                MILP crew route with travel distance
              </li>
              <li>
                <svg width="30" height="12" aria-hidden="true">
                  <line x1="1" y1="6" x2="22" y2="6" stroke={TENTATIVE} strokeWidth="3" strokeDasharray="7 4" />
                  <path d="M 21 1 L 29 6 L 21 11 z" fill={TENTATIVE} />
                </svg>
                Tentative route, pending human review
              </li>
              <li>
                <svg width="18" height="18" aria-hidden="true">
                  <rect x="1" y="1" width="16" height="16" rx="4" fill={INK} />
                </svg>
                Crew base (zone centroid used by the optimizer)
              </li>
              <li>
                <svg width="18" height="18" aria-hidden="true">
                  <circle cx="9" cy="9" r="7" fill="none" stroke={DEGRADED} strokeWidth="3" />
                </svg>
                Purple ring: stale or offline sensor
              </li>
              <li>
                <svg width="18" height="18" aria-hidden="true">
                  <circle cx="9" cy="9" r="7" fill="none" stroke={MUTED} strokeWidth="1.5" strokeDasharray="4 2" />
                </svg>
                Dashed halo: centroid only, no official polygon
              </li>
              <li>
                {Object.entries(SITES)
                  .filter(([k]) => k !== "other")
                  .map(([k, s]) => (
                    <span key={k} style={{ display: "inline-flex", alignItems: "center", gap: "4px", marginRight: "6px" }}>
                      <svg width="16" height="16" aria-hidden="true">
                        <rect x="1" y="1" width="14" height="14" rx="3" fill={s.color} />
                        <text x="8" y="12" textAnchor="middle" fontSize="9" fontWeight="700" fill="#ffffff">
                          {s.letter}
                        </text>
                      </svg>
                      {s.name}
                    </span>
                  ))}
              </li>
            </ul>
          </div>
        </aside>
      </div>
    </div>
  );
}
