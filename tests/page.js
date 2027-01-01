/* runs inside the site: looks at every page the way a reader sees it. check(list) → [[rule, page, what], …] */
const $ = s => document.querySelector(s), channel = new MessageChannel(), nap = ms => new Promise(r => { if (ms) return setTimeout(r, ms); channel.port1.onmessage = r; channel.port2.postMessage(0) }), D = PHG.d, EN = document.documentElement.lang === 'en', EXISTS = new Set(FILES);
const settled = async () => { await nap(0); await nap(0); const end = Date.now() + 8000; while (Object.values(PHG.files).includes(1)) { if (Date.now() > end) throw Error('still waiting for ' + Object.keys(PHG.files).filter(k => PHG.files[k] === 1)); await nap(1) } await nap(0) };
const go = async h => { GH = h; await settled(); document.querySelectorAll('#pbody [data-more],#gov [data-all]').forEach(b => b.click()) };
const areas = h => h.includes('~') ? ['#sbody'] : h.startsWith('#/gov') ? ['#gov'] : h.startsWith('#/fam') ? ['#fl'] : ['#crumb', '#pbody', '#focus'];
const texts = root => { const o = [], w = document.createTreeWalker(root, 4); while (w.nextNode()) { const s = w.currentNode.textContent.replace(/\s+/g, ' ').trim(); if (s) o.push(s) } return o };
/* everything that matters on a page: words, links, pictures, colours */
function snap(h) {
  const o = []; for (const a of areas(h)) for (const e of [$(a), ...$(a).querySelectorAll('*')]) { const s = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent.trim()).join('').trim(); if (s) o.push(s); for (const k of ['data-go', 'data-p', 'href', 'src', 'style', 'fill']) if (e.hasAttribute(k) && e.id !== 'panel' && !e.classList.contains('thumb')) o.push(k + '=' + e.getAttribute(k)) } return o;
}
const place = u => D.lgu[u] || D.prov[u] || D.reg[u], clans = () => new Set([...D.fam.f, ...D.fam.g].map(x => x.id));
function leads(v) {                                // does an address lead to a page of its own?
  const [, a, x, y] = v.split('/'); return v === '/' || a === 'r' && D.reg[x] || a === 'p' && D.prov[x] || a === 'l' && D.lgu[x] || a === 'b' && D.lgu[x] && +y > 0 || a === 'gov' && (!x || ['exec', 'senate', 'house', 'court', 'bodies'].includes(x)) || a === 'f' && clans().has(x) || a === 'fam' && (!x || clans().has(x === 'g' ? y : x));
}
const person = p => D.people[p] || /^[mv]\d+$/.test(p) && (place(p.slice(1)) || {})[p[0]];
async function check(pages) {
  const bad = []; for (const h of pages) {
    await go(h); const say = (rule, what) => bad.push([rule, h, String(what).slice(0, 110)]), list = areas(h).map($), all = list.flatMap(r => [...r.querySelectorAll('*')]);
    for (const s of list.flatMap(texts)) {
      if (/undefined|\bNaN\b|\bnull\b|\[object|\(\s*\)|（\s*）|Invalid|<\/?\w+|\{\{|\}\}|\[\[|&\w+;|\{\d\}|falsefalse/.test(s)) say('words', s);
      if (EN && /[\u3000-\u9fff\uff00-\uffef]/.test(s) && !s.startsWith('Photo:')) say('english', s);
      if (/^\d{1,3}–/.test(s) || /\d (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) [A-Z][a-z]{2} |\b\d{5,}–|\b(?!1[5-9]|20)\d{4} 年/.test(s)) say('dates', s);
    }
    for (const e of all) if (e.childElementCount < 6) { const s = e.textContent.trim(); if (s.length < 400 && /^[·、:：]|[·、]$|· ·|·\s{2,}·/.test(s) && !e.closest('svg')) say('dots', s) }
    for (const e of all) for (const [k, v] of Object.entries(e.dataset)) if (k === 'go' && !leads(v) || k === 'p' && !person(v)) say('links', `${k}=${v}`);
    for (const e of all) { if (e.tagName === 'A' && !/^(https?:\/\/\S+\.\S+|mailto:\S+@\S+)$/.test(e.getAttribute('href'))) say('links', e.outerHTML); if (e.tagName === 'IMG' && !EXISTS.has(e.getAttribute('src'))) say('files', e.getAttribute('src')); if (/undefined|NaN|null/.test(e.getAttribute('style') || '')) say('words', e.getAttribute('style')) }
    const [path, who] = decodeURIComponent(h.slice(1)).split('~'), [, a, x, y] = path.split('/'), h1 = (list[a === 'b' || !list[1] ? 0 : 1].querySelector('h1') || {}).textContent || $('#pbody h1').textContent;
    const name = who ? person(who).n || D.people[person(who).id].n : 'rpl'.includes(a || '-') ? PHG.nm(place(x)) : ''; if (!h1.includes(name)) say('links', `title “${h1}” should name ${name}`);
    if (a === 'r') {
      const ps = Object.keys(D.prov).filter(p => D.prov[p].r == x), towns = Object.keys(D.lgu).filter(l => ps.includes(String(D.lgu[l].p))), real = ps.filter(p => !D.prov[p].np), want = (real.length || ps.length < 2 ? ps.map(p => '/p/' + p) : towns.map(l => '/l/' + l)).sort(), have = [...document.querySelectorAll('#pbody .row[data-go]')].map(e => e.dataset.go).filter(v => v[1] === 'p' || v[1] === 'l').sort();
      if (String(want) !== String(have)) say('regions', `${have.length} places listed, ${want.length} expected`);
    }
    if (a === 'fam' && x === 'g' && !who) { const g = D.fam.g.find(g => g.id === y), links = [...document.querySelectorAll('#fl .fine a')].map(e => e.getAttribute('href')); for (const u of g.url || []) if (!links.includes(u[1])) say('sources', u[1]) }
  } return bad;
}
/* what stands on top of what: pairs of fixed controls that overlap, controls outside the window, text that is cut off or broken */
function layout() {
  const bad = [], shown = s => [...document.querySelectorAll(s)].map(e => [s, e, e.getBoundingClientRect()]).filter(([, e, r]) => r.width && r.height && getComputedStyle(e).visibility !== 'hidden' && +getComputedStyle(e).opacity > .5), R = ['#tabs', '#tools', '#panel', '#colorby', '#legend', '#zoom', '#focus', '#fk'].flatMap(shown);
  if (document.documentElement.scrollWidth > innerWidth || document.body.scrollWidth > innerWidth) bad.push('the page scrolls sideways');
  R.forEach(([a, , p], i) => { if (p.left < -.5 || p.right > innerWidth + .5) bad.push(`${a} sticks out`); R.slice(0, i).forEach(([b, , q]) => { if (p.left < q.right - .5 && q.left < p.right - .5 && p.top < q.bottom - .5 && q.top < p.bottom - .5) bad.push(`${a} lies on ${b}`) }) });
  for (const [, e, r] of shown('.vote div>span:last-child, .term div>span:last-child')) { const g = document.createRange(); g.selectNodeContents(e); if (new Set([...g.getClientRects()].map(q => Math.round(q.top))).size > 1) bad.push('broken into two lines: ' + e.textContent) }
  for (const [, e] of shown('div.row .m b, div.row .m > span')) if (e.scrollWidth > e.clientWidth + 1) bad.push('cut off, and no page to read it on: ' + e.textContent);
  for (const [, e, r] of shown('.pc .party')) if (r.height > 1.7 * parseFloat(getComputedStyle(e).fontSize) || e.scrollWidth > e.parentNode.clientWidth + 1 || r.right > e.closest('.pc').getBoundingClientRect().right) bad.push('party cut off: ' + e.textContent);
  for (const [, e, r] of shown('.av')) { if (e.firstElementChild || !e.textContent) continue; const g = document.createRange(); g.selectNodeContents(e); const q = g.getBoundingClientRect(); if (Math.abs(q.left + q.right - r.left - r.right) > 2.5 || Math.abs(q.top + q.bottom - r.top - r.bottom) > 5) bad.push(`initials off centre: ${e.textContent}`) }
  const k = shown('#fk .n').map(([, , r]) => [r.width, r.height]); if (k.some(([w, h]) => w !== k[0][0] || h !== w)) bad.push(`marks in the key: ${k}`); return [...new Set(bad)];
}
