import { notFound } from 'next/navigation';
import { q, currentUser, isAdmin, scaleKey, scale, insights } from '@/lib/site';
import { adminCounts } from '@/lib/store.mjs';

export const dynamic = 'force-dynamic';

// Only for emails listed in the ADMIN_EMAILS setting on Vercel.
export default async function Admin() {
  const user = await currentUser();
  if (!isAdmin(user)) notFound();
  const c = await adminCounts(q, scaleKey);
  return (
    <>
      <h1>Admin</h1>
      <div className="card">
        <p>{c.people} profiles created · {c.completed} completed the questionnaire · {c.invited} joined through an invite link</p>
      </div>

      <div className="card">
        <b>Live questionnaire</b>
        <p>{scale.name} · {scale.items.length} statements · score {scale.scoring.min} to {scale.scoring.max} ·
          {insights.bands.length} ranges</p>
        <p className="muted">Answers are stored with this label, so answers to an earlier questionnaire are never
          read as answers to this one: <code>{scaleKey}</code></p>
      </div>

      <div className="card">
        <b>Download the answers</b>
        <p className="muted">A CSV with one row per person: their invite code, the invite code they joined through,
          the questionnaire they answered, their score, each answer, and the date. It holds no names and no email
          addresses.</p>
        <p><a className="btn" href="/api/admin/export">Download answers (CSV)</a></p>
      </div>
    </>
  );
}
