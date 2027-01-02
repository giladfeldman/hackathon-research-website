// Which commit the live site is serving. The release check compares this with the pushed commit,
// so a site that is still serving an old build is caught instead of assumed to be current.
//
// The commit hash identifies a commit; it opens nothing. The repository itself is private, and the
// hash grants no access to it.
export const dynamic = 'force-dynamic';

export async function GET() {
  return Response.json({
    commit: process.env.VERCEL_GIT_COMMIT_SHA || null,
    deployment: process.env.VERCEL_DEPLOYMENT_ID || null, // go-online.mjs sees by this that the address is really this site
    production: process.env.VERCEL_ENV === 'production',
  });
}
