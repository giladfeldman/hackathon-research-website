import { NextResponse } from 'next/server';
import { q, currentUser } from '@/lib/site';
import { LOCAL } from '@/lib/local';
import { deleteEverything } from '@/lib/store.mjs';
import { fromThisSite } from '@/lib/core.mjs';

export async function POST(req: Request) {
  if (!fromThisSite(req.headers)) return NextResponse.json({ error: 'Please use the button on this site.' }, { status: 403 });
  const user = await currentUser();
  if (!user) return NextResponse.json({ error: 'Please sign in first.' }, { status: 401 });
  await deleteEverything(q, String(user.id), { deleteLogin: !LOCAL });
  return NextResponse.json({ ok: true });
}
