import { redirect } from 'next/navigation';
import { scale, currentProfile } from '@/lib/site';
import Questionnaire from './questionnaire';

export const dynamic = 'force-dynamic';

export default async function Take() {
  const me = await currentProfile();
  if (!me) redirect('/');
  return (
    <>
      <h1>{scale.name}</h1>
      <p>{scale.instructions}</p>
      <Questionnaire items={scale.items} labels={scale.response.labels} min={scale.response.min} />
    </>
  );
}
