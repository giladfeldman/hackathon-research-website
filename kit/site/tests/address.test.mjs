import test from 'node:test';
import assert from 'node:assert/strict';
import { published, isOurs, pickOrg, pickProject, visitorSees } from '../scripts/address.mjs';

const SITE = 'https://my-site-tau.vercel.app';
const DEPLOY = JSON.stringify({ status: 'ok', deployment: { id: 'dpl_1', url: 'https://my-site-leqnlbx0n-me.vercel.app', productionUrl: SITE } });

test('the address is the one that Vercel reports, in each form it has used', () => {
  assert.deepEqual(published(DEPLOY), { site: SITE, id: 'dpl_1' });
  assert.equal(published('https://x.vercel.app', `Aliased: ${SITE} [3s]`).site, SITE);
  assert.equal(published('', `  Production      https://my-site-l-me.vercel.app\n▲ Aliased         ${SITE}\n`).site, SITE);
});

test('without a reported address there is none: it is never guessed', () => {
  for (const out of ['', 'Ready', 'null', '{"deployment":{}}', '{"deployment":{"productionUrl":"https://a.vercel.app/$(x)"}}', 'Production https://my-site-l-me.vercel.app']) {
    assert.equal(published(out).site, '', out);
  }
});

test('an address is ours only when Vercel shows it for this project in this account', () => {
  const says = (d, ok = true) => ({ ok, out: typeof d === 'string' ? d : JSON.stringify(d) });
  const good = { id: 'dpl_1', name: 'my-site', aliases: ['my-site-tau.vercel.app'] };
  assert.equal(isOurs(says(good), SITE, 'my-site', 'dpl_1'), true);
  assert.equal(isOurs(says(good), SITE, 'my-site'), true);
  for (const bad of [says(good, false), says(''), says('null'), says({ ...good, id: 'dpl_0' }), says({ ...good, name: 'other' }), says({ ...good, aliases: [] }), says({ id: 'dpl_1', name: 'my-site' })]) {
    assert.equal(isOurs(bad, SITE, 'my-site', 'dpl_1'), false, JSON.stringify(bad));
  }
});

test('with several organizations the learner chooses, and a failed list is not an empty one', () => {
  const a = { id: 'org-a', name: 'Ada' }, b = { id: 'org-b', name: 'Lab' };
  assert.equal(pickOrg([a]).org, a);
  assert.equal(pickOrg([a, b], 'org-b').org, b);
  assert.match(pickOrg([a, b]).stop, /Ada \(org-a\), Lab \(org-b\)/);
  for (const none of [null, []]) assert.match(pickOrg(none).stop, /could not read/);
  assert.ok(pickOrg([a], 'org-x').stop);
});

test('a project with the same name is never taken over silently', () => {
  const p = { id: 'p1', name: 'site' };
  assert.deepEqual(pickProject('Neon', [], 'site'), {});
  assert.match(pickProject('Neon', [p], 'site').stop, /did not make it/);
  assert.equal(pickProject('Neon', [p], 'site', '', true).project, p);
  assert.ok(pickProject('Neon', [p, { ...p, id: 'p2' }], 'site', '', true).stop);
  assert.equal(pickProject('Neon', [p], 'site', 'p1').project, p);
  assert.match(pickProject('Neon', [], 'site', 'p1').stop, /not in your account/);
  assert.match(pickProject('Neon', null, 'site', 'p1').stop, /nothing was made or changed/);
  assert.match(pickProject('Vercel', null, 'site', '', true).stop, /nothing was made or changed/);
});

test('each reason why visitors cannot see the site has its own words', () => {
  assert.equal(visitorSees(200), '');
  assert.match(visitorSees(401), /Deployment Protection/);
  assert.match(visitorSees(308), /another address/);
  assert.match(visitorSees(500), /error 500/);
  assert.match(visitorSees(0), /internet/);
});
