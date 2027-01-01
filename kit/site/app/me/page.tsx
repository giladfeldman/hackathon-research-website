import Link from 'next/link';
import { redirect } from 'next/navigation';
import { scale, insights, q, currentProfile, siteUrl, isAdmin, scaleKey, averages } from '@/lib/site';
import { MIN_GROUP, bandFor, percentileLabel, percentileVsNorm, scoreBreakdown, positionOf } from '@/lib/core.mjs';
import { getResponse, comparisons } from '@/lib/store.mjs';
import { LOCAL } from '@/lib/local';
import Sources from '../sources';
import Actions from './actions';
import ScoreLadder, { BandList } from '../score-ladder';

export const dynamic = 'force-dynamic';

const capitalise = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

/** Where a score sits on the range, as a percentage from the left end. */
function at(value: number) {
  return `${positionOf(scale, value).toFixed(2)}%`;
}

/** Where the person sits inside a published sample, drawn as a filled bar. */
function PercentileBar({ value, norm }: { value: number; norm: any }) {
  const pct = Math.min(100, Math.max(0, percentileVsNorm(value, norm)));
  return (
    <div className="pct" role="img" aria-label={`${capitalise(percentileLabel(value, norm))} of this sample scored lower than you`}>
      <div className="pct-fill" style={{ width: `${pct}%` }} />
    </div>
  );
}

/** The person and a group average on the same range: dark marker against a grey tick. */
function CompareBar({ value, mean }: { value: number; mean: number }) {
  return (
    <div className="ladder compact">
      <div className="ladder-track">
        <span className="ladder-seg" style={{ width: '100%', background: 'var(--soft-border)' }} />
      </div>
      <span className="ladder-tick ladder-marker" style={{ left: at(value) }} />
      <span className="ladder-tick ladder-norm" style={{ left: at(mean) }} />
    </div>
  );
}

/** Each statement, the answer given, and what it counted as. */
function Breakdown({ answers }: { answers: Record<string, number> }) {
  const b = scoreBreakdown(scale, answers);
  const reversed = b.rows.filter((r) => r.reverse);
  return (
    <>
      <h2>How your score was worked out</h2>
      <p>Your score is the {b.method === 'mean' ? 'average' : 'sum'} of your {b.rows.length} answers
        ({b.min} = {scale.response.labels[0]}, {b.max} = {scale.response.labels[scale.response.labels.length - 1]}).
        {reversed.length > 0 && <> {reversed.length === 1 ? 'One statement is' : `${reversed.length} statements are`} worded
          the other way round (marked ↺), so {reversed.length === 1 ? 'it counts' : 'they count'} in reverse: an
          answer of {b.max} counts as {b.min}. This is how the published scale is scored.</>}</p>
      {b.sameAnswerOnMixedItems && (
        <p className="notice">You gave the same answer ({b.rows[0].answer}) to every statement, including the
          reversed ones, which say the opposite of the others. Agreeing with both kinds pulls the score toward the
          middle. If that is not what you meant, read the ↺ statements again and <Link href="/take">retake the questionnaire</Link>.</p>
      )}
      <table className="breakdown"><tbody>
        {b.rows.map((r, i) => (
          <tr key={r.id}>
            <td>{i + 1}. {r.text}{r.reverse && ' ↺'}</td>
            <td className="n">you: {r.answer}{r.reverse && <> → counts {r.counted}</>}</td>
          </tr>
        ))}
      </tbody></table>
    </>
  );
}

function Group({ title, g, value, empty }: { title: string; g: any; value: number; empty: string }) {
  return (
    <div className="card">
      <b>{title}</b>
      {g.hidden ? (
        <p className="muted">{g.n === 0 ? empty : `${g.n} so far.`} The average appears once {MIN_GROUP} people have
          taken part, so that nobody's own score can be worked out.</p>
      ) : (
        <>
          <p>Average {g.mean} (n = {g.n}{g.waiting > 0 ? `; ${g.waiting} more will count when there are ${MIN_GROUP} new ones` : ''}). You are {value > g.mean ? 'above' : value < g.mean ? 'below' : 'at'} this average.</p>
          <CompareBar value={value} mean={g.mean} />
          <p className="muted legend">Dark marker: your score. Grey tick: the group average.</p>
        </>
      )}
    </div>
  );
}

export default async function Me() {
  const me = await currentProfile();
  if (!me) redirect('/');
  const response = await getResponse(q, me.profile.user_id, scaleKey);
  if (!response) redirect('/take');
  const value = Number(response.score);
  const band = bandFor(insights, value);
  const groups = await comparisons(q, me.profile, scaleKey, MIN_GROUP, averages);
  const invite = `${siteUrl()}/join/${me.profile.invite_code}`;
  const share = `${siteUrl()}/p/${me.profile.invite_code}`;

  return (
    <>
      <h1>Your {scale.short || scale.name} profile</h1>
      <div className="card">
        <div className="big">{value}</div>
        <p className="muted">possible range {scale.scoring.min} to {scale.scoring.max}</p>
        <ScoreLadder value={value} />
        {band && <p className="band-callout"><b>{band.label}</b></p>}
      </div>

      <Breakdown answers={response.answers} />

      {band && (<>
        <h2>What the research says about this range</h2>
        <div className="card">
          <p>{band.text}</p>
          <Sources list={band.sources} />
        </div>
        <details className="card">
          <summary>All the ranges on this scale</summary>
          <BandList highlight={band.label} />
        </details>
      </>)}

      <h2>Compared with published research samples</h2>
      {(scale.norms || []).map((n: any, i: number) => (
        <div className="card" key={i}>
          <b>{n.group}</b>
          <p>Average {n.mean} (SD {n.sd}, n = {n.n}). {capitalise(percentileLabel(value, n))} of this sample scored
            lower than you <span className="muted">(a rough figure: it assumes that most scores lie near the average and few far away, equally on both sides)</span>.</p>
          <PercentileBar value={value} norm={n} />
          <Sources list={[n.source]} />
        </div>
      ))}

      <h2>Compared with people on this site</h2>
      <Group title="Everyone on this site" g={groups.site} value={value} empty="Nobody yet." />
      <Group title="People who joined through your invite link" g={groups.invited} value={value} empty="Nobody has joined through your link yet." />

      <h2>Invite and share</h2>
      <Actions invite={invite} share={share} shared={me.profile.share} local={LOCAL} />

      <p><Link href="/take">Retake the questionnaire</Link>{isAdmin(me.user) && <> · <Link href="/admin">Admin</Link></>}</p>
    </>
  );
}
