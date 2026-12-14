// mindflayr sky: a transcript scrolling through the fog, and five unseen fingertips
// touching it. Ripples spread from each touch; where a fingertip rests, a red signal.
// Ordered-dithered (Bayer 8x8) on a low-res canvas, ~12 fps, stops when the tab is
// hidden, one still frame for prefers-reduced-motion. Same machinery as slmradar's haze.
(() => {
  const MOODS = {
    read: { jp: '読心', en: 'Mind read',
      ramp: ['#040608', '#090e12', '#0f181d', '#172429', '#243437', '#414a45', '#86714f', '#d9a35b'] },
    dusk: { jp: '夕霧', en: 'Dusk fog',
      ramp: ['#060406', '#10090b', '#1c0e0f', '#2c1412', '#461b15', '#762c1b', '#bd522b', '#eda066'] },
    dawn: { jp: '夜明け', en: 'Dawn',
      ramp: ['#05070a', '#0b1117', '#131c25', '#1e2a35', '#33434c', '#5b686a', '#a6a291', '#e7dfcd'] }
  };
  const ORDER = Object.keys(MOODS);
  const SIGNAL = (255 << 24) | (47 << 16) | (68 << 8) | 196; // #c4442f
  const B8 = [0, 32, 8, 40, 2, 34, 10, 42, 48, 16, 56, 24, 50, 18, 58, 26, 12, 44, 4, 36, 14, 46, 6, 38, 60, 28, 52, 20, 62, 30, 54, 22,
    3, 35, 11, 43, 1, 33, 9, 41, 51, 19, 59, 27, 49, 17, 57, 25, 15, 47, 7, 39, 13, 45, 5, 37, 63, 31, 55, 23, 61, 29, 53, 21].map(v => (v + .5) / 64);
  const SCALE = 3;

  const h32 = (x, y) => { let h = (x * 374761393 + y * 668265263) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
  const sm = t => t * t * (3 - 2 * t);
  function noise(x, y) {
    const xi = Math.floor(x), yi = Math.floor(y), xf = sm(x - xi), yf = sm(y - yi);
    const a = h32(xi, yi), b = h32(xi + 1, yi), c = h32(xi, yi + 1), d = h32(xi + 1, yi + 1);
    return a + (b - a) * xf + (c - a) * yf + (a - b - c + d) * xf * yf;
  }
  const u32 = h => { const [r, g, b] = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)); return (255 << 24) | (b << 16) | (g << 8) | r; };

  function init() {
    const cv = document.querySelector('canvas.haze');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    const root = document.documentElement;
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let W = 0, H = 0, img, px, mood, P, timer = 0;

    function setMood(name) {
      mood = MOODS[name] ? name : 'read';
      root.dataset.mood = mood;
      P = MOODS[mood].ramp.map(u32);
      const b = document.querySelector('.mood');
      if (b) { b.querySelector('.mood-jp').textContent = MOODS[mood].jp; b.querySelector('.mood-en').textContent = MOODS[mood].en; }
      try { localStorage.setItem('mf-mood', mood); } catch (e) {}
    }

    function build() {
      W = Math.max(80, Math.ceil(innerWidth / SCALE)); H = Math.max(60, Math.ceil(innerHeight / SCALE));
      cv.width = W; cv.height = H;
      img = ctx.createImageData(W, H); px = new Uint32Array(img.data.buffer);
      cv.style.width = W * SCALE + 'px'; cv.style.height = H * SCALE + 'px';
      rows.clear();
    }

    // A line of the record: words of varying length, a ragged right edge, indents now and then.
    const rows = new Map();
    function line(row) {
      let m = rows.get(row);
      if (m) return m;
      m = new Uint8Array(W);
      const indent = h32(row, 5) > .8 ? 6 : 0, start = Math.floor(W * .08) + indent, end = start + W * (.35 + .55 * h32(row, 1));
      for (let pos = start, k = 0; pos < end && pos < W; k++) {
        const w = 2 + Math.floor(h32(row * 97 + k, 3) * 9);
        for (let j = 0; j < w && pos + j < Math.min(end, W); j++) m[pos + j] = 1;
        pos += w + 2;
      }
      if (rows.size > 400) rows.clear();
      rows.set(row, m);
      return m;
    }

    function frame(t) {
      const LINE = 6, scroll = t * 2.2;
      const tips = [];
      for (let k = 0; k < 5; k++) {
        const ph = t * .045 + k * 1.3;
        tips.push([W * (.18 + .16 * k + .05 * Math.sin(ph * 1.7)), H * (.45 + .3 * noise(k * 3.1, t * .03))]);
      }
      for (let y = 0; y < H; y++) {
        const ry = y + scroll, row = Math.floor(ry / LINE), on = (ry % LINE) < 1.2, ink = on ? line(row) : null;
        for (let x = 0; x < W; x++) {
          const i = y * W + x;
          const fog = noise(x * .02 + t * .02, y * .05) * .6 + noise(x * .06 - t * .03, y * .1) * .25;
          let v = .02 + .09 * fog * (.4 + y / H);
          if (ink && ink[x]) v += .10 + .06 * fog;
          let sig = 0;
          for (const [tx, ty] of tips) {
            const dx = x - tx, dy = (y - ty) * 1.8, r = Math.hypot(dx, dy);
            const ring = Math.cos(r * .55 - t * 2.4) * .5 + .5;
            v += Math.pow(ring, 6) * Math.exp(-r / 26) * .32;
            if (r < 2.6) sig = 1;
          }
          const n = P.length, q = Math.min(1, Math.max(0, v)) * (n - 1), k = q | 0;
          const th = B8[(y & 7) * 8 + (x & 7)];
          px[i] = sig && th < .7 ? SIGNAL : P[(q - k > th) ? Math.min(k + 1, n - 1) : k];
        }
      }
      ctx.putImageData(img, 0, 0);
    }

    let t0 = performance.now();
    function loop() {
      if (document.hidden) { timer = 0; return; }
      frame((performance.now() - t0) / 1000);
      timer = setTimeout(() => requestAnimationFrame(loop), 1000 / 12);
    }
    function start() { if (still) { frame(6); return; } if (!timer) loop(); }

    let saved = 'read';
    try { saved = localStorage.getItem('mf-mood') || root.dataset.mood || 'read'; } catch (e) {}
    setMood(saved);
    build(); start();
    let rt;
    addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { build(); if (still) frame(6); }, 200); });
    document.addEventListener('visibilitychange', () => { if (!document.hidden) start(); });
    const btn = document.querySelector('.mood');
    btn && btn.addEventListener('click', () => { setMood(ORDER[(ORDER.indexOf(mood) + 1) % ORDER.length]); if (still) frame(6); });
  }
  document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', init) : init();
})();
