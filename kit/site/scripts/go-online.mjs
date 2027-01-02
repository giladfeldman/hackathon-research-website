// Puts this site online in one go: Neon database + Neon login (EU), Vercel project (fra1),
// the four settings Vercel needs, the database tables, a published version, and the login's trusted address.
// Safe to run again in the same folder: it goes on with the projects it made (noted in .vercel/kit.json). A project that it did not make is
// never touched, unless you say --reuse. It never prints a secret.
//
//   node scripts/go-online.mjs --admin you@example.com [--name my-profile-site] [--org id] [--reuse]
//
// Before running: `npx --yes neonctl@9.15.5 me` and `npx --yes vercel@65.16.0 whoami` must both work (logged in).
import { spawnSync } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { basename } from 'node:path';
import { migrate } from '../lib/store.mjs';
import { published, isOurs, pickOrg, pickProject, visitorSees } from './address.mjs';

const NEON = 'npx --yes neonctl@9.15.5';
const VERCEL = 'npx --yes vercel@65.16.0';
const REGION = 'aws-eu-central-1';

const args = process.argv.slice(2);
const arg = (k) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : undefined; };
const admin = arg('--admin');
const NOTE = '.vercel/kit.json'; // what this folder made, so that a second run finds it and nothing else
let made = {};
try { made = JSON.parse(readFileSync(NOTE, 'utf8')); } catch { /* the first run */ }
const name = (arg('--name') || made.name || basename(process.cwd())).toLowerCase().replace(/[^a-z0-9-]/g, '-').replace(/^-+|-+$/g, '').slice(0, 50);

function run(cmd, { input, quiet = false } = {}) {
  const r = spawnSync(cmd, { shell: true, input, encoding: 'utf8', maxBuffer: 1 << 24 });
  return { ok: r.status === 0, out: (r.stdout || '').trim(), err: (r.stderr || '').trim() };
}
function step(msg) { console.log(`\n== ${msg}`); }
function fail(msg, detail) {
  console.error(`\nSTOPPED: ${msg}`);
  if (detail) console.error(detail.split('\n').slice(-6).join('\n'));
  process.exit(1);
}
function note(more) {
  made = { ...made, name, ...more };
  mkdirSync('.vercel', { recursive: true });
  writeFileSync(NOTE, JSON.stringify(made));
}
function json(cmd) {
  const r = run(cmd);
  if (!r.ok) return null;
  try { return JSON.parse(r.out); } catch { return null; }
}

if (!admin || !/^[^@\s]+@[^@\s]+$/.test(admin)) fail('give the site owner\'s Google email: node scripts/go-online.mjs --admin you@example.com');
if (made.name && name !== made.name) fail(`this folder already holds the site ${made.name}. Leave --name out to go on with it; for a second site, copy the folder kit/site without its folder .vercel.`);
if (!name) fail('could not make a project name from this folder; pass --name my-profile-site');

step('Checking logins');
if (!run(`${NEON} me -o json`).ok) fail('not logged in to Neon. Run (in the background): npx --yes neonctl@9.15.5 auth, and let the student approve it in the browser.');
if (!run(`${VERCEL} whoami`).ok) fail('not logged in to Vercel. Run (in the background): npx --yes vercel@65.16.0 login, and let the student approve it in the browser.');
console.log('Neon and Vercel: logged in.');

step('Neon database (EU)');
const { org, stop: noOrg } = pickOrg(json(`${NEON} orgs list -o json`), arg('--org') || made.org);
if (noOrg) fail(noOrg);
if (!/^[a-z0-9-]+$/.test(org.id)) fail(`unexpected Neon organization id: ${org.id}`);
const inNeon = json(`${NEON} projects list --org-id ${org.id} -o json`);
const neonPick = pickProject('Neon', Array.isArray(inNeon) ? inNeon : inNeon?.projects, name, made.neon, args.includes('--reuse'));
if (neonPick.stop) fail(neonPick.stop);
const inVercel = json(`${VERCEL} project ls --json --limit 100 --query ${name}`);
const vercelPick = pickProject('Vercel', inVercel?.projects, name, made.vercel, args.includes('--reuse'));
if (vercelPick.stop) fail(vercelPick.stop);
let project = neonPick.project;
if (project) {
  console.log(`Going on with Neon project ${name} (${project.region_id}) of ${org.name}.`);
} else {
  const created = json(`${NEON} projects create --name ${name} --region-id ${REGION} --org-id ${org.id} -o json`);
  project = created?.project;
  if (!project) fail('could not create the Neon project.');
  console.log(`Created Neon project ${name} in ${project.region_id}, of ${org.name}.`);
}
if (project.region_id !== REGION) fail(`the Neon project ${name} is in ${project.region_id}, not the EU (${REGION}). Use another --name.`);
const P = project.id;
// P and the site address below go into shell commands, so only their expected shapes are accepted.
if (!/^[a-z0-9-]+$/.test(String(P))) fail(`unexpected Neon project id: ${P}`);

note({ neon: P, org: org.id });

