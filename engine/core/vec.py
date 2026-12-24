# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
"""small vector maths for the stage: points, turns, soft noise. x to the right, y away, z up; angles as in the script"""
import math
class V:
    __slots__ = ('x', 'y', 'z')
    def __init__(s, p=(0., 0., 0.)): s.x, s.y, s.z = (float(p[0]), float(p[1]), float(p[2]) if len(p) > 2 else 0.)
    def __iter__(s): yield s.x; yield s.y; yield s.z
    def __len__(s): return 3
    def __getitem__(s, i): return (s.x, s.y, s.z)[i]
    def __repr__(s): return f'V({s.x:.4f}, {s.y:.4f}, {s.z:.4f})'
    def __add__(s, o): return V((s.x+o.x, s.y+o.y, s.z+o.z))
    def __sub__(s, o): return V((s.x-o.x, s.y-o.y, s.z-o.z))
    def __mul__(s, k): return V((s.x*k, s.y*k, s.z*k))
    __rmul__ = __mul__
    def __truediv__(s, k): return V((s.x/k, s.y/k, s.z/k))
    def __neg__(s): return V((-s.x, -s.y, -s.z))
    def dot(s, o): return s.x*o.x+s.y*o.y+s.z*o.z
    def cross(s, o): return V((s.y*o.z-s.z*o.y, s.z*o.x-s.x*o.z, s.x*o.y-s.y*o.x))
    @property
    def length(s): return math.sqrt(s.x*s.x+s.y*s.y+s.z*s.z)
    def normalized(s): l = s.length; return V((s.x/l, s.y/l, s.z/l)) if l > 1e-12 else V()
    def lerp(s, o, u): return V((s.x+(o.x-s.x)*u, s.y+(o.y-s.y)*u, s.z+(o.z-s.z)*u))
    def copy(s): return V((s.x, s.y, s.z))
    def flat(s): return V((s.x, s.y, 0))
class Q:
    """a turn, as a unit quaternion (w, x, y, z)"""
    __slots__ = ('w', 'x', 'y', 'z')
    def __init__(s, q=(1., 0., 0., 0.)): s.w, s.x, s.y, s.z = q
    def __iter__(s): yield s.w; yield s.x; yield s.y; yield s.z
    def __repr__(s): return f'Q({s.w:.4f}, {s.x:.4f}, {s.y:.4f}, {s.z:.4f})'
    def __matmul__(a, b):
        if isinstance(b, V):
            x, y, z, w = a.x, a.y, a.z, a.w; tx = 2*(y*b.z-z*b.y); ty = 2*(z*b.x-x*b.z); tz = 2*(x*b.y-y*b.x)
            return V((b.x+w*tx+y*tz-z*ty, b.y+w*ty+z*tx-x*tz, b.z+w*tz+x*ty-y*tx))
        return Q((a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z, a.w*b.x+a.x*b.w+a.y*b.z-a.z*b.y, a.w*b.y-a.x*b.z+a.y*b.w+a.z*b.x, a.w*b.z+a.x*b.y-a.y*b.x+a.z*b.w))
    def inv(s): return Q((s.w, -s.x, -s.y, -s.z))
    def dot(s, o): return s.w*o.w+s.x*o.x+s.y*o.y+s.z*o.z
    def unit(s): l = math.sqrt(s.dot(s)) or 1; return Q((s.w/l, s.x/l, s.y/l, s.z/l))
    def slerp(a, b, u):
        c = a.dot(b); g = 1
        if c < 0: c = -c; g = -1
        if c > .9999: p, q = 1-u, u
        else: h = math.acos(c); k = math.sin(h); p, q = math.sin((1-u)*h)/k, math.sin(u*h)/k
        q *= g; return Q((a.w*p+b.w*q, a.x*p+b.x*q, a.y*p+b.y*q, a.z*p+b.z*q)).unit()
    def pitch_free(s): return s
