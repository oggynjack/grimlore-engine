# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
from sets import *


def _wobble(bm, amp, freq, seed):
    s = Vector((seed * 3.7, seed * 5.3, seed * 2.1))
    for v in bm.verts:
        p = v.co * freq + s
        v.co += Vector((
            noise.noise(p),
            noise.noise(p + Vector((11.3, 4.7, 7.9))),
            noise.noise(p + Vector((23.1, 17.3, 2.9))),
        )) * amp


def _add_wall_strip(bm, pts_xz, hw, y_front, y_back, closed=False, seed=0):
    pts = []
    for p in pts_xz:
        v = Vector((p[0], p[1]))
        if not pts or (v - pts[-1]).length > 1e-4:
            pts.append(v)
    if closed and len(pts) > 2 and (pts[-1] - pts[0]).length < 1e-4:
        pts.pop()
    n = len(pts)
    if n < 2:
        return
    rings = []
    for i, p in enumerate(pts):
        if closed:
            p0 = pts[(i - 1) % n]
            p1 = pts[(i + 1) % n]
            t1 = (p - p0).normalized()
            t2 = (p1 - p).normalized()
            n1 = Vector((-t1.y, t1.x))
            n2 = Vector((-t2.y, t2.x))
            nsum = n1 + n2
            if nsum.length < 1e-4:
                nrm = n1
                scale = 1.0
            else:
                nrm = nsum.normalized()
                scale = min(1.6, 1.0 / max(0.5, nrm.dot(n1)))
        else:
            if i == 0:
                t = (pts[1] - p).normalized()
                nrm = Vector((-t.y, t.x))
                scale = 1.0
            elif i == n - 1:
                t = (p - pts[-2]).normalized()
                nrm = Vector((-t.y, t.x))
                scale = 1.0
            else:
                t1 = (p - pts[i - 1]).normalized()
                t2 = (pts[i + 1] - p).normalized()
                n1 = Vector((-t1.y, t1.x))
                n2 = Vector((-t2.y, t2.x))
                nsum = n1 + n2
                if nsum.length < 1e-4:
                    nrm = n1
                    scale = 1.0
                else:
                    nrm = nsum.normalized()
                    scale = min(1.6, 1.0 / max(0.5, nrm.dot(n1)))
        w = hw * scale * (1.0 + 0.14 * noise.noise((p.x * 18.0, p.y * 18.0, seed + i * 0.7)))
        off = nrm * w
        v0 = bm.verts.new((p.x - off.x, y_front, p.y - off.y))
        v1 = bm.verts.new((p.x + off.x, y_front, p.y + off.y))
        v2 = bm.verts.new((p.x + off.x, y_back, p.y + off.y))
        v3 = bm.verts.new((p.x - off.x, y_back, p.y - off.y))
        rings.append((v0, v1, v2, v3))

    count = n if closed else n - 1
    for i in range(count):
        a = rings[i]
        b = rings[(i + 1) % n]
        bm.faces.new((a[0], b[0], b[1], a[1]))  # front (-Y)
        bm.faces.new((a[1], b[1], b[2], a[2]))  # outer (+n)
        bm.faces.new((a[2], b[2], b[3], a[3]))  # back (+Y)
        bm.faces.new((a[3], b[3], b[0], a[0]))  # inner (-n)
    if not closed:
        a = rings[0]
        bm.faces.new((a[0], a[1], a[2], a[3]))  # start cap (-t)
        b = rings[-1]
        bm.faces.new((b[0], b[3], b[2], b[1]))  # end cap (+t)


def _add_wall_dot(bm, cx, cz, r, y_front, y_back, seed, seg=8):
    ring_f = []
    ring_b = []
    for k in range(seg):
        a = 2.0 * math.pi * k / seg
        ca, sa = math.cos(a), math.sin(a)
        rk = r * (1.0 + 0.16 * noise.noise((ca * 2.3 + cx * 7.0, sa * 2.3 + cz * 7.0, seed)))
        ring_f.append(bm.verts.new((cx + ca * rk, y_front, cz + sa * rk)))
        ring_b.append(bm.verts.new((cx + ca * rk, y_back, cz + sa * rk)))
    fc = bm.verts.new((cx, y_front - 0.002, cz))
    bc = bm.verts.new((cx, y_back, cz))
    for k in range(seg):
        kn = (k + 1) % seg
        bm.faces.new((fc, ring_f[k], ring_f[kn]))          # front (-Y)
        bm.faces.new((bc, ring_b[kn], ring_b[k]))          # back (+Y)
        bm.faces.new((ring_f[k], ring_b[k], ring_b[kn], ring_f[kn]))  # rim


def _subdiv_pts(pts, subs=4, wob=0.004, seed=0):
    out = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        for s in range(subs):
            t = s / subs
            px = ax + (bx - ax) * t
            pz = az + (bz - az) * t
            px += noise.noise((px * 9.0, pz * 9.0, seed + 1.1)) * wob
            pz += noise.noise((px * 9.0, pz * 9.0, seed + 4.3)) * wob
            out.append((px, pz))
    ex, ez = pts[-1]
    ex += noise.noise((ex * 9.0, ez * 9.0, seed + 1.1)) * wob
    ez += noise.noise((ex * 9.0, ez * 9.0, seed + 4.3)) * wob
    out.append((ex, ez))
    return out


# ---------------------------------------------------------------------------
# ON WALLS (plane y=0, front -y)
# ---------------------------------------------------------------------------

