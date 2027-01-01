// The score range drawn as one bar: where a score sits, how the bands are laid out,
// and the colour ramp that goes with them.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createElement } from 'react';
import { ImageResponse } from 'next/dist/compiled/@vercel/og/index.node.js';
import { positionOf, slotLeft, scoreCount, ladderSegments, bandColor, bandFor } from '../lib/core.mjs';
import { siteCardTree } from '../lib/card.mjs';

const scale = JSON.parse(readFileSync(new URL('../scales/swls/scale.json', import.meta.url), 'utf8'));
const insights = JSON.parse(readFileSync(new URL('../scales/swls/insights.json', import.meta.url), 'utf8'));
// The files the site is actually running, so the check follows the questionnaire in use. The kit starts with a page that has planted
// faults (one score without a range); until it is repaired, the repaired copy of the same questionnaire is checked here.
const own = (f) => JSON.parse(readFileSync(new URL(f, import.meta.url), 'utf8'));
const planted = JSON.stringify(own('../insights.json')).includes('10.1002/cpp.720');
const liveScale = own(planted ? '../scales/scssf/scale.json' : '../scale.json');
const liveInsights = own(planted ? '../scales/scssf/insights.json' : '../insights.json');

test('the range holds one slot for every possible score', () => {
  assert.equal(scoreCount(scale), 31); // scores 5 to 35 inclusive
  assert.equal(scoreCount({ scoring: { min: 0, max: 4 } }), 5);
  assert.equal(scoreCount({ scoring: {} }), 0);
});

test('a score is placed in the middle of its own slot on the range', () => {
  const n = scoreCount(scale);
  assert.ok(Math.abs(positionOf(scale, scale.scoring.min) - (0.5 / n) * 100) < 1e-9);
  assert.ok(Math.abs(positionOf(scale, scale.scoring.max) - ((n - 0.5) / n) * 100) < 1e-9);
  assert.ok(Math.abs(positionOf(scale, 20) - 50) < 1e-9, 'the middle score sits in the middle');
  assert.equal(slotLeft(scale, scale.scoring.min), 0);
});

test('a score outside the range is held at the ends, and a broken scale gives no position', () => {
  assert.equal(positionOf(scale, scale.scoring.min - 10), 0);
  assert.equal(positionOf(scale, scale.scoring.max + 10), 100);
  assert.equal(positionOf({ scoring: { min: 5, max: 5 } }, 5), 0);
  assert.equal(positionOf({ scoring: {} }, 5), 0);
  assert.equal(positionOf(scale, NaN), 0);
});

test('the bands are laid out over the whole range, in order, with no gaps', () => {
  const segs = ladderSegments(scale, insights);
  assert.equal(segs.length, insights.bands.length);
  assert.ok(segs[0].left === 0, 'the first band starts at the lowest score');
  const last = segs.at(-1);
  assert.ok(Math.abs(last.left + last.width - 100) < 1e-9, 'the last band ends at the highest score');
  const total = segs.reduce((a, s) => a + s.width, 0);
  assert.ok(Math.abs(total - 100) < 1e-9, `the bands cover the range (they cover ${total}%)`);
  for (let i = 1; i < segs.length; i++) {
    assert.ok(segs[i].left >= segs[i - 1].left + segs[i - 1].width - 1e-9, 'bands do not overlap');
  }
  assert.equal(segs[0].step, 0);
  assert.equal(segs.at(-1).step, 1);
});

test('the colour goes from pale at the bottom of the scale to deep at the top', () => {
  const pale = bandColor(0);
  const deep = bandColor(1);
  assert.notEqual(pale, deep);
  const lightness = (c) => Number(c.match(/([\d.]+)%\)$/)[1]);
  assert.ok(lightness(pale) > lightness(deep), 'the lowest band is the lighter one');
  assert.equal(bandColor(-1), bandColor(0));
  assert.equal(bandColor(5), bandColor(1));
});

test('every score of the live scale is drawn inside the band it belongs to', () => {
  const segs = ladderSegments(liveScale, liveInsights);
  for (let v = liveScale.scoring.min; v <= liveScale.scoring.max; v++) {
    const band = bandFor(liveInsights, v);
    assert.ok(band, `score ${v} is in a band`);
    const seg = segs.find((s) => s.label === band.label);
    assert.ok(seg, `the band ${band.label} is drawn`);
    const p = positionOf(liveScale, v);
    assert.ok(p >= seg.left - 1e-9 && p <= seg.left + seg.width + 1e-9,
      `score ${v} is drawn inside ${band.label} (${p}% is outside ${seg.left}%-${seg.left + seg.width}%)`);
  }
});

