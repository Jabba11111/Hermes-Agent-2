// Ambient aurora canvas — slow drifting blobs + floating particles
(() => {
  const c = document.getElementById('aurora');
  if (!c) return;
  const ctx = c.getContext('2d');
  let W = 0, H = 0;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);

  function resize() {
    W = c.clientWidth; H = c.clientHeight;
    c.width = W * dpr; c.height = H * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  window.addEventListener('resize', resize);
  resize();

  const blobs = Array.from({ length: 5 }, (_, i) => ({
    x: Math.random() * W, y: Math.random() * H,
    vx: (Math.random() - 0.5) * 0.2, vy: (Math.random() - 0.5) * 0.2,
    r: 280 + Math.random() * 220,
    hueOff: i * 18,
  }));

  const particles = Array.from({ length: 40 }, () => ({
    x: Math.random() * W, y: Math.random() * H,
    vx: (Math.random() - 0.5) * 0.15, vy: -0.05 - Math.random() * 0.15,
    r: 0.6 + Math.random() * 1.4,
    a: 0.15 + Math.random() * 0.5,
  }));

  function getHue() {
    const v = getComputedStyle(document.documentElement).getPropertyValue('--hue').trim();
    return parseFloat(v) || 280;
  }

  function tick() {
    ctx.clearRect(0, 0, W, H);
    const hue = getHue();
    ctx.globalCompositeOperation = 'lighter';

    for (const b of blobs) {
      b.x += b.vx; b.y += b.vy;
      if (b.x < -b.r) b.x = W + b.r; if (b.x > W + b.r) b.x = -b.r;
      if (b.y < -b.r) b.y = H + b.r; if (b.y > H + b.r) b.y = -b.r;
      const h = (hue + b.hueOff) % 360;
      const g = ctx.createRadialGradient(b.x, b.y, 0, b.x, b.y, b.r);
      g.addColorStop(0, `oklch(0.55 0.22 ${h} / 0.25)`);
      g.addColorStop(0.5, `oklch(0.45 0.18 ${h} / 0.08)`);
      g.addColorStop(1, `oklch(0.4 0.15 ${h} / 0)`);
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(b.x, b.y, b.r, 0, Math.PI * 2); ctx.fill();
    }

    ctx.globalCompositeOperation = 'source-over';
    for (const p of particles) {
      p.x += p.vx; p.y += p.vy;
      if (p.y < -5) { p.y = H + 5; p.x = Math.random() * W; }
      if (p.x < -5) p.x = W + 5; if (p.x > W + 5) p.x = -5;
      ctx.fillStyle = `oklch(0.9 0.05 ${hue} / ${p.a})`;
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill();
    }

    requestAnimationFrame(tick);
  }
  tick();
})();
