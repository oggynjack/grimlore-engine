# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
"""a person: bones, and acting in plain words. Everything is worked out from the packed skeleton in assets/people"""
import math, os, numpy as np
from .vec import V, Q, X, about, between, from_axes, euler, noise
HERE = os.path.dirname(os.path.abspath(__file__)); ASSETS = os.path.dirname(HERE)+'/assets'
def both(**k): return {a+s: v for a, v in k.items() for s in ('Left', 'Right')}
FACE = dict(
 calm=dict(browInnerUp=.25, **both(mouthSmile=.06)),
 fear=dict(browInnerUp=.95, jawOpen=.10, **both(browOuterUp=.35, eyeWide=.75, mouthStretch=.25, mouthFrown=.25)),
 sad=dict(browInnerUp=.9, **both(mouthFrown=.45, eyeSquint=.25)),
 smile=dict(browInnerUp=.2, **both(mouthSmile=.75, cheekSquint=.5, eyeSquint=.3)),
 laugh=dict(browInnerUp=.35, jawOpen=.42, **both(mouthSmile=.95, cheekSquint=.8, eyeSquint=.7, mouthUpperUp=.3)),
 surprise=dict(browInnerUp=.8, jawOpen=.2, **both(browOuterUp=.7, eyeWide=.6)),
 worry=dict(browInnerUp=.8, **both(mouthPress=.3, mouthFrown=.25, eyeSquint=.15)),
 asleep=dict(browInnerUp=.1, **both(eyeBlink=1)),
 cry=dict(browInnerUp=1, jawOpen=.08, **both(mouthFrown=.7, eyeSquint=.6, mouthStretch=.35, cheekSquint=.3)),
 empty=both(eyeWide=.22, mouthSmile=.16),
 anger=both(browDown=.8, eyeSquint=.3, mouthPress=.5, noseSneer=.3),
 numb=dict(browInnerUp=.35, **both(eyeBlink=.22, mouthFrown=.15)))
def mixf(a, b, u): return {k: a.get(k, 0)*(1-u)+b.get(k, 0)*u for k in set(a) | set(b)}
_packs = {}
class Pack:
    """what never changes about a person: read once"""
    def __init__(s, name):
        z = np.load(f'{ASSETS}/people/{name}.npz'); s.names = [str(x) for x in z['names']]; s.ix = {n: i for i, n in enumerate(s.names)}; s.parent = [int(x) for x in z['parent']]; s.H = float(z['height'])
        s.rest = [X(from_axes(m[:3, :3].tolist()), V(m[:3, 3])) for m in z['rest']]; s.rinv = [r.inv() for r in s.rest]; s.rel = [s.rest[i] if p < 0 else s.rinv[p] @ s.rest[i] for i, p in enumerate(s.parent)]
        n = len(s.names); s.under = [[] for _ in range(n)]
        for i in range(n):
            p = s.parent[i]
            while p >= 0: s.under[p].append(i); p = s.parent[p]
        s.V = z['V'].astype('f8'); s.F = z['F']; s.J = z['J'].astype(int); s.Wt = z['W'].astype('f8'); s.cloth = z['cloth']
def pack(n):
    if n not in _packs: _packs[n] = Pack(n)
    return _packs[n]
