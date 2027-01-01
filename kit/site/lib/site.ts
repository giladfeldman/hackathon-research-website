import 'server-only';
import { cookies } from 'next/headers';
import { neon } from '@neondatabase/serverless';
import { auth } from './auth/server';
import { ensureProfile } from './store.mjs';
import { LOCAL, VISITOR_COOKIE, cleanName } from './local';
import { localQuery } from './local-db';
import { isAdminUser, scaleKeyOf } from './core.mjs';
import scaleFile from '../scale.json';
import insightsFile from '../insights.json';
import settings from '../site.json';

export const scale: any = scaleFile;
/** Which scale (and scoring rule) a stored response belongs to. Responses to any other are ignored. */
export const scaleKey: string = scaleKeyOf(scaleFile);
export const insights: any = insightsFile;

/** How averages of groups are shown: 'every' = after every new person, 'steps' = only for the first 5, 10, 15 ... people, so that one
 *  new person cannot be worked out. A published site always uses 'steps'; site.json counts only on your own computer. */
export const averages: string = LOCAL ? settings.averages : 'steps';

let sqlClient: ReturnType<typeof neon> | null = null;
/** Run one SQL statement on the Neon database. */
export async function q(text: string, params: unknown[] = []): Promise<any[]> {
  if (LOCAL) return localQuery(text, params);
  if (!process.env.DATABASE_URL) throw new Error('DATABASE_URL is not set');
  sqlClient ??= neon(process.env.DATABASE_URL);
  return (await sqlClient.query(text, params)) as any[];
}

export async function currentUser(): Promise<{ id: string; name?: string | null; email?: string | null; emailVerified?: boolean | null } | null> {
  if (LOCAL) {
    const name = cleanName((await cookies()).get(VISITOR_COOKIE)?.value);
    return name ? { id: `local-${name}`, name } : null;
  }
  const { data } = await auth.getSession();
  return (data?.user as any) ?? null;
}

/** The signed-in person's profile, created on first visit (with the invite code they arrived with). */
export async function currentProfile() {
  const user = await currentUser();
  if (!user) return null;
  const ref = (await cookies()).get('ref')?.value;
  const profile = await ensureProfile(q, String(user.id), ref);
  return { user, profile };
}

/** On your own computer everyone is the owner. Online: true only for a signed-in person whose verified email is on ADMIN_EMAILS (see isAdminUser). */
export function isAdmin(user?: { email?: string | null; emailVerified?: boolean | null } | null) {
  if (LOCAL) return !!user;
  return isAdminUser(user, process.env.ADMIN_EMAILS);
}

export function siteUrl() {
  if (process.env.SITE_URL) return process.env.SITE_URL.replace(/\/$/, '');
  if (process.env.VERCEL_PROJECT_PRODUCTION_URL) return `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}`;
  return 'http://127.0.0.1:3000';
}
