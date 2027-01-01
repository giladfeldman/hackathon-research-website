import { NextResponse } from 'next/server';
import { q, currentProfile } from '@/lib/site';
import { setShare } from '@/lib/store.mjs';
import { fromThisSite } from '@/lib/core.mjs';

export async function POST(req: Request) {
  if (!fromThisSite(req.headers)) return NextResponse.json({ error: 'Please use the button on this site.' }, { status: 403 });
  const me = await currentProfile();
  if (!me) return NextResponse.json({ error: 'Please sign in first.' }, { status: 401 });
  const body = await req.json().catch(() => ({}));
  await setShare(q, me.profile.user_id, body.share === true);
  return NextResponse.json({ ok: true });
}
