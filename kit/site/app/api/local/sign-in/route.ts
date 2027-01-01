import { NextResponse } from 'next/server';
import { LOCAL, VISITOR_COOKIE, cleanName } from '@/lib/local';
import { fromThisSite } from '@/lib/core.mjs';

// Only on your own computer: whoever types a name is that visitor. A published site answers "not found".
export async function POST(req: Request) {
  if (!LOCAL) return new Response('Not found', { status: 404 });
  if (!fromThisSite(req.headers)) return NextResponse.json({ error: 'Please use the form on this site.' }, { status: 403 });
  const name = cleanName((await req.json().catch(() => ({}))).name);
  if (!name) return NextResponse.json({ error: 'Please type a name.' }, { status: 400 });
  const res = NextResponse.json({ ok: true });
  res.cookies.set(VISITOR_COOKIE, name, { httpOnly: true, sameSite: 'lax', path: '/' });
  return res;
}

export async function DELETE(req: Request) {
  if (!LOCAL) return new Response('Not found', { status: 404 });
  if (!fromThisSite(req.headers)) return NextResponse.json({ error: 'Please use the button on this site.' }, { status: 403 });
  const res = NextResponse.json({ ok: true });
  res.cookies.set(VISITOR_COOKIE, '', { maxAge: 0, path: '/' });
  return res;
}