def mandana(seed=0):
    """White hand-painted Rajasthani folk motif (~0.9 m) of raised strips and dots."""
    rng = random.Random(seed)
    chalk = cm('p_mandana_chalk', (0.85, 0.82, 0.75), 0.93)
    bm = bmesh.new()
    yf, yb = -0.008, 0.004
    cz = 0.45
    hw = 0.42
    variant = seed % 3

    # Outer square frame
    sq = [(-hw, cz - hw), (hw, cz - hw), (hw, cz + hw), (-hw, cz + hw), (-hw, cz - hw)]
    _add_wall_strip(bm, _subdiv_pts(sq, 5, 0.005, seed), 0.0075, yf, yb, closed=True, seed=seed)

    # Inner square frame
    ih = 0.34
    sq_in = [(-ih, cz - ih), (ih, cz - ih), (ih, cz + ih), (-ih, cz + ih), (-ih, cz - ih)]
    _add_wall_strip(bm, _subdiv_pts(sq_in, 4, 0.004, seed + 2), 0.006, yf, yb, closed=True, seed=seed + 2)

    # Scalloped outer arcs along all 4 sides (hand-painted kangas border)
    for side in range(4):
        for k in range(5):
            u0 = -0.34 + k * 0.17
            u1 = u0 + 0.17
            arc = []
            for s in range(5):
                t = s / 4.0
                u = u0 + (u1 - u0) * t
                bulge = math.sin(math.pi * t) * 0.042
                if side == 0:
                    arc.append((u, cz + hw + bulge))
                elif side == 1:
                    arc.append((hw + bulge, cz + u))
                elif side == 2:
                    arc.append((u, cz - hw - bulge))
                else:
                    arc.append((-hw - bulge, cz + u))
            _add_wall_strip(bm, arc, 0.005, yf, yb, closed=False, seed=seed + side * 7 + k)

    # Central geometric chowk motif
    if variant == 0:
        # Interlaced 8-pointed lotus star
        d1 = [(0.0, cz - 0.31), (0.31, cz), (0.0, cz + 0.31), (-0.31, cz), (0.0, cz - 0.31)]
        _add_wall_strip(bm, _subdiv_pts(d1, 3, 0.004, seed + 5), 0.0065, yf, yb, closed=True, seed=seed + 5)
        r2 = 0.22
        d2 = [(-r2, cz - r2), (r2, cz - r2), (r2, cz + r2), (-r2, cz + r2), (-r2, cz - r2)]
        _add_wall_strip(bm, _subdiv_pts(d2, 3, 0.004, seed + 6), 0.006, yf, yb, closed=True, seed=seed + 6)
    elif variant == 1:
        # Double diamond + diagonal cross
        for r in (0.30, 0.18):
            dm = [(0.0, cz - r), (r, cz), (0.0, cz + r), (-r, cz), (0.0, cz - r)]
            _add_wall_strip(bm, _subdiv_pts(dm, 3, 0.004, seed + 8), 0.006, yf, yb, closed=True, seed=seed + 8)
        _add_wall_strip(bm, _subdiv_pts([(-0.24, cz - 0.24), (0.24, cz + 0.24)], 5, 0.004, seed + 9), 0.0055, yf, yb, False, seed + 9)
        _add_wall_strip(bm, _subdiv_pts([(-0.24, cz + 0.24), (0.24, cz - 0.24)], 5, 0.004, seed + 10), 0.0055, yf, yb, False, seed + 10)
    else:
        # Stepped diamond petals + axial cross
        dm = [(0.0, cz - 0.31), (0.31, cz), (0.0, cz + 0.31), (-0.31, cz), (0.0, cz - 0.31)]
        _add_wall_strip(bm, _subdiv_pts(dm, 3, 0.004, seed + 11), 0.0065, yf, yb, closed=True, seed=seed + 11)
        _add_wall_strip(bm, _subdiv_pts([(-0.31, cz), (0.31, cz)], 6, 0.004, seed + 12), 0.0055, yf, yb, False, seed + 12)
        _add_wall_strip(bm, _subdiv_pts([(0.0, cz - 0.31), (0.0, cz + 0.31)], 6, 0.004, seed + 13), 0.0055, yf, yb, False, seed + 13)

    # Central floral petals (8 small hand-painted strokes)
    for k in range(8):
        a = k * math.pi / 4.0 + rng.uniform(-0.04, 0.04)
        ca, sa = math.cos(a), math.sin(a)
        _add_wall_strip(
            bm,
            [(ca * 0.035, cz + sa * 0.035), (ca * 0.085, cz + sa * 0.085), (ca * 0.135, cz + sa * 0.135)],
            0.006, yf, yb, False, seed + 20 + k,
        )

    # Hand-dabbed chalk dots (bindis)
    dots = [(0.0, cz, 0.020)]
    for k in range(4):
        sx = -1 if k in (0, 3) else 1
        sz = -1 if k < 2 else 1
        # Corner pocket dots
        dots.append((sx * 0.28, cz + sz * 0.28, 0.015))
        dots.append((sx * 0.38, cz + sz * 0.38, 0.011))
        # Mid-side dots between frames
        a = k * math.pi / 2.0
        dots.append((math.cos(a) * 0.38, cz + math.sin(a) * 0.38, 0.013))
        dots.append((math.cos(a) * 0.18, cz + math.sin(a) * 0.18, 0.012))
    # Ring of 8 small dots around center
    for k in range(8):
        a = k * math.pi / 4.0 + math.pi / 8.0
        dots.append((math.cos(a) * 0.11, cz + math.sin(a) * 0.11, 0.010))
    # Scallop peak dots (top and bottom)
    for k in range(5):
        u = -0.34 + (k + 0.5) * 0.17
        dots.append((u, cz + hw + 0.062, 0.009))
        dots.append((u, cz - hw - 0.062, 0.009))

    for idx, (dx, dz, dr) in enumerate(dots):
        jx = dx + rng.uniform(-0.004, 0.004)
        jz = dz + rng.uniform(-0.004, 0.004)
        jr = dr * rng.uniform(0.88, 1.12)
        _add_wall_dot(bm, jx, jz, jr, yf - 0.001, yb, seed + idx * 1.3, seg=8)

    return [finish(bm, 'mandana', chalk, 1.0, False, (0.0, 0.0))]


def toran():
    """Door hanging of small cloth pennants, 1.2 m wide, sitting on y=0 front -y."""
    rng = random.Random(42)
    out = []
    m_cord = pm('weave')
    m_cols = [
        cm('p_toran_red', (0.58, 0.11, 0.09), 0.88),
        cm('p_toran_yellow', (0.76, 0.50, 0.10), 0.88),
        cm('p_toran_green', (0.14, 0.36, 0.20), 0.88),
    ]
    m_cream = cm('p_toran_cream', (0.80, 0.72, 0.56), 0.90)

    def cord_z(x):
        return 0.225 - 0.032 * (1.0 - (x / 0.60) ** 2)

    # Top hanging twisted rope cord
    cord_pts = []
    for i in range(25):
        x = -0.60 + 1.20 * i / 24.0
        y = -0.006 - 0.006 * math.sin(math.pi * i / 24.0)
        z = cord_z(x) + noise.noise((x * 5.0, 1.2, 0.3)) * 0.003
        cord_pts.append((x, y, z))
    out.append(rope('toran_cord', cord_pts, 0.0065, m_cord, seg=6, twist=50))

    # Fabric header strip + 9 alternating cloth pennants
    bms = [bmesh.new(), bmesh.new(), bmesh.new()]
    bm_tassel = bmesh.new()

    # Header band divided into 18 segments in red
    hdr_nx, hdr_nz = 18, 2
    T = {}
    B = {}
    for i in range(hdr_nx + 1):
        x = -0.58 + 1.16 * i / hdr_nx
        zt = cord_z(x)
        for j in range(hdr_nz + 1):
            z = zt - 0.028 * (1.0 - j / hdr_nz)
            y = -0.010 - 0.004 * math.sin(x * 9.0) + noise.noise((x * 6.0, z * 6.0, 3.0)) * 0.003
            T[i, j] = bms[0].verts.new((x, y, z))
            B[i, j] = bms[0].verts.new((x, y + 0.005, z))
    for i in range(hdr_nx):
        for j in range(hdr_nz):
            bms[0].faces.new((T[i, j], T[i + 1, j], T[i + 1, j + 1], T[i, j + 1]))
            bms[0].faces.new((B[i, j], B[i, j + 1], B[i + 1, j + 1], B[i + 1, j]))
            if j == 0:
                bms[0].faces.new((B[i, 0], B[i + 1, 0], T[i + 1, 0], T[i, 0]))
            if j == hdr_nz - 1:
                bms[0].faces.new((T[i, hdr_nz], T[i + 1, hdr_nz], B[i + 1, hdr_nz], B[i, hdr_nz]))
            if i == 0:
                bms[0].faces.new((T[0, j], T[0, j + 1], B[0, j + 1], B[0, j]))
            if i == hdr_nx - 1:
                bms[0].faces.new((B[hdr_nx, j], B[hdr_nx, j + 1], T[hdr_nx, j + 1], T[hdr_nx, j]))

    # 9 pointed cloth pennants hanging from header
    n_pen = 9
    for p in range(n_pen):
        cx = -0.49 + p * (0.98 / (n_pen - 1))
        z_top = cord_z(cx) - 0.024
        ph = 0.145 + rng.uniform(-0.012, 0.012)
        pw = 0.056
        bm = bms[p % 3]

        # Build a 4-row x 3-col tapered folded pennant with thickness
        rows = 4
        cols = 3
        F = {}
        K = {}
        for r in range(rows + 1):
            tv = r / rows  # 0 at tip, 1 at top
            w_row = pw * (0.12 + 0.88 * tv)
            z = z_top - ph * (1.0 - tv)
            for c in range(cols + 1):
                tu = c / cols - 0.5
                x = cx + tu * w_row * 2.0
                fold = 0.008 * math.cos(tu * math.pi * 2.0) * (1.0 - tv * 0.5)
                y = -0.014 - fold + noise.noise((x * 12.0, z * 12.0, p * 2.1)) * 0.004
                F[c, r] = bm.verts.new((x, y, z))
                K[c, r] = bm.verts.new((x, y + 0.004, z))
        for c in range(cols):
            for r in range(rows):
                bm.faces.new((F[c, r], F[c + 1, r], F[c + 1, r + 1], F[c, r + 1]))
                bm.faces.new((K[c, r], K[c, r + 1], K[c + 1, r + 1], K[c + 1, r]))
                if r == 0:
                    bm.faces.new((K[c, 0], K[c + 1, 0], F[c + 1, 0], F[c, 0]))
                if r == rows - 1:
                    bm.faces.new((F[c, rows], F[c + 1, rows], K[c + 1, rows], K[c, rows]))
                if c == 0:
                    bm.faces.new((F[0, r], F[0, r + 1], K[0, r + 1], K[0, r]))
                if c == cols - 1:
                    bm.faces.new((K[cols, r], K[cols, r + 1], F[cols, r + 1], F[cols, r]))

        # Small cream bead & tassel cone at bottom tip of each pennant
        tz = z_top - ph
        ty = -0.014
        _add_tassel(bm_tassel, cx, ty, tz, 0.010, 0.028)

    # Two longer end tassels at x = ±0.58
    for sx in (-1.0, 1.0):
        ex = sx * 0.58
        _add_tassel(bm_tassel, ex, -0.012, cord_z(ex) - 0.02, 0.014, 0.095)

    for idx, bm in enumerate(bms):
        out.append(finish(bm, f'toran_cloth_{idx}', m_cols[idx], 2.0, True, (0.0, 0.0)))
    out.append(finish(bm_tassel, 'toran_tassels', m_cream, 2.0, True, (0.0, 0.0)))
    return out


