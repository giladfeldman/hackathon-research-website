import Link from 'next/link';
import { scale, insights } from '@/lib/site';
import { allSources } from '@/lib/core.mjs';
import Sources from '../sources';
import { BandList } from '../score-ladder';
import pkg from '../../package.json';
import settings from '../../site.json';

/** Where the code of YOUR version is, for example https://github.com/you/your-site. Put it into site.json as "source". */
const SOURCE: string = (settings as any).source || '';

// What this site is, where the research comes from, what it does not do, and how it is licensed.
// Every number on this page comes from scale.json or insights.json, so it follows the questionnaire
// the site is running.
export default function About() {
  const items = scale.items.length;
  const sources = allSources(scale, insights);

  return (
    <>
      <h1>About this site</h1>
      <p className="lead">A <b>"know your profile"</b> site: one published questionnaire, one score, and
        what the research says about that score — with the source of every claim.</p>

      <h2>The questionnaire</h2>
      <div className="card">
        <p>{scale.name}. {items} statements, answered on a scale from {scale.response.labels[0]} to
          {' '}{scale.response.labels[scale.response.labels.length - 1]}.</p>
        <p>{scale.source.authors ? `${scale.source.authors} (${scale.source.year}). ` : ''}
          <i>{scale.source.title}</i>.
          {scale.source.doi ? <> <a href={`https://doi.org/${scale.source.doi}`} target="_blank" rel="noreferrer">doi:{scale.source.doi}</a>.</> : null}</p>
        <p className="muted">Licence of the questionnaire: {scale.licence}</p>
      </div>

      <h2>What the score means</h2>
      <div className="card">
        <BandList />
        <p className="muted">Each range should say only what a cited source supports. The wording is the makers&apos; own;
          the sources behind it are listed below.</p>
        <Sources list={sources} />
      </div>

      <h2>What this site does not do</h2>
      <div className="card">
        <ul>
          <li>It does not diagnose anything, and it is not medical or psychological advice.</li>
          <li>It does not predict your future, your behaviour or your happiness.</li>
          <li>It does not say what causes what. The published studies behind the ranges are mostly
            correlations: they describe how scores group in a sample, not why.</li>
          <li>It does not compare you with people you know, and it never shows your name or email to
            anyone else.</li>
        </ul>
      </div>

      <h2>Your data</h2>
      <div className="card">
        <p>This site stores your answers, your score and your login record so that it can show you your
          own profile and, once a group is large enough, the average of that group. An average never
          shows a name. You can delete
          everything at any time, and the page
          {' '}<Link href="/privacy">How your data is handled</Link> says exactly what is stored, where it
          is stored and who can see it.</p>
      </div>

      <section className="card" data-license-citation>
        <h2>Who built it, and how it is licensed</h2>
        <p>This site is made from the kit of a free hackathon,
          {' '}<a href="https://github.com/giladfeldman/hackathon-research-website" target="_blank" rel="noreferrer">Research website: be sure before you tell people</a>,
          version {pkg.version}, published under the
          {' '}<a href="https://github.com/giladfeldman/hackathon-research-website/blob/main/LICENSE" target="_blank" rel="noreferrer">GNU Affero General Public License v3.0</a>.
          You may study, modify and share it. A changed version that is offered as a website must publish its own source under the
          same licence{SOURCE ? <>: <a href={SOURCE} target="_blank" rel="noreferrer">the source of this site</a></> : null}.</p>
      </section>
    </>
  );
}
