// Shown while the questionnaire page loads. See app/me/loading.tsx for why this file is not in
// the app root.
export default function Loading() {
  return (
    <>
      <div className="skeleton" style={{ height: 38, width: '58%' }} />
      <div className="skeleton" style={{ height: 18, width: '82%', marginTop: 14 }} />
      <div className="skeleton" style={{ height: 160, marginTop: 22 }} />
      <div className="skeleton" style={{ height: 18, width: '70%', marginTop: 22 }} />
      <div className="skeleton" style={{ height: 18, width: '46%', marginTop: 10 }} />
    </>
  );
}
