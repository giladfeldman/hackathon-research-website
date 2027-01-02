// The decisions of go-online.mjs, apart from the commands, so that they can be tested. One rule: nothing is taken as yours because of its name.
const ADDRESS = /^https:\/\/[a-z0-9-]+(\.[a-z0-9-]+)+$/;
const read = (text) => { try { return JSON.parse(text); } catch { return null; } };

/** { site, id } from the output of `vercel deploy --prod`: the address and the number of this publication. '' when Vercel does not say it:
 *  <name>.vercel.app is never guessed, for it is often somebody else's; yours is then, for example, <name>-tau.vercel.app. */
export function published(out, err = '') {
  const d = read(out)?.deployment || {};
  const site = String(d.productionUrl || (`${out}\n${err}`.match(/\bAliased:?\s+(https:\/\/\S+)/) || [])[1] || '').replace(/\/$/, '');
  return { site: ADDRESS.test(site) ? site : '', id: d.id || '' };
}

/** True when `vercel inspect <address> --json` says that the address shows this project (and this publication, when its number is known).
 *  Vercel answers only for addresses in your own account; for somebody else's the command fails. */
export function isOurs({ ok, out }, site, name, id = '') {
  const d = ok ? read(out) : null;
  return !!d && d.name === name && (d.aliases || []).includes(site.replace('https://', '')) && (!id || d.id === id);
}

/** The Neon organization: the only one, or the one named with --org. */
export function pickOrg(orgs, wanted) {
  if (!Array.isArray(orgs) || !orgs.length) return { stop: 'could not read your Neon organization. Is the internet there? Running this again is safe.' };
  const org = wanted ? orgs.find((o) => o.id === wanted || o.name === wanted) : orgs.length === 1 ? orgs[0] : null;
  return org ? { org } : { stop: `you belong to ${orgs.length} Neon organizations. Say which one is to hold the answers of your visitors, with --org and its id: ${orgs.map((o) => `${o.name} (${o.id})`).join(', ')}` };
}

/** What to do with a name: { project } = go on with this one, {} = make a new one, { stop } = ask first. projects = null: the list could not be read.
 *  known = the id that this folder noted when it made the project; reuse = the learner said that the project is theirs for this site. */
export function pickProject(where, projects, name, known, reuse) {
  if (!Array.isArray(projects)) return { stop: `could not read the list of your ${where} projects, so nothing was made or changed. Running this again is safe.` };
  if (known) {
    const mine = projects.find((p) => p.id === known);
    return mine ? { project: mine } : { stop: `the ${where} project that this folder used before (${known}) is not in your account. If you deleted it, delete the file .vercel/kit.json too and run this again: it then starts from nothing.` };
  }
  const same = projects.filter((p) => p.name === name);
  if (!same.length) return {};
  if (!reuse) return { stop: `you already have a ${where} project named ${name}, and this folder did not make it. Nothing was changed. Use another name (--name my-other-name). Only if that project is this same site, made earlier with this kit: run this again with --reuse; it replaces what the project shows.` };
  return same.length === 1 ? { project: same[0] } : { stop: `you have ${same.length} ${where} projects named ${name}. Use another --name.` };
}

/** Why a visitor cannot see the site, in words; '' when it answers. */
export function visitorSees(status) {
  if (status === 200) return '';
  if (status === 401 || status === 403) return 'asks visitors for a Vercel login. In your project on vercel.com, under Settings > Deployment Protection, switch that off for the published site';
  if (status >= 300 && status < 400) return 'sends visitors on to another address. Look under Settings > Domains of your project on vercel.com';
  return status ? `answers with error ${status}` : 'did not answer. Is the internet there? Wait two minutes and open it again';
}
