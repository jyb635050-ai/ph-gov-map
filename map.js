/* the map: shapes, colours, portraits, hover and click */
(function () {
  const P = PHG, d = P.d, M = P.map = {}; let map, mode = 'party', sel = null, hov = null, lit = new Set(), dimmed = false, ready = false, bgyOf = 0;
  const dark = () => document.documentElement.dataset.theme === 'dark';
  const PAL = () => dark() ? { sea: '#0b0d11', land: '#1b1d22', line: 'rgba(255,255,255,.13)', line2: 'rgba(255,255,255,.34)', tx: '#f2f2f5', tx2: '#a9adb6', halo: 'rgba(11,13,17,.9)', road: 'rgba(255,255,255,.13)', fo: .5, ring: '#26282e', sel: '#ffffff', none: '#3a3d45' } : { sea: '#e6ebf1', land: '#ffffff', line: 'rgba(40,50,70,.15)', line2: 'rgba(40,50,70,.42)', tx: '#1d1d1f', tx2: '#62666e', halo: 'rgba(255,255,255,.92)', road: 'rgba(60,70,90,.17)', fo: .38, ring: '#ffffff', sel: '#1d1d1f', none: '#dfe3ea' };
  /* ---- topology -> GeoJSON */
  const box = {}; M.box = box;
  function decode(arcs, q) { const A = new Array(arcs.length); return i => { const r = i < 0, k = r ? ~i : i; let a = A[k]; if (!a) { const s = arcs[k]; a = A[k] = []; let x = 0, y = 0; for (let j = 0; j < s.length; j += 2) { x += s[j]; y += s[j + 1]; a.push([x / q, y / q]) } } return r ? a.slice().reverse() : a } }
  function shape(get, polys, key) { const b = [999, 999, -999, -999]; const c = polys.map(p => p.map(r => { const o = []; r.forEach((i, n) => { const a = get(i); for (let j = n ? 1 : 0; j < a.length; j++) { const pt = a[j]; o.push(pt); if (pt[0] < b[0]) b[0] = pt[0]; if (pt[0] > b[2]) b[2] = pt[0]; if (pt[1] < b[1]) b[1] = pt[1]; if (pt[1] > b[3]) b[3] = pt[1] } }); if (o.length && (o[0][0] !== o[o.length - 1][0] || o[0][1] !== o[o.length - 1][1])) o.push(o[0]); return o })); if (key) box[key] = b; return { type: 'MultiPolygon', coordinates: c } }
  const FAM = '#c98a3c', TERM = { 1: '#7fb2e5', 2: '#3f7fc4', 3: '#d2694f' };
  function cols(kind, id) {
    const none = '#b9bfc9'; let party, pid, tm;
    if (kind === 'p') { const g = (P.V(id) || {}).gov; if (!g) return { cp: none, cf: none, ct: none }; party = g.pa; pid = g.p; tm = g.t }
    else { const m = P.local(id, 'm'); if (!m) return { cp: none, cf: none, ct: none }; party = m.p; pid = m.id; tm = m.t; if (!party && m.el) party = '' }
    const p = pid && d.people[pid]; return { cp: party ? P.pcol(party) : none, cf: p && p.fm ? FAM : none, ct: TERM[tm] || none }
  }
  const pname = id => P.nameV(id), lname = id => P.nameL(id);
  function data() {
    const g = d.geo, get = decode(g.arcs, g.q), pf = [], mf = [], pp = [], mp = [];
    for (const k in g.prov) { const v = g.prov[k], id = +k, c = cols('p', id), gv = (P.V(id) || {}).gov; pf.push({ type: 'Feature', id, properties: Object.assign({ id }, c), geometry: shape(get, v.a, 'p' + id) }); pp.push({ type: 'Feature', id, properties: { id, n: pname(id), s: -v.km, ic: gv ? 'g|' + (P.img(gv.p) ? gv.p : P.inits(P.pname(gv.p))) + '|' + P.pcol(gv.pa) : '' }, geometry: { type: 'Point', coordinates: [v.c[0] / g.q, v.c[1] / g.q] } }) }
    for (const k in g.mun) { const v = g.mun[k], id = +k, m = (P.L(id) || {}).m; mf.push({ type: 'Feature', id, properties: Object.assign({ id, pv: v.p }, cols('l', id)), geometry: shape(get, v.a, 'l' + id) }); mp.push({ type: 'Feature', id, properties: { id, n: lname(id), o: m ? m[0] : '', s: -((P.L(id) || {}).pop || 1), ic: m ? 'm|' + (m[2] && P.img(m[2]) ? m[2] : P.inits(m[0])) + '|' + P.pcol(m[1]) : '' }, geometry: { type: 'Point', coordinates: [v.c[0] / g.q, v.c[1] / g.q] } }) }
    for (const r in d.org.reg) { const b = [999, 999, -999, -999]; d.org.reg[r].p.forEach(p => { const q = box['p' + p]; if (!q) return; b[0] = Math.min(b[0], q[0]); b[1] = Math.min(b[1], q[1]); b[2] = Math.max(b[2], q[2]); b[3] = Math.max(b[3], q[3]) }); box['r' + r] = b }
    return { pf, mf, pp, mp }
  }
  const fc = f => ({ type: 'FeatureCollection', features: f });
  /* ---- portrait icons drawn on a canvas */
  function icon(id) {
    const [kind, who, col] = id.split('|'); const px = kind === 'g' ? 92 : 76, c = document.createElement('canvas'); c.width = c.height = px; const x = c.getContext('2d', { willReadFrequently: true }), r = px / 2, pal = PAL();
    const base = im => { x.clearRect(0, 0, px, px); x.beginPath(); x.arc(r, r, r - 1, 0, 7); x.fillStyle = col; x.fill(); x.beginPath(); x.arc(r, r, r - 5, 0, 7); x.fillStyle = pal.ring; x.fill(); x.save(); x.beginPath(); x.arc(r, r, r - 8, 0, 7); x.clip(); if (im) x.drawImage(im, 8, 8, px - 16, px - 16); else { x.fillStyle = dark() ? '#34363d' : '#e9ecf1'; x.fillRect(0, 0, px, px); x.fillStyle = dark() ? '#c6cad3' : '#5b6270'; x.font = '600 ' + Math.round(px * .33) + 'px -apple-system,Helvetica,Arial'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(who.length > 2 ? P.inits(P.pname(who)) : who, r, r + 1) } x.restore(); return x.getImageData(0, 0, px, px) };
    const face = who.length > 2 && d.faces && d.faces[who];
    map.addImage(id, base(null), { pixelRatio: 2 });
    if (face) { const im = new Image(); im.onload = () => { if (map.hasImage(id)) map.updateImage(id, base(im)) }; im.src = 'data:image/webp;base64,' + face }
  }
  /* ---- layers */
  const C = () => mode === 'party' ? ['get', 'cp'] : mode === 'family' ? ['get', 'cf'] : ['get', 'ct'];
  const op = (f, lo) => ['case', ['boolean', ['feature-state', 'lit'], false], Math.min(.95, f + .32), ['boolean', ['feature-state', 'h'], false], Math.min(.9, f + .18) * (dimmed ? .45 : 1), dimmed ? .05 : f * lo];
  function style() {
    const c = PAL(), font = ['Noto Sans Regular'], bold = ['Noto Sans Bold'], z = ['zoom'];
    return {
      version: 8, glyphs: 'https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf',
      sources: { omt: { type: 'vector', url: 'https://tiles.openfreemap.org/planet' }, prov: { type: 'geojson', data: M.g.P, tolerance: .3 }, mun: { type: 'geojson', data: M.g.M, tolerance: .3, maxzoom: 13 }, bgy: { type: 'geojson', data: fc([]), maxzoom: 15 }, pp: { type: 'geojson', data: M.g.PP }, mp: { type: 'geojson', data: M.g.MP }, bp: { type: 'geojson', data: fc([]) }, site: { type: 'geojson', data: fc([]) } },
      layers: [
        { id: 'sea', type: 'background', paint: { 'background-color': c.sea } },
        { id: 'land', type: 'fill', source: 'prov', paint: { 'fill-color': c.land, 'fill-antialias': false } },
        { id: 'prov-f', type: 'fill', source: 'prov', maxzoom: 8.2, paint: { 'fill-color': C(), 'fill-opacity': op(c.fo, 1) } },
        { id: 'mun-f', type: 'fill', source: 'mun', minzoom: 6.6, paint: { 'fill-color': C(), 'fill-opacity': op(c.fo, 1) } },
        { id: 'water', type: 'fill', source: 'omt', 'source-layer': 'water', minzoom: 7, filter: ['!=', 'class', 'swimming_pool'], paint: { 'fill-color': c.sea } },
        { id: 'road', type: 'line', source: 'omt', 'source-layer': 'transportation', minzoom: 8.5, filter: ['in', 'class', 'motorway', 'trunk', 'primary', 'secondary'], paint: { 'line-color': c.road, 'line-width': ['interpolate', ['linear'], z, 8.5, .4, 12, ['match', ['get', 'class'], 'motorway', 2.4, 'trunk', 1.8, 1], 16, 5] } },
        { id: 'street', type: 'line', source: 'omt', 'source-layer': 'transportation', minzoom: 12.5, filter: ['in', 'class', 'tertiary', 'minor'], paint: { 'line-color': c.road, 'line-width': ['interpolate', ['linear'], z, 12.5, .3, 17, 3] } },
        { id: 'mun-l', type: 'line', source: 'mun', minzoom: 6.6, paint: { 'line-color': c.line, 'line-width': ['interpolate', ['linear'], z, 6.6, .25, 11, 1.1] } },
        { id: 'bgy-f', type: 'fill', source: 'bgy', paint: { 'fill-color': c.sel, 'fill-opacity': ['case', ['boolean', ['feature-state', 'sel'], false], .2, ['boolean', ['feature-state', 'h'], false], .1, .001] } },
        { id: 'bgy-l', type: 'line', source: 'bgy', paint: { 'line-color': c.line2, 'line-width': ['case', ['boolean', ['feature-state', 'sel'], false], 2, .6] } },
        { id: 'prov-l', type: 'line', source: 'prov', paint: { 'line-color': c.line2, 'line-width': ['interpolate', ['linear'], z, 4, .35, 8, 1, 12, 1.8], 'line-opacity': .8 } },
        { id: 'prov-s', type: 'line', source: 'prov', layout: { 'line-join': 'round' }, paint: { 'line-color': c.sel, 'line-width': ['case', ['boolean', ['feature-state', 'sel'], false], 2, 0] } },
        { id: 'mun-s', type: 'line', source: 'mun', layout: { 'line-join': 'round' }, paint: { 'line-color': c.sel, 'line-width': ['case', ['boolean', ['feature-state', 'sel'], false], 2.2, 0] } },
        { id: 'prov-n', type: 'symbol', source: 'pp', maxzoom: 8, layout: { 'icon-image': ['get', 'ic'], 'icon-size': ['interpolate', ['linear'], z, 4.5, .56, 6, .78, 8, 1], 'icon-optional': true, 'icon-padding': 1, 'text-field': ['step', z, '', 5.9, ['get', 'n']], 'text-font': bold, 'text-size': ['interpolate', ['linear'], z, 5.9, 10.5, 8, 13.5], 'text-offset': ['interpolate', ['linear'], z, 5.9, ['literal', [0, 1.8]], 8, ['literal', [0, 1.9]]], 'text-anchor': 'top', 'text-max-width': 8, 'text-optional': true, 'symbol-sort-key': ['get', 's'] }, paint: { 'icon-opacity': dimmed ? 0 : 1, 'text-color': c.tx, 'text-halo-color': c.halo, 'text-halo-width': 1.3 } },
        { id: 'mun-n', type: 'symbol', source: 'mp', minzoom: 8, maxzoom: 15, filter: ['!=', ['get', 'id'], bgyOf], layout: { 'icon-image': ['get', 'ic'], 'icon-size': ['interpolate', ['linear'], z, 8, .6, 11, 1], 'icon-optional': true, 'icon-padding': 1, 'text-field': ['step', z, '', 8.5, ['get', 'n'], 10.2, ['format', ['get', 'n'], {}, '\n', {}, ['get', 'o'], { 'font-scale': .84, 'text-font': ['literal', font], 'text-color': c.tx2 }]], 'text-font': bold, 'text-size': ['interpolate', ['linear'], z, 8.5, 10.5, 12, 13], 'text-offset': ['interpolate', ['linear'], z, 8.5, ['literal', [0, 1.35]], 11, ['literal', [0, 1.75]]], 'text-anchor': 'top', 'text-max-width': 12, 'text-optional': true, 'symbol-sort-key': ['get', 's'] }, paint: { 'icon-opacity': dimmed ? 0 : 1, 'text-color': c.tx, 'text-halo-color': c.halo, 'text-halo-width': 1.3 } },
        { id: 'bgy-n', type: 'symbol', source: 'bp', minzoom: 11.2, layout: { 'text-field': ['get', 'n'], 'text-font': font, 'text-size': ['interpolate', ['linear'], z, 11.2, 10, 15, 14], 'text-max-width': 8, 'text-padding': 6 }, paint: { 'text-color': c.tx, 'text-halo-color': c.halo, 'text-halo-width': 1.2 } },
        { id: 'site-c', type: 'circle', source: 'site', paint: { 'circle-radius': 6, 'circle-color': c.sel, 'circle-stroke-color': c.ring, 'circle-stroke-width': 2.5 } },
        { id: 'site-n', type: 'symbol', source: 'site', layout: { 'text-field': ['get', 'n'], 'text-font': bold, 'text-size': 12.5, 'text-offset': [0, .9], 'text-anchor': 'top', 'text-max-width': 11, 'text-optional': true }, paint: { 'text-color': c.tx, 'text-halo-color': c.halo, 'text-halo-width': 1.6 } }
      ]
    }
  }
  /* ---- feature state */
  const st = (k, s) => { if (!k || !map) return; const src = k[0] === 'p' ? 'prov' : k[0] === 'l' ? 'mun' : 'bgy'; try { map.setFeatureState({ source: src, id: +k.slice(1) }, s) } catch (e) { } };
  function hover(k) { if (k === hov) return; st(hov, { h: false }); hov = k; st(k, { h: true }) }
  M.select = k => { if (sel === k) return; st(sel, { sel: false }); sel = k; st(k, { sel: true }) };
  M.light = (keys, sites) => { lit.forEach(k => st(k, { lit: false })); lit = new Set(keys || []); lit.forEach(k => st(k, { lit: true })); dimmed = lit.size > 0 || (sites || []).length > 0; if (ready) repaint(); M._sites = sites || []; const s = ready && map.getSource('site'); if (s) s.setData(fc(M._sites.map(x => ({ type: 'Feature', properties: { n: x.n }, geometry: { type: 'Point', coordinates: M.center(x.id) } })))) };
  function repaint() { const c = PAL();['prov-f', 'mun-f'].forEach(l => { map.setPaintProperty(l, 'fill-color', C()); map.setPaintProperty(l, 'fill-opacity', op(c.fo, 1)) });['prov-n', 'mun-n'].forEach(l => map.setPaintProperty(l, 'icon-opacity', dimmed ? 0 : 1)) }
  M.center = id => { const g = d.geo, v = g.mun[id] || g.prov[id]; return [v.c[0] / g.q, v.c[1] / g.q] };
  M.mode = m => { mode = m; if (ready) repaint() };
  /* ---- camera */
  const phone = () => innerWidth <= 760; M.sheetOpen = false;
  M.pad = () => phone() ? { left: 24, right: 24, top: 110, bottom: Math.round(innerHeight * .46) } : { left: (innerWidth <= 1180 ? 360 : 388) + 40, right: (M.sheetOpen ? 420 : 0) + 56, top: 76, bottom: 50 };
  const HOME = [117.1, 4.7, 126.7, 20.9];
  M.fly = (b, o) => { if (!map || !b) return; const p = Object.assign({}, M.pad()); if (o && o.top) { p.top += o.top; p.bottom += 40 } if (p.left + p.right > innerWidth - 120) { p.right = 30 } const cam = map.cameraForBounds([[b[0], b[1]], [b[2], b[3]]], { padding: p, maxZoom: (o && o.max) || 14 }); if (!cam) return; const go = { center: cam.center, zoom: cam.zoom, bearing: 0, pitch: 0 }; if (o && o.jump) map.jumpTo(go); else map.flyTo(Object.assign(go, { duration: matchMedia('(prefers-reduced-motion:reduce)').matches ? 0 : Math.min(1500, 650 + Math.abs(map.getZoom() - cam.zoom) * 170), curve: 1.25, essential: true, easing: t => 1 - Math.pow(1 - t, 3.4) })) };
  M.home = o => M.fly(HOME, o);
  /* ---- barangays */
  const skip = () => { if (ready) map.setFilter('mun-n', ['!=', ['get', 'id'], bgyOf]) };
  M.bgy = (id, cb) => { const k = 'b' + id, done = v => { if (bgyOf === id) draw(v); cb && cb(v) }; bgyOf = id; skip(); if (d[k]) return done(d[k]); P._w[id] = done; const s = document.createElement('script'); s.src = 'data/bgy/' + id + '.js'; s.onerror = () => cb && cb(null); document.head.appendChild(s) };
  function draw(v) { if (!ready || !map.getSource('bgy')) return; const get = decode(v.arcs, v.q), F = [], Q = []; v.b.forEach(b => { const id = b[0]; F.push({ type: 'Feature', id, properties: { id, n: b[1] }, geometry: shape(get, b[2], 'b' + v.id + '/' + id) }); Q.push({ type: 'Feature', properties: { n: b[1] }, geometry: { type: 'Point', coordinates: [b[3][0] / v.q, b[3][1] / v.q] } }) }); map.getSource('bgy').setData(fc(F)); map.getSource('bp').setData(fc(Q)) }
  M.noBgy = () => { if (!bgyOf) return; bgyOf = 0; skip(); if (ready) { map.getSource('bgy').setData(fc([])); map.getSource('bp').setData(fc([])) } };
  /* ---- tooltip and clicks */
  const tip = document.getElementById('tip');
  function pick(pt) {
    const z = map.getZoom(); if (bgyOf) { const b = map.queryRenderedFeatures(pt, { layers: ['bgy-f'] })[0]; if (b) return { k: 'b' + b.id, t: 'b', id: b.id, n: b.properties.n } }
    const s = map.queryRenderedFeatures(pt, { layers: z < 8 ? ['prov-n'] : ['mun-n'] })[0]; if (s && !dimmed) return { k: (z < 8 ? 'p' : 'l') + s.properties.id, t: z < 8 ? 'p' : 'l', id: s.properties.id };
    const m = z >= 7.1 && map.queryRenderedFeatures(pt, { layers: ['mun-f'] })[0]; if (m) return { k: 'l' + m.id, t: 'l', id: m.id };
    const p = map.queryRenderedFeatures(pt, { layers: z < 8.2 ? ['prov-f'] : ['land'] })[0]; if (!p) return null;
    if (sel === 'p' + p.id && z >= 6.6) { const q = map.queryRenderedFeatures(pt, { layers: ['mun-f'] })[0]; if (q) return { k: 'l' + q.id, t: 'l', id: q.id } } return { k: 'p' + p.id, t: 'p', id: p.id }
  }
  const post = (who, pa, role) => `<span>${P.esc(role)}　${P.esc(who)}</span>${pa ? `<span>${P.ptag(pa)}</span>` : ''}`;
  function tipHtml(f) { if (f.t === 'p') { const v = P.V(f.id); return `<b>${P.esc(P.nameV(f.id))}</b>` + (v && v.gov ? post(P.pname(v.gov.p), v.gov.pa, P.t('gov')) : '') } if (f.t === 'l') { const m = P.local(f.id, 'm'); return `<b>${P.esc(P.nameL(f.id))}</b>` + (m ? post(m.n, m.p, P.t(P.isCity(f.id) ? 'mayC' : 'mayT')) : '') } const c = ((d.org.bgy[bgyOf] || {}).cap || {})[f.n]; return `<b>${P.esc(f.n)}</b>` + (c ? post(c, '', P.t('captain')) : '') }
  /* ---- start */
  M.start = onpick => {
    const g = data(); M.g = { P: fc(g.pf), M: fc(g.mf), PP: fc(g.pp), MP: fc(g.mp) };
    map = M.m = new maplibregl.Map({ container: 'map', style: style(), center: [121.9, 12.4], zoom: 5, minZoom: 4, maxZoom: 17, maxBounds: [[104, -4], [140, 29]], attributionControl: false, localIdeographFontFamily: '"PingFang SC","Microsoft YaHei",sans-serif', fadeDuration: 180, dragRotate: false, pitchWithRotate: false, renderWorldCopies: false, maxPitch: 0 });
    map.touchZoomRotate.disableRotation(); map.keyboard.disableRotation(); map.scrollZoom.setWheelZoomRate(1 / 260); map.scrollZoom.setZoomRate(1 / 75);
    map.addControl(new maplibregl.AttributionControl({ compact: false, customAttribution: 'Boundaries: PSA/NAMRIA via faeldon · OpenFreeMap © OpenMapTiles © OpenStreetMap' }), 'bottom-right');
    M.home({ jump: 1 }); map.on('styleimagemissing', e => icon(e.id));
    map.once('style.load', () => { ready = true; if (d.faces) M.faces(); if (sel) { const s = sel; sel = null; M.select(s) } M.light([...lit], M._sites); if (bgyOf && d['b' + bgyOf]) draw(d['b' + bgyOf]) });
    let last = null, raf = 0;
    map.on('mousemove', e => { last = e; if (!raf) raf = requestAnimationFrame(() => { raf = 0; if (map.isMoving() && !map.isZooming()) return; const f = pick(last.point); hover(f ? f.k : null); map.getCanvas().style.cursor = f ? 'pointer' : ''; if (f && !phone()) { tip.hidden = false; if (tip._k !== f.k) { tip._k = f.k; tip.innerHTML = tipHtml(f) } const w = tip.offsetWidth, x = Math.min(last.point.x + 16, innerWidth - w - 12), y = Math.min(last.point.y + 18, innerHeight - tip.offsetHeight - 12); tip.style.transform = `translate(${x}px,${y}px)` } else tip.hidden = true }) });
    map.on('mouseout', () => { hover(null); tip.hidden = true }); map.on('movestart', () => { tip.hidden = true });
    map.on('click', e => { const f = pick(e.point); tip.hidden = true; onpick(f, bgyOf) });
    map.on('error', () => { }); document.getElementById('zin').onclick = () => map.zoomIn({ duration: 320 }); document.getElementById('zout').onclick = () => map.zoomOut({ duration: 320 });
  };
  /* language or theme change: rebuild names, colours and icons in place */
  M.restyle = lang => { if (!map) return; tip._k = null; if (lang) { M.g.PP.features.forEach(f => f.properties.n = pname(f.id)); M.g.MP.features.forEach(f => f.properties.n = lname(f.id)) } const ids = map.listImages().filter(i => i.includes('|')); ready = false; map.setStyle(style(), { diff: false }); map.once('style.load', () => { ready = true; const s = sel; sel = null; M.select(s); M.light([...lit], M._sites); if (bgyOf && d['b' + bgyOf]) draw(d['b' + bgyOf]) }) };
  M.recolor = () => { if (!M.g || !ready) return; M.g.M.features.forEach(f => Object.assign(f.properties, cols('l', f.id))); map.getSource('mun').setData(M.g.M) };
  M.faces = () => { if (!map || !ready) return; map.listImages().filter(i => i.includes('|')).forEach(i => { const w = i.split('|')[1]; if (w.length > 2 && d.faces[w]) { map.removeImage(i); icon(i) } }) };
  M.legend = () => { if (mode === 'family') return [[FAM, P.t('l_famy')], ['#b9bfc9', P.t('l_famn')]]; if (mode === 'term') return [[TERM[1], P.t('l_t1')], [TERM[2], P.t('l_t2')], [TERM[3], P.t('l_t3')], ['#b9bfc9', P.t('l_tx')]]; return ['PFP', 'LAKAS', 'NP', 'NPC', 'NUP', 'PDPLBN', 'LP'].map(c => [P.pcol(c), P.t('s_' + c)]).concat([['#a3aab5', P.t('l_oth')]]) };
})();
