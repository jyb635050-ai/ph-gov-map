/* the zoomable map. It shows what the current page asks for in PHG.see: sel, lit, sites, bgy, box */
(() => {
  const P = PHG, d = P.d, M = P.map = {}, $ = s => document.querySelector(s), c = n => getComputedStyle(document.documentElement).getPropertyValue('--' + n).trim(), phone = () => innerWidth <= 760;
  const HOME = [117.1, 4.7, 126.7, 20.9], box = M.box = {}, tip = $('#tip'), list = f => ({ type: 'FeatureCollection', features: f }), feature = (id, geometry, p) => ({ type: 'Feature', id, geometry, properties: { id, ...p } }), point = (x, y, q) => ({ type: 'Point', coordinates: [x / q, y / q] });
  let map, ready = false, G, on = { sel: [], lit: [], h: [] }, villages = 0, sites, dim = false;

  /* ---- shapes: each number is the step from the one before, written in base 45 */
  const numbers = s => { const o = []; let v = 0; for (let i = 0; i < s.length; i++) { let k = s.charCodeAt(i); k -= 35 + (k > 39) + (k > 92); v = v * 45 + k % 45; if (k < 45) { o.push(v % 2 ? -(v + 1) / 2 : v / 2); v = 0 } else v++ } return o };
  function shaper({ arcs, q }) {
    const X = numbers(arcs[1]), Y = numbers(arcs[2]); let i = 0, x = 0, y = 0, at = 0; const line = numbers(arcs[0]).map(n => Array.from({ length: n }, () => [(x += X[i]) / q, (y += Y[i++]) / q]));
    return (key, polys) => {
      const b = box[key] = [999, 999, -999, -999];
      return { type: 'MultiPolygon', coordinates: polys.map(p => p.map(r => {
        const o = []; for (const step of r) { at += step; const a = at < 0 ? line[~at].slice().reverse() : line[at]; for (let j = o.length ? 1 : 0; j < a.length; j++) o.push(a[j]) }
        for (const [x, y] of o) { if (x < b[0]) b[0] = x; if (x > b[2]) b[2] = x; if (y < b[1]) b[1] = y; if (y > b[3]) b[3] = y }
        if (String(o[0]) !== String(o[o.length - 1])) o.push(o[0]); return o;
      })) };
    };
  }
  const look = m => { const p = m && P.who(m.id); return { party: m && m.p ? P.color(m.p) : P.NONE, family: p && p.fm ? P.FAMILY : P.NONE, term: m && P.TERM[m.t] || P.NONE } };
  const badge = (m, k) => m ? `${k}|${(P.who(m.id) || {}).i ? m.id : P.inits(m.n)}|${P.color(m.p)}` : '';
  function build() {
    const g = d.geo, shape = shaper(g), all = (t, places, k) => { const f = [], n = []; for (const u in g[t]) { const [x, y, polys, km] = g[t][u], m = P.local(u, 'm'); f.push(feature(+u, shape(t + u, polys), look(m))); n.push(feature(+u, point(x, y, g.q), { n: P.nm(places[u]), o: m ? m.n : '', s: -(km || places[u].pop), ic: badge(m, k) })) } return [list(f), list(n)] };
    const [prov, pp] = all('p', d.prov, 'g'), [mun, mp] = all('l', d.lgu, 'm'); G = { prov, pp, mun, mp };
  }

  /* ---- portraits are drawn in a ring of the party colour; initials until the photo is there */
  function icon(id) {
    const [kind, who, col] = id.split('|'), px = kind === 'g' ? 92 : 76, x = Object.assign(document.createElement('canvas'), { width: px, height: px }).getContext('2d', { willReadFrequently: true }), r = px / 2, disc = (k, f) => { x.beginPath(); x.arc(r, r, r - k, 0, 7); x.fillStyle = f; x.fill() };
    const draw = im => { disc(1, col); disc(5, c('ring')); disc(8, c('avb')); if (im) { x.save(); x.clip(); x.drawImage(im, 8, 8, px - 16, px - 16); x.restore() } else { x.fillStyle = c('avt'); x.font = `600 ${Math.round(px * .33)}px -apple-system,Helvetica,Arial`; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(who.length > 2 ? P.inits(P.who(who).n) : who, r, r + 1) } return x.getImageData(0, 0, px, px) };
    const face = who.length > 2 && d.faces && d.faces[who]; map.addImage(id, draw(), { pixelRatio: 2 });
    if (face) { const im = new Image(); im.onload = () => { if (map.hasImage(id)) map.updateImage(id, draw(im)) }; im.src = 'data:image/webp;base64,' + face }
  }
  M.faces = () => { if (ready) map.listImages().filter(i => d.faces[i.split('|')[1]]).forEach(i => { map.removeImage(i); icon(i) }) };

  /* ---- layers */
  const z = (...a) => ['interpolate', ['linear'], ['zoom'], ...a], state = (k, a, b) => ['case', ['boolean', ['feature-state', k], false], a, b], FILLS = ['prov-f', 'mun-f'], LABELS = ['prov-n', 'mun-n'], others = () => ['!=', ['get', 'id'], P.see.bgy || 0];
  const paint = () => { const f = +c('fo'); return { 'fill-color': ['get', P.mode], 'fill-opacity': state('lit', Math.min(.95, f + .32), state('h', (f + .18) * (dim ? .45 : 1), dim ? .05 : f)) } };
  function style() {
    const font = ['Noto Sans Regular'], bold = ['Noto Sans Bold'], geo = (data, o) => ({ type: 'geojson', data, ...o }), line = (id, source, paint, o) => ({ id, type: 'line', source, paint, ...o }), fill = (id, source, paint, o) => ({ id, type: 'fill', source, paint, ...o });
    const label = (id, source, layout, paint, o) => ({ id, type: 'symbol', source, layout: { 'text-field': ['get', 'n'], 'text-font': bold, 'text-anchor': 'top', ...layout }, paint: { 'text-color': c('tx'), 'text-halo-color': c('halo'), 'text-halo-width': 1.3, ...paint }, ...o });
    const people = { 'icon-image': ['get', 'ic'], 'icon-optional': true, 'icon-padding': 1, 'text-optional': true, 'symbol-sort-key': ['get', 's'] }, road = (id, kinds, width, minzoom) => line(id, 'omt', { 'line-color': c('road'), 'line-width': width }, { 'source-layer': 'transportation', minzoom, filter: ['in', 'class', ...kinds] }), chosen = (id, source, w) => line(id, source, { 'line-color': c('tx'), 'line-width': state('sel', w, 0) }, { layout: { 'line-join': 'round' } });
    return {
      version: 8, glyphs: 'https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf',
      sources: { omt: { type: 'vector', url: 'https://tiles.openfreemap.org/planet' }, prov: geo(G.prov, { tolerance: .3 }), mun: geo(G.mun, { tolerance: .3, maxzoom: 13 }), pp: geo(G.pp), mp: geo(G.mp), bgy: geo(list([]), { maxzoom: 15 }), bp: geo(list([])), site: geo(list([])) },
      layers: [
        { id: 'sea', type: 'background', paint: { 'background-color': c('sea') } }, fill('land', 'prov', { 'fill-color': c('land'), 'fill-antialias': false }), fill('prov-f', 'prov', paint(), { maxzoom: 8.2 }), fill('mun-f', 'mun', paint(), { minzoom: 6.6 }),
        fill('water', 'omt', { 'fill-color': c('sea') }, { 'source-layer': 'water', minzoom: 7, filter: ['!=', 'class', 'swimming_pool'] }), road('road', ['motorway', 'trunk', 'primary', 'secondary'], z(8.5, .4, 12, ['match', ['get', 'class'], 'motorway', 2.4, 'trunk', 1.8, 1], 16, 5), 8.5), road('street', ['tertiary', 'minor'], z(12.5, .3, 17, 3), 12.5),
        line('mun-l', 'mun', { 'line-color': c('edge'), 'line-width': z(6.6, .25, 11, 1.1) }, { minzoom: 6.6 }), fill('bgy-f', 'bgy', { 'fill-color': c('tx'), 'fill-opacity': state('sel', .2, state('h', .1, .001)) }), line('bgy-l', 'bgy', { 'line-color': c('edge2'), 'line-width': state('sel', 2, .6) }),
        line('prov-l', 'prov', { 'line-color': c('edge2'), 'line-width': z(4, .35, 8, 1, 12, 1.8), 'line-opacity': .8 }), chosen('prov-s', 'prov', 2), chosen('mun-s', 'mun', 2.2),
        label('prov-n', 'pp', { ...people, 'icon-size': z(4.5, .56, 6, .78, 8, 1), 'text-field': ['step', ['zoom'], '', 5.9, ['get', 'n']], 'text-size': z(5.9, 10.5, 8, 13.5), 'text-offset': z(5.9, ['literal', [0, 1.8]], 8, ['literal', [0, 1.9]]), 'text-max-width': 8 }, { 'icon-opacity': dim ? 0 : 1 }, { maxzoom: 8 }),
        label('mun-n', 'mp', { ...people, 'icon-size': z(8, .6, 11, 1), 'text-field': ['step', ['zoom'], '', 8.5, ['get', 'n'], 10.2, ['format', ['get', 'n'], {}, '\n', {}, ['get', 'o'], { 'font-scale': .84, 'text-font': ['literal', font], 'text-color': c('tx2') }]], 'text-size': z(8.5, 10.5, 12, 13), 'text-offset': z(8.5, ['literal', [0, 1.35]], 11, ['literal', [0, 1.75]]), 'text-max-width': 12 }, { 'icon-opacity': dim ? 0 : 1 }, { minzoom: 8, maxzoom: 15, filter: others() }),
        label('bgy-n', 'bp', { 'text-font': font, 'text-anchor': 'center', 'text-size': z(11.2, 10, 15, 14), 'text-max-width': 8, 'text-padding': 6 }, {}, { minzoom: 11.2 }),
        { id: 'site-c', type: 'circle', source: 'site', paint: { 'circle-radius': 6, 'circle-color': c('tx'), 'circle-stroke-color': c('ring'), 'circle-stroke-width': 2.5 } }, label('site-n', 'site', { 'text-size': 12.5, 'text-offset': [0, .9], 'text-max-width': 11, 'text-optional': true }, { 'text-halo-width': 1.6 })
      ]
    };
  }

  /* ---- bring the map in line with the page */
  const SOURCE = { p: 'prov', l: 'mun', b: 'bgy' }, flag = (k, s) => map.setFeatureState({ source: SOURCE[k[0]], id: +k.slice(1) }, s), mark = (n, keys) => { on[n].forEach(k => flag(k, { [n]: false })); keys.forEach(k => flag(k, { [n]: true })); on[n] = keys };
  M.sync = () => {
    if (!ready) return; const s = P.see, v = d.bgy[s.bgy], want = v ? s.bgy : 0, set = (k, f) => map.getSource(k).setData(list(f)); mark('sel', s.sel ? [s.sel] : []); mark('lit', s.lit || []); dim = !!((s.lit || [])[0] || (s.sites || [])[0]);
    const p = paint(); for (const l of FILLS) for (const k in p) map.setPaintProperty(l, k, p[k]); for (const l of LABELS) map.setPaintProperty(l, 'icon-opacity', dim ? 0 : 1); map.setFilter('mun-n', others());
    if (want !== villages) { villages = want; const shape = want && shaper(v); set('bgy', want ? v.b.map(b => feature(b[0], shape(`b${want}/${b[0]}`, b[4]), { n: b[1] })) : []); set('bp', want ? v.b.map(b => feature(b[0], point(b[2], b[3], v.q), { n: b[1] })) : []) }
    if (s.sites !== sites) { sites = s.sites; set('site', (sites || []).map(([u, n]) => feature(0, point(...(d.geo.l[u] || d.geo.p[u]), 1), { n })).map(f => (f.geometry.coordinates = f.geometry.coordinates.map(x => x / d.geo.q), f))) }
    const b = s.box.map(k => box[k]).filter(Boolean), edge = (f, i) => f(...b.map(x => x[i])); if (s.move && (b[0] || !s.box[0])) { s.move = false; fly(b[0] ? [edge(Math.min, 0), edge(Math.min, 1), edge(Math.max, 2), edge(Math.max, 3)] : HOME, s) }
  };
  function camera(b, { max = 14, top = 0 }) {
    const sheet = document.body.classList.contains('sh'), p = phone() ? { left: 24, right: 24, top: 110, bottom: Math.round(innerHeight * .46) } : { left: innerWidth <= 1180 ? 400 : 428, right: sheet ? 476 : 56, top: 76 + top, bottom: top ? 90 : innerWidth <= 1180 ? 120 : innerWidth <= 1420 ? 78 : 50 };
    if (phone() && top) { p.top += top; p.bottom += 40 } if (p.left + p.right > innerWidth - 120) p.right = 30; return map.cameraForBounds([b.slice(0, 2), b.slice(2)], { padding: p, maxZoom: max });
  }
  function fly(b, o) { const to = camera(b, o); if (to) map.flyTo({ ...to, duration: matchMedia('(prefers-reduced-motion:reduce)').matches ? 0 : Math.min(1500, 650 + Math.abs(map.getZoom() - to.zoom) * 170), curve: 1.25, essential: true, easing: t => 1 - Math.pow(1 - t, 3.4) }) }

  /* ---- pointing and clicking */
  function pick(pt) {
    const hit = l => map.queryRenderedFeatures(pt, { layers: [l] })[0], zoom = map.getZoom(), s = P.see, b = s.bgy && hit('bgy-f'); if (b) return ['b', b.id, b.properties.n];
    const n = !dim && hit(LABELS[+(zoom >= 8)]); if (n) return [zoom < 8 ? 'p' : 'l', n.properties.id]; const m = zoom >= 7.1 && hit('mun-f'); if (m) return ['l', m.id];
    const p = hit(zoom < 8.2 ? 'prov-f' : 'land'), q = p && s.sel === 'p' + p.id && zoom >= 6.6 && hit('mun-f'); return q ? ['l', q.id] : p && ['p', p.id];
  }
  function about([k, id, n]) { const m = k !== 'b' && P.local(id, 'm'), cap = k === 'b' && ((d.cap[P.see.bgy] || {}).cap || {})[n], by = (role, who, pa) => `<span>${role}　${P.esc(who)}</span>${pa ? `<span>${P.party(pa)}</span>` : ''}`; return `<b>${P.esc(n || P.nm(P.L(id) || P.V(id)))}</b>${m ? by(P.role('m', id), m.n, m.p) : cap ? by(P.t('captain'), cap) : ''}` }
  const click = ([k, id]) => { const at = `/b/${P.see.bgy}`; P.nav(k === 'b' ? P.where()[0] === `${at}/${id}` ? '/l/' + P.see.bgy : `${at}/${id}` : k === 'p' && P.V(id).np ? '/r/' + P.V(id).r : `/${k}/${id}`) };
  function hover(pt) {
    const f = pt && pick(pt), key = f ? f[0] + f[1] : ''; if (key !== (on.h[0] || '')) { mark('h', f ? [key] : []); map.getCanvas().style.cursor = f ? 'pointer' : ''; if (f) tip.innerHTML = about(f) } tip.hidden = !f || phone();
    if (!tip.hidden) tip.style.transform = `translate(${Math.min(pt.x + 16, innerWidth - tip.offsetWidth - 12)}px,${Math.min(pt.y + 18, innerHeight - tip.offsetHeight - 12)}px)`;
  }

  /* ---- start once the library, the shapes and the names are all here */
  M.start = () => {
    if (map || !window.maplibregl || !d.geo || !d.dist) return; build();
    try { map = M.m = new maplibregl.Map({ container: 'map', style: style(), center: [121.9, 12.4], zoom: 5, minZoom: 3, maxZoom: 17, maxBounds: [[85, -30], [160, 45]], attributionControl: false, localIdeographFontFamily: '"PingFang SC","Microsoft YaHei",sans-serif', fadeDuration: 180, dragRotate: false, pitchWithRotate: false, renderWorldCopies: false, maxPitch: 0 }) } catch (e) { return P.rest() }      // no WebGL: the first picture stays
    map.touchZoomRotate.disableRotation(); map.keyboard.disableRotation(); map.scrollZoom.setWheelZoomRate(1 / 260); map.scrollZoom.setZoomRate(1 / 75); map.addControl(new maplibregl.AttributionControl({ compact: false, customAttribution: 'Boundaries: PSA/NAMRIA via faeldon · OpenFreeMap © OpenMapTiles © OpenStreetMap' }), 'bottom-right');
    map.jumpTo(camera(HOME, {})); map.on('styleimagemissing', e => icon(e.id)); map.on('error', () => { }); let first = true; const begin = () => { ready = true; on = { sel: [], lit: [], h: [] }; villages = 0; sites = undefined; M.sync() }; map.on('style.load', () => first || begin());
    const shown = () => { if (!map.isSourceLoaded('prov') || !map.isSourceLoaded('pp')) return; map.off('render', shown); first = false; $('#map').className = 'on'; setTimeout(() => $('#m0').remove(), 400); begin(); P.rest() }; map.on('render', shown);
    let at, raf = 0; map.on('mousemove', e => { at = e.point; raf = raf || requestAnimationFrame(() => { raf = 0; if (ready && (!map.isMoving() || map.isZooming())) hover(at) }) }); map.on('mouseout', () => hover()); map.on('movestart', () => { tip.hidden = true }); map.on('click', e => { const f = pick(e.point); tip.hidden = true; if (f) click(f) });
  };
  M.restyle = () => { if (!map) return; for (const f of G.pp.features) f.properties.n = P.nm(P.V(f.id)); for (const f of G.mp.features) f.properties.n = P.nm(P.L(f.id)); ready = false; map.setStyle(style(), { diff: false }) };
  M.start();
})();