def about(axis, deg):
    """turn round 'X', 'Y', 'Z' or a direction, in degrees"""
    h = math.radians(deg)/2; c, k = math.cos(h), math.sin(h)
    if axis == 'X': return Q((c, k, 0., 0.))
    if axis == 'Y': return Q((c, 0., k, 0.))
    if axis == 'Z': return Q((c, 0., 0., k))
    a = V(axis).normalized(); return Q((c, a.x*k, a.y*k, a.z*k))
def euler(x, y, z):
    """radians, first round x, then y, then z"""
    d = math.degrees; return about('Z', d(z)) @ about('Y', d(y)) @ about('X', d(x))
def between(a, b):
    """the shortest turn from direction a to direction b"""
    a, b = a.normalized(), b.normalized(); c = a.dot(b)
    if c < -.999999: n = a.cross(V((1, 0, 0)) if abs(a.x) < .8 else V((0, 1, 0))); return about(n, 180)
    n = a.cross(b); return Q((1+c, n.x, n.y, n.z)).unit()
def from_axes(m):
    """3x3 rows to a turn"""
    (a, b, c), (d, e, f), (g, h, i) = m; t = a+e+i
    if t > 0: s = math.sqrt(t+1)*2; q = (s/4, (h-f)/s, (c-g)/s, (d-b)/s)
    elif a > e and a > i: s = math.sqrt(1+a-e-i)*2; q = ((h-f)/s, s/4, (b+d)/s, (c+g)/s)
    elif e > i: s = math.sqrt(1+e-a-i)*2; q = ((c-g)/s, (b+d)/s, s/4, (f+h)/s)
    else: s = math.sqrt(1+i-a-e)*2; q = ((d-b)/s, (c+g)/s, (f+h)/s, s/4)
    return Q(q).unit()
class X:
    """a place: turn q, then move p"""
    __slots__ = ('q', 'p')
    def __init__(s, q=None, p=None): s.q = q or Q(); s.p = p or V()
    def __matmul__(a, b):
        if isinstance(b, V): return a.q @ b + a.p
        return X(a.q @ b.q, a.q @ b.p + a.p)
    def inv(s): q = s.q.inv(); return X(q, q @ (-s.p))
def K(t, *k):
    if t <= k[0][0]: return k[0][1]
    for (a, x), (b, y) in zip(k, k[1:]):
        if t <= b: u = ease((t-a)/(b-a)); return x+(y-x)*u
    return k[-1][1]
def ease(u): u = max(0., min(1., u)); return u*u*(3-2*u)
def wrap(a): return (a+180) % 360-180
def yaw_to(p, q): return math.degrees(math.atan2(q[0]-p[0], -(q[1]-p[1])))
# soft noise in -1..1, the same on every computer (gradient noise on a hashed grid)
def _h(i, j, k): n = (i*374761393+j*668265263+k*2147483647+1013904223) & 0xffffffff; n = ((n ^ (n >> 13))*1274126177) & 0xffffffff; return (n ^ (n >> 16)) & 15
_G = ((1, 1, 0), (-1, 1, 0), (1, -1, 0), (-1, -1, 0), (1, 0, 1), (-1, 0, 1), (1, 0, -1), (-1, 0, -1), (0, 1, 1), (0, -1, 1), (0, 1, -1), (0, -1, -1), (1, 1, 0), (-1, 1, 0), (0, -1, 1), (0, -1, -1))
def noise(p):
    x, y, z = p; i, j, k = math.floor(x), math.floor(y), math.floor(z); x -= i; y -= j; z -= k; f = lambda t: t*t*t*(t*(t*6-15)+10); u, v, w = f(x), f(y), f(z); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                g = _G[_h(i+a, j+b, k+c)]; o += (u if a else 1-u)*(v if b else 1-v)*(w if c else 1-w)*(g[0]*(x-a)+g[1]*(y-b)+g[2]*(z-c))
    return o
