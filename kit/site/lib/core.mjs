// Core logic of the profile site: checking the scale file, scoring, comparisons.
// Plain JavaScript with no dependencies, so `npm test` can test every rule without a database or a browser.

/** Smallest group whose average we show. Below this, a person could work out a friend's score. */
export const MIN_GROUP = 5;

/**
 * Check scale.json + insights.json. Returns a list of problems (empty = fine).
 * Every rule here is one a student's AI could get wrong without anyone noticing.
 */
export function validateScale(scale, insights) {
  const p = [];
  const need = (cond, msg) => { if (!cond) p.push(msg); };
  need(scale && typeof scale.name === 'string' && scale.name.trim(), 'scale.name is missing');
  need(scale?.source?.title && scale?.source?.year, 'scale.source needs title and year (and a doi or url)');
  need(scale?.source?.doi || scale?.source?.url, 'scale.source needs a doi or url');
  need(typeof scale?.licence === 'string' && scale.licence.trim(), 'scale.licence is missing: say who may use the scale and how');
  const r = scale?.response || {};
  need(Number.isInteger(r.min) && Number.isInteger(r.max) && r.min < r.max, 'response.min and response.max must be whole numbers, min < max');
  if (Array.isArray(r.labels)) need(r.labels.length === r.max - r.min + 1, `response.labels has ${r.labels.length} labels but the scale has ${r.max - r.min + 1} points`);
  else p.push('response.labels is missing (one label per answer point)');
  const items = Array.isArray(scale?.items) ? scale.items : [];
  need(items.length > 0, 'items is empty');
  const ids = new Set();
  for (const [i, it] of items.entries()) {
    need(typeof it.id === 'string' && it.id, `item ${i + 1} has no id`);
    need(!ids.has(it.id), `item id "${it.id}" is used twice`);
    ids.add(it.id);
    need(typeof it.text === 'string' && it.text.trim(), `item ${it.id} has no text`);
    need(typeof it.reverse === 'boolean', `item ${it.id}: "reverse" must be true or false`);
  }
  const s = scale?.scoring || {};
  need(s.method === 'sum' || s.method === 'mean', 'scoring.method must be "sum" or "mean"');
  if (items.length && Number.isInteger(r.min) && Number.isInteger(r.max)) {
    const [lo, hi] = s.method === 'mean' ? [r.min, r.max] : [r.min * items.length, r.max * items.length];
    need(s.min === lo && s.max === hi, `scoring.min/max should be ${lo} and ${hi} for ${items.length} items scored by ${s.method}, the file says ${s.min} and ${s.max}`);
  }
  for (const [i, n] of (scale?.norms || []).entries()) {
    need(n.group && Number.isFinite(n.mean) && Number.isFinite(n.sd) && n.sd > 0 && Number.isInteger(n.n) && n.n > 0,
      `norm ${i + 1} needs group, n, mean and sd (sd above 0)`);
    need(n.source && (n.source.doi || n.source.url) && n.source.title && n.source.year, `norm ${i + 1} needs a source with title, year and a doi or url`);
    if (Number.isFinite(n.mean) && Number.isFinite(s.min)) need(n.mean >= s.min && n.mean <= s.max, `norm ${i + 1}: mean ${n.mean} is outside the score range ${s.min}-${s.max}`);
  }
  // Bands must cover the whole score range with no gaps or overlaps, and every band must cite something.
  const bands = Array.isArray(insights?.bands) ? [...insights.bands].sort((a, b) => a.from - b.from) : [];
  need(bands.length > 0, 'insights.bands is empty');
  if (bands.length && Number.isFinite(s.min)) {
    const step = s.method === 'mean' ? 0.01 : 1;
    need(Math.abs(bands[0].from - s.min) < 1e-9, `first band starts at ${bands[0].from}, the lowest possible score is ${s.min}`);
    need(Math.abs(bands.at(-1).to - s.max) < 1e-9, `last band ends at ${bands.at(-1).to}, the highest possible score is ${s.max}`);
    for (let i = 1; i < bands.length; i++) {
      const gap = +(bands[i].from - bands[i - 1].to).toFixed(6);
      need(gap > 0, `bands "${bands[i - 1].label}" and "${bands[i].label}" overlap`);
      need(gap <= step + 1e-9, `gap between bands "${bands[i - 1].label}" and "${bands[i].label}": no band covers scores between ${bands[i - 1].to} and ${bands[i].from}`);
    }
  }
  for (const b of bands) {
    need(b.label && b.text, `band ${b.from}-${b.to} needs a label and a text`);
    need(Array.isArray(b.sources) && b.sources.length > 0, `band "${b.label}" has no source: every claim needs one`);
    for (const src of b.sources || []) need(src.title && src.year && (src.doi || src.url), `a source in band "${b.label}" needs title, year and a doi or url`);
  }
  return p;
}