def _add_tassel(bm, x, y, z_top, r, h, seg=6):
    # Flared tassel skirt up to small spherical-ish bead (bottom-up for outward normals)
    prof = [
        (0.002, -h + 0.002),
        (r * 1.15, -h),
        (r * 0.40, -0.012),
        (r * 0.75, -0.004),
        (0.002, 0.002),
    ]
    R = []
    for rp, dz in prof:
        R.append([bm.verts.new((x + math.cos(2.0 * math.pi * k / seg) * rp,
                                y + math.sin(2.0 * math.pi * k / seg) * rp,
                                z_top + dz)) for k in range(seg)])
    for i in range(len(prof) - 1):
        for k in range(seg):
            kn = (k + 1) % seg
            bm.faces.new((R[i][k], R[i][kn], R[i + 1][kn], R[i + 1][k]))


def shelf_pots(seed=0):
    """Mud wall shelf with corbels, brass and clay pots (plane y=0, front -y)."""
    rng = random.Random(seed)
    out = []
    md = pm('mud')
    cl = pm('clay', 0.82)
    br = cm('p_shelf_brass', (0.65, 0.48, 0.18), 0.34, 0.88)

    w = 0.76 + rng.uniform(-0.04, 0.06)
    d = 0.22
    z_shelf_bot = 0.105
    z_shelf_top = 0.148

    # Hand-plastered mud shelf slab (embedded slightly behind y=0)
    out.append(box(
        'mud_shelf',
        (w, d + 0.02, z_shelf_top - z_shelf_bot),
        (0.0, -(d - 0.02) / 2.0, (z_shelf_bot + z_shelf_top) / 2.0),
        md, 0.6, 0.016, 0.014, 3, seed=seed + 1,
    ))

    # Two mud corbel brackets beneath the shelf down to z=0
    for sx in (-1.0, 1.0):
        cx = sx * (w * 0.32)
        bm = bmesh.new()
        # Tapered bracket from (z=0, y=-0.04) up to (z=z_shelf_bot+0.005, y=-d*0.86)
        hw = 0.036
        nx, ny = 2, 3
        # Build via 4-sided profile along Z
        z_levels = [0.0, 0.045, 0.085, z_shelf_bot + 0.005]
        y_fronts = [-0.035, -0.085, -0.145, -d * 0.86]
        rings = []
        for zl, yf in zip(z_levels, y_fronts):
            yb = 0.015
            w_loc = hw * (0.85 + 0.25 * (zl / z_shelf_bot))
            v0 = bm.verts.new((cx - w_loc, yf, zl))
            v1 = bm.verts.new((cx + w_loc, yf, zl))
            v2 = bm.verts.new((cx + w_loc, yb, zl))
            v3 = bm.verts.new((cx - w_loc, yb, zl))
            rings.append((v0, v1, v2, v3))
        for i in range(len(rings) - 1):
            a, b = rings[i], rings[i + 1]
            bm.faces.new((a[0], a[1], b[1], b[0]))  # front (-Y)
            bm.faces.new((a[1], a[2], b[2], b[1]))  # right (+X)
            bm.faces.new((a[2], a[3], b[3], b[2]))  # back (+Y)
            bm.faces.new((a[3], a[0], b[0], b[3]))  # left (-X)
        bm.faces.new((rings[0][0], rings[0][3], rings[0][2], rings[0][1]))  # bottom (-Z)
        bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))  # top (+Z)
        _wobble(bm, 0.006, 9.0, seed + sx * 4.0)
        for v in bm.verts:
            if v.co.z < 0.0:
                v.co.z = 0.0
        out.append(finish(bm, 'shelf_corbel', md, 0.6, True, (0.0, 0.0)))

    # Vessels sitting on shelf top (z = z_shelf_top - 0.004)
    pz = z_shelf_top - 0.004
    positions = [-w * 0.28 + rng.uniform(-0.02, 0.02),
                 0.0 + rng.uniform(-0.02, 0.02),
                 w * 0.28 + rng.uniform(-0.02, 0.02)]
    if seed % 2 == 1:
        positions.reverse()

    # 1. Brass lota (rounded water pot with flared neck)
    lota_prof = [
        (0.001, 0.0), (0.042, 0.0), (0.068, 0.035), (0.072, 0.078),
        (0.048, 0.118), (0.036, 0.138), (0.056, 0.165), (0.052, 0.168),
        (0.032, 0.138), (0.040, 0.112), (0.001, 0.09),
    ]
    out.append(lathe('brass_lota', lota_prof, br, (positions[0], -0.11 + rng.uniform(-0.01, 0.01), pz), 20))

    # 2. Clay handi pot
    handi_prof = [
        (0.001, 0.0), (0.055, 0.0), (0.102, 0.055), (0.108, 0.115),
        (0.075, 0.165), (0.058, 0.185), (0.072, 0.205), (0.065, 0.208),
        (0.050, 0.182), (0.001, 0.12),
    ]
    h_pot = lathe('shelf_handi', handi_prof, cl, (positions[1], -0.12 + rng.uniform(-0.01, 0.01), pz), 20)
    h_pot.rotation_euler = (0.0, 0.0, rng.uniform(0, 6.28))
    out.append(h_pot)

    # 3. Brass katori bowl + small clay potlet or stacked brass tumbler
    if seed % 3 == 0:
        tumbler_prof = [
            (0.001, 0.0), (0.034, 0.0), (0.040, 0.06), (0.046, 0.105),
            (0.052, 0.115), (0.048, 0.116), (0.042, 0.103), (0.035, 0.05), (0.001, 0.012),
        ]
        out.append(lathe('brass_glass', tumbler_prof, br, (positions[2], -0.105, pz), 18))
    else:
        katori_prof = [
            (0.001, 0.0), (0.038, 0.0), (0.058, 0.028), (0.062, 0.054),
            (0.058, 0.055), (0.052, 0.028), (0.034, 0.008), (0.001, 0.008),
        ]
        out.append(lathe('brass_katori', katori_prof, br, (positions[2], -0.105, pz), 18))
        small_pot = pot('shelf_pot_sm', (positions[2], -0.105, pz + 0.048), 0.38)
        out.append(small_pot)

    return out


