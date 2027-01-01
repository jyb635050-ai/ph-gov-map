"""The bugs that were fixed on this site. Each entry: what went wrong, the rule that guards against it, and how to put the
bug back: a change to the database (a function) or to the code (file, old text, new text). run.py --bugs tries them all."""
JS, CSS, HTML, MAP, GRAPH = 'src/app.js', 'src/style.css', 'src/index.html', 'src/map.js', 'src/graph.js'


def town(d, n): return next(x for x in d.towns.values() if x['n'] == n)
def prov(d, n): return next(x for x in d.provinces.values() if x['n'] == n)
def put(path, v):
    """put('people/bongbong-marcos/b', '…') changes one value of the database"""
    def change(d):
        o = d.DB; *way, last = path.split('/')
        for k in way: o = o[int(k) if isinstance(o, list) else k]
        o[int(last) if isinstance(o, list) else last] = v(o.get(last) if isinstance(o, dict) else o[int(last)]) if callable(v) else v
    return change
def file(name, old, new):
    """a changed copy of the site's build script, for the rules that run it"""
    def change(d):
        s = d.shutil.copy
        def copy(a, b, **k):
            r = s(a, b, **k)
            if a.endswith(name): p = b + name if b.endswith('/') else b; t = open(p, encoding='utf-8').read(); assert old in t; open(p, 'w', encoding='utf-8').write(t.replace(old, new))
            return r
        d.shutil.copy = copy
    return change


