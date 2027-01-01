import Link from 'next/link';
import { notFound } from 'next/navigation';
import { scale, insights, q, scaleKey } from '@/lib/site';
import { bandFor } from '@/lib/core.mjs';
import { sharedProfile } from '@/lib/store.mjs';
import ScoreLadder from '../../score-ladder';

export const dynamic = 'force-dynamic';

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  return { title: `A ${scale.short || scale.name} profile`, openGraph: { images: [`/p/${code}/card`] } };
}

export default async function Shared({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  const p = await sharedProfile(q, code, scaleKey);
  if (!p) notFound();
  const band = bandFor(insights, p.score);
  return (
    <>
      <h1>Someone shared their {scale.short || scale.name} profile</h1>
      <div className="card">
        <div className="big">{p.score}</div>
        <p className="muted">possible range {scale.scoring.min} to {scale.scoring.max}</p>
        <ScoreLadder value={p.score} />
        {band && <p className="band-callout"><b>{band.label}</b></p>}
      </div>

      {band && (
        <div className="card">
          <p>{band.text}</p>
        </div>
      )}

      <p>Want to see yours? It is {scale.items.length} statements, and your score stays yours.</p>
      <p><Link className="btn" href={`/join/${p.code}`}>Take the questionnaire</Link>{' '}
        <Link className="btn secondary" href="/">Read more first</Link></p>
    </>
  );
}
