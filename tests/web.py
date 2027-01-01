"""The rules that need a browser: the real site in headless Chrome, clicked, resized and loaded in random ways."""
import base64, http.server, itertools, json, mimetypes, os, random, re, shutil, socket, struct, subprocess, tempfile, threading, time, unicodedata, urllib.request
ROOT = os.path.abspath(os.environ.get('SITE') or os.path.dirname(os.path.abspath(__file__)) + '/..') + '/'
CHROME = next((p for p in ('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', shutil.which('google-chrome') or '', shutil.which('chromium') or '') if p and os.path.exists(p)), None)
LIB = open(os.path.dirname(os.path.abspath(__file__)) + '/page.js', encoding='utf-8').read()
# without the map engine 14,000 pages take half a minute; the address is kept in GH because Chrome slows down a page that changes it too often
STUB = "(()=>{const p=new Proxy(function(){},{get:(t,k)=>k==='listImages'?()=>[]:k===Symbol.toPrimitive?()=>0:p,apply:()=>{}});window.maplibregl={Map:class{constructor(){return p}},AttributionControl:class{}}})();"
GH = "<script>(()=>{let h=location.hash;Object.defineProperty(window,'GH',{get:()=>h,set:v=>{h=v;queueMicrotask(()=>dispatchEvent(new Event('hashchange')))}})})()</script></head>"
RULES, PATCH, OPEN = [], [], []                             # PATCH: [(file, old, new)], an old bug put back by run.py --bugs


def rule(text, parts=1):
    def keep(f): RULES.append((text, f, parts)); return f
    return keep


def read(path):
    """a file as the site would serve it, with the old bug in it if one is being tried out"""
    d = open(ROOT + path, 'rb').read()
    for f, old, new in PATCH:
        if f == path or path == 'index.html' and f in ('src/app.js', 'src/style.css', 'src/index.html'):
            s = d.decode(); ok = s.count(old) >= 1; d = s.replace(old, new).encode()
            if not ok: raise SystemExit('the bug no longer fits into ' + path + ': ' + old[:80])
    return d


class Site:
    """serves the folder; stub: no map engine, hold: seconds to wait before a file is sent, gone: files that are missing"""
    def __init__(self, stub=False, hold=None, gone=()):
        site = self; self.missing, self.up, self.edit = [], True, lambda path, d: d

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'
            def log_message(self, *a): pass
            def do_GET(self):
                path = self.path.split('?')[0][1:] or 'index.html'; d = None
                if hold: time.sleep(hold(path))
                if site.up and os.path.isfile(ROOT + path) and path not in gone: d = site.edit(path, read(path))
                elif site.up and path not in gone: site.missing.append(path)
                if stub and path.startswith('vendor/'): d = STUB.encode()
                if stub and path == 'index.html': d = d.replace(b'location.hash', b'GH').replace(b'</head>', GH.encode(), 1)
                if stub and path == 'sw.js': d = None
                try:
                    self.send_response(200 if d else 404); self.send_header('Content-Type', mimetypes.guess_type(path)[0] or 'text/plain'); self.send_header('Cache-Control', 'no-cache'); self.send_header('Content-Length', str(len(d or b''))); self.end_headers(); self.wfile.write(d or b'')
                except OSError: pass

        class Server(http.server.ThreadingHTTPServer):
            daemon_threads, request_queue_size = True, 64
            def handle_error(self, *a): pass       # the browser was closed while a file was on its way
        self.server = Server(('127.0.0.1', 0), Handler); self.url = 'http://127.0.0.1:%d/' % self.server.server_address[1]; threading.Thread(target=self.server.serve_forever, daemon=True).start()


