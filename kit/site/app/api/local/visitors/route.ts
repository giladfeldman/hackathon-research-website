import { NextResponse } from 'next/server';
import { q, scale, scaleKey } from '@/lib/site';
import { LOCAL, cleanName } from '@/lib/local';
import { ensureProfile, saveResponse } from '@/lib/store.mjs';
import { score, readAnswers, fromThisSite } from '@/lib/core.mjs';

// Only on your own computer: invented visitors for Part 3 of the guide. [{name, answers: {i1: 3, ...}}, ...]
export async function POST(req: Request) {
  if (!LOCAL) return new Response('Not found', { status: 404 });
  if (!fromThisSite(req.headers)) return NextResponse.json({ error: 'Only the menu of this kit may do this.' }, { status: 403 });
  const list = await req.json().catch(() => null);
  if (!Array.isArray(list)) return NextResponse.json({ error: 'a list is needed' }, { status: 400 });
  const scores: number[] = [];
  for (const v of list) {
    const id = `local-${cleanName(v.name)}`;
    const answers = readAnswers(scale, v.answers);
    await ensureProfile(q, id, undefined);
    scores.push(score(scale, answers));
    await saveResponse(q, id, answers, scores[scores.length - 1], scaleKey);
  }
  return NextResponse.json({ ok: true, scores });
}
