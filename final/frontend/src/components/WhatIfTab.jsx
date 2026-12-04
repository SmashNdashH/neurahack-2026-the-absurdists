import React, { useEffect, useRef, useState } from "react";
import { ArrowDown, ArrowUp, Loader2, RotateCcw } from "lucide-react";
import { api } from "../api.js";

// The live fusion policy weights, in percent.
const ROLES = [
  { key: "temporal_nrw", label: "Temporal drift", base: 36 },
  { key: "hydraulic_stress", label: "Hydraulic stress", base: 24 },
  { key: "citizen_nlp", label: "Citizen reports", base: 16 },
  { key: "impact_ranker", label: "Impact", base: 24 },
];
const BASE = Object.fromEntries(ROLES.map((r) => [r.key, r.base]));
const CREW_OPTIONS = [0, 1, 2, 3];

const signed = (n) => `${n > 0 ? "+" : ""}${n}`;

export default function WhatIfTab({ onSelectDma }) {
  const [weights, setWeights] = useState(BASE);
  const [crews, setCrews] = useState(0);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [running, setRunning] = useState(false);
  const latest = useRef(0);

  // One request once a slider settles; an answer that arrives after a newer request is dropped.
  useEffect(() => {
    const id = ++latest.current;
    setRunning(true);
    const timer = setTimeout(async () => {
      try {
        const data = await api.simulateQueue({
          weights: Object.fromEntries(Object.entries(weights).map(([k, v]) => [k, v / 100])),
          extra_night_crews: crews,
        });
        if (id === latest.current) {
          setResult(data);
          setError(null);
        }
      } catch (err) {
        if (id === latest.current) setError(err.message);
      } finally {
        if (id === latest.current) setRunning(false);
      }
    }, 300);
    return () => clearTimeout(timer);
  }, [weights, crews]);

  const isPolicy = crews === 0 && ROLES.every((r) => weights[r.key] === r.base);
  const sim = result?.simulated_milp_summary || {};
  const live = result?.live_milp_summary || {};
  const rows = result ? [...result.items].sort((a, b) => a.simulated_rank - b.simulated_rank) : [];

  return (
    <div className="whatif-layout">
      <section className="card" aria-labelledby="whatif-title">
        <h2 id="whatif-title" className="card-title">
          What-If Simulator
        </h2>
        <p className="small-muted" style={{ marginTop: 0 }}>
          Try other role weights or more night crews and compare with tonight&apos;s live plan. Read-only: the live queue,
          the crew plan and the database stay as they are.
        </p>

        <fieldset className="whatif-fieldset">
          <legend>Role weights</legend>
          {ROLES.map((r) => (
            <div key={r.key} className="whatif-slider">
              <label htmlFor={`w-${r.key}`}>{r.label}</label>
              <output htmlFor={`w-${r.key}`}>
                {weights[r.key]}
                {result && <span className="small-muted">{` (${Math.round(result.effective_weights[r.key] * 100)}% after scaling)`}</span>}
              </output>
              <input
                id={`w-${r.key}`}
                type="range"
                min="0"
                max="60"
                step="1"
                value={weights[r.key]}
                onChange={(e) => setWeights((w) => ({ ...w, [r.key]: Number(e.target.value) }))}
              />
            </div>
          ))}
        </fieldset>

        <fieldset className="whatif-fieldset">
          <legend>Extra night crews</legend>
          <div className="seg">
            {CREW_OPTIONS.map((n) => (
              <label key={n}>
                <input type="radio" name="extra-crews" checked={crews === n} onChange={() => setCrews(n)} />
                {n === 0 ? "None" : `+${n}`}
              </label>
            ))}
          </div>
        </fieldset>

        <button
          type="button"
          className="btn"
          onClick={() => {
            setWeights(BASE);
            setCrews(0);
          }}
          disabled={isPolicy}
        >
          <RotateCcw size={13} aria-hidden="true" />
          Back to policy weights
        </button>
      </section>

      <section className="card" aria-labelledby="whatif-result-title" aria-busy={running}>
        <div className="card-title">
          <h2 id="whatif-result-title" className="card-title" style={{ margin: 0 }}>
            Simulated queue
          </h2>
          {running && (
            <span className="small-muted" style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}>
              <Loader2 size={14} className="spin" aria-hidden="true" />
              Simulating
            </span>
          )}
        </div>

        {error && (
          <div className="banner-alert" role="alert">
            The simulation did not run: {error}. Check that the backend is up, then move any control to retry.
          </div>
        )}

        {result && (
          <>
            <dl className="opt-stats whatif-stats">
              <div>
                <dt>Rank agreement with live (Kendall tau)</dt>
                <dd>{result.kendall_tau_vs_live.toFixed(3)}</dd>
              </div>
              <div>
                <dt>DMAs that change rank</dt>
                <dd>
                  {result.rank_changes_count} of {result.items.length}
                </dd>
              </div>
              <div>
                <dt>Crew plan</dt>
                <dd>
                  {sim.status}, {sim.assigned_slots} of {sim.available_crew_capacity} slots
                </dd>
              </div>
              <div>
                <dt>Expected NRW relief</dt>
                <dd>
                  {sim.total_expected_nrw_relief_kl_day} kL/day
                  <span className="small-muted">
                    {result.expected_nrw_relief_gain_kl_day === 0
                      ? " (same as live)"
                      : ` (live ${live.total_expected_nrw_relief_kl_day}, ${signed(result.expected_nrw_relief_gain_kl_day)})`}
                  </span>
                </dd>
              </div>
            </dl>

            <div className="table-wrapper" tabIndex={0} role="region" aria-label="Simulated ranking against live">
              <table className="data-table">
                <caption className="visually-hidden">Simulated ranking against the live ranking</caption>
                <thead>
                  <tr>
                    <th scope="col">Simulated</th>
                    <th scope="col">DMA</th>
                    <th scope="col">Live</th>
                    <th scope="col">Score, live to simulated</th>
                    <th scope="col">Crew plan</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((it) => (
                    <tr key={it.dma_id}>
                      <td>#{it.simulated_rank}</td>
                      <td>
                        <button type="button" className="link-btn" onClick={() => onSelectDma(it.dma_id)}>
                          {it.dma_id}
                        </button>
                        <div className="small-muted">{it.dma_name}</div>
                      </td>
                      <td>
                        #{it.live_rank}{" "}
                        {it.rank_delta !== 0 && (
                          <span className={`rank-move ${it.rank_delta > 0 ? "up" : "down"}`}>
                            {it.rank_delta > 0 ? <ArrowUp size={13} aria-hidden="true" /> : <ArrowDown size={13} aria-hidden="true" />}
                            {`${it.rank_delta > 0 ? "up" : "down"} ${Math.abs(it.rank_delta)}`}
                          </span>
                        )}
                      </td>
                      <td>
                        {it.live_priority_score} to {it.simulated_priority_score}
                        {it.score_delta !== 0 && <span className="small-muted">{` (${signed(it.score_delta)})`}</span>}
                      </td>
                      <td>{it.crew_allocation.slot_label}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </section>
    </div>
  );
}
