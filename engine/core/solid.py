# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
"""rays against walls and bodies, and the few shapes that are made fresh for a shot (quilt, rope, scarf)"""
import math, os, numpy as np
from .vec import V, noise
ASSETS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/assets'
class Solid:
    """triangles in boxes of boxes; what a ray or a point meets first"""
    LEAF = 96
    def __init__(s, P, F):
        T = np.asarray(P, 'f8')[F]; lo, hi = T.min(1), T.max(1); mid = (lo+hi)/2; order = np.arange(len(T)); s.nodes = []
        def build(a, b):
            i = order[a:b]; L, H = lo[i].min(0), hi[i].max(0); n = len(s.nodes); s.nodes.append(None)
            if b-a <= s.LEAF: s.nodes[n] = (L.tolist(), H.tolist(), a, b, None, None); return n
            c = mid[i]; ax = int(np.argmax(c.max(0)-c.min(0))); m = (b-a)//2; order[a:b] = i[np.argpartition(c[:, ax], m)]; l = build(a, a+m); r = build(a+m, b); s.nodes[n] = (L.tolist(), H.tolist(), a, b, l, r); return n
        if len(T): build(0, len(T))
        T = T[order]; s.a = T[:, 0]; s.u = T[:, 1]-T[:, 0]; s.w = T[:, 2]-T[:, 0]
    def ray(s, p, d, far=1e9):
        """distance to the first thing along d (length 1), or None"""
        if not s.nodes: return None
        o = tuple(p); d = tuple(d); inv = [1/x if abs(x) > 1e-12 else math.copysign(1e12, x) for x in d]; best = far; hit = None; D = np.array(d); O = np.array(o)
        def enter(n):
            L, H = s.nodes[n][0], s.nodes[n][1]; t0 = 0.; t1 = best
            for i in (0, 1, 2):
                a = (L[i]-o[i])*inv[i]; b = (H[i]-o[i])*inv[i]
                if a > b: a, b = b, a
                if a > t0: t0 = a
                if b < t1: t1 = b
                if t0 > t1: return None
            return t0
        t = enter(0); st = [(t, 0)] if t is not None else []
        while st:
            t, n = st.pop()
            if t > best: continue
            _, _, a, b, l, r = s.nodes[n]
            if l is None:
                U, W = s.u[a:b], s.w[a:b]; h = np.cross(D, W); det = (U*h).sum(1); ok = np.abs(det) > 1e-14; f = np.where(ok, 1/np.where(ok, det, 1), 0); q0 = O-s.a[a:b]; u = f*(q0*h).sum(1); q = np.cross(q0, U); v = f*(q@D); x = f*(W*q).sum(1); ok &= (u >= -1e-7) & (v >= -1e-7) & (u+v <= 1+1e-7) & (x > 1e-9) & (x < best)
                if ok.any(): best = hit = float(x[ok].min())
            else:
                c = [(q, m) for m in (l, r) for q in (enter(m),) if q is not None]; c.sort(reverse=True); st += c
        return hit
    def gap(s, p, far=9.):
        """distance from a point to the nearest surface, up to far"""
        o = tuple(p); O = np.array(o); best = far; st = [0] if s.nodes else []
        def box(n): L, H = s.nodes[n][0], s.nodes[n][1]; return math.sqrt(sum(max(L[i]-o[i], 0, o[i]-H[i])**2 for i in (0, 1, 2)))
        while st:
            n = st.pop()
            if box(n) >= best: continue
            _, _, a, b, l, r = s.nodes[n]
            if l is None: best = min(best, float(_near(O, s.a[a:b], s.u[a:b], s.w[a:b]).min()))
            else: st += sorted((l, r), key=box, reverse=True)
        return best
