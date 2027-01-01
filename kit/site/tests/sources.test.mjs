// Offline tests of the source checker, with Crossref answers given by hand.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { compareWithCrossref, checkSource } from '../lib/sources.mjs';

const work = (title, year, subtitle) => ({ title: [title], subtitle: subtitle ? [subtitle] : [], issued: { 'date-parts': [[year]] } });

test('matching title and year pass', () => {
  assert.ok(compareWithCrossref({ title: 'The Satisfaction With Life Scale', year: 1985 }, work('The Satisfaction With Life Scale', 1985)).ok);
});
test('a subtitle stored apart by Crossref still matches', () => {
  const r = compareWithCrossref(
    { title: 'False-positive psychology: Undisclosed flexibility in data collection and analysis allows presenting anything as significant', year: 2011 },
    work('False-Positive Psychology', 2011, 'Undisclosed Flexibility in Data Collection and Analysis Allows Presenting Anything as Significant'));
  assert.ok(r.ok, r.reason);
});
test('a wrong title fails', () => {
  assert.ok(!compareWithCrossref({ title: 'The need for cognition', year: 1985 }, work('The Satisfaction With Life Scale', 1985)).ok);
});
test('a wrong year fails; one year apart (online first) passes', () => {
  assert.ok(!compareWithCrossref({ title: 'The need for cognition', year: 2004 }, work('The need for cognition', 1982)).ok);
  assert.ok(compareWithCrossref({ title: 'The need for cognition', year: 1983 }, work('The need for cognition', 1982)).ok);
});
test('an unknown DOI and a network failure both fail, never pass', async () => {
  const notFound = async () => ({ status: 404, ok: false });
  assert.equal((await checkSource({ doi: '10.9999/x', title: 't', year: 2020 }, notFound)).ok, false);
  const offline = async () => { throw new Error('ENOTFOUND'); };
  assert.equal((await checkSource({ doi: '10.9999/x', title: 't', year: 2020 }, offline)).ok, false);
  const busy = async () => ({ status: 503, ok: false });
  assert.equal((await checkSource({ doi: '10.9999/x', title: 't', year: 2020 }, busy)).ok, false);
});