/** Every source in the two files, de-duplicated, for the source checker. */
export function allSources(scale, insights) {
  const list = [scale.source, ...(scale.norms || []).map((n) => n.source), ...(insights.bands || []).flatMap((b) => b.sources || [])];
  const seen = new Map();
  for (const s of list.filter(Boolean)) seen.set(s.doi ? `doi:${s.doi.toLowerCase()}` : `url:${s.url}`, s);
  return [...seen.values()];
}

/** Score one person's answers. Throws if an answer is missing or outside the scale. */
export function score(scale, answers) {
  const { min, max } = scale.response;
  let total = 0;
  for (const it of scale.items) {
    const a = answers[it.id];
    if (!Number.isInteger(a) || a < min || a > max) throw new Error(`answer to ${it.id} must be a whole number from ${min} to ${max}`);
    total += it.reverse ? min + max - a : a;
  }
  const value = scale.scoring.method === 'mean' ? total / scale.items.length : total;
  return Math.round(value * 100) / 100;
}

/** How a score was worked out, for the profile page: each statement, the answer given, and what it
 *  counted as (reverse-worded statements count the other way round). `sameAnswerOnMixedItems` is true
 *  when every answer is the same on a scale that mixes normal and reverse-worded statements: agreeing with
 *  everything then pulls the score toward the middle, which surprises people. */
export function scoreBreakdown(scale, answers) {
  const { min, max } = scale.response;
  const rows = scale.items.map((it) => {
    const answer = answers?.[it.id];
    return { id: it.id, text: it.text, reverse: it.reverse === true, answer, counted: it.reverse ? min + max - answer : answer };
  });
  const same = rows.length > 1 && rows[0].answer != null && rows.every((r) => r.answer === rows[0].answer);
  const mixed = rows.some((r) => r.reverse) && rows.some((r) => !r.reverse);
  return { method: scale.scoring.method, min, max, rows, sameAnswerOnMixedItems: same && mixed };
}

export function bandFor(insights, value) {
  return insights.bands.find((b) => value >= b.from - 1e-9 && value <= b.to + 1e-9) || null;
}

/** Standard normal cumulative probability (Abramowitz & Stegun 26.2.17, error < 7.5e-8). */
export function normalCdf(z) {
  const t = 1 / (1 + 0.2316419 * Math.abs(z));
  const d = 0.3989422804014327 * Math.exp(-z * z / 2);
  const p = d * t * (0.31938153 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))));
  return z > 0 ? 1 - p : p;
}

/** The site owner: an email on the ADMIN_EMAILS list that the login service has verified.
 *  Checking the email alone would let anyone who registers that address without proving it
 *  (for example through an email-and-password sign-up) open the admin page and the export.
 *  Google sign-in marks the email verified. */
export function isAdminUser(user, adminEmails) {
  const list = (adminEmails || '').split(',').map((s) => s.trim().toLowerCase()).filter(Boolean);
  return !!user?.email && user.emailVerified === true && list.includes(String(user.email).toLowerCase());
}

/** The label stored with each response: the scale's name plus a short fingerprint of everything that
 *  decides the score (which items, which are reversed, the answer range, sum or mean). Fixing a reverse
 *  key or the range after people answered therefore starts a fresh set of responses instead of mixing
 *  scores computed under the old rule into the averages. Wording changes keep the same label. */
export function scaleKeyOf(scale) {
  const rule = JSON.stringify({
    items: scale.items.map((it) => [it.id, it.reverse === true]),
    min: scale.response.min,
    max: scale.response.max,
    method: scale.scoring.method,
  });
  let h = 0x811c9dc5; // FNV-1a, 32 bit
  for (let i = 0; i < rule.length; i++) h = Math.imul(h ^ rule.charCodeAt(i), 0x01000193) >>> 0;
  return `${scale.name} #${h.toString(16).padStart(8, '0')}`;
}

/** True only when the browser says this request came from the site's own pages. Every route
 *  that changes data checks it, so another website cannot make a signed-in visitor's browser
 *  save answers, switch sharing, or delete their data. Modern browsers send Sec-Fetch-Site;
 *  older ones are checked by Origin against the site's own host. */
export function fromThisSite(headers) {
  const site = headers.get('sec-fetch-site');
  if (site) return site === 'same-origin';
  const origin = headers.get('origin');
  const host = headers.get('x-forwarded-host') || headers.get('host');
  if (!origin || !host) return false;
  try {
    return new URL(origin).host === host;
  } catch {
    return false;
  }
}

/** Read the answers a form sent, keeping only this scale's items. Anything that is not a number
 *  (blank, null, "", true/false, text) stays invalid, so score() rejects it: Number(null) would be 0,
 *  which is a real answer on a scale that starts at 0. */
export function readAnswers(scale, raw) {
  const out = {};
  for (const it of scale.items) {
    const v = raw?.[it.id];
    out[it.id] = typeof v === 'number' ? v : NaN;
  }
  return out;
}

/** The step between two possible scores: 1 for a sum, 1/items for an average (an average of six
 *  answers moves in steps of 1/6). */
