// Creates the site's two tables in the Neon database. Safe to run more than once.
// Reads DATABASE_URL from the environment; it is never printed. Normally not needed: scripts/go-online.mjs
// creates the tables itself. Vercel stores DATABASE_URL as a sensitive value, so take it from Neon, not Vercel.
import { neon } from '@neondatabase/serverless';
import { migrate } from '../lib/store.mjs';

if (!process.env.DATABASE_URL) {
  console.error('DATABASE_URL is not set. scripts/go-online.mjs already creates the tables. To run this by hand, put the ' +
    'output of "npx neonctl@9.15.5 connection-string --project-id <your project id>" in DATABASE_URL first (never paste it in chat).');
  process.exit(1);
}
const sql = neon(process.env.DATABASE_URL);
await migrate((text, params) => sql.query(text, params));
const rows = await sql.query(`select table_name from information_schema.tables where table_schema = 'public' and table_name in ('profiles','responses') order by 1`);
console.log(`Tables ready: ${rows.map((r) => r.table_name).join(', ')}`);
if (rows.length !== 2) process.exit(1);
