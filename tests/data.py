#!/usr/bin/env python3
"""Property tests for the database and the build: every rule is checked on every record, and each rule stands for
a mistake that was once on the site (the number in front, see bugs.py)."""
import collections, difflib, hashlib, json, os, random, re, shutil, subprocess, sys, tempfile, unicodedata, urllib.parse
ROOT = os.path.abspath(os.environ.get('SITE') or os.path.dirname(os.path.abspath(__file__)) + '/..') + '/'
DB = {f[:-5]: json.load(open(ROOT + 'db/' + f, encoding='utf-8')) for f in sorted(os.listdir(ROOT + 'db')) if f.endswith('.json')}
people, towns, provinces, districts, nat = (DB[k] for k in ('people', 'towns', 'provinces', 'districts', 'national'))
families, groups = DB['families']['f'], DB['groups']['g']
places = dict(towns, **provinces)
RULES = []


def rule(text):
    def keep(f): RULES.append((text, f)); return f
    return keep


fold = lambda s: re.sub(r'[^a-z]+', ' ', unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode().lower()).split()
words = lambda s: {w for w in fold(s) if len(w) > 1 and w not in ('jr', 'sr', 'ii', 'iii', 'iv', 'de', 'la', 'dela', 'del')}
load = lambda f: json.loads(re.search(r'\((?:"[^"]*"),(.*)\)$', open(ROOT + 'data/%s.js' % f, encoding='utf-8').read(), re.S)[1])


