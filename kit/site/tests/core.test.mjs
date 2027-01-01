import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { validateScale, score, bandFor, percentileVsNorm, normalCdf, scoreOfGroup, newCode, isCode, allSources } from '../lib/core.mjs';

const load = (f) => JSON.parse(readFileSync(new URL(`../scales/swls/${f}`, import.meta.url), 'utf8')); // fixed example, so tests pass whichever scale the site uses
const scale = load('scale.json');
const insights = load('insights.json');
const clone = (x) => structuredClone(x);

test('the shipped example scale passes validation', () => {
  assert.deepEqual(validateScale(scale, insights), []);
});

test('scoring: sum, and a reverse-keyed item is flipped', () => {
  const all = Object.fromEntries(scale.items.map((it) => [it.id, 7]));
  assert.equal(score(scale, all), 35);
  const s2 = clone(scale);
  s2.items[0].reverse = true; // 7 on a reverse item counts as 1
  assert.equal(score(s2, all), 29);
  const s3 = clone(scale);
  s3.scoring = { method: 'mean', min: 1, max: 7 };
  assert.equal(score(s3, { i1: 1, i2: 2, i3: 3, i4: 4, i5: 5 }), 3);
});

test('scoring refuses missing or out-of-range answers', () => {
  assert.throws(() => score(scale, { i1: 1 }), /i2/);
  assert.throws(() => score(scale, { i1: 8, i2: 1, i3: 1, i4: 1, i5: 1 }), /i1/);
  assert.throws(() => score(scale, { i1: 2.5, i2: 1, i3: 1, i4: 1, i5: 1 }), /whole number/);
});

test('every possible score falls in exactly one band', () => {
  for (let v = scale.scoring.min; v <= scale.scoring.max; v++) {
    const hits = insights.bands.filter((b) => v >= b.from && v <= b.to);
    assert.equal(hits.length, 1, `score ${v}`);
    assert.equal(bandFor(insights, v), hits[0]);
  }
});

// One test per rule in validateScale, each shown failing on a broken file.
const broken = {
  'missing licence': (s) => { delete s.licence; },
  'wrong scoring range': (s) => { s.scoring.max = 30; },
  'labels do not match points': (s) => { s.response.labels.pop(); },
  'duplicate item id': (s) => { s.items[1].id = 'i1'; },
  'reverse not boolean': (s) => { s.items[0].reverse = 'no'; },
  'norm without source': (s) => { delete s.norms[0].source; },
  'norm mean outside range': (s) => { s.norms[0].mean = 50; },
  'norm sd zero': (s) => { s.norms[0].sd = 0; },
  'scale source without doi or url': (s) => { delete s.source.doi; },
};
for (const [name, breakIt] of Object.entries(broken)) {
  test(`validation catches: ${name}`, () => {
    const s = clone(scale);
    breakIt(s);
    assert.ok(validateScale(s, insights).length > 0);
  });
}
const brokenBands = {
  'gap between bands': (i) => { i.bands[1].from = 11; },
  'overlapping bands': (i) => { i.bands[1].from = 9; },
  'bands do not reach the maximum': (i) => { i.bands.at(-1).to = 34; },
  'band without a source': (i) => { i.bands[2].sources = []; },
  'band source without year': (i) => { delete i.bands[0].sources[0].year; },
};
for (const [name, breakIt] of Object.entries(brokenBands)) {
  test(`validation catches: ${name}`, () => {
    const i = clone(insights);
    breakIt(i);
    assert.ok(validateScale(scale, i).length > 0);
  });
}

test('percentile against a norm', () => {
  assert.equal(percentileVsNorm(23.5, scale.norms[0]), 50);
  assert.equal(percentileVsNorm(23.5 + 6.43, scale.norms[0]), 84);
  assert.ok(Math.abs(normalCdf(1.959964) - 0.975) < 1e-6);
});

test('groups smaller than 5 are hidden, from 5 they are shown', () => {
  assert.deepEqual(scoreOfGroup([10, 20, 30, 40]), { n: 4, waiting: 0, hidden: true });
  assert.deepEqual(scoreOfGroup([10, 20, 30, 40, 50]), { n: 5, waiting: 0, hidden: false, mean: 30 }); // and no standard deviation
});

test('invite codes are 7 readable characters', () => {
  for (let i = 0; i < 200; i++) assert.ok(isCode(newCode()));
  assert.ok(!isCode('abc'));
  assert.ok(!isCode('abcdef0')); // 0 is never used
  assert.ok(!isCode("x'; drop"));
});

test('allSources removes duplicates', () => {
  const list = allSources(scale, insights);
  assert.equal(list.length, 2);
});