class Page:
    """one Chrome with one tab, driven over its debugging port"""
    def __init__(self, url='', size=(1440, 900), still=True):
        self.dir = tempfile.mkdtemp(); self.n, self.errors = 0, []; OPEN.append(self)
        self.p = subprocess.Popen([CHROME, '--headless=new', '--user-data-dir=' + self.dir, '--no-first-run', '--remote-debugging-port=0', '--remote-allow-origins=*', '--disable-ipc-flooding-protection', '--use-angle=metal' if os.uname()[0] == 'Darwin' else '--use-gl=angle', '--host-resolver-rules=MAP tiles.openfreemap.org 127.0.0.1:9', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(200):
            try: port = int(open(self.dir + '/DevToolsActivePort').readline()); tab = next(t for t in json.load(urllib.request.urlopen('http://127.0.0.1:%d/json' % port)) if t['type'] == 'page'); break
            except Exception: time.sleep(.05)
        self.s = socket.create_connection(('127.0.0.1', port)); self.s.settimeout(90)
        self.s.sendall(('GET /%s HTTP/1.1\r\nHost: 127.0.0.1\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n' % (tab['webSocketDebuggerUrl'].split('/', 3)[3], base64.b64encode(os.urandom(16)).decode())).encode())
        b = b''
        while b'\r\n\r\n' not in b: b += self.s.recv(1)
        for k in ('Runtime', 'Page', 'Log', 'Network'): self(k + '.enable')
        if still: self('Emulation.setEmulatedMedia', features=[{'name': 'prefers-reduced-motion', 'value': 'reduce'}])
        self.size(*size)
        if url: self.open(url)

    def take(self, n):
        b = b''
        while len(b) < n: b += self.s.recv(min(1 << 20, n - len(b)))
        return b

    def message(self):
        o = b''
        while True:
            h = self.take(2); l = h[1] & 127; o += self.take(l if l < 126 else struct.unpack('>H', self.take(2))[0] if l == 126 else struct.unpack('>Q', self.take(8))[0])
            if h[0] & 128: return json.loads(o)

    def __call__(self, method, **params):
        self.n += 1; d = json.dumps({'id': self.n, 'method': method, 'params': params}).encode(); l = len(d); k = os.urandom(4)
        self.s.sendall(bytes([129]) + (bytes([128 | l]) if l < 126 else bytes([254]) + struct.pack('>H', l) if l < 65536 else bytes([255]) + struct.pack('>Q', l)) + k + bytes(c ^ k[i % 4] for i, c in enumerate(d)))
        while True:
            r = self.message()
            if r.get('id') == self.n: return r.get('result', r)
            if r.get('method') == 'Runtime.exceptionThrown': e = r['params']['exceptionDetails']; e = e.get('exception', {}).get('description') or e['text']; self.errors += [e[:200]] * ('<anonymous>:1:' not in e or 'http' in e)        # not our own questions

    def js(self, code, about=''):
        r = self('Runtime.evaluate', expression='(async()=>{%s})()' % code, awaitPromise=True, returnByValue=True)
        if 'exceptionDetails' in r: raise AssertionError(about + ' ' + r['exceptionDetails'].get('exception', {}).get('description', str(r))[:400])
        return r.get('result', {}).get('value')

    def until(self, code, seconds=15):
        end = time.time() + seconds
        while time.time() < end:
            try:
                if self.js('return !!(%s)' % code): return True
            except AssertionError: pass
            time.sleep(.02)

    def open(self, url):
        blank = self.js('window.OLD=1;return location.href') == 'about:blank'
        for _ in range(8):                        # a browser that has only just started sometimes drops the first address
            r = self('Page.navigate', url=url)
            if not r.get('errorText') and ('#' in url and not blank or self.until('!window.OLD', 2)): break
    def size(self, w, h): self('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=1, mobile=w < 760)
    def key(self, k): [self('Input.dispatchKeyEvent', type=t, key=k, code=k, windowsVirtualKeyCode={'Enter': 13, 'Escape': 27}.get(k, 0)) for t in ('keyDown', 'keyUp')]
    def close(self): OPEN.remove(self); self.p.terminate(); self.p.wait(); shutil.rmtree(self.dir, ignore_errors=True)


HERE = "window.PHG&&PHG.files&&PHG.files.core===2&&document.body.innerText.length>90"
MAP = HERE + "&&document.querySelector('#map').className==='on'&&PHG.map.m.loaded()"
ALL = HERE + "&&PHG.d.fam&&PHG.d.cred&&PHG.d.faces&&PHG.files.bio===2&&PHG.graph"
ORDER = ['core', 'bio', 'faces', 'fam', 'cred', 'geo', 'map', 'graph', 'maplibre-gl']
pick = lambda a, n: random.sample(a, min(n, len(a)))
size = lambda: (random.randint(320, 430), random.randint(600, 950)) if random.random() < .4 else (random.randint(768, 2400), random.randint(640, 1400))


def start(path='', lang='zh', wait=MAP, site=None, **kw):
    """(site, page) once the page is ready"""
    site = site or Site(); p = Page(site.url + '?lang=' + lang + path, **kw)
    if not p.until(wait): p.close(); raise AssertionError('the page never got ready: %s %s' % (site.missing[:3], p.errors[:3]))
    return site, p


def lib(p): return 'const FILES=%s;%s' % (json.dumps(FILES), LIB)


FILES = sorted('img/' + d + f for d in ('', 's/') for f in os.listdir(ROOT + 'img/' + d) if f.endswith('.webp'))
load = lambda f: json.loads(re.search(r'\((?:"[^"]*"),(.*)\)$', open(ROOT + 'data/%s.js' % f, encoding='utf-8').read(), re.S)[1])


def addresses():
    c, f = load('core'), load('fam')['fam']; clans = [x['id'] for x in f['f'] + f['g']]
    out = ['#/'] + ['#/r/' + r for r in c['reg']] + ['#/p/' + p for p in c['prov']] + ['#/gov/' + k for k in ('exec', 'senate', 'house', 'court', 'bodies')] + ['#/fam', '#/fam/g'][:1] + ['#/fam/' + x['id'] for x in f['f']] + ['#/fam/g/' + x['id'] for x in f['g']] + ['#/f/' + i for i in clans]
    out += ['#/l/' + u for u in c['lgu']] + ['#/gov~' + i for i in c['people']] + ['#/gov~%s%s' % (k, u) for u, x in c['lgu'].items() for k in 'mv' if k in x and 'id' not in x[k]]
    for u in ['401028000'] + pick(list(c['lgu']), 250):
        if os.path.exists(ROOT + 'data/bgy/%s.js' % u): v = load('bgy/' + u)['bgy'][u]['b']; out += ['#/b/%s/%d' % (u, b[0]) for b in (v if u == '401028000' else pick(v, 1))]
    return out


# ------------------------------------------------------------------ every page, both languages
SAY = dict(words='5, 7, 11, 17, 20 · no page shows undefined, NaN, empty brackets or code', english='7 · no Chinese on an English page', dates='5, 21, 25 · every date on a page has a full year and one month', dots='28 · no separator is left dangling',
           links='1, 2 · every link and every name leads to the page it names', files='15 · every picture on a page exists', regions='7, 26 · a region lists all its provinces, or its cities if it has no provinces', sources='7 · a business group links to all its sources')


@rule('every page · ' + ' | '.join(SAY.values()), parts=8)
def _(part, parts, every=1):
    lang = 'en' if part % 2 else 'zh'; site, p = start(lang=lang, wait=HERE, site=Site(stub=True)); p.js('PHG.rest()')
    if not p.until(ALL): yield 'files did not arrive', p.errors[:2]
    random.seed(7); pages = addresses()[part // 2::parts // 2]; pages = [h for i, h in enumerate(pages) if i % every == 0 or h[1:4] in ('/r/', '/fa')]; random.shuffle(pages); step = max(25, 50 // every)      # small steps: a busy computer is slow, a page that hangs never answers
    for i in range(0, len(pages), step):
        for r, h, what in p.js('%s;return check(%s)' % (lib(p), json.dumps(pages[i:i + step]))): yield SAY[r], lang, h, what
    for e in p.errors[:3]: yield 'error', lang, e
    for m in site.missing: yield SAY['files'], m
    p.close()


@rule('a, 6, log · a page is the same whatever was open before and in whatever order the files arrive')
def _():
    pages = [h for h in pick(addresses(), 60) if h != '#/']; seen = []
    for order in (pages, pages[::-1], random.sample(pages, len(pages))):
        slow = {}; site, p = start(wait=HERE, site=Site(stub=True, hold=lambda f: slow.setdefault(f, random.random() * .12 if f.startswith('data/') else 0)))
        seen.append(p.js('%s;const o={};for(const h of %s){await go(h);await settled();o[h]=snap(h)}return o' % (lib(p), json.dumps(order))))
        for m in site.missing: yield 'asked for a file that does not exist', m
        for e in p.errors[:2]: yield 'error', e
        p.close()
    for h in pages:
        for o in seen[1:]:
            if o[h] != seen[0][h]: yield h, next(((a, b) for a, b in itertools.zip_longest(seen[0][h], o[h]) if a != b), ''); break


@rule('6 · portraits, names and the map engine may arrive in any order: no error, and the portraits are drawn', parts=3)
def _(part, parts):
    for first in [[['map', 'faces', 'maplibre-gl'], ['maplibre-gl', 'geo', 'map'], ['faces', 'geo', 'core']][part], [], []]:
        yield from arrive(first)


def arrive(first):
    files = first + [f for f in random.sample(ORDER, len(ORDER)) if f not in first]; wait = {f: .12 * files.index(f) for f in files}; sent = {f: threading.Event() for f in first}

    def hold(path):                                # the files in `first` come strictly one after the other, the rest roughly in this order
        f = path.split('/')[-1][:-3]
        if f not in first: return wait.get(f, 0)
        if f != first[0]: sent[first[first.index(f) - 1]].wait(4); time.sleep(.15)
        sent[f].set(); return 0
    site = Site(hold=hold)
    early = ['faces', 'geo', 'bio', 'fam', 'cred']; p = Page(still=True)
    p('Page.addScriptToEvaluateOnNewDocument', source="addEventListener('DOMContentLoaded',()=>{const t=setInterval(()=>{if(window.PHG&&PHG.load){clearInterval(t);%s.forEach(k=>PHG.load(k))}},1)})" % json.dumps(early))
    p.open(site.url + ('#/' if first else random.choice(['#/', '#/l/401028000', '#/p/401000000', '#/fam', '#/gov/senate~kiko-pangilinan', '#/f/duterte'])))
    if not p.until(ALL + "&&PHG.map.m&&PHG.map.m.isStyleLoaded()"): yield 'never ready', files, p.js('return [location.hash,PHG.files,document.querySelector("#map").className,!!PHG.map.m&&PHG.map.m.isStyleLoaded()]'), wait, p.errors[:3]
    p.js("location.hash='#/p/401000000';await new Promise(r=>setTimeout(r,900))"); p.until("PHG.map.m.loaded()")
    n = p.js("return PHG.map.m.listImages().filter(i=>PHG.d.faces[i.split('|')[1]]).map(i=>{const d=PHG.map.m.getImage(i).data.data||PHG.map.m.getImage(i).data,s=new Set();for(let k=0;k<d.length;k+=40)s.add(d[k]>>3);return [i,s.size]})")
    if not n or any(c < 12 for _, c in n): yield 'portraits missing on the map', n, files
    for e in p.errors: yield e, files
    for m in site.missing: yield 'asked for a file that does not exist', m
    p.close()


# ------------------------------------------------------------------ dates, recent places, village numbers
@rule('5, 25 · any date, whole or in part, is written in full in both languages')
def _():
    site, p = start(wait=HERE, site=Site(stub=True)); M = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(); want = []
    for _ in range(400):
        y, m, d = random.randint(1560, 2060), random.randint(1, 12), random.randint(1, 31); k = random.randint(1, 3)
        want.append(['-'.join(['%d' % y, '%02d' % m, '%02d' % d][:k]), ' '.join(['%d' % d, M[m - 1], '%d' % y][3 - k:]), '%d 年' % y + (' %d 月' % m if k > 1 else '') + (' %d 日' % d if k > 2 else '')])
    for s, lang, got, text in p.js("const o=[];for(const [s,e,z] of %s)for(const [l,w] of [['en',e],['zh-CN',z]]){document.documentElement.lang=l;if(PHG.date(s)!==w)o.push([s,l,PHG.date(s),w])}return o" % json.dumps(want)): yield s, lang, got, 'instead of', text
    # a term that starts on any kind of date still has a sensible bar
    for s, html in p.js("%s;document.documentElement.lang='zh-CN';const o=[],x=D.lgu[401028000].m;await go('#/l/401028000');for(const s of %s){x.s=s;GH='#/';await settled();GH='#/l/401028000';await settled();const t=$('#pbody .term'),w=parseFloat(t.querySelector('.bar i').style.getPropertyValue('--w'));if(!(w>=2&&w<=100)||/NaN|undefined|-\\d/.test(t.textContent))o.push([s,t.textContent])}return o" % (lib(p), json.dumps([w[0] for w in want[:40] if 2000 < int(w[0][:4]) < 2027] + ['2025', '2026-09', '2026-12-31']))): yield s, html
    p.close()


@rule('7 · the recent places are the last ones opened, each once, with Santo Tomas last')
def _():
    site, p = start(wait=HERE, site=Site(stub=True)); towns = list(load('core')['lgu']); seen = []
    for _ in range(25):
        u = random.choice(seen or towns) if random.random() < .35 else random.choice(towns + ['401028000'] * 300); b = '#/b/%s/1' % u if random.random() < .3 else '#/l/' + u; seen.append(u)
        want = [u for u in dict.fromkeys(reversed(seen)) if u != '401028000'][:3] + ['401028000']
        have = p.js("%s;await go('%s');await go('#/');return [...$('#pbody .card').querySelectorAll('.row')].map(e=>(e.dataset.go||'').slice(3))" % (lib(p), b))
        if have != want: yield seen[-5:], have, 'instead of', want; break
    p.close()


@rule('31 · the first page opens at once whatever this browser remembers from earlier visits')
def _():
    towns = list(load('core')['lgu']); site, p = start(wait=HERE, site=Site(hold=lambda f: .9 if f == 'data/core.js' else 0)); wild = ['[1,2,401028000]', '{}', '5', 'x', 'null', '[]', '["401028000"]', '[null]']
    for old in ['[%s,%s,401028000]' % tuple(pick(towns, 2)) for _ in range(3)] + pick(wild, 5):
        p.js("localStorage.setItem('phg-recent',%s);localStorage.setItem('phg-theme',%s);localStorage.setItem('phg-lang',%s)" % tuple(json.dumps(x) for x in (old, random.choice(['dark', 'light', '?']), random.choice(['zh-CN', 'en', '?'])))); p.open(site.url)
        if not p.until("PHG.files.core!==2&&document.querySelector('#pbody').innerText.length>300", .8): yield old, 'an empty page until all files are here'
        p.until(HERE, 4); have = p.js("return [...(document.querySelector('#pbody .card')||document.body).querySelectorAll('.row')].map(e=>(e.dataset.go||'').slice(3))")
        want = [x for x in (str(x) for x in (json.loads(old) if old[0] == '[' else [])) if x in towns and x != '401028000'] + ['401028000']
        if have != want: yield old, 'shows', have
    for e in p.errors[:3]: yield e
    p.close()


@rule('log · a village number that does not exist shows its town')
def _():
    site, p = start(wait=HERE, site=Site(stub=True)); towns = [f[:-3] for f in os.listdir(ROOT + 'data/bgy')]
    for u in pick(towns, 12):
        n = random.choice([0, -1, 99999, 'x', 1.5, '', 1000 + random.randrange(9999)])
        r = p.js("%s;await go('#/l/%s');const a=String(snap('#/l/'));await go('#/b/%s/%s');return [a===String(snap('#/l/')),$('#pbody h1').textContent]" % (lib(p), u, u, n))
        if not r[0]: yield u, n, r[1]
    p.close()


@rule('15 · a picture that cannot be loaded becomes initials')
def _():
    core = load('core'); ids = pick([i for i, x in core['people'].items() if 'i' in x and 'c' in x], 12); gone = ['img/%s%s.webp' % (d, core['people'][i]['i']) for i in ids for d in ('', 's/')]
    site, p = start(wait=HERE, site=Site(stub=True, gone=gone))
    for i in ids:
        t = p.js("%s;await go('#/gov~%s');for(let n=0;n<200&&$('.hero .av img')&&!$('.hero .av img').naturalWidth;n++)await nap(5);return $('.hero .av').innerHTML" % (lib(p), i))
        if not re.fullmatch('[^<]{1,2}', t): yield i, t[:80]
    p.close()


# ------------------------------------------------------------------ clicks and keys
@rule('1 · a click does what the thing under the finger says, and nothing else', parts=2)
def _(part, parts):
    site, p = start(size=[(1440, 900), (390, 844)][part]); pages = ['#/', '#/gov/senate', '#/gov/house', '#/fam', '#/f/duterte'] + [h for h in pick(addresses(), 14)]
    for h in pages:
        r = p.js("""const bad=[],nap=ms=>new Promise(r=>setTimeout(r,ms)),KEYS='[data-go],[data-p],[data-do],[data-color],[data-list],[data-all],[data-more],a,input,canvas';
          for(let i=0;i<14;i++){const was=location.href,moved=new Promise(r=>addEventListener('hashchange',r,{once:true}));location.hash='%s';if(location.href!==was)await Promise.race([moved,nap(900)]);await nap(12);const x=Math.random()*innerWidth,y=Math.random()*innerHeight,e=document.elementFromPoint(x,y);if(!e||e.closest('#map,#fg,#cmd'))continue;const n=e.closest(KEYS),t=n===document.body?null:n,d=t?t.dataset:{};if(t&&!d.go&&!d.p)continue;
          const now=decodeURIComponent(location.hash).slice(1).split('~'),keep='keep' in d&&innerWidth>1180&&now[1],want=d.go?d.go+(keep?'~'+keep:''):d.p?now[0]+'~'+d.p:now.join('~');e.dispatchEvent(new MouseEvent('click',{bubbles:true}));await nap(8);let got;for(let k=0;k<40&&(got=decodeURIComponent(location.hash).slice(1))!==want;k++)await nap(10);
          if(got!==want)bad.push([want,got,e.tagName+' '+e.textContent.slice(0,40)])}return bad""" % h.replace("'", "\\'"))
        for want, got, what in r: yield h, what, 'led to', got, 'instead of', want
    for e in p.errors[:3]: yield e
    p.close()


@rule('1 · Escape goes one step up, and back leads to the page before')
def _():
    site, p = start(wait=HERE, site=Site()); core = load('core')
    for u in pick(list(core['lgu']), 6):
        pr = str(core['lgu'][u]['p']); steps = ['/l/' + u, '/p/' + pr, '/r/%d' % core['prov'][pr]['r'], '/']; p.js("location.hash='%s~%s'" % (steps[0], core['nat']['top'][0])); time.sleep(.08); got = []
        for _ in steps: p.key('Escape'); time.sleep(.08); got.append(p.js('return location.hash.slice(1)'))
        if got != steps: yield steps, got
    a, b = pick(list(core['prov']), 2); p.js("location.hash='/p/%s';await new Promise(r=>setTimeout(r,60));location.hash='/p/%s';await new Promise(r=>setTimeout(r,60));history.back();await new Promise(r=>setTimeout(r,150))" % (a, b))
    if p.js('return location.hash') != '#/p/' + a or core['prov'][a]['n'] not in p.js("return document.querySelector('#pbody').textContent"): yield 'back', p.js('return location.hash')
    p.close()


@rule('40, search · any name typed in full, on the ballot or the official list, without accents or in Chinese, finds that person or place')
def _():
    site, p = start(wait=HERE, site=Site(stub=True)); core = load('core'); jobs = []
    for i, x in pick([(i, x) for i, x in core['people'].items() if 'c' in x], 30): jobs += [(x['n'], i), (x.get('z') or x['n'], i)]
    for u, x in pick(list(core['lgu'].items()), 30): jobs += [(x['n'] + ' ' + core['prov'][str(x['p'])]['n'], '/l/' + u)]
    towns = json.load(open(ROOT + 'db/towns.json', encoding='utf-8')); also = [(x[a], x.get('id') or k + u) for u, t in towns.items() for k in 'mv' for x in [t.get(k, {})] for a in 'nbf' if a in x and x.get('st') != 'chg']; jobs += pick(also, 40) + [(re.sub(r'^(\S+) ', r'\1 Q. ', x['n']), i) for i, x in pick([(i, x) for i, x in core['people'].items() if 'c' in x], 5)]        # the nickname on the ballot, the name on the government's list, an initial we do not have
    hard = [(x['n'], i) for i, x in core['people'].items() if 'c' in x and not x['n'].isascii()]; jobs += [(re.sub('[\u0300-\u036f]', '', unicodedata.normalize('NFD', n)), i) for n, i in pick(hard, 12)]
    p.js("document.querySelector('[data-do=search]').click()")
    for q, want in jobs:
        q = q if random.random() < .5 else re.sub('[\u0300-\u036f]', '', unicodedata.normalize('NFD', q)).upper()
        have = p.js("const i=document.querySelector('#qi');i.value=%s;i.dispatchEvent(new Event('input',{bubbles:true}));return [...document.querySelectorAll('#qr .row')].map(e=>e.dataset.p||e.dataset.go)" % json.dumps(q))
        if want not in have: yield q, want, have[:4]
    p.close()


@rule('use · a walk through the site with real keys, mouse and touch: search, language, colours, lists, drag, old addresses', parts=2)
def _(part, parts):
    site, p = start(size=(390, 844) if part else (1440, 900), path='#/l/401028000' if part else '')
    at = lambda q: p.js("const e=document.querySelector(%s);if(!e)throw Error('nothing to click on '+location.hash);e.scrollIntoView({block:innerWidth>760?'nearest':'start'});const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]" % json.dumps(q), q)
    here, text = lambda: p.js('return location.hash.slice(1)'), lambda q: p.js('const e=document.querySelector(%s);return e?e.innerText:""' % json.dumps(q)); bad = []

    def click(q):
        p.until('document.querySelector(%s)' % json.dumps(q), 3); x, y = at(q)
        for t in ('mousePressed', 'mouseReleased'): p('Input.dispatchMouseEvent', type=t, x=x, y=y, button='left', clickCount=1)
        time.sleep(.25)

    def see(what, ok): bad.extend([] if ok else [(what, here(), p.errors[:1])])
    if not part:
        p('Input.dispatchKeyEvent', type='keyDown', key='/', code='Slash'); p('Input.insertText', text='vico sotto'); time.sleep(.3); p.key('Enter'); time.sleep(.3); see('/ and Enter open the person found', here().endswith('~vico-sotto') and 'Vico Sotto' in text('#sbody'))
        p.key('Escape'); time.sleep(.2); see('Escape closes the person', '~' not in here())
        for word, other in (('Map', '地图'), ('地图', 'Map')): click('[data-do=lang]'); see('the other language', word in text('#tabs') and other not in text('#tabs'))
        was = p.js('return document.documentElement.dataset.theme'); click('[data-do=theme]'); see('dark and light', p.js('return document.documentElement.dataset.theme') != was); p.open(site.url); p.until(MAP); see('the choice is remembered', p.js('return document.documentElement.dataset.theme') != was)
        for c in ('family', 'term', 'party'): a = text('#legend'); click('[data-color=%s]' % c); see('colours by ' + c, text('#legend') not in ('', a))
        click('#pbody [data-go^="/l/"]'); see('a recent place', here().startswith('/l/')); click('#crumb [data-go^="/p/"]'); see('one step up', here().startswith('/p/'))
        n = p.js("return PHG.map.m.getZoom()"); click('[data-do=zin]'); p.until('!PHG.map.m.isMoving()'); see('zoom in', p.js("return PHG.map.m.getZoom()") > n)
        click('#tabs [data-go="/fam"]'); click('#fl [data-list=tyc]'); see('18 business groups', p.js("return document.querySelectorAll('#fl .row').length") >= 18); click('#fl .row'); see('a group with its sources', '/fam/g/' in here() and p.js("return document.querySelectorAll('#fl .fine a').length") > 0)
        click('#tabs [data-go="/gov"]'); click('#gov [data-go="/gov/house"]'); n = p.js("return document.querySelectorAll('#hl .pc').length"); click('#gov [data-all]'); all_ = p.js("return document.querySelectorAll('#hl .pc').length"); see('show all members of the House', n == 60 and all_ > 300)
        click('#hq'); p('Input.insertText', text='batangas'); time.sleep(.2); see('the six districts of Batangas', p.js("return document.querySelectorAll('#hl .pc').length") == 6)
    else:
        p('Emulation.setTouchEmulationEnabled', enabled=True); top = lambda: p.js("return document.querySelector('#panel').getBoundingClientRect().top")
        for way in (-1, 1):
            a = top(); x, y = at('#grab'); p('Input.dispatchTouchEvent', type='touchStart', touchPoints=[{'x': x, 'y': y}])
            for i in range(1, 13): p('Input.dispatchTouchEvent', type='touchMove', touchPoints=[{'x': x, 'y': y + way * i * 26}]); time.sleep(.016)
            p('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[]); time.sleep(.5); see('the panel follows the finger', (top() - a) * way > 150)
        click('#pbody [data-go^="/b/"]'); see('a village', here().startswith('/b/')); click('#crumb [data-go^="/l/"]'); click('#pbody [data-p]'); see('a person', '~' in here() and len(text('#sbody')) > 40); click('#sheet [data-do=close]'); see('closed again', '~' not in here())
    yield from bad
    for e in p.errors[:3]: yield e
    p.close()


# ------------------------------------------------------------------ what it looks like, at any window size
REMARK = [next(u for u, x in json.load(open(ROOT + 'db/towns.json', encoding='utf-8')).items() if k in x.get('m', {})) for k in ('tq', 'ts', 'y')]        # towns with a long remark beside the time left or under the card


@rule('7, log, c · at any window size: nothing overlaps, sticks out, is cut off or stands off centre', parts=4)
def _(part, parts):
    site, p = start(lang=['zh', 'en'][part % 2]); towns = pick(addresses(), 5)
    for w in [*range(321, 430, 5), *range(320 + 14 * (part // 2), 1260, 28)]:     # every width, on the first page and with a family lit up
        p.size(w, 800); r = p.js("const q=['/','/f/duterte','/l/401002000','/p/401000000'];location.hash=q[%d];await new Promise(r=>setTimeout(r,25));%s;return layout()" % (2 + w // 5 % 2 if w % 5 == 1 and w < 430 else w // 28 % 2, lib(p)))
        if r: time.sleep(.4); r = p.js(lib(p) + 'return layout()')
        for b in r: yield w, 'wide', b
    for h in ['#/', '#/gov/senate', '#/gov/house', '#/gov/court', '#/fam', '#/f/duterte', '#/l/401028000', '#/l/401002000', '#/p/401000000', '#/p/307700000'] + ['#/l/' + u for u in REMARK] + towns:
        w, t = size(); p.size(w, t); r = p.js("location.hash=%s;await new Promise(r=>setTimeout(r,160));%s;return layout()" % (json.dumps(h), lib(p)))
        if r: time.sleep(.5); r = [b for b in p.js(lib(p) + 'return layout()') if b in r]        # still so once everything has come to rest?
        for b in r: yield h, '%d×%d' % (w, t), b
    p.close()


@rule('log · the chosen place is always in the free part of the map, never under the panel or the bar', parts=2)
def _(part, parts):
    site, p = start(); core = load('core'); fam = load('fam')['fam']
    for _ in range(9):
        w, t = size(); p.size(w, t); time.sleep(.2); k = random.choice('plf'); h = {'p': lambda: '/p/' + random.choice(list(core['prov'])), 'l': lambda: '/l/' + random.choice(list(core['lgu'])), 'f': lambda: '/f/' + random.choice([g['id'] for g in fam['g']] + [f['id'] for f in fam['f'] if len(f['cur']) > 1])}[k]()
        r = p.js("""const nap=ms=>new Promise(r=>setTimeout(r,ms)),m=PHG.map.m;location.hash='/';await nap(60);location.hash='%s';for(let i=0;i<300&&!(PHG.d.fam&&(PHG.see.sel||PHG.see.lit)&&!PHG.see.move);i++)await nap(10);await nap(120);
          const s=PHG.see,b=s.box.map(k=>PHG.map.box[k]).filter(Boolean),q=s=>{const e=document.querySelector(s),r=e.getBoundingClientRect();return e.hidden||!r.width?null:r},a=b.flatMap(b=>[m.project([b[0],b[1]]),m.project([b[2],b[3]])]),X=a.map(p=>p.x),Y=a.map(p=>p.y),P=q('#panel'),small=innerWidth<=760;
          const free=[small?0:P.right,Math.max(...['#tabs','#focus',small&&'#colorby'].filter(Boolean).map(q).filter(Boolean).map(r=>r.bottom)),innerWidth,small?P.top:innerHeight];
          return b.length?[Math.min(...X)-free[0],Math.min(...Y)-free[1],free[2]-Math.max(...X),free[3]-Math.max(...Y)]:[0,0,0,0]""" % h)
        if min(r) < -1.5: yield h, '%d×%d' % (w, t), 'left, top, right, bottom:', [round(x) for x in r]
    p.close()


@rule('27 · the first picture and the map that replaces it lie exactly on each other', parts=2)
def _(part, parts):
    for w, t in [(random.randint(1100, 1900), random.randint(700, 1100)), (random.randint(340, 430), random.randint(640, 930))] if part else [(1440, 900), (390, 844)]:
        site = Site(hold=lambda f: .5 if f.startswith('vendor') else 0); p = Page(size=(w, t)); p.open(site.url)
        if not p.until("document.querySelectorAll('#m0 path').length>50&&window.PHG&&PHG.files"): yield 'no first picture'
        a = p.js("return Object.fromEntries([...document.querySelectorAll('#m0 path')].filter(e=>e.dataset.go.startsWith('/p/')).map(e=>{const r=e.getBoundingClientRect();return [e.dataset.go.slice(3),[r.left,r.top,r.right,r.bottom]]}))"); p.until(MAP)
        b = p.js("return Object.fromEntries(Object.entries(PHG.map.box).filter(e=>e[0][0]==='p').map(([k,b])=>{const u=PHG.map.m.project([b[0],b[3]]),v=PHG.map.m.project([b[2],b[1]]);return [k.slice(1),[u.x,u.y,v.x,v.y]]}))")
        off = [(max(abs(x - y) for x, y in zip(a[k], b[k])), k) for k in a if k in b and a[k][2] - a[k][0] > 8]
        if not off or sorted(off)[len(off) // 2][0] > 2: yield '%d×%d' % (w, t), 'off by', sorted(off)[len(off) // 2] if off else 'nothing to compare'
        p.close()


@rule('7, log · on the map: Metro Manila opens its region, no province hides under the controls, a chosen town is named once')
def _():
    site, p = start(); core = load('core'); sizes = [(random.randint(1181, 1390), random.randint(760, 800)), (random.randint(900, 2000), random.randint(700, 1200))]      # in the first the key needs two lines
    for w, t in sizes:
      p.size(w, t); p.js("location.hash='/gov';await new Promise(r=>setTimeout(r,80));location.hash='/';await new Promise(r=>setTimeout(r,400))")
      for n, x, y, what in p.js("""const m=PHG.map.m,g=PHG.d.geo,o=[];for(const u in g.p){const q=m.project([g.p[u][0]/g.q,g.p[u][1]/g.q]),e=document.elementFromPoint(q.x,q.y);if(!e||!e.closest('#map'))o.push([PHG.d.prov[u].n,q.x|0,q.y|0,e&&(e.closest('[id]')||e).id])}return o"""): yield n, 'lies under', what, '%d×%d' % (w, t)
    city = [u for u, x in core['prov'].items() if 'np' in x]
    for u in city + pick([u for u in core['prov'] if u not in city], 12):
        got, top = p.js("const m=PHG.map.m,g=PHG.d.geo,a=g.p['%s'],c=[a[0]/g.q,a[1]/g.q];location.hash='/';await new Promise(r=>setTimeout(r,40));m.jumpTo({center:c,zoom:6.2});await new Promise(r=>{let n=0;const f=()=>m.areTilesLoaded()||n++>60?r():setTimeout(f,25);setTimeout(f,60)});const pt=m.project(c);let f;for(let i=0;i<120&&!f;i++){f=['prov-n','prov-f'].map(l=>m.queryRenderedFeatures(pt,{layers:[l]})[0]).find(Boolean);if(!f)await new Promise(r=>setTimeout(r,25))}m.fire('click',{point:pt});await new Promise(r=>setTimeout(r,40));return [location.hash,String(f&&(f.properties.id||f.id))]" % u)
        want = '#/r/%d' % core['prov'][top]['r'] if top in city else '#/p/' + top      # Isabela City lies inside Basilan: what is on top counts
        if got != want: yield core['prov'][u]['n'], 'opened', got, 'instead of', want
    for u in pick(list(core['lgu']), 5):
        r = p.js("location.hash='/l/%s';for(let i=0;i<80&&PHG.files['bgy/%s']!==2;i++)await new Promise(r=>setTimeout(r,20));await new Promise(r=>setTimeout(r,250));const f=PHG.map.m.getFilter('mun-n');return [f&&f[2],PHG.map.m.queryRenderedFeatures({layers:['mun-n']}).some(f=>f.properties.id==%s)]" % (u, u, u))
        if r != [int(u), False]: yield core['lgu'][u]['n'], 'is named twice', r
    for e in p.errors[:3]: yield e
    p.close()


@rule('b · in the family picture every name and every pair of letters is centred on its circle')
def _():
    site, p = start(wait=HERE); f = load('fam')['fam']
    r = p.js("""const C=CanvasRenderingContext2D.prototype,mid=[],txt=[],own=new WeakSet();for(const [k,w] of [['arc',(a)=>a[0]],['roundRect',a=>a[0]+a[2]/2]]){const o=C[k];C[k]=function(...a){if(this.canvas.parentNode&&this.canvas.parentNode.id==='fg')mid.push(w(a));return o.apply(this,a)}}
      const o=C.fillText;C.fillText=function(s,x,y){if(this.canvas.parentNode&&this.canvas.parentNode.id==='fg')txt.push([s,x,this.textAlign]);return o.call(this,s,x,y)};location.hash='/fam';const nap=ms=>new Promise(r=>setTimeout(r,ms));for(let i=0;i<300&&!PHG.graph;i++)await nap(10);
      for(const h of ['/fam'].concat(%s)){location.hash=h;await nap(120)}return [txt.length,txt.filter(t=>t[2]!=='center'||!mid.some(m=>Math.abs(m-t[1])<.6)).slice(0,5)]""" % json.dumps(['/fam/' + x['id'] for x in pick(f['f'], 4)] + ['/fam/g/' + x['id'] for x in pick(f['g'], 3)]))
    if r[0] < 50 or r[1]: yield r
    for e in p.errors[:3]: yield e
    p.close()


# ------------------------------------------------------------------ without a server, without a network
@rule('file · index.html opens with a double click: text, map, a person and a village')
def _():
    d = tempfile.mkdtemp()
    for f in os.listdir(ROOT):
        if f in ('data', 'img', 'vendor'): os.symlink(ROOT + f, d + '/' + f)
    os.makedirs(d + '/src'); [open(d + '/' + f, 'wb').write(read(f)) for f in ('index.html', 'sw.js', 'src/map.js', 'src/graph.js')]
    p = Page('file://' + d + '/index.html')
    if not p.until(MAP, 8): yield 'not ready', p.errors[:3]
    for h, word in (('/gov~bongbong-marcos', 'Ferdinand Romualdez Marcos Jr.'), ('/l/401028000', 'Marasigan'), ('/fam/duterte', 'Duterte')):
        p.js("location.hash=%s" % json.dumps(h))
        if not p.until("document.body.innerText.includes(%s)" % json.dumps(word), 5): yield h, 'does not show', word
    for e in p.errors: yield e
    p.close(); shutil.rmtree(d)


@rule('speed · the second visit needs no network, and a new version replaces all files at once')
def _():
    site, p = start(wait=ALL)
    if not p.until("navigator.serviceWorker&&navigator.serviceWorker.controller", 20): yield 'not kept on the device'
    site.up = False; p.open(site.url + '#/l/401028000')
    if not p.until(MAP + "&&document.querySelector('#pbody').innerText.includes('Marasigan')", 8): yield 'does not open without a network'
    site.up = True; site.edit = lambda path, d: d.replace(b"phg-", b"phg-new-", 1) if path == 'sw.js' else d.replace(b'<body>', b'<body data-new="1">') if path == 'index.html' else d.replace(b'PHG.got(', b'window.NEW=1;PHG.got(', 1) if path == 'data/core.js' else d
    p.open(site.url)
    if not p.until("document.body.dataset.new&&window.NEW", 12): yield 'the new version does not appear', p.js('return [document.body.dataset.new,window.NEW]')
    p.close()


@rule('speed · the first page shows its text and the country from index.html alone')
def _():
    site = Site(hold=lambda f: 0 if f == 'index.html' else 3); p = Page(); p.open(site.url); t = time.time()
    if not p.until("document.querySelector('#pbody')&&document.querySelector('#pbody').innerText.length>300&&document.querySelectorAll('#m0 path').length>80", 1.5): yield 'nothing to read after 1.5 seconds'
    if len(read('index.html')) > 130000: yield 'index.html has grown to', len(read('index.html'))
    p.close()
