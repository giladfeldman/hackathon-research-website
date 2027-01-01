// Runs the site's real SQL on an in-memory Postgres (PGlite): no Neon, no cost.
import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { PGlite } from '@electric-sql/pglite';
import { migrate, ensureProfile, saveResponse, getResponse, comparisons, setShare, sharedProfile, deleteEverything, adminCounts, exportRows } from '../lib/store.mjs';

let db, q;
beforeEach(async () => {
  db = new PGlite();
  q = async (text, params = []) => (await db.query(text, params)).rows;
  // Stand-in for the login table Neon creates.
  await q('create schema neon_auth');
  await q('create table neon_auth."user" (id uuid primary key, email text)');
  await migrate(q);
});

const K = 'Satisfaction With Life Scale';
const uid = (n) => `00000000-0000-0000-0000-${String(n).padStart(12, '0')}`;
async function person(n, ref, scoreValue) {
  await q('insert into neon_auth."user" (id, email) values ($1, $2)', [uid(n), `p${n}@example.test`]);
  const p = await ensureProfile(q, uid(n), ref);
  if (scoreValue != null) await saveResponse(q, uid(n), { i1: 1 }, scoreValue, K);
  return p;
}

test('migrate can run twice', async () => {
  await migrate(q);
});

test('a profile is created once, with an invite code', async () => {
  const a = await person(1);
  const again = await ensureProfile(q, uid(1));
  assert.equal(a.invite_code, again.invite_code);
  assert.equal(a.invited_by, null);
});

test('invite attribution: joining with a code records the inviter; bad or own codes are ignored', async () => {
  const a = await person(1);
  const b = await person(2, a.invite_code);
  assert.equal(b.invited_by, a.invite_code);
  const c = await person(3, 'zzzzzzz'); // well-formed, but nobody has it
  assert.equal(c.invited_by, null);
  const d = await person(4, "'; drop table profiles; --");
  assert.equal(d.invited_by, null);
  // A returning person keeps their first inviter.
  const again = await ensureProfile(q, uid(2), c.invite_code);
  assert.equal(again.invited_by, a.invite_code);
});

test('a person cannot be their own inviter', async () => {
  const a = await person(1);
  await q('delete from profiles where user_id = $1', [uid(1)]);
  const a2 = await ensureProfile(q, uid(1), a.invite_code); // their old code no longer exists
  assert.equal(a2.invited_by, null);
});

test('answers are saved and can be retaken', async () => {
  await person(1, null, 20);
  await saveResponse(q, uid(1), { i1: 7 }, 30, K);
  const r = await getResponse(q, uid(1), K);
  assert.equal(r.score, 30);
  assert.equal(r.answers.i1, 7);
});

test('comparisons: site and invitee averages appear only from 5 people', async () => {
  const a = await person(1, null, 10);
  for (let i = 2; i <= 4; i++) await person(i, a.invite_code, 20);
  let c = await comparisons(q, a, K);
  assert.deepEqual(c.site, { n: 4, waiting: 0, hidden: true });
  assert.deepEqual(c.invited, { n: 3, waiting: 0, hidden: true });
  await person(5, a.invite_code, 20);
  await person(6, a.invite_code, 20);
  c = await comparisons(q, a, K);
  assert.equal(c.site.hidden, false);
  assert.deepEqual([c.site.n, c.site.waiting], [5, 1]); // the sixth person counts when there are ten
  assert.equal(c.invited.n, 5);
  assert.equal(c.invited.mean, 20);
  // People who joined but have not finished do not count.
  await person(7, a.invite_code);
  c = await comparisons(q, a, K);
  assert.equal(c.invited.n, 5);
});

test('nobody can be worked out from a change of an average: joining, leaving, answering again, and both at once', async () => {
  const a = await person(1, null, 30);
  for (const [n, s] of [[2, 41], [3, 25], [4, 36], [5, 33]]) await person(n, null, s);
  const seen = async () => { const { site } = await comparisons(q, a, K); return [site.mean, site.n, site.waiting]; };
  assert.deepEqual(await seen(), [33, 5, 0]);
  await person(6, null, 19);
  assert.deepEqual(await seen(), [33, 5, 1]);
  await deleteEverything(q, uid(2)); // one of the first five leaves: the sixth must not move up into the average
  assert.deepEqual(await seen(), [33, 5, 1]);
  await saveResponse(q, uid(3), { i1: 1 }, 60, K); // one of the first five answers again
  assert.deepEqual(await seen(), [33, 5, 1]);
  for (const n of [7, 8, 9]) await person(n, null, 40);
  assert.deepEqual(await seen(), [33, 5, 4]);
  await saveResponse(q, uid(6), { i1: 1 }, 20, K); // somebody who waits and answers again counts with the new answers
  await person(10, null, 40);
  assert.deepEqual(await seen(), [(165 + 180) / 10, 10, 0]);
  const c = await comparisons(q, a, K);
  assert.ok(!('sd' in c.site));
});

test('the average of invited people is fixed in the same way, and goes when the inviter leaves', async () => {
  const a = await person(1, null, 30);
  for (let n = 2; n <= 7; n++) await person(n, a.invite_code, 20 + n);
  const before = (await comparisons(q, a, K)).invited;
  assert.deepEqual([before.mean, before.n, before.waiting], [24, 5, 1]);
  await deleteEverything(q, uid(2));
  assert.deepEqual((await comparisons(q, a, K)).invited, before);
  await deleteEverything(q, uid(1));
  assert.equal((await q("select * from group_averages where owner <> ''")).length, 0);
});

