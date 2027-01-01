import { NextResponse, type NextRequest } from 'next/server';
import { auth } from '@/lib/auth/server';
import { LOCAL, VISITOR_COOKIE } from '@/lib/local';

// Runs before the listed pages. It finishes a sign-in with Google or GitHub (without it, people return
// to the site still logged out) and sends logged-out visitors back to the home page.
const local = (req: NextRequest) => (req.cookies.get(VISITOR_COOKIE) ? NextResponse.next() : NextResponse.redirect(new URL('/', req.url)));
export default LOCAL ? local : auth.middleware({ loginUrl: '/' });
export const config = { matcher: ['/take', '/me/:path*', '/admin/:path*'] };