function scoreStep(scale) {
  const items = scale?.items?.length;
  return scale?.scoring?.method === 'mean' && items > 0 ? 1 / items : 1;
}

/** How many scores the range holds: 5 to 35 on a five-item sum scale is 31 possible scores; an
 *  average of six 1-7 answers has 37 (1, 1.17, ... 7). The range is drawn as one slot per possible
 *  score, so every slot is the same width. */
export function scoreCount(scale) {
  const { min, max } = scale?.scoring || {};
  if (!Number.isFinite(min) || !Number.isFinite(max) || max < min) return 0;
  return Math.round((max - min) / scoreStep(scale)) + 1;
}

const clampPercent = (p) => Math.min(100, Math.max(0, p));

/** Which slot a score is in, counted from 0 at the lowest score (a fraction for an average between
 *  two possible scores, such as a published average). */
const slotIndex = (scale, value) => (value - scale.scoring.min) / scoreStep(scale);

/** The left edge of a score's slot on the range, as a percentage from the left end. */
export function slotLeft(scale, value) {
  const n = scoreCount(scale);
  if (!n || scale.scoring.max <= scale.scoring.min || !Number.isFinite(value)) return 0;
  return clampPercent((Math.round(slotIndex(scale, value)) / n) * 100);
}

/** Where a score sits on the range: the middle of its own slot, as a percentage from the left end. */
export function positionOf(scale, value) {
  const n = scoreCount(scale);
  if (!n || scale.scoring.max <= scale.scoring.min || !Number.isFinite(value)) return 0;
  return clampPercent(((slotIndex(scale, value) + 0.5) / n) * 100);
}

/** The bands as segments of the score range, so the whole range can be drawn as one bar.
 *  Each band takes exactly the slots of the possible scores it contains (scores are compared as
 *  stored, rounded to 2 decimals), so the segments tile the range without gaps or overlaps, on sum
 *  and average scales alike. Each segment also carries a colour step from 0 (the lowest band) to 1
 *  (the highest), which the page turns into colour. Everything here comes from the two files, so
 *  the drawing follows the scale the student picks. */
export function ladderSegments(scale, insights) {
  const bands = (insights?.bands || []).slice().sort((a, b) => a.from - b.from);
  const n = scoreCount(scale);
  const step = scoreStep(scale);
  const slots = bands.map(() => []);
  for (let k = 0; k < n; k++) {
    const v = Math.round((scale.scoring.min + k * step) * 100) / 100;
    const i = bands.findIndex((b) => v >= b.from - 1e-9 && v <= b.to + 1e-9);
    if (i >= 0) slots[i].push(k);
  }
  return bands.map((b, i) => ({
    label: b.label,
    from: b.from,
    to: b.to,
    left: n && slots[i].length ? (slots[i][0] / n) * 100 : 0,
    width: n ? (slots[i].length / n) * 100 : 0,
    step: bands.length > 1 ? i / (bands.length - 1) : 1,
  }));
}

/** The colour of a band step: one blue ramp, pale for the lowest band, deep for the highest.
 *  Colour carries no meaning beyond "higher up the scale"; the words do that. */
export function bandColor(step) {
  const t = Math.min(1, Math.max(0, Number.isFinite(step) ? step : 0));
  const light = 94 - t * 52; // 94% (lowest) down to 42% (highest)
  return `hsl(214, 85%, ${light.toFixed(1)}%)`;
}

/** The percentile as shown to a visitor. The normal curve is least trustworthy in the tails,
 *  so the ends read "more than 99%" / "fewer than 1%" rather than a false 100% or 0%. */
export function percentileLabel(value, norm) {
  const p = normalCdf((value - norm.mean) / norm.sd) * 100;
  if (p > 99) return 'more than 99%';
  if (p < 1) return 'fewer than 1%';
  return `about ${Math.round(p)}%`;
}

/** Percentile against a published norm, assuming scores in that sample were roughly normal. */
export function percentileVsNorm(value, norm) {
  return Math.round(normalCdf((value - norm.mean) / norm.sd) * 100);
}

/** Average of a group, or `hidden` when the group is too small to show. No standard deviation: with it, three known scores of five give the other two away. */
export function scoreOfGroup(values, minN = MIN_GROUP) {
  const n = values.length;
  if (n < minN) return { n, waiting: 0, hidden: true };
  return { n, waiting: 0, hidden: false, mean: Math.round((values.reduce((x, y) => x + y, 0) / n) * 100) / 100 };
}

const ALPHABET = 'abcdefghjkmnpqrstuvwxyz23456789'; // no 0/o/1/l/i, easy to read aloud
export function newCode(random = Math.random, length = 7) {
  let c = '';
  for (let i = 0; i < length; i++) c += ALPHABET[Math.floor(random() * ALPHABET.length)];
  return c;
}
export function isCode(s) {
  return typeof s === 'string' && /^[a-z2-9]{7}$/.test(s);
}
