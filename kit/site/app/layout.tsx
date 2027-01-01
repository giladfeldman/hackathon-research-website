import './globals.css';
import type { Metadata } from 'next';
import Link from 'next/link';
import { scale, siteUrl } from '@/lib/site';

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl()),
  title: `${scale.name}: your profile`,
  description: scale.about,
  alternates: { canonical: '/' },
  openGraph: {
    title: `${scale.name}: your profile`,
    description: scale.about,
    type: 'website',
    url: '/',
    siteName: scale.name,
  },
  twitter: {
    card: 'summary_large_image',
    title: `${scale.name}: your profile`,
    description: scale.about,
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <a className="skip-link" href="#main">Skip to the questionnaire</a>
        <header className="top">
          <Link href="/" className="brand">{scale.short || scale.name}</Link>
          <nav>
            <Link href="/take">Questionnaire</Link>
            <Link href="/me">My profile</Link>
            <Link href="/about">About</Link>
            <Link href="/privacy">Privacy</Link>
          </nav>
        </header>
        {scale.verified !== true && (
          <p className="draft">Draft: the items, numbers and claims on this site have not yet been checked against the papers.</p>
        )}
        <main id="main">{children}</main>
        <footer>Scale: {scale.source.authors ? `${scale.source.authors} (${scale.source.year}). ` : ''}<i>{scale.source.title}</i>. <a href="/privacy#questionnaire">About this questionnaire</a></footer>
      </body>
    </html>
  );
}
