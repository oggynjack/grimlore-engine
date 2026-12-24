# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
from sets import *
from mathutils import Euler


def _merge_bm(dst, src):
    vmap = {v: dst.verts.new(v.co) for v in src.verts}
    suv = src.loops.layers.uv.active
    duv = dst.loops.layers.uv.verify() if suv else None
    for f in src.faces:
        nf = dst.faces.new([vmap[v] for v in f.verts])
        if suv:
            for l0, l1 in zip(f.loops, nf.loops):
                l1[duv].uv = l0[suv].uv
    src.free()


def _tube(bm, pts, radii, seg=8, cap0=True, cap1=True, wobble=0.0, seed=0.0, uv_scale=1.0, aspect=1.0):
    clean_pts = []
    clean_rad = []
    for p, r in zip(pts, radii):
        vp = Vector(p)
        if not clean_pts or (vp - clean_pts[-1]).length > 1e-5:
            clean_pts.append(vp)
            clean_rad.append(max(0.0015, float(r)))
    n = len(clean_pts)
    if n < 2:
        return
    uv = bm.loops.layers.uv.verify()
    t_prev = (clean_pts[1] - clean_pts[0]).normalized()
    ref = Vector((1.0, 0.0, 0.0)) if abs(t_prev.x) < 0.8 else Vector((0.0, 1.0, 0.0))
    u = t_prev.cross(ref).normalized()
    rings = []
    cum_len = 0.0
    lens = [0.0]
    for i in range(1, n):
        cum_len += (clean_pts[i] - clean_pts[i - 1]).length
        lens.append(cum_len)
    for i in range(n):
        if i == 0:
            ti = (clean_pts[1] - clean_pts[0]).normalized()
        elif i == n - 1:
            ti = (clean_pts[n - 1] - clean_pts[n - 2]).normalized()
        else:
            d = clean_pts[i + 1] - clean_pts[i - 1]
            ti = d.normalized() if d.length > 1e-5 else (clean_pts[i + 1] - clean_pts[i]).normalized()
        if i > 0:
            rot = t_prev.rotation_difference(ti)
            u = (rot @ u).normalized()
        v = ti.cross(u).normalized()
        t_prev = ti
        r = clean_rad[i]
        ring = []
        for k in range(seg):
            a = 2.0 * math.pi * k / seg
            ca, sa = math.cos(a), math.sin(a)
            rk = r
            if wobble:
                rk *= 1.0 + wobble * noise.noise((ca * 2.0 + seed, sa * 2.0, i * 0.7 + seed))
            co = clean_pts[i] + u * (ca * rk) + v * (sa * rk * aspect)
            ring.append(bm.verts.new(co))
        rings.append(ring)
    r_uv = max(0.12, clean_rad[0] * 6.0) * uv_scale
    for i in range(n - 1):
        for k in range(seg):
            kn = (k + 1) % seg
            f = bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
            for lp, (uk, vi) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                lp[uv].uv = (uk / seg * r_uv + seed, lens[vi] * uv_scale)
    if cap0:
        f = bm.faces.new(rings[0][::-1])
        for lp in f.loops:
            lp[uv].uv = (0.5, 0.5)
    if cap1:
        f = bm.faces.new(rings[-1])
        for lp in f.loops:
            lp[uv].uv = (0.5, 0.5)


def _lathe_bm(bm, prof, seg=20, loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0), wob=0.0, seed=0.0, uvs=1.0, cap_ends=False):
    clean = []
    for r, z in prof:
        r = max(0.001, float(r))
        z = float(z)
        if not clean or abs(r - clean[-1][0]) + abs(z - clean[-1][1]) > 1e-5:
            clean.append((r, z))
    if len(clean) < 2:
        return
    src = bmesh.new()
    uv = src.loops.layers.uv.verify()
    rings = []
    for i, (r, z) in enumerate(clean):
        ring = []
        for k in range(seg):
            a = 2.0 * math.pi * k / seg
            ca, sa = math.cos(a), math.sin(a)
            rk = r
            zk = z
            if wob and r > 0.005:
                nval = noise.noise((ca * 2.2 + seed, sa * 2.2, z * 3.5 + seed))
                rk *= 1.0 + wob * nval
                zk += wob * 0.15 * r * noise.noise((ca * 1.5, sa * 1.5 + seed, z * 2.0))
            ring.append(src.verts.new((ca * rk, sa * rk, zk)))
        rings.append(ring)
    for i in range(len(clean) - 1):
        for k in range(seg):
            kn = (k + 1) % seg
            f = src.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
            for lp, (uk, vi) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                lp[uv].uv = (uk / seg * 2.0 * uvs, vi / len(clean) * uvs)
    if cap_ends:
        f0 = src.faces.new(rings[0][::-1])
        f1 = src.faces.new(rings[-1])
        for f in (f0, f1):
            for lp in f.loops:
                lp[uv].uv = (0.5, 0.5)
    m = Matrix.Translation(loc) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(src, matrix=m, verts=src.verts[:])
    _merge_bm(bm, src)


def _blob(bm, center, size, cuts=2, disp=0.14, freq=2.8, seed=0.0, rot=(0.0, 0.0, 0.0), sphere=0.35, flat_bottom=False):
    src = bmesh.new()
    bmesh.ops.create_cube(src, size=1.0)
    if cuts > 0:
        bmesh.ops.subdivide_edges(src, edges=src.edges[:], cuts=cuts, use_grid_fill=True)
    svec = Vector((seed * 7.3, seed * 3.1, seed * 5.7))
    sx, sy, sz = size
    for v in src.verts:
        c = v.co * 2.0
        q = c.normalized() * 1.15 if c.length > 1e-6 else Vector((0.0, 0.0, 1.0))
        c = c * (1.0 - sphere) + q * sphere
        w = Vector((c.x * sx * 0.5, c.y * sy * 0.5, c.z * sz * 0.5))
        n = noise.noise(w * freq + svec) * disp + noise.noise(w * (freq * 2.4) + svec) * (disp * 0.35)
        w += (c.normalized() if c.length > 1e-6 else Vector((0.0, 0.0, 1.0))) * n * min(size)
        v.co = w
    m = Euler(rot, 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(src, matrix=m, verts=src.verts[:])
    if flat_bottom:
        min_z = min(v.co.z for v in src.verts)
        bmesh.ops.translate(src, vec=(center[0], center[1], center[2] - min_z), verts=src.verts[:])
    else:
        bmesh.ops.translate(src, vec=center, verts=src.verts[:])
    _merge_bm(bm, src)


def _box_bm(bm, size, center=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0), bev=0.0, cuts=0, wob=0.0, seed=0.0):
    src = bmesh.new()
    bmesh.ops.create_cube(src, size=1.0)
    sx, sy, sz = size
    for v in src.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    if bev > 0.0:
        bmesh.ops.bevel(src, geom=src.edges[:], offset=min(bev, min(size) * 0.4), segments=1, affect='EDGES')
    if cuts > 0:
        edges = [e for e in src.edges if e.calc_length() > 0.06]
        if edges:
            bmesh.ops.subdivide_edges(src, edges=edges, cuts=cuts, use_grid_fill=True)
    if wob > 0.0:
        src.normal_update()
        svec = Vector((seed * 3.1, seed * 1.7, seed * 4.3))
        for v in src.verts:
            v.co += v.normal * (noise.noise(v.co * 2.5 + svec) * wob + noise.noise(v.co * 6.0 + svec) * wob * 0.35)
    m = Matrix.Translation(center) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(src, matrix=m, verts=src.verts[:])
    _merge_bm(bm, src)


