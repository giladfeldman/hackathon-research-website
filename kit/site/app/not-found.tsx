import Link from 'next/link';

// A page that does not exist. Shown for a wrong link, an old invite link, or a share link
// whose owner has switched sharing off.
export default function NotFound() {
  return (
    <>
      <h1>There is nothing at this address</h1>
      <div className="card">
        <p>The link may be old or mistyped, or the person who shared it may have turned their
          share page off.</p>
        <p><Link className="btn" href="/">Go to the questionnaire</Link>{' '}
          <Link className="btn secondary" href="/privacy">Read the privacy details</Link></p>
      </div>
    </>
  );
}
