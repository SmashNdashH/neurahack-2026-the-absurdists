import React from "react";
import { ArrowDown, ArrowUp, GitCompareArrows, X } from "lucide-react";

export default function ScenarioDiffStrip({ diff, selectedDmaId, onSelect, onDismiss }) {
  if (!diff) return null;
  const count = diff.changes.length;
  // When something really moved, one-place knock-on shifts collapse into a count instead of a chip each.
  const majors = diff.changes.filter((c) => !c.knockOn);
  const chips = majors.length ? majors : diff.changes;
  const shifted = count - chips.length;
  return (
    <section className="diff-strip" aria-label="What the last replay changed">
      <span className="diff-title">
        <GitCompareArrows size={15} aria-hidden="true" />
        {diff.label}
        <span className="small-muted">
          {count ? `${count} DMA${count === 1 ? "" : "s"} changed` : "no rank or policy change"}
        </span>
      </span>
      {chips.map((c) => {
        const moved = c.from !== c.to;
        const up = c.to < c.from;
        return (
          <button
            key={c.dmaId}
            type="button"
            className="diff-chip"
            aria-current={c.dmaId === selectedDmaId ? "true" : undefined}
            onClick={() => onSelect(c.dmaId)}
          >
            <strong>{c.dmaId}</strong>
            {moved ? (
              <span className={`rank-move ${up ? "up" : "down"}`}>
                {up ? <ArrowUp size={13} aria-hidden="true" /> : <ArrowDown size={13} aria-hidden="true" />}
                {`#${c.from} to #${c.to}`}
              </span>
            ) : (
              <span className="rank-move">{`#${c.to}`}</span>
            )}
            {c.scoreDelta !== 0 && <span className="diff-note">{`${c.scoreDelta > 0 ? "+" : ""}${c.scoreDelta} pts`}</span>}
            {c.notes.length > 0 && <span className="diff-note">{c.notes.join(", ")}</span>}
          </button>
        );
      })}
      {shifted > 0 && <span className="small-muted">{`${shifted} other${shifted === 1 ? "" : "s"} shifted one place`}</span>}
      <button type="button" className="btn" onClick={onDismiss} aria-label="Dismiss change summary">
        <X size={13} aria-hidden="true" />
      </button>
    </section>
  );
}
