// Renders the share picture with the same image renderer the site uses, for every band.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createElement } from 'react';
import { ImageResponse } from 'next/dist/compiled/@vercel/og/index.node.js';
import { cardTree } from '../lib/card.mjs';

const scale = JSON.parse(readFileSync(new URL('../scales/swls/scale.json', import.meta.url), 'utf8'));
const insights = JSON.parse(readFileSync(new URL('../scales/swls/insights.json', import.meta.url), 'utf8'));

async function render(data) {
  const res = new ImageResponse(cardTree(createElement, data), { width: 1200, height: 630 });
  return Buffer.from(await res.arrayBuffer());
}

test('share picture renders as a PNG for every band, and without a band', async () => {
  const cases = [...insights.bands.map((b) => ({ score: b.from, bandLabel: b.label })), { score: 20, bandLabel: undefined }];
  for (const c of cases) {
    const png = await render({ scaleName: scale.name, min: scale.scoring.min, max: scale.scoring.max, ...c });
    assert.equal(png.subarray(1, 4).toString(), 'PNG', `band ${c.bandLabel}`);
    assert.ok(png.length > 5000);
  }
});

test('a box without display:flex is rejected (the renderer rule this file guards)', async () => {
  const bad = createElement('div', { style: { display: 'flex' } }, createElement('div', null, 'High', ' · range 5-35'));
  await assert.rejects(async () => {
    const res = new ImageResponse(bad, { width: 1200, height: 630 });
    await res.arrayBuffer();
  }, /display/);
});
