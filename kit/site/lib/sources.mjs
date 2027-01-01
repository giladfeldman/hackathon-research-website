// Source checker: a DOI must exist in Crossref and match the title and year we claim for it.
// It proves the paper exists; it cannot prove the paper supports the claim. A person checks that.

const words = (s) => String(s).toLowerCase().replace(/<[^>]+>/g, ' ').replace(/[^a-z0-9 ]/g, ' ').split(/\s+/).filter(Boolean);

export function titleMatch(a, b) {
  const A = new Set(words(a)), B = new Set(words(b));
  const shared = [...A].filter((x) => B.has(x)).length;
  return shared / Math.max(A.size, B.size, 1);
}

/** Pure part, tested offline: compare our claim with a Crossref record. */
export function compareWithCrossref(src, work) {
  // Crossref keeps subtitles apart ("False-Positive Psychology" + "Undisclosed flexibility ...").
  const title = [(work.title || [''])[0], (work.subtitle || [])[0]].filter(Boolean).join(': ');
  const years = ['published-print', 'published-online', 'issued']
    .map((k) => work[k]?.['date-parts']?.[0]?.[0]).filter(Boolean);
  const sim = titleMatch(src.title, title);
  if (sim < 0.8) return { ok: false, reason: `title does not match. Crossref has: "${title}"` };
  // Online-first papers often carry the next year in print, so allow one year either way.
  if (!years.some((y) => Math.abs(y - Number(src.year)) <= 1)) return { ok: false, reason: `year ${src.year} does not match Crossref (${years.join(' / ')})` };
  return { ok: true, crossrefTitle: title };
}

export async function checkSource(src, fetchImpl = fetch) {
  let res;
  try {
    res = await fetchImpl(`https://api.crossref.org/works/${encodeURIComponent(src.doi)}`, {
      headers: { 'User-Agent': 'profile-site-source-checker/0.1' },
    });
  } catch (e) {
    return { ok: false, reason: `could not reach Crossref (${e.message}). Check the internet connection and run again.` };
  }
  if (res.status === 404) return { ok: false, reason: 'this DOI does not exist in Crossref' };
  if (!res.ok) return { ok: false, reason: `Crossref answered ${res.status}. Run again in a minute.` };
  return compareWithCrossref(src, (await res.json()).message);
}
