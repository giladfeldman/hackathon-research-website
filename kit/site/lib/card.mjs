// The pictures the site shows when a link is shared (1200 x 630).
// The image renderer (Satori) refuses any box without display:flex once its text is split into
// several pieces, so EVERY box here sets display:flex. tests/card.test.mjs renders it to prove it.
const INK = '#0f172a';
const MUTED = '#5b6475';
const ACCENT = '#1d4ed8';

function boxes(h) {
  const box = (style, text) => h('div', { style: { display: 'flex', ...style } }, String(text));
  const pill = (style, text) => h('div', { style: { display: 'flex', ...style } }, String(text));
  return { box, pill };
}

/** The picture for one person's shared profile: their score, its band, and the range. */
export function cardTree(h, { scaleName, score, bandLabel, min, max }) {
  const { box, pill } = boxes(h);
  return h('div', {
    style: {
      width: '100%', height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'center',
      padding: 80, background: 'linear-gradient(135deg, #f8fafc 0%, #e0e7ff 100%)', color: INK, fontSize: 40,
    },
  },
    box({ fontSize: 44, color: MUTED, letterSpacing: 0.5 }, scaleName),
    box({ marginTop: 18, fontSize: 190, fontWeight: 700, lineHeight: 1.05, letterSpacing: -4 }, score),
    bandLabel
      ? pill({
          alignSelf: 'flex-start', marginTop: 26, padding: '12px 28px', borderRadius: 999,
          background: '#dbeafe', color: ACCENT, fontSize: 38, fontWeight: 600,
        }, bandLabel)
      : box({ marginTop: 26, fontSize: 38, color: MUTED }, `range ${min}-${max}`),
    box({ marginTop: 44, fontSize: 32, color: ACCENT }, 'What is your score?'),
  );
}

/** The picture for the site itself: the scale, how long it takes, and what to do. */
export function siteCardTree(h, { scaleName, items, about }) {
  const { box, pill } = boxes(h);
  return h('div', {
    style: {
      width: '100%', height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'center',
      padding: 80, background: 'linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%)', color: '#ffffff', fontSize: 40,
    },
  },
    pill({
      alignSelf: 'flex-start', padding: '10px 24px', borderRadius: 999, background: 'rgba(255,255,255,0.14)',
      color: '#dbeafe', fontSize: 30, fontWeight: 600, letterSpacing: 1,
    }, 'KNOW YOUR PROFILE'),
    box({ marginTop: 34, fontSize: 88, fontWeight: 700, lineHeight: 1.1, letterSpacing: -2 }, scaleName),
    box({ marginTop: 26, fontSize: 38, color: '#cbd5e1', maxWidth: 900 }, about),
    box({ marginTop: 46, fontSize: 34, fontWeight: 600, color: '#93c5fd' },
      `${items} statements · delete your data any time`),
  );
}