def _shell_grid(bm, grid, thickness=0.004, uvs=1.0):
    nx = len(grid) - 1
    ny = len(grid[0]) - 1
    src = bmesh.new()
    uv = src.loops.layers.uv.verify()
    T = [[None] * (ny + 1) for _ in range(nx + 1)]
    B = [[None] * (ny + 1) for _ in range(nx + 1)]
    for i in range(nx + 1):
        for j in range(ny + 1):
            p = Vector(grid[i][j])
            pi0 = Vector(grid[max(0, i - 1)][j])
            pi1 = Vector(grid[min(nx, i + 1)][j])
            pj0 = Vector(grid[i][max(0, j - 1)])
            pj1 = Vector(grid[i][min(ny, j + 1)])
            n = (pi1 - pi0).cross(pj1 - pj0)
            n = n.normalized() if n.length > 1e-6 else Vector((0.0, 0.0, 1.0))
            T[i][j] = src.verts.new(p + n * (thickness * 0.5))
            B[i][j] = src.verts.new(p - n * (thickness * 0.5))
    for i in range(nx):
        for j in range(ny):
            f1 = src.faces.new((T[i][j], T[i + 1][j], T[i + 1][j + 1], T[i][j + 1]))
            f2 = src.faces.new((B[i][j], B[i][j + 1], B[i + 1][j + 1], B[i + 1][j]))
            for lp, (u, v) in zip(f1.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uv].uv = (u / nx * uvs, v / ny * uvs)
            for lp, (u, v) in zip(f2.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                lp[uv].uv = (u / nx * uvs, v / ny * uvs)
    for i in range(nx):
        src.faces.new((T[i][0], B[i][0], B[i + 1][0], T[i + 1][0]))
        src.faces.new((T[i + 1][ny], B[i + 1][ny], B[i][ny], T[i][ny]))
    for j in range(ny):
        src.faces.new((T[0][j + 1], B[0][j + 1], B[0][j], T[0][j]))
        src.faces.new((T[nx][j], B[nx][j], B[nx][j + 1], T[nx][j + 1]))
    bmesh.ops.recalc_face_normals(src, faces=src.faces[:])
    _merge_bm(bm, src)


def _add_leaf_card(bm, center, normal_dir, tangent_dir, length, width, arch=0.015):
    n = normal_dir.normalized()
    t = tangent_dir.normalized()
    if abs(t.dot(n)) > 0.95:
        t = n.cross(Vector((0.0, 0.0, 1.0)) if abs(n.z) < 0.9 else Vector((1.0, 0.0, 0.0))).normalized()
    side = n.cross(t).normalized()
    t = side.cross(n).normalized()
    p0 = center - t * (length * 0.45)
    p1 = center + side * (width * 0.5) + n * arch
    p2 = center + t * (length * 0.55) - n * (arch * 0.5)
    p3 = center - side * (width * 0.5) + n * arch
    v0 = bm.verts.new(p0)
    v1 = bm.verts.new(p1)
    v2 = bm.verts.new(p2)
    v3 = bm.verts.new(p3)
    f1 = bm.faces.new((v0, v1, v2))
    f2 = bm.faces.new((v0, v2, v3))
    uv = bm.loops.layers.uv.verify()
    for lp, uvc in zip(f1.loops, ((0.5, 0.0), (1.0, 0.5), (0.5, 1.0))):
        lp[uv].uv = uvc
    for lp, uvc in zip(f2.loops, ((0.5, 0.0), (0.5, 1.0), (0.0, 0.5))):
        lp[uv].uv = uvc


def khejri(seed=0):
    rng = random.Random(seed)
    s_off = rng.uniform(0.0, 80.0)
    bm_wood = bmesh.new()
    bm_l1 = bmesh.new()
    bm_l2 = bmesh.new()
    bm_l3 = bmesh.new()
    leaf_bms = (bm_l1, bm_l2, bm_l3)

    # Trunk from z=0 up to ~1.65 m with slight desert wind lean
    lean_x = rng.uniform(-0.18, 0.18)
    lean_y = rng.uniform(-0.18, 0.18)
    trunk_pts = []
    trunk_r = []
    top_z = rng.uniform(1.45, 1.75)
    for i in range(9):
        t = i / 8.0
        z = t * top_z
        wx = lean_x * (t ** 1.3) + noise.noise((t * 2.5, s_off, 1.2)) * 0.11 * math.sin(t * math.pi * 0.8)
        wy = lean_y * (t ** 1.3) + noise.noise((t * 2.5, s_off + 4.0, 2.3)) * 0.11 * math.sin(t * math.pi * 0.8)
        trunk_pts.append(Vector((wx, wy, z)))
        r = 0.21 * (1.0 - t) ** 1.6 + 0.11 if t < 0.25 else 0.145 - 0.035 * t
        trunk_r.append(r)
    _tube(bm_wood, trunk_pts, trunk_r, seg=10, cap0=True, cap1=True, wobble=0.09, seed=s_off)

    # Flared gnarled roots anchored on z=0
    n_roots = rng.randint(4, 5)
    for r_i in range(n_roots):
        ang = (r_i + rng.uniform(-0.25, 0.25)) / n_roots * 2.0 * math.pi
        rl = rng.uniform(0.32, 0.50)
        pts = [
            Vector((math.cos(ang) * 0.09, math.sin(ang) * 0.09, 0.24)),
            Vector((math.cos(ang) * rl * 0.55, math.sin(ang) * rl * 0.55, 0.08)),
            Vector((math.cos(ang) * rl, math.sin(ang) * rl, 0.015)),
        ]
        _tube(bm_wood, pts, [0.075, 0.045, 0.015], seg=6, cap0=False, cap1=True, wobble=0.1, seed=s_off + r_i)

    # Main limbs -> secondary -> twigs -> feathery leaf cards
    crown = trunk_pts[-1]
    n_limbs = rng.randint(4, 5)
    twig_tips = []
    for li in range(n_limbs):
        ang = (li + rng.uniform(-0.22, 0.22)) / n_limbs * 2.0 * math.pi
        reach = rng.uniform(1.05, 1.45)
        end_z = rng.uniform(3.15, 3.65)
        lpts = []
        lrads = []
        for k in range(7):
            t = k / 6.0
            p = crown + Vector((
                math.cos(ang) * reach * (t ** 0.85) + noise.noise((t * 3.0, li + s_off, 0.5)) * 0.14 * t,
                math.sin(ang) * reach * (t ** 0.85) + noise.noise((t * 3.0, li + s_off, 4.1)) * 0.14 * t,
                (end_z - crown.z) * (t ** 0.9) + math.sin(t * math.pi) * 0.14,
            ))
            lpts.append(p)
            lrads.append(0.085 * (1.0 - 0.62 * t))
        _tube(bm_wood, lpts, lrads, seg=7, cap0=False, cap1=True, wobble=0.07, seed=s_off + li * 3.1)

        # Secondary branches from mid and upper limb
        for si in range(3):
            base_idx = 3 + si if si < 2 else 6
            sp0 = lpts[min(base_idx, len(lpts) - 1)]
            sang = ang + rng.uniform(-0.85, 0.85)
            s_reach = rng.uniform(0.65, 1.05)
            s_up = rng.uniform(0.55, 0.95)
            spts = []
            srads = []
            for k in range(5):
                t = k / 4.0
                p = sp0 + Vector((
                    math.cos(sang) * s_reach * t + noise.noise((t * 2.5, si + li * 3, s_off)) * 0.10 * t,
                    math.sin(sang) * s_reach * t + noise.noise((t * 2.5, si + li * 3 + 5, s_off)) * 0.10 * t,
                    s_up * t + 0.08 * math.sin(t * math.pi),
                ))
                spts.append(p)
                srads.append(0.038 * (1.0 - 0.65 * t))
            _tube(bm_wood, spts, srads, seg=6, cap0=False, cap1=True, wobble=0.05, seed=s_off + si * 7.3)

            # Twigs
            for ti in range(2):
                tp0 = spts[2 + ti * 2]
                tang = sang + rng.uniform(-1.05, 1.05)
                treach = rng.uniform(0.35, 0.65)
                tup = rng.uniform(0.18, 0.55)
                tp1 = tp0 + Vector((math.cos(tang) * treach * 0.5, math.sin(tang) * treach * 0.5, tup * 0.65))
                tp2 = tp0 + Vector((math.cos(tang) * treach, math.sin(tang) * treach, tup))
                _tube(bm_wood, [tp0, tp1, tp2], [0.016, 0.010, 0.005], seg=5, cap0=False, cap1=True)
                twig_tips.append((tp1, tang))
                twig_tips.append((tp2, tang))

    # Thin feathery canopy of small leaf cards in 3 close greens
    for tip, base_ang in twig_tips:
        n_cards = rng.randint(15, 22)
        for ci in range(n_cards):
            rad = rng.uniform(0.04, 0.42)
            a = rng.uniform(0.0, 2.0 * math.pi)
            dz = rng.uniform(-0.14, 0.24)
            pos = tip + Vector((math.cos(a) * rad, math.sin(a) * rad, dz))
            pos.z = min(4.52, max(2.25, pos.z))
            ndir = Vector((rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), rng.uniform(0.65, 1.0)))
            tdir = Vector((math.cos(base_ang + rng.uniform(-1.2, 1.2)), math.sin(base_ang + rng.uniform(-1.2, 1.2)), rng.uniform(-0.35, 0.35)))
            lbm = leaf_bms[rng.randint(0, 2)]
            _add_leaf_card(lbm, pos, ndir, tdir, rng.uniform(0.13, 0.21), rng.uniform(0.08, 0.13), arch=0.012)

    m_leaf_a = cm('p_khejri_leaf_a', (0.15, 0.21, 0.08), 0.78)
    m_leaf_b = cm('p_khejri_leaf_b', (0.19, 0.25, 0.10), 0.80)
    m_leaf_c = cm('p_khejri_leaf_c', (0.12, 0.18, 0.07), 0.82)
    return [
        finish(bm_wood, 'khejri_trunk', pm('wood'), 0.0, True),
        finish(bm_l1, 'khejri_leaf_a', m_leaf_a, 0.0, False),
        finish(bm_l2, 'khejri_leaf_b', m_leaf_b, 0.0, False),
        finish(bm_l3, 'khejri_leaf_c', m_leaf_c, 0.0, False),
    ]


def dead_tree(seed=0):
    rng = random.Random(seed)
    s_off = rng.uniform(0.0, 90.0)
    bm = bmesh.new()

    lean_x = rng.uniform(-0.26, 0.26)
    lean_y = rng.uniform(-0.26, 0.26)
    fork_z = rng.uniform(1.15, 1.45)
    tpts = []
    trads = []
    for i in range(9):
        t = i / 8.0
        z = t * fork_z
        wx = lean_x * (t ** 1.1) + noise.noise((t * 3.5, s_off, 0.4)) * 0.16 * math.sin(t * math.pi)
        wy = lean_y * (t ** 1.1) + noise.noise((t * 3.5, s_off + 6.0, 1.7)) * 0.16 * math.sin(t * math.pi)
        tpts.append(Vector((wx, wy, z)))
        r = 0.19 * (1.0 - t) ** 1.7 + 0.09 if t < 0.28 else 0.125 - 0.04 * t
        trads.append(r)
    _tube(bm, tpts, trads, seg=10, cap0=True, cap1=True, wobble=0.14, seed=s_off)

    # Clawed surface roots
    for ri in range(5):
        ang = (ri + rng.uniform(-0.22, 0.22)) / 5.0 * 2.0 * math.pi
        rl = rng.uniform(0.36, 0.56)
        pts = [
            Vector((math.cos(ang) * 0.08, math.sin(ang) * 0.08, 0.22)),
            Vector((math.cos(ang) * rl * 0.55, math.sin(ang) * rl * 0.55, 0.08)),
            Vector((math.cos(ang) * rl, math.sin(ang) * rl, 0.012)),
        ]
        _tube(bm, pts, [0.068, 0.038, 0.012], seg=6, cap0=False, cap1=True, wobble=0.12, seed=s_off + ri)

    crown = tpts[-1]
    n_limbs = rng.randint(4, 5)
    for li in range(n_limbs):
        ang = (li + rng.uniform(-0.2, 0.2)) / n_limbs * 2.0 * math.pi
        reach = rng.uniform(0.95, 1.38)
        top_z = rng.uniform(2.75, 3.35)
        lpts = []
        lrads = []
        for k in range(7):
            t = k / 6.0
            kink_x = noise.noise((t * 4.2, li * 2.3, s_off)) * 0.22 * t
            kink_y = noise.noise((t * 4.2, li * 2.3 + 5.0, s_off)) * 0.22 * t
            p = crown + Vector((
                math.cos(ang) * reach * (t ** 0.9) + kink_x,
                math.sin(ang) * reach * (t ** 0.9) + kink_y,
                (top_z - crown.z) * (t ** 0.85) + 0.14 * math.sin(t * math.pi * 1.5),
            ))
            lpts.append(p)
            lrads.append(0.068 * (1.0 - 0.78 * t))
        _tube(bm, lpts, lrads, seg=7, cap0=False, cap1=True, wobble=0.11, seed=s_off + li * 4.2)

        # Jagged skeletal secondary forks
        for si in range(3):
            sp0 = lpts[2 + si * 2 if 2 + si * 2 < len(lpts) else len(lpts) - 1]
            sang = ang + rng.uniform(-1.1, 1.1)
            s_reach = rng.uniform(0.42, 0.78)
            s_up = rng.uniform(0.25, 0.65)
            spts = []
            srads = []
            for k in range(5):
                t = k / 4.0
                p = sp0 + Vector((
                    math.cos(sang) * s_reach * t + noise.noise((t * 3.8, si + s_off, li)) * 0.12 * t,
                    math.sin(sang) * s_reach * t + noise.noise((t * 3.8, si + s_off + 3.0, li)) * 0.12 * t,
                    s_up * t - 0.08 * math.sin(t * math.pi),
                ))
                p.z = min(3.52, max(0.6, p.z))
                spts.append(p)
                srads.append(0.026 * (1.0 - 0.80 * t))
            _tube(bm, spts, srads, seg=5, cap0=False, cap1=True, wobble=0.08, seed=s_off + si * 2.9)

            # Sharp dead twigs
            for ti in range(2):
                tp0 = spts[2 + ti * 2]
                tang = sang + rng.uniform(-1.2, 1.2)
                tp1 = tp0 + Vector((math.cos(tang) * 0.18, math.sin(tang) * 0.18, rng.uniform(0.06, 0.24)))
                tp2 = tp1 + Vector((math.cos(tang + rng.uniform(-0.5, 0.5)) * 0.16, math.sin(tang + rng.uniform(-0.5, 0.5)) * 0.16, rng.uniform(-0.04, 0.22)))
                tp2.z = min(3.55, tp2.z)
                _tube(bm, [tp0, tp1, tp2], [0.011, 0.006, 0.0025], seg=4, cap0=False, cap1=True)

    # Snapped stump branch near lower trunk
    sa = rng.uniform(0.0, 2.0 * math.pi)
    stump0 = tpts[4]
    stump1 = stump0 + Vector((math.cos(sa) * 0.24, math.sin(sa) * 0.24, 0.15))
    _tube(bm, [stump0, stump1], [0.042, 0.028], seg=6, cap0=False, cap1=True, wobble=0.1, seed=s_off + 9.0)

    return [finish(bm, 'dead_tree', pm('wood'), 0.0, True)]


