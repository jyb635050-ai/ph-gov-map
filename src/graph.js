/* families and business groups with the ties between them, drawn on one canvas */
(() => {
  const P = PHG, d = P.d.fam, el = document.getElementById('fg'), cv = el.querySelector('canvas'), x = cv.getContext('2d'), css = v => getComputedStyle(document.documentElement).getPropertyValue('--' + v).trim(), LINE = { fam: '#c98a3c', own: '#c98a3c', riv: '#d2694f', ally: '#4a8ad4', biz: '#8e949d' };
  let W = 0, H = 0, k = 1, ox = 0, oy = 0, focus, over, raf = 0, glide, moved = 0, pinch = 0; const fingers = new Map();
  const N = d.f.filter(f => f.x != null).map(f => ({ id: f.id, n: f.n, z: f.z, x: f.x, y: f.y, r: 9 + 2.6 * Math.sqrt(f.s), s: f.s, who: [f.fc] })).concat(d.g.map(g => ({ id: g.id, co: 1, n: g.n, z: g.z.replace(/（.*/, ''), x: g.x, y: g.y, r: 21, s: 12, ab: g.ab, who: g.lead })));
  const by = Object.fromEntries(N.map(n => [n.id, n])), E = d.e.map(([a, b, l]) => [by[a], by[b], l[0][0]]).concat(d.ge.map(([a, b, t]) => [by[a], by[b], t])).filter(e => e[0] && e[1]);
  N.forEach(n => { const im = n.who.map(i => (P.who(i) || {}).i).find(Boolean); n.near = new Set(E.filter(e => e.includes(n)).map(e => e[0] === n ? e[1] : e[0])); if (im) { n.im = new Image(); n.im.onload = redraw; n.im.src = `img/s/${im}.webp` } });
  const hit = ([a, b]) => { let best, near = 1e9; for (const n of N) { const D = Math.hypot(n.x * k + ox - a, n.y * k + oy - b); if (D < n.r * k + 5 && D < near) { near = D; best = n } } return best };
  const zoom = (f, a, b) => { f = Math.max(.45, Math.min(5, k * f)) / k; ox = a - (a - ox) * f; oy = b - (b - oy) * f; k *= f; glide = null };
  const fit = (L, max) => { const e = (f, s, m) => f(...L.map(n => n[m] + s * n.r)), a = e(Math.min, -1, 'x') - 26, b = e(Math.max, 1, 'x') + 26, t = e(Math.min, -1, 'y') - 14, u = e(Math.max, 1, 'y') + 30, K = Math.min(max, (W - 40) / (b - a), (H - 90) / (u - t)); return [K, W / 2 - (a + b) / 2 * K, H / 2 + 20 - (t + u) / 2 * K] }, view = () => focus ? fit([focus, ...focus.near], 2.2) : fit(N, 2.4);
  function size() { const r = el.getBoundingClientRect(), q = Math.min(2, devicePixelRatio || 1); if (!r.width) return; W = r.width; H = r.height; cv.width = W * q; cv.height = H * q; [k, ox, oy] = view(); redraw() }
  function redraw() { raf = raf || requestAnimationFrame(draw) }
  function draw(now) {
    raf = 0; if (!W) return; if (glide) { glide(now); if (glide) redraw() }
    const F = over || focus, near = F && new Set([F, ...F.near]), off = n => near && !near.has(n), X = n => n.x * k + ox, Y = n => n.y * k + oy, tx = css('tx'), bg = css('bg'), q = cv.width / W, small = innerWidth < 760;
    const outline = n => { const r = n.r * k; x.beginPath(); n.co ? x.roundRect(X(n) - r, Y(n) - r, 2 * r, 2 * r, r * .42) : x.arc(X(n), Y(n), r, 0, 7) }, text = (s, a, b) => { x.fillText(s, a, b) }; x.setTransform(q, 0, 0, q, 0, 0); x.clearRect(0, 0, W, H); x.lineCap = x.lineJoin = 'round'; x.textAlign = 'center';
    for (const [a, b, t] of E) { const hot = F && (a === F || b === F); x.globalAlpha = !F ? .55 : hot ? .95 : .08; x.strokeStyle = LINE[t]; x.lineWidth = hot ? 2.4 : 1.5; x.setLineDash(t === 'riv' || t === 'biz' ? [5, 5] : []); x.beginPath(); x.moveTo(X(a), Y(a)); x.lineTo(X(b), Y(b)); x.stroke() } x.setLineDash([]);
    for (const n of N) {
      const r = n.r * k, a = X(n), b = Y(n), fill = n.co ? css('grp') : css('avb'); x.globalAlpha = off(n) ? .16 : 1; x.save(); outline(n); x.fillStyle = fill; x.fill(); x.textBaseline = 'middle';
      if (n.im && n.im.naturalWidth) { x.clip(); x.drawImage(n.im, a - r, b - r, 2 * r, 2 * r) } else { const s = n.ab || n.n[0]; x.fillStyle = n.co ? '#fff' : css('avt'); x.font = `650 ${r * (n.ab ? [0, .78, .78, .62][s.length] || .5 : .8)}px -apple-system,Helvetica`; text(s, a, b + 1) } x.restore();
      if (n === F || n.co) { outline(n); x.lineWidth = n === F ? 3 : 1.5; x.strokeStyle = n === F ? tx : fill; x.stroke() }
    }
    /* names, most important first; a name that would cover another name or a face is left out */
    const taken = [], faces = k < 1.1 ? N.filter(n => !off(n)).map(n => [n, X(n) - n.r * k, Y(n) - n.r * k, X(n) + n.r * k, Y(n) + n.r * k]) : [], fs = Math.max(small ? 10 : 11, Math.min(15, 8 + k * 3.2)); x.globalAlpha = 1; x.textBaseline = 'top'; x.font = `600 ${fs}px -apple-system,"PingFang SC",Helvetica,Arial`; x.strokeStyle = bg; x.lineWidth = 4; x.fillStyle = tx;
    for (const n of N.filter(n => !off(n)).sort((a, b) => (b === F) - (a === F) || b.s - a.s)) {
      const s = P.nm(n), a = X(n), b = Y(n) + n.r * k + 4, w = x.measureText(s).width / 2 + 3; if (taken.some(t => a - w < t[2] && a + w > t[0] && b < t[3] && b + fs + 2 > t[1]) || n !== F && faces.some(t => t[0] !== n && a - w + 3 < t[3] && a + w - 3 > t[1] && b + 2 < t[4] && b + fs - 2 > t[2])) continue;
      taken.push([a - w, b, a + w, b + fs + 2]); x.strokeText(s, a, b); text(s, a, b);
    }
  }
  const at = e => { const r = el.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top] }, up = e => { if (fingers.delete(e.pointerId) && moved < 6 && e.type === 'pointerup') { const n = hit(at(e)); if (n) P.nav((n.co ? '/fam/g/' : '/fam/') + n.id) } pinch = 0 };
  el.onpointerdown = e => { glide = null; fingers.set(e.pointerId, at(e)); moved = 0; el.setPointerCapture(e.pointerId) }; el.onpointerup = el.onpointercancel = up; el.onpointerleave = () => { over = null; redraw() };
  el.onpointermove = e => {
    const p = at(e), last = fingers.get(e.pointerId); if (!last) { const n = hit(p); if (n !== over) { over = n; el.style.cursor = n ? 'pointer' : ''; redraw() } return }
    moved += Math.abs(p[0] - last[0]) + Math.abs(p[1] - last[1]); fingers.set(e.pointerId, p); redraw(); if (fingers.size < 2) { ox += p[0] - last[0]; oy += p[1] - last[1]; return }
    const [a, b] = [...fingers.values()], D = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) zoom(D / pinch, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2); pinch = D;
  };
  el.addEventListener('wheel', e => { e.preventDefault(); zoom(Math.exp(-e.deltaY * (e.ctrlKey ? .012 : .0022)), ...at(e)); redraw() }, { passive: false }); new ResizeObserver(size).observe(el);
  P.graph = { N, redraw, show(id) { const n = by[id], was = focus; focus = n; if (!W || !n && !was) return redraw(); const from = [k, ox, oy], to = view(), t0 = performance.now(); glide = t => { const u = Math.min(1, (t - t0) / 650), e = 1 - Math.pow(1 - u, 3.2); [k, ox, oy] = from.map((a, i) => a + (to[i] - a) * e); if (u >= 1) glide = null }; redraw() } }; P.got('graph', {});
})();
