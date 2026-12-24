# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
# the director: turns the timed script into shots. Written shots are kept; long gaps are covered automatically
import copy
from script import MARKS
REST = {'lie': 'lie', 'bed': 'sit', 'rim': 'lean'}
def pose_of(mark): return REST.get(mark.split('.')[0], 'stand')
def tracks(ep, s, cuts):
    """for each person of the scene: the full state at every change, with its second"""
    T = {}; cur = {}
    for i in s['items']:
        if i['k'] != 'state': continue
        w = i['who']; new = w not in cur or cur[w].get('off'); b = {} if new else copy.deepcopy(cur[w]); b.pop('go', None); d = i['s']
        if 'mark' in d or 'at' in d:
            b.pop('at', None); b.pop('mark', None); b.pop('to', None); b['do'] = b.get('do', 'none') if d.get('go') else 'none'
            if 'pose' not in d: b['pose'] = pose_of(d.get('mark', ''))
        b.update(d); b.setdefault('pose', 'stand'); b.setdefault('face', 'calm'); b.setdefault('do', 'none'); b.setdefault('look', ''); b['off'] = d.get('off', 0)
        if 'mark' not in b and 'at' not in b: b['mark'] = MARKS[s['place']][0]
        t = i['t']; snap = new or any(abs(t - c) < .08 for c in cuts); b['snap'] = 0 if d.get('go') else int(snap); cur[w] = b
        L = T.setdefault(w, [])
        if L and abs(L[-1][0] - t) < .01: L[-1] = [t, copy.deepcopy(b)]
        else: L.append([t, copy.deepcopy(b)])
    return T
def there(T, t): return [w for w, L in T.items() if any(a <= t + .06 for a, _ in L) and not [b for a, b in L if a <= t + .06][-1]['off']]
def cover(s, T, a, b, first, last):
    """shots for a stretch nobody directed: opens wide, then goes to whoever speaks, never longer than 7 s"""
    L = [i for i in s['items'] if i['k'] == 'line' and a - .01 <= i['t'] < b]; cutp = [a]
    for i in L[1:]:
        if i['t'] - cutp[-1] > 3.2: cutp.append(round(i['t'] - .25, 2))
    q = []
    for x, y in zip(cutp, cutp[1:] + [b]):
        n = max(1, round((y - x) / 6.2)); q += [round(x + (y - x) * j / n, 2) for j in range(n)]
    out = []; F = last
    for n, x in enumerate(q):
        P = there(T, x); sp = [i for i in L if i['t'] <= x + 1.2 and i['off'] > x - .1]; sp = sp[-1]['who'] if sp and 'vo' not in sp[-1]['flags'] and sp[-1]['who'] in P else None
        if not P: f = dict(f='insert', who=[], thing='bucket' if s['place'] == 'well' else 'door') if n % 2 else dict(f='wide', who=[])
        elif first and n == 0: f = dict(f='wide', who=[])
        else:
            w = sp or P[(n + len(out)) % len(P)]; o = [p for p in P if p != w]
            opts = (['close', 'over', 'mid', 'eyes'] if o else ['mid', 'close', 'low', 'eyes']) if sp else ['close', 'mid', 'hands', 'two', 'back'] if o else ['close', 'mid', 'back', 'hands']
            k = next((z for z in opts[n % len(opts):] + opts if z != F and not (z in ('two', 'over') and not o)), 'mid'); f = dict(f=k, who=[w] + ([o[0]] if k in ('two', 'over') else []))
            if k == 'over': f['who'] = [o[0], w]
        out.append(dict(t=x, auto=1, move='', side=0, thing='', sec=None) | f); F = f['f']
    return out
def build(ep):
    S = []; fps = 24; last = ''
    for si, s in enumerate(ep['scenes']):
        a0, b0 = s['t0'], ep['scenes'][si+1]['t0'] if si + 1 < len(ep['scenes']) else s['t1']
        W = [dict(i, auto=0) for i in s['items'] if i['k'] == 'shot']; cuts = [w['t'] for w in W]; T = tracks(ep, s, [a0] + cuts); H = []
        if not W or W[0]['t'] - a0 > .7: H += cover(s, T, a0, W[0]['t'] if W else b0, 1, last)
        elif W: W[0]['t'] = a0
        for n, w in enumerate(W):
            e = W[n+1]['t'] if n + 1 < len(W) else b0
            if w.get('sec') and w['t'] + w['sec'] < e - 1.4: H.append(w); H += cover(s, T, round(w['t'] + w['sec'], 2), e, 0, w['f'])
            elif e - w['t'] > 11 and not w.get('sec') and w.get('speed') != 'slow': H.append(w); H += cover(s, T, round(w['t'] + 6, 2), e, 0, w['f'])
            else: H.append(w)
        H = [h for n, h in enumerate(H) if n + 1 == len(H) or H[n+1]['t'] - h['t'] > .5]; T = tracks(ep, s, [h['t'] for h in H]); last = H[-1]['f']
        talk = [dict(who=i['who'], on=i['on'], off=i['off'], ro=i['ro'], mute='vo' in i['flags']) for i in s['items'] if i['k'] == 'line']
        ev = [[i['t'], i['thing'], i['to'], i['sec']] for i in s['items'] if i['k'] == 'event']
        for n, h in enumerate(H):
            t1 = H[n+1]['t'] if n + 1 < len(H) else b0; f0, f1 = round(h['t'] * fps), round(t1 * fps)
            S.append(dict(id=f'{len(S)+1:03d}', scene=si + 1, line=h.get('n', s['n']), place=s['place'], light=s['light'], f0=f0, f1=f1, f=h['f'], who=h['who'], move=h.get('move', ''), thing=h.get('thing', ''), side=h.get('side', 0), v=h.get('v'), speed=h.get('speed', ''), auto=h['auto'], people=T, events=ev, talk=talk, scene_t0=a0, props=s.get('props', []),
              cast={w: {k: v for k, v in ep['cast'][w].items() if k in ('model', 'tint')} for w in T}))
    return S
def notes(S):
    W = []; run = 0
    for a, b in zip(S, S[1:]):
        if a['scene'] == b['scene'] and a['f'] == b['f'] and a['who'] == b['who'] and not a['auto'] and not b['auto']: W.append(f"shots {a['id']} and {b['id']} are the same picture; change one (line {b['line']})")
    for a in S:
        d = (a['f1'] - a['f0']) / 24
        if d < 1: W.append(f"shot {a['id']} lasts only {d:.1f} s (line {a['line']})")
        T = a['people']; t = a['f0'] / 24; P = there(T, t + .1)
        for w in a['who']:
            if w not in P: W.append(f"shot {a['id']} looks at {w}, but {w} is not in the scene yet; add \"@ {w} ...\" before line {a['line']}")
    return W
