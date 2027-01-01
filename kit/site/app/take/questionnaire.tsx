'use client';
import { useEffect, useState } from 'react';

type Item = { id: string; text: string };

export default function Questionnaire({ items, labels, min }: { items: Item[]; labels: string[]; min: number }) {
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [ready, setReady] = useState(false);
  useEffect(() => setReady(true), []); // until the page works, a click would be lost
  const answered = items.filter((it) => answers[it.id] != null).length;
  const done = answered === items.length;
  const top = min + labels.length - 1;
  const keyHint = min >= 1 && top <= 9 ? `Press ${min}–${top} to answer` : 'Press the number under the label to answer';

  /** A number key picks the answer with that number, the one printed under the label. */
  function pick(itemId: string, key: string) {
    const v = Number(key);
    if (!Number.isInteger(v) || v < min || v > min + labels.length - 1) return false;
    setAnswers((prev) => ({ ...prev, [itemId]: v }));
    return true;
  }

  async function submit() {
    setBusy(true);
    setError('');
    const res = await fetch('/api/answers', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ answers, consent }),
    });
    if (res.ok) window.location.href = '/me';
    else { setError((await res.json().catch(() => ({}))).error || 'Saving failed, please try again.'); setBusy(false); }
  }

  return (
    <div inert={!ready}>
      <div className="progress" role="status" aria-live="polite">
        <div className="progress-head">
          <b>{answered} of {items.length} answered</b>
          <span className="muted">{done ? 'All statements answered' : keyHint}</span>
        </div>
        <div className="progress-track">
          <div className="progress-fill" style={{ width: `${items.length ? (answered / items.length) * 100 : 0}%` }} />
        </div>
      </div>

      {items.map((it, n) => (
        <fieldset key={it.id} className="item" style={{ border: 0, margin: 0 }}
          onKeyDown={(e) => {
            if (e.metaKey || e.ctrlKey || e.altKey) return;
            const t = e.target as HTMLElement;
            if (t?.getAttribute?.('type') === 'checkbox') return;
            if (pick(it.id, e.key)) e.preventDefault();
          }}>
          <legend><span className="qnum" aria-hidden="true">{n + 1}</span>{it.text}</legend>
          <div className="scale">
            {labels.map((label, i) => (
              <label key={i}>
                <input type="radio" name={it.id} checked={answers[it.id] === min + i}
                  onChange={() => setAnswers((prev) => ({ ...prev, [it.id]: min + i }))} />
                <span>{min + i}<br />{label}</span>
              </label>
            ))}
          </div>
        </fieldset>
      ))}

      <label className="card consent">
        <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
        <span>I agree that my answers and score are stored on this site and used, without my name or email,
          in the averages shown to other visitors. Averages are shown only for groups of 5 people or more. I can delete my data at any time.</span>
      </label>

      <div className="sticky-actions">
        <button className="btn" disabled={!done || !consent || busy} onClick={submit}>
          {busy ? 'Saving...' : 'See my profile'}
        </button>
        {!done && <span className="muted">Answer all {items.length} statements to continue.</span>}
        {error && <span role="alert" className="error-text">{error}</span>}
      </div>
    </div>
  );
}