def pegs_clothes(seed=0):
    """Three wooden pegs on wall (y=0, front -y) with hanging shawl, bag and rope."""
    rng = random.Random(seed)
    out = []
    wd = pm('wood')
    wv = pm('weave')

    shawl_opts = [
        ('p_shawl_madder', (0.52, 0.14, 0.12)),
        ('p_shawl_indigo', (0.14, 0.20, 0.34)),
        ('p_shawl_mustard', (0.64, 0.44, 0.12)),
    ]
    sh_name, sh_col = shawl_opts[seed % len(shawl_opts)]
    m_shawl = cm(sh_name, sh_col, 0.90)
    m_bag = cm('p_jhola_cotton', (0.66, 0.59, 0.47), 0.93)
    m_bag_trim = cm('p_jhola_trim', (0.48, 0.16, 0.12), 0.90)

    peg_xs = [-0.26 + rng.uniform(-0.02, 0.02),
              0.0 + rng.uniform(-0.02, 0.02),
              0.26 + rng.uniform(-0.02, 0.02)]
    peg_zs = [0.62 + rng.uniform(-0.02, 0.02) for _ in range(3)]

    # Three crooked wooden pegs angled slightly upward so items hang naturally
    for i in range(3):
        px, pz = peg_xs[i], peg_zs[i]
        out.append(cyl(
            f'peg_{i}',
            (px, 0.015, pz - 0.01),
            (px + rng.uniform(-0.008, 0.008), -0.105, pz + 0.028),
            0.016, 0.012, wd, seg=8, wob=0.005, uvs=1.2, rings=4,
        ))
        # Small bulbous tip knob
        out.append(cyl(
            f'peg_knob_{i}',
            (px, -0.095, pz + 0.025),
            (px, -0.115, pz + 0.031),
            0.012, 0.017, wd, seg=8, wob=0.002, uvs=1.0, rings=2,
        ))

    # 1. Hanging shawl draped over peg 0 (gathered at top, flared pleated folds below)
    sx, sz = peg_xs[0], peg_zs[0] + 0.012
    bm_sh = bmesh.new()
    nx, nz = 10, 12
    F, B = {}, {}
    sh_len = 0.58 + rng.uniform(-0.03, 0.02)
    for i in range(nx + 1):
        u = i / nx - 0.5  # -0.5..0.5
        for j in range(nz + 1):
            v = j / nz  # 0 at bottom, 1 at peg
            # Narrow pinch at peg (v=1), flaring into folds below
            spread = 0.032 + 0.125 * (1.0 - v ** 1.4)
            x = sx + u * spread * 2.0 + math.sin(v * 3.0) * 0.006
            z = sz - (1.0 - v) * sh_len + abs(u) * 0.025 * (1.0 - v)
            z = max(0.01, z)
            # Soft vertical pleats + hang drape away from wall
            pleat = 0.013 * math.sin(u * math.pi * 5.0) * (1.0 - v * 0.75)
            drape_y = -0.055 + 0.028 * (1.0 - v) - 0.025 * (v ** 3)
            y = drape_y - pleat + noise.noise((x * 11.0, z * 11.0, seed + 3.0)) * 0.004
            F[i, j] = bm_sh.verts.new((x, y, z))
            B[i, j] = bm_sh.verts.new((x, y + 0.007, z))
    for i in range(nx):
        for j in range(nz):
            bm_sh.faces.new((F[i, j], F[i + 1, j], F[i + 1, j + 1], F[i, j + 1]))
            bm_sh.faces.new((B[i, j], B[i, j + 1], B[i + 1, j + 1], B[i + 1, j]))
            if j == 0:
                bm_sh.faces.new((B[i, 0], B[i + 1, 0], F[i + 1, 0], F[i, 0]))
            if j == nz - 1:
                bm_sh.faces.new((F[i, nz], F[i + 1, nz], B[i + 1, nz], B[i, nz]))
            if i == 0:
                bm_sh.faces.new((F[0, j], F[0, j + 1], B[0, j + 1], B[0, j]))
            if i == nx - 1:
                bm_sh.faces.new((B[nx, j], B[nx, j + 1], F[nx, j + 1], F[nx, j]))
    out.append(finish(bm_sh, 'hanging_shawl', m_shawl, 1.5, True, (0.0, 0.0)))

    # 2. Hanging cotton shoulder bag (jhola) on peg 1
    bx, bz = peg_xs[1], peg_zs[1] + 0.012
    # Strap loop over peg down to bag top
    strap_pts = [
        (bx - 0.085, -0.055, bz - 0.23),
        (bx - 0.055, -0.062, bz - 0.11),
        (bx - 0.016, -0.068, bz - 0.015),
        (bx, -0.065, bz + 0.008),
        (bx + 0.016, -0.068, bz - 0.015),
        (bx + 0.055, -0.062, bz - 0.11),
        (bx + 0.085, -0.055, bz - 0.23),
    ]
    out.append(rope('jhola_strap', strap_pts, 0.009, m_bag, seg=6, twist=15))

    # Soft stuffed/hanging cloth pouch body
    bm_bg = bmesh.new()
    bmesh.ops.create_cube(bm_bg, size=1.0)
    bmesh.ops.subdivide_edges(bm_bg, edges=bm_bg.edges[:], cuts=4, use_grid_fill=True)
    for v in bm_bg.verts:
        ux, uy, uz = v.co.x, v.co.y, v.co.z  # -0.5..0.5
        # Wider and plumper at bottom, pinched near top corners
        sag_w = 0.22 * (1.0 - 0.16 * (uz + 0.5))
        bulge_y = 0.075 * (1.0 - 0.65 * (uz + 0.2) ** 2) * math.cos(ux * math.pi * 0.7)
        bulge_y = max(0.025, bulge_y)
        px = bx + ux * sag_w
        py = -0.052 + uy * bulge_y + 0.012 * (uz - 0.5)
        pz = (bz - 0.34) + uz * 0.24 - 0.018 * (1.0 - abs(ux) * 2.0) * (uz > 0.3)
        pz = max(0.01, pz)
        v.co = Vector((px, py, pz))
    _wobble(bm_bg, 0.006, 10.0, seed + 14.0)
    out.append(finish(bm_bg, 'jhola_bag', m_bag, 1.5, True, (0.0, 0.0)))

    # Decorative woven border band on bag front
    out.append(box('jhola_band', (0.19, 0.016, 0.032), (bx, -0.092, bz - 0.33), m_bag_trim, 1.0, 0.005, 0.004, 1, seed=seed + 19))

    # 3. Coiled rope hanging on peg 2
    rx, rz = peg_xs[2], peg_zs[2] + 0.010
    coil_pts = []
    turns = 4
    pts_per_turn = 18
    for k in range(turns * pts_per_turn + 1):
        t = k / pts_per_turn
        a = t * 2.0 * math.pi
        rad_x = 0.095 + 0.012 * math.sin(t * 2.3)
        rad_z = 0.165 + 0.010 * math.cos(t * 1.9)
        cx = rx + math.sin(a) * rad_x
        cz = (rz - 0.16) + math.cos(a) * rad_z
        cz = max(0.02, cz)
        cy = -0.055 - (t / turns) * 0.032 + 0.006 * math.cos(a * 2.0)
        coil_pts.append((cx, cy, cz))
    out.append(rope('hanging_rope', coil_pts, 0.0095, wv, seg=7, twist=55))

    # Loose dangling rope end
    tail_pts = [
        (rx + 0.085, -0.082, rz - 0.18),
        (rx + 0.092, -0.075, rz - 0.34),
        (rx + 0.078, -0.068, max(0.02, rz - 0.50)),
    ]
    out.append(rope('hanging_rope_tail', tail_pts, 0.0095, wv, seg=7, twist=55))

    return out