def _near(p, a, ab, ac):
    dot = lambda x, y: (x*y).sum(1); ap = p-a; d00, d01, d11 = dot(ab, ab), dot(ab, ac), dot(ac, ac); d20, d21 = dot(ap, ab), dot(ap, ac); den = np.maximum(d00*d11-d01*d01, 1e-18); v = (d11*d20-d01*d21)/den; w = (d00*d21-d01*d20)/den; inside = (v >= 0) & (w >= 0) & (v+w <= 1)
    best = np.where(inside, np.sqrt(((ap-v[:, None]*ab-w[:, None]*ac)**2).sum(1)), 1e9); bc = ac-ab
    for q0, e in ((a, ab), (a, ac), (a+ab, bc)): t = np.clip(dot(p-q0, e)/np.maximum(dot(e, e), 1e-18), 0, 1); best = np.minimum(best, np.sqrt(((p-q0-t[:, None]*e)**2).sum(1)))
    return best
_places = {}
def place(n):
    if n not in _places: z = np.load(f'{ASSETS}/places/{n}.npz'); _places[n] = Solid(z['V'], z['F'])
    return _places[n]
class Mesh:
    """points, triangles, picture coordinates and the name of a material"""
    def __init__(s, name, mat, P, F, UV): s.name, s.mat = name, mat; s.P = np.asarray(P, 'f4'); s.F = np.asarray(F, 'u4'); s.UV = np.asarray(UV, 'f4')
def rope(name, pts, r, seg=8, twist=60):
    P = []; U = []; F = []; L = 0; n = len(pts)
    for i, p in enumerate(pts):
        t = (pts[min(i+1, n-1)]-pts[max(i-1, 0)]).normalized(); a = t.cross(V((.3, 1, .1))).normalized(); b = t.cross(a); L += (p-pts[i-1]).length if i else 0
        for k in range(seg+1): g = 2*math.pi*k/seg; P.append(tuple(p+(a*math.cos(g)+b*math.sin(g))*r*(1+.16*math.cos(3*g+L*twist)))); U.append((k/seg*.3+i*.02, i/n*4))
    for i in range(n-1):
        for k in range(seg): a = i*(seg+1)+k; b = a+seg+1; F += [(a, a+1, b+1), (a, b+1, b)]
    return Mesh(name, 'weave', P, F, U)
