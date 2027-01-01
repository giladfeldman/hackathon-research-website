// The site on your own computer, without any account. It is on only in the preview (`next dev`) and only when no online database is set,
// so a published site can never run in this way.
export const LOCAL = process.env.NODE_ENV === 'development' && !process.env.DATABASE_URL;
export const VISITOR_COOKIE = 'visitor';
/** A visitor's name as we keep it: letters, digits, space, dash; at most 30. */
export const cleanName = (s: unknown) => String(s ?? '').replace(/[^\p{L}\p{N} \-]/gu, '').trim().slice(0, 30);