def aak(seed=0):
    rng = random.Random(seed)
    s_off = rng.uniform(0.0, 70.0)
    bm_stem = bmesh.new()
    bm_la = bmesh.new()
    bm_lb = bmesh.new()
    bm_fl = bmesh.new()

    n_stems = rng.randint(5, 7)
    for si in range(n_stems):
        ang = (si + rng.uniform(-0.25, 0.25)) / n_stems * 2.0 * math.pi
        tilt = rng.uniform(0.18, 0.42)
        h = rng.uniform(0.55, 0.74)
        pts = []
        rads = []
        for k in range(5):
            t = k / 4.0
            r = tilt * t + noise.noise((t * 2.5, si + s_off, 1.1)) * 0.05 * t
            pts.append(Vector((math.cos(ang) * r, math.sin(ang) * r, h * t)))
            rads.append(0.016 * (1.0 - 0.55 * t))
        _tube(bm_stem, pts, rads, seg=6, cap0=True, cap1=True, wobble=0.06, seed=s_off + si)

        # Opposite broad fleshy grey-green leaves along upper stem
        for node_i in range(1, 5):
            t = node_i / 4.0
            p = pts[node_i]
            pair_ang = ang + (node_i % 2) * (math.pi * 0.5) + rng.uniform(-0.25, 0.25)
            for side in (-1.0, 1.0):
                la = pair_ang + side * (math.pi * 0.5)
                ldir = Vector((math.cos(la), math.sin(la), rng.uniform(0.15, 0.55))).normalized()
                up = Vector((0.0, 0.0, 1.0))
                side_v = ldir.cross(up).normalized()
                lnorm = side_v.cross(ldir).normalized()
                L = rng.uniform(0.10, 0.145)
                W = L * rng.uniform(0.55, 0.72)
                # 6-vertex cupped ovate leaf (4 triangles)
                b_pt = p
                m_c = p + ldir * (L * 0.48) + lnorm * 0.012
                m_l = p + ldir * (L * 0.48) - side_v * (W * 0.5) + lnorm * 0.022
                m_r = p + ldir * (L * 0.48) + side_v * (W * 0.5) + lnorm * 0.022
                tip = p + ldir * L - lnorm * 0.010
                lbm = bm_la if (si + node_i) % 2 == 0 else bm_lb
                vb = lbm.verts.new(b_pt)
                vc = lbm.verts.new(m_c)
                vl = lbm.verts.new(m_l)
                vr = lbm.verts.new(m_r)
                vt = lbm.verts.new(tip)
                lbm.faces.new((vb, vr, vc))
                lbm.faces.new((vb, vc, vl))
                lbm.faces.new((vc, vr, vt))
                lbm.faces.new((vc, vt, vl))

        # Small waxy flower cluster on half the stems
        if si % 2 == 0:
            top = pts[-1]
            for fi in range(3):
                fa = ang + fi * 2.1
                fc = top + Vector((math.cos(fa) * 0.025, math.sin(fa) * 0.025, 0.025))
                _blob(bm_fl, fc, (0.028, 0.028, 0.022), cuts=1, disp=0.1, seed=s_off + fi)

    return [
        finish(bm_stem, 'aak_stem', cm('p_aak_stem', (0.34, 0.32, 0.27), 0.88), 0.5, True, (rng.random(), rng.random())),
        finish(bm_la, 'aak_leaf_a', cm('p_aak_leaf_a', (0.24, 0.32, 0.23), 0.72), 0.5, True, (rng.random(), rng.random())),
        finish(bm_lb, 'aak_leaf_b', cm('p_aak_leaf_b', (0.28, 0.36, 0.26), 0.75), 0.5, True, (rng.random(), rng.random())),
        finish(bm_fl, 'aak_flower', cm('p_aak_flower', (0.62, 0.54, 0.64), 0.65), 0.5, True, (rng.random(), rng.random())),
    ]


def grass(seed=0):
    rng = random.Random(seed)
    s_off = rng.uniform(0.0, 50.0)
    bm = bmesh.new()
    # Keep strictly under 150 triangles: 18 blades * 5 tris = 90 tris
    n_blades = rng.randint(16, 20)
    for i in range(n_blades):
        ang = (i + rng.uniform(-0.3, 0.3)) / n_blades * 2.0 * math.pi
        r0 = rng.uniform(0.0, 0.045)
        h = rng.uniform(0.26, 0.48)
        lean = rng.uniform(0.08, 0.26)
        w0 = rng.uniform(0.011, 0.016)
        ca, sa = math.cos(ang), math.sin(ang)
        sx, sy = -sa, ca
        bx, by = ca * r0, sa * r0
        n1 = noise.noise((ca * 2.0 + s_off, sa * 2.0, i * 0.7)) * 0.04
        p0 = Vector((bx, by, 0.0))
        p1 = Vector((bx + ca * lean * 0.35 + sx * n1, by + sa * lean * 0.35 + sy * n1, h * 0.42))
        p2 = Vector((bx + ca * lean * 0.75 + sx * n1 * 1.4, by + sa * lean * 0.75 + sy * n1 * 1.4, h * 0.78))
        p3 = Vector((bx + ca * lean * 1.15 + sx * n1 * 1.6, by + sa * lean * 1.15 + sy * n1 * 1.6, h * 0.96))
        svec = Vector((sx, sy, 0.0))
        v0l = bm.verts.new(p0 - svec * (w0 * 0.5))
        v0r = bm.verts.new(p0 + svec * (w0 * 0.5))
        v1l = bm.verts.new(p1 - svec * (w0 * 0.42))
        v1r = bm.verts.new(p1 + svec * (w0 * 0.42))
        v2l = bm.verts.new(p2 - svec * (w0 * 0.24))
        v2r = bm.verts.new(p2 + svec * (w0 * 0.24))
        v3 = bm.verts.new(p3)
        bm.faces.new((v0l, v0r, v1r, v1l))
        bm.faces.new((v1l, v1r, v2r, v2l))
        bm.faces.new((v2l, v2r, v3))
    return [finish(bm, 'grass', cm('p_dry_grass', (0.44, 0.36, 0.20), 0.90), 1.0, True, (rng.random(), rng.random()))]