SIDES = (('L', 1), ('R', -1))
class Body:
    def __init__(s, name, src, tint=None):
        s.name, s.src, s.tint = name, src, tint; P = s.P = pack(src); s.H = P.H; s.k = P.H/1.6; s.n = len(P.names); s.basis = [None]*s.n; s.cache = [None]*s.n; s.F = {}; s.seed = sum(map(ord, name)); s.W = X()
        s.sh = s.B('upperarm01.L'); s.hd = s.B('head'); s.hip = s.B('upperleg01.L').z
    # ---- bones
    def B(s, n): return s.P.rest[s.P.ix[n]].p
    def pose(s, i):
        """where a bone is now, in the person's own space"""
        c = s.cache[i]
        if c is None:
            p = s.P.parent[i]; c = s.P.rel[i] if p < 0 else s.pose(p) @ s.P.rel[i]
            if s.basis[i] is not None: c = c @ s.basis[i]
            s.cache[i] = c
        return c
    def at_bone(s, n): return s.pose(s.P.ix[n])
    def head(s, n): return s.pose(s.P.ix[n]).p
    def put(s, i, b):
        s.basis[i] = b; s.cache[i] = None
        for j in s.P.under[i]: s.cache[j] = None
    def turn_to(s, i, q):
        p = s.P.parent[i]; base = s.P.rel[i] if p < 0 else s.pose(p) @ s.P.rel[i]; b = s.basis[i]; s.put(i, X((base.q.inv() @ q).unit(), b.p if b else V()))
    def aim(s, n, d, roll=0):
        """turn a bone so that it points along d, keeping its natural twist"""
        i = s.P.ix[n]; q = s.pose(i).q; d = V(d).normalized(); r = between(q @ V((0, 1, 0)), d) @ q; s.turn_to(i, about(d, math.degrees(roll)) @ r if roll else r)
    def turn(s, n, yaw=0, pitch=0, tilt=0):
        """degrees: yaw to its left, pitch down, tilt to its left"""
        i = s.P.ix[n]; q = s.pose(i).q; r = q
        if tilt: r = about('Y', tilt) @ r
        if pitch: r = about('X', pitch) @ r
        if yaw: r = about('Z', yaw) @ r
        s.turn_to(i, r)
    def arm(s, sd, hand, pole=(0, .5, -1), point=None, roll=0):
        """the wrist goes to hand, the elbow towards pole"""
        U, L, R = 'upperarm01.'+sd, 'lowerarm01.'+sd, 'wrist.'+sd
        for q in ('upperarm02.', 'lowerarm02.'): s.put(s.P.ix[q+sd], None)
        A, E, W = s.head(U), s.head(L), s.head(R); a = (E-A).length; c = (W-E).length; D = V(hand)-A; l = min(D.length, (a+c)*.995); D = D.normalized(); x = (a*a-c*c+l*l)/(2*l); h = math.sqrt(max(0, a*a-x*x)); p = V(pole); p = (p-D*p.dot(D)).normalized()
        el = A+D*x+p*h; wr = A+D*l; s.aim(U, el-A); s.aim(L, wr-s.head(L))
        if point is not None: s.aim(R, point, roll)
    def curl(s, sd, amt=.35, thumb=.2):
        for f in range(1, 6):
            for j in range(1, 4):
                i = s.P.ix.get(f'finger{f}-{j}.{sd}')
                if i is not None: s.put(i, X(about('X', math.degrees(thumb if f == 1 else amt*(1+.1*f)))))
    def rest(s): s.basis = [None]*s.n; s.cache = [None]*s.n; s.F = {}
    # ---- acting
    def at(s, x, y, z=0, yaw=0, lie=False): s.W = X(about('Z', yaw) @ about('X', -90) if lie else about('Z', yaw), V((x, y, z)))
    def height(s, z): s.W = X(s.W.q, V((s.W.p.x, s.W.p.y, z)))
    def idle(s, t, amp=1):
        n = lambda f, q: noise((t*f, s.seed*1.37+q, 0)); s.turn('spine03', n(.25, 1)*1.2*amp, math.sin(t*2*math.pi/3.6+s.seed)*.7*amp, n(.2, 2)*.8*amp)
    def arms(s, spread=.250, fw=-.07, curl=.32):
        for sd, x in SIDES: s.arm(sd, (x*spread*s.k, s.sh.y+fw*s.k, s.sh.z-.50*s.k), (x*.9, .8, -.2), point=(x*.05, -.12, -1)); s.curl(sd, curl)
    def hand(s, sd, p, pole=None, point=None, curl=.35, roll=0):
        s.arm(sd, s.W.inv() @ V(p), pole or ((.7 if sd == 'L' else -.7), .5, -1), None if point is None else s.W.q.inv() @ V(point), roll); s.curl(sd, curl)
    def look(s, p, w=.65, eyes=1, extra=(0, 0, 0)):
        d = s.W.inv() @ V(p)-(s.head('head')+V((0, -.05, .06))*s.k); yaw = math.degrees(math.atan2(d.x, -d.y)); pit = -math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))); yaw = max(-75, min(75, yaw)); pit = max(-50, min(55, pit))
        s.turn('neck01', yaw*w*.35+extra[0]*.4, pit*w*.35+extra[1]*.4, extra[2]*.4); s.turn('head', yaw*w*.65+extra[0]*.6, pit*w*.65+extra[1]*.6, extra[2]*.6)
        ey = max(-26, min(26, yaw*(1-w)))*eyes; ep = max(-18, min(20, pit*(1-w)))*eyes
        for e in ('eye.L', 'eye.R'): s.turn(e, ey, ep)
        if ep > 0: s.F['eyeLookDownLeft'] = s.F['eyeLookDownRight'] = min(1, ep/22)
    def face(s, d):
        for a, b in d.items(): s.F[a] = s.F.get(a, 0)+b
    def blink(s, t, every=3.1, off=0):
        u = (t+off+s.seed*.37) % every; v = max(0, 1-abs(u-.09)/.09)
        for q in ('eyeBlinkLeft', 'eyeBlinkRight'): s.F[q] = max(s.F.get(q, 0), v)
    def sit(s, seat):
        """thighs forward, shins down; the hips come to seat height"""
        for sd, x in SIDES: s.aim('upperleg01.'+sd, (x*.14, -1, -.12)); s.aim('lowerleg01.'+sd, (x*.03, -.06, -1)); s.aim('foot.'+sd, (x*.05, -1, -.35))
        s.height(seat-s.hip+.055*s.k)
    def walk(s, t, sp=1.0, step=.42, stiff=.5):
        """slow walk; the feet stay planted. t = seconds walked"""
        k = s.k; ph = t*sp/(2*step*k); s.turn('spine03', math.sin(2*math.pi*ph)*3*stiff, 2, math.cos(2*math.pi*ph)*1.5*stiff)
        for sd, x, o in (('L', 1, 0), ('R', -1, .5)):
            u = (ph+o) % 1; st = step*k
            if u < .6: y = -st/2+st*1.2*(u/.6)-.1*st; z = 0; hl = max(0, (u-.42)/.18)*.05*k
            else: v = (u-.6)/.4; vv = v*v*(3-2*v); y = st*.6-st*1.2*vv; z = math.sin(math.pi*v)*.055*k; hl = (1-v)*.05*k
            hp, kn0, f0 = s.B('upperleg01.'+sd), s.B('lowerleg01.'+sd), s.B('foot.'+sd); ft = V((hp.x*.85, f0.y+y, f0.z+z+hl)); A = s.head('upperleg01.'+sd); a = (kn0-hp).length; c = (f0-kn0).length; D = ft-A; l = min(D.length, (a+c)*.999); D = D.normalized(); q = (a*a-c*c+l*l)/(2*l); h = math.sqrt(max(0, a*a-q*q)); kn = A+D*q+V((0, -1, 0))*h
            s.aim('upperleg01.'+sd, kn-A); s.aim('lowerleg01.'+sd, ft-s.head('lowerleg01.'+sd)); s.aim('foot.'+sd, (x*.08, -1, -.42-(hl/k)*5))
        for sd, x, o in (('L', 1, .5), ('R', -1, 0)): sw = math.sin(2*math.pi*(ph+o)+.6)*.07*stiff*2; s.arm(sd, (x*.235*k, s.sh.y+(-.05-sw)*k, s.sh.z-.50*k), (x*.9, .8, -.2), point=(x*.05, -.12, -1)); s.curl(sd, .3)
    # ---- for blending two poses, and for the picture
    def snap(s): return list(s.basis), s.W, dict(s.F)
    def blend(s, a, b):
        """from the kept pose a to the present one; b = 0..1"""
        I = X()
        for i in range(s.n):
            p, q = a[0][i], s.basis[i]
            if p is None and q is None: continue
            p, q = p or I, q or I; s.basis[i] = X(p.q.slerp(q.q, b), p.p.lerp(q.p, b))
        s.cache = [None]*s.n; s.W = X(a[1].q.slerp(s.W.q, b), a[1].p.lerp(s.W.p, b)); s.F = mixf(a[2], s.F, b)
    def moves(s):
        """for every bone the move from the rest pose to now, in the world: n x 7 (turn x y z w, shift x y z)"""
        o = np.empty((s.n, 7))
        for i in range(s.n): m = s.W @ s.pose(i) @ s.P.rinv[i]; o[i] = (m.q.x, m.q.y, m.q.z, m.q.w, m.p.x, m.p.y, m.p.z)
        return o
    def skin(s, cloth=True):
        """the body as points and triangles in the world"""
        m = s.moves(); x, y, z, w = m[:, 0], m[:, 1], m[:, 2], m[:, 3]
        R = np.stack([1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w), 2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w), 2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)], 1).reshape(-1, 3, 3); P = s.P; A = np.concatenate([R, m[:, 4:, None]], 2); M = np.einsum('vj,vjab->vab', P.Wt, A[P.J]); v = np.einsum('vab,vb->va', M[:, :, :3], P.V)+M[:, :, 3]
        return v, P.F if cloth else P.F[P.cloth == 0]
