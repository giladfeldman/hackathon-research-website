import { createElement } from 'react';
import { ImageResponse } from 'next/og';
import { scale, insights, q, scaleKey } from '@/lib/site';
import { bandFor } from '@/lib/core.mjs';
import { sharedProfile } from '@/lib/store.mjs';
import { cardTree } from '@/lib/card.mjs';

// The picture shown when a share link is posted in a chat or on social media.
export async function GET(_req: Request, { params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  const p = await sharedProfile(q, code, scaleKey);
  if (!p) return new Response('Not found', { status: 404 });
  const band = bandFor(insights, p.score);
  const tree = cardTree(createElement, {
    scaleName: scale.name, score: p.score, bandLabel: band?.label, min: scale.scoring.min, max: scale.scoring.max,
  });
  return new ImageResponse(tree, { width: 1200, height: 630 });
}
