import Link from 'next/link';
import { scale, currentUser } from '@/lib/site';
import { MIN_GROUP } from '@/lib/core.mjs';
import { LOCAL } from '@/lib/local';
import SignIn from './sign-in';
import ScoreLadder, { BandList } from './score-ladder';

export const dynamic = 'force-dynamic';

export default async function Home({ searchParams }: { searchParams: Promise<{ deleted?: string }> }) {
  const user = await currentUser();
  const { deleted } = await searchParams;
  const count = scale.items.length;

  return (
    <>
      {deleted === '1' && (
        <div className="notice good" role="status">
          <b>Your data was deleted.</b> Your answers, your profile and your login are gone from this
          site. You can start again whenever you like.
        </div>
      )}

      <section className="hero">
        <p className="eyebrow">Know your profile</p>
        <h1>{scale.name}</h1>
        <p className="lead">{scale.about}</p>
        <div className="hero-actions">
          {user ? (
            <>
              <Link className="btn" href="/take">Start the questionnaire</Link>
              <Link className="btn secondary" href="/me">My profile</Link>
            </>
          ) : (
            <SignIn local={LOCAL} github={process.env.GITHUB_LOGIN === 'on'} />
          )}
        </div>
        <ul className="hero-meta">
          <li><span className="dot" aria-hidden="true" />{count} statements</li>
          <li><span className="dot" aria-hidden="true" />your name and email are never shown</li>
          <li><span className="dot" aria-hidden="true" />delete everything any time</li>
        </ul>
      </section>

      <h2>How it works</h2>
      <ol className="steps">
        <li className="step">
          <span className="n" aria-hidden="true">1</span>
          <b>Sign in</b>
          <p className="muted">{LOCAL ? 'With any name. This is the preview on your own computer.' : 'With your Google account. It is only used to bring you back to your own profile.'}</p>
        </li>
        <li className="step">
          <span className="n" aria-hidden="true">2</span>
          <b>Answer {count} statements</b>
          <p className="muted">From {scale.response.labels[0]} to {scale.response.labels[scale.response.labels.length - 1]}. There are no right answers.</p>
        </li>
        <li className="step">
          <span className="n" aria-hidden="true">3</span>
          <b>Read your profile</b>
          <p className="muted">Your score, where it sits against the research, and who else is
            taking part.</p>
        </li>
      </ol>

      <h2>What you get</h2>
      <div className="features">
        <div className="feature">
          <h3>Your score and its range</h3>
          <p>The score itself, the range it falls in, and what the research says about that range —
            with the source of every claim.</p>
        </div>
        <div className="feature">
          <h3>Compared with published samples</h3>
          <p>How your score sits against the research samples published with this scale: their
            average, their spread, and how many of them scored lower than you.</p>
        </div>
        <div className="feature">
          <h3>Compared with everyone here</h3>
          <p>The average of everyone who has taken part, once {MIN_GROUP} of them have, so that no
            one&apos;s own score can be worked out from it.</p>
        </div>
        <div className="feature">
          <h3>Invite and compare</h3>
          <p>A link to invite friends. Once {MIN_GROUP} of them have taken part you can compare
            your score with their average. They never see yours.</p>
        </div>
      </div>

      <h2>What the score means</h2>
      <div className="card">
        <ScoreLadder />
        <BandList />
        <p className="muted">The makers of this site chose these ranges and wrote their texts. Your profile page
          gives the full text of the range your score falls in, and where each claim comes from.</p>
      </div>

      <div className="card">
        <b>Where this questionnaire comes from</b>
        <p>{scale.source.authors ? `${scale.source.authors} (${scale.source.year}). ` : ''}
          <i>{scale.source.title}</i>.
          {scale.source.doi ? <> <a href={`https://doi.org/${scale.source.doi}`} target="_blank" rel="noreferrer">doi:{scale.source.doi}</a>.</> : null}</p>
        <p className="muted">Licence: {scale.licence}</p>
      </div>

      <p className="muted">
        <Link href="/about">About this site</Link> · <Link href="/privacy">How your data is handled</Link>
      </p>
    </>
  );
}
