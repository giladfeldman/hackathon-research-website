'use client';
import { useEffect, useState } from 'react';
import { authClient } from '@/lib/auth/client';

// GitHub appears only once the site owner has registered a GitHub app (see the guide, bonus part).
export default function SignIn({ github, local }: { github: boolean; local?: boolean }) {
  return local ? <LocalSignIn /> : <OnlineSignIn github={github} />;
}

/** On your own computer there is no login service: a name is enough. */
function LocalSignIn() {
  const [name, setName] = useState('');
  const [error, setError] = useState('');
  const [ready, setReady] = useState(false);
  useEffect(() => setReady(true), []); // on a slow computer the page shows before it works: until then nothing can be typed and lost
  async function go(e: React.FormEvent) {
    e.preventDefault();
    const res = await fetch('/api/local/sign-in', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ name }) });
    if (res.ok) window.location.href = '/me';
    else setError((await res.json().catch(() => ({}))).error || 'That did not work. Please try again.');
  }
  return (
    <form className="sign-in" onSubmit={go}>
      <label htmlFor="visitor">Your name on this computer</label>{' '}
      <input id="visitor" disabled={!ready} value={name} onChange={(e) => setName(e.target.value)} autoComplete="off" maxLength={30} />{' '}
      <button className="btn" type="submit" disabled={!ready}>{ready ? 'Continue' : 'One moment...'}</button>
      {error && <p role="alert" className="error-text">{error}</p>}
      <p className="muted">This is the preview on your own computer: nothing leaves it. A published site has a real login here.</p>
    </form>
  );
}

function OnlineSignIn({ github }: { github: boolean }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function go(provider: 'google' | 'github') {
    setBusy(true);
    setError('');
    try {
      await authClient.signIn.social({ provider, callbackURL: `${window.location.origin}/me` });
    } catch (e) {
      setError(`Sign-in did not start: ${String(e)}`);
      setBusy(false);
    }
  }
  return (
    <div className="sign-in">
      <button className="btn" disabled={busy} onClick={() => go('google')}>
        {busy ? 'Opening Google...' : 'Continue with Google'}
      </button>
      {github && <button className="btn secondary" disabled={busy} onClick={() => go('github')}>Continue with GitHub</button>}
      {error && <p role="alert" className="error-text">{error}</p>}
      <p className="muted">You need an account to keep your answers. Your name and email are never shown to anyone on the site.</p>
    </div>
  );
}