def thorn(seed=0):
    rng = random.Random(seed)
    s_off = rng.uniform(0.0, 75.0)
    bm_wood = bmesh.new()
    bm_leaf = bmesh.new()

    n_stems = rng.randint(6, 8)
    for si in range(n_stems):
        ang = (si + rng.uniform(-0.25, 0.25)) / n_stems * 2.0 * math.pi
        reach = rng.uniform(0.32, 0.55)
        h = rng.uniform(0.62, 0.92)
        pts = [Vector((math.cos(ang) * 0.02, math.sin(ang) * 0.02, 0.0))]
        rads = [0.018]
        for k in range(1, 5):
            t = k / 4.0
            zig = (0.06 if k % 2 == 0 else -0.06) + noise.noise((t * 3.0, si + s_off, 2.0)) * 0.06
            sa = ang + zig * 2.2
            pts.append(Vector((
                math.cos(sa) * reach * t,
                math.sin(sa) * reach * t,
                h * (t ** 0.85),
            )))
            rads.append(0.017 * (1.0 - 0.72 * t))
        _tube(bm_wood, pts, rads, seg=5, cap0=True, cap1=True, wobble=0.05, seed=s_off + si)

        # Sub-branches & sharp thorns
        for bi in range(1, 4):
            bp0 = pts[bi]
            bang = ang + rng.uniform(-1.1, 1.1)
            blen = rng.uniform(0.18, 0.34)
            bp1 = bp0 + Vector((math.cos(bang) * blen * 0.55, math.sin(bang) * blen * 0.55, rng.uniform(0.04, 0.16)))
            bp2 = bp1 + Vector((math.cos(bang + rng.uniform(-0.4, 0.4)) * blen * 0.45, math.sin(bang + rng.uniform(-0.4, 0.4)) * blen * 0.45, rng.uniform(-0.02, 0.15)))
            bp2.z = max(0.08, bp2.z)
            _tube(bm_wood, [bp0, bp1, bp2], [0.008, 0.005, 0.0025], seg=4, cap0=False, cap1=True)

            # Thorns (4-sided sharp pyramid cones)
            for tp in (bp1, bp2):
                for _ in range(2):
                    ta = rng.uniform(0.0, 2.0 * math.pi)
                    tdir = Vector((math.cos(ta), math.sin(ta), rng.uniform(-0.2, 0.7))).normalized()
                    u = tdir.cross(Vector((0.0, 0.0, 1.0)) if abs(tdir.z) < 0.9 else Vector((1.0, 0.0, 0.0))).normalized()
                    v = tdir.cross(u).normalized()
                    base_r = 0.0055
                    t_len = rng.uniform(0.025, 0.045)
                    bvs = [
                        bm_wood.verts.new(tp + u * base_r),
                        bm_wood.verts.new(tp + v * base_r),
                        bm_wood.verts.new(tp - u * base_r),
                        bm_wood.verts.new(tp - v * base_r),
                    ]
                    vt = bm_wood.verts.new(tp + tdir * t_len)
                    for k in range(4):
                        bm_wood.faces.new((bvs[k], bvs[(k + 1) % 4], vt))
                    bm_wood.faces.new(bvs[::-1])

                # Sparse dry leaves
                if rng.random() < 0.55:
                    nd = Vector((rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), 1.0))
                    td = Vector((math.cos(bang), math.sin(bang), 0.2))
                    _add_leaf_card(bm_leaf, tp, nd, td, rng.uniform(0.035, 0.055), rng.uniform(0.018, 0.028), arch=0.004)

    return [
        finish(bm_wood, 'thorn_wood', cm('p_thorn_wood', (0.24, 0.19, 0.14), 0.92), 0.8, True, (rng.random(), rng.random())),
        finish(bm_leaf, 'thorn_leaf', cm('p_thorn_leaf', (0.26, 0.24, 0.13), 0.88), 0.0, False),
    ]


def stones(seed=0):
    rng = random.Random(seed)
    bm = bmesh.new()
    n = rng.randint(5, 9)
    placed = []
    for i in range(n):
        sx = rng.uniform(0.12, 0.34)
        sy = sx * rng.uniform(0.68, 0.96)
        sz = sx * rng.uniform(0.38, 0.68)
        rad = max(sx, sy) * 0.55
        cx, cy = 0.0, 0.0
        for _ in range(25):
            r = rng.uniform(0.05, 0.62)
            a = rng.uniform(0.0, 2.0 * math.pi)
            tx, ty = math.cos(a) * r, math.sin(a) * r
            if all(math.hypot(tx - px, ty - py) > rad + pr for px, py, pr in placed):
                cx, cy = tx, ty
                break
        placed.append((cx, cy, rad))
        cuts = 3 if sx > 0.22 else 2
        _blob(
            bm,
            (cx, cy, 0.0),
            (sx, sy, sz),
            cuts=cuts,
            disp=0.16,
            freq=3.4,
            seed=seed * 13.7 + i * 4.1,
            rot=(rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), rng.uniform(0.0, 2.0 * math.pi)),
            sphere=0.30,
            flat_bottom=True,
        )
    return [finish(bm, 'stones', pm('rock', 0.95, 1.2), 0.9, True, (rng.random(), rng.random()))]


def cart():
    rng = random.Random(101)
    bm_wood = bmesh.new()
    bm_iron = bmesh.new()
    bm_rope = bmesh.new()

    R = 0.62
    axle_y = 0.24
    axle_z = R
    # Tilt so shaft tip at y=-1.65 touches z=0.04 (with yoke touching z=0)
    alpha = math.atan2(axle_z - 0.04, axle_y - (-1.65))
    pivot = Vector((0.0, axle_y, axle_z))
    tilt_m = Matrix.Translation(pivot) @ Matrix.Rotation(-alpha, 4, 'X') @ Matrix.Translation(-pivot)

    def _xform_bm(bm_in):
        bmesh.ops.transform(bm_in, matrix=tilt_m, verts=bm_in.verts[:])

    # Axle
    _tube(bm_wood, [(-0.84, axle_y, axle_z), (0.84, axle_y, axle_z)], [0.042, 0.042], seg=8, cap0=True, cap1=True, wobble=0.03, seed=1.1)

    # Two spoked wheels (kept upright on z=0)
    for sx in (-1.0, 1.0):
        wx = sx * 0.72
        # Hub
        _lathe_bm(
            bm_wood,
            [(0.04, -0.10), (0.095, -0.08), (0.105, 0.0), (0.095, 0.08), (0.04, 0.10)],
            seg=12,
            loc=(wx, axle_y, axle_z),
            rot=(0.0, math.pi * 0.5, 0.0),
            wob=0.02,
            seed=wx + 3.0,
            cap_ends=True,
        )
        # Hub iron bands
        for hx in (-0.075, 0.075):
            _lathe_bm(
                bm_iron,
                [(0.092, -0.012), (0.102, -0.012), (0.102, 0.012), (0.092, 0.012), (0.092, -0.012)],
                seg=12,
                loc=(wx + hx, axle_y, axle_z),
                rot=(0.0, math.pi * 0.5, 0.0),
            )
        # Wooden rim (felloe)
        _lathe_bm(
            bm_wood,
            [(0.54, -0.035), (0.608, -0.035), (0.608, 0.035), (0.54, 0.035), (0.54, -0.035)],
            seg=20,
            loc=(wx, axle_y, axle_z),
            rot=(0.0, math.pi * 0.5, 0.0),
            wob=0.015,
            seed=wx + 7.0,
        )
        # Iron outer tire
        _lathe_bm(
            bm_iron,
            [(0.606, -0.037), (0.620, -0.037), (0.620, 0.037), (0.606, 0.037), (0.606, -0.037)],
            seg=20,
            loc=(wx, axle_y, axle_z),
            rot=(0.0, math.pi * 0.5, 0.0),
        )
        # 10 spokes
        for k in range(10):
            a = k * (2.0 * math.pi / 10.0)
            p0 = (wx, axle_y + math.cos(a) * 0.08, axle_z + math.sin(a) * 0.08)
            p1 = (wx, axle_y + math.cos(a) * 0.55, axle_z + math.sin(a) * 0.55)
            _tube(bm_wood, [p0, p1], [0.022, 0.017], seg=6, cap0=False, cap1=False, wobble=0.02, seed=k + wx)

    # Tilted upper frame, bed, side rails, shafts, and front yoke
    bm_bed = bmesh.new()
    # Twin long shafts converging from rear of bed (y=+1.05) to front yoke (y=-1.65)
    for sx in (-1.0, 1.0):
        pts = [
            Vector((sx * 0.52, axle_y + 0.85, axle_z + 0.06)),
            Vector((sx * 0.50, axle_y - 0.55, axle_z + 0.06)),
            Vector((sx * 0.14, axle_y - 1.89, axle_z + 0.02)),
        ]
        _tube(bm_bed, pts, [0.042, 0.040, 0.032], seg=6, cap0=True, cap1=True, wobble=0.03, seed=sx + 12.0)

    # Crossbars under bed
    for by in (-0.45, -0.05, 0.35, 0.75, 1.05):
        _box_bm(bm_bed, (1.10, 0.07, 0.06), (0.0, axle_y + by, axle_z + 0.07), bev=0.008, wob=0.004, seed=by * 3.0)

    # Bed floor planks (5 planks)
    for pi in range(5):
        px = -0.44 + pi * 0.22
        _box_bm(bm_bed, (0.19, 1.62, 0.032), (px, axle_y + 0.28, axle_z + 0.115), wob=0.004, cuts=1, seed=pi * 2.1)

    # Side vertical stakes and slatted side rails
    for sx in (-1.0, 1.0):
        for py in (-0.42, 0.05, 0.52, 0.98):
            _tube(
                bm_bed,
                [(sx * 0.53, axle_y + py, axle_z + 0.10), (sx * 0.56, axle_y + py, axle_z + 0.44)],
                [0.022, 0.018],
                seg=5,
                cap0=True,
                cap1=True,
                wobble=0.02,
                seed=py + sx,
            )
        for rz in (0.26, 0.40):
            _box_bm(bm_bed, (0.032, 1.54, 0.055), (sx * 0.55, axle_y + 0.28, axle_z + rz), wob=0.004, seed=rz + sx)

    # Front cross yoke resting on ground z=0 after tilt
    yoke_y = axle_y - 1.84
    _tube(
        bm_bed,
        [(-0.62, yoke_y, axle_z + 0.04), (0.0, yoke_y, axle_z + 0.06), (0.62, yoke_y, axle_z + 0.04)],
        [0.034, 0.042, 0.034],
        seg=7,
        cap0=True,
        cap1=True,
        wobble=0.03,
        seed=5.5,
    )
    _xform_bm(bm_bed)
    # Adjust any lowest shaft/yoke point slightly so it sits cleanly on z=0
    min_z = min(v.co.z for v in bm_bed.verts)
    if min_z < 0.0:
        bmesh.ops.translate(bm_bed, vec=(0.0, 0.0, -min_z), verts=bm_bed.verts[:])
    _merge_bm(bm_wood, bm_bed)

    # Rope lashing at front yoke joint
    bm_r = bmesh.new()
    for sx in (-0.11, 0.11):
        rpts = [Vector((sx + math.cos(t * 0.9) * 0.045, yoke_y + math.sin(t * 0.9) * 0.045, axle_z + 0.045 + (t - 6) * 0.004)) for t in range(13)]
        _tube(bm_r, rpts, [0.009] * 13, seg=5, cap0=True, cap1=True)
    _xform_bm(bm_r)
    if min_z < 0.0:
        bmesh.ops.translate(bm_r, vec=(0.0, 0.0, -min_z), verts=bm_r.verts[:])
    _merge_bm(bm_rope, bm_r)

    return [
        finish(bm_wood, 'cart_wood', pm('wood'), 0.0, True),
        finish(bm_iron, 'cart_iron', cm('p_cart_iron', (0.17, 0.14, 0.12), 0.55, 0.78), 0.0, True),
        finish(bm_rope, 'cart_rope', pm('weave'), 0.0, True),
    ]


