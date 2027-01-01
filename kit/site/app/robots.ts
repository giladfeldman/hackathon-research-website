import type { MetadataRoute } from 'next';
import { siteUrl } from '@/lib/site';

// Search engines may list the home page, but not profiles or share pages.
export default function robots(): MetadataRoute.Robots {
  return {
    rules: [{ userAgent: '*', allow: '/', disallow: ['/me', '/take', '/admin', '/p/', '/join/', '/api/'] }],
    sitemap: `${siteUrl()}/sitemap.xml`,
  };
}
