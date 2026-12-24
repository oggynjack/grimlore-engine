# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
"""one shot, built from the plan: who is where, what they do, and a camera that frames itself.
Everything is a function of time, so any frame can be asked for on its own."""
import math, random
from .vec import V, Q, X, about, euler, ease, wrap, yaw_to, noise
from .body import Body, FACE, SIDES, mixf
from .places import MARK, FLOOR, MARKZ, BOX, WIDE, FRONT, INDOOR, LAMP, SEAT, THINGS
from . import solid
UP = V((0, 0, 1)); FAR = V((0, 0, -60)); rad = math.radians
def ahead(yaw): return V((math.sin(rad(yaw)), -math.cos(rad(yaw)), 0))
def spin(v, a): return about('Z', a) @ v
def mean(L): return sum(L, V())/len(L)
class Shot:
    def __init__(s, d, lips):
        s.d = d; s.t0 = d['f0']/24; s.t1 = d['f1']/24; s.N = d['f1']-d['f0']; s.place = d['place']; s.set = 'well' if s.place == 'lane' else s.place; s.walls = solid.place(s.set); s.inside = s.set in INDOOR; s.T = d['people']; s.C = {}
        for w, L in s.T.items():
            if any(not st['off'] and t < s.t1 and (i+1 == len(L) or L[i+1][0] > s.t0) for i, (t, st) in enumerate(L)): c = d['cast'][w]; s.C[w] = Body(w, c['model'], c.get('tint'))
        s.talk = [dict(l, lip=(lips.get(l.get('key')) or [{'jawOpen': .06+.06*abs(math.sin(i*.9))} for i in range(90)]) if not l['mute'] and l['who'] in s.C and l['off'] > s.t0 and l['on'] < s.t1 else []) for l in d['talk']]
        s.ready = False; s.dh = {}; s.aimpt = None; s.items(); s.solve()
    # ---- where and what
    def seg(s, w, T): return max([k for k, (t, _) in enumerate(s.T[w]) if t <= T+1e-3] or [0])
    def spot(s, w, st):
        """x, y, z, yaw of a state"""
        z = FLOOR[s.place]
        if 'at' in st: a = st['at']; x, y = a[0], a[1]; yaw = a[2] if len(a) > 2 else yaw_to((x, y), (0, 0))
        else: x, y, q = MARK[s.place][st['mark']]; yaw = yaw_to((x, y), q); z = MARKZ.get((s.place, st['mark']), z)
        if st.get('mark') == 'deep': yaw = yaw_to((x, y), (.3, -1.4))
        if st.get('to') and st['to'] in s.T and st['pose'] != 'lie':
            q = s.T[st['to']][s.seg(st['to'], s.t0)][1]
            if 'mark' in q or 'at' in q: yaw = yaw_to((x, y), s.spot(st['to'], {k: v for k, v in q.items() if k != 'to'})[:2])
        if s.d['f'] == 'up' and st['pose'] == 'lean': kid = s.C[w].k < .95; u = 1-(.44 if kid else .30)/math.hypot(x, y); x *= u; y *= u; z += .10 if kid else 0
        return x, y, z, yaw
    def root(s, w, T):
        """place now, and the walking state: x, y, z, yaw, walked distance or None, how far into the new pose 0..1"""
        L = s.T[w]; i = s.seg(w, T); t, st = L[i]; q = s.spot(w, st)
        if i == 0 or L[i-1][1]['off']: return (*q, None, 1)
        p = s.root(w, t-.002)
        if st.get('go'):
            D = math.hypot(q[0]-p[0], q[1]-p[1]); tw = max(.01, D/st.get('speed', .85))
            if D > .12 and T-t < tw+.5:
                u = (T-t)/tw; e = min(1, u); d = D*(e-math.sin(2*math.pi*e)/(2*math.pi)*.25); f = d/D; dr = yaw_to(p, q); h = ease((T-t-tw)/.5)
                if u >= 1: return (q[0], q[1], q[2], dr+wrap(q[3]-dr)*h, None, h)
                return (p[0]+(q[0]-p[0])*f, p[1]+(q[1]-p[1])*f, p[2]+(q[2]-p[2])*f, p[3]+wrap(dr-p[3])*ease((T-t)/.5), d, 0)
            return (*q, None, 1)
        if st.get('snap'): return (*q, None, 1)
        b = ease((T-t)/st.get('in', .8)); return (p[0]+(q[0]-p[0])*b, p[1]+(q[1]-p[1])*b, p[2]+(q[2]-p[2])*b, p[3]+wrap(q[3]-p[3])*b, None, b)
    def state(s, w, T): return s.T[w][s.seg(w, T)][1]
    def here(s, w, T): return w in s.C and T >= s.T[w][0][0]-1e-3 and not s.state(w, T)['off']
    def seatz(s, st): return SEAT.get((s.place, st.get('mark'))) or (.46 if st.get('mark', '').startswith('bed') else None)
    def headpos(s, w, T): return s.head0(w, T)+s.dh.get(w, V())
    def head0(s, w, T):
        """quick place of the head, without posing"""
        c = s.C.get(w); x, y, z, yaw = s.root(w, T)[:4]; st = s.state(w, T); H = c.H if c else 1.4; k = H/1.6; p = st['pose']; o = V((x, y, z))
        if p == 'lie': return V((x, y, .575))+(about('Z', yaw) @ about('X', -90)) @ (c.hd+V((0, -.05, .05))*k)
        if p == 'lean': return o+ahead(yaw)*.20*k+V((0, 0, .90*H))
        up = .93*H
        if p == 'sit': up += s.seatz(st)-c.hip+.055*k if s.seatz(st) else .16*k-c.hip
        if p == 'kneel': up += .16*k-c.hip
        return o+ahead(yaw)*.07*k+V((0, 0, up))
    # ---- looking
    def aimat(s, w, T):
        st = s.state(w, T); q = st.get('look', ''); me = s.headpos(w, T); f = ahead(s.root(w, T)[3])
        if q == 'camera': return s.cam(T)[0] if s.ready else me+f*3
        if q in s.T and s.here(q, T): return s.headpos(q, T)
        if q == 'well': return V((0, 0, .1 if me.z > 0 else 1.6)) if s.set == 'well' else me+f*3
        if q in ('down', 'up', 'ahead', 'floor', 'away'): return me+f*(2 if q == 'away' else 1)+V((0, 0, {'down': -.75, 'floor': -1.1, 'up': 1.1, 'ahead': 0, 'away': -.2}[q]))+(V((-f.y, f.x, 0))*2.2 if q == 'away' else V())
        if q == 'house': return V((0, 3, 1.5))
        if q == 'sky': return me+f*2+V((0, 0, 2.5))
        if q == 'bucket': return V((0, 0, s.bucket(T)['z']+.3))
        if q == 'lamp': return V(LAMP[s.set][0]) if LAMP.get(s.set) else V((-.09, 1.5, 1.5))
        if q in MARK[s.place]: m = MARK[s.place][q]; return V((m[0], m[1], 1.5 if q == 'window' else 1.2))
        O = [o for o in s.C if o != w and s.here(o, T)]
        if O and st['pose'] != 'lie': sp = [l['who'] for l in s.talk if l['on']-.25 <= T <= l['off']+.5 and l['who'] in O]; return s.headpos(sp[-1] if sp else min(O, key=lambda o: (s.headpos(o, T)-me).length), T)
        if st['pose'] == 'lean': return V((0, 0, -.2))
        if st['pose'] == 'lie': return me+V((-.3, -.25, 1.5))
        return me+f*3+V((0, 0, -.12))
    def lookpos(s, w, T): return mean([s.aimat(w, max(s.T[w][0][0], T-x)) for x in (0, .09, .18, .27, .36)])
    def say(s, w, T): return next((l for l in s.talk if l['who'] == w and l['lip'] and l['on']-.2 <= T <= l['off']+.2), None)
    # ---- posing
    def pose(s, w, st, T, r):
        c = s.C[w]; k = c.k; x, y, z, yaw, wk, b = r; p = st['pose']; do, _, arg = st['do'].partition(':'); c.rest()
        if wk is not None: sp = st.get('speed', .85); c.at(x, y, z, yaw); c.walk(wk/sp, sp, .40 if sp > .6 else .33, .42)
        elif p == 'lie': c.at(x, y, .575, yaw, True); c.arms(.13, -.05); c.turn('spine03', 0, math.sin(T*1.7+c.seed)*.5)
        elif p in ('sit', 'kneel'):
            c.at(x, y, z, yaw); sz = s.seatz(st) if p == 'sit' else None
            if sz: c.sit(sz)
            else:
                for sd, q in SIDES: c.aim('upperleg01.'+sd, (q*.20, -1, -.10)); c.aim('lowerleg01.'+sd, (-q*.10, 1, -.10)); c.aim('foot.'+sd, (-q*.1, .9, -.35))
                c.height(z-c.hip+.17*k)
            c.idle(T); c.turn('spine03', 0, 4)
            for sd, q in SIDES: c.hand(sd, c.W @ V((q*.085*k, c.sh.y-.30*k, c.hip+(.13 if sz else .12)*k)), point=c.W.q @ V((-q*.5, -.8, -.12)), curl=.45)
        elif p == 'lean':
            c.at(x, y, z, yaw); c.idle(T); dn = st.get('look') in ('well', 'down', 'floor', 'bucket') and k < .95; c.turn('spine03', 0, 19 if dn else 9); c.turn('spine01', 0, 9 if dn else 4); a = math.atan2(y, x)
            for sd, q in (('L', -1), ('R', 1)): c.hand(sd, V((math.cos(a+q*.20)*1.02, math.sin(a+q*.20)*1.02, .80)), point=(-math.cos(a), -math.sin(a), -.12), curl=.25)
        else: c.at(x, y, z, yaw); c.idle(T); c.arms(.150 if k < .8 else .2)
        s.hands(w, c, k, do, arg, T); tk = 0; l = s.say(w, T)
        # head, eyes, face
        if l: tk = min(1, (T-l['on']+.2)/.3, (l['off']+.2-T)/.3)
        ex = (noise((T*1.3, c.seed, 5.5))*3*tk, noise((T*2.1, c.seed, 9.5))*4.5*tk, noise((T*.5, c.seed, 3.5))*3); f = st['face']
        if f != 'asleep': c.look(s.lookpos(w, T), .7 if p == 'lie' else .62, 1, ex)
        else: c.look(s.headpos(w, T)+(V((-.15, -.3, 1.4)) if p == 'lie' else c.W.q @ V((0, -1, -.8))), .6, 0)
        c.face({a: v*(.62 if tk and a in ('mouthSmileLeft', 'mouthSmileRight', 'jawOpen', 'mouthFrownLeft', 'mouthFrownRight') else .92) for a, v in FACE[f].items()})
        if f == 'laugh': j = math.sin(T*13+c.seed); c.turn('spine01', 0, j*.9); c.F['jawOpen'] = c.F.get('jawOpen', 0)*(.85+.15*j)
        if f != 'asleep': c.blink(T, 2.4+(c.seed % 7)*.22, .4)
    def hands(s, w, c, k, do, arg, T):
        L = lambda q: c.W @ V((q[0]*k, c.sh.y+q[1]*k, c.sh.z+q[2]*k)); D = lambda v: c.W.q @ V(v); mine = lambda q: c.W.inv() @ q; o = s.C.get(arg); chest = lambda: c.W @ c.sh
        if do in ('hold', 'give') and arg != 'pot':
            e = ease(.5+.5*math.sin(T*.6))*.015; h = do == 'hold'
            for sd, q in SIDES: c.hand(sd, L((q*.085, -.30 if h else -.46, (-.27 if h else -.20)+e)), pole=(q*.7, .4, -1), point=D((-q*.55, -.8, .10)), curl=.55)
        elif do == 'carry': c.hand('R', L((-.13, -.36, -.24)), pole=(-.8, .4, -1), point=D((.25, -.85, .10)), curl=.9)
        elif do == 'lantern': c.hand('R', L((-.25, -.20, -.36)), pole=(-.8, .5, -.6), point=D((.05, -.35, -1)), curl=1.2)
        elif do == 'pot' or arg == 'pot': c.hand('L', L((.30, -.16, -.38)), pole=(1, .6, -.3), point=D((-.6, -.6, -.2)), curl=.5)
        elif do == 'reach' and o:
            sd = 'L' if mine(o.W @ V((0, o.sh.y, o.sh.z+.03))).x > 0 else 'R'; q = o.W @ V((o.sh.x*.75*(1 if (o.W.inv() @ c.W.p).x > 0 else -1), o.sh.y-.02, o.sh.z+.045*o.k)); c.hand(sd, q, point=(q-chest()).normalized()+V((0, 0, -.25)), curl=.25)
        elif do == 'hug' and o:
            f = (o.W.p-c.W.p).flat().normalized(); n = V((-f.y, f.x, 0)); hz = (o.W @ o.sh).z-.10*o.k; c.turn('spine03', 0, 7)
            for sd, q in SIDES: c.hand(sd, V((o.W.p.x, o.W.p.y, hz-(.09 if q < 0 else -.02)))+f*.10*o.k+n*q*.07, pole=(q, .1, -.4), point=f*.35-n*q, curl=.25)
        elif do == 'cover' and o: h = o.W @ (o.hd+V((0, -.135, .012))*o.k); c.hand('L' if mine(h).x > 0 else 'R', h, point=(h-chest()).normalized()*.5+V((0, 0, .25)), curl=.2)
        elif do == 'cover':
            for sd, q in SIDES: c.hand(sd, c.W @ V((q*.050*k, c.hd.y-.135*k, c.hd.z-.02*k)), pole=(q*.9, -.1, -1), point=D((-q*.12, .10, 1)), curl=.2)
        elif do == 'point':
            q = s.headpos(arg, T) if arg in s.C else V((0, 0, .8)) if arg == 'well' or arg not in MARK[s.place] else V((*MARK[s.place][arg][:2], 1.1)); sd = 'L' if mine(q).x > 0 else 'R'; h = c.W @ V((c.sh.x*(1 if sd == 'L' else -1), c.sh.y, c.sh.z)); d = (q-h).normalized(); c.hand(sd, h+d*.50*k, point=d, curl=.12)
        elif do == 'eat':
            sd, q = ('L', 1) if arg == 'left' else ('R', -1); u = (T*.30+c.seed*.1) % 1; m = ease(u/.28)*(1-ease((u-.42)/.25)); hi = V((q*.05, (c.hd.y-c.sh.y)/k-.205, (c.hd.z-c.sh.z)/k-.165))
            c.hand(sd, L(V((q*.10, -.30, -.40)).lerp(hi, m)), pole=(q*.8, .3, -1), point=D((-q*.4, -.35+.75*m, .25+.5*m)), curl=.75); c.hand('R' if sd == 'L' else 'L', L((-q*.06, -.27, -.44)), point=D((q*.6, -.7, 0)), curl=.35)
            if m > .8: c.F['jawOpen'] = c.F.get('jawOpen', 0)+.12
        elif do == 'pull':
            P0 = V((-.163, 0, 2.27)); h0 = c.W @ V((0, c.sh.y-.42*k, .80)); on = s.moving(T); ph = T*3.1
            for sd, q in (('L', 0), ('R', math.pi)): u = .5+.5*math.sin(ph+q); c.hand(sd, h0+(P0-h0)*(.16+(.16*u if on else (.13 if q else .02))), curl=1.25, point=(P0-h0).normalized().cross(UP)*(1 if sd == 'L' else -1))
            c.turn('spine03', 0, 6+4*math.sin(ph*2)*on)
        tie = arg if do == 'tie' else next((a for a in s.C if a != w and s.here(a, T) and s.state(a, T)['do'] == f'tie:{w}'), None)
        if tie in s.C:
            q = s.C[tie]; m = (c.W.p+q.W.p)/2; h = V((m.x, m.y, min(chest().z, (q.W @ q.sh).z)-.24))+(D((0, -1, 0))+q.W.q @ V((0, -1, 0)))*.16; sd = 'L' if mine(h).x > .02 else 'R'; wob = .008*math.sin(T*4.2); pt = (h-chest()).normalized()
            if do == 'tie': c.hand(sd, h+V((wob, 0, .03)), point=pt, curl=.8); c.hand('R' if sd == 'L' else 'L', h+V((-wob, 0, -.03)), point=pt, curl=.8)
            else: c.hand(sd, h, point=pt, curl=.4)
    def frame(s, T):
        """puts everybody and everything where they are at second T"""
        on = [w for w in s.C if s.here(w, T)]
        for w in on:       # places, seat and bed heights first: hands reach for each other
            c = s.C[w]; st = s.state(w, T); r = s.root(w, T); c.at(*r[:4])
            if st['pose'] in ('sit', 'kneel') and r[4] is None: sz = s.seatz(st) if st['pose'] == 'sit' else None; c.height((sz-c.hip+.055*c.k) if sz else r[2]-c.hip+.17*c.k)
        for w, c in s.C.items():
            if w not in on: c.rest(); c.at(0, 0, -60); continue
            i = s.seg(w, T); t, st = s.T[w][i]; r = s.root(w, T); b = r[5]; prev = s.T[w][i-1][1] if i else None
            if r[4] is None and b < 1 and i and not prev['off']:
                old = dict(st, pose='stand', do='none') if st.get('go') else prev; g = (*r[:4], None, 1); s.pose(w, old, T, g); a = c.snap(); s.pose(w, st, T, g); c.blend(a, b)
            else:
                s.pose(w, st, T, r)
                if i and T-t < .6 and not st.get('snap') and prev['face'] != st['face']: c.F = mixf(FACE[prev['face']], c.F, ease((T-t)/.6))
            l = s.say(w, T)
            if l and 't' in l:      # lip frames start at the start of the recording, a little before the first sound
                j = int((T-l['t'])*24)
                if 0 <= j < len(l['lip']):
                    for a, v in l['lip'][j].items(): c.F[a] = c.F.get(a, 0)+v*.8
        s.place_items(T)
    # ---- bucket, door and other things that move
    def track(s, thing, T, vals, v, dur=2.0):
        for t, th, to, sec in s.d['events']:
            if th == thing and t <= T and to in vals: v += (vals[to]-v)*ease((T-t)/(sec or dur))
        return v
    def moving(s, T): return float(any(th == 'bucket' and to in ('up', 'rim', 'down', 'deep') and t <= T <= t+(sec or 2.4) for t, th, to, sec in s.d['events']))
    def bucket(s, T):
        z = s.track('bucket', T, dict(up=.98, rim=.72, down=-1.6, deep=-5.2), .92, 2.4); a = .02*math.sin(T*2.35)+.05*s.moving(T)*math.sin(T*3.1)
        for t, th, to, sec in s.d['events']:
            if th == 'bucket' and to == 'swing' and t <= T: a += .20*math.sin((T-t)*2.35)*ease((T-t)/1.2)
            if th == 'bucket' and to == 'tug' and t <= T:
                for q in (0, .75):
                    if T > t+q: a += .10*math.exp(-(T-t-q)*3)*math.sin((T-t-q)*22); z -= .10*math.exp(-(T-t-q)*7)
        return dict(z=z, ang=a, wheel=-z*5.2)
    def glow(s, T):
        """how bright the lamps of the place burn: 1 normal, 0 out"""
        g = s.track('lamp', T, dict(on=1, off=0, low=.28), 1, .5)
        for t, th, to, sec in s.d['events']:
            if th == 'lamp' and to == 'flicker' and t <= T <= t+(sec or 1.5): g *= max(.12, .55+.6*math.sin((T-t)*31)*math.sin((T-t)*17+1))
        return round(max(0, g), 3)
    def door(s, T): return s.track('door', T, dict(open=1.35, close=0, ajar=.35), 0, 1.4)
    def items(s):
        """what this shot needs besides the place: still = [name, place, scale], made = fresh shapes, held = things in hands"""
        Tm = (s.t0+s.t1)/2; s.still = []; s.made = []; s.held = []; s.things = {}; s.lamps = []; s.beams = []
        for n, x, y, a in s.d.get('props', []): s.still.append((n, X(about('Z', a), V((x, y, FLOOR[s.place]))), (1, 1, 1)))
        if s.set == 'well':
            top = V((-.163, 0, 2.27)); pu = next((w for w in s.C if any(st['do'] == 'pull' and t < s.t1 for t, st in s.T[w]) and s.state(w, s.t1-.05)['do'] == 'pull'), None)
            if pu: c = s.C[pu]; c.at(*s.root(pu, s.t1-.05)[:4]); q = c.W @ V((0, c.sh.y-.42*c.k, .80)); g = c.W @ V((.35, -.2, .03)); pts = solid.line(top, q, 40)+solid.line(q, (g.x, g.y, .03), 14)
            else: pts = solid.line(top, (-1.24, .02, 1.05), 40)+[V((-1.28+math.cos(i*.7)*.10, math.sin(i*.7)*.10, 1.05+.012*i)) for i in range(30)]
            s.made.append(solid.rope('ropeA', pts, .012))
        if s.set == 'room':
            lie = [w for w in s.C if s.here(w, Tm) and s.state(w, Tm)['pose'] == 'lie']; full = any(s.state(w, Tm).get('mark') == 'lie.a' for w in lie); beds = any(s.here(w, Tm) and s.state(w, Tm).get('mark', '').startswith('bed') for w in s.C)
            for w in lie: c = s.C[w]; r = s.root(w, Tm); c.rest(); c.at(r[0], r[1], .575, r[3], True); c.arms(.13, -.05)
            s.made.append(solid.quilt([s.C[w].skin(cloth=False) for w in lie], (-.42, .93, .50, 1.40) if full else (-.98, .90, .86 if beds and lie else .50, 1.42), flat=.44 if full else .45, lift=.02 if lie else .03, edge=[((s.C[w].W @ s.C[w].hd).x+.235*s.C[w].k, (s.C[w].W @ s.C[w].hd).y) for w in lie]))
            for x, y, z, rz in ([(-.76, 1.20, .50, .1)] if lie else [])+[(-.76, .72, .50, 0) if full else (-.80, 1.18, .55, 0) if not lie else (-.74, .98, .62, .4)]: s.still.append(('pillow', X(about('Z', math.degrees(rz)), V((x, y, z))), (1, 1, 1)))
        for t, th, to, sec in s.d['events']:
            if th == 'wet' and to == 'on' and t < s.t1 and not any(a[1] == 'wet' and a[2] == 'off' and t < a[0] < s.t1 for a in s.d['events']):
                for i, (x, y) in enumerate([(-1.50+.13*i, 1.02-.19*i) for i in range(9)] if s.set == 'room' else [(.05*i, -.75-.42*i) for i in range(8)]):
                    for q, sz in ((0, 1), (1, .70)): p = V((x+(.085 if i % 2 else -.085), y-(.085 if q else 0), 1.2)); h = s.walls.ray(p, (0, 0, -1)); s.still.append(('wet', X(Q(), V((p.x, p.y, (1.2-h if h else 0)+.003))), (sz, sz*(1 if q else 1.6), 1)))
                break
        for w in s.C:
            for t, st in s.T[w]:
                do, _, arg = st['do'].partition(':'); it = do if do in ('lantern', 'pot') else arg if do in ('hold', 'give', 'carry') else 'roti' if do == 'eat' else None
                for x in (it, 'scarf2' if st.get('scarf') and st['scarf'] != 'off' else None):
                    if x and t < s.t1 and (w, x) not in s.held: s.held.append((w, x))
    def wrist(s, c, sd): return c.W @ c.head('wrist.'+sd)
    def palm(s, c, sd): return c.W @ c.head('wrist.'+sd).lerp(c.head('finger3-1.'+sd), .9)
    def place_items(s, T):
        s.lamps = []; s.beams = []; O = s.things = {}; one = (1, 1, 1)
        for w, it in s.held:
            c = s.C[w]; on = s.here(w, T); st = s.state(w, T); do, _, arg = st['do'].partition(':'); k = c.k; yaw = rad(s.root(w, T)[3]); n = (it, w); O[n] = (X(None, FAR), one)
            if it == 'scarf2':
                q = st.get('scarf')
                if not on or not q or q == 'off' or not (q == 'bed' or (q in s.C and s.here(q, T))): continue
                a, b = min(((s.wrist(c, sd), x) for sd in 'LR' for x in ([V((-.98, .47, .36))] if q == 'bed' else [s.wrist(s.C[q], z) for z in 'LR'])), key=lambda p: (p[0]-p[1]).length); d = b-a; L = max(.04, d.length)
                O[n] = (X(euler(0, -math.asin(max(-1, min(1, d.z/L))), math.atan2(d.y, d.x)), a), (L, 1, max(.03, math.sqrt(max(0, .62**2-L*L))*.42))); continue
            if not on or not (do == it or arg == it or (do == 'eat' and it == 'roti')): continue
            if it == 'pot': O[n] = (X(None, c.W @ V((.27*k, c.sh.y-.03, c.sh.z-.62*k))), one)
            elif it == 'lantern': p = s.palm(c, 'R'); sw = .05*math.sin(T*2.2); O[n] = (X(euler(sw, sw*.6, yaw), p+V((sw*.2, 0, -.31))), one); s.lamps.append(p+V((0, 0, -.17)))
            elif do == 'eat': O[n] = (X(euler(rad(58), rad(18), yaw), s.palm(c, 'L' if arg == 'left' else 'R')+V((0, 0, .012))), (.42, .42, 1))
            elif do == 'carry':
                p = s.palm(c, 'R')+V((0, 0, .02)); O[n] = (X(euler(0, 0, yaw), p), one)
                if it == 'candle': s.lamps.append(p+V((0, 0, .11)))
                if it == 'torch': d = (s.lookpos(w, T)-p).normalized()+V((math.sin(T*1.3)*.02, 0, math.sin(T*1.9)*.015)); O[n] = (X(euler(math.asin(max(-1, min(1, d.z))), 0, math.atan2(d.x, -d.y)), p), one); s.beams.append((p+d*.11, d))
            else: O[n] = (X(euler(0, 0, yaw), (s.palm(c, 'L')+s.palm(c, 'R'))/2+V((0, 0, .02))), one)
        if s.set == 'well':
            q = s.bucket(T); h = V((.19, 0, 2.17)); r = euler(0, q['ang'], 0); L = h.z-(q['z']+.46); O['rope', ''] = (X(r, h), (1, 1, L)); O['bucket', ''] = (X(r, h+r @ V((0, 0, -L-.46))), one); O['pulley', ''] = (X(euler(0, q['wheel'], 0), V((0, 0, 2.17))), one)
        if s.set == 'house':
            for sd, n in ((-1, 'leaf_l'), (1, 'leaf_r')): O[n, ''] = (X(euler(0, 0, -sd*s.door(T)), V((sd*.475, .05, .06))), one)
    # ---- the camera
    def facing(s, w, T):
        v = (s.lookpos(w, T)-s.headpos(w, T)).flat(); f = ahead(s.root(w, T)[3])
        if v.length < .2 or s.state(w, T).get('look') == 'camera': return f
        return spin(f, max(-65, min(65, wrap(math.degrees(math.atan2(v.y, v.x)-math.atan2(f.y, f.x)))))*.6)
    def bodies(s, T):
        s.frame(T); s.body = {}
        for w, c in s.C.items():
            if s.here(w, T): s.body[w] = solid.Solid(*c.skin()); h = c.P.ix['head']; s.dh[w] = c.W @ (c.pose(h) @ (c.P.rinv[h] @ (c.hd+V((0, -.055, .055))*c.k)))-s.head0(w, T)
    def blocked(s, p, q, but=()): d = q-p; L = d.length; return sum(b.ray(p, d/L, L-.10) is not None for w, b in s.body.items() if w not in but) if L > .1 else 0
    def clear(s, p, q, skip=.12): d = q-p; L = d.length; return L < max(.05, skip) or s.walls.ray(p, d/L, L-skip) is None
    def options(s, f, W, P, Tm):
        """places a camera could stand for this kind of shot: (how unusual, camera, target, lens)"""
        d = s.d; hp = lambda w: s.headpos(w, Tm); cand = []; front = V((*FRONT[s.place], 0)); num = int(d['id'])
        if f == 'wide':
            for n, (p, q, l) in enumerate(WIDE[s.place]):
                if d['v'] is not None and n != d['v']-1 and d['v'] <= len(WIDE[s.place]): continue
                q = V(q)
                if P: c = mean([hp(w) for w in P]); q = q.lerp(V((c.x, c.y, q.z)), .55)
                cand.append((n*1.5, V(p), q, l))
        elif f == 'insert':
            room = s.set == 'room'; I = {'bucket': ((.19, 0, s.bucket(Tm)['z']+.2), ((-1.5, -2.6, 1.55), (2.1, -2.4, 1.5), (-2.2, 2.0, 1.5)), 58), 'rope': ((.05, 0, 1.7), ((-1.1, -2.3, 1.25), (1.6, -2.2, 1.2)), 70), 'wheel': ((0, 0, 2.2), ((-1.2, -1.9, 1.5), (1.5, -1.8, 1.55)), 70), 'water': ((0, 0, -5.5), ((.25, -.35, 2.3),), 30), 'sky': ((0, 30, 16), ((.5, -7, 1.0),), 24),
               'door': ((-1.55, 1.7, 1.05), ((-.55, -1.2, 1.3), (-1.3, -1.6, 1.2)), 42) if room else ((0, 0, 1.1), ((-.9, -2.9, 1.25), (1.2, -2.7, 1.2)), 40), 'lamp': ((-.12, 1.65, 1.50), ((-.55, .35, 1.55), (.35, .35, 1.5)), 62), 'window': ((1.02, 1.75, 1.5), ((.55, -.6, 1.45), (1.4, -.5, 1.45)), 45), 'floor': ((-.75, .15, 0), ((.35, -1.5, .62), (-1.5, -1.4, .75)), 42) if room else ((.2, -2.0, .05), ((1.3, -4.0, .55), (-1.2, -3.8, .5)), 50)}
            if s.set in LAMP:      # a place that came as a file: its lamp and its door
                m = MARK[s.place]; dz = MARKZ.get((s.place, 'door'), 0)+1.1; fr = V((*FRONT[s.place], 0))
                def three(q, r, h): v = (fr-V((q[0], q[1], 0))).flat().normalized(); return (q, tuple(tuple(V((q[0], q[1], h))+spin(v, g)*r) for g in (22, -22, 45, -45)), 45)
                if LAMP[s.set]: I['lamp'] = three(LAMP[s.set][0], 1.3, LAMP[s.set][0][2])
                if 'door' in m: I['door'] = three((*m['door'][:2], dz), 3.0, 1.3)
                for n, (q, r) in THINGS.get(s.set, {}).items(): I[n] = three(q, r, q[2])
                I['floor'] = three((*m.get('mid', next(iter(m.values())))[:2], .05), 2.0, .6)
            q, ps, l = I['sky'] if d['thing'] in ('bucket', 'rope', 'wheel', 'water') and s.set != 'well' else I.get(d['thing'], I['sky']); cand = [(i, V(p), V(q), l) for i, p in enumerate(ps)]
            if P and s.set == 'well' and d['thing'] in ('bucket', 'rope', 'wheel'): v = V(ps[0])-V((q[0], q[1], 0)); cand += [(4+abs(g)*.02, V((q[0], q[1], 0))+spin(v, g), V(q), l) for g in (35, -35, 70, -70, 105, -105, 140, -140, 180)]
        elif f == 'well': cand = [((i-num % 3) % 3, V(p), V(q), 26) for i, (p, q) in enumerate((((.15, -.62, 2.75), (0, -.12, 0)), ((-.62, .50, 2.05), (.10, -.10, -.6)), ((.70, .58, 1.80), (-.10, -.10, -1.1))))]
        elif f == 'up': c = mean([hp(w) for w in P]) if P else UP; n = c.flat(); n = n.normalized() if n.length > .1 else V((0, -1, 0)); cand = [(0, n*-.60+V((0, 0, -1.75)), c*.8+V((0, 0, .02)) if P else UP, 30)]
        elif f == 'top': c = mean([hp(w) for w in W]); out = not s.inside; cand = [(i, c+V((x, y, 1.55 if out else 1.0)), c+V((0, 0, -.35)), 24 if out else 20) for i, (x, y) in enumerate(((.12, -.55), (-.4, .4), (.5, .3)))]
        elif f == 'pov': a = hp(W[0]); q = s.lookpos(W[0], Tm); cand = [(0, a+(q-a).normalized()*.16, q, 32)]
        elif f == 'two':
            a, b = hp(W[0]), hp(W[1]); c = (a+b)/2; ab = (b-a).flat(); L = max(ab.length, .25); n = V((-ab.y, ab.x, 0)); n = n.normalized() if n.length > .05 else V((0, -1, 0)); l = 45
            for q in (1, -1):
                for g in (0, 18, -18, 35, -35, 55, -55):
                    for h in (1, 1.25): v = spin(n*q, g); cand.append((abs(g)*.05+(h-1)*8+(6 if v.dot((front-c).normalized()) < 0 else 0), c+v*max(1.25, (L+.75)*l/36*1.02, (abs(a.z-b.z)+.55)*l/20.25)*h+V((0, 0, .02)), c+V((0, 0, -.13)), l))
        elif f == 'over':
            a, o = hp(W[-1]), hp(W[0]); v = (o-a).flat(); L = v.length; v = v.normalized(); n = V((-v.y, v.x, 0))
            for q in (1, -1):
                for b, x in ((.62, .30), (.75, .38), (.50, .34), (.95, .42), (.75, .52), (.95, .66), (1.1, .85)): cand.append((b*4+(5 if (n*q).dot(front-a) < 0 else 0), o+v*b+n*q*x+V((0, 0, .10 if o.z-a.z < .18 else -.02)), a.lerp(o, .06)+n*q*.05+V((0, 0, -.05)), max(38, min(75, 34*(L+b)/.95))))
        else:
            w = W[0]; a = hp(w); F = s.facing(w, Tm); st = s.state(w, Tm); lie = st['pose'] == 'lie'; D, l, dz, h = {'close': (1.05, 58, -.05, 0), 'eyes': (.78, 72, 0, .02), 'mid': (1.70, 46, -.135, 0), 'back': (1.5, 45, -.10, .12), 'low': (1.45, 34, -.10, -.75), 'hands': (.85, 55, 0, .28), 'feet': (1.35, 48, 0, .30)}[f]; D *= .55+.45*s.C[w].k
            if st.get('mark') == 'deep': D *= .62; l *= .60; h += .10
            tz = a
            if f == 'hands': c = s.C[w]; tz = (s.palm(c, 'L')+s.palm(c, 'R'))/2; h = .25
            if f == 'feet': r = s.root(w, Tm); tz = V((r[0], r[1], r[2]+.12))
            if f in ('hands', 'feet'): s.aimpt = tz
            gd = s.lookpos(w, Tm)-a; dn = max(0, min(.55, -gd.z/max(.2, gd.length)-.12)) if f in ('close', 'mid', 'eyes') and not lie and not st.get('to') else 0
            for g in [160, -160, 180, 145, -145, 125, -125] if f == 'back' else [14, -14, 28, -28, 40, -40, 0, 55, -55] if dn else [28, -28, 12, -12, 45, -45, 62, -62, 80, -80]:
                for m in (1, 1.2, .85):
                    if lie: gz = gd.normalized() if st['face'] != 'asleep' and gd.length > .1 else V((-.1, -.35, .9)); v = (gz*.75+spin(V((.12, -.62, .50)), g*.55)).normalized()*D*m; p = tz+v
                    else: v = spin(F, g)*D*m; p = tz+v+V((0, 0, (max(.32-tz.z, h) if f == 'low' else h)-dn*D*.95))
                    q = tz+V((0, 0, dz))
                    if f in ('close', 'mid', 'eyes', 'low'): r_ = v.normalized(); sd = V((-r_.y, r_.x, 0)); q = q+sd*(.14 if f == 'mid' else .085)*(1 if sd.dot(F) > 0 else -1)*(.5 if f == 'eyes' else 1)*D
                    cand.append((abs(abs(g)-(155 if f == 'back' else 28))*.10+abs(m-1)*14+(3.5 if v.dot(front-a) < 0 else 0), p, q, l))
        return cand
    def score(s, f, W, P, Tm, b, p, q, l):
        """nothing in the way, inside the room, everybody readable"""
        hp = lambda w: s.headpos(w, Tm); heads = [(w, hp(w)) for w in P]; subj = [hp(w) for w in W] or [h for _, h in heads]; c = b; B = BOX.get(s.place); deep = W and s.state(W[0], Tm).get('mark') == 'deep'
        if B: c += 60*sum(max(0, B[i][0]-p[i])+max(0, p[i]-B[i][1]) for i in range(3))+(25 if any(not B[i][0] <= p[i] <= B[i][1] for i in range(3)) else 0)
        if deep: c += 200*max(0, math.hypot(p.x, p.y)-.70)
        if f not in ('up', 'well'):
            c += 60*max(0, .28-s.walls.gap(p, .3))
            if not s.inside and p.z < .25 and not deep: c += 20
        if f not in ('up', 'pov', 'insert', 'well'):
            for h in ([s.aimpt] if s.aimpt else subj): c += 0 if s.clear(p, h) else 40
            me = (W if f in ('two', 'wide') else [W[-1] if f == 'over' else W[0]]) if W else []
            for i, h in enumerate([s.aimpt] if s.aimpt else [hp(w) for w in me]): own = [me[i]] if i < len(me) else (); c += 45*min(1, s.blocked(p, h, own))+(12*min(1, s.blocked(p, h+V((0, 0, -.30)), own)) if f not in ('over', 'eyes') and not s.aimpt else 0)
            for w in me:
                if f not in ('back', 'feet', 'hands'): c += max(0, -(p-hp(w)).flat().normalized().dot(s.facing(w, Tm))+(.10 if f != 'two' else -.1))*(16 if f != 'wide' else 4)
            if s.blocked(p, p+(q-p).normalized()*.55): c += 40
            if f in ('mid', 'two', 'wide'): c += sum(0 if s.clear(p, h+V((0, 0, -.35))) else 9 for h in subj)
            mine = W if W else P
            for w, h in heads:
                if w in mine and f != 'two': continue
                for t in subj:      # another head between the camera and the subject
                    v = t-p; L = v.length; v = v/max(L, .01); x = (h-p).dot(v)
                    if .05 < x < L-.12 and ((h-p)-v*x).length < (.17 if f != 'over' else .02): c += 26
        if f == 'insert':      # nobody stands in front of the thing
            L = (q-p).length; fw = (q-p)/max(L, .01); c += 30*min(1, s.blocked(p, q))
            for w, h in heads:
                for z in (0, -.45): v = h+V((0, 0, z))-p; x = v.dot(fw); c += 18 if .1 < x < L+.3 and (v-fw*x).length/x*l/18 < 1.05 else 0
        if f == 'two':      # both heads whole in the picture, also after the camera has moved in
            fw = (q-p).normalized(); r = fw.cross(UP).normalized(); u = r.cross(fw)
            for h in subj: v = h+V((0, 0, .13))-p; x = max(.1, v.dot(fw)*.88); c += 40*max(0, abs(v.dot(u)/x)*l/18*16/9-.92)+40*max(0, abs(v.dot(r)/x)*l/18-.88)
        if f == 'wide' and heads:
            fw = (q-p).normalized(); r = fw.cross(UP).normalized(); u = r.cross(fw)
            for w, h in heads:
                for z in (0, -.8): v = h+V((0, 0, z))-p; x = v.dot(fw); c += 30 if x < .3 or abs(v.dot(r)/x)*l/18 > .92 or abs(v.dot(u)/x)*l/18*16/9 > .94 else 0
                c += (h-p).length*.8
        return c
    def solve(s):
        d = s.d; f = d['f']; W = [w for w in d['who'] if w in s.C]; Ta = s.t0+.02; Tb = max(Ta, s.t1-.05); Tm = (Ta+Tb)/2; P = [w for w in s.C if s.here(w, Tm)]
        if not W and f in ('close', 'mid', 'eyes', 'low', 'hands', 'feet', 'back', 'top', 'pov', 'two', 'over'): W = P[:2]
        if f in ('two', 'over') and len(W) < 2: f = 'mid'
        if not W and f not in ('insert', 'well', 'up', 'wide'): f = 'wide'
        s.W = W; s.bodies(Tm); best = sorted(((s.score(f, W, P, Tm, *o), *o[1:]) for o in s.options(f, W, P, Tm)), key=lambda x: x[0]); s.cost = round(best[0][0], 1); main = (W[-1] if f == 'over' else W[0]) if W else None; s.key = s.headpos(main or P[0], Tm) if W or (f == 'up' and P) else None; _, p, q, l = best[min(1, len(best)-1) if d['side'] else 0]
        mv = d['move'] or {'wide': 'push', 'insert': 'still', 'eyes': 'push', 'up': 'still', 'pov': 'still'}.get(f, 'push'); dur = s.t1-s.t0; amt = min(1, dur/6)*(1.6 if d['speed'] == 'hard' else 1)*(.5 if d['speed'] == 'slow' else 1); s.pick = (p, q, l)
        # the camera follows somebody who walks
        fol = main if W and f not in ('wide', 'top', 'two', 'pov', 'insert', 'well', 'up') else None; ref = s.headpos(fol, Tm) if fol else None; R = random.Random(d['id']); ph = [R.uniform(0, 99) for _ in range(4)]; B = BOX.get(s.place)
        def follow(T):
            if not fol: return V(), V()
            Q = [s.headpos(fol, max(s.T[fol][0][0], min(max(T+x, Ta), Tb))) for x in (-.5, -.25, 0, .25, .5)]
            if s.set == 'house' and s.headpos(fol, max(s.T[fol][0][0], s.t0)).y < -.2: Q = [V((h.x, min(h.y, -.45), h.z)) for h in Q]      # somebody goes in: the camera stays outside the door
            o = mean(Q)-ref; o.z *= .5; return o*(.75 if o.length > .15 else .35), o
        def cam(T):
            """camera, target, lens in mm on a 36 mm wide film, distance that is sharp"""
            u = (T-s.t0)/max(.1, dur)*amt
            if dur >= 2: u = ease(u*.5/max(amt, .01))*amt+u*.5
            a, b = follow(T); c, t = p+a, q+b; v = c-t; r = v.length
            if mv == 'push': v = v*(1-.17*u)
            elif mv == 'pull': v = v*(.90+.19*u)
            elif mv in ('left', 'right'): v = spin(v, (9 if mv == 'right' else -9)*(u-.5*amt))
            elif mv == 'rise': v = v+V((0, 0, .18*r*u))
            elif mv == 'drop': v = v+V((0, 0, .18*r*(1-u)))
            hard = mv == 'shake'; sh = (.016 if hard else .0012 if f == 'insert' else .0022)*max(.6, r); n = V([noise((T*(1.9 if hard else .55), ph[i], .5)) for i in range(3)])*sh; c = t+v+n
            if B: c = V([min(max(c[i], B[i][0]), B[i][1]) for i in range(3)])
            fp = s.headpos(fol, T) if fol else t if f in ('insert', 'well', 'up', 'pov') or not W else mean([s.headpos(w, T) for w in W]); fp = V((fp.x, min(fp.y, .05), fp.z)) if s.set == 'house' and c.y < 0 else fp; return c, t+n*.6, l, (fp-c).length
        s.cam = cam; s.ready = True