def haystack(seed=0):
    rng = random.Random(seed)
    s_off = rng.uniform(0.0, 60.0)
    bm_th = bmesh.new()
    bm_wd = bmesh.new()
    bm_rp = bmesh.new()

    rad = rng.uniform(0.88, 1.08)
    h = rng.uniform(1.55, 1.95)
    prof = [
        (0.01, 0.0),
        (rad * 0.94, 0.0),
        (rad * 1.03, h * 0.14),
        (rad * 0.98, h * 0.34),
        (rad * 0.80, h * 0.56),
        (rad * 0.52, h * 0.76),
        (rad * 0.24, h * 0.92),
        (0.04, h),
    ]
    _lathe_bm(bm_th, prof, seg=22, wob=0.11, seed=s_off, uvs=1.4, cap_ends=True)

    # Central protruding wooden pole
    _tube(bm_wd, [(0.0, 0.0, h * 0.75), (rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), h + 0.26)], [0.032, 0.022], seg=6, cap0=False, cap1=True, wobble=0.05, seed=s_off)

    # Twisted straw rope band around upper waist
    bz = h * 0.58
    br = rad * 0.81
    rpts = []
    for k in range(25):
        a = k / 24.0 * 2.0 * math.pi
        rr = br * (1.0 + 0.08 * noise.noise((math.cos(a) * 2.2 + s_off, math.sin(a) * 2.2, bz * 3.5 + s_off)))
        rpts.append(Vector((math.cos(a) * rr, math.sin(a) * rr, bz + math.sin(a * 2.0) * 0.03)))
    _tube(bm_rp, rpts, [0.018] * 25, seg=5, cap0=False, cap1=False)

    return [
        finish(bm_th, 'haystack', pm('thatch'), 0.0, True),
        finish(bm_wd, 'haystack_pole', pm('wood'), 0.0, True),
        finish(bm_rp, 'haystack_rope', pm('weave'), 0.0, True),
    ]


def uple_wall(seed=0):
    rng = random.Random(seed)
    bm_dark = bmesh.new()
    bm_dry = bmesh.new()

    target_n = rng.randint(28, 38)
    rows = rng.randint(4, 5)
    cols = max(6, math.ceil(target_n / rows))
    count = 0
    for row in range(rows):
        z = 0.14 + row * 0.22 + rng.uniform(-0.015, 0.015)
        row_shift = 0.09 if row % 2 else 0.0
        for col in range(cols):
            if count >= target_n:
                break
            x = (col - (cols - 1) * 0.5) * 0.22 + row_shift + rng.uniform(-0.025, 0.025)
            r = rng.uniform(0.082, 0.105)
            thick = rng.uniform(0.028, 0.042)
            bm_target = bm_dry if rng.random() < 0.3 else bm_dark
            s_cake = seed * 19.3 + count * 3.7

            # Flat irregular disc sitting on plane y=0, front toward -y
            src = bmesh.new()
            seg = 10
            ring_out = []
            ring_mid = []
            ring_back = []
            for k in range(seg):
                a = 2.0 * math.pi * k / seg
                ca, sa = math.cos(a), math.sin(a)
                rk = r * (1.0 + 0.14 * noise.noise((ca * 1.8 + s_cake, sa * 1.8, 0.5)))
                ring_back.append(src.verts.new((x + ca * rk, 0.0, z + sa * rk)))
                ring_out.append(src.verts.new((x + ca * rk * 0.88, -thick * 0.65, z + sa * rk * 0.88)))
                ring_mid.append(src.verts.new((x + ca * rk * 0.45, -thick * (0.95 + 0.15 * noise.noise((ca + s_cake, sa, 1.3))), z + sa * rk * 0.45)))
            v_front = src.verts.new((x, -thick * 0.88, z))
            v_back = src.verts.new((x, 0.0, z))
            for k in range(seg):
                kn = (k + 1) % seg
                src.faces.new((ring_back[k], ring_out[k], ring_out[kn], ring_back[kn]))
                src.faces.new((ring_out[k], ring_mid[k], ring_mid[kn], ring_out[kn]))
                src.faces.new((ring_mid[k], v_front, ring_mid[kn]))
                src.faces.new((ring_back[kn], v_back, ring_back[k]))
            bmesh.ops.recalc_face_normals(src, faces=src.faces[:])
            _merge_bm(bm_target, src)
            count += 1

    return [
        finish(bm_dark, 'uple_dark', cm('p_uple_dung', (0.23, 0.18, 0.11), 0.96), 1.5, True, (rng.random(), rng.random())),
        finish(bm_dry, 'uple_dry', cm('p_uple_dry', (0.29, 0.23, 0.15), 0.95), 1.5, True, (rng.random(), rng.random())),
    ]


def charpai_out():
    rng = random.Random(202)
    bm_wood = bmesh.new()
    bm_mat = bmesh.new()
    bm_rope = bmesh.new()

    L, W, H = 1.90, 0.90, 0.42
    hx, hy = L * 0.5, W * 0.5
    leg_prof = [
        (0.002, 0.0), (0.028, 0.0), (0.033, 0.05), (0.025, 0.10),
        (0.040, 0.18), (0.042, 0.30), (0.035, 0.38), (0.042, 0.44),
        (0.028, 0.49), (0.002, 0.50),
    ]
    for lx in (-hx + 0.04, hx - 0.04):
        for ly in (-hy + 0.04, hy - 0.04):
            _lathe_bm(bm_wood, leg_prof, seg=12, loc=(lx, ly, 0.0), wob=0.02, seed=lx + ly)

    # 4 wooden side rails
    _tube(bm_wood, [(-hx + 0.04, -hy + 0.04, H), (hx - 0.04, -hy + 0.04, H)], [0.030, 0.030], seg=8, cap0=True, cap1=True, wobble=0.03, seed=1.0)
    _tube(bm_wood, [(-hx + 0.04, hy - 0.04, H), (hx - 0.04, hy - 0.04, H)], [0.030, 0.030], seg=8, cap0=True, cap1=True, wobble=0.03, seed=2.0)
    _tube(bm_wood, [(-hx + 0.04, -hy + 0.04, H - 0.01), (-hx + 0.04, hy - 0.04, H - 0.01)], [0.030, 0.030], seg=8, cap0=True, cap1=True, wobble=0.03, seed=3.0)
    _tube(bm_wood, [(hx - 0.04, -hy + 0.04, H - 0.01), (hx - 0.04, hy - 0.04, H - 0.01)], [0.030, 0.030], seg=8, cap0=True, cap1=True, wobble=0.03, seed=4.0)

    # Solid woven rope top (no modifier)
    nx, ny = 14, 8
    grid = []
    for i in range(nx + 1):
        row = []
        u = i / nx
        for j in range(ny + 1):
            v = j / ny
            x = (u - 0.5) * (L - 0.12)
            y = (v - 0.5) * (W - 0.10)
            sag = 0.045 * math.sin(math.pi * u) * math.sin(math.pi * v)
            z = H + 0.020 - sag + noise.noise((x * 3.0, y * 3.0, 2.0)) * 0.004
            row.append((x, y, z))
        grid.append(row)
    _shell_grid(bm_mat, grid, thickness=0.016, uvs=1.6)

    # End rope wraps around head/foot rails
    for end_x in (-hx + 0.08, hx - 0.08):
        pts = [Vector((end_x + (k - 5) * 0.012, math.cos(k * 1.4) * 0.034 - hy + 0.18 + k * 0.048, H + 0.015 + math.sin(k * 1.4) * 0.015)) for k in range(12)]
        _tube(bm_rope, pts, [0.008] * 12, seg=5, cap0=True, cap1=True)

    return [
        finish(bm_wood, 'charpai_frame', pm('wood'), 0.0, True),
        finish(bm_mat, 'charpai_weave', pm('weave'), 0.0, True),
        finish(bm_rope, 'charpai_rope', pm('weave'), 0.0, True),
    ]


def clothesline(seed=0):
    rng = random.Random(seed)
    s_off = rng.uniform(0.0, 70.0)
    bm_wood = bmesh.new()
    bm_rope = bmesh.new()

    h_l = rng.uniform(1.82, 2.02)
    h_r = rng.uniform(1.82, 2.02)
    p_l_top = Vector((-1.5 + rng.uniform(-0.08, 0.08), rng.uniform(-0.06, 0.06), h_l))
    p_r_top = Vector((1.5 + rng.uniform(-0.08, 0.08), rng.uniform(-0.06, 0.06), h_r))

    for idx, (bx, ptop) in enumerate(((-1.5, p_l_top), (1.5, p_r_top))):
        pts = []
        rads = []
        for k in range(7):
            t = k / 6.0
            pts.append(Vector((
                bx + (ptop.x - bx) * t + noise.noise((t * 2.5, idx + s_off, 1.0)) * 0.05 * math.sin(t * math.pi),
                ptop.y * t + noise.noise((t * 2.5, idx + s_off, 3.0)) * 0.05 * math.sin(t * math.pi),
                ptop.z * t,
            )))
            rads.append(0.036 * (1.0 - 0.35 * t))
        _tube(bm_wood, pts, rads, seg=7, cap0=True, cap1=True, wobble=0.06, seed=s_off + idx)
        # Small Y-fork tip
        for side in (-1.0, 1.0):
            _tube(bm_wood, [pts[-2], ptop + Vector((side * 0.06, 0.0, 0.10))], [0.022, 0.012], seg=5, cap0=False, cap1=True)

    # Sagging rope between poles
    rope_pts = []
    n_seg = 24
    sag = rng.uniform(0.28, 0.38)
    for i in range(n_seg + 1):
        t = i / n_seg
        p = p_l_top.lerp(p_r_top, t)
        p.z -= sag * 4.0 * t * (1.0 - t)
        rope_pts.append(p)
    _tube(bm_rope, rope_pts, [0.007] * (n_seg + 1), seg=5, cap0=True, cap1=True)

    # Rope lashings around pole tops
    for ptop in (p_l_top, p_r_top):
        lpts = [ptop + Vector((math.cos(k * 1.6) * 0.03, math.sin(k * 1.6) * 0.03, -0.05 + k * 0.012)) for k in range(7)]
        _tube(bm_rope, lpts, [0.007] * 7, seg=5, cap0=True, cap1=True)

    cloth_specs = [
        ('p_cloth_red', (0.52, 0.16, 0.14), 0.18, 0.52, 0.72),
        ('p_cloth_indigo', (0.14, 0.19, 0.36), 0.39, 0.48, 0.65),
        ('p_cloth_mustard', (0.58, 0.42, 0.13), 0.61, 0.50, 0.68),
        ('p_cloth_white', (0.72, 0.68, 0.60), 0.81, 0.44, 0.58),
    ]
    out = [
        finish(bm_wood, 'clothesline_poles', pm('wood'), 0.0, True),
        finish(bm_rope, 'clothesline_rope', pm('weave'), 0.0, True),
    ]
    for ci, (cname, col, t_center, cw, ch) in enumerate(cloth_specs):
        bm_c = bmesh.new()
        nx, ny = 8, 9
        grid = []
        wind_y = rng.uniform(-0.07, -0.02)  # gently blown forward toward -y
        for i in range(nx + 1):
            u = i / nx
            t_line = t_center + (u - 0.5) * (cw / 3.0)
            p_top = p_l_top.lerp(p_r_top, t_line)
            p_top.z -= sag * 4.0 * t_line * (1.0 - t_line)
            row = []
            for j in range(ny + 1):
                v = j / ny  # 0 = back lower edge, 0.5 = rope crest, 1 = front lower edge
                hang = abs(v - 0.5) * 2.0
                side_y = (v - 0.5) * 0.045
                fold = 0.022 * math.sin(u * math.pi * (4.0 + ci % 2) + ci) * hang
                flare_x = (u - 0.5) * 0.03 * hang
                wx = p_top.x + flare_x + noise.noise((u * 3.0, v * 3.0, s_off + ci)) * 0.015 * hang
                wy = p_top.y + side_y + fold + wind_y * (hang ** 1.4)
                wz = p_top.z + 0.009 - ch * hang + 0.015 * math.sin(u * math.pi) * hang
                row.append((wx, wy, wz))
            grid.append(row)
        _shell_grid(bm_c, grid, thickness=0.004, uvs=1.0)
        out.append(finish(bm_c, cname, cm(cname, col, 0.92), 0.0, True))
    return out


