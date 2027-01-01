'use client';
import { useState } from 'react';
import { authClient } from '@/lib/auth/client';

function Copy({ value, label }: { value: string; label: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <div className="copy">
      <input readOnly value={value} aria-label={label} onFocus={(e) => e.target.select()} />
      <button className="btn secondary" onClick={async () => { await navigator.clipboard.writeText(value); setCopied(true); }}>
        {copied ? 'Copied' : 'Copy'}
      </button>
    </div>
  );
}

export default function Actions({ invite, share, shared, local }: { invite: string; share: string; shared: boolean; local?: boolean }) {
  const [isShared, setShared] = useState(shared);
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);

  /** Share the public page: the phone's own share sheet when there is one, a copy otherwise. */
  async function shareIt() {
    if (navigator.share) {
      try {
        await navigator.share({ title: 'My profile', text: 'Here is my profile score.', url: share });
        return;
      } catch {
        return; // the person closed the share sheet
      }
    }
    await navigator.clipboard.writeText(share);
    setSent(true);
  }

  async function toggle() {
    setBusy(true);
    const res = await fetch('/api/share', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ share: !isShared }) });
    if (res.ok) setShared(!isShared);
    setBusy(false);
  }

  async function leave() {
    if (local) await fetch('/api/local/sign-in', { method: 'DELETE' });
    else await authClient.signOut({}).catch(() => {});
  }

  async function deleteAll() {
    if (!confirm('Delete your answers, your profile and your login from this site? This cannot be undone.')) return;
    setBusy(true);
    const res = await fetch('/api/delete-me', { method: 'POST' });
    if (!res.ok) { alert('Deleting failed. Please try again.'); setBusy(false); return; }
    await leave();
    window.location.href = '/?deleted=1';
  }

  return (
    <>
      <div className="card">
        <b>Your invite link</b>
        <p className="muted">People who join through this link are counted in your &quot;invited&quot; group. They see their own results, not yours.</p>
        <Copy value={invite} label="Invite link" />
      </div>
      <div className="card">
        <b>Public share page</b>
        <p className="muted">{isShared ? 'Anyone with this link sees your score and range (not your name).' : 'Off. Switch it on to get a link that shows your score and range (not your name).'}</p>
        {isShared && <>
          <Copy value={share} label="Share link" />
          <p>
            <button className="btn secondary" onClick={shareIt}>{sent ? 'Link copied' : 'Share'}</button>
            <span className="muted" style={{ marginLeft: 10 }}>Opens your phone&apos;s share sheet, or copies the link.</span>
          </p>
        </>}
        <button className="btn secondary" disabled={busy} onClick={toggle}>{isShared ? 'Stop sharing' : 'Make a share page'}</button>
      </div>
      <div className="card">
        <b>Your data</b>
        <p className="muted">Deletes your answers, profile and login record from this site.</p>
        <button className="btn secondary" disabled={busy} onClick={async () => { await leave(); window.location.href = '/'; }}>Sign out</button>{' '}
        <button className="btn danger" disabled={busy} onClick={deleteAll}>Delete all my data</button>
      </div>
    </>
  );
}
