// Which address Vercel gave this site. It is read from what Vercel says and never guessed: <name>.vercel.app often belongs to somebody else,
// and then Vercel adds something to the name (my-site-tau.vercel.app).
const ADDRESS = /^https:\/\/[a-z0-9-]+(\.[a-z0-9-]+)+$/;

/** { site, id } from the output of `vercel deploy --prod`: the address of the site and the number of this publication. '' when it is not there. */
export function published(out, err = '') {
  let site = '', id = '';
  try {
    const d = JSON.parse(out).deployment;
    site = d.productionUrl || '';
    id = d.id || '';
  } catch { /* older and newer versions print lines instead */ }
  if (!site) site = (`${out}\n${err}`.match(/\bAliased:?\s+(https:\/\/\S+)/) || [])[1] || '';
  site = site.replace(/\/$/, '');
  return { site: ADDRESS.test(site) ? site : '', id };
}

/** True when the site at this address is the one just published (it tells its own number in /api/version). */
export async function isOurs(site, id, get = fetch) {
  if (!id) return false;
  try {
    const r = await get(`${site}/api/version`, { redirect: 'manual' });
    return r.status === 200 && (await r.json()).deployment === id;
  } catch { return false; }
}
