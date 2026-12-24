# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
# reads an episode file (.grim) and turns it into scenes made of plain items; every mistake is reported with its line number
import re, difflib
from core import places as _P
PLACES = ('well', 'house', 'room', 'lane') + tuple(_P.ABOUT)
LIGHTS = ('day', 'dawn', 'dusk', 'night')
MARKS = {
 'well':  ['rim.s','rim.se','rim.sw','rim.n','rim.ne','rim.nw','near.s','near.e','near.w','near.n','path','far','crowd1','crowd2','crowd3','crowd4','out','deep'],
 'lane':  ['a','b','c','d','mid','far','tree','crowd1','crowd2','crowd3','crowd4'],
 'house': ['door','in','step','yard.l','yard.r','yard.c','out','far','crowd1','crowd2','crowd3','crowd4'],
 'room':  ['bed.a','bed.b','lie.a','lie.b','floor.a','floor.b','floor.c','door','window','mid','stove'],
}
MARKS.update({p: list(_P.MARK[p]) for p in _P.ABOUT})
POSES = ('stand','sit','lie','kneel','lean')
DOES  = ('none','hold','reach','hug','pull','eat','cover','point','give','carry','lantern','pot','tie')
SMALL = ('lota','cup','doll','photo','letter','key','book','torch','phone','knife','mirror','bell','matchbox','candle','toy_horse')     # what a hand can carry
BIG = ('chair','stool','table','cradle','swing','mirror_stand','clock','tv','fan','radio','bicycle','cupboard','suitcase','signboard')     # what stands in a scene: + chair x,y,turn
ITEMS = ('roti','scarf','lantern','pot','thali') + SMALL
LOOKS = ('camera','well','bucket','down','up','floor','ahead','away','lamp','house','sky')
FACES = ('calm','fear','sad','smile','laugh','surprise','worry','asleep','cry','empty','anger','numb')
FRAMES = ('wide','two','mid','close','eyes','over','hands','feet','back','low','top','insert','pov','well','up')
MOVES = ('still','push','pull','left','right','rise','drop','shake')
INSERTS = ('bucket','rope','door','water','lamp','wheel','sky','floor','window') + tuple(sorted({k for v in _P.THINGS.values() for k in v}))
EVENTS = {'bucket': ('up','rim','down','deep','swing','tug'), 'door': ('open','close','ajar'), 'lamp': ('on','off','low','flicker'), 'wet': ('on','off')}
SOUNDS = ('step','steps','creak','door','bucket','rope','drip','splash','wind','thud','knock','silence','drone')
FLAGS = ('vo','far','well','below','echo','close','quiet','loud')

class Bad(Exception): pass
def near(w, opts):
    m = difflib.get_close_matches(w, opts, 1, .5)
    return f' Did you mean "{m[0]}"?' if m else ' Allowed: ' + ', '.join(opts)
def states(words, n, place, cast, err):
    """bed.a sit fear look=maa do=hold:roti > (walk there)   ->  a change to the state of one person"""
    s = {}; w = list(words)
    if w and w[0] == '>': s['go'] = 1; w.pop(0)
    for x in w:
        if x == '>': s['go'] = 1; continue
        if '=' in x:
            k, v = x.split('=', 1)
            if k not in ('look','do','at','to','speed','in','scarf'): err(n, f'unknown setting "{k}="; allowed: look= do= at= to= speed= in= scarf='); continue
            if k == 'do':
                a = v.split(':')[0]
                if a not in DOES: err(n, f'unknown action "{a}".' + near(a, DOES)); continue
            if k in ('to',) and v not in cast: err(n, f'unknown person "{v}".' + near(v, list(cast)))
            if k == 'at':
                try: v = [float(z) for z in v.split(',')]; assert len(v) in (2, 3)
                except Exception: err(n, 'at= needs x,y or x,y,yaw'); continue
            if k == 'look' and v not in cast and v not in MARKS[place] and v not in LOOKS: err(n, f'unknown look "{v}".' + near(v, list(cast) + list(LOOKS) + MARKS[place])); continue
            if k == 'scarf' and v not in cast and v not in ('bed', 'off'): err(n, 'scarf= needs a person, bed or off'); continue
            if k in ('speed','in'): v = float(v)
            s[k] = v
        elif x in MARKS[place]: s['mark'] = x
        elif x in POSES: s['pose'] = x
        elif x in FACES: s['face'] = x
        elif x == 'off': s['off'] = 1
        elif re.fullmatch(r'(\w+)([+-]\d+)?', x) and x.split('+')[0].split('-')[0] in FACES: s['face'] = x
        else: err(n, f'unknown word "{x}".' + near(x, MARKS[place] + list(POSES) + list(FACES)))
    return s
