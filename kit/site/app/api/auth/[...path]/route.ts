import { auth } from '@/lib/auth/server';
import { LOCAL } from '@/lib/local';

const none = async () => new Response('Not found', { status: 404 });
export const { GET, POST, PUT, PATCH, DELETE } = LOCAL ? { GET: none, POST: none, PUT: none, PATCH: none, DELETE: none } : auth.handler();