test('with a new average after every person, for the lesson only, the newest one can be worked out', async () => {
  const a = await person(1, null, 30);
  for (const [n, s] of [[2, 41], [3, 25], [4, 36], [5, 33]]) await person(n, null, s);
  const five = (await comparisons(q, a, K, 5, 'every')).site;
  await person(6, null, 19);
  const six = (await comparisons(q, a, K, 5, 'every')).site;
  assert.equal(Math.round(6 * six.mean - 5 * five.mean), 19);
});

test('two visitors who look at the same moment never count somebody twice', async () => {
  const a = await person(1, null, 30);
  for (const [n, s] of [[2, 41], [3, 25], [4, 36], [5, 33]]) await person(n, null, s);
  await Promise.all([1, 2, 3, 4].map(() => comparisons(q, a, K)));
  assert.equal((await comparisons(q, a, K)).site.n, 5);
});

test('share page shows nothing until the person switches sharing on', async () => {
  const a = await person(1, null, 25);
  assert.equal(await sharedProfile(q, a.invite_code, K), null);
  await setShare(q, uid(1), true);
  assert.deepEqual(await sharedProfile(q, a.invite_code, K), { code: a.invite_code, score: 25 });
  await setShare(q, uid(1), false);
  assert.equal(await sharedProfile(q, a.invite_code, K), null);
  assert.equal(await sharedProfile(q, 'not a code', K), null);
});

test('delete my data removes answers, profile and login, and unlinks invitees without deleting them', async () => {
  const a = await person(1, null, 25);
  await person(2, a.invite_code, 15);
  await deleteEverything(q, uid(1));
  assert.equal((await q('select * from profiles where user_id = $1', [uid(1)])).length, 0);
  assert.equal((await q('select * from responses where user_id = $1', [uid(1)])).length, 0);
  assert.equal((await q('select * from neon_auth."user" where id = $1', [uid(1)])).length, 0);
  const [b] = await q('select * from profiles where user_id = $1', [uid(2)]);
  assert.equal(b.invited_by, null);
  assert.equal((await getResponse(q, uid(2), K)).score, 15);
});

test('delete my data is all or nothing: if the login step fails, nothing is deleted or unlinked', async () => {
  const a = await person(1, null, 25);
  await person(2, a.invite_code, 15);
  await q('drop table neon_auth."user"'); // makes the last step fail
  await assert.rejects(deleteEverything(q, uid(1)));
  assert.equal((await q('select * from profiles where user_id = $1', [uid(1)])).length, 1);
  assert.equal((await getResponse(q, uid(1), K)).score, 25);
  const [b] = await q('select * from profiles where user_id = $1', [uid(2)]);
  assert.equal(b.invited_by, a.invite_code);
});

test('delete my data without the login step leaves the login record', async () => {
  await person(1, null, 25);
  await deleteEverything(q, uid(1), { deleteLogin: false });
  assert.equal((await q('select * from profiles where user_id = $1', [uid(1)])).length, 0);
  assert.equal((await q('select * from neon_auth."user" where id = $1', [uid(1)])).length, 1);
});

test('admin counts and export hold no names or emails', async () => {
  const a = await person(1, null, 25);
  await person(2, a.invite_code, 15);
  await person(3);
  assert.deepEqual(await adminCounts(q, K), { people: 3, completed: 2, invited: 1 });
  const rows = await exportRows(q);
  assert.equal(rows.length, 2);
  for (const r of rows) assert.deepEqual(Object.keys(r).sort(), ['answers', 'invited_by', 'person', 'scale', 'score', 'updated_at']);
  assert.ok(!JSON.stringify(rows).includes('@'));
});

test('after a scale switch, old answers never reach the profile, averages, share page or admin count', async () => {
  const OLD = 'Old scale', NEW = 'New scale';
  const a = await person(1);
  await saveResponse(q, uid(1), { i1: 7 }, 25, OLD);
  for (let n = 2; n <= 6; n++) { await person(n, a.invite_code); await saveResponse(q, uid(n), { i1: 1 }, 30, OLD); }
  await setShare(q, uid(1), true);
  // every reader, asked about the new scale, sees nothing from the old one
  assert.equal(await getResponse(q, uid(1), NEW), null);
  const c = await comparisons(q, a, NEW);
  assert.equal(c.site.n, 0);
  assert.equal(c.invited.n, 0);
  assert.equal(await sharedProfile(q, a.invite_code, NEW), null);
  assert.equal((await adminCounts(q, NEW)).completed, 0);
  // the old scale's rows are still there, labelled, for the owner's export
  assert.equal((await comparisons(q, a, OLD)).invited.n, 5);
  assert.ok((await exportRows(q)).every((r) => r.scale === OLD));
  // retaking under the new scale replaces the old answer
  await saveResponse(q, uid(1), { i1: 3 }, 3, NEW);
  assert.equal((await getResponse(q, uid(1), NEW)).score, 3);
  assert.equal(await getResponse(q, uid(1), OLD), null);
});

test('a response cannot be saved without saying which scale it answers', async () => {
  await person(1);
  await assert.rejects(() => saveResponse(q, uid(1), { i1: 1 }, 1));
});