def read(path):
    E = []; err = lambda n, m: E.append(f'line {n}: {m}')
    head = dict(title='', part='', lang='hi'); cast = {}; scenes = []; sc = None
    for n, raw in enumerate(open(path, encoding='utf-8-sig').read().splitlines(), 1):
        l = raw.strip()
        if not l or l.startswith('#'): continue
        if l.startswith('=='):
            w = l.strip('= ').split(); p = w[0] if w else ''; li = w[1] if len(w) > 1 else 'day'
            if p not in PLACES: err(n, f'unknown place "{p}".' + near(p, PLACES)); p = 'well'
            if li not in LIGHTS: err(n, f'unknown light "{li}".' + near(li, LIGHTS)); li = 'day'
            sc = dict(n=n, place=p, light=li, items=[], note=' '.join(w[2:])); scenes.append(sc); continue
        if sc is None:
            m = re.match(r'(\w+)(?:\s+(\w+))?\s*:\s*(.*)', l)
            if not m: err(n, 'expected "key: value" before the first scene'); continue
            k, a, v = m.groups()
            if k == 'cast' and a:
                o, _, d = v.partition('|'); c = dict(desc=d.strip())
                for x in o.split():
                    if '=' not in x: err(n, f'cast setting "{x}" needs name=value'); continue
                    q, z = x.split('=', 1); c[q] = z
                if 'voice' not in c and 'model' not in c: err(n, f'{a}: needs voice= or model=')
                cast[a.lower()] = c
            elif k in head or k in ('teaser','next','card'): head[k] = v.strip()
            else: err(n, f'unknown header "{k}"')
            continue
        P = sc['place']; I = sc['items']
        if l[0] == '@':
            w = l[1:].split(); who = w[0].lower() if w else ''
            if who not in cast or 'model' not in cast[who]: err(n, f'"{who}" has no model in the cast'); continue
            I.append(dict(k='state', n=n, who=who, s=states(w[1:], n, P, cast, err)))
        elif l[0] == '[':
            w = l.strip('[] ').split(); f = w[0] if w else ''
            if f not in FRAMES: err(n, f'unknown shot "{f}".' + near(f, FRAMES)); continue
            sh = dict(k='shot', n=n, f=f, who=[], move='', sec=None, thing='', side=0)
            for x in w[1:]:
                if x in MOVES: sh['move'] = x
                elif x.lower() in cast: sh['who'].append(x.lower())
                elif x in INSERTS: sh['thing'] = x
                elif x in ('slow','hard'): sh['speed'] = x
                elif re.fullmatch(r'[\d.]+', x): sh['sec'] = float(x)
                elif x in ('flip',): sh['side'] = 1
                elif re.fullmatch(r'v\d', x): sh['v'] = int(x[1])
                else: err(n, f'unknown word "{x}" in the shot.' + near(x, list(MOVES) + list(INSERTS) + [c for c in cast if 'model' in cast[c]]))
            need = {'two': 2, 'mid': 1, 'close': 1, 'eyes': 1, 'over': 2, 'hands': 1, 'feet': 1, 'back': 1, 'low': 1, 'pov': 1}.get(f, 0)
            if len(sh['who']) < need: err(n, f'[{f}] needs {need} name(s)')
            if f == 'insert' and not sh['thing']: err(n, '[insert] needs one of ' + ', '.join(INSERTS))
            I.append(sh)
        elif l[0] == '+':      # a thing that stands in this scene:  + chair mid 40     + stool .6,-1.2 90
            w = l[1:].split(); at = None
            if len(w) > 1: at = _P.MARK[P][w[1]][:2] if w[1] in MARKS[P] else tuple(float(x) for x in w[1].split(',')) if re.fullmatch(r'-?[\d.]+,-?[\d.]+', w[1]) else None
            if not w or w[0] not in BIG + SMALL: err(n, f'unknown thing "{w[0] if w else ""}".' + near(w[0] if w else '', BIG + SMALL)); continue
            if not at: err(n, 'say where it stands: a spot or x,y, then the turn in degrees, for example  + chair mid 40'); continue
            sc.setdefault('props', []).append((w[0], *at, float(w[2]) if len(w) > 2 else 0.0))
        elif l[0] == '~':
            try: I.append(dict(k='wait', n=n, sec=float(l[1:].split()[0])))
            except Exception: err(n, '"~" needs seconds, for example "~ 1.5"')
        elif l[0] == '*':
            w = l[1:].split()
            if len(w) < 2 or w[0] not in EVENTS or w[1] not in EVENTS[w[0]]: err(n, 'event must be one of ' + '; '.join(f'{a} {"|".join(b)}' for a, b in EVENTS.items())); continue
            I.append(dict(k='event', n=n, thing=w[0], to=w[1], sec=float(w[2]) if len(w) > 2 else 0))
        elif l[0] == '!':
            w = l[1:].split()
            if not w or w[0] not in SOUNDS: err(n, f'unknown sound "{w[0] if w else ""}".' + near(w[0] if w else '', SOUNDS)); continue
            I.append(dict(k='sound', n=n, name=w[0], vol=float(w[1]) if len(w) > 1 else 0))
        else:
            m = re.match(r'([A-Za-z_]+)((?:\s+[a-z]+)*)\s*(?:\(([^)]*)\))?\s*:\s*(.+)$', l)
            if not m: err(n, 'not understood. A line of speech looks like:  MEERA vo (whispered): हिन्दी | roman'); continue
            who, fl, st, tx = m.groups(); who = who.lower(); fl = fl.split()
            if who not in cast or 'voice' not in cast[who]: err(n, f'"{who}" has no voice in the cast'); continue
            for f in fl:
                if f not in FLAGS: err(n, f'unknown flag "{f}".' + near(f, FLAGS))
            a, bar, b = tx.partition('|')
            if not bar or not b.strip(): err(n, 'speech needs both scripts:  हिन्दी | roman'); continue
            I.append(dict(k='line', n=n, who=who, flags=fl, style=(st or '').strip(), hi=a.strip(), ro=b.strip()))
    for k in ('title',):
        if not head[k]: E.append(f'header "{k}:" is missing')
    if not scenes: E.append('there is no scene ("== well night")')
    for s in scenes:
        if not any(i['k'] in ('line','wait') for i in s['items']): err(s['n'], 'the scene has no speech and no "~" pause, so it has no length')
    return dict(head=head, cast=cast, scenes=scenes), E
