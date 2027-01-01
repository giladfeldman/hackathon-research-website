import { NextResponse } from 'next/server';
import { isCode } from '@/lib/core.mjs';

// Invite links look like https://your-site/join/abc2def. We remember the code for 30 days,
// and when the person signs in for the first time it is saved as "invited by".
export async function GET(req: Request, { params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  const res = NextResponse.redirect(new URL('/', req.url));
  if (isCode(code)) res.cookies.set('ref', code, { maxAge: 60 * 60 * 24 * 30, httpOnly: true, sameSite: 'lax', path: '/' });
  return res;
}
