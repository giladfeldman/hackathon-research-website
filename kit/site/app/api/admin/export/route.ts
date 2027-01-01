import { q, currentUser, isAdmin, scale, scaleKey } from '@/lib/site';
import { exportRows, csvTable, csvCell as cell } from '@/lib/store.mjs';

export async function GET() {
  const user = await currentUser();
  if (!isAdmin(user)) return new Response('Not found', { status: 404 });
  const rows = await exportRows(q);
  const ids = scale.items.map((it: any) => it.id);
  const lines = csvTable(rows, ids, scaleKey).map((row) => row.map(cell).join(','));
  return new Response(lines.join('\n') + '\n', {
    headers: { 'content-type': 'text/csv; charset=utf-8', 'content-disposition': 'attachment; filename="answers.csv"' },
  });
}
