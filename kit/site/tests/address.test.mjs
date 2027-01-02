import test from 'node:test';
import assert from 'node:assert/strict';
import { published, isOurs } from '../scripts/address.mjs';

const JSON_OUT = JSON.stringify({ status: 'ok', deployment: { id: 'dpl_1', url: 'https://my-site-leqnlbx0n-me.vercel.app', productionUrl: 'https://my-site-tau.vercel.app' } });

test('the address is the one that Vercel reports, in each form it has used', () => {
  assert.deepEqual(published(JSON_OUT), { site: 'https://my-site-tau.vercel.app', id: 'dpl_1' });
  assert.equal(published('https://x.vercel.app', 'Aliased: https://my-site-tau.vercel.app [3s]').site, 'https://my-site-tau.vercel.app');
  assert.equal(published('', '  Production      https://my-site-l-me.vercel.app\n▲ Aliased         https://my-site-tau.vercel.app\n').site, 'https://my-site-tau.vercel.app');
});

test('without a reported address there is none: it is never guessed', () => {
  for (const out of ['', 'Ready', '{"deployment":{}}', '{"deployment":{"productionUrl":"https://a.vercel.app/$(x)"}}', 'Production https://my-site-l-me.vercel.app']) {
    assert.equal(published(out).site, '', out);
  }
});

test('only a site that names this publication counts as ours', async () => {
  const says = (status, body) => async () => ({ status, json: async () => body });
  assert.equal(await isOurs('https://a.vercel.app', 'dpl_1', says(200, { deployment: 'dpl_1' })), true);
  for (const get of [says(200, { deployment: 'dpl_2' }), says(200, {}), says(404, { deployment: 'dpl_1' }), async () => { throw new Error('offline'); }]) {
    assert.equal(await isOurs('https://a.vercel.app', 'dpl_1', get), false);
  }
  assert.equal(await isOurs('https://a.vercel.app', '', says(200, { deployment: '' })), false);
});