def strings(o, at=''):
    """every text in the database with the place it was found"""
    if isinstance(o, str): yield at, o
    elif isinstance(o, dict):
        for k, v in o.items(): yield from strings(v, at + '/' + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from strings(v, at + '/' + str(i))


def holders():
    """(place, office, record) of every mayor, governor and deputy"""
    for u, x in places.items():
        for k in 'mv':
            if k in x: yield u, k, x[k]


council = lambda t: [c for _, seats in t.get('co', []) for c in seats]
told = lambda c: c[2] if len(c) > 2 else {}       # nickname, portrait, remark and source of a councillor


def in_office():
    ids = [x['id'] for _, _, x in holders() if 'id' in x] + [x['p'] for x in districts.values() if x.get('p')] + list(nat['top'])
    return set(ids + [r[0] for k in ('senate', 'house', 'partylist', 'cabinet', 'agencies', 'court') for r in nat[k] if r[0]])


# ------------------------------------------------------------------ who is who
@rule('2 · families, groups and people: no id is used twice')
def _():
    ids = collections.Counter([f['id'] for f in families] + [g['id'] for g in groups])
    for i, n in ids.items():
        if n > 1: yield i


@rule('2 · every reference leads to a record that exists')
def _():
    clans = {f['id'] for f in families} | {g['id'] for g in groups}
    for u, k, x in holders():
        for i in [x[a] for a in ('id',) if a in x] + [h[2] for h in x.get('h', []) if len(h) > 2]:
            if i not in people: yield u, k, i
    for i in in_office() - set(people): yield 'office', i
    for i, p in people.items():
        for k in ('sp', 'ch', 'pt', 'sb', 'rl'):
            for r in p.get(k, []):
                if len(r) > 1 and r[1] not in people: yield i, k, r
    for f in families:
        for m in f['m']:
            if m[2] and m[2] not in people: yield f['id'], m
    for g in groups:
        for i in g['lead'] + [g[k] for k in ('fo',) if k in g]:
            if i not in people: yield g['id'], i
        if g.get('fam') and g['fam'] not in clans: yield g['id'], g['fam']
    for e in DB['families']['e'] + DB['groups']['ge']:
        if not {e[0], e[1]} <= clans: yield e[:2]
    for k, x in districts.items():
        if not x['lg'] or any(str(u) not in towns for u in x['lg']): yield k
    for u, x in towns.items():
        if str(x['p']) not in provinces: yield u
    for u in DB['offices']:
        for o in DB['offices'][u].get('items', []):
            if o.get('pid') and o['pid'] not in people: yield u, o['pid']


@rule('3, 14 · everybody in office today is alive and between 18 and 100 years old')
def _():
    for i in in_office():
        p = people[i]; born = (p.get('b') or '')[:4]
        if p.get('d'): yield i, 'died', p['d']
        if born and not 18 <= 2026 - int(born) <= 100: yield i, 'born', born


@rule('3, 9 · the person behind a local post has the name of the winner of that post')
def _():
    for u, k, x in holders():
        if 'id' not in x: continue
        p = people[x['id']]; known = words(p['n']) | words(p.get('f', '')); shown = words(x.get('n', '')) | words(x.get('b', ''))
        if shown and not known & shown: yield places[u]['n'], k, x['id'], x.get('b')


@rule('9 · everybody in office who has an article was a public figure: an office, a party or a public profession is on record')
def _():
    for i in in_office():
        p = people[i]; jobs = ' '.join(fold(' '.join([o[0] for o in p.get('o', [])] + p.get('pr', []))))
        if p.get('w') and p.get('pr') and not p.get('o') and not p.get('pa') and re.search(r'\b(singer|basketball|actor|actress|boxer|footballer|musician)\b', jobs): yield i, jobs


@rule('10 · nobody is in the database twice')
def _():
    seen = collections.defaultdict(list)
    for i, p in people.items():
        seen[' '.join(fold(p['n']))].append(i)
        if p.get('f') and p.get('b'): seen[' '.join(fold(p['f'])) + p['b']].append(i)
    for k, ids in seen.items():
        ids = sorted(set(ids)); born = {people[i].get('b') for i in ids} - {None}
        if len(ids) > 1 and not (len(born) == len(ids)): yield ids
    for k, ids in collections.Counter((c, x['id']) for u, c, x in holders() if 'id' in x).items():
        if ids > 1: yield 'two places', k


KINDS = (('SEN', r'^Senator'), ('REP', r'^(Member|Representative)\b.*\b(House of Representatives|Representative)\b'), ('CAB', r'^(?!Assistant|Under|Exec|Press|Deputy)(\d+\w\w )?(Secretary of|Cabinet Secretary)'), ('SC', r'^(\d+\w\w )?(Chief Justice|(Senior )?Associate Justice of the Supreme)'),
         ('m', r'^[^,]*?\b(?<!Vice )(?<!Vice-)(?<!Lieutenant )(Mayor|Governor) of (?!the (Bangko|Autonomous))'), ('v', r'^[^,]*?\bVice[ -](Mayor|Governor) of (?!the (Bangko|Autonomous))'))


def now():
    """{person: posts they hold today, as kinds of KINDS}"""
    held = collections.defaultdict(set)
    for u, k, x in holders():
        if 'id' in x: held[x['id']].add(k)
    for x in districts.values():
        if x.get('p'): held[x['p']].add('REP')
    for key, k in (('senate', 'SEN'), ('partylist', 'REP'), ('cabinet', 'CAB'), ('court', 'SC')):
        for r in nat[key]:
            if r[0]: held[r[0]].add(k)
    return held


@rule('24, 29, 30 · what a biography calls a present office is the office shown on the map, and the other way round')
def _():
    held = now()
    for i, p in people.items():
        if p.get('d'): continue
        for k, kind in KINDS:
            mine = [(list(o) + [None, None])[:3] for o in p.get('o', []) if re.search(kind, o[0]) and not re.search('elect|Deputy Governor|Acting|officer', o[0])]
            if k not in held[i] and [o for o in mine if o[1] and not o[2]]: yield i, 'ended, but shown as present:', *[o for o in mine if o[1] and not o[2]][:1]
            if k in held[i] and k != 'CAB' and mine and all(o[2] and o[2] != 'now' for o in mine): yield i, 'in office, but shown as ended:', mine[0]


@rule('30 · nobody holds two elected posts at once')
def _():
    for i, k in now().items():
        if len(k & {'SEN', 'REP', 'm', 'v'}) > 1: yield i, k
    for u, k, x in holders():
        if x.get('st') == 'chg' and x['n'] == x['el']['n']: yield u, k, x['n']


@rule('log · four or more close relatives in office together always have a family page')
def _():
    near, now = collections.defaultdict(set), in_office()
    for i in now:
        for k in ('sp', 'ch', 'pt', 'sb'):
            for r in people[i].get(k, []):
                if len(r) > 1 and r[1] in now: near[i].add(r[1]); near[r[1]].add(i)
    listed, left = {m[2] for f in families for m in f['m'] if m[2]}, set(near)
    while left:
        clan, todo = set(), [left.pop()]
        while todo:
            i = todo.pop(); clan.add(i); todo += near[i] - clan
        left -= clan
        if len(clan) >= 4 and not clan & listed: yield sorted(clan)


# ------------------------------------------------------------------ numbers and dates
@rule('4 · votes, population and area fit together')
def _():
    more = {'1403206000', '1705321000', '1903638000'}      # Lubuagan, Kalayaan (Palawan), Tagoloan (Lanao del Sur): the official count really has more voters than the census has people
    for u, x in places.items():
        pop = x['pop'] if 'pop' in x else sum(t['pop'] for t in towns.values() if t['p'] == int(u))
        if not 100 <= pop <= 20e6 or not 0 < pop / x['km'] < 1e5: yield x['n'], 'people', pop, 'km2', x['km']
        for k in 'mv':
            h = x.get(k, {}); v = h.get('v'); ru = h.get('ru')
            if v and not ((0 < v < pop or u in more) and 0 < h['c'] <= 100): yield x['n'], k, v, h['c'], pop
            if v and ru and h.get('st') != 'chg' and not (ru[2] <= v and ru[3] <= h['c'] and ru[3] + h['c'] <= 100.1): yield x['n'], k, 'runner-up', v, ru
            if v and u in towns and h['c'] > 5 and v / (h['c'] / 100) > pop * .95 and u not in more: yield x['n'], k, 'more voters than people', v, h['c'], pop
    same = collections.Counter(t['pop'] for t in towns.values() if t['pop'] > 1000)
    for n, c in same.items():
        if c > 2: yield 'population', n, 'used', c, 'times'


@rule('5, 14 · dates are real dates, and life, office and terms run forwards')
def _():
    good = re.compile(r'(1[6-9]|20)\d\d(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?)?$')
    for i, p in people.items():
        b, d = p.get('b'), p.get('d')
        for s in (b, d):
            if s and not good.match(s): yield i, s
        if b and d and not 0 < int(d[:4]) - int(b[:4]) < 115: yield i, b, d
        for o in p.get('o', []):
            a, e = (list(o) + [None, None])[1:3]
            for s in (a, e):
                if s and s != 'now' and not good.match(s): yield i, o
            if a and e and e != 'now' and a[:len(e)] > e[:len(a)]: yield i, o
            if a and b and a[:4] <= b[:4]: yield i, 'in office before birth', o
            if a and d and a[:4] > d[:4]: yield i, 'in office after death', o


@rule('21 · past holders: real years, newest first, and a changed post knows since when')
def _():
    for u, k, x in holders():
        years = [h[0] for h in x.get('h', []) if h[0]]
        for y in years:
            if not re.match(r'(19|20)\d\d(–(19|20)\d\d)?$', str(y)): yield u, k, y
        if sorted(years, key=lambda y: -int(y[:4])) != years: yield u, k, years
        if 'el' in x and not re.match(r'20\d\d', x.get('s', '')): yield u, k, 'changed, no date'


def same(names, past):
    """is the past holder one of these names? the same first name or nickname, surname and suffix (Jr., III)"""
    def cut(n):
        w = fold(re.sub(r',(?! ?[JS]r).*', '', n)); w = w[1:] if len(w) > 2 and w[0] in ('datu', 'bai', 'dr', 'dra', 'atty', 'engr') else w
        return (w[:-1], w[-1]) if w[-1] in ('jr', 'sr', 'ii', 'iii', 'iv', 'v') else (w, '')
    (old, suffix), all_ = cut(past), [cut(n) for n in names]; first = {old[0]} | {fold(q)[0] for q in re.findall('["“](.+?)["”]', past)}
    return old[-1] in {w[-1] for w, _ in all_} and any(w[0] in first and s == suffix for w, s in all_)


@rule('32 · “same surname, not verified” is said only when the names on record leave it open')
def _():
    for u, k, x in holders():
        if 'ts' not in x: continue
        p = people.get(x.get('id'), {}); names = [s for s in (x.get('n'), x.get('b'), p.get('n'), p.get('f')) if s]
        if 't' in x or not x.get('h') or any(same(names, h) for h in x['h'][0][1].split(' / ')): yield places[u]['n'], k, names, x.get('h', [None])[0]


# ------------------------------------------------------------------ the official lists
def official():
    """{(place, post): {'DILG': name on the list of the Interior Department, '2025': … '2016': winner by the official count, 'terms': …}}"""
    head, *rows = [r.split('\t') for r in open(ROOT + 'tests/official.tsv', encoding='utf-8').read().splitlines() if r[0] != '#']
    return {(r[0], r[1]): dict(zip(head[2:], r[2:])) for r in rows}


SMALL = {'jr', 'sr', 'ii', 'iii', 'iv', 'v', 'vi', 'de', 'la', 'del', 'dela', 'delos', 'los', 'las', 'san', 'sta', 'ma', 'maria', 'datu', 'bai'}
LAST = ('2022', '2022–2025'), ('2019', '2019–2022'), ('2016', '2016–2019')


def like(name, listed):
    """(same surname?, same first name?) of a name as we write it and “SURNAME, FIRST” as it is listed; a letter may differ"""
    have = [w for w in fold(name) if len(w) > 1]; near = lambda a, b: a == b or len(a) > 4 and len(b) > 4 and (a[:4] == b[:4] or a[-5:] == b[-5:])
    return [any(near(a, b) for a in ([w for w in fold(s) if w not in SMALL] or fold(s)) for b in have) for s in (listed.partition(',')[::2])]


def called(x):
    p = people.get(x.get('id'), {}); return ' '.join(s for s in (x.get('n'), x.get('b'), x.get('f'), p.get('n'), p.get('f')) if s)


@rule('37 · every mayor is the person on the official lists; another name on a list is shown, and a change has its date or remark')
def _():
    lists = official()
    for (u, k), o in lists.items():
        x = towns[u].get(k, {}); told = called(x) + ' ' + ' '.join(x.get('y', []))
        if o['DILG'] and x.get('st') != 'chg' and not all(like(told, o['DILG'])): yield towns[u]['n'], k, x['n'], 'is on the list as', o['DILG']
        if o['2025'] and not any(like(told + ' ' + x.get('el', {}).get('n', ''), o['2025'])): yield towns[u]['n'], k, x['n'], 'but elected was', o['2025']
        if '*' in o['2025'] and not x.get('y'): yield towns[u]['n'], k, x['n'], 'took the place of', o['2025'], 'and nothing says so'
        if x.get('st') == 'gov' and not (o['DILG'] and x.get('v')) or x.get('st') in ('com', 'x2') and not x.get('v') or x.get('st') == 'dilg' and not o['DILG']: yield towns[u]['n'], k, 'the label promises more than there is:', x['st']
    for u, k, x in holders():
        if u in towns and (u, k) not in lists: yield u, k, 'not checked'


def wins(x, o):
    """elections won in a row, as far as the names alone tell; None: they do not"""
    n = 1
    for y, _ in LAST:
        if not o[y]: return n if not any(o[y] for y, _ in LAST) else None
        surname, first = like(called(x), o[y])
        if not surname and not first: return n
        if not surname or not set(fold(o[y].partition(',')[2])) & set(fold(called(x))): return None
        n += 1
    return n


@rule('38 · the number of the term is the number of elections won in a row; only what the lists leave open is “not verified”')
def _():
    for (u, k), o in official().items():
        x = towns[u].get(k, {})
        if 'el' in x or 'h' not in x and 't' not in x: continue
        n = o['terms'] or wins(x, o); t = 4 if x.get('tq') else '?' if x.get('ts') else x.get('t')
        if str(t) != str(n): yield towns[u]['n'], k, x['n'], 'shown as term', t, 'but the lists say', n
        before = [h[1].split(' / ')[0] for h in x.get('h', [])]
        # the first mayors of the eight towns made in 2024 were appointed, so their first election is their first term
        if isinstance(t, int) and t < 4 and (before[:t - 1] != [x['n']] * (t - 1) or before[t - 1:t] == [x['n']] and x['h'][t - 1][0] != '2024–2025'): yield towns[u]['n'], k, x['n'], 'term', t, 'after', before


@rule('39 · every past holder since 2016 is the winner of that election, or stands beside the winner')
def _():
    for (u, k), o in official().items():
        past = {h[0]: h[1] for h in towns[u].get(k, {}).get('h', [])}
        for y, years in LAST:
            if o[y] and not any(like(past.get(years, ''), o[y])): yield towns[u]['n'], k, years, past.get(years, 'nobody'), 'but elected was', o[y]


def councils():
    """{place: (winners of each district in the order of their votes, names on the list of the Interior Department)}"""
    rows = [r.split('\t') for r in open(ROOT + 'tests/councils.tsv', encoding='utf-8').read().splitlines() if r[0] != '#'][1:]
    return {u: ([g.split('; ') for g in elected.split(' | ')] if elected else [], listed.split('; ') if listed else []) for u, elected, listed in rows}


@rule('42 · a council is made of the winners of the official count, each district with all its seats; who left or came later is explained')
def _():
    for u, (elected, listed) in councils().items():
        t = places[u]; notes = ' '.join(n[0] for n in t.get('cn', [])); groups = [g[1] for g in t.get('co', [])]
        if elected and len(groups) != len(elected): yield t['n'], len(groups), 'districts shown, but there are', len(elected)
        for winners, seats in zip(elected, groups):
            left = list(winners)
            for c in seats:
                text = c[0] + ' ' + told(c).get('b', ''); at = next((i for i, w in enumerate(left) if all(like(text, w)) or i == 0 and 'd' not in told(c) and like(text, w)[0]), None)      # Sir K. Sevilla is Kevin; a widow is not her husband
                if at is None and 'd' not in told(c): yield t['n'], c[0], 'was not elected, and nothing says how they came'
                if at is not None:
                    for w in left[:at]:
                        if not any(like(notes, w)): yield t['n'], w, 'was elected, is not shown, and nothing says why'
                    left = left[at + 1:]
            for w in left:
                if not any(like(notes, w)): yield t['n'], w, 'was elected, is not shown, and nothing says why'
    for u, x in places.items():
        if 'np' not in x and u not in councils(): yield u, 'not checked'


def listed_as(name, listed):
    """the list of the Interior Department has its slips, such as Quano for Ouano: most of the letters have to agree"""
    last, _, first = listed.partition(','); have, first, last = fold(name), fold(first), fold(last)
    if set(last) <= set(have) and set(first) & set(have): return True
    alike = lambda a, b: difflib.SequenceMatcher(None, a, b).ratio() > .7
    return any(alike(w, p) for w in first for p in have) and any(alike(w, p) for w in {''.join(last)} | set(last) - SMALL for p in have + [a + b for a, b in zip(have, have[1:])])


@rule('43 · the list of the Interior Department has the same councillors; whoever is on one side only is marked')
def _():
    for u, (elected, listed) in councils().items():
        t = places[u]; mine = council(t); kind = t.get('cs', 'gov'); text = {c[0]: ' '.join([c[0], told(c).get('b', '')] + told(c).get('d', [])[:1]) for c in mine}
        apart = t.get('cn') or t.get('cx') or any('q' in told(c) or 'd' in told(c) and not any(listed_as(c[0], w) for w in listed) for c in mine)
        if mine and kind not in ({'dilg'} if not elected else {'com'} if len(listed) < 2 else {'dif'} if apart else {'gov', 'dif'}): yield t['n'], 'the label promises something else:', kind
        for c in mine:
            on = any(listed_as(text[c[0]], w) for w in listed)
            if kind in ('gov', 'dif') and not on and not told(c).get('q') and 'd' not in told(c): yield t['n'], c[0], 'is not on the list, and the page does not say so'
            if on and told(c).get('q'): yield t['n'], c[0], 'is on the list after all'
        for w in listed:
            if not any(listed_as(s, w) for s in [*text.values(), *t.get('cx', []), called(t['v']), *[n[0] for n in t.get('cn', [])]]): yield t['n'], w, 'is on the list, but not on the page'
        for s in [n[2:] for n in t.get('cn', [])] + [told(c)['s'] for c in mine if 's' in told(c)]:
            if s and (len(s) != 2 or not s[1].startswith('https://')): yield t['n'], s


@rule('44 · nobody sits in the council and is mayor, governor or their deputy as well, and nobody is both, unless they only act for somebody')
def _():
    def one(a, b):
        full = [{w for w in fold(re.sub(r'["“].+?["”]', '', s)) if len(w) > 1} for s in (a, b)]; return full[0] == full[1]
    for t in places.values():
        top = [s for k in 'mv' if k in t and t[k].get('cs') != 'act' for s in (t[k].get('n'), *(people.get(t[k].get('id'), {}).get(a) for a in 'nf')) if s]
        for c in council(t):
            for s in top:
                if one(c[0], s): yield t['n'], s, 'is also councillor', c[0]
        if 'm' in t and 'v' in t and t['m'].get('cs') != 'act' and ('id' in t['m'] and t['m']['id'] == t['v'].get('id') or 'n' in t['m'] and 'n' in t['v'] and one(t['m']['n'], t['v']['n'])): yield t['n'], 'holds both offices', t['m']


@rule('46 · the votes of a provincial board are those of the count, the most first; who came later has none')
def _():
    for u, (elected, _) in councils().items():
        for winners, (name, seats) in zip(elected, provinces.get(u, {}).get('co', [])):
            count = {int(w.split()[-1]): w for w in winners}; mine = [told(c)['v'] for c in seats if 'v' in told(c)]
            if mine != sorted(set(mine) & set(count), reverse=True): yield places[u]['n'], name[0], mine, 'but the count says', list(count)
            for c in seats:
                if not any(like(c[0] + ' ' + told(c).get('b', ''), count.get(told(c).get('v'), ''))) and 'd' not in told(c): yield places[u]['n'], c[0], 'has the votes of', count.get(told(c).get('v'))


@rule('45 · one name is one person: no two names run into one')
def _():
    two = re.compile(r'\b[A-ZÑ]\. [^\W\d_][\w\'’-]{2,}(?: (?:Jr\.|Sr\.|II|III|IV))? (?:[^\W\d_][\w\'’-]{2,} )+[A-ZÑ]\. [^\W\d_]{3}')
    for u, t in places.items():
        for s in [n for k in 'mv' if k in t for n in [t[k].get('n', '')] + [p for h in t[k].get('h', []) for p in h[1].split(' / ')]] + [c[0] for c in council(t)]:
            if two.search(s): yield t['n'], s


@rule('33 · every captain belongs to a village on the map, with a date and a source')
def _():
    for u, c in DB['captains'].items():
        known = {b[1] for b in load('bgy/' + u)['bgy'][u]['b']}
        for v in set(c['cap']) | set(c.get('at', {})) | set(c['note']):
            if v not in known or v not in c['cap']: yield places[u]['n'], v, 'no such village'
        for v, x in {'': dict(c, url=c['src'][1]), **c.get('at', {})}.items():
            if not re.match(r'20\d\d-\d\d$', x['as']) or not x['url'].startswith('https://'): yield places[u]['n'], v, x


# ------------------------------------------------------------------ texts
@rule('11, 12, 17, 18, 20, 23 · no text carries code, a wiki tag, a broken character or an unfinished bracket')
def _():
    bad = re.compile(r'<|\{\{|\}\}|\[\[|\]\]|&\w+;|&#|\bcite (web|news)|\befn\b|\||falsefalse|(Public domain){2}|\ufffd|[\u0600-\u06ff\u0e00-\u0e7f]|\(\s*\)|\s{2}|^\s|\s$|\b\w+\.\|')
    for k, d in DB.items():
        if k == 'picture': continue
        for at, s in strings(d):
            if s.startswith('http'):
                if re.search(r'[\s<>"]', s): yield k + at, s
            elif bad.search(s) or s.count('(') != s.count(')'): yield k + at, s[:90]


@rule('11, 12, 17, 18, 41 · names are names: letters only, no remark in brackets')
def _():
    ok = re.compile(r"^[A-Za-zÀ-ÿŁłŞşĞğİı’'ʻ.,\- “”\"]+$")
    for at, s in [(i, p['n']) for i, p in people.items()] + [((u, k), x['n']) for u, k, x in holders() if 'n' in x]:
        if s != 'F4 Fornoles' and (not ok.match(s) or len(s) > 60): yield at, s                     # that one is on the ballot
    odd = re.compile(r' [.,]|,,|\b(jr|sr|JR|SR|Ii|Iii)\b|^[a-z]|\.[a-z]|(?<![A-Z])[A-Z]{4,}[a-z]|\b(?!ASEAN)[A-Z]{5,}\b|(?<![\w\'’])(?!Mr|Dr|Jr|Sr|Ng|Mc|St)[B-DF-HJ-NP-TV-XZ][b-df-hj-np-tv-xz](?![\w.\'’])')     # badly spelled; initials such as JP in small letters
    for u, x in towns.items():                    # “Nonoy Rey Lakas Sto. Domingo”: the party slipped into the name
        for c in council(x):
            if not c[1] and {w.upper() for w in c[0].split()[1:-1] if len(w) > 2} & set(DB['parties']): yield u, c
    for u, x in places.items():
        for s in [x[k][a] for k in 'mv' for a in 'nb' if a in x.get(k, {})] + [h[1] for k in 'mv' for h in x.get(k, {}).get('h', [])] + [c[0] for c in council(x)] + x.get('cx', []):
            if odd.search(s): yield u, s
    for u, k, x in holders():                     # two people shared a term, or somebody stood in
        for h in x.get('h', []):
            if not all(ok.match(n) for n in re.sub(r' \(acting\)$', '', h[1]).split(' / ')): yield u, k, h


@rule('19 · descriptions of family members are whole sentences, not cut pieces')
def _():
    for f in families:
        for m in f['m']:
            for s in m[3:5]:
                if s and (re.match(r'[\s;,.)–-]|s ;', s) or re.search(r'[;,(–-]$| ;|;;|,,', s)): yield f['id'], m[1], s[:80]


@rule('7 · every Chinese city name ends in 市, and nothing English is written in Chinese')
def _():
    for u, t in towns.items():
        if t.get('ct') and t.get('z') and not t['z'].endswith('市'): yield u, t['z']
    for i, p in people.items():
        for k in ('n', 'f', 'bp', 'ps'):
            if re.search('[\u4e00-\u9fff]', str(p.get(k, ''))): yield i, k, p[k]


# ------------------------------------------------------------------ portraits
@rule('13, 15 · every portrait has its two files and a credit, and belongs to one person')
def _():
    used = collections.defaultdict(list)
    for i, p in people.items():
        if 'i' not in p: continue
        used[p['i']].append(i)
        for d in ('', 's/'):
            if not os.path.exists(ROOT + 'img/%s%s.webp' % (d, p['i'])): yield i, 'no file', d + p['i']
        if p['i'] not in DB['credits']: yield i, 'no credit'
    for u, t in towns.items():                    # and every councillor's
        for c in council(t):
            if 'i' in told(c): used[told(c)['i']].append((t['n'], c[0]))
    for k in ('offices', 'captains'):
        for at, v in strings(DB[k]):
            if at.endswith('/im'): used[v].append(at)
    for k, v in used.items():
        if len(v) > 1: yield k, v
        if k not in DB['credits'] or not os.path.exists(ROOT + 'img/s/%s.webp' % k): yield k, v, 'no credit or file'
    for k in set(DB['credits']) - set(used): yield k, 'credit for a photo nobody uses'
    for d in ('img', 'img/s'):
        for k in {f[:-5] for f in os.listdir(ROOT + d) if f.endswith('.webp')} - set(used): yield d, k, 'a photo nobody uses'
    for i in set(load('faces')['faces']) ^ {x['id'] for _, k, x in holders() if k == 'm' and 'i' in people.get(x.get('id'), {})}: yield i, 'portrait on the map'


@rule('13, 22 · the photo is of the person: its file name says so, or somebody looked at it')
def _():
    seen = set(open(ROOT + 'tests/reviewed.txt', encoding='utf-8').read().split())
    for i, p in people.items():
        if 'i' not in p or i in seen or p['i'] not in DB['credits']: continue
        file = urllib.parse.unquote(DB['credits'][p['i']][2].split('File:')[-1]); name = set(fold(re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', file)))
        if not (words(p['n']) | words(p.get('f', '')) | set(fold(i))) & name and not any(w in ''.join(name) for w in words(p['n']) if len(w) > 3): yield i, file
        if re.search(r'statue|monument|memorial|grave|tomb|\bbust\b|marker', ' '.join(name)): yield i, 'not a portrait', ' '.join(name)


# ------------------------------------------------------------------ the map, the family picture, the build
@rule('map · every town and province has a shape, and every shape has a name')
def _():
    g = load('geo')['geo']
    for a, d in (('p', provinces), ('l', towns)):
        for u in set(g[a]) ^ set(d): yield a, u
    for u in DB['picture']:
        if u not in provinces: yield u
    for u in set(provinces) - set(DB['picture']): yield 'not in the first picture', u


@rule('7 · in the family picture no circle touches another')
def _():
    r = lambda f: 9 + 2.6 * max(0, f.get('s', 0)) ** .5
    F = load('fam')['fam']; n = [(f['id'], f['x'], f['y'], r(f)) for f in F['f'] if f.get('x') is not None] + [(g['id'], g['x'], g['y'], 21) for g in F['g']]
    for i, a in enumerate(n):
        for b in n[:i]:
            if (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2 < (a[3] + b[3]) ** 2: yield a[0], b[0]


@rule('16 · every real province has a governor, a board and a representative; every town a mayor')
def _():
    for u, v in provinces.items():
        if 'np' not in v and not (v.get('m') and v.get('v')): yield v['n'], 'no governor'
        if 'np' not in v and not council(v): yield v['n'], 'no board'
    for u, t in towns.items():
        if not t.get('m') and t['n'] != 'Kalayaan': yield t['n'], 'no mayor'


def tree(d): return {os.path.relpath(os.path.join(a, f), d): hashlib.md5(open(os.path.join(a, f), 'rb').read()).hexdigest() for a, _, fs in os.walk(d) for f in fs if not f.endswith('.webp')}


def workshop():
    d = tempfile.mkdtemp() + '/'
    for k in ('db', 'src'): shutil.copytree(ROOT + k, d + k)
    shutil.copy(ROOT + 'build.py', d)
    os.symlink(os.path.realpath(ROOT + 'vendor'), d + 'vendor'); os.makedirs(d + 'img/s')
    for k in ('img/', 'img/s/'): [os.symlink(os.path.realpath(ROOT + k + f), d + k + f) for f in os.listdir(ROOT + k) if f != 's']
    os.makedirs(d + 'data/d')
    for f in ('faces', 'geo'): shutil.copy(ROOT + 'data/%s.js' % f, d + 'data')
    return d, lambda: subprocess.run([sys.executable, 'build.py'], cwd=d, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode


@rule('8 · building again gives exactly the published files and touches nothing else')
def _():
    d, build = workshop(); before = tree(d + 'src'), tree(d + 'db'), sorted(os.listdir(d + 'img'))
    if build(): yield 'build failed'
    for f in tree(d + 'data'):
        if open(d + 'data/' + f, 'rb').read() != open(ROOT + 'data/' + f, 'rb').read(): yield 'differs', f
    for f in ('index.html', 'sw.js'):
        if open(d + f, 'rb').read() != open(ROOT + f, 'rb').read(): yield 'differs', f
    if before != (tree(d + 'src'), tree(d + 'db'), sorted(os.listdir(d + 'img'))): yield 'input was changed'
    shutil.rmtree(d)


@rule('16 · when any input is missing or cut off, the build stops and leaves the site as it was')
def _():
    d, build = workshop(); build(); good = tree(d)
    for f in sorted(os.listdir(d + 'db')) + ['../src/app.js', '../src/style.css', '../src/text.txt']:
        p = d + 'db/' + f; text = open(p, encoding='utf-8').read(); os.remove(p)
        for what in ('missing', 'cut off'):
            if what == 'cut off':
                if f.startswith('..'): continue
                open(p, 'w', encoding='utf-8').write(text[:random.Random(f).randrange(len(text) - 3)])
            if not build(): yield f, what, 'but the build went on'
            if {k: v for k, v in tree(d).items() if k[:2] not in ('db', 'sr')} != {k: v for k, v in good.items() if k[:2] not in ('db', 'sr')}: yield f, what, 'and the site was changed'
        open(p, 'w', encoding='utf-8').write(text)
    shutil.rmtree(d)

