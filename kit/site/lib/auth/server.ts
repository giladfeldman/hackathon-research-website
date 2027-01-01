import { createNeonAuth } from '@neon/auth/next/server';
import { LOCAL } from '../local';

// Login is run by Neon Auth (Google ready out of the box; GitHub after you register a GitHub app).
// On your own computer there is no login service: lib/site.ts then uses the name that you typed.
export const auth: ReturnType<typeof createNeonAuth> = LOCAL
  ? (null as any)
  : createNeonAuth({
      baseUrl: process.env.NEON_AUTH_BASE_URL!,
      cookies: { secret: process.env.NEON_AUTH_COOKIE_SECRET! },
    });
