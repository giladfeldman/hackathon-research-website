// Edge cases found by the second-model review (Sonnet, 2026-12-13).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { readAnswers, score, percentileLabel, isAdminUser, fromThisSite, scaleKeyOf, scoreBreakdown } from '../lib/core.mjs';
import { csvTable, csvCell } from '../lib/store.mjs';

const scale = JSON.parse(readFileSync(new URL('../scales/swls/scale.json', import.meta.url)));
const zeroBased = { ...scale, response: { ...scale.response, min: 0, max: 4 } };

test('a blank, null, empty or true/false answer is never scored as 0 on a scale that starts at 0', () => {
  for (const bad of [null, '', false, true, undefined, '3']) {
    const raw = Object.fromEntries(scale.items.map((it) => [it.id, 2]));
    raw[scale.items[0].id] = bad;
    assert.throws(() => score(zeroBased, readAnswers(zeroBased, raw)), /must be a whole number/, `answer ${JSON.stringify(bad)}`);
  }
  const ok = Object.fromEntries(scale.items.map((it) => [it.id, 0]));
  assert.equal(score(zeroBased, readAnswers(zeroBased, ok)), 0);
});

test('percentiles at the extremes say "more than 99%" / "fewer than 1%", never 100% or 0%', () => {
  const norm = { mean: 20, sd: 5 };
  assert.equal(percentileLabel(40, norm), 'more than 99%');
  assert.equal(percentileLabel(0, norm), 'fewer than 1%');
  assert.equal(percentileLabel(20, norm), 'about 50%');
  assert.equal(percentileLabel(25, norm), 'about 84%');
});

test('the CSV says which questionnaire each row answered, and old-scale answers never sit under the current item columns', () => {
  const ids = scale.items.map((it) => it.id);
  const rows = [
    { person: 'A', invited_by: null, scale: 'Old scale', score: 3.5, answers: { i1: 7, i2: 1 }, updated_at: '2026-12-13T10:00:00Z' },
    { person: 'B', invited_by: 'A', scale: scale.name, score: 25, answers: Object.fromEntries(ids.map((id) => [id, 5])), updated_at: '2026-12-13T11:00:00Z' },
  ];
  const [head, old, cur] = csvTable(rows, ids, scale.name);
  assert.deepEqual(head, ['person', 'invited_by', 'scale', 'score', ...ids, 'other_scale_answers', 'updated_at']);
  assert.equal(old[2], 'Old scale');
  assert.deepEqual(old.slice(4, 4 + ids.length), ids.map(() => ''));
  assert.equal(old[4 + ids.length], JSON.stringify({ i1: 7, i2: 1 }));
  assert.equal(cur[2], scale.name);
  assert.deepEqual(cur.slice(4, 4 + ids.length), ids.map(() => 5));
  assert.equal(cur[4 + ids.length], '');
});

test('admin needs a listed email that the login service has verified', () => {
  const list = 'Owner@Example.com, second@example.com';
  assert.equal(isAdminUser({ email: 'owner@example.com', emailVerified: true }, list), true);
  assert.equal(isAdminUser({ email: 'owner@example.com', emailVerified: false }, list), false);
  assert.equal(isAdminUser({ email: 'owner@example.com' }, list), false);
  assert.equal(isAdminUser({ email: 'someone@example.com', emailVerified: true }, list), false);
  assert.equal(isAdminUser(null, list), false);
  assert.equal(isAdminUser({ email: 'owner@example.com', emailVerified: true }, ''), false);
});

test('CSV cells that a spreadsheet could run as a formula are neutralised, including ones starting with tab or return', () => {
  for (const s of ['=1+1', '+1', '-1', '@SUM(A1)', '\t=1+1', '\r=1+1']) assert.ok(csvCell(s).startsWith(`"'`), JSON.stringify(s));
  assert.equal(csvCell('a"b'), '"a""b"');
  assert.equal(csvCell(null), '""');
  assert.equal(csvCell(25), '"25"');
});

