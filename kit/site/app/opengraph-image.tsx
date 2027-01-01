import { createElement } from 'react';
import { ImageResponse } from 'next/og';
import { scale } from '@/lib/site';
import { siteCardTree } from '@/lib/card.mjs';

// The picture shown when someone shares a link to the site itself.
export const alt = `${scale.name}: know your profile`;
export const size = { width: 1200, height: 630 };
export const contentType = 'image/png';

export default async function Image() {
  const tree = siteCardTree(createElement, {
    scaleName: scale.name,
    items: scale.items.length,
    about: scale.about,
  });
  return new ImageResponse(tree, { ...size });
}
