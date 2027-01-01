#!/usr/bin/env python3
"""Turns db/*.json and src/* into the website: index.html, sw.js and data/. Needs nothing but Python. usage: python3 build.py"""
import hashlib, json, os, re
ROOT = os.path.dirname(os.path.abspath(__file__)) + '/'
read = lambda p: open(ROOT + p, encoding='utf-8').read()
DB = {f: json.loads(read('db/%s.json' % f)) for f in 'people towns provinces districts national regions offices captains families groups parties credits picture'.split()}
BEGIN, END = '2025-06-30', '2028-06-30'          # the current term
RANK = dict(PRES=9, VP=8, SEN=6.3, CAB=6.2, SC=6.1, GOV=5, REP=4.2, AGY=4.1, VG=3, MAY=2, VM=1)
dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
only = lambda o, *keys: {k: o[k] for k in keys if k in o}
words = lambda s: {w for w in re.findall(r'\w+', s.lower()) if len(w) > 2}


def posts(people, towns, provinces, districts, nat):
    """every post is written down once, where it belongs; here each person gets the list of their posts
    as [kind, place, since, until, English title, Chinese title, remark]"""
    def add(who, *post):
        while post[-1] in (None, 0): post = post[:-1]
        people[who].setdefault('c', []).append(post)
    for (who, since), kind, en, zh in zip(nat['top'].items(), ('PRES', 'VP'), ('President', 'Vice President'), ('总统', '副总统')):
        add(who, kind, None, since, END, en + ' of the Philippines', '菲律宾' + zh)
    for who, _, _, end, _, lead, since, remark in nat['senate']:
        if not who: continue
        add(who, 'SEN', None, BEGIN if end == 2031 else '2022-06-30', '%d-06-30' % end, 'Senator', '参议员', remark)
        if lead: add(who, 'SENL', None, since, None, *lead)
    for k, x in districts.items():
        if 'p' in x: add(x['p'], 'REP', k, x.get('s', BEGIN), END, x['n'] + (' District' if re.search(r' \d+..$', x['n']) else '') + ' Representative', '众议员（%s）' % x['z'])
    for who, party, _ in nat['partylist']: add(who, 'REP', None, BEGIN, END, party + ' Party-list Representative', '政党名单众议员（%s）' % party)
    for who, en, zh in nat['house']: add(who, 'REPL', None, None, None, en, zh)
    for who, en, zh, since in nat['cabinet']: add(who, 'CAB', None, since, None, en, zh)
    for who, en, zh, since, _, remark in nat['agencies']: add(who, 'AGY', None, since, None, en, zh, remark)
    for who, en, since, until, _ in filter(lambda r: r[0], nat['court']):
        add(who, 'SC', None, since, until, en + ' of the Supreme Court', '首席大法官' if en[0] == 'C' else '最高法院%s大法官' % ('资深' if en[0] == 'S' else ''))
    for places, kinds in ((provinces, ('GOV', 'VG')), (towns, ('MAY', 'VM'))):
        for k, v in places.items():
            for a, kind in zip('mv', kinds):
                if 'id' in v.get(a, {}): add(v[a]['id'], kind, int(k), v[a].get('s', BEGIN), END)


