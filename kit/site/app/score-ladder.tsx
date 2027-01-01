import { scale, insights } from '@/lib/site';
import { ladderSegments, positionOf, bandColor } from '@/lib/core.mjs';

// The whole score range as one bar. Every band sits in its own place, the published sample's
// average is a grey tick, and the person's own score is the dark marker. Everything comes from
// scale.json and insights.json, so the drawing follows the scale the site is using.

/** Where a score sits on the range, as a percentage from the left end. */
function at(value: number) {
  return `${positionOf(scale, value).toFixed(2)}%`;
}

export default function ScoreLadder({ value }: { value?: number }) {
  const segments = ladderSegments(scale, insights);
  const norm = scale.norms?.[0];
  return (
    <div className="ladder">
      <div className="ladder-track">
        {segments.map((s) => (
          <span key={s.label} className="ladder-seg" style={{ width: `${s.width}%`, background: bandColor(s.step) }} />
        ))}
      </div>
      {norm && <span className="ladder-tick ladder-norm" style={{ left: at(norm.mean) }} />}
      {value != null && <span className="ladder-tick ladder-marker" style={{ left: at(value) }} />}
      <div className="ladder-legend">
        <span>{scale.scoring.min}</span>
        <span className="muted">
          {value != null ? 'Your score is the dark marker' : 'All possible scores, range by range'}
          {norm ? ` · the grey tick is the published average (${norm.mean})` : ''}
        </span>
        <span>{scale.scoring.max}</span>
      </div>
    </div>
  );
}

/** The same bands as words, so a visitor can see what the score could mean before answering. */
export function BandList({ highlight }: { highlight?: string }) {
  const segments = ladderSegments(scale, insights);
  return (
    <ul className="band-list">
      {segments.map((s) => (
        <li key={s.label} className="band-row" data-current={highlight === s.label ? 'yes' : undefined}>
          <span className="band-swatch" style={{ background: bandColor(s.step) }} aria-hidden="true" />
          <span><b>{s.label}</b></span>
          <span className="muted">{s.from}–{s.to}</span>
        </li>
      ))}
    </ul>
  );
}