def calendar_frame():
    """Old small framed picture on wall (plane y=0, front -y), plain colours only."""
    rng = random.Random(19)
    out = []
    wd = pm('wood')
    wv = pm('weave')
    m_nail = cm('p_cal_nail', (0.16, 0.14, 0.13), 0.55, 0.78)
    m_paper = cm('p_cal_paper', (0.78, 0.71, 0.57), 0.92)
    m_saffron = cm('p_cal_saffron', (0.72, 0.35, 0.11), 0.88)
    m_red = cm('p_cal_red', (0.55, 0.12, 0.09), 0.88)
    m_gold = cm('p_cal_gold', (0.74, 0.54, 0.16), 0.82)
    m_ink = cm('p_cal_ink', (0.18, 0.16, 0.15), 0.90)

    w, h = 0.29, 0.38
    cz = 0.20
    tilt = 0.032  # slight hand-hung tilt around Y

    parts = []
    # Four weathered wooden frame rails
    parts.append(box('cal_top', (w, 0.026, 0.024), (0.0, -0.011, cz + h / 2 - 0.012), wd, 1.2, 0.004, 0.002, 1, seed=1))
    parts.append(box('cal_bot', (w, 0.026, 0.024), (0.0, -0.011, cz - h / 2 + 0.012), wd, 1.2, 0.004, 0.002, 1, seed=2))
    parts.append(box('cal_l', (0.024, 0.026, h - 0.048), (-w / 2 + 0.012, -0.011, cz), wd, 1.2, 0.004, 0.002, 1, seed=3))
    parts.append(box('cal_r', (0.024, 0.026, h - 0.048), (w / 2 - 0.012, -0.011, cz), wd, 1.2, 0.004, 0.002, 1, seed=4))

    # Faded cream mat/paper backing
    parts.append(box('cal_paper', (w - 0.044, 0.008, h - 0.044), (0.0, -0.003, cz), m_paper, 1.0, 0.0))

    # Plain-colour calendar print blocks inside the mat
    parts.append(box('cal_art_bg', (0.20, 0.004, 0.20), (0.0, -0.007, cz + 0.045), m_saffron, 1.0, 0.0))
    parts.append(box('cal_art_arch', (0.14, 0.004, 0.14), (0.0, -0.009, cz + 0.045), m_red, 1.0, 0.01))
    parts.append(cyl('cal_sun', (0.0, -0.011, cz + 0.075), (0.0, -0.012, cz + 0.075), 0.036, 0.036, m_gold, seg=14, wob=0.0, rings=1))

    # Faded calendar header & grid strips at bottom of print
    parts.append(box('cal_hdr', (0.19, 0.003, 0.016), (0.0, -0.007, cz - 0.080), m_red, 1.0, 0.0))
    for k in range(3):
        parts.append(box(f'cal_row_{k}', (0.18, 0.002, 0.007), (0.0, -0.007, cz - 0.102 - k * 0.016), m_ink, 1.0, 0.0))

    # Apply slight hand-hung tilt around pivot at top nail
    pivot = Vector((0.0, 0.0, cz + h / 2 + 0.055))
    rot_m = Matrix.Translation(pivot) @ Matrix.Rotation(tilt, 4, 'Y') @ Matrix.Translation(-pivot)
    for ob in parts:
        ob.matrix_world = rot_m @ ob.matrix_world
        # Ensure nothing dips below z=0
        if ob.location.z < 0.015:
            ob.location.z = 0.015
    out.extend(parts)

    # Small iron nail and V-shaped hanging string
    out.append(cyl('cal_nail', (0.0, 0.012, pivot.z), (0.0, -0.022, pivot.z + 0.003), 0.0035, 0.0035, m_nail, seg=6, wob=0.0, rings=1))
    cord_pts = [
        (-0.085, -0.008, cz + h / 2 - 0.01),
        (0.0, -0.014, pivot.z),
        (0.085, -0.008, cz + h / 2 - 0.01),
    ]
    out.append(rope('cal_cord', cord_pts, 0.0025, wv, seg=5, twist=20))
    return out


# ---------------------------------------------------------------------------
# INSIDE (standing on z=0, around x=y=0, front -y)
# ---------------------------------------------------------------------------

def chulha(lit=False):
    """Mud stove (mitti ka chulha) with cooking pot; embers emit light if lit."""
    rng = random.Random(7)
    out = []
    md = pm('mud')
    cl = pm('clay', 0.82)
    wd = pm('wood')
    m_ash = cm('p_chulha_ash', (0.22, 0.20, 0.19), 0.96)
    m_char = cm('p_chulha_char', (0.06, 0.05, 0.045), 0.95)
    m_lid = cm('p_chulha_lid', (0.36, 0.19, 0.12), 0.86)

    # 1. U-shaped mud stove body (open toward -y)
    bm = bmesh.new()
    n_arc = 18
    r_in, r_out = 0.125, 0.195
    h_wall = 0.225
    # Cross-section points (r, z) in clockwise order when viewed from +theta
    sec = [
        (r_in, 0.0),
        (r_in, h_wall * 0.86),
        (r_in + 0.014, h_wall),
        (r_out - 0.014, h_wall),
        (r_out, h_wall * 0.84),
        (r_out + 0.028, 0.0),
    ]
    rings = []
    for i in range(n_arc + 1):
        t = i / n_arc
        th = (-0.70 + 1.40 * t) * math.pi  # 0 at +Y back, +/-0.7*pi at -Y front opening
        sx, cy = math.sin(th), math.cos(th)
        # 3 raised mud lugs (dandi) at back and sides to rest the pot on
        lug = 0.0
        for lug_th in (-0.42 * math.pi, 0.0, 0.42 * math.pi):
            lug = max(lug, math.exp(-((th - lug_th) / 0.18) ** 2) * 0.028)
        ring = []
        for r, z in sec:
            # Stretch slightly deeper in Y
            px = sx * r
            py = cy * r * 1.12
            pz = z + (lug if z > h_wall * 0.75 else 0.0)
            if z > 0.005:
                px += noise.noise((px * 9.0, py * 9.0, pz * 9.0 + 1.0)) * 0.007
                py += noise.noise((px * 9.0, py * 9.0, pz * 9.0 + 4.0)) * 0.007
                pz += noise.noise((px * 9.0, py * 9.0, pz * 9.0 + 8.0)) * 0.005
            ring.append(bm.verts.new((px, py, max(0.0, pz))))
        rings.append(ring)

    m_sec = len(sec)
    for i in range(n_arc):
        a, b = rings[i], rings[i + 1]
        for k in range(m_sec):
            kn = (k + 1) % m_sec
            bm.faces.new((a[k], b[k], b[kn], a[kn]))
    # Start cap (-theta) and end cap (+theta)
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1][::-1])
    out.append(finish(bm, 'chulha_body', md, 0.8, True, (0.0, 0.0)))

    # Mud hearth base pad under firebox and apron toward -y
    out.append(box('chulha_pad', (0.36, 0.42, 0.024), (0.0, -0.02, 0.012), md, 0.8, 0.010, 0.006, 2, seed=7))

    # Ash bed inside firebox
    bm_ash = bmesh.new()
    bmesh.ops.create_icosphere(bm_ash, subdivisions=2, radius=1.0)
    for v in bm_ash.verts:
        v.co = Vector((v.co.x * 0.11, v.co.y * 0.12 - 0.02, max(0.018, 0.025 + v.co.z * 0.022)))
    _wobble(bm_ash, 0.006, 18.0, 7.2)
    out.append(finish(bm_ash, 'chulha_ash', m_ash, 1.5, True, (0.0, 0.0)))

    # Firewood sticks protruding toward -y with charred inner ends
    for sx, ang, y_off in ((-0.032, 0.24, -0.17), (0.028, -0.20, -0.19)):
        p_in = (sx * 0.5, 0.03, 0.055)
        p_mid = (sx + math.sin(ang) * 0.08, -0.09, 0.045)
        p_out = (sx + math.sin(ang) * 0.18, y_off - 0.07, 0.032)
        out.append(cyl('chulha_char_tip', p_in, p_mid, 0.017, 0.020, m_char, seg=7, wob=0.004, rings=3))
        out.append(cyl('chulha_wood_stick', p_mid, p_out, 0.020, 0.022, wd, seg=7, wob=0.004, rings=3))

    # Embers / flames (or cold charcoal) inside the firebox
    if lit:
        m_ember = cm('p_chulha_ember', (1.0, 0.24, 0.03), 0.88, 0.0, 22.0)
        m_flame = cm('p_chulha_flame', (1.0, 0.48, 0.10), 0.90, 0.0, 48.0)
        bm_em = bmesh.new()
        for k in range(7):
            ex = rng.uniform(-0.06, 0.06)
            ey = rng.uniform(-0.07, 0.05)
            ez = rng.uniform(0.038, 0.056)
            er = rng.uniform(0.016, 0.026)
            res = bmesh.ops.create_icosphere(bm_em, subdivisions=1, radius=er)
            for v in res['verts']:
                v.co = Vector((v.co.x + ex, v.co.y + ey, max(0.025, v.co.z * 0.65 + ez)))
        out.append(finish(bm_em, 'chulha_embers', m_ember, 1.0, True, (0.0, 0.0)))

        for k, (fx, fy) in enumerate(((-0.015, -0.02), (0.02, -0.035), (0.0, 0.01))):
            out.append(lathe(
                f'chulha_flame_{k}',
                [(0.001, 0.0), (0.012, 0.012), (0.015, 0.032), (0.009, 0.058), (0.003, 0.082), (0.001, 0.095)],
                m_flame, (fx, fy, 0.050), seg=10,
            ))
    else:
        bm_ch = bmesh.new()
        for k in range(6):
            ex = rng.uniform(-0.06, 0.06)
            ey = rng.uniform(-0.06, 0.05)
            er = rng.uniform(0.015, 0.024)
            res = bmesh.ops.create_icosphere(bm_ch, subdivisions=1, radius=er)
            for v in res['verts']:
                v.co = Vector((v.co.x + ex, v.co.y + ey, max(0.025, v.co.z * 0.6 + 0.044)))
        out.append(finish(bm_ch, 'chulha_charcoals', m_char, 1.0, False, (0.0, 0.0)))

    # Cooking handi pot resting on the 3 lugs at z = h_wall + 0.005
    pz = h_wall + 0.005
    handi_prof = [
        (0.001, 0.0), (0.065, 0.0), (0.125, 0.055), (0.132, 0.115),
        (0.092, 0.168), (0.075, 0.188), (0.092, 0.208), (0.084, 0.212),
        (0.068, 0.185), (0.001, 0.13),
    ]
    out.append(lathe('chulha_pot', handi_prof, cl, (0.0, 0.0, pz), seg=22))

    # Slightly askew clay lid on pot
    lid_prof = [
        (0.001, 0.0), (0.088, 0.024), (0.094, 0.028), (0.082, 0.032),
        (0.022, 0.016), (0.016, 0.036), (0.001, 0.038),
    ]
    lid = lathe('chulha_lid', lid_prof, m_lid, (0.006, -0.005, pz + 0.186), seg=18)
    lid.rotation_euler = (0.05, -0.04, 0.4)
    out.append(lid)

    return out


