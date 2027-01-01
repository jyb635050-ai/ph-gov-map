#!/usr/bin/env python3
"""python3 tests/run.py [words]        every rule, or the rules that contain these words
python3 tests/run.py --bugs [words]  puts each old bug back, one at a time: its rule has to notice
Each run tries other random cases; SEED=… repeats a run. Needs Python 3 and Google Chrome."""
import json, os, random, sys, time, traceback
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bugs, data, web
WORKERS = max(2, (os.cpu_count() or 4) // 2)


def one(job):
    where, i, part, seed, bug = job
    """runs one part of one rule → (seconds, first failures)"""
    random.seed(seed * 1000 + part); t = time.time(); bad = []
    try:
        if bug is not None:
            b = bugs.BUGS[bug]
            if callable(b[2]): b[2](data)
            else: web.PATCH[:] = b[2:]
        text, f, *parts = (data if where == 'data' else web).RULES[i]
        every = {'every': 9} if bug is not None and text.startswith('every page') else {}
        for x in f(part, parts[0], **every) if parts and parts[0] > 1 else f():
            bad.append(' '.join(str(s) for s in (x if isinstance(x, (tuple, list)) else [x])))
            if len(bad) >= 40 or bug is not None: break
    except (Exception, SystemExit) as e: bad.append(('' if isinstance(e, AssertionError) else 'the test itself failed: ') + (str(e) or repr(e)) + ('' if isinstance(e, (AssertionError, SystemExit)) else traceback.format_exc()[-500:]))
    for p in web.OPEN: p.close()
    return where, i, bug, time.time() - t, bad


def main():
    args = sys.argv[1:]; back = '--bugs' in args; words = ' '.join(a for a in args if a != '--bugs'); seed = int(os.environ.get('SEED') or random.randrange(10 ** 6)); t = time.time(); jobs = []
    rules = [(w, i, r[0], r[2] if len(r) > 2 else 1) for w, m in (('data', data), ('web', web)) for i, r in enumerate(m.RULES)]
    for w, i, text, parts in rules:
        if not back and words in text: jobs += [(w, i, p, seed, None) for p in range(parts)]
    if back:
        for n, (name, guard, *_) in enumerate(bugs.BUGS):
            if words in name: w, i, _, parts = next(r for r in rules if guard in r[2]); jobs += [(w, i, p, seed, n) for p in range(min(parts, 2))]
    jobs.sort(key=lambda j: -rules[[r[:2] for r in rules].index(j[:2])][3])      # the long ones first
    found, left, slow, failed = {}, {}, {}, 0
    for j in jobs: left[j[:2] + j[4:]] = left.get(j[:2] + j[4:], 0) + 1
    print('seed', seed, '·', len(left), 'old bugs put back' if back else 'rules', flush=True)
    with Pool(WORKERS, maxtasksperchild=1) as pool:      # a fresh process for each job: one bug must not leak into the next
        for where, i, bug, sec, bad in pool.imap_unordered(one, jobs):
            k = (where, i, bug); found.setdefault(k, []).extend(bad); left[k] -= 1
            if left[k]: continue
            bad = found[k]; text = next(x[2] for x in rules if x[:2] == (where, i)); ok = bool(bad) and not bad[0].startswith(('the test itself', 'the bug no longer')) if back else not bad; failed += not ok; slow[text] = max(slow.get(text, 0), sec)
            print('ok  ' if ok else 'FAIL', (bugs.BUGS[bug][0] + '  →  ' + (bad[0][:130] if bad else 'nobody noticed')) if back else text, *([] if back else ['\n      ' + b[:260] for b in bad[:int(os.environ.get('SHOW', 8))]] + ['\n      … %d in all' % len(bad)] * (len(bad) > 8)), flush=True)
    if os.environ.get('TIMES'): print(*('%5.1f s  %s' % (s, k[:70]) for k, s in sorted(slow.items(), key=lambda x: -x[1])[:14]), sep='\n')
    print(('%d of %d old bugs were noticed' if back else '%d of %d rules hold') % (len(left) - failed, len(left)), '· %d s' % (time.time() - t)); sys.exit(failed > 0)


if __name__ == '__main__': main()
