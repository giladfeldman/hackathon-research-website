import type { NextConfig } from 'next';

// On your own computer the menu starts this site and writes its own number here. When the menu is gone, also when its window was simply closed, the site stops.
const menu = Number(process.env.MENU_PID);
if (menu) {
  setInterval(() => {
    try { process.kill(menu, 0); } catch { process.exit(0); }
  }, 2000).unref();
}

// The kit sometimes lives inside a bigger folder (for example a course repository that holds
// several hacks). Next.js then finds a package-lock.json above this folder and warns that it
// cannot use it. Pinning the project root to this folder makes every build the same, wherever
// the kit is checked out.
const nextConfig: NextConfig = {
  turbopack: { root: __dirname },
  serverExternalPackages: ['@electric-sql/pglite'],
  devIndicators: false,
  agentRules: false, // the kit has an AGENTS.md of its own
  experimental: { agentUpgrade: false },
};

export default nextConfig;
