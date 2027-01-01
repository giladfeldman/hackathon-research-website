// Everything the site saves, as plain SQL. `q(text, params)` returns rows; the site passes Neon,
// the tests pass an in-memory Postgres (PGlite), so the same SQL is tested locally for free.
import { newCode, isCode, scoreOfGroup, MIN_GROUP } from './core.mjs';

export const SCHEMA = `
create table if not exists profiles (
  user_id     text primary key,
  invite_code text unique not null,
  invited_by  text,
  share       boolean not null default false,
  created_at  timestamptz not null default now()
);
create table if not exists responses (
  user_id    text primary key references profiles(user_id) on delete cascade,
  answers    jsonb not null,
  score      double precision not null,
  scale      text,
  consent_at timestamptz not null,
  updated_at timestamptz not null default now()
);
alter table responses add column if not exists scale text;
alter table responses add column if not exists counted_site boolean not null default false;
alter table responses add column if not exists counted_invited boolean not null default false;
create table if not exists group_averages (
  scale text not null,
  owner text not null,
  n     integer not null,
  total double precision not null,
  primary key (scale, owner)
);
create index if not exists profiles_invited_by on profiles(invited_by);
`;

export async function migrate(q) {
  for (const stmt of SCHEMA.split(';').map((s) => s.trim()).filter(Boolean)) await q(stmt);
}

/** Create the person's profile on first visit. `ref` is the invite code they arrived with, if any. */
export async function ensureProfile(q, userId, ref, random = Math.random) {
  const [have] = await q('select * from profiles where user_id = $1', [userId]);
  if (have) return have;
  let inviter = null;
  if (isCode(ref)) {
    const [owner] = await q('select user_id from profiles where invite_code = $1', [ref]);
    if (owner && owner.user_id !== userId) inviter = ref;
  }
  for (let attempt = 0; attempt < 5; attempt++) {
    const rows = await q(
      `insert into profiles (user_id, invite_code, invited_by) values ($1, $2, $3)
       on conflict do nothing returning *`, [userId, newCode(random), inviter]);
    if (rows.length) return rows[0];
    const [raced] = await q('select * from profiles where user_id = $1', [userId]);
    if (raced) return raced; // two tabs at once: the other one won
  }
  throw new Error('could not create an invite code after 5 tries');
}

// Every response records which scale it answered (`scaleKey`: the scale's name plus a fingerprint of its items, reverse keys,
// range and scoring rule, from scaleKeyOf in core.mjs). Reads use only responses to
// the scale the site uses now, so switching scales never mixes old scores into the new profile or averages.
export async function saveResponse(q, userId, answers, scoreValue, scaleKey) {
  if (!scaleKey) throw new Error('saveResponse needs the scale key');
  await q(
    `insert into responses (user_id, answers, score, scale, consent_at) values ($1, $2, $3, $4, now())
     on conflict (user_id) do update set answers = excluded.answers, score = excluded.score,
       counted_site = responses.counted_site and responses.scale = excluded.scale,
       counted_invited = responses.counted_invited and responses.scale = excluded.scale,
       scale = excluded.scale, updated_at = now()`,
    [userId, JSON.stringify(answers), scoreValue, scaleKey]);
}

export async function getResponse(q, userId, scaleKey) {
  const [r] = await q('select score, answers, updated_at from responses where user_id = $1 and scale = $2', [userId, scaleKey]);
  return r || null;
}

// The average of a group (everyone: owner '', or the people invited with the code `owner`) is made from complete groups of minN people and then kept as a number.
// A person counts once. Answering again or deleting data never changes an average that somebody may have seen, so nobody's score can be worked out from a change.
// Each block of minN is taken by one SQL statement that locks its rows, so two visitors at once cannot count somebody twice.
async function settle(q, scaleKey, owner, minN) {
  const flag = owner ? 'counted_invited' : 'counted_site';
  const takeBlock = () => q(
    `with pick as (select r.user_id from responses r join profiles p on p.user_id = r.user_id
                   where r.scale = $1::text and not r.${flag} and ($2::text = '' or p.invited_by = $2::text)
                   order by r.consent_at, r.user_id limit $3::int for update of r),
          done as (update responses set ${flag} = true
                   where user_id in (select user_id from pick) and (select count(*) from pick) = $3::int returning score)
     insert into group_averages (scale, owner, n, total) select $1::text, $2::text, $3::int, sum(score) from done having count(*) = $3::int
     on conflict (scale, owner) do update set n = group_averages.n + excluded.n, total = group_averages.total + excluded.total
     returning n`, [scaleKey, owner, minN]);
  while ((await takeBlock()).length);
  const [fixed] = await q('select n, total from group_averages where scale = $1 and owner = $2', [scaleKey, owner]);
  const [w] = await q(
    `select count(*)::int as waiting from responses r join profiles p on p.user_id = r.user_id
     where r.scale = $1::text and not r.${flag} and ($2::text = '' or p.invited_by = $2::text)`, [scaleKey, owner]);
  return fixed ? { n: fixed.n, waiting: w.waiting, hidden: false, mean: Math.round((fixed.total / fixed.n) * 100) / 100 }
    : { n: w.waiting, waiting: 0, hidden: true };
}

