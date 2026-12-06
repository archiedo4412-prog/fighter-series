(() => {
  const CFG = JSON.parse(document.getElementById('cfg').textContent);
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];

  /* ---------- preloader ---------- */
  const start = () => {
    $('.loader')?.classList.add('done');
    document.body.classList.add('ready');
  };
  window.addEventListener('load', () => setTimeout(start, reduce ? 0 : 900));
  setTimeout(start, 2500); // fail-safe

  /* ---------- header, progress, mobile bar ---------- */
  const nav = $('header.nav'), prog = $('.progress'), mbar = $('.mbar');
  const onScroll = () => {
    const y = scrollY, h = document.documentElement.scrollHeight - innerHeight;
    nav.classList.toggle('scrolled', y > 30);
    prog.style.transform = `scaleX(${h > 0 ? y / h : 0})`;
    mbar?.classList.toggle('show', y > innerHeight * 0.6);
  };
  addEventListener('scroll', onScroll, { passive: true });
  onScroll();
  const menu = $('.nav ul');
  $('.menu-btn')?.addEventListener('click', () => menu.classList.toggle('open'));
  $$('.nav ul a').forEach(a => a.addEventListener('click', () => menu.classList.remove('open')));

  /* ---------- reveal on scroll ---------- */
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    e.target.classList.add('in');
    if (e.target.matches('[data-count]')) count(e.target);
    io.unobserve(e.target);
  }), { threshold: 0.18, rootMargin: '0px 0px -40px 0px' });
  $$('[data-reveal],.steps,[data-count],.score .stars').forEach(el => io.observe(el));
  const starIO = new IntersectionObserver(es => es.forEach(e => e.isIntersecting && e.target.classList.add('lit')), { threshold: .5 });
  $$('.score .stars').forEach(el => starIO.observe(el));

  /* ---------- counters ---------- */
  function count(el) {
    const raw = el.dataset.count;
    const m = raw.match(/^([^\d]*)([\d.]+)(.*)$/);
    if (!m || reduce) return;
    const [, pre, num, post] = m;
    const target = parseFloat(num), dec = (num.split('.')[1] || '').length;
    if (target > 10000) return;
    const t0 = performance.now(), dur = 1600;
    const tick = t => {
      const p = Math.min(1, (t - t0) / dur), k = 1 - Math.pow(1 - p, 4);
      el.textContent = pre + (target * k).toFixed(dec) + post;
      if (p < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  /* ---------- tilt + spotlight cards ---------- */
  const fine = matchMedia('(pointer:fine)').matches;
  if (fine && !reduce) {
    $$('.card').forEach(c => {
      c.addEventListener('pointermove', e => {
        const r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
        c.style.setProperty('--mx', x * 100 + '%'); c.style.setProperty('--my', y * 100 + '%');
        c.style.transform = `perspective(900px) rotateX(${(0.5 - y) * 7}deg) rotateY(${(x - 0.5) * 9}deg) translateY(-4px)`;
      });
      c.addEventListener('pointerleave', () => c.style.transform = '');
    });
    const hc = $('.hero-card');
    if (hc) addEventListener('pointermove', e => {
      const x = e.clientX / innerWidth - .5, y = e.clientY / innerHeight - .5;
      hc.style.transform = `perspective(1100px) rotateY(${x * 12}deg) rotateX(${-y * 10}deg)`;
    });
    $$('.btn').forEach(b => {
      b.addEventListener('pointermove', e => {
        const r = b.getBoundingClientRect();
        b.style.transform = `translate(${(e.clientX - r.left - r.width / 2) * .18}px,${(e.clientY - r.top - r.height / 2) * .25}px)`;
      });
      b.addEventListener('pointerleave', () => b.style.transform = '');
    });
  }

  /* ---------- FAQ smooth accordion ---------- */
  $$('.faq details').forEach(d => {
    const s = $('summary', d), a = $('.ans', d);
    s.addEventListener('click', ev => {
      ev.preventDefault();
      if (d.open) {
        a.style.height = a.scrollHeight + 'px';
        requestAnimationFrame(() => a.style.height = '0px');
        setTimeout(() => d.open = false, 420);
      } else {
        d.open = true; a.style.height = '0px';
        requestAnimationFrame(() => a.style.height = a.scrollHeight + 'px');
        setTimeout(() => a.style.height = 'auto', 460);
      }
    });
  });

  /* ---------- open-now badge ---------- */
  const st = $('.status');
  if (st && CFG.open) {
    const parts = new Intl.DateTimeFormat('en-AU', { timeZone: CFG.tz, weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false }).formatToParts(new Date());
    const g = k => parts.find(p => p.type === k)?.value;
    const day = g('weekday').toLowerCase().slice(0, 3), mins = (+g('hour') % 24) * 60 + +g('minute');
    const span = CFG.open[day];
    let open = false;
    if (span) { const [a, b] = span.split('-').map(t => t.split(':').reduce((h, m) => +h * 60 + +m)); open = mins >= a && mins < b; }
    st.classList.add(open ? 'open' : 'closed');
    st.lastChild.textContent = open ? 'Open now' : 'Closed right now';
    st.hidden = false;
  }

  /* ---------- quote form ---------- */
  const toast = msg => { const t = $('.toast'); t.textContent = msg; t.classList.add('show'); setTimeout(() => t.classList.remove('show'), 4200); };
  $('form.quote')?.addEventListener('submit', e => {
    e.preventDefault();
    const f = new FormData(e.target);
    const body = `Hi ${CFG.name}, I'd like a quote.\nName: ${f.get('name')}\nPhone: ${f.get('phone')}\nSuburb: ${f.get('suburb')}\n${f.get('msg')}`;
    if (CFG.phone) {
      location.href = `sms:${CFG.phone.replace(/\s/g, '')}?&body=${encodeURIComponent(body)}`;
      toast('Opening your messages app…');
    } else {
      navigator.clipboard?.writeText(body).catch(() => {});
      toast('Message copied. Paste it when you contact them.');
      setTimeout(() => open(CFG.contactUrl, '_blank', 'noopener'), 900);
    }
  });

  /* ---------- hero canvas effects ---------- */
  const cv = $('.hero canvas');
  if (!cv || reduce) return;
  const ctx = cv.getContext('2d');
  let W, H, DPR = Math.min(devicePixelRatio || 1, 2), parts = [], t = 0;
  const A = CFG.accent, B = CFG.accent2, INK = CFG.ink;
  const rnd = (a, b) => a + Math.random() * (b - a);
  const resize = () => { W = cv.clientWidth; H = cv.clientHeight; cv.width = W * DPR; cv.height = H * DPR; ctx.setTransform(DPR, 0, 0, DPR, 0, 0); init(); };
  const alpha = (hex, a) => { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; };
  let mouse = { x: -999, y: -999 };
  cv.parentElement.addEventListener('pointermove', e => { const r = cv.getBoundingClientRect(); mouse = { x: e.clientX - r.left, y: e.clientY - r.top }; });

  const FX = {
    chrome: {
      init() { parts = Array.from({ length: 70 }, () => ({ x: rnd(0, W), y: rnd(0, H), r: rnd(1, 3.5), v: rnd(1.5, 4) })); },
      draw() {
        for (let i = 0; i < 3; i++) {
          const x = ((t * (1.2 + i * .5) + i * 500) % (W + 800)) - 400;
          const g = ctx.createLinearGradient(x, 0, x + 260, H);
          g.addColorStop(0, 'transparent'); g.addColorStop(.5, alpha(B, .07)); g.addColorStop(1, 'transparent');
          ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x + 120, 0); ctx.lineTo(x + 380, H); ctx.lineTo(x + 260, H); ctx.fill();
        }
        parts.forEach(p => { p.y += p.v; p.x += p.v * .25; if (p.y > H) { p.y = -10; p.x = rnd(-100, W); }
          ctx.fillStyle = alpha(B, .35); ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 7); ctx.fill(); });
      }
    },
    bubbles: {
      init() { parts = Array.from({ length: 45 }, () => ({ x: rnd(0, W), y: rnd(0, H), r: rnd(4, 26), v: rnd(.3, 1.1), w: rnd(0, 6) })); },
      draw() {
        parts.forEach(p => { p.y -= p.v; p.x += Math.sin(t / 60 + p.w) * .4; if (p.y < -40) { p.y = H + 40; p.x = rnd(0, W); }
          const dx = p.x - mouse.x, dy = p.y - mouse.y, d = Math.hypot(dx, dy); if (d < 120) { p.x += dx / d * 2; p.y += dy / d * 2; }
          ctx.strokeStyle = alpha(A, .35); ctx.lineWidth = 1.2; ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 7); ctx.stroke();
          ctx.fillStyle = alpha('#ffffff', .5); ctx.beginPath(); ctx.arc(p.x - p.r * .35, p.y - p.r * .35, p.r * .18, 0, 7); ctx.fill(); });
      }
    },
    sawdust: {
      init() { parts = Array.from({ length: 90 }, () => ({ x: rnd(0, W), y: rnd(0, H), r: rnd(1, 3), vx: rnd(-.3, .3), vy: rnd(.15, .6), c: Math.random() < .5 ? A : B })); },
      draw() {
        parts.forEach(p => { p.x += p.vx + Math.sin(t / 90 + p.y / 50) * .3; p.y += p.vy; if (p.y > H) { p.y = -5; p.x = rnd(0, W); }
          ctx.fillStyle = alpha(p.c, .45); ctx.fillRect(p.x, p.y, p.r * 2, p.r); });
        ctx.strokeStyle = alpha(INK, .05); ctx.lineWidth = 1;
        for (let x = (t * .3) % 60 - 60; x < W; x += 60) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
      }
    },
    blueprint: {
      init() { parts = Array.from({ length: 55 }, () => ({ x: rnd(0, W), y: rnd(0, H), vx: rnd(-.25, .25), vy: rnd(-.25, .25) })); },
      draw() {
        ctx.strokeStyle = alpha(B, .07); ctx.lineWidth = 1;
        for (let x = 0; x < W; x += 48) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
        for (let y = 0; y < H; y += 48) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
        parts.forEach(p => { p.x += p.vx; p.y += p.vy; if (p.x < 0 || p.x > W) p.vx *= -1; if (p.y < 0 || p.y > H) p.vy *= -1; });
        for (let i = 0; i < parts.length; i++) for (let j = i + 1; j < parts.length; j++) {
          const a = parts[i], b = parts[j], d = Math.hypot(a.x - b.x, a.y - b.y);
          if (d < 140) { ctx.strokeStyle = alpha(A, .28 * (1 - d / 140)); ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke(); }
        }
        parts.forEach(p => { ctx.fillStyle = alpha(A, .7); ctx.fillRect(p.x - 1.5, p.y - 1.5, 3, 3); });
      }
    },
    leaves: {
      init() { parts = Array.from({ length: 34 }, () => ({ x: rnd(0, W), y: rnd(-H, H), s: rnd(8, 18), a: rnd(0, 6), va: rnd(-.03, .03), vy: rnd(.4, 1.1), c: Math.random() < .7 ? A : B })); },
      draw() {
        parts.forEach(p => { p.y += p.vy; p.x += Math.sin(t / 50 + p.s) * .8; p.a += p.va; if (p.y > H + 20) { p.y = -20; p.x = rnd(0, W); }
          ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.a); ctx.fillStyle = alpha(p.c, .55);
          ctx.beginPath(); ctx.moveTo(0, -p.s); ctx.quadraticCurveTo(p.s * .8, 0, 0, p.s); ctx.quadraticCurveTo(-p.s * .8, 0, 0, -p.s); ctx.fill();
          ctx.strokeStyle = alpha('#ffffff', .4); ctx.beginPath(); ctx.moveTo(0, -p.s); ctx.lineTo(0, p.s); ctx.stroke(); ctx.restore(); });
      }
    },
    steam: {
      init() { parts = Array.from({ length: 40 }, () => ({ x: rnd(0, W), y: rnd(0, H), r: rnd(30, 90), v: rnd(.3, .9), o: rnd(0, 6) })); },
      draw() {
        parts.forEach(p => { p.y -= p.v; p.x += Math.sin(t / 70 + p.o) * .6; if (p.y < -p.r) { p.y = H + p.r; p.x = rnd(0, W); }
          const g = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r);
          g.addColorStop(0, alpha(B, .09)); g.addColorStop(1, 'transparent'); ctx.fillStyle = g; ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 7); ctx.fill(); });
        ctx.strokeStyle = alpha(A, .18); ctx.lineWidth = 2;
        for (let k = 0; k < 4; k++) { ctx.beginPath(); for (let y = H; y > 0; y -= 8) { const x = W * (.15 + k * .23) + Math.sin(y / 40 + t / 30 + k) * 18; y === H ? ctx.moveTo(x, y) : ctx.lineTo(x, y); } ctx.stroke(); }
      }
    },
    cracks: {
      init() { parts = []; },
      draw() {
        ctx.strokeStyle = alpha(INK, .04);
        for (let x = 0; x < W; x += 6) for (let y = (x * 7) % 11; y < H; y += 23) ctx.strokeRect(x, y, 1, 1);
        if (parts.length < 9 && Math.random() < .04) parts.push({ pts: [[rnd(0, W), rnd(0, H)]], life: 0, dir: rnd(0, 6.28) });
        parts.forEach(c => { c.life++;
          if (c.life < 90) { const [x, y] = c.pts[c.pts.length - 1]; c.dir += rnd(-.6, .6); c.pts.push([x + Math.cos(c.dir) * 7, y + Math.sin(c.dir) * 7]); }
          const a = c.life < 150 ? 1 : Math.max(0, 1 - (c.life - 150) / 60);
          ctx.strokeStyle = alpha(A, .65 * a); ctx.lineWidth = 2; ctx.beginPath(); c.pts.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.stroke(); });
        parts = parts.filter(c => c.life < 210);
      }
    },
    tiles: {
      init() { const s = 64; parts = []; for (let x = 0; x < W + s; x += s) for (let y = 0; y < H + s; y += s) parts.push({ x, y, s, ph: rnd(0, 6.28), sp: rnd(.01, .03) }); },
      draw() {
        parts.forEach(p => { const v = (Math.sin(t * p.sp + p.ph) + 1) / 2, d = Math.hypot(p.x + 32 - mouse.x, p.y + 32 - mouse.y), h = d < 160 ? 1 - d / 160 : 0;
          ctx.fillStyle = alpha(v > .5 ? A : B, .05 + v * .07 + h * .25); ctx.fillRect(p.x + 3, p.y + 3, p.s - 6, p.s - 6); });
      }
    },
    sparks: {
      init() { parts = []; },
      draw() {
        if (Math.random() < .5) { const x = rnd(0, W), y = rnd(0, H); for (let i = 0; i < 8; i++) parts.push({ x, y, vx: rnd(-3, 3), vy: rnd(-3, 1), l: 1, c: Math.random() < .7 ? A : B }); }
        parts.forEach(p => { p.x += p.vx; p.y += p.vy; p.vy += .08; p.l -= .015;
          ctx.strokeStyle = alpha(p.c, Math.max(0, p.l) * .8); ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(p.x - p.vx * 3, p.y - p.vy * 3); ctx.stroke(); });
        parts = parts.filter(p => p.l > 0).slice(-400);
        if (t % 140 < 10) { ctx.strokeStyle = alpha(B, .5 - (t % 140) / 20); ctx.lineWidth = 1.5; ctx.beginPath(); let x = W * .1, y = rnd(0, H); ctx.moveTo(x, y); while (x < W * .9) { x += rnd(15, 40); y += rnd(-25, 25); ctx.lineTo(x, y); } ctx.stroke(); }
      }
    },
  };
  const fx = FX[CFG.effect] || FX.bubbles;
  const init = () => fx.init();
  resize(); addEventListener('resize', resize);
  let visible = true;
  new IntersectionObserver(([e]) => visible = e.isIntersecting).observe(cv);
  const loop = () => { if (visible) { t++; ctx.clearRect(0, 0, W, H); fx.draw(); } requestAnimationFrame(loop); };
  loop();
})();