def site():
    people, towns, provinces, nat = DB['people'], DB['towns'], DB['provinces'], DB['national']
    posts(people, towns, provinces, DB['districts'], nat)
    for p in people.values():                     # a portrait that is not there is shown as initials
        if 'i' in p and not all(os.path.exists(ROOT + 'img/%s%s.webp' % (d, p['i'])) for d in ('', 's/')): del p['i']
    for k, x in DB['districts'].items():
        for u in x['lg']: towns[str(u)].setdefault('ds', []).append(k)
    for k, v in provinces.items():
        mine = [u for u in towns.values() if u['p'] == int(k)]
        v.update(pop=sum(u['pop'] for u in mine), ds=sorted({x for u in mine for x in u.get('ds', [])}))
    for k, r in DB['regions'].items(): r['p'] = [int(p) for p, v in provinces.items() if v['r'] == int(k)]
    for f in DB['families']['f']:
        held = []
        for m in f['m']:
            if m[2]:
                people[m[2]].setdefault('fm', []).append(f['id'])
                held += [[m[2], c[0], c[1] if len(c) > 1 else None] for c in people[m[2]].get('c', []) if c[0] in RANK]
            elif len(m) > 5:                      # no biography: count the post only while this person still holds it
                kind, place = m.pop()
                if len(words(m[1]) & words(towns[str(place)]['v' if kind == 'VM' else 'm']['n'])) > 1: held.append([m[1], kind, place])
        f['cur'] = sorted(held, key=lambda c: -RANK[c[1]])
        f['s'] = sum(int(RANK[c[1]]) for c in held)
    for g in DB['groups']['g']:
        for i in g['lead'] + [g[k] for k in ('fo',) if k in g]: people[i]['gp'] = g['id']
    for p in people.values():
        if 'fm' in p: p['fm'] = list(dict.fromkeys(p['fm']))
    nat['top'], nat['regions'] = list(nat['top']), [int(k) for k in DB['regions']]
    nat['home'] = [[i, people[i]['c'][0][0]] for i in nat['top']] + [[next(r[0] for r in nat['senate'] if r[5] and r[5][0] == 'Senate President'), 'SENL'], [nat['house'][0][0], 'REPL'], [nat['court'][0][0], 'SC']]
    seats, light, out = ('co', 'cx', 'cn', 'cs'), ('n', 'z', 'i', 'pa', 'c', 'fm', 'gp'), {}
    face = {i: only(p, *light) for i, p in people.items()}
    def post(x):                                  # with the words of the other names of this person, for the search
        main = people[x['id']]['n'] if 'id' in x else x['n']
        other = [w for w in dict.fromkeys(' '.join(x.get(a, '') for a in 'nbf').split()) if len(w.strip('.')) > 1 and w not in main]
        return dict(only(x, 'n', 'p', 'id', 't'), **({'a': ' '.join(other)} if other else {}))
    town = lambda u: dict(only(u, 'n', 'z', 'ct', 'pop', 'km', 'p', 'ds'), **{a: post(u[a]) for a in 'mv' if a in u})
    core = dict(reg=DB['regions'], prov={k: {a: b for a, b in v.items() if a not in seats} for k, v in provinces.items()}, dist=DB['districts'], nat=nat, off=DB['offices'],
                cap=DB['captains'], party=DB['parties'], lgu={k: town(u) for k, u in towns.items()}, people=face)
    first = dict(reg=core['reg'], nat=only(nat, 'home', 'regions'), party=DB['parties'], lgu={'401028000': core['lgu']['401028000']}, people={i: face[i] for i in [h[0] for h in nat['home']] + [towns['401028000']['m']['id']]})
    out['core'], out['cred'], out['fam'] = core, {'cred': DB['credits']}, {'fam': dict(DB['families'], **DB['groups'])}
    out['bio'] = {'people': {i: {k: v for k, v in p.items() if k not in light} for i, p in people.items()}}
    for k, v in provinces.items():
        out['d/' + k] = dict(prov={k: only(v, *seats)}, lgu={i: dict({a: {x: y for x, y in u[a].items() if x not in ('n', 'p', 'id', 't')} for a in 'mv' if a in u}, **only(u, *seats)) for i, u in towns.items() if u['p'] == int(k)})
    files = {'data/%s.js' % k: 'PHG.got(%s,%s)' % (dump(k), dump(v)) for k, v in out.items()}
    color = lambda v: DB['parties'].get(v.get('m', {}).get('p'), [0, 0, '#a3aab5' if 'm' in v else '#b9bfc9'])[2]
    picture = ''.join('<path data-go="/%s" style="--c:%s" d="%s"/>' % ('r/%d' % provinces[k]['r'] if 'np' in provinces[k] else 'p/' + k, color(provinces[k]), d) for k, d in DB['picture'].items())
    text = {k: v.split(' | ') for k, v in (line.split(' = ', 1) for line in read('src/text.txt').splitlines())}
    page = read('src/index.html')
    for mark, text in (('/*style*/', read('src/style.css')), ('<!--picture-->', picture), ('/*text*/', dump(text)), ('/*first*/', dump(first)), ('/*code*/', read('src/app.js'))):
        assert mark in page; page = page.replace(mark, text, 1)
    files['index.html'] = page
    keep = ['./', 'src/map.js', 'src/graph.js', 'vendor/maplibre-gl.js'] + ['data/%s.js' % k for k in ('core', 'bio', 'geo', 'fam', 'faces', 'cred')]
    seen = ''.join(files.values()) + ''.join(read(k) for k in keep[1:] if k not in files)
    files['sw.js'] = read('src/sw.js').replace('VERSION', hashlib.md5(seen.encode()).hexdigest()[:10]).replace("'KEEP'", dump(keep))
    return files


if __name__ == '__main__':
    files = site()                                # everything is worked out before the first file is touched
    os.makedirs(ROOT + 'data/d', exist_ok=True)
    for path, text in files.items(): open(ROOT + path, 'w', encoding='utf-8').write(text)
    print(len(files), 'files,', sum(map(len, files.values())) // 1024, 'KB; page', len(files['index.html']) // 1024, 'KB')
