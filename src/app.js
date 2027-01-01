/* pages, people, search and addresses. An address is #/page~person */
(() => {
  const P = PHG, d = P.d, root = document.documentElement, $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
  const BEGIN = '2025-06-30', END = '2028-06-30', VOTE = '2028-05-08', VOTE_B = '2028-11-13', ALWAYS = 401028000;
  const store = (k, v) => { try { return v ? localStorage.setItem('phg-' + k, v) : localStorage.getItem('phg-' + k) } catch (e) { } };

  /* ---- files: loaded when a page asks for them, and the page is drawn again when they arrive */
  const files = P.files = {}, asked = new Set(), LOADING = 1, HERE = 2, FAILED = 3;
  const load = (k, path = `data/${k}.js`) => {
    if (files[k]) return; files[k] = LOADING; const s = document.createElement('script'); s.src = path; document.head.append(s);
    s.onload = () => { files[k] = HERE; if (P.map) P.map.start() }; s.onerror = () => { files[k] = FAILED; if (asked.has(k)) draw(true) };
  };
  const use = (k, path) => { asked.add(k); load(k, path); return files[k] === HERE }, waiting = k => !use(k) && files[k] === LOADING;
  const merge = (a, b) => { for (const k in b) a[k] && typeof a[k] === 'object' && !Array.isArray(b[k]) ? merge(a[k], b[k]) : a[k] = b[k] };
  const got = P.got = (k, v) => { files[k] = HERE; merge(d, v); index = 0; if (k === 'fam') load('graph', 'src/graph.js'); if (k === 'faces' && P.map) P.map.faces(); if (asked.has(k)) draw(true); if (k === 'core') engine() };

  /* ---- words */
  const zh = () => root.lang[0] === 'z', pick = (a, b) => zh() ? a : b, two = a => a ? zh() && a[1] || a[0] : '', nm = P.nm = x => zh() && x.z || x.n, second = x => zh() && x.z || '';
  const t = P.t = (k, ...a) => a.reduce((s, x, i) => s.replace(`{${i}}`, x), two(P.text[k] || [k])), join = (a, s = ' · ') => a.filter(Boolean).join(s);
  const esc = P.esc = s => String(s ?? '').replace(/[&<>"]/g, c => `&#${c.charCodeAt()};`), num = n => n.toLocaleString('en-US'), norm = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const date = P.date = s => {
    const [y, m, a] = String(s || '').split('-'), month = m > 0 && 'JanFebMarAprMayJunJulAugSepOctNovDec'.substr(m * 3 - 3, 3); if (!month) return y && y + pick(' 年', '');
    return pick(`${y} 年 ${+m} 月${a ? ` ${+a} 日` : ''}`, join([+a, month, y], ' '));
  };
  const link = s => s ? s[1] ? `<a href="${esc(s[1])}" target="_blank" rel="noopener">${esc(s[0])}</a>` : esc(s[0]) : '', wiki = (s, n = s) => link([n, 'https://en.wikipedia.org/wiki/' + encodeURIComponent(s.replace(/ /g, '_'))]);
  const COMELEC = link(['COMELEC 2025', 'https://2025electionresults.comelec.gov.ph/']), DILG = link(['DILG 2025–2028 (Open Halalan, ODbL)', 'https://github.com/RobertRLeung/OpenHalalan']), fine = s => `<p class="fine">${s}</p>`, note = (s, c = '') => `<p class="note ${c}">${s}</p>`, source = (...a) => `${t('src')}: ${join(a)}`;

  /* ---- places, people, parties */
  const L = P.L = id => d.lgu[id], V = P.V = id => d.prov[id], R = id => d.reg[id], place = P.place = id => L(id) || V(id) || R(id), path = id => (L(id) ? '/l/' : V(id) ? '/p/' : '/r/') + id, above = id => L(id) ? [...above(L(id).p), id] : V(id) ? [V(id).r, id] : [id];
  const who = P.who = id => d.people[id], role = P.role = (k, u) => t(k + (V(u) ? 'P' : L(u).ct ? 'C' : 'T')), byName = (a, b) => nm(place(a)).localeCompare(nm(place(b)));
  const local = P.local = (u, k) => { const x = (place(u) || {})[k]; return x && Object.assign(x, { k, u, n: x.n || who(x.id).n, ref: x.id || k + u }) }, pair = u => ['m', 'v'].map(k => local(u, k)).filter(Boolean);
  const LOCAL = { MAY: ['m', 'Mayor'], VM: ['v', 'Vice Mayor'], GOV: ['m', 'Governor'], VG: ['v', 'Vice Governor'] }, holder = ([k, u]) => LOCAL[k] && local(u, LOCAL[k][0]);
  const title = ([k, u, , , en, z]) => en ? two([en, z]) : pick(nm(place(u)) + role(LOCAL[k][0], u), `${LOCAL[k][1]} of ${place(u).n}`), goTo = ([k, u]) => u == null ? '' : path(k === 'REP' ? L(d.dist[u].lg[0]).p : u), post = (id, k) => esc(title(who(id).c.find(c => c[0] === k) || who(id).c[0]));
  const party = c => two(d.party[c]) || c || '', short = c => two((d.party[c] || []).slice(3)) || c || '', color = P.color = c => (d.party[c] || [])[2] || '#a3aab5';
  const dot = (s, c) => `<span class="party" style="--c:${c}">${esc(s)}</span>`, tagP = P.party = (c, f = party) => c ? dot(f(c), color(c)) : '', tag = (s, c = '') => `<span class="tag ${c}">${t(s)}</span>`;
  const inits = P.inits = n => { const w = n.replace(/["“”].*?["“”]/g, '').replace(/\b(Jr|Sr|II|III|IV|Ma|Atty|Dr)\b\.?/g, '').split(/[\s-]+/).filter(x => /^[A-Za-zÀ-ÿ]/.test(x) && !/^[A-Z]\.$/.test(x)); return ((w[0] || '?')[0] + (w[1] ? w[w.length - 1][0] : '')).toUpperCase() };
  const av = (id, n, im, big) => { const p = who(id) || {}, i = im || p.i, s = esc(inits(n || p.n || '?')); return `<span class="av">${i ? `<img src="img/${big ? '' : 's/'}${i}.webp" alt="" data-n="${s}"${big ? '' : ' loading="lazy"'}>` : s}</span>` };

  /* ---- pieces of a page */
  const row = (a, b, o = {}) => { const tg = o.go || o.p ? 'button' : 'div'; return `<${tg} class="row ${o.cls || ''}"${o.go ? ` data-go="${o.go}"` : o.p ? ` data-p="${esc(o.p)}"` : ''}>${o.av || ''}<div class="m"><b>${esc(a)}${o.z ? `<i class="zn">${esc(o.z)}</i>` : ''}</b>${[b].flat().map(x => x ? `<span>${x}</span>` : '').join('')}</div>${o.e || ''}</${tg}>` };
  const slim = (a, b, o) => row(a, b, { ...o, cls: 'slim' }), man = (id, b, o) => row(who(id).n, b, { p: id, av: av(id), z: second(who(id)), ...o }), end = s => `<div class="e">${s}</div>`, find = (s = '') => `<input class="find" placeholder="${t('find')}" ${s}>`;
  const sect = (k, s, n) => s ? `<h2>${t(k)}${n != null ? `<span>${n}</span>` : ''}</h2>${s}` : '', card = (...a) => (a = join(a.flat(), '')) && `<div class="card">${a}</div>`, GAP = '<div class="gap"></div>', bar = (n, c) => `<i style="--w:${n}%${c ? ';--c:' + c : ''}"></i>`;
  const head = (a, ...b) => `<h1>${esc(a)}<small>${esc(join(b))}</small></h1>`, meta = (...a) => `<div class="meta">${a.map(s => `<span>${s}</span>`).join('')}</div>`, size = x => meta(`${t('pop')} <b>${num(x.pop)}</b>`, `${t('area')} <b>${num(x.km)}</b> ${t('km')}`);
  const btn = (go, k, c = '', keep = '') => `<button class="btn ${c}" data-go="${go}" ${keep}>${t(k)}</button>`, acts = (...a) => (a = join(a, '')) && `<div class="act">${a}</div>`, seg = (c, a, on, key) => `<div class="seg ${c}"><i class="thumb"></i>${a.map(k => `<button data-${key(k)}" class="${k === on ? 'on' : ''}">${t(k)}</button>`).join('')}</div>`;
  const elect = b => note(`<b>${t('nextNat')}</b> ${date(VOTE)}${b ? `<br><b>${t('nextBgy')}</b> ${date(VOTE_B)}` : ''}`), origins = () => fine(source(COMELEC, DILG, 'Wikipedia (CC BY-SA)', 'PSA PSGC. ' + t('pgNote')));
  const PROOF = { gov: 'vGov', x2: 'vOk', com: 'vOff', dilg: 'vDilg', ok: 'vChg', act: 'vAct', chk: 'vChk', law: 'vLaw', dif: 'vDif' }, proof = x => { const k = PROOF[x.st === 'chg' ? x.cs : x.st]; return k ? tag(k, { vGov: 'ok', vOk: 'ok', vChg: 'ok', vOff: '', vDilg: '', vDif: '' }[k] ?? 'warn') : '' };
  function term(from, to, x = {}) {
    const a = +new Date(from.length > 7 ? from : from + (from.length > 4 ? '-15' : '-07-01')), b = +new Date(to), now = Date.now(), open = x.tq || x.ts;
    return `<div class="term"><div><span>${date(from)}</span><span>${date(to)} ${t('ends')}</span></div><div class="bar">${bar(Math.max(2, Math.min(100, (now - a) / (b - a) * 100)).toFixed(1))}</div><div><span>${x.tq ? t('termTq') : x.ts ? t('termTs') : x.t ? t(x.t === 1 ? 'first' : 'termN', x.t) : ''}</span><span>${t('left')} ${Math.max(0, Math.round((b - now) / 2629800000))} ${pick('个月', 'mo')}</span></div>${x.t >= 3 && !open ? `<div>${tag('lim', 'warn')}</div>` : ''}</div>`;
  }
  const count = (n, v, c, col) => `<div><span>${esc(n)}</span><span>${num(v)} · ${c}%</span></div>${bar(c, col)}`;
  function lead(x) {                               // card of a mayor, governor or deputy
    const el = x.el, ru = x.ru;
    return `<button class="lead" data-p="${esc(x.ref)}"><div class="h">${av(x.id, x.n)}<div><em>${join([role(x.k, x.u), x.cs === 'act' && t('vAct')])}</em><b>${esc(x.n)}</b><span>${tagP(x.p) || (el ? `${t('changed')} · ${date(x.s)}` : '')}</span></div></div>${x.v && !el ? `<div class="vote">${count(x.b || x.n, x.v, x.c, color(x.p))}${ru ? count(join([`${t('runner')} ${ru[0]}`, short(ru[1])]), ru[2], ru[3], 'var(--tx3)') : ''}</div>` : ''}${term(x.s || BEGIN, END, x)}</button>`
      + (x.y ? note(join([esc(two(x.y)), link(x.sr)]), 'warn in') : el && V(x.u) ? note(`${t('elected')}: ${esc(el.n)} (${num(el.v)} ${t('votes')}) · ${t('changed')} ${date(x.s)}`, 'warn in') : '');
  }
  const hist = x => x.h && x.h[0] ? `<div class="tl"><div><time>${role(x.k, x.u)}</time></div><div class="on"><time>${x.from || (x.el ? x.s.slice(0, 7) : '2025')}–</time>${esc(x.n)}</div>${x.h.map(([y, n, id]) => `<div><time>${y || t('before')}</time>${id ? `<button data-p="${id}">${esc(n)}</button>` : `<span>${esc(n)}</span>`}</div>`).join('')}</div>` : '';
  const past = u => { const a = pair(u).map(hist).filter(Boolean); return sect('hist', V(u) ? card(a) : a.map(x => card(x)).join(GAP)) }, rep = k => { const r = d.dist[k]; return r.p ? man(r.p, `${esc(nm(r))} · ${esc(party(r.pa))}`) : row(t('vacant'), esc(nm(r)), { av: av(0, '?') }) };
  const member = ([n, p, o = {}]) => slim(n, [join([tagP(p), o.b && `“${esc(o.b)}”`], ' '), (o.d || o.q) && `<span class="wrap">${join([esc(o.q ? t('notListed') : two(o.d)), link(o.s)])}</span>`], { av: av(0, n, o.i) });
  const council = l => sect(l.ct ? 'council' : 'councilT', l.co ? [...l.co.map(c => card(c[0] && slim('', esc(two(c[0]))), c[1].map(member))), card((l.cx || []).map(n => member([n, '', { d: P.text.byRight }])))].filter(Boolean).join(GAP)
    + (l.cn ? note(l.cn.map(c => join([esc(two(c)), link(c.slice(2))])).join('<br>')) : '') + fine(proof({ st: l.cs || 'gov' })) : note(t('noCo')));
  function office(o) {
    const b = `<b>${o.n ? esc(join([o.r, o.n], ' ')) : `<i>${t('noname')}</i>`}</b>`;
    return `<div class="ofc">${o.im ? av(0, o.n, o.im) : `<div class="ic"><svg viewBox="0 0 24 24">${(P.text['i_' + o.k] || P.text.i_interior)[0]}</svg></div>`}<div class="m">${o.pid ? `<button data-p="${o.pid}">${b}</button>` : b}${[esc(two(o.o)), esc(two(o.d)), esc(o.tel), o.mail && link([o.mail, 'mailto:' + o.mail])].map(x => x && `<p>${x}</p>`).join('')}<p class="s">${join([t('asof', date(o.as)), (o.st === 'old' || o.as < '2026') && tag('older', 'warn'), o.st === 'unk' && tag('conflict', 'warn'), link(o.src)])}</p></div></div>`;
  }
  const offices = (u, k) => { const o = (d.off[u] || {}).items || []; return sect(k, card(o.map(office)), o.length) };
  const villages = (id, v, n) => { const { cap = {}, at = {} } = d.cap[id] || {}, a = v.b.map(b => slim(b[1], join([esc(cap[b[1]]), at[b[1]] && t('asof', date(at[b[1]].as))]), { go: `/b/${id}/${b[0]}` })), rest = a.splice(40); return sect('bgys', (v.b.length > 12 ? find() : '') + card(a, rest[0] && `<button class="more" data-more>${t('more', v.b.length)}</button>`) + (rest[0] ? `<template>${rest.join('')}</template>` : ''), n) };

  /* ---- the map side: every page also says what the map should show (sel, lit, sites, bgy, box) */
  const recent = () => { let r; try { r = JSON.parse(store('recent')) } catch (e) { } return (Array.isArray(r) ? r.map(Number) : []).filter(x => x !== ALWAYS && (L(x) || files.core !== HERE)).concat(ALWAYS) }, remember = id => store('recent', JSON.stringify([...new Set([id, ...recent()])].filter(x => x !== ALWAYS).slice(0, 3)));
  const town = id => { const m = local(id, 'm'); return L(id) ? slim(nm(L(id)), m && join([esc(m.n), esc(short(m.p))]), { go: '/l/' + id, av: m && av(m.id, m.n) }) : '<div class="row slim"></div>' }, towns = ps => Object.keys(d.lgu).map(Number).filter(k => ps.includes(L(k).p)).sort(byName);
  const pages = {
    n: () => ({
      html: head(t('ph'), t('phs')) + sect('recent', card(recent().map(town))) + sect('top', card(d.nat.home.map(([i, k]) => man(i, post(i, k))))) + elect(1) + sect('regions', card(d.nat.regions.map(r => slim(nm(R(r)), esc(join([R(r).c, second(R(r)) && R(r).n])), { go: '/r/' + r, e: end(R(r).p.length) }))), 18)
        + fine(`${t('pgNote')} ${source(COMELEC, link(['PNA', 'https://pna.gov.ph/']), link(['BIR', 'https://www.bir.gov.ph/']), 'Wikipedia', 'PSA PSGC')}`)
    }),
    r(id) {
      const r = R(id), city = r.p[1] && r.p.every(p => V(p).np), list = city ? towns(r.p).map(town) : r.p.slice().sort(byName).map(p => { const g = local(p, 'm'); return (g ? row : slim)(nm(V(p)), g && `${t('mP')} ${esc(g.n)}`, { go: '/p/' + p, av: g && av(g.id) }) });
      return { html: head(nm(r), r.c, second(r) && r.n) + sect(city ? 'lgus' : 'provs', card(list), list.length) + offices(id, 'officesR'), box: r.p.map(p => 'p' + p) };
    },
    p(id) {
      if (waiting('d/' + id)) return; const v = V(id), all = towns([id]).sort((a, b) => (L(b).ct || 0) - (L(a).ct || 0)), heads = card(pair(id).map(lead));
      const board = (v.bd || []).filter(b => b[2][0]).map(([n, , a]) => card(n && slim('', `${esc(n)} ${pick('选区', 'District')}`), a.map(x => slim(x[0], esc(party(x[1])), { e: end(num(x[2])) }))));
      return { html: head(nm(v), zh() && v.n !== v.z ? v.n : R(v.r).c) + size(v) + (heads && GAP + heads) + offices(id, 'officesP') + sect('rep', card(v.ds.map(rep)), v.ds.length) + sect('lgus', (all[12] ? find() : '') + card(all.map(town)), all.length) + sect('board', board.join(GAP)) + past(id) + elect() + origins(), sel: 'p' + id };
    },
    l(id) {
      const l = L(id), p = l.p; if (waiting('d/' + p)) return; const X = d.off[id] || {}, v = use('bgy/' + id) && d.bgy[id], cap = d.cap[id]; remember(id);
      return {
        html: head(nm(l), second(l) && l.n, nm(V(p))) + size(l) + GAP + card(pair(id).map(lead)) + fine(pair(id).map(x => `${role(x.k, id)} ${proof(x)}`).join('　')) + offices(id, 'offices') + (X.note ? note(esc(pick(X.note.zh, X.note.en))) : '')
          + sect('chain', card(man(d.nat.top[0], t('president')), local(p, 'm') && man(V(p).m.id, `${esc(nm(V(p)))} · ${t('mP')}`), (l.ds || []).map(rep)))
          + council(l) + sect('exoff', card((X.ex || []).map(x => row(x.n, [esc(two(x.o)), x.d && `<span class="wrap">${esc(two(x.d))}</span>`], { av: av(0, x.n, x.im) })))) + (X.src ? fine(source(link(X.src))) : '')
          + past(id) + (v ? villages(id, v, v.b.length) + (cap ? fine(`${t('capAs', date(cap.as))} · ${link(cap.src)}`) : '') : '') + elect(1) + origins(), sel: 'l' + id, bgy: id
      };
    },
    b(id, b) {
      const v = use('bgy/' + id) && d.bgy[id], x = v && v.b.find(y => y[0] === b); if (!x) return files['bgy/' + id] === LOADING ? 0 : pages.l(id);
      const S = d.cap[id] || {}, [cap, n, at] = ['cap', 'note', 'at'].map(k => (S[k] || {})[x[1]]), seat = { ...((d.off[id] || {}).ex || []).find(e => e.n === cap), ...at }, m = local(id, 'm'); use('d/' + L(id).p); remember(id);
      return {
        up: above(id), name: x[1], html: head(x[1], pick('村（Barangay）', 'Barangay'), nm(L(id))) + sect('captain', cap ? card(row(cap, t('capAs', date(seat.as || S.as)), { av: av(0, cap, seat.im) })) + (n ? note(`${esc(pick(n.zh, n.en))} ${link(n.src)}`, 'warn') : '') + fine(source(link(at ? [S.src[0], at.url] : S.src))) : note(t('noCap')))
          + (m ? sect(role('m', id), card(row(m.n, tagP(m.p), { p: m.ref, av: av(m.id, m.n) }))) : '') + note(`<b>${t('nextBgy')}</b> ${date(VOTE_B)}`) + villages(id, v), sel: 'b' + b, box: [`b${id}/${b}`], max: 15, bgy: id
      };
    },
    f(id) {                                        // posts of a family or sites of a business group, lit up on the map
      if (!use('fam')) return; const x = clanOf(id); if (!x) return pages.n(); const k = x.co ? 'sites' : 'posts', rows = x.co ? x.at.map(site) : x.cur.map(held);
      const keys = x.co ? x.at.map(a => 'l' + a[0]) : x.cur.flatMap(([, k, u]) => u == null ? [] : k === 'REP' ? d.dist[u].lg.map(l => 'l' + l) : [(V(u) ? 'p' : 'l') + u]);
      return {
        up: [], name: x.n, html: head(x.n, second(x) || !zh() && x.pl) + sect(k, card(rows) || note(t('noPosts'))) + acts(btn(clanUrl(x), 'openFam', 'pri')), lit: keys, box: keys, max: 10, top: 76, sites: (x.at || []).map(([u, en, z]) => [u, pick(z, en)]),
        pill: `<b>${esc(x.n)}</b><span>${t(k)} ${rows.length}</span><button data-go="/" aria-label="${t('close')}"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></svg></button>`
      };
    }
  };

  /* ---- one person */
  const kin = (r, k) => (r[k] || []).map(([n, id]) => { const p = who(id); return p ? slim(n.length > 40 ? p.n : n, join([t(k), p.c && post(id)]), { p: id, av: av(id) }) : slim(n, t(k), { av: av(0, /^\d/.test(n) ? '#' : n) }) });
  function person(id) {
    const at = /^([mv])(\d+)$/.exec(id), r = at ? {} : who(id); if (!r) return; ['bio', 'cred', 'fam'].forEach(k => use(k));
    const o = at ? local(+at[2], at[1]) : (r.c || []).filter(c => L(c[1])).map(holder).pop(); if (at && !o) return; if (o && waiting('d/' + L(o.u).p)) return 0;
    const n = r.n || o.n, jobs = at ? [[at[1] === 'm' ? 'MAY' : 'VM', o.u, o.s || BEGIN, END]] : r.c || [], pa = r.pa || o && o.p, [y, ...md] = (r.b || '').split('-'), today = new Date(Date.now() + 288e5).toISOString(), age = md[1] && !r.d && today.slice(0, 4) - y - (today.slice(5, 10) < md.join('-'));
    const main = jobs.find(c => c[3] && c[2]), go = jobs.map(goTo).find(Boolean), many = (k, s = '<br>') => (r[k] || []).map(esc).join(s), cr = r.i && d.cred && d.cred[r.i], past = (r.o || []).slice().sort((a, b) => !!a[2] - !!b[2] || String(b[1] || '').localeCompare(a[1] || ''));
    const facts = [['full', esc(r.f)], ['ballot', o && o.b !== n && esc(o.b)], ['listed', o && esc(o.f)], ['elected', o && o.v && `${num(o.v)} ${t('votes')} · ${o.c}%`], ['elected', o && o.el && `${esc(o.el.n)} · ${num(o.el.v)} ${t('votes')}`], ['born', join([date(r.b), age && t('age', age)])], ['sex', r.s && t(r.s)], ['bp', esc(r.bp)], ['party', pa && esc(party(pa)) + (r.ps ? ` <i>${esc(r.ps)}</i>` : '')],
      ['oparty', many('op')], ['edu', many('ed')], ['prof', many('pr', ', ')], ['clan', d.fam && (r.fm || []).map(clanOf).map(f => `<button data-go="/fam/${f.id}">${esc(join([f.n, second(f)], ' '))}</button>`).join('<br>')]].filter(x => x[1]).map(x => `<dt>${t(x[0])}</dt><dd>${x[1]}</dd>`).join('');
    return `<div class="hero">${av(r.n && id, n, 0, 1)}<h1>${esc(n)}</h1>${second(r) && `<div class="z">${esc(r.z)}</div>`}${jobs.map(c => `<div class="p"><b>${esc(title(c))}</b></div>`).join('')}<div class="tags">${pa ? tag(tagP(pa)) : ''}${o ? proof(o) : ''}${jobs.map(c => c[6] ? tag(esc(two(c[6])), 'warn') : '').join('')}${r.d ? tag(`${t('died')} ${date(r.d)}`) : ''}</div></div>`
      + acts(go && btn(go, 'showMap', 'pri', 'data-keep'), r.fm && btn('/fam/' + r.fm[0], 'openFam'), r.gp && btn('/fam/g/' + r.gp, 'group')) + (main ? sect('term', card(term(main[2], main[3], o || holder(main) || d.dist[main[1]]))) + (main[0] === 'SC' ? '' : fine(`${t('nextNat')}: ${date(main[3] > '2029' ? '2031-05-12' : VOTE)}`)) : '') + (o && o.y ? note(`${esc(two(o.y))} ${link(o.sr)}`, 'warn') : '')
      + GAP + card(facts && `<dl class="kv">${facts}</dl>`) + (r.x || []).map(x => fine(esc(two(x)))).join('')
      + sect('career', past[0] ? `<div class="card car">${past.map(([en, a, b, z]) => `<div class="${!b && !r.d && a ? 'on' : ''}"><b>${esc(pick(z, '') || en)}</b>${pick(z, '') ? `<time class="en">${esc(en)}</time>` : ''}<time>${a || b ? `${date(a) || '…'} – ${b && b !== 'now' ? date(b) : r.d ? '…' : t('present')}` : ''}</time></div>`).join('')}</div>` : card((r.pj || []).map(x => slim(x))))
      + (o && hist(o) ? sect('hist', card(hist(o))) + (o.ts ? fine(t('termTs')) : '') : '') + sect('family', card(['sp', 'pt', 'ch', 'sb', 'rl'].map(k => kin(r, k)).flat())) + (at ? note(t('noBio')) : '')
      + fine(`${source(o && COMELEC, o && o.st && DILG, ...(r.src || []).map(link), r.w && `${wiki(r.w === 1 ? r.n : r.w, 'Wikipedia')} ${r.ts || ''}`)}${cr ? `<br>${t('photo')}: ${esc(cr[0])} · ${link([cr[1], cr[2]])}` : ''}${r.w ? `<br>${t('wikiBio')}` : ''}`);
  }

  /* ---- national government */
  const tile = (id, ...lines) => `<button class="pc" data-p="${id}">${av(id)}<div><b>${esc(who(id).n)}</b>${[esc(second(who(id))), ...lines].map(x => x && `<span>${x}</span>`).join('')}</div></button>`, lit = s => `<b class="hi">${esc(s)}</b>`, chief = ([i, en, z, s]) => tile(i, esc(pick(z || en, en)), s ? t('since', date(s)) : '');
  const grid = (k, a) => a[0] ? `${k ? `<b class="sec">${t(k)}<small>${a.length}</small></b>` : ''}<div class="grid">${a.join('')}</div>` : '', NONE = w => ({ c: 'var(--fill2)', g: t('vacant'), t: w || t('vacant') });
  function chamber(seats, rows, R0, gap, r, sub) {  // half circle of seats with its colour key
    const top = R0 + gap * (rows - 1), W = 2 * top + r * 4, H = top + r * 3, rad = Array.from({ length: rows }, (_, i) => R0 + i * gap), sum = a => a.reduce((x, y) => x + y), n = rad.map(x => Math.round(x / sum(rad) * seats.length)), key = {}; n[rows - 1] += seats.length - sum(n);
    const at = n.flatMap((k, i) => Array.from({ length: k }, (_, j) => { const a = Math.PI * (1 - j / (k - 1)); return [a, W / 2 + rad[i] * Math.cos(a), H - r * 1.5 - rad[i] * Math.sin(a)] })).sort((a, b) => b[0] - a[0]); for (const s of seats) (key[s.g] = key[s.g] || { c: s.c, n: 0 }).n++;
    return `<div class="hemi"><svg viewBox="0 0 ${W} ${H}">${seats.map((s, i) => `<circle cx="${at[i][1].toFixed(1)}" cy="${at[i][2].toFixed(1)}" r="${r}" fill="${s.c}"${s.p ? ` data-p="${s.p}"` : ''}><title>${esc(s.t)}</title></circle>`).join('')}<text x="${W / 2}" y="${H - R0 * .22}" font-size="${R0 * .36}">${seats.filter(s => s.p).length}</text><text class="s" x="${W / 2}" y="${H - R0 * .02}" font-size="${R0 * .13}">${sub}</text></svg><div class="lg">${Object.entries(key).sort((a, b) => b[1].n - a[1].n).slice(0, 12).map(([k, v]) => dot(`${k} ${v.n}`, v.c)).join('')}</div></div>`;
  }
  const members = () => Object.values(d.dist).map(x => ({ p: x.p, pa: x.pa, w: nm(x), s: x.n + ' ' + x.z })).concat(d.nat.partylist.map(x => ({ p: x[0], list: 1, w: x[1], s: x[1] })));
  const houseList = (q, all) => { const a = members().filter(x => x.p && norm(`${who(x.p).n} ${who(x.p).z || ''} ${x.s}`).includes(norm(q))); return a.slice(0, q || all ? 400 : 60).map(x => tile(x.p, esc(x.w), x.list ? t('pl') : tagP(x.pa, short))).join('') + (q || all ? '' : `<button class="more" data-all>${t('more', a.length)}</button>`) };
  const halls = {
    exec: () => `<div class="grid top">${d.nat.top.map(i => tile(i, post(i), t('until', date(END)))).join('')}</div>` + grid('cabinet', d.nat.cabinet.map(chief)),
    senate() {
      const SIDE = ['Majority', 'Minority', ''], a = SIDE.flatMap(k => d.nat.senate.filter(s => s[4] === k).sort((a, b) => a[1].localeCompare(b[1])));
      const part = (k, i) => grid(k, a.filter(s => s[0] && s[4] === SIDE[i]).sort((a, b) => !!b[5] - !!a[5] || who(a[0]).n.localeCompare(who(b[0]).n)).map(s => tile(s[0], (s[5] ? lit(two(s[5])) : '') + tagP(s[1], short), join([t('until', s[3] + pick(' 年', '')), s[2] === 2 && t('termN', 2), s[7] && tag('suspended', 'warn')]))));
      return chamber(a.map(s => s[0] ? { p: s[0], c: color(s[1]), g: party(s[1]), t: who(s[0]).n } : NONE()), 2, 120, 34, 12, `${t('seats')} / 24`) + ['maj', 'min', 'all'].map(part).join('') + note(t('seatNote'));
    },
    house() {
      const a = members(), n = x => a.filter(y => y.pa === x.pa).length; a.sort((a, b) => !!a.list - !!b.list || n(b) - n(a) || String(a.pa).localeCompare(b.pa));
      return chamber(a.map(x => x.p ? { p: x.p, c: x.list ? '#c3a6e0' : color(x.pa), g: x.list ? t('pl') : (d.party[x.pa] || [])[2] ? party(x.pa) : t('l_oth'), t: who(x.p).n + ' · ' + x.w } : NONE(x.w)), 8, 130, 21, 7.4, t('seats')) + fine(t('houseNote'))
        + grid('', d.nat.house.map(([i, en, z]) => tile(i, lit(pick(z, en)), post(i, 'REP')))) + `<b class="sec">${t('all')}</b>${find('id="hq"')}<div class="grid" id="hl">${houseList('')}</div>`;
    },
    court: () => grid('', d.nat.court.map(s => s[0] ? tile(s[0], esc(pick({ C: '首席大法官', S: '资深大法官' }[s[1][0]] || '大法官', s[1])), `${t('appBy', esc(s[4]))} · ${t('retire', date(s[3]))}`) : `<div class="pc"><span class="av">–</span><div><b>${t('vacant')}</b></div></div>`)),
    bodies: () => ['econ', 'law', 'con', 'soc', 'env', 0].map(g => grid('g_' + g, d.nat.agencies.filter(a => a[4] === g).map(chief))).join('')
  };
  const gov = k => `<div class="ph"><h1>${t('tabGov')}</h1>${seg('', Object.keys(halls), k, k => `go="/gov/${k}`)}</div>${halls[k]()}` + fine(`${t('pgNote')} ${source(link(['PNA, Dec 2026', 'https://pna.gov.ph/article/yearender-leadership-shake-up-continues-as-pbbm-addresses-operational-bottlenecks']), COMELEC, 'Wikipedia')}`);

  /* ---- families and business groups (a group has companies: co) */
  const clanOf = id => d.fam && d.fam.f.concat(d.fam.g).find(x => x.id === id), clanUrl = x => (x.co ? '/fam/g/' : '/fam/') + x.id, billions = n => pick((n * 10).toFixed(0), n), site = ([u, en, z]) => slim(nm(L(u)), esc(pick(z, en)), { go: '/l/' + u }), firms = x => x.co.slice(0, 3).map(c => c[0]).join(' · ');
  const LEVEL = { red: 'PRES VP', gold: 'SEN CAB SC', blue: 'REP AGY', green: 'GOV VG', grey: 'MAY VM' }, level = k => `var(--${Object.keys(LEVEL).find(c => LEVEL[c].includes(k))})`;
  const held = ([id, k, u]) => { const p = who(id), x = p || { n: id, ref: holder([k, u]).ref }; return row(x.n, esc(title(p ? p.c.find(c => c[0] === k && c[1] == u) : [k, u])), { p: p ? id : x.ref, av: av(id, x.n), z: second(x) }) };
  const tie = (x, lines) => slim(join([x.co ? nm(x) : x.n, !x.co && second(x)], ' '), lines.map(s => `<span class="wrap">${esc(s)}</span>`), { go: clanUrl(x) });
  let listed = 'fams';
  function clans() {
    const top = seg('wide', ['fams', 'tyc'], listed, k => `list="${k}`) + find(), rest = d.fam.f.filter(f => !f.cur[0]).sort((a, b) => a.n.localeCompare(b.n));
    if (listed === 'tyc') return top + fine(t('tycNote')) + card(d.fam.g.map(x => row(nm(x), esc(firms(x)), { go: clanUrl(x), av: av(x.lead[0], x.who || x.n), e: x.fb && end(pick(billions(x.fb[1]) + ' 亿$', `$${x.fb[1]}B`)) }))) + fine(source(link(['GMA News / Forbes 2026', 'https://www.gmanetwork.com/news/money/economy/997593/forbes-2026-richest-filipinos-enrique-razon-jr-tops-list-dethrones-sy-siblings/story/'])));
    const line = (f, i) => slim(f.n, esc(f.pl), { go: '/fam/' + f.id, z: second(f), av: `<span class="rank">${i + 1 || ''}</span>`, e: `<div class="bars">${f.cur.slice(0, 8).map(c => `<i style="--c:${level(c[1])}"></i>`).join('')}</div>` });
    return top + fine(t('famNote')) + `<div class="chips">${Object.keys(LEVEL).map(k => dot(t('k_' + k), `var(--${k})`)).join('')}</div>` + card(d.fam.f.filter(f => f.cur[0]).sort((a, b) => b.s - a.s).map(line)) + sect('noPosts', card(rest.map(f => line(f))), rest.length);
  }
  function clan(id) {
    const x = clanOf(id); if (!x) return; const ties = (a, f) => a.filter(e => e[0] === id || e[1] === id).map(e => tie(clanOf(e[0] === id ? e[1] : e[0]), f(e))), deals = ties(d.fam.ge, e => [pick(e[4], e[3])]), back = `<button class="back" data-go="/fam">‹ ${t('tabFam')}</button>`, show = btn('/f/' + id, 'showMap', 'pri');
    if (!x.co) {
      const all = ties(d.fam.e, e => e[2].slice(0, 4).map(r => pick(r[2], r[1]))).concat(deals);
      return back + head(x.n, second(x), x.pl) + acts(x.cur[0] && show) + sect('posts', card(x.cur.map(held)) || note(t('noPosts')), x.cur.length) + sect('rels', card(all), all.length)
        + sect('members', card(x.m.map(([dep, n, p, rel, job]) => `<${p ? `button data-p="${p}"` : 'div'} class="t" style="--d:${Math.min(5, dep - 1)}">${av(p, n)}<div><b>${esc(n)}</b>${[rel, job].map(s => s && `<span>${esc(s)}</span>`).join('')}</div></${p ? 'button' : 'div'}>`)) + fine(source(wiki('List of political families in the Philippines') + ', Wikipedia (CC BY-SA 4.0)')), x.m.length);
    }
    return back + head(nm(x), second(x) && x.n, x.who) + (x.fb ? meta(t('bn', billions(x.fb[1]), x.fb[0])) : '') + acts(show, x.fam && btn('/fam/' + x.fam, 'clan')) + sect('leads', card(x.lead.map(i => man(i, who(i).c && post(i))), !x.lead[0] && row(x.who, '', { av: av(0, x.who) }), x.fo && man(x.fo, t('founder'))))
      + sect('comps', card(x.co.map(c => slim(c[0], esc(pick(c[2] + ' · ' + c[4], c[1] + ' · ' + c[3]))))), x.co.length) + sect('ties', card(x.tie.map(a => slim('', `<span class="wrap">${esc(two(a))}</span>`)), deals)) + sect('sites', card(x.at.map(([u, en, z]) => slim(pick(z, en), esc(nm(L(u))), { go: '/l/' + u })))) + fine(source(...x.src.map(s => wiki(s)), ...(x.url || []).map(link)));
  }

  /* ---- search */
  let index, hits = 0; const CM = $('#cmd'), QI = $('#qi'), QR = $('#qr');
  function build() {
    index = []; const add = (k, w, a, sub, o, ...more) => index.push({ k, w, a, sub, o, s: norm([a, ...more].join(' ')), h: norm(a) });
    for (const i in d.people) { const p = who(i), c = p.c || [], [o] = p.o || []; add('ppl', c[0] ? 3 : 1, p.n, () => c[0] ? title(c[0]) : o ? pick(o[3], '') || o[0] : '', { p: i, av: av(i) }, p.z, p.f, ...c.flatMap(c => c[4] ? [c[4], c[5]] : [LOCAL[c[0]][1], title(c), (h => h && (h.a || h.b))(holder(c))])) }
    for (const g of [d.reg, d.prov, d.lgu]) for (const u in g) { const x = g[u], up = above(u).slice(-2, -1).map(place), m = local(u, 'm'); add('places', L(u) ? 3.5 + Math.min(.4, x.pop / 3e6) : 4, x.n, () => join([L(u) ? second(x) : nm(x), ...up.map(nm), L(u) && m && m.n]), { go: path(u) }, x.z, x.c, L(u) && up[0].n); for (const m of pair(u)) if (!m.id) add('ppl', 2, m.n, () => nm(x) + role(m.k, u), { p: m.ref, av: av(0, m.n) }, m.a) }
    for (const u in d.off) for (const o of d.off[u].items || []) if (o.n) add('offs', 2.5, o.n, () => two(o.o), { go: path(u) }, ...o.o);
    if (d.fam) { for (const f of d.fam.f) add('fams', 2.8 + Math.min(1, f.s / 20), f.n, () => join([second(f), f.pl]), { go: clanUrl(f) }, f.z); for (const g of d.fam.g) add('tyc', 3.2, g.n, () => firms(g), { go: clanUrl(g) }, g.z, g.who, ...g.co.flatMap(c => [c[0], c[2]])) }
  }
  function search(q) {
    const w = norm(q).split(/\s+/).filter(k => k && !/^.\.$/.test(k)), by = {}; if (!index) build();
    for (const x of index) { let s = x.w; for (const k of w) { const i = x.s.indexOf(k); if (i < 0) { s = 0; break } s += (i ? /[\s\-."“(]/.test(x.s[i - 1]) ? 2 : 0 : 4) + (x.h === k ? 4 : 0) } if (s) (by[x.k] = by[x.k] || []).push([s, x]) }
    return Object.values(by).map(a => a.sort((a, b) => b[0] - a[0] || a[1].a.length - b[1].a.length).slice(0, 7)).sort((a, b) => b[0][0] - a[0][0]);
  }
  const mark = i => { const r = $$('.row', QR); hits = (i + r.length) % (r.length || 1); r.forEach((e, j) => e.classList.toggle('on', j === hits)); if (r[hits]) r[hits].scrollIntoView({ block: 'nearest' }) };
  const suggest = () => { const q = QI.value.trim(); QR.innerHTML = q ? search(q).map(a => sect(a[0][1].k, a.map(([, x]) => slim(x.a, esc(x.sub()), x.o)).join(''))).join('') || `<p>${t('noRes')}</p>` : sect('recent', recent().map(town).join('')); mark(0) };
  const openSearch = on => { CM.hidden = !on; if (on) { load('bio'); load('fam'); QI.value = ''; suggest(); QI.focus() } };

  /* ---- drawing the page for the current address */
  const where = P.where = () => decodeURIComponent(location.hash.slice(1) || '/').split('~'), nav = P.nav = (h, p) => { location.hash = '#' + h + (p ? '~' + p : '') }, choose = (s, f) => $$(s).forEach(b => { const on = f(b.dataset); b.classList.toggle('on', on); b.setAttribute('aria-pressed', on) });
  let frame; const thumbs = () => { cancelAnimationFrame(frame); frame = requestAnimationFrame(() => $$('.seg .on').map(b => [b.parentNode.firstChild.style, b.offsetWidth, b.offsetLeft]).forEach(([s, w, x]) => { s.width = w + 'px'; s.transform = `translateX(${x}px)` })) };
  const fill = (e, html, keep) => { if (keep && e.html === html) return; const y = e.html && e.scrollTop; e.html = html; e.innerHTML = `<div class="${keep ? '' : 'view'}">${html}</div>`; if (y) e.scrollTop = keep ? y : 0 };
  let base, drawn, open, up = '/'; P.see = { box: [] };
  function draw(keep) {                            // keep: a file arrived, so fill in the same page without moving anything
    const [h, p] = where(), [, a, x, y] = h.split('/'), view = a === 'gov' || a === 'fam' ? a : 'map', ready = files.core === HERE, calm = keep && h === drawn, show = (e, html) => { fill($(e), html, calm); drawn = h };
    if (!keep) for (const k in files) if (files[k] === FAILED) files[k] = 0;        // tried again on the next page
    document.body.dataset.page = view; for (const k of ['gov', 'fam', 'map']) $$('.on-' + k).forEach(e => e.hidden = view !== k); choose('#tabs button', b => b.go === (view === 'map' ? '/' : '/' + view));
    if (!ready && h !== '/') $('#pbody').innerHTML = note(t('loading'));
    else if (h !== base || keep) {
      base = h; up = '/';
      if (view === 'gov') show('#gov', gov(halls[x] ? x : 'exec'));
      else if (view === 'fam') {
        const id = y || x; if (x) listed = x === 'g' ? 'tyc' : 'fams'; if (!use('fam')) $('#fl').innerHTML = note(t('loading'));
        else { const s = x ? clan(id) : clans(); if (!s) return nav('/fam'); show('#fl', s); if (use('graph', 'src/graph.js')) P.graph.show(id) }
      } else {
        const v = a === 'f' ? pages.f(x) : ({ r: R, p: V, l: L, b: L }[a] || (() => 0))(x) ? pages[a](+x, +y) : pages.n();
        if (v) {
          const trail = [[t('ph'), '/'], ...(v.up || (v.sel || v.box ? above(+x) : [])).map(u => [nm(place(u)), path(u)])]; if (v.name) trail.push([v.name]); const last = trail.pop(); if (trail[0]) up = trail[trail.length - 1][1];
          $('#crumb').innerHTML = trail.map(c => `<button data-go="${c[1]}">${esc(c[0])}</button><i>›</i>`).join('') + `<b>${esc(last[0])}</b>`; show('#pbody', v.html); $('#focus').hidden = !v.pill; $('#focus').innerHTML = v.pill || '';
          P.see = { box: v.sel ? [v.sel] : [], ...v, move: !calm || P.see.move }; if (!calm) snap(1);
        }
      }
    }
    const s = !ready || p === open && !keep ? 0 : p && person(p); if (s !== 0) { if (s) fill($('#sbody'), s, p === open); open = s ? p : undefined; document.body.classList.toggle('sh', !!s); $('#sheet').setAttribute('aria-hidden', !s) }
    thumbs(); if (P.map) P.map.sync();
  }

  /* ---- phone: the panel can be dragged between three heights */
  const PN = $('#panel'), STOPS = [0, 46, 74]; let yy = 46, drag; const set = y => { yy = y; PN.style.setProperty('--y', y + 'dvh') }, snap = i => { if (yy !== STOPS[i] && innerWidth <= 760) set(STOPS[i]) };
  for (const e of [$('#grab'), $('#crumb')]) {
    e.onpointerdown = ev => { if (innerWidth > 760 || ev.target.closest('button')) return; drag = { y: ev.clientY, from: yy, v: 0, t: ev.timeStamp, last: ev.clientY }; PN.classList.add('drag'); e.setPointerCapture(ev.pointerId) };
    e.onpointermove = ev => { if (!drag) return; drag.v = (ev.clientY - drag.last) / Math.max(1, ev.timeStamp - drag.t); drag.last = ev.clientY; drag.t = ev.timeStamp; set(Math.max(0, Math.min(78, drag.from + (ev.clientY - drag.y) / innerHeight * 100))) };
    e.onpointerup = e.onpointercancel = () => { if (!drag) return; const moved = Math.abs(yy - drag.from) > 1, far = i => Math.abs(STOPS[i] - yy - drag.v * 18); PN.classList.remove('drag'); snap(moved ? [0, 1, 2].sort((a, b) => far(a) - far(b))[0] : yy < 20 ? 1 : 0); drag = null };
  }

  /* ---- clicks and keys */
  Object.assign(P, { FAMILY: '#c98a3c', NONE: '#b9bfc9', TERM: { 1: '#7fb2e5', 2: '#3f7fc4', 3: '#d2694f' } });
  const mapSync = () => { if (P.map) P.map.sync() }, legend = () => { $('#legend').innerHTML = { party: [...['PFP', 'LAKAS', 'NP', 'NPC', 'NUP', 'PDPLBN', 'LP'].map(c => [color(c), short(c)]), ['#a3aab5', 'l_oth']], family: [[P.FAMILY, 'l_famy'], [P.NONE, 'l_famn']], term: [...[1, 2, 3].map(i => [P.TERM[i], 'l_t' + i]), [P.NONE, 'l_tx']] }[P.mode].map(x => `<span style="--c:${x[0]}">${t(x[1])}</span>`).join('') };
  const words = () => { $$('[data-t]').forEach(e => e.textContent = t(e.dataset.t)); $$('[data-do]').forEach(e => { e.title = t(e.dataset.do); e.setAttribute('aria-label', e.title) }); $('[data-do=lang]').textContent = pick('EN', '中'); QI.placeholder = t('qph'); document.title = t('site'); legend() };
  const colors = () => { $('meta[name=theme-color]').content = root.dataset.theme === 'dark' ? '#0b0b0d' : '#f5f5f7'; if (P.map) P.map.restyle(); if (P.graph) P.graph.redraw() };
  const DO = {
    search: () => openSearch(1), close: () => CM.hidden ? nav(where()[0]) : openSearch(0), zin: () => P.map && P.map.m.zoomIn({ duration: 320 }), zout: () => P.map && P.map.m.zoomOut({ duration: 320 }), zhome() { if (where()[0] !== '/') return nav('/'); P.see.move = 1; mapSync() },
    theme() { store('theme', root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark'); colors() }, lang() { root.lang = zh() ? 'en' : 'zh-CN'; store('lang', root.lang); words(); draw(true); colors() }
  };
  const CLICK = {                                  // data-go, data-p … on the thing that was clicked
    go(v, b) { openSearch(0); nav(v, 'keep' in b.dataset && innerWidth > 1180 && where()[1]) }, p(v) { openSearch(0); nav(where()[0], v) }, do: v => DO[v](), list(v) { listed = v; fill($('#fl'), clans()); thumbs() }, all() { $('#hl').innerHTML = houseList('', 1) },
    color(v) { P.mode = v; choose('#colorby button', b => b.color === v); thumbs(); legend(); mapSync() }, more(v, b) { const c = b.parentNode, rest = c.nextElementSibling; b.remove(); c.append(rest.content); rest.remove() }
  };
  document.onclick = e => { for (let b = e.target; b.dataset && b.tagName !== 'A'; b = b.parentNode) for (const k in b.dataset) if (CLICK[k]) return CLICK[k](b.dataset[k], b) };
  document.oninput = e => {
    const i = e.target, q = norm(i.value); if (i === QI) return suggest(); if (i.id === 'hq') return $('#hl').innerHTML = houseList(q); const next = i.nextElementSibling, box = i.parentNode, more = $('[data-more]', box); if (more && q) more.click();
    (next.classList.contains('card') ? [next] : $$('.card', box)).forEach(c => $$('.row', c).forEach(r => r.hidden = !norm(r.textContent).includes(q)));
  };
  document.addEventListener('error', e => { const n = (e.target.dataset || {}).n; if (n) e.target.replaceWith(n) }, true);      // a picture that is missing becomes initials
  onkeydown = e => {
    const step = { ArrowDown: 1, ArrowUp: -1 }[e.key], [h, p] = where(); if ((e.metaKey || e.ctrlKey) && e.key === 'k' || e.key === '/' && document.activeElement.tagName !== 'INPUT') { e.preventDefault(); return openSearch(1) }
    if (!CM.hidden) { if (e.key === 'Escape') openSearch(0); else if (step) { e.preventDefault(); mark(hits + step) } else if (e.key === 'Enter' && $('.on', QR)) $('.on', QR).click() } else if (e.key === 'Escape' && (p || h !== '/')) nav(p ? h : up);
  };
  onresize = thumbs; onhashchange = () => draw();

  /* ---- go: the first page comes from index.html itself, everything else follows */
  P.load = load; P.rest = () => {                  // called once the map is up: fetch the rest and keep the site on this device
    ['bio', 'faces', 'fam', 'cred'].forEach(k => load(k)); const sw = navigator.serviceWorker; if (!sw || location.protocol === 'file:') return;
    let busy = !sw.controller; onpointerdown = () => { busy = true }; sw.oncontrollerchange = () => { if (!busy) location.reload() }; setTimeout(() => sw.register('sw.js').catch(() => { }), 2000);
  };
  const engine = () => { load('map', 'src/map.js'); load('lib', 'vendor/maplibre-gl.js'); load('geo') };      // a direct link gets its text first
  asked.add('core'); got('first', P.first); CLICK.color('party'); words(); colors(); draw(); load('core'); if (where()[0] === '/') requestAnimationFrame(() => setTimeout(engine));
})();