def trough():
    bm_stone = bmesh.new()
    bm_water = bmesh.new()

    L, W, H = 1.48, 0.68, 0.46
    wall_t = 0.11
    floor_z = 0.14
    seg = 28

    def rect_loop(hx, hy, z):
        pts = []
        for k in range(seg):
            t = k / seg * 4.0
            if t < 1.0:
                x = -hx + 2.0 * hx * t
                y = -hy
            elif t < 2.0:
                x = hx
                y = -hy + 2.0 * hy * (t - 1.0)
            elif t < 3.0:
                x = hx - 2.0 * hx * (t - 2.0)
                y = hy
            else:
                x = -hx
                y = hy - 2.0 * hy * (t - 3.0)
            n = noise.noise((x * 2.4, y * 2.4, z * 3.0 + 4.2)) * 0.014
            pts.append(Vector((x + (n if abs(x) > 0.2 else 0.0), y + (n if abs(y) > 0.1 else 0.0), z + n * 0.5)))
        return pts

    outer_bot = rect_loop(L * 0.5, W * 0.5, 0.04)
    outer_top = rect_loop(L * 0.49, W * 0.49, H)
    inner_top = rect_loop(L * 0.5 - wall_t, W * 0.5 - wall_t, H - 0.01)
    inner_bot = rect_loop(L * 0.5 - wall_t * 1.15, W * 0.5 - wall_t * 1.15, floor_z)
    rings = [outer_bot, outer_top, inner_top, inner_bot]
    vrings = [[bm_stone.verts.new(p) for p in ring] for ring in rings]
    v_bot_c = bm_stone.verts.new((0.0, 0.0, 0.04))
    v_in_c = bm_stone.verts.new((0.0, 0.0, floor_z))

    for ri in range(len(vrings) - 1):
        for k in range(seg):
            kn = (k + 1) % seg
            bm_stone.faces.new((vrings[ri][k], vrings[ri][kn], vrings[ri + 1][kn], vrings[ri + 1][k]))
    for k in range(seg):
        kn = (k + 1) % seg
        bm_stone.faces.new((v_bot_c, vrings[0][kn], vrings[0][k]))
        bm_stone.faces.new((vrings[-1][k], vrings[-1][kn], v_in_c))

    # Two low stone feet under trough resting at z=0
    for fx in (-0.48, 0.48):
        _box_bm(bm_stone, (0.24, W * 0.92, 0.08), (fx, 0.0, 0.04), bev=0.015, cuts=1, wob=0.008, seed=fx)

    bmesh.ops.recalc_face_normals(bm_stone, faces=bm_stone.faces[:])

    # Shallow water plane inside basin
    wx, wy, wz = L * 0.5 - wall_t * 1.08, W * 0.5 - wall_t * 1.08, H - 0.14
    wvs = [
        bm_water.verts.new((-wx, -wy, wz)),
        bm_water.verts.new((wx, -wy, wz)),
        bm_water.verts.new((wx, wy, wz)),
        bm_water.verts.new((-wx, wy, wz)),
    ]
    bm_water.faces.new(wvs)

    return [
        finish(bm_stone, 'trough_stone', pm('stone'), 0.7, True, (0.2, 0.4)),
        finish(bm_water, 'trough_water', cm('p_trough_water', (0.04, 0.06, 0.05), 0.08), 1.0, True, (0.0, 0.0)),
    ]


def goat(seed=0):
    rng = random.Random(seed)
    s_off = rng.uniform(0.0, 50.0)
    bm_coat = bmesh.new()
    bm_dark = bmesh.new()
    bm_horn = bmesh.new()
    bm_eye = bmesh.new()

    palettes = [
        (0.09, 0.08, 0.07),
        (0.28, 0.18, 0.11),
        (0.62, 0.55, 0.44),
        (0.25, 0.24, 0.22),
    ]
    p_idx = seed % len(palettes)
    coat_name = f'p_goat_coat_{p_idx}'
    coat_rgb = palettes[p_idx]

    # Torso: rump (+y) to chest (-y)
    body_pts = [
        Vector((0.0, 0.34, 0.57)),
        Vector((0.0, 0.24, 0.59)),
        Vector((0.0, 0.06, 0.56)),
        Vector((0.0, -0.14, 0.55)),
        Vector((0.0, -0.25, 0.58)),
    ]
    body_r = [0.08, 0.145, 0.155, 0.14, 0.10]
    _tube(bm_coat, body_pts, body_r, seg=12, cap0=True, cap1=True, wobble=0.04, seed=s_off, aspect=1.22)

    # Neck and head facing -y
    neck_pts = [
        Vector((0.0, -0.20, 0.58)),
        Vector((0.0, -0.28, 0.68)),
        Vector((0.0, -0.34, 0.78)),
    ]
    _tube(bm_coat, neck_pts, [0.095, 0.072, 0.064], seg=10, cap0=False, cap1=True, wobble=0.03, seed=s_off + 1.0, aspect=1.18)

    head_pts = [
        Vector((0.0, -0.31, 0.80)),
        Vector((0.0, -0.38, 0.79)),
        Vector((0.0, -0.46, 0.75)),
        Vector((0.0, -0.52, 0.72)),
    ]
    _tube(bm_coat, head_pts, [0.068, 0.065, 0.044, 0.028], seg=10, cap0=True, cap1=True, wobble=0.03, seed=s_off + 2.0, aspect=1.15)

    # Chin beard
    _tube(bm_coat, [(0.0, -0.48, 0.71), (0.0, -0.50, 0.64)], [0.020, 0.005], seg=6, cap0=False, cap1=True)

    # Drooping Rajasthani goat ears
    for sx in (-1.0, 1.0):
        epts = [
            Vector((sx * 0.055, -0.33, 0.80)),
            Vector((sx * 0.115, -0.35, 0.73)),
            Vector((sx * 0.135, -0.37, 0.64)),
        ]
        _tube(bm_coat, epts, [0.016, 0.024, 0.010], seg=6, cap0=False, cap1=True, aspect=0.45)

    # Swept-back horns
    for sx in (-1.0, 1.0):
        hpts = [
            Vector((sx * 0.028, -0.33, 0.85)),
            Vector((sx * 0.048, -0.26, 0.92)),
            Vector((sx * 0.075, -0.18, 0.94)),
        ]
        _tube(bm_horn, hpts, [0.017, 0.011, 0.004], seg=6, cap0=False, cap1=True)

    # Eyes
    for sx in (-1.0, 1.0):
        _blob(bm_eye, (sx * 0.052, -0.40, 0.80), (0.016, 0.020, 0.018), cuts=1, disp=0.0)

    # 4 legs with hooves resting on z=0
    leg_coords = [
        (-0.085, -0.18, 0.50, 0.02),
        (0.085, -0.18, 0.50, -0.02),
        (-0.095, 0.25, 0.52, 0.03),
        (0.095, 0.25, 0.52, -0.02),
    ]
    for lx, ly, lz, y_off in leg_coords:
        jitter = rng.uniform(-0.015, 0.015)
        lpts = [
            Vector((lx, ly, lz)),
            Vector((lx, ly + y_off + jitter, lz * 0.52)),
            Vector((lx, ly + jitter, 0.045)),
        ]
        _tube(bm_coat, lpts, [0.050, 0.028, 0.022], seg=7, cap0=False, cap1=True)
        _tube(bm_dark, [Vector((lx, ly + jitter, 0.05)), Vector((lx, ly + jitter - 0.008, 0.0))], [0.024, 0.026], seg=7, cap0=True, cap1=True)

    # Short upturned tail
    _tube(bm_coat, [(0.0, 0.34, 0.61), (0.0, 0.39, 0.67), (0.0, 0.41, 0.72)], [0.024, 0.017, 0.008], seg=6, cap0=False, cap1=True)

    return [
        finish(bm_coat, 'goat_body', cm(coat_name, coat_rgb, 0.88), 0.5, True, (rng.random(), rng.random())),
        finish(bm_dark, 'goat_hooves', cm('p_goat_hoof', (0.07, 0.06, 0.05), 0.75), 0.5, True, (0.1, 0.1)),
        finish(bm_horn, 'goat_horns', cm('p_goat_horn', (0.18, 0.15, 0.11), 0.55), 0.5, True, (0.2, 0.2)),
        finish(bm_eye, 'goat_eyes', cm('p_goat_eye', (0.03, 0.025, 0.02), 0.20), 0.5, True, (0.3, 0.3)),
    ]


