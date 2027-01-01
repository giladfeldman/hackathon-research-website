import 'server-only';
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { migrate } from './store.mjs';

// One small database in a folder of this kit. The preview reloads the code after every change, so the open database is kept outside it.
const keep = globalThis as unknown as { __localDb?: Promise<any> };

async function open() {
  const { PGlite } = await import('@electric-sql/pglite');
  const folder = process.env.LOCAL_DATA || join(process.cwd(), '..', 'my-work', 'site-data');
  mkdirSync(folder, { recursive: true });
  const db = new PGlite(folder);
  await migrate(async (text: string, params: unknown[] = []) => (await db.query(text, params)).rows);
  return db;
}

export async function localQuery(text: string, params: unknown[] = []): Promise<any[]> {
  keep.__localDb ??= open();
  return (await (await keep.__localDb).query(text, params)).rows;
}