step('Neon login (Google)');
let status = json(`${NEON} neon-auth status --project-id ${P} -o json`);
if (!status?.base_url) {
  const en = run(`${NEON} neon-auth enable --project-id ${P} -o json`);
  if (!en.ok) fail('could not switch on Neon login.', en.err);
  status = json(`${NEON} neon-auth status --project-id ${P} -o json`);
}
if (!status?.base_url) fail('Neon login is on, but its address could not be read.');
console.log('Neon login is on (Google is ready to use).');

step('Vercel project (Frankfurt)');
const link = run(`${VERCEL} link --yes --project ${name}`);
if (!link.ok) fail('could not link this folder to a Vercel project.', link.err);
let linked = {};
try { linked = JSON.parse(readFileSync('.vercel/project.json', 'utf8')); } catch { /* said below */ }
if (!linked.projectId || (vercelPick.project && linked.projectId !== vercelPick.project.id)) fail('this folder is not linked to the Vercel project that was meant. Nothing was published.');
note({ vercel: linked.projectId });
console.log(`Linked to Vercel project ${name}${vercelPick.project ? '' : ', made now'}.`);

step('Settings for the site (values are never shown)');
const conn = run(`${NEON} connection-string --project-id ${P}`);
if (!conn.ok || !conn.out.startsWith('postgres')) fail('could not read the database address.');
const existing = run(`${VERCEL} env ls production`);
if (!existing.ok) fail('could not read which settings the site already has, so none was changed. Running this again is safe.', existing.err);
const has = (k) => new RegExp(`\\b${k}\\b`).test(existing.out);
const settings = [
  ['DATABASE_URL', conn.out, true],
  ['NEON_AUTH_BASE_URL', status.base_url, false],
  ['ADMIN_EMAILS', admin, false],
];
if (!has('NEON_AUTH_COOKIE_SECRET')) settings.push(['NEON_AUTH_COOKIE_SECRET', randomBytes(32).toString('base64'), true]);
for (const [key, value, secret] of settings) {
  const r = run(`${VERCEL} env add ${key} production --force ${secret ? '--sensitive' : ''}`, { input: value });
  if (!r.ok) fail(`could not save the setting ${key} in Vercel. Running this again is safe.`, (r.err || r.out).replaceAll(value, '(hidden)'));
  console.log(`Saved ${key}.`);
}

step('Database tables');
const { neon } = await import('@neondatabase/serverless');
const sql = neon(conn.out);
await migrate((text, params) => sql.query(text, params));
const tables = await sql.query(`select table_name from information_schema.tables where table_schema = 'public' and table_name in ('profiles','responses')`);
if (tables.length !== 2) fail('the tables were not created.');
console.log('Tables ready: profiles, responses.');

step('Publishing (takes 1-2 minutes)');
const dep = run(`${VERCEL} deploy --prod --yes`);
const text = `${dep.out}\n${dep.err}`;
if (!dep.ok) fail('Vercel could not publish the site.', text);
const { site, id } = published(dep.out, dep.err);
if (!site) fail('the site is published, but Vercel did not say at which address. Look for your project on https://vercel.com/dashboard and open its "Domains"; do not guess the address.', text);
let ours = false;
for (let i = 0; i < 6 && !ours; i++) {
  if (i) await new Promise((r) => setTimeout(r, 5000));
  ours = isOurs(run(`${VERCEL} inspect ${site} --json`), site, name, id);
}
if (!ours) fail(`Vercel does not confirm that ${site} is your site (or the connection was lost), so the login was not opened for it. Do not sign in there. Wait two minutes and run this again.`);
console.log(`Published at ${site} (checked: Vercel says it is yours)`);

step('Allow the login to return to this address');
const domains = json(`${NEON} neon-auth domain list --project-id ${P} -o json`);
if (!Array.isArray(domains)) fail('could not read which addresses the login trusts. Run this again before anybody signs in.');
const guessed = `https://${name}.vercel.app`; // version 1.0.0 of this kit could add this address although it is somebody else's
if (guessed !== site && domains.some((d) => (d.domain || '').replace(/\/$/, '') === guessed) && !isOurs(run(`${VERCEL} inspect ${guessed} --json`), guessed, name)) {
  const del = run(`${NEON} neon-auth domain delete ${guessed} --project-id ${P} -o json`);
  if (!del.ok) fail(`the login still trusts ${guessed}, which is not your site. Remove it: npx --yes neonctl@9.15.5 neon-auth domain delete ${guessed} --project-id ${P}`);
  console.log(`Removed ${guessed} from the login: Vercel does not know it as yours.`);
}
if (domains.some((d) => (d.domain || '').replace(/\/$/, '') === site)) {
  console.log('Already allowed.');
} else {
  const dom = run(`${NEON} neon-auth domain add ${site} --project-id ${P} -o json`);
  if (!dom.ok) fail('could not add the site address to Neon login.', dom.err || dom.out);
  console.log('Done.');
}

step('Checking the published site');
let res = null;
for (let i = 0; i < 6 && res?.status !== 200; i++) { // one lost answer is no broken site
  if (i) await new Promise((r) => setTimeout(r, 5000));
  res = await fetch(site, { redirect: 'manual' }).catch(() => null);
}
const problem = visitorSees(res?.status || 0);
if (problem) fail(`the site is published at ${site}, but it ${problem}.`);
console.log(`The site answers (200).\n\nYOUR SITE: ${site}\nSign in with Google there. Admin page (for ${admin} only): ${site}/admin`);