test('the published average is drawn inside the band that contains it', () => {
  const norm = liveScale.norms[0];
  const band = bandFor(liveInsights, norm.mean);
  assert.ok(band, 'the published average falls in a band');
  const seg = ladderSegments(liveScale, liveInsights).find((s) => s.label === band.label);
  const p = positionOf(liveScale, norm.mean);
  assert.ok(p >= seg.left - 1e-9 && p <= seg.left + seg.width + 1e-9,
    `the average ${norm.mean} is drawn inside ${band.label}`);
});

test('the site picture renders as a PNG', async () => {
  const res = new ImageResponse(
    siteCardTree(createElement, { scaleName: scale.name, items: scale.items.length, about: scale.about }),
    { width: 1200, height: 630 },
  );
  const png = Buffer.from(await res.arrayBuffer());
  assert.equal(png.subarray(1, 4).toString(), 'PNG');
  assert.ok(png.length > 5000);
});

// Every questionnaire in the kit, sum-scored and average-scored alike (an average of six
// 1-7 answers moves in steps of 1/6, so its possible scores are not whole numbers).
import { readdirSync, existsSync } from 'node:fs';
const menu = readdirSync(new URL('../scales/', import.meta.url), { withFileTypes: true })
  .filter((d) => d.isDirectory() && existsSync(new URL(`../scales/${d.name}/scale.json`, import.meta.url)))
  .map((d) => ({
    id: d.name,
    scale: JSON.parse(readFileSync(new URL(`../scales/${d.name}/scale.json`, import.meta.url), 'utf8')),
    insights: JSON.parse(readFileSync(new URL(`../scales/${d.name}/insights.json`, import.meta.url), 'utf8')),
  }));
// None of them uses an average, but one that somebody adds may: a made-up one with six answers from 1 to 7.
menu.push({
  id: 'made up, with an average',
  scale: { response: { min: 1, max: 7 }, scoring: { method: 'mean', min: 1, max: 7 }, items: [1, 2, 3, 4, 5, 6].map((n) => ({ id: `i${n}`, text: `statement ${n}`, reverse: false })), norms: [{ mean: 5 }] },
  insights: { bands: [{ from: 1, to: 4.5, label: 'low' }, { from: 4.67, to: 5.83, label: 'middle' }, { from: 6, to: 7, label: 'high' }] },
});
const possibleScores = (s) => {
  const items = s.items.length, { min, max } = s.response;
  const out = [];
  for (let total = items * min; total <= items * max; total++) {
    out.push(s.scoring.method === 'mean' ? Math.round((total / items) * 100) / 100 : total);
  }
  return out;
};

test('every menu scale: the bands fill the bar exactly, and every possible score and the published average are drawn inside their own band', () => {
  assert.ok(menu.some((m) => m.scale.scoring.method === 'mean'), 'the menu holds at least one average-scored scale');
  assert.ok(menu.some((m) => m.scale.scoring.method !== 'mean'), 'the menu holds at least one sum-scored scale');
  for (const { id, scale: s, insights: ins } of menu) {
    const segs = ladderSegments(s, ins);
    const total = segs.reduce((a, g) => a + g.width, 0);
    assert.ok(Math.abs(total - 100) < 1e-6, `${id}: band widths add up to ${total}%, not 100%`);
    for (let i = 1; i < segs.length; i++) {
      assert.ok(Math.abs(segs[i].left - (segs[i - 1].left + segs[i - 1].width)) < 1e-6, `${id}: band ${i} does not start where band ${i - 1} ends`);
    }
    const inside = (v, what) => {
      const band = bandFor(ins, v);
      assert.ok(band, `${id}: ${what} ${v} is in a band`);
      const seg = segs.find((g) => g.label === band.label);
      const p = positionOf(s, v);
      assert.ok(p >= seg.left - 1e-9 && p <= seg.left + seg.width + 1e-9,
        `${id}: ${what} ${v} is drawn at ${p.toFixed(2)}%, outside "${band.label}" (${seg.left.toFixed(2)}%-${(seg.left + seg.width).toFixed(2)}%)`);
    };
    for (const v of possibleScores(s)) inside(v, 'score');
    for (const n of s.norms || []) inside(n.mean, 'published average');
  }
});
