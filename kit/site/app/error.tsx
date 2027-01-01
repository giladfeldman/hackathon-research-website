'use client';

import { useEffect } from 'react';

// Shown when a page cannot load (for example the database is briefly unreachable).
// The visitor gets a way forward instead of a blank page.
export default function Error({ error, retry }: { error: unknown; retry: () => void }) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <>
      <h1>Something went wrong on this page</h1>
      <div className="card">
        <p>Your answers are safe: nothing was saved half-way. This is usually temporary.</p>
        <p><button className="btn" onClick={() => retry()}>Try again</button>{' '}
          <a className="btn secondary" href="/">Back to the start</a></p>
      </div>
    </>
  );
}
