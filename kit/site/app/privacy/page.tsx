import Link from 'next/link';
import { scale, insights, averages } from '@/lib/site';
import { MIN_GROUP } from '@/lib/core.mjs';
import { LOCAL } from '@/lib/local';

export default function Privacy() {
  return (
    <>
      <h1>Privacy</h1>
      <p>This site shows people their {scale.name} profile. It is not a research study.</p>

      <div className="card">
        <h2 style={{ marginTop: 0 }}>What we store</h2>
        <ul>
          <li>Your login (name, email and profile picture from Google or GitHub), so you can come back to your profile.</li>
          <li>Your answers and your score.</li>
          <li>A random code for your invite link, and which invite link you joined through, if any.</li>
          <li>Whether you switched on your public share page.</li>
          <li>A cookie named <code>ref</code> when you open someone&apos;s invite link, holding their invite code for up to
            30 days, so the site knows who invited you when you sign in. The login itself uses its own sign-in cookies.</li>
        </ul>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0 }}>Who sees what</h2>
        <ul>
          {averages === 'every'
            ? <li>Other visitors see only averages, from {MIN_GROUP} people on. On this computer the average is worked out again after
              every new person, for the lesson. A published site does not do that.</li>
            : <li>Other visitors see only averages of groups: the first {MIN_GROUP} people, then {2 * MIN_GROUP}, {3 * MIN_GROUP} and so on. An average stays as it
              is until {MIN_GROUP} more people have answered, also when somebody answers again or deletes their data. What we cannot prevent:
              whoever knows the scores of the other {MIN_GROUP - 1} people in a group can work out yours.</li>}
          <li>Your share page, if you switch it on, shows your score and range. Never your name or email.</li>
          <li>The site owner can download a spreadsheet with, for each person: their invite code (the same random code
            that appears in their invite and share links), the invite code they joined through, each answer, the score
            and the date. It contains no names or emails.</li>
          <li>You are not anonymous to the site owner. The owner runs the database, and can see there which login, with its
            name and email, gave which answers.</li>
        </ul>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0 }}>What you can control</h2>
        <ul>
          <li>Switch your public share page on or off, at any time, on <Link href="/me">your profile</Link>.</li>
          <li>Answer the questionnaire again: your new answers replace the old ones.</li>
          <li>Delete everything. On your profile, "Delete all my data" removes your answers, your profile and
            your login record at once. An average that was made with your score before stays; it holds no name and no single score. People you invited keep their own profiles; the link to you is removed.</li>
        </ul>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0 }}>Where it is stored</h2>
        <p>{LOCAL ? 'This is the preview: everything stays on this computer, in the folder my-work/site-data. A published site stores it like this: ' : ''}In a database in Frankfurt, Germany (Neon, AWS eu-central-1). The website runs in Frankfurt (Vercel, fra1).</p>
      </div>

      <h2 id="questionnaire">About this questionnaire</h2>
      <p>{scale.name}{scale.source.authors ? `, ${scale.source.authors} (${scale.source.year})` : ''}.
        {scale.source.doi ? <> <a href={`https://doi.org/${scale.source.doi}`}>doi:{scale.source.doi}</a>.</> : null}</p>
      <p>Licence: {scale.licence}</p>
      <p className="muted">The score ranges on this site come from the file <code>insights.json</code>, which holds
        {insights.bands.length} ranges, each with the source that supports it. They are shown on your profile page
        with their sources.</p>
    </>
  );
}