# --- story check: the rules that keep a viewer watching
QUESTION = re.compile(r'\?')
def story(ep, times=None, total=None):
    W = []; L = [(s, i) for s in ep['scenes'] for i in s['items'] if i['k'] == 'line']
    words = [len(i['ro'].split()) for _, i in L]; long = [(i['n'], len(i['ro'].split())) for _, i in L if len(i['ro'].split()) > 14]
    if long: W.append('lines over 14 words (split them): ' + ', '.join(f'line {a} ({b})' for a, b in long[:8]))
    if L and sum(words) / len(words) > 8.5: W.append(f'average line is {sum(words)/len(words):.1f} words; aim for 3 to 8')
    vo = sum(1 for _, i in L if 'vo' in i['flags'])
    if L and vo / len(L) > .5: W.append(f'{100*vo//len(L)} % of the lines are narration; keep it under half and let people talk to each other')
    est = total or sum(w / 2.6 + .9 for w in words) + sum(i['sec'] for s in ep['scenes'] for i in s['items'] if i['k'] == 'wait')
    if est < 480: W.append(f'length is about {est/60:.1f} minutes; an episode needs at least 8')
    first = [i for s in ep['scenes'][:1] for i in s['items']][:9]
    if not any(i['k'] == 'line' for i in first[:6]): W.append('nobody speaks near the start; the impossible fact must land in the first 8 seconds')
    if not ep['head'].get('next'): W.append('header "next:" (the question that pulls people to the next episode) is missing')
    g = 0; worst = (0, 0)
    for s, i in L:
        g = 0 if ('?' in i['ro'] or '...' in i['ro']) else g + 1
        if g > worst[0]: worst = (g, i['n'])
    if worst[0] > 9: W.append(f'{worst[0]} lines in a row near line {worst[1]} open no question; add a turn every 30 to 60 seconds')
    return W, est