def camel_far():
    bm_hide = bmesh.new()
    bm_dark = bmesh.new()
    bm_halter = bmesh.new()

    # Couched torso resting on z=0.05..0.85, facing -y
    torso_pts = [
        Vector((0.0, 0.76, 0.44)),
        Vector((0.0, 0.52, 0.52)),
        Vector((0.0, 0.10, 0.56)),
        Vector((0.0, -0.35, 0.54)),
        Vector((0.0, -0.62, 0.44)),
    ]
    _tube(bm_hide, torso_pts, [0.22, 0.34, 0.38, 0.34, 0.22], seg=12, cap0=True, cap1=True, wobble=0.04, seed=4.2, aspect=1.22)

    # Prominent single hump on back
    _blob(bm_hide, (0.0, 0.12, 0.94), (0.48, 0.72, 0.52), cuts=2, disp=0.08, freq=2.0, seed=7.1, sphere=0.5)

    # Chest pad resting on z=0
    _blob(bm_dark, (0.0, -0.38, 0.08), (0.30, 0.40, 0.18), cuts=1, disp=0.04, seed=1.2, flat_bottom=True)

    # Folded legs tucked alongside body on z=0
    for sx in (-1.0, 1.0):
        # Front folded leg
        fpts = [
            Vector((sx * 0.26, -0.36, 0.42)),
            Vector((sx * 0.34, -0.58, 0.11)),
            Vector((sx * 0.30, -0.22, 0.07)),
        ]
        _tube(bm_hide, fpts, [0.11, 0.08, 0.065], seg=7, cap0=False, cap1=True)
        # Hind folded leg
        hpts = [
            Vector((sx * 0.26, 0.48, 0.44)),
            Vector((sx * 0.36, 0.18, 0.12)),
            Vector((sx * 0.32, 0.54, 0.07)),
        ]
        _tube(bm_hide, hpts, [0.12, 0.085, 0.065], seg=7, cap0=False, cap1=True)

    # Long S-curved neck and head facing -y
    neck_pts = [
        Vector((0.0, -0.56, 0.44)),
        Vector((0.0, -0.84, 0.34)),
        Vector((0.0, -1.04, 0.68)),
        Vector((0.0, -1.08, 1.12)),
        Vector((0.0, -1.14, 1.34)),
    ]
    _tube(bm_hide, neck_pts, [0.18, 0.15, 0.12, 0.11, 0.10], seg=10, cap0=False, cap1=True, aspect=1.25)

    head_pts = [
        Vector((0.0, -1.10, 1.36)),
        Vector((0.0, -1.25, 1.36)),
        Vector((0.0, -1.46, 1.29)),
    ]
    _tube(bm_hide, head_pts, [0.11, 0.095, 0.065], seg=9, cap0=True, cap1=True, aspect=1.18)

    for sx in (-1.0, 1.0):
        _blob(bm_hide, (sx * 0.08, -1.15, 1.44), (0.04, 0.05, 0.06), cuts=1, disp=0.02)

    # Tail
    _tube(bm_hide, [(0.0, 0.74, 0.48), (0.0, 0.84, 0.28), (0.0, 0.86, 0.12)], [0.035, 0.025, 0.020], seg=5, cap0=False, cap1=True)

    # Simple red halter band around muzzle
    _lathe_bm(
        bm_halter,
        [(0.072, -0.015), (0.078, -0.015), (0.078, 0.015), (0.072, 0.015), (0.072, -0.015)],
        seg=12,
        loc=(0.0, -1.36, 1.32),
        rot=(math.pi * 0.42, 0.0, 0.0),
    )

    return [
        finish(bm_hide, 'camel_hide', cm('p_camel_hide', (0.48, 0.36, 0.22), 0.90), 0.5, True, (0.1, 0.2)),
        finish(bm_dark, 'camel_pad', cm('p_camel_dark', (0.18, 0.14, 0.10), 0.88), 0.5, True, (0.3, 0.4)),
        finish(bm_halter, 'camel_halter', cm('p_camel_halter', (0.48, 0.14, 0.11), 0.85), 0.5, True, (0.5, 0.6)),
    ]


def shrine():
    bm_white = bmesh.new()
    bm_sindoor = bmesh.new()
    bm_wood = bmesh.new()
    bm_flag = bmesh.new()

    # Base plinth (z=0..0.15)
    _box_bm(bm_white, (0.62, 0.56, 0.15), (0.0, 0.0, 0.075), bev=0.018, cuts=1, wob=0.008, seed=1.1)

    # Shrine walls around an arched niche opening toward -y (z=0.15..0.58)
    _box_bm(bm_white, (0.44, 0.18, 0.43), (0.0, 0.11, 0.365), bev=0.012, cuts=1, wob=0.007, seed=2.2)   # back
    _box_bm(bm_white, (0.11, 0.22, 0.43), (-0.165, -0.09, 0.365), bev=0.01, cuts=1, wob=0.006, seed=3.3)  # left
    _box_bm(bm_white, (0.11, 0.22, 0.43), (0.165, -0.09, 0.365), bev=0.01, cuts=1, wob=0.006, seed=4.4)   # right
    _box_bm(bm_white, (0.44, 0.22, 0.12), (0.0, -0.09, 0.52), bev=0.01, cuts=1, wob=0.006, seed=5.5)      # lintel

    # Stepped dome / shikhara cap (z=0.58..0.85)
    _box_bm(bm_white, (0.48, 0.44, 0.06), (0.0, 0.0, 0.60), bev=0.012, wob=0.006, seed=6.6)
    _lathe_bm(
        bm_white,
        [(0.18, 0.0), (0.17, 0.06), (0.12, 0.14), (0.05, 0.20), (0.035, 0.23), (0.045, 0.25), (0.003, 0.28)],
        seg=14,
        loc=(0.0, 0.0, 0.62),
        wob=0.03,
        seed=7.7,
    )

    # Sacred vermilion idol stone inside niche
    _blob(bm_sindoor, (0.0, -0.04, 0.15), (0.10, 0.08, 0.16), cuts=2, disp=0.14, seed=8.8, flat_bottom=True)

    # Two slender sticks with fluttering red cloth flags (total height <= 0.96 m)
    for sx, h_pole in ((-0.20, 0.94), (0.20, 0.90)):
        p0 = Vector((sx, -0.14, 0.58))
        p1 = Vector((sx + sx * 0.08, -0.15, h_pole))
        _tube(bm_wood, [p0, p1], [0.008, 0.005], seg=5, cap0=True, cap1=True)

        # Triangular pennant fluttering back-right
        nx, ny = 5, 4
        grid = []
        for i in range(nx + 1):
            u = i / nx
            row = []
            for j in range(ny + 1):
                v = j / ny
                top_z = p1.z - 0.015
                bot_z = top_z - 0.13 * (1.0 - 0.85 * u)
                z = bot_z + (top_z - bot_z) * v
                x = p1.x + u * 0.18
                y = p1.y + 0.03 * math.sin(u * math.pi * 2.0 + sx * 5.0) * u
                row.append((x, y, z))
            grid.append(row)
        _shell_grid(bm_flag, grid, thickness=0.003, uvs=1.0)

    return [
        finish(bm_white, 'shrine_body', cm('p_shrine_white', (0.76, 0.73, 0.66), 0.92), 0.8, True, (0.2, 0.3)),
        finish(bm_sindoor, 'shrine_idol', cm('p_shrine_sindoor', (0.72, 0.16, 0.04), 0.72), 1.0, True, (0.1, 0.1)),
        finish(bm_wood, 'shrine_poles', pm('wood'), 0.0, True),
        finish(bm_flag, 'shrine_flags', cm('p_shrine_flag', (0.68, 0.08, 0.06), 0.85), 0.0, True),
    ]


def basket(seed=0):
    rng = random.Random(seed)
    s_off = rng.uniform(0.0, 50.0)
    bm_body = bmesh.new()
    bm_rim = bmesh.new()

    r_bot = rng.uniform(0.12, 0.15)
    r_top = rng.uniform(0.22, 0.27)
    h = rng.uniform(0.21, 0.26)
    prof = [
        (0.002, 0.0),
        (r_bot, 0.0),
        (r_bot + (r_top - r_bot) * 0.35, h * 0.28),
        (r_bot + (r_top - r_bot) * 0.75, h * 0.65),
        (r_top, h),
        (r_top - 0.015, h + 0.005),
        (r_bot + (r_top - r_bot) * 0.70 - 0.015, h * 0.65),
        (r_bot + (r_top - r_bot) * 0.32 - 0.015, h * 0.28),
        (r_bot - 0.015, 0.015),
        (0.002, 0.015),
    ]
    _lathe_bm(bm_body, prof, seg=22, wob=0.055, seed=s_off, uvs=1.8, cap_ends=True)

    # Thick wrapped rim coil
    rpts = []
    for k in range(25):
        a = k / 24.0 * 2.0 * math.pi
        nval = noise.noise((math.cos(a) * 2.2 + s_off, math.sin(a) * 2.2, h * 3.5 + s_off))
        rr = (r_top - 0.007) * (1.0 + 0.055 * nval)
        zz = h + 0.003 + 0.055 * 0.15 * r_top * noise.noise((math.cos(a) * 1.5, math.sin(a) * 1.5 + s_off, h * 2.0))
        rpts.append(Vector((math.cos(a) * rr, math.sin(a) * rr, zz)))
    _tube(bm_rim, rpts, [0.013] * 25, seg=6, cap0=False, cap1=False)

    return [
        finish(bm_body, 'basket_body', pm('weave'), 0.0, True),
        finish(bm_rim, 'basket_rim', cm('p_basket_rim', (0.36, 0.27, 0.15), 0.90), 0.8, True, (rng.random(), rng.random())),
    ]