def trunk():
    """Tin trunk (0.8 m wide), faded blue with rust patches, front -y."""
    out = []
    m_blue = cm('p_trunk_blue', (0.18, 0.31, 0.41), 0.56, 0.45)
    m_rust = cm('p_trunk_rust', (0.35, 0.15, 0.07), 0.88, 0.25)
    m_iron = cm('p_trunk_iron', (0.17, 0.15, 0.14), 0.50, 0.78)

    w, d, h_box = 0.78, 0.43, 0.295
    z_foot = 0.016

    # Four rusted bottom runners/skids
    for sx in (-0.34, 0.34):
        out.append(box('trunk_skid', (0.045, d + 0.01, z_foot), (sx, 0.0, z_foot / 2), m_rust, 1.0, 0.004))

    # Main tin trunk box with subtle oil-canning dent wobble
    out.append(box('trunk_body', (w, d, h_box), (0.0, 0.0, z_foot + h_box / 2), m_blue, 0.8, 0.010, 0.0035, 3, seed=12))

    # Horizontal strengthening ribs around body
    for zr in (0.10, 0.22):
        out.append(box('trunk_rib', (w + 0.008, d + 0.008, 0.014), (0.0, 0.0, z_foot + zr), m_blue, 0.8, 0.004, 0.001, 1, seed=13))

    # Overhanging lid with slightly domed top
    bm_lid = bmesh.new()
    bmesh.ops.create_cube(bm_lid, size=1.0)
    bmesh.ops.subdivide_edges(bm_lid, edges=bm_lid.edges[:], cuts=3, use_grid_fill=True)
    for v in bm_lid.verts:
        ux, uy, uz = v.co.x, v.co.y, v.co.z
        dome = 0.014 * max(0.0, 1.0 - (ux * 1.9) ** 2) * max(0.0, 1.0 - (uy * 1.9) ** 2) if uz > 0 else 0.0
        v.co = Vector((ux * (w + 0.024), uy * (d + 0.024), z_foot + h_box + 0.022 + uz * 0.052 + dome))
    _wobble(bm_lid, 0.0025, 6.0, 12.4)
    out.append(finish(bm_lid, 'trunk_lid', m_blue, 0.8, True, (0.0, 0.0)))

    # Rusted edge straps and corner protectors
    for sx in (-1.0, 1.0):
        out.append(box('trunk_corner_str', (0.026, 0.026, h_box + 0.004), (sx * (w / 2 - 0.004), -(d / 2 - 0.004), z_foot + h_box / 2), m_rust, 1.0, 0.003, 0.002, 1, seed=15))
        out.append(box('trunk_corner_bk', (0.026, 0.026, h_box + 0.004), (sx * (w / 2 - 0.004), (d / 2 - 0.004), z_foot + h_box / 2), m_rust, 1.0, 0.003, 0.002, 1, seed=16))
        out.append(box('trunk_lid_strap', (0.032, d + 0.028, 0.058), (sx * (w * 0.44), 0.0, z_foot + h_box + 0.024), m_rust, 1.0, 0.004, 0.002, 1, seed=17))

    # Irregular rust patch plates on lid and front face
    out.append(box('trunk_rust_patch_top', (0.24, 0.14, 0.004), (0.14, -0.06, z_foot + h_box + 0.054), m_rust, 1.0, 0.001, 0.004, 2, seed=21))
    out.append(box('trunk_rust_patch_front', (0.18, 0.004, 0.08), (-0.18, -d / 2 - 0.001, z_foot + 0.06), m_rust, 1.0, 0.001, 0.003, 2, seed=22))

    # Front iron hasp latch & small padlock on -y
    out.append(box('trunk_hasp_plate', (0.048, 0.008, 0.065), (0.0, -d / 2 - 0.006, z_foot + h_box - 0.028), m_iron, 1.0, 0.002))
    out.append(box('trunk_hasp_flap', (0.032, 0.010, 0.062), (0.0, -d / 2 - 0.016, z_foot + h_box - 0.008), m_iron, 1.0, 0.002, 0.0, 0, (0.08, 0.0, 0.0)))
    out.append(box('trunk_padlock', (0.028, 0.012, 0.034), (0.0, -d / 2 - 0.022, z_foot + h_box - 0.052), m_iron, 1.0, 0.003))
    out.append(rope('trunk_shackle', [(-0.009, -d / 2 - 0.022, z_foot + h_box - 0.036), (0.0, -d / 2 - 0.022, z_foot + h_box - 0.022), (0.009, -d / 2 - 0.022, z_foot + h_box - 0.036)], 0.003, m_iron, seg=6, twist=0))

    # Side carrying handles on ±x
    for sx in (-1.0, 1.0):
        hx = sx * (w / 2 + 0.004)
        out.append(box('trunk_h_brk', (0.008, 0.095, 0.026), (hx, 0.0, z_foot + h_box * 0.56), m_iron, 1.0, 0.002))
        h_pts = [
            (hx + sx * 0.005, -0.042, z_foot + h_box * 0.56),
            (hx + sx * 0.014, -0.038, z_foot + h_box * 0.46),
            (hx + sx * 0.015, 0.0, z_foot + h_box * 0.43),
            (hx + sx * 0.014, 0.038, z_foot + h_box * 0.46),
            (hx + sx * 0.005, 0.042, z_foot + h_box * 0.56),
        ]
        out.append(rope('trunk_handle', h_pts, 0.0045, m_iron, seg=6, twist=0))

    return out