/** Site average, and the average of the people who joined through this person's invite link. averages = 'every' is only for the
 *  lesson on your own computer: a new average after every person, which gives the newest one away. */
export async function comparisons(q, profile, scaleKey, minN = MIN_GROUP, averages = 'steps') {
  if (averages !== 'every') {
    return { site: await settle(q, scaleKey, '', minN), invited: await settle(q, scaleKey, profile.invite_code, minN) };
  }
  const site = await q('select score from responses where scale = $1 order by consent_at, user_id', [scaleKey]);
  const invited = await q(
    `select r.score from responses r join profiles p on p.user_id = r.user_id where p.invited_by = $1 and r.scale = $2 order by r.consent_at, r.user_id`,
    [profile.invite_code, scaleKey]);
  return {
    site: scoreOfGroup(site.map((r) => Number(r.score)), minN),
    invited: scoreOfGroup(invited.map((r) => Number(r.score)), minN),
  };
}

export async function setShare(q, userId, share) {
  await q('update profiles set share = $2 where user_id = $1', [userId, !!share]);
}

/** Public share page: only for people who switched sharing on. */
export async function sharedProfile(q, code, scaleKey) {
  if (!isCode(code)) return null;
  const [row] = await q(
    `select p.invite_code, r.score from profiles p join responses r on r.user_id = p.user_id
     where p.invite_code = $1 and p.share and r.scale = $2`, [code, scaleKey]);
  return row ? { code: row.invite_code, score: Number(row.score) } : null;
}

/**
 * Delete everything stored about this person: answers, profile, and their login record.
 * People they invited keep their own data; the link back to this person is removed.
 * It is ONE SQL statement, so the database does all of it or none of it: a failure partway
 * can never leave half the person's data behind.
 */
export async function deleteEverything(q, userId, { deleteLogin = true } = {}) {
  const login = deleteLogin ? `, gone_login as (delete from neon_auth."user" where id::text = $1)` : '';
  await q(
    `with me as (select invite_code from profiles where user_id = $1),
          unlinked as (update profiles set invited_by = null where invited_by in (select invite_code from me)),
          averages as (delete from group_averages where owner in (select invite_code from me)),
          gone as (delete from profiles where user_id = $1)${login}
     select 1`, // responses go with the profile (on delete cascade)
    [userId]);
}

export async function adminCounts(q, scaleKey) {
  const [c] = await q(`select (select count(*) from profiles)::int as people,
                              (select count(*) from responses where scale = $1)::int as completed,
                              (select count(*) from profiles where invited_by is not null)::int as invited`, [scaleKey]);
  return c;
}

/** CSV export for the site owner: no names or emails, only a random code per person. */
export async function exportRows(q) {
  return q(`select p.invite_code as person, p.invited_by, r.scale, r.score, r.answers, r.updated_at
            from responses r join profiles p on p.user_id = r.user_id order by r.updated_at`);
}

/** One quoted CSV cell. A value starting with = + - @ tab or return is prefixed with ' so a
 *  spreadsheet shows it as text instead of running it as a formula. */
export function csvCell(v) {
  const s = v == null ? '' : String(v);
  return `"${(/^[=+\-@\t\r]/.test(s) ? `'${s}` : s).replace(/"/g, '""')}"`;
}

/** The CSV table (header row first) for the owner's export. Each row names the questionnaire it
 *  answered. Item columns belong to the current questionnaire only; answers to an earlier one go,
 *  whole, into other_scale_answers, so they are never read as answers to different questions. */
export function csvTable(rows, ids, scaleKey) {
  const out = [['person', 'invited_by', 'scale', 'score', ...ids, 'other_scale_answers', 'updated_at']];
  for (const r of rows) {
    const current = r.scale === scaleKey;
    out.push([r.person, r.invited_by, r.scale, r.score,
      ...ids.map((id) => (current ? r.answers?.[id] : '')),
      current ? '' : JSON.stringify(r.answers ?? {}),
      new Date(r.updated_at).toISOString()]);
  }
  return out;
}
