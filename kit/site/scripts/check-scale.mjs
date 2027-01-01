// npm run check-scale    -> checks scale.json + insights.json (structure, scoring range, bands, sources present)
// npm run check-sources  -> also looks up every DOI in Crossref and checks title and year
// Exit code 1 if anything fails, so the AI and the student cannot miss it.
import { readFileSync } from 'node:fs';
import { validateScale, allSources } from '../lib/core.mjs';
import { checkSource } from '../lib/sources.mjs';

const scale = JSON.parse(readFileSync(new URL('../scale.json', import.meta.url), 'utf8'));
const insights = JSON.parse(readFileSync(new URL('../insights.json', import.meta.url), 'utf8'));

let failed = 0;
const problems = validateScale(scale, insights);
for (const p of problems) console.log(`FAIL  ${p}`);
failed += problems.length;
if (!problems.length) console.log(`PASS  ${scale.name}: ${scale.items.length} items, scores ${scale.scoring.min}-${scale.scoring.max}, ${insights.bands.length} bands`);
if (scale.verified !== true) console.log('NOTE  scale.json says "verified": false. The site shows a "draft" banner until you have checked every item, number and claim against the papers and set it to true.');

if (process.argv.includes('--sources')) {
  const sources = allSources(scale, insights);
  for (const s of sources) {
    if (!s.doi) { console.log(`NOTE  no DOI, not checked automatically (shown as "not peer reviewed"): ${s.title} ${s.url || ''}`); continue; }
    const r = await checkSource(s);
    if (!r.ok) failed++;
    console.log(`${r.ok ? 'PASS' : 'FAIL'}  ${s.doi}  ${r.ok ? s.title : r.reason}`);
  }
  console.log('NOTE  A PASS means the paper exists with that title and year. It does NOT mean the paper says what you claim. Read it.');
}
console.log(failed ? `\n${failed} problem(s). Fix them before publishing.` : '\nAll checks passed.');
process.exit(failed ? 1 : 0);
