# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
"""writes one staged shot as plain numbers: a small .json and a .bin that any renderer can play. y is up in there"""
import json, math, os, numpy as np
from .shot import Shot
from .places import LOOKS, LAMP
KEYS = '''browInnerUp browOuterUpLeft browOuterUpRight browDownLeft browDownRight mouthSmileLeft mouthSmileRight eyeWideLeft eyeWideRight mouthStretchLeft mouthStretchRight jawOpen mouthFrownLeft mouthFrownRight
 eyeSquintLeft eyeSquintRight cheekSquintLeft cheekSquintRight mouthUpperUpLeft mouthUpperUpRight mouthPressLeft mouthPressRight eyeBlinkLeft eyeBlinkRight noseSneerLeft noseSneerRight eyeLookDownLeft eyeLookDownRight
 viseme_aa viseme_E viseme_I viseme_O viseme_U viseme_PP viseme_nn viseme_DD viseme_TH viseme_RR viseme_SS viseme_kk viseme_FF'''.split()
IX = {k: i for i, k in enumerate(KEYS)}
def Y(p): x, y, z = p; return [round(x, 5), round(z, 5), round(-y, 5)]
def place(x, k=(1, 1, 1)): q, p = x.q, x.p; return [q.x, q.z, -q.y, q.w, p.x, p.z, -p.y, k[0], k[2], k[1]]
def shot(d, lips, out, at=None):
    """at = list of moments 0..1 (for single pictures); without it every frame of the shot"""
    s = Shot(d, lips); T = [s.t0+i/24 for i in range(s.N)] if at is None else [s.t0+(s.t1-s.t0)*u for u in at]; P = list(s.C.values()); n = len(T)
    bones = [np.empty((n, c.n, 7), 'f4') for c in P]; face = [np.zeros((n, len(KEYS)), 'f4') for _ in P]; items = {}; cam = []; lamps = []; beams = []; glow = []
    for i, t in enumerate(T):
        s.frame(t)
        for j, c in enumerate(P):
            m = c.moves(); bones[j][i] = np.stack([m[:, 0], m[:, 2], -m[:, 1], m[:, 3], m[:, 4], m[:, 6], -m[:, 5]], 1)
            for k, v in c.F.items():
                if k in IX: face[j][i, IX[k]] = max(0, min(1, v))
        for k, (x, sc) in s.things.items(): items.setdefault(k, np.zeros((n, 10), 'f4'))[i] = place(x, sc)
        p, q, l, fo = s.cam(t); cam.append([Y(p), Y(q), round(2*math.atan(18/l*9/16), 5), round(fo, 3)]); lamps.append([Y(x) for x in s.lamps]); beams.append([Y(p)+Y(d) for p, d in s.beams]); glow.append(s.glow(t))
    B = []; at_ = 0
    def put(a): nonlocal at_; B.append(a.tobytes()); r = [at_, int(a.size)]; at_ += len(B[-1]); return r
    M = dict(id=d['id'], n=n, f0=d['f0'], t=[round(t, 4) for t in T], len=s.N, set=s.set, light=d['light'], f=d['f'], thing=d.get('thing', ''), key=Y(s.key) if s.key is not None else None, cam=cam, lamps=lamps, beams=beams, glow=glow, inside=s.inside, look=LOOKS.get(s.set, ''), shine=[Y(x) for x in LAMP.get(s.set, [])], cost=s.cost, keys=KEYS,
             people=[dict(name=c.name, src=c.src, tint=c.tint, names=c.P.names, mid=round(c.hip, 3), bones=put(b), face=put(f)) for c, b, f in zip(P, bones, face)],
             items=[dict(prop=k[0], at=put(a)) for k, a in items.items()], still=[dict(prop=k, at=place(x, sc)) for k, x, sc in s.still],
             made=[dict(mat=m.mat, name=m.name, P=put(np.stack([m.P[:, 0], m.P[:, 2], -m.P[:, 1]], 1)), UV=put(np.stack([m.UV[:, 0], 1-m.UV[:, 1]], 1)), F=put(m.F.reshape(-1))) for m in s.made])
    os.makedirs(out, exist_ok=True); open(f"{out}/{d['id']}.bin", 'wb').write(b''.join(B)); json.dump(M, open(f"{out}/{d['id']}.json", 'w')); return s