def matka_stand():
    """Three stacked clay water pots on a wooden stand, standing on z=0."""
    rng = random.Random(31)
    out = []
    wd = pm('wood')
    wv = pm('weave')
    m_lid = cm('p_matka_cloth', (0.50, 0.17, 0.12), 0.90)

    s_half = 0.185
    h_stand = 0.39

    # Four wooden corner legs
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            x0, y0 = sx * s_half, sy * s_half
            x1, y1 = sx * (s_half * 0.92), sy * (s_half * 0.92)
            out.append(cyl('stand_leg', (x0, y0, 0.0), (x1, y1, h_stand), 0.024, 0.021, wd, seg=8, wob=0.004, rings=4))

    # Upper cradle rails (z=0.33) and lower stretchers (z=0.11)
    for z_rail, shrink in ((0.33, 0.93), (0.11, 0.97)):
        r = s_half * shrink
        out.append(cyl('stand_rail', (-r, -r, z_rail), (r, -r, z_rail), 0.016, 0.016, wd, seg=7, wob=0.003, rings=3))
        out.append(cyl('stand_rail', (-r, r, z_rail), (r, r, z_rail), 0.016, 0.016, wd, seg=7, wob=0.003, rings=3))
        out.append(cyl('stand_rail', (-r, -r, z_rail + 0.012), (-r, r, z_rail + 0.012), 0.016, 0.016, wd, seg=7, wob=0.003, rings=3))
        out.append(cyl('stand_rail', (r, -r, z_rail + 0.012), (r, r, z_rail + 0.012), 0.016, 0.016, wd, seg=7, wob=0.003, rings=3))

    # Rope lashings around the 4 upper corners
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx, cy = sx * s_half * 0.93, sy * s_half * 0.93
            lash_pts = [(cx + math.cos(t * 0.9) * 0.028, cy + math.sin(t * 0.9) * 0.028, 0.315 + t * 0.0032) for t in range(16)]
            out.append(rope('stand_lash', lash_pts, 0.0045, wv, seg=5, twist=35))

    # Bottom large matka resting in cradle (height ~0.41 m, seated at z=0.25)
    p1 = pot('matka_bottom', (0.0, 0.0, 0.25), 1.06)
    p1.rotation_euler = (0.01, -0.01, rng.uniform(0, 6.28))
    out.append(p1)

    # Middle matka nested on bottom pot mouth (z=0.635)
    p2 = pot('matka_mid', (0.004, -0.003, 0.635), 0.76)
    p2.rotation_euler = (-0.02, 0.02, rng.uniform(0, 6.28))
    out.append(p2)

    # Top small pot nested on middle pot mouth (z=0.91)
    p3 = pot('matka_top', (-0.003, 0.002, 0.91), 0.52)
    p3.rotation_euler = (0.015, 0.01, rng.uniform(0, 6.28))
    out.append(p3)

    # Cloth cover draped over top pot mouth (bottom-up inside-to-outside for outward normals)
    cloth_prof = [
        (0.001, 0.008), (0.038, 0.006), (0.056, -0.004),
        (0.064, -0.024), (0.070, -0.022), (0.064, 0.002),
        (0.042, 0.012), (0.001, 0.014),
    ]
    out.append(lathe('matka_cloth_cap', cloth_prof, m_lid, (-0.003, 0.002, 1.105), seg=18))

    return out


def mat():
    """Woven floor mat 1.6 x 0.9 m with slightly curled edge, standing on z=0."""
    out = []
    wv = pm('weave')
    m_edge = cm('p_mat_border', (0.48, 0.16, 0.11), 0.92)

    L, W = 1.60, 0.90
    nx, ny = 20, 12
    thick = 0.008

    bm = bmesh.new()
    T, B = {}, {}
    for i in range(nx + 1):
        u = i / nx - 0.5  # -0.5..0.5 along X
        x = u * L
        for j in range(ny + 1):
            v = j / ny - 0.5  # -0.5..0.5 along Y
            y = v * W
            # Gentle floor ripple + upward curl along +y/-x corner and +y edge
            ripple = 0.004 * (0.5 + 0.5 * noise.noise((x * 3.2, y * 3.2, 2.3)))
            c1 = max(0.0, (v + 0.15) / 0.65) ** 2.6 * 0.028
            c2 = max(0.0, (-u + 0.10) / 0.60) ** 2.4 * max(0.0, (v + 0.05) / 0.55) ** 2.0 * 0.038
            c3 = max(0.0, (u - 0.25) / 0.25) ** 2.2 * 0.014
            zb = ripple + c1 + c2 + c3
            zt = zb + thick
            T[i, j] = bm.verts.new((x, y, zt))
            B[i, j] = bm.verts.new((x, y, zb))

    for i in range(nx):
        for j in range(ny):
            bm.faces.new((T[i, j], T[i + 1, j], T[i + 1, j + 1], T[i, j + 1]))
            bm.faces.new((B[i, j], B[i, j + 1], B[i + 1, j + 1], B[i + 1, j]))
            if j == 0:
                bm.faces.new((B[i, 0], B[i + 1, 0], T[i + 1, 0], T[i, 0]))
            if j == ny - 1:
                bm.faces.new((T[i, ny], T[i + 1, ny], B[i + 1, ny], B[i, ny]))
            if i == 0:
                bm.faces.new((T[0, j], T[0, j + 1], B[0, j + 1], B[0, j]))
            if i == nx - 1:
                bm.faces.new((B[nx, j], B[nx, j + 1], T[nx, j + 1], T[nx, j]))

    out.append(finish(bm, 'woven_mat', wv, 2.2, True, (0.0, 0.0)))

    # Woven cloth edge bindings along both short ends (x = ±L/2)
    for sx in (-1.0, 1.0):
        ex = sx * (L / 2 - 0.018)
        bm_ed = bmesh.new()
        ET, EB = {}, {}
        for i in range(3):
            x = ex + (i - 1) * 0.018
            u = x / L
            for j in range(ny + 1):
                v = j / ny - 0.5
                y = v * (W + 0.004)
                ripple = 0.004 * (0.5 + 0.5 * noise.noise((x * 3.2, y * 3.2, 2.3)))
                c1 = max(0.0, (v + 0.15) / 0.65) ** 2.6 * 0.028
                c2 = max(0.0, (-u + 0.10) / 0.60) ** 2.4 * max(0.0, (v + 0.05) / 0.55) ** 2.0 * 0.038
                c3 = max(0.0, (u - 0.25) / 0.25) ** 2.2 * 0.014
                zb = max(0.0, ripple + c1 + c2 + c3 - 0.001)
                zt = zb + thick + 0.0025
                ET[i, j] = bm_ed.verts.new((x, y, zt))
                EB[i, j] = bm_ed.verts.new((x, y, zb))
        for i in range(2):
            for j in range(ny):
                bm_ed.faces.new((ET[i, j], ET[i + 1, j], ET[i + 1, j + 1], ET[i, j + 1]))
                bm_ed.faces.new((EB[i, j], EB[i, j + 1], EB[i + 1, j + 1], EB[i + 1, j]))
                if j == 0:
                    bm_ed.faces.new((EB[i, 0], EB[i + 1, 0], ET[i + 1, 0], ET[i, 0]))
                if j == ny - 1:
                    bm_ed.faces.new((ET[i, ny], ET[i + 1, ny], EB[i + 1, ny], EB[i, ny]))
                if i == 0:
                    bm_ed.faces.new((ET[0, j], ET[0, j + 1], EB[0, j + 1], EB[0, j]))
                if i == 1:
                    bm_ed.faces.new((EB[2, j], EB[2, j + 1], ET[2, j + 1], ET[2, j]))
        out.append(finish(bm_ed, 'mat_binding', m_edge, 1.5, True, (0.0, 0.0)))

    return out


