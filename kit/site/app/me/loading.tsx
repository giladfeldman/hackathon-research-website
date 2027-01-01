// Shown while a page loads. Keeps the layout steady so nothing jumps when the page arrives.
//
// This file lives in app/me/ and app/take/, not in the app root, on purpose: a loading file in
// the root is a Suspense boundary around every page, and a page that answers "this does not
// exist" (the shared profile page) then has to answer with status 200, because the answer has
// already started. The shared profile page must answer 404, so it gets no loading boundary.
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