def line(a, b, n): a, b = V(a), V(b); return [a+(b-a)*(i/n) for i in range(n+1)]
def quilt(bodies, box, cell=.035, lift=.02, edge=None, flat=.44):
    """a quilt laid over whoever is on the bed: it rests on them and hangs over the edge; edge = (x, y) under each chin, where the cloth begins"""
    x0, x1, y0, y1 = box; nx, ny = int((x1-x0)/cell), int((y1-y0)/cell); Y = y0+(y1-y0)*np.arange(2*ny+1)/(2*ny)
    def X0(y):
        o = np.full(np.shape(y), float(x0))
        for e, q in edge or []: o = np.maximum(o, x0+(e-x0)*np.clip(1.9-np.abs(np.asarray(y)-q)/.17, 0, 1))
        return o
    R = np.full((2*nx+1, 2*ny+1), flat)
    for v, f in bodies: _top(R, v, f, lambda x, y: ((x-X0(y))/(x1-X0(y))*2*nx, (y-y0)/(y1-y0)*2*ny))
    P = np.pad(R, 2, mode='edge'); H = np.max([P[a:a+2*nx+1, b:b+2*ny+1] for a in range(5) for b in range(5)], 0)[::2, ::2]; G = H.copy(); near = lambda P: P[:-2, 1:-1]+P[2:, 1:-1]+P[1:-1, :-2]+P[1:-1, 2:]
    for _ in range(26): G = np.maximum(near(np.pad(G, 1, mode='edge'))/4, H)
    for _ in range(5): G = (near(np.pad(G, 1, mode='edge'))+2*G)/6
    Q = np.zeros((nx+1, ny+9, 3)); U = np.zeros((nx+1, ny+9, 2)); hem = float(X0(y0))
    for i in range(nx+1):
        for j in range(-8, ny+1):
            U[i, j+8] = (i*cell*.78, j*cell*.78)
            if j >= 0: y = y0+(y1-y0)*j/ny; a = float(X0(y)); x = a+(x1-a)*i/nx; w = noise((x*3.2, y*3.2, 1))*.012+noise((x*9, y*7, 4))*.006; Q[i, j+8] = (x+w, y, G[i, j]+lift+w)
            else: q = -j; x = hem+(x1-hem)*i/nx; f = math.sin(x*22)*.012*q/8+noise((x*5, q*.3, 2))*.02*q/8; Q[i, j+8] = (x, y0-.03*min(1, q/2)-f*.8-.006*q, G[i, 0]+lift-q*.034)
    a = Q[1:-1, 1:-1]*0; N = np.zeros_like(Q); du = np.gradient(Q, axis=0); dv = np.gradient(Q, axis=1); N = np.cross(du, dv); N /= np.maximum(1e-9, np.linalg.norm(N, axis=2))[:, :, None]; m = ny+9; top = Q.reshape(-1, 3); low = (Q-N*.022).reshape(-1, 3); n = len(top); F = []; g = lambda i, j: i*m+j
    for i in range(nx):
        for j in range(m-1): F += [(g(i, j), g(i+1, j), g(i+1, j+1)), (g(i, j), g(i+1, j+1), g(i, j+1)), (n+g(i, j), n+g(i+1, j+1), n+g(i+1, j)), (n+g(i, j), n+g(i, j+1), n+g(i+1, j+1))]
    rim = [(g(i+1, 0), g(i, 0)) for i in range(nx)]+[(g(i, m-1), g(i+1, m-1)) for i in range(nx)]+[(g(0, j), g(0, j+1)) for j in range(m-1)]+[(g(nx, j+1), g(nx, j)) for j in range(m-1)]
    for p, q in rim: F += [(p, q, n+q), (p, n+q, n+p)]
    u = U.reshape(-1, 2); return Mesh('quilt', 'quilt', np.concatenate([top, low]), F, np.concatenate([u, u]))
def _top(R, v, f, to):
    """the highest point over every knot of a grid"""
    g, h = to(v[:, 0], v[:, 1]); A = np.stack([g, h, v[:, 2]], 1)[f]; lo = np.ceil(A[:, :, :2].min(1)).astype(int); hi = np.floor(A[:, :, :2].max(1)).astype(int); k = (hi >= lo).all(1) & (hi >= 0).all(1) & (lo[:, 0] < R.shape[0]) & (lo[:, 1] < R.shape[1]); A, lo, hi = A[k], lo[k], hi[k]
    if not len(A): return
    for di in range(int((hi-lo)[:, 0].max())+1):
        for dj in range(int((hi-lo)[:, 1].max())+1):
            i, j = lo[:, 0]+di, lo[:, 1]+dj; m = (i <= hi[:, 0]) & (j <= hi[:, 1]) & (i >= 0) & (j >= 0) & (i < R.shape[0]) & (j < R.shape[1])
            if not m.any(): continue
            a, b, c = A[m, 0], A[m, 1], A[m, 2]; px, py = i[m], j[m]; d = (b[:, 1]-c[:, 1])*(a[:, 0]-c[:, 0])+(c[:, 0]-b[:, 0])*(a[:, 1]-c[:, 1]); ok = np.abs(d) > 1e-12; d = np.where(ok, d, 1); u = ((b[:, 1]-c[:, 1])*(px-c[:, 0])+(c[:, 0]-b[:, 0])*(py-c[:, 1]))/d; w = ((c[:, 1]-a[:, 1])*(px-c[:, 0])+(a[:, 0]-c[:, 0])*(py-c[:, 1]))/d; ok &= (u >= -1e-6) & (w >= -1e-6) & (u+w <= 1+1e-6); np.maximum.at(R, (px[ok], py[ok]), (u*a[:, 2]+w*b[:, 2]+(1-u-w)*c[:, 2])[ok])