def grindstone():
    """Traditional stone hand-mill (chakki) standing on z=0, handle toward -y."""
    out = []
    st = pm('stone')
    md = pm('mud')
    wd = pm('wood')

    # 1. Shallow mud flour-catch rim (thala) around base with front chute opening (-y)
    bm_rim = bmesh.new()
    n_arc = 22
    r_in, r_out = 0.235, 0.285
    h_rim = 0.068
    sec = [(r_in, 0.0), (r_in, h_rim), (r_out - 0.01, h_rim + 0.005), (r_out, 0.0)]
    rings = []
    for i in range(n_arc + 1):
        th = (-0.84 + 1.68 * i / n_arc) * math.pi  # gap at -y (theta = ±pi)
        sx, cy = math.sin(th), math.cos(th)
        ring = []
        for r, z in sec:
            px, py = sx * r, cy * r
            pz = z
            if z > 0.005:
                px += noise.noise((px * 10.0, py * 10.0, 1.5)) * 0.006
                py += noise.noise((px * 10.0, py * 10.0, 4.5)) * 0.006
                pz += noise.noise((px * 10.0, py * 10.0, 8.5)) * 0.005
            ring.append(bm_rim.verts.new((px, py, max(0.0, pz))))
        rings.append(ring)
    for i in range(n_arc):
        a, b = rings[i], rings[i + 1]
        for k in range(len(sec)):
            kn = (k + 1) % len(sec)
            bm_rim.faces.new((a[k], b[k], b[kn], a[kn]))
    bm_rim.faces.new(rings[0])
    bm_rim.faces.new(rings[-1][::-1])
    out.append(finish(bm_rim, 'chakki_mud_rim', md, 0.8, True, (0.0, 0.0)))

    # 2. Lower stationary circular stone disc (z = 0.0..0.072)
    bm_lo = bmesh.new()
    seg_s = 24
    prof_lo = [(0.001, 0.0), (0.222, 0.0), (0.228, 0.014), (0.226, 0.062), (0.218, 0.072), (0.001, 0.072)]
    R = []
    for rp, z in prof_lo:
        row = []
        for k in range(seg_s):
            a = 2.0 * math.pi * k / seg_s
            ca, sa = math.cos(a), math.sin(a)
            rr = rp + (noise.noise((ca * 3.0, sa * 3.0, z * 12.0 + 2.1)) * 0.005 if rp > 0.05 else 0.0)
            row.append(bm_lo.verts.new((ca * rr, sa * rr, z)))
        R.append(row)
    for i in range(len(prof_lo) - 1):
        for k in range(seg_s):
            kn = (k + 1) % seg_s
            bm_lo.faces.new((R[i][k], R[i][kn], R[i + 1][kn], R[i + 1][k]))
    out.append(finish(bm_lo, 'chakki_stone_lower', st, 1.0, False, (0.0, 0.0)))

    # 3. Upper rotating circular stone disc with central conical grain feed hole (z = 0.075..0.145)
    bm_hi = bmesh.new()
    prof_hi = [
        (0.032, 0.075),
        (0.215, 0.075),
        (0.221, 0.088),
        (0.218, 0.134),
        (0.208, 0.145),
        (0.052, 0.145),
        (0.030, 0.112),
        (0.032, 0.075),
    ]
    RH = []
    for rp, z in prof_hi:
        row = []
        for k in range(seg_s):
            a = 2.0 * math.pi * k / seg_s
            ca, sa = math.cos(a), math.sin(a)
            rr = rp + (noise.noise((ca * 3.5, sa * 3.5, z * 14.0 + 5.7)) * 0.005 if rp > 0.1 else 0.0)
            row.append(bm_hi.verts.new((ca * rr, sa * rr, z)))
        RH.append(row)
    for i in range(len(prof_hi) - 1):
        for k in range(seg_s):
            kn = (k + 1) % seg_s
            bm_hi.faces.new((RH[i][k], RH[i][kn], RH[i + 1][kn], RH[i + 1][k]))
    out.append(finish(bm_hi, 'chakki_stone_upper', st, 1.0, False, (0.2, 0.4)))

    # 4. Central wooden pivot pin (killi) rising inside the feed hole
    out.append(cyl('chakki_pivot', (0.0, 0.0, 0.065), (0.0, 0.0, 0.158), 0.015, 0.013, wd, seg=8, wob=0.001, rings=3))

    # 5. Turned wooden turning handle (hattha) socketed near front-right (-y)
    hx, hy = 0.125, -0.115
    handle_prof = [
        (0.001, 0.0), (0.018, 0.0), (0.022, 0.018), (0.015, 0.045),
        (0.019, 0.085), (0.021, 0.118), (0.014, 0.140), (0.001, 0.145),
    ]
    out.append(lathe('chakki_handle', handle_prof, wd, (hx, hy, 0.135), seg=14))

    return out


def diya():
    """Traditional hand-pinched clay oil lamp (diya) with oil, cotton wick and flame."""
    out = []
    cl = pm('clay', 0.80)
    m_oil = cm('p_diya_oil', (0.16, 0.10, 0.02), 0.12)
    m_wick = cm('p_diya_wick', (0.68, 0.62, 0.50), 0.95)
    m_char = cm('p_diya_char', (0.04, 0.03, 0.03), 0.95)
    m_flame = cm('p_diya_flame', (1.0, 0.45, 0.10), 0.90, 0.0, 55.0)

    # 1. Hand-pinched clay saucer with pinched pouring spout toward -y
    bm = bmesh.new()
    seg_d = 24
    prof = [
        (0.024, 0.0),
        (0.042, 0.011),
        (0.052, 0.026),
        (0.053, 0.033),
        (0.046, 0.033),
        (0.036, 0.018),
        (0.018, 0.010),
    ]
    R = []
    a_spout = -math.pi / 2.0  # -y direction
    for i, (rp, z) in enumerate(prof):
        row = []
        is_rim = i in (2, 3, 4)
        for k in range(seg_d):
            a = 2.0 * math.pi * k / seg_d
            ca, sa = math.cos(a), math.sin(a)
            d_ang = abs(math.atan2(math.sin(a - a_spout), math.cos(a - a_spout)))
            sp = max(0.0, 1.0 - d_ang / 0.58) ** 2
            rr = rp + (0.019 * sp if is_rim else 0.008 * sp * (i / len(prof)))
            rr += noise.noise((ca * 3.0, sa * 3.0, z * 25.0 + 9.1)) * 0.0014
            zz = z - (0.005 * sp if (is_rim and d_ang < 0.25) else 0.0)
            if z > 0.003:
                zz += noise.noise((ca * 4.0, sa * 4.0, 2.7)) * 0.001
            row.append(bm.verts.new((ca * rr, sa * rr, max(0.0, zz))))
        R.append(row)

    v_bot = bm.verts.new((0.0, 0.0, 0.0))
    v_top = bm.verts.new((0.0, 0.0, 0.009))
    for i in range(len(prof) - 1):
        for k in range(seg_d):
            kn = (k + 1) % seg_d
            bm.faces.new((R[i][k], R[i][kn], R[i + 1][kn], R[i + 1][k]))
    for k in range(seg_d):
        kn = (k + 1) % seg_d
        bm.faces.new((v_bot, R[0][kn], R[0][k]))       # bottom (-Z)
        bm.faces.new((v_top, R[-1][k], R[-1][kn]))     # inner floor (+Z)
    out.append(finish(bm, 'diya_bowl', cl, 2.0, True, (0.0, 0.0)))

    # 2. Pooled oil inside the clay saucer
    bm_oil = bmesh.new()
    vc = bm_oil.verts.new((0.0, -0.002, 0.020))
    vo = []
    for k in range(18):
        a = 2.0 * math.pi * k / 18
        ca, sa = math.cos(a), math.sin(a)
        d_ang = abs(math.atan2(math.sin(a - a_spout), math.cos(a - a_spout)))
        sp = max(0.0, 1.0 - d_ang / 0.52) ** 2
        rr = 0.038 + 0.014 * sp
        vo.append(bm_oil.verts.new((ca * rr, sa * rr, 0.020)))
    for k in range(18):
        bm_oil.faces.new((vc, vo[k], vo[(k + 1) % 18]))
    out.append(finish(bm_oil, 'diya_oil', m_oil, 1.0, True, (0.0, 0.0)))

    # 3. Twisted cotton wick resting in oil and rising at the -y spout
    wick_pts = [
        (0.003, 0.018, 0.014),
        (0.001, -0.010, 0.019),
        (0.0, -0.038, 0.026),
        (0.0, -0.056, 0.035),
    ]
    out.append(rope('diya_wick', wick_pts, 0.0032, m_wick, seg=6, twist=80))
    out.append(cyl('diya_wick_tip', (0.0, -0.054, 0.034), (0.0, -0.060, 0.038), 0.0028, 0.0018, m_char, seg=6, wob=0.0, rings=1))

    # 4. Glowing flame at the wick tip
    flame_prof = [
        (0.001, 0.0),
        (0.0055, 0.006),
        (0.0085, 0.016),
        (0.0062, 0.029),
        (0.0028, 0.042),
        (0.001, 0.052),
    ]
    out.append(lathe('diya_flame', flame_prof, m_flame, (0.0, -0.060, 0.036), seg=12))

    return out


ALL = {
    'mandana': mandana,
    'toran': toran,
    'shelf_pots': shelf_pots,
    'pegs_clothes': pegs_clothes,
    'calendar_frame': calendar_frame,
    'chulha': chulha,
    'trunk': trunk,
    'matka_stand': matka_stand,
    'mat': mat,
    'grindstone': grindstone,
    'diya': diya,
}
