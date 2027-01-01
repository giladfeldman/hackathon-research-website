import type { MetadataRoute } from 'next';
import { siteUrl } from '@/lib/site';

// Only the public pages are listed here. Profiles, the questionnaire and the admin page are
// not for search engines, so they stay out of the sitemap (see robots.ts).
export default function sitemap(): MetadataRoute.Sitemap {
  const base = siteUrl();
  return [
    { url: `${base}/`, changeFrequency: 'monthly', priority: 1 },
    { url: `${base}/about`, changeFrequency: 'yearly', priority: 0.5 },
    { url: `${base}/privacy`, changeFrequency: 'yearly', priority: 0.3 },
  ];
}