BUGS = [
    # ---- data
    ('2 · a family and a business group share an id', 'no id is used twice', lambda d: d.groups[0].update(id=d.families[0]['id'])),
    ('2 · a relative points to a page that does not exist', 'every reference leads', lambda d: d.people['sara-duterte']['pt'][0].__setitem__(1, 'nobody') if d.people.get('sara-duterte', {}).get('pt') else d.people['bongbong-marcos']['sp'][0].__setitem__(1, 'nobody')),
    ('3 · a representative is linked to a dead namesake', 'everybody in office today is alive', put('people/sandro-marcos/d', '2001-01-01')),
    ('3, 9 · a mayor is linked to somebody with another name', 'has the name of the winner', lambda d: d.towns['401028000']['m'].update(id='vico-sotto')),
    ('4 · populations slipped by one line', '4 · votes, population', lambda d: [x.update(pop=p) for ps in [[x['pop'] for x in d.towns.values()]] for x, p in zip(d.towns.values(), ps[1:] + ps[:1])]),
    ('4 · one population is missing a digit', '4 · votes, population', lambda d: town(d, 'Buldon').update(pop=town(d, 'Buldon')['pop'] // 100)),
    ('5 · a date is not a date', '5, 14 · dates are real', put('people/bongbong-marcos/b', '1957-9')),
    ('7 · a Chinese city name without 市', 'every Chinese city name', lambda d: d.towns['401028000'].update(z='圣托马斯')),
    ('7 · two families lie on top of each other', 'no circle touches', lambda d: setattr(d, 'load', lambda f, load=d.load: (lambda x: (x['fam']['g'][1].update(x=x['fam']['g'][0]['x'], y=x['fam']['g'][0]['y']), x)[1])(load(f)))),
    ('8 · the build changes the folder with the portraits', 'building again gives', file('build.py', 'files = {', "open(ROOT + 'img/x.webp', 'w').close(); files = {")),
    ('8 · the build writes something else every time', 'building again gives', file('build.py', 'files = {', "import random; DB['regions']['900000000']['x'] = random.random(); files = {")),
    ('9 · a mayor is linked to a singer of the same name', 'was a public figure', put('people/vico-sotto', lambda p: {**{k: v for k, v in p.items() if k not in ('o', 'pa')}, 'pr': ['Singer'], 'w': 1})),
    ('10 · the same person twice', 'nobody is in the database twice', lambda d: d.people.update({'vico-sotto-2': {k: v for k, v in d.people['vico-sotto'].items() if k != 'i'}})),
    ('11 · “(politician)” in a name', 'names are names', put('people/vico-sotto/n', 'Vico Sotto (politician)')),
    ('12 · Arabic letters in a name', 'names are names', put('people/vico-sotto/n', 'Vico Sotto محمد')),
    ('13 · one photo for two people', 'every portrait has', lambda d: d.people['sandro-marcos'].update(i=d.people['bongbong-marcos']['i'])),
    ('13 · a photo of somebody else', 'the photo is of the person', lambda d: d.DB['credits'][d.people['bongbong-marcos']['i']].__setitem__(2, 'https://commons.wikimedia.org/wiki/File:Crowd_in_Manila_2019.jpg')),
    ('22 · a statue as a portrait', 'the photo is of the person', lambda d: d.DB['credits'][d.people['bongbong-marcos']['i']].__setitem__(2, 'https://commons.wikimedia.org/wiki/File:Bongbong_Marcos_statue.jpg')),
    ('14 · a date of death was overlooked', 'dates are real dates', lambda d: d.people['ferdinand-marcos'].update(d='1950-01-01')),
    ('15 · a portrait without a file', 'every portrait has', put('people/bongbong-marcos/i', '000000000000')),
    ('16 · the provincial boards are gone', 'every real province has', lambda d: [x.pop('co', 0) for x in d.provinces.values()]),
    ('16 · the build goes on without an input', 'when any input is missing', file('build.py', "DB = {f: json.loads(read('db/%s.json' % f))", "DB = {f: json.loads(read('db/%s.json' % f)) if os.path.exists(ROOT + 'db/%s.json' % f) else {}")),
    ('17, 18 · half a footnote in a name', 'names are names', lambda d: town(d, 'Tubigon')['m'].update(n='Marlon R. Amila<ref>{{cite web')),
    ('41 · the initials of a mayor in small letters', 'names are names', lambda d: town(d, 'Dumanjug')['m'].update(b='Cd Gica')),
    ('41 · the party of a councillor inside the name', 'names are names', lambda d: town(d, 'Balud')['co'][0][1].append(['Nonoy Rey Lakas Sto. Domingo', ''])),
    ('42 · only the first councillors of a city with several districts are shown', '42 · a council is made', lambda d: [x.__setitem__(1, x[1][:3]) for x in town(d, 'Manila')['co']]),
    ('42 · a town without its councillors', '42 · a council is made', lambda d: town(d, 'Tuba').pop('co')),
    ('42 · a councillor is replaced, and nothing says whom they replaced', '42 · a council is made', lambda d: town(d, 'Ibajay').pop('cn')),
    ('42 · the cities that elect their own members of the provincial board are missing', '42 · a council is made', lambda d: prov(d, 'Laguna')['co'].__delitem__(slice(-3, None))),
    ('42 · the votes for somebody who withdrew before the election count', '42 · a council is made', lambda d: prov(d, 'Cebu')['co'][2][1].__setitem__(1, ['John Ismael Borgonia', '1CEBU', {'v': 123803}])),
    ('42 · a widow takes the seat, and nothing says that the member died', '42 · a council is made', lambda d: prov(d, 'Cavite').pop('cn')),
    ('43 · a member on the list of the Interior Department is missing', '43 · the list of the Interior', lambda d: town(d, 'Tuba').pop('cx')),
    ('43 · the label of a council says that two lists agree, but there is only one', '43 · the list of the Interior', lambda d: next(x for x in d.towns.values() if x.get('cs') == 'com').pop('cs')),
    ('43 · “both lists agree” below a council that has changed since', '43 · the list of the Interior', lambda d: town(d, 'Urdaneta').pop('cs')),
    ('44 · a councillor who became vice mayor still sits in the council', '44 · nobody sits in the council', lambda d: town(d, 'Romblon')['co'][0][1].append([town(d, 'Romblon')['v']['n'], ''])),
    ('44 · the vice governor still sits on the provincial board', '44 · nobody sits in the council', lambda d: prov(d, 'Aurora')['co'][0][1].append(['Patrick Alexis G. Angara', 'LDP'])),
    ('46 · a member of the provincial board has the votes of another', '46 · the votes of a provincial', lambda d: prov(d, 'Albay')['co'][0][1][0][2].update(v=prov(d, 'Albay')['co'][0][1][1][2]['v'])),
    ('45 · the vice mayor of San Pablo is two people in one name', '45 · one name is one person', lambda d: d.towns['403424000']['v'].update(n='Justin G. Colago Shaira Aliyah A. Diaz')),
    ('19 · a description cut at a bracket', 'no text carries code', put('families/f/0/m/0/4', 'mayor (1998')),
    ('19 · a description that begins in the middle', 'descriptions of family members', put('families/f/0/m/0/4', '; mayor of Basco')),
    ('20 · codes such as &ndash; in a text', 'no text carries code', put('families/f/0/m/0/4', 'mayor 1998&ndash;2001')),
    ('20 · “b.|born” in a text', 'no text carries code', put('families/f/0/m/0/3', 'wife of Jorge, b.|born 1941')),
    ('21 · the past holders carry half a year', 'past holders: real years', lambda d: town(d, 'Santo Tomas')['m']['h'][0].__setitem__(0, '5–')),
    ('23 · “Public domainPublic domainfalse” as a credit', 'no text carries code', lambda d: d.DB['credits'][d.people['bongbong-marcos']['i']].__setitem__(1, 'Public domainPublic domainfalsefalse')),
    ('24 · a mayor is not linked to their biography', 'what a biography calls', lambda d: town(d, 'Pasig')['m'].pop('id')),
    ('29 · an office that ended is shown as the present one', 'what a biography calls', lambda d: next(o for o in d.people['leila-de-lima']['o'] if o[0].startswith('Senator')).__setitem__(2, None)),
    ('29 · a mayor of the same name, years after the real one left', 'what a biography calls', lambda d: town(d, 'Monkayo')['m'].update(id='manuel-e-zamora')),
    ('30 · a mayor who went to Congress is still shown as mayor', 'nobody holds two elected posts', lambda d: town(d, 'Dasmariñas')['m'].update(id='jenny-barzaga')),
    ('log · the Duterte family was left out', 'four or more close relatives', lambda d: d.families.__delitem__(slice(0, None))),
    ('map · a town without a shape', 'every town and province has a shape', lambda d: setattr(d, 'load', lambda f, load=d.load: (lambda x: (x.get('geo', {}).get('l', {}).pop('401028000', 0), x)[1])(load(f)))),
    ('32 · a mayor re-elected under a nickname is called “not verified”', 'same surname, not verified', lambda d: (town(d, 'Lubao')['m'].update(ts=1), town(d, 'Lubao')['m'].pop('t'))),
    ('37 · a mayor who died before the vote is shown in office', '37 · every mayor is the person', lambda d: (town(d, 'Abulug')['m'].update(n='Manny Vargas'), town(d, 'Abulug')['m'].pop('y'))),
    ('37 · the label says that two lists agree, but there is only one', '37 · every mayor is the person', lambda d: next(x['m'] for x in d.towns.values() if x.get('m', {}).get('st') == 'dilg').update(st='gov')),
    ('37 · a daughter stood in for a candidate who died, and the page does not say so', '37 · every mayor is the person', lambda d: next(x for x in d.towns.values() if x['n'] == 'Luna' and 'y' in x['v'])['v'].pop('y')),
    ('38 · the terms of a husband are counted for his wife', '38 · the number of the term', lambda d: town(d, 'Balanga')['m'].update(t=3)),
    ('38 · “not verified”, though the lists give the full name', '38 · the number of the term', lambda d: (town(d, 'Balanga')['m'].pop('t'), town(d, 'Balanga')['m'].update(ts=1))),
    ('39 · a joke from Wikipedia among the past mayors', '39 · every past holder', lambda d: next(h for h in town(d, 'Narra')['m']['h'] if h[0] == '2016–2019').__setitem__(1, 'Anakin Skywalker')),
    ('39 · a term nobody is named for', '39 · every past holder', lambda d: town(d, 'Calaca')['m']['h'].pop()),
    ('33 · a village stands under a name its town no longer uses', 'every captain belongs', lambda d: setattr(d, 'load', lambda f, load=d.load: (lambda x: ([b.__setitem__(1, 'Munlawin Sur') for b in x.get('bgy', {}).get('401002000', {}).get('b', []) if b[1] == 'Salvador Agito'], x)[1])(load(f)))),
    # ---- pages
    ('1 · a click anywhere leads to the home page', '1 · a click does what', (JS, 'document.body.dataset.page = view', "document.body.dataset.page = view; document.body.dataset.go = '/'")),
    ('1 · Escape leads to the home page', 'Escape goes one step up', (JS, 'up = trail[trail.length - 1][1]', "up = '/'")),
    ('5 · a year without a month becomes NaN', 'any date, whole or in part', (JS, 'if (!month) return y && ', 'if (0) return y && ')),
    ('25 · “12 May May 2031”', 'any date, whole or in part', (JS, "join([+a, month, y], ' ')", "join([+a, month, month, y], ' ')")),
    ('21 · a year cut to one digit on the page', 'every page', (JS, 'x.s.slice(0, 7)', 'x.s.slice(3, 4)')),
    ('6 · portraits that arrive before the map stop it', 'may arrive in any order', (MAP, 'M.faces = () => { if (ready) ', 'M.faces = () => { ')),
    ('a · a page asks for files that do not exist', 'whatever was open before', (JS, "forEach(k => use(k))", 'forEach(use)')),
    ('a · a page is not drawn again when its files arrive', 'whatever was open before', (JS, 'if (asked.has(k)) draw(true); if (k ===', 'if (k ===')),
    ('7 · empty brackets after a name', 'every page', (JS, 'const head = (a, ...b) => `<h1>${esc(a)}<small>', 'const head = (a, ...b) => `<h1>${esc(a)} ()<small>')),
    ('7 · Chinese on the English pages', 'every page', (JS, "second = x => zh() && x.z || ''", "second = x => x.z || ''")),
    ('26 · a region lists towns instead of provinces', 'every page', (JS, 'r.p[1] && r.p.every(p => V(p).np)', 'r.p[1] && r.p.some(p => V(p).np)')),
    ('28 · a separator at the end of a line', 'every page', (JS, "(a, s = ' · ') => a.filter(Boolean).join(s)", "(a, s = ' · ') => a.map(x => x || '').join(s)")),
    ('7 · the sources of a group are missing', 'every page', (JS, '...(x.url || []).map(link)', '')),
    ('7 · Santo Tomas drops out of the recent places', 'the recent places are', (JS, '.concat(ALWAYS)', '')),
    ('31 · an old list of recent places leaves the first page empty', '31 · the first page opens', (HTML, 'prov: {} }', '}'), ),
    ('log · village number 0 shows nothing', 'a village number that', (JS, 'v.b.find(y => y[0] === b)', 'v.b.find(y => y[0] >= b)')),
    ('15 · a missing picture stays a broken picture', 'a picture that cannot be loaded', (JS, 'if (n) e.target.replaceWith(n)', '')),
    ('search · accents have to be typed', 'any name typed in full', (JS, "replace(/[\\u0300-\\u036f]/g, '').toLowerCase()", 'toLowerCase()')),
    ('40 · the nickname on the ballot finds nobody', '40, search', (JS, "av: av(0, m.n) }, m.a)", 'av: av(0, m.n) })')),
    ('40 · a middle initial in the search hides the person', '40, search', (JS, 'filter(k => k && !/^.\\.$/.test(k))', 'filter(Boolean)')),
    # ---- looks
    ('7 · the page scrolls sideways on a phone', 'at any window size', (CSS, '#tools{right:12px;gap:5px}', '#tools{right:-30px;gap:5px}')),
    ('7 · the buttons lie on the tabs on a phone', 'at any window size', (CSS, '#tabs button{padding:0 10px;font-size:12.5px}', '#tabs button{padding:0 18px;font-size:13px}')),
    ('log · the votes break into two lines', 'at any window size', (CSS, '.vote span:last-child,', '.vote span:last-child{max-width:60px}')),
    ('34 · the time left breaks into two lines beside a long remark', 'at any window size', (CSS, ',.term span:last-child{white-space:nowrap}', '{white-space:nowrap}')),
    ('36 · the English tabs touch the buttons on a phone 351 px wide', 'at any window size', (CSS, '@media(max-width:366px)', '@media(max-width:350px)')),
    ('47 · the ballot name of a councillor is cut off behind a long party name', 'at any window size', (CSS, 'div.row .m>*{white', 'div.row .m>b{white')),
    ('47 · a long party name is cut off beside the votes', 'at any window size', (CSS, ',div.row .party{white-space:normal}', '{white-space:normal}')),
    ('35 · the surname of a councillor is cut off', 'at any window size', (CSS, 'div.row .m>*{white', 'div.row .m>span{white')),
    ('log · the initials are off centre', 'at any window size', (CSS, 'display:grid;place-items:center;font-size:calc(var(--s)*.36)', 'display:grid;align-items:center;font-size:calc(var(--s)*.36)')),
    ('c · a stretched square in the key', 'at any window size', (HTML, 'class="n sq"', 'class="n q"')),
    ('log · the chosen place hides under the top bar', 'always in the free part', (MAP, 'top: 76 + top, bottom', 'top: 0, bottom'), (MAP, 'top: 110, bottom', 'top: 0, bottom')),
    ('27 · the map jumps to the left when it replaces the picture', 'the first picture and the map', (MAP, 'minZoom: 3, maxZoom: 17, maxBounds: [[85, -30], [160, 45]]', 'minZoom: 4.4, maxZoom: 17, maxBounds: [[108, -2], [135, 27]]')),
    ('7 · Metro Manila opens an empty page', 'Metro Manila opens', (MAP, "k === 'p' && P.V(id).np ? '/r/' + P.V(id).r : ", '')),
    ('7 · the chosen town is named twice', 'Metro Manila opens', (MAP, "['!=', ['get', 'id'], P.see.bgy || 0]", "['!=', ['get', 'id'], 0]")),
    ('log · the legend covers Zamboanga', 'Metro Manila opens', (CSS, '#legend{left:620px;bottom:16px', '#legend{left:620px;bottom:30vh')),
    ('log · the legend covers Tawi-Tawi when it needs two lines', 'Metro Manila opens', (MAP, 'innerWidth <= 1420 ? 78 : 50', '50')),
    ('b · names beside their circles in the family picture', 'every name and every pair', (GRAPH, "x.textAlign = 'center';", '')),
    # ---- files
    ('file · the page needs a server', 'opens with a double click', (JS, 'path = `data/${k}.js`', 'path = `/data/${k}.js`')),
    ('speed · a new version is never fetched', 'a new version replaces', ('sw.js', "n !== NAME", 'false'), ('sw.js', "caches.open(NAME).then(async c => { const old = await c.match(e.request, { ignoreSearch: true })", "caches.open(NAME).then(async c => { const old = await caches.match(e.request, { ignoreSearch: true })")),
    ('speed · the first page waits for the data', 'from index.html alone', (JS, "got('first', P.first);", '')),
]