def broom():
    rng = random.Random(303)
    bm_straw = bmesh.new()
    bm_bind = bmesh.new()

    # Hand broom resting flat on z=0, handle pointing toward -y, bristles fanned toward +y
    # Handle bundle (-0.42 .. -0.08)
    _tube(bm_straw, [(0.0, -0.42, 0.026), (0.0, -0.08, 0.028)], [0.024, 0.030], seg=10, cap0=True, cap1=True, wobble=0.05, seed=2.2)

    # Twine binding rings
    for by in (-0.36, -0.22, -0.10):
        _lathe_bm(
            bm_bind,
            [(0.024, -0.014), (0.033, -0.014), (0.033, 0.014), (0.024, 0.014), (0.024, -0.014)],
            seg=12,
            loc=(0.0, by, 0.027),
            rot=(math.pi * 0.5, 0.0, 0.0),
        )

    # Fanned straw/rib stalks resting on z=0
    n_stalks = 26
    for i in range(n_stalks):
        fan = (i / (n_stalks - 1) - 0.5) * 0.24
        z_layer = (i % 3) * 0.011
        y_end = rng.uniform(0.36, 0.45)
        pts = [
            Vector((fan * 0.08, -0.10, 0.024 + z_layer * 0.4)),
            Vector((fan * 0.45 + rng.uniform(-0.01, 0.01), 0.14, 0.016 + z_layer)),
            Vector((fan + rng.uniform(-0.015, 0.015), y_end, 0.008 + z_layer * 0.6)),
        ]
        _tube(bm_straw, pts, [0.007, 0.005, 0.003], seg=4, cap0=False, cap1=True)

    return [
        finish(bm_straw, 'broom_straw', pm('thatch'), 0.0, True),
        finish(bm_bind, 'broom_bind', cm('p_broom_bind', (0.18, 0.14, 0.10), 0.90), 0.8, True, (0.2, 0.4)),
    ]


def firewood(seed=0):
    rng = random.Random(seed)
    bm = bmesh.new()

    # Bottom row resting on z=0, upper layers stacked irregularly
    layers = [
        (7, 0.032, 0.22),
        (6, 0.082, 0.18),
        (4, 0.132, 0.13),
    ]
    idx = 0
    for count, z_base, y_span in layers:
        for i in range(count):
            idx += 1
            L = rng.uniform(0.52, 0.82)
            r0 = rng.uniform(0.020, 0.044)
            r1 = r0 * rng.uniform(0.68, 0.95)
            ang = rng.uniform(-0.22, 0.22)
            cy = (i / max(1, count - 1) - 0.5) * y_span * 2.0 + rng.uniform(-0.02, 0.02)
            cx = rng.uniform(-0.08, 0.08)
            cz = z_base + r0 * 0.85
            dx, dy = math.cos(ang) * L * 0.5, math.sin(ang) * L * 0.5
            pts = []
            rads = []
            for k in range(5):
                t = k / 4.0
                bend_y = noise.noise((t * 2.5, idx + seed, 1.3)) * 0.035 * math.sin(t * math.pi)
                bend_z = noise.noise((t * 2.5, idx + seed, 5.1)) * 0.020 * math.sin(t * math.pi)
                z = max(r0 * (1.0 - t) + r1 * t, cz + bend_z)
                pts.append(Vector((cx - dx + 2.0 * dx * t, cy - dy + 2.0 * dy * t + bend_y, z)))
                rads.append(r0 + (r1 - r0) * t)
            _tube(bm, pts, rads, seg=6, cap0=True, cap1=True, wobble=0.10, seed=seed * 7.1 + idx)

    return [finish(bm, 'firewood', pm('wood'), 0.0, True)]


def wall_ruin(seed=0):
    rng = random.Random(seed)
    s_off = rng.uniform(0.0, 50.0)
    bm_mud = bmesh.new()
    bm_stone = bmesh.new()

    L = 3.0
    nx, nz = 22, 6
    src = bmesh.new()

    dip_u = rng.uniform(0.35, 0.65)

    def top_h(x):
        u = (x + L * 0.5) / L
        arch = math.sin(u * math.pi) ** 0.55
        dip = 0.50 * math.exp(-((u - dip_u) / 0.14) ** 2)
        n = noise.noise((x * 1.3 + s_off, 1.7, s_off)) * 0.35 + noise.noise((x * 3.8 + s_off, 4.1, 0.5)) * 0.15
        return max(0.28, min(1.30, 0.32 + 0.85 * arch - dip + n))

    # Pre-sample profile so both front & back share exact broken top height
    heights = [top_h((i / nx - 0.5) * L) for i in range(nx + 1)]
    F = [[None] * (nz + 1) for _ in range(nx + 1)]
    B = [[None] * (nz + 1) for _ in range(nx + 1)]
    for i in range(nx + 1):
        x = (i / nx - 0.5) * L
        h = heights[i]
        for j in range(nz + 1):
            t = j / nz
            z = h * t
            half_y = 0.18 * (1.0 - 0.25 * t)
            nf = noise.noise((x * 2.2 + s_off, z * 2.2, 1.0)) * 0.025
            nb = noise.noise((x * 2.2 + s_off, z * 2.2, 7.0)) * 0.025
            F[i][j] = src.verts.new((x, -half_y + nf, z))
            B[i][j] = src.verts.new((x, half_y + nb, z))

    for i in range(nx):
        for j in range(nz):
            src.faces.new((F[i][j], F[i + 1][j], F[i + 1][j + 1], F[i][j + 1]))
            src.faces.new((B[i][j], B[i][j + 1], B[i + 1][j + 1], B[i + 1][j]))
        src.faces.new((F[i][nz], F[i + 1][nz], B[i + 1][nz], B[i][nz]))
        src.faces.new((B[i][0], B[i + 1][0], F[i + 1][0], F[i][0]))
    for j in range(nz):
        src.faces.new((B[0][j], B[0][j + 1], F[0][j + 1], F[0][j]))
        src.faces.new((F[nx][j], F[nx][j + 1], B[nx][j + 1], B[nx][j]))
    bmesh.ops.recalc_face_normals(src, faces=src.faces[:])
    _merge_bm(bm_mud, src)

    # Fallen rubble chunks around base at z=0
    for ri in range(6):
        rx = rng.uniform(-1.35, 1.35)
        ry = rng.choice((-1.0, 1.0)) * rng.uniform(0.18, 0.34)
        rs = rng.uniform(0.12, 0.24)
        _blob(
            bm_stone,
            (rx, ry, 0.0),
            (rs, rs * rng.uniform(0.7, 1.0), rs * rng.uniform(0.45, 0.7)),
            cuts=2,
            disp=0.16,
            seed=s_off + ri * 3.1,
            rot=(0.0, 0.0, rng.uniform(0.0, 2.0 * math.pi)),
            flat_bottom=True,
        )

    return [
        finish(bm_mud, 'wall_ruin_mud', pm('mud'), 0.45, True, (rng.random(), rng.random())),
        finish(bm_stone, 'wall_ruin_rubble', pm('stone'), 0.9, True, (rng.random(), rng.random())),
    ]


def lantern(on=True):
    bm_metal = bmesh.new()
    bm_glass = bmesh.new()

    # Fuel tank base (z=0..0.062)
    tank_prof = [
        (0.002, 0.0), (0.068, 0.0), (0.074, 0.008), (0.070, 0.036),
        (0.056, 0.054), (0.034, 0.064), (0.036, 0.074), (0.032, 0.076), (0.002, 0.076),
    ]
    _lathe_bm(bm_metal, tank_prof, seg=18, cap_ends=True)

    # Tiny filler cap on front-side (-y, +x)
    _tube(bm_metal, [(0.048, -0.025, 0.044), (0.056, -0.030, 0.058)], [0.008, 0.008], seg=8, cap0=False, cap1=True)

    # Two side air-tubes rising from tank sides to chimney collar
    for sx in (-1.0, 1.0):
        apts = [
            Vector((sx * 0.064, 0.0, 0.036)),
            Vector((sx * 0.078, 0.0, 0.068)),
            Vector((sx * 0.078, 0.0, 0.168)),
            Vector((sx * 0.052, 0.0, 0.205)),
            Vector((sx * 0.026, 0.0, 0.218)),
        ]
        _tube(bm_metal, apts, [0.0065] * 5, seg=6, cap0=False, cap1=False)

    # Chimney cap & top ring (z=0.195..0.28)
    cap_prof = [
        (0.002, 0.194), (0.040, 0.194), (0.046, 0.202), (0.028, 0.215),
        (0.024, 0.240), (0.042, 0.248), (0.038, 0.258), (0.018, 0.270), (0.002, 0.272),
    ]
    _lathe_bm(bm_metal, cap_prof, seg=18, cap_ends=True)

    # Wire protective guard ring around globe + bail carrying handle reaching z=0.28
    _lathe_bm(
        bm_metal,
        [(0.060, -0.0025), (0.064, -0.0025), (0.064, 0.0025), (0.060, 0.0025), (0.060, -0.0025)],
        seg=18,
        loc=(0.0, 0.0, 0.135),
    )
    bpts = [Vector((math.cos(math.pi * i / 12.0) * 0.078, 0.0, 0.202 + math.sin(math.pi * i / 12.0) * 0.078)) for i in range(13)]
    _tube(bm_metal, bpts, [0.0028] * 13, seg=5, cap0=True, cap1=True)

    # Glass globe (z=0.074..0.196)
    glass_prof = [
        (0.028, 0.074), (0.044, 0.088), (0.056, 0.125),
        (0.054, 0.162), (0.042, 0.186), (0.030, 0.196),
    ]
    _lathe_bm(bm_glass, glass_prof, seg=18, cap_ends=True)

    m_metal = cm('p_lantern_metal', (0.14, 0.13, 0.12), 0.52, 0.72)
    if on:
        m_glass = cm('p_lantern_glass_on', (1.0, 0.58, 0.20), 0.20, 0.0, 25)
    else:
        m_glass = cm('p_lantern_glass_off', (0.55, 0.58, 0.56), 0.15, 0.0, 0)

    return [
        finish(bm_metal, 'lantern_frame', m_metal, 0.8, True, (0.1, 0.1)),
        finish(bm_glass, 'lantern_glass', m_glass, 0.5, True, (0.2, 0.2)),
    ]


ALL = {
    'khejri': khejri,
    'dead_tree': dead_tree,
    'aak': aak,
    'grass': grass,
    'thorn': thorn,
    'stones': stones,
    'cart': cart,
    'haystack': haystack,
    'uple_wall': uple_wall,
    'charpai_out': charpai_out,
    'clothesline': clothesline,
    'trough': trough,
    'goat': goat,
    'camel_far': camel_far,
    'shrine': shrine,
    'basket': basket,
    'broom': broom,
    'firewood': firewood,
    'wall_ruin': wall_ruin,
    'lantern': lantern,
}
