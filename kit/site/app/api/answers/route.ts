import { NextResponse } from 'next/server';
import { scale, q, currentProfile, scaleKey } from '@/lib/site';
import { score, readAnswers, fromThisSite } from '@/lib/core.mjs';
import { saveResponse } from '@/lib/store.mjs';

export async function POST(req: Request) {
  if (!fromThisSite(req.headers)) return NextResponse.json({ error: 'Please use the form on this site.' }, { status: 403 });
  const me = await currentProfile();
  if (!me) return NextResponse.json({ error: 'Please sign in first.' }, { status: 401 });
  const body = await req.json().catch(() => null);
  if (!body?.consent) return NextResponse.json({ error: 'Please tick the consent box.' }, { status: 400 });
  // Keep only this scale's items, so nothing else can be stored through this form.
  const answers = readAnswers(scale, body.answers);
  let value: number;
  try {
    value = score(scale, answers);
  } catch (e) {
    return NextResponse.json({ error: String((e as Error).message) }, { status: 400 });
  }
  await saveResponse(q, me.profile.user_id, answers, value, scaleKey);
  return NextResponse.json({ ok: true });
}