test('the profile explains reverse-worded items: an answer of 7 everywhere shows items 3 and 6 counted as 1, and the score', () => {
  // an invented questionnaire: six statements, answers 1 to 7, two count the other way round, the score is the average
  const made = { response: { min: 1, max: 7 }, scoring: { method: 'mean', min: 1, max: 7 }, items: [1, 2, 3, 4, 5, 6].map((n) => ({ id: `i${n}`, text: `statement ${n}`, reverse: n === 3 || n === 6 })) };
  const answers = Object.fromEntries(made.items.map((it) => [it.id, 7]));
  const b = scoreBreakdown(made, answers);
  assert.deepEqual(b.rows.map((r) => r.counted), [7, 7, 1, 7, 7, 1]);
  assert.deepEqual(b.rows.filter((r) => r.reverse).map((r) => r.id), ['i3', 'i6']);
  assert.equal(b.method, 'mean');
  assert.equal(b.sameAnswerOnMixedItems, true);
  assert.equal(score(made, answers), 5);
  // Varied answers, or a scale with no reversed items, give no warning.
  answers.i3 = 1;
  assert.equal(scoreBreakdown(made, answers).sameAnswerOnMixedItems, false);
  const swls = scale; // no reversed items
  assert.equal(scoreBreakdown(swls, Object.fromEntries(swls.items.map((it) => [it.id, 7]))).sameAnswerOnMixedItems, false);
  // The notice is about MIXED wording: a scale whose items are all reversed gives none, and neither do missing answers.
  const allReversed = { ...made, items: made.items.map((it) => ({ ...it, reverse: true })) };
  assert.equal(scoreBreakdown(allReversed, Object.fromEntries(made.items.map((it) => [it.id, 4]))).sameAnswerOnMixedItems, false);
  assert.equal(scoreBreakdown(made, {}).sameAnswerOnMixedItems, false);
});

test('answers are filed under the scale name plus its scoring rules, so a scoring fix never mixes old scores in', () => {
  const k = scaleKeyOf(scale);
  assert.ok(k.startsWith(`${scale.name} #`), k);
  const flip = structuredClone(scale);
  flip.items[0].reverse = !flip.items[0].reverse;
  const range = structuredClone(scale);
  range.response.max += 1;
  const method = structuredClone(scale);
  method.scoring.method = method.scoring.method === 'sum' ? 'mean' : 'sum';
  const fewer = structuredClone(scale);
  fewer.items.pop();
  for (const [what, s] of [['a reverse key', flip], ['the answer range', range], ['sum vs mean', method], ['the item set', fewer]]) {
    assert.notEqual(scaleKeyOf(s), k, `changing ${what} must change the key`);
  }
  // Wording and descriptions do not change how answers are scored: same key.
  const words = structuredClone(scale);
  words.about = 'changed';
  words.response.labels = words.response.labels.map((l) => l.toUpperCase());
  assert.equal(scaleKeyOf(words), k);
});

test('a request that changes data is accepted only from the site itself', () => {
  const h = (o) => new Headers(o);
  // Accepted: the browser says same-origin, or (older browsers) Origin matches the site's host.
  assert.equal(fromThisSite(h({ 'sec-fetch-site': 'same-origin', host: 'a.vercel.app' })), true);
  assert.equal(fromThisSite(h({ origin: 'https://a.vercel.app', host: 'a.vercel.app' })), true);
  assert.equal(fromThisSite(h({ origin: 'https://a.vercel.app', 'x-forwarded-host': 'a.vercel.app', host: 'internal' })), true);
  // Refused: another site, a sibling subdomain, a missing or broken Origin.
  assert.equal(fromThisSite(h({ 'sec-fetch-site': 'cross-site', origin: 'https://a.vercel.app', host: 'a.vercel.app' })), false);
  assert.equal(fromThisSite(h({ 'sec-fetch-site': 'same-site', host: 'a.vercel.app' })), false);
  assert.equal(fromThisSite(h({ origin: 'https://evil.example', host: 'a.vercel.app' })), false);
  assert.equal(fromThisSite(h({ origin: 'https://b.vercel.app', host: 'a.vercel.app' })), false);
  assert.equal(fromThisSite(h({ host: 'a.vercel.app' })), false);
  assert.equal(fromThisSite(h({ origin: 'null', host: 'a.vercel.app' })), false);
});

test('every route that changes data uses the same-site check', () => {
  // Finds every route file by itself, so a new POST/PUT/PATCH/DELETE route cannot skip the check.
  const app = new URL('../app/', import.meta.url);
  const routes = readdirSync(app, { recursive: true })
    .map((f) => String(f).replace(/\\/g, '/'))
    .filter((f) => /(^|\/)route\.ts$/.test(f) && !f.startsWith('api/auth/'));
  let changing = 0;
  for (const f of routes) {
    const src = readFileSync(new URL(f, app), 'utf8');
    if (!/export\s+(async\s+)?function\s+(POST|PUT|PATCH|DELETE)\b/.test(src)) continue;
    changing++;
    assert.match(src, /fromThisSite\(req\.headers\)/, `${f} changes data but lacks the same-site check`);
  }
  assert.equal(changing, 5, 'expected the 5 known data-changing routes (answers, share, delete-me, and two that exist only on your own computer)');
});
