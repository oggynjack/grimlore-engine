# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
import sys, math, random
import lib
sys.modules.setdefault('sets', lib)
from lib import *
from mathutils import Vector, Matrix, Euler, noise
import props_out, props_in


INFO = dict(
    about='what lies under a haunted village well: a dark stone cave of sunk leaning houses, fallen buckets, stone rotis, unlit lamps and a lone cot',
    indoor=True,
    look='cave',
    floor=.02,
    front=(0, -6),
    mark={
        'a': (-0.64, -1.25, (0.64, -1.25)),
        'b': (0.64, -1.25, (-0.64, -1.25)),
        'mid': (0.0, -2.30, (0.0, 0.5)),
        'far': (1.45, 5.20, (0.0, 0.0)),
        'under': (0.0, 0.0, (0.0, -3.0)),
        'cot': (1.55, 0.45, (2.75, 0.65)),
        'housedoor': (-4.24, 1.88, (-4.80, 2.30)),
        'water': (-1.45, -2.65, (-2.85, -2.10)),
        'lamps': (1.55, -3.15, (2.55, -2.15)),
        'crowd1': (-2.45, -3.65, (0.0, -1.0)),
        'crowd2': (-1.05, -4.05, (0.0, -1.0)),
        'crowd3': (0.70, -4.05, (0.0, -1.0)),
        'crowd4': (2.75, -3.65, (0.0, -1.0)),
    },
    wide=[
        ((-2.4, -6.9, 1.55), (0.2, 0.2, 0.85), 28),
        ((3.2, -6.4, 1.50), (-0.4, 0.5, 0.85), 28),
        ((-5.4, -3.2, 1.45), (0.6, 0.4, 0.80), 26),
        ((5.2, -2.8, 1.65), (-0.8, 0.6, 0.85), 26),
        ((0.3, -7.2, 4.20), (0.0, 0.4, 0.70), 24),
        ((3.10, 4.65, 1.65), (-0.40, -1.00, 0.85), 28),
    ],
    box=((-6.8, 6.8), (-7.8, 6.2), (0.20, 7.2)),
    lamps=[],
)


POOLS = (
    (-3.15, -1.30, 1.15, 1.75, 3.1),
    (4.55, 3.35, 1.08, 1.25, 8.7),
)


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


def _tube_bm(bm, pts, radii, seg=6, cap0=True, cap1=True, wobble=0.0, seed=0.0):
    clean_pts, clean_rad = [], []
    for p, r in zip(pts, radii):
        vp = Vector(p)
        if not clean_pts or (vp - clean_pts[-1]).length > 1e-4:
            clean_pts.append(vp)
            clean_rad.append(max(0.002, float(r)))
    n = len(clean_pts)
    if n < 2:
        return
    t_prev = (clean_pts[1] - clean_pts[0]).normalized()
    ref = Vector((1.0, 0.0, 0.0)) if abs(t_prev.x) < 0.8 else Vector((0.0, 1.0, 0.0))
    u = t_prev.cross(ref).normalized()
    rings = []
    for i in range(n):
        if i == 0:
            ti = (clean_pts[1] - clean_pts[0]).normalized()
        elif i == n - 1:
            ti = (clean_pts[n - 1] - clean_pts[n - 2]).normalized()
        else:
            d = clean_pts[i + 1] - clean_pts[i - 1]
            ti = d.normalized() if d.length > 1e-4 else (clean_pts[i + 1] - clean_pts[i]).normalized()
        if i > 0:
            u = (t_prev.rotation_difference(ti) @ u).normalized()
        v = ti.cross(u).normalized()
        t_prev = ti
        r = clean_rad[i]
        ring = []
        for k in range(seg):
            a = 2.0 * math.pi * k / seg
            ca, sa = math.cos(a), math.sin(a)
            rk = r * (1.0 + wobble * noise.noise((ca * 2.0 + seed, sa * 2.0, i * 0.7 + seed))) if wobble else r
            ring.append(bm.verts.new(clean_pts[i] + u * (ca * rk) + v * (sa * rk)))
        rings.append(ring)
    for i in range(n - 1):
        for k in range(seg):
            kn = (k + 1) % seg
            bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
    if cap0:
        bm.faces.new(rings[0][::-1])
    if cap1:
        bm.faces.new(rings[-1])


def _place_obs(obs, x, y, z=0.0, rx=0.0, ry=0.0, rz=0.0, s=1.0):
    X = (
        Matrix.Translation((x, y, z))
        @ Euler((rx, ry, rz), 'XYZ').to_matrix().to_4x4()
        @ Matrix.Scale(s, 4)
    )
    bpy.context.view_layer.update()
    for ob in obs:
        ob.matrix_world = X @ ob.matrix_world
    return obs


def _pool_radius_at(cx, cy, rx, ry, theta, seed):
    """Smooth 2*pi-periodic noise-modulated radius of an irregular pool curve."""
    ca, sa = math.cos(theta), math.sin(theta)
    n1 = noise.noise((ca * 1.35 + seed, sa * 1.35 + seed, seed * 0.7)) * 0.22
    n2 = noise.noise((ca * 2.70 + seed + 4.1, sa * 2.70 + seed, seed * 1.3)) * 0.08
    wob = max(0.72, min(1.26, 1.0 + n1 + n2))
    r_ell = (rx * ry) / max(1e-4, math.hypot(ry * ca, rx * sa))
    return r_ell * wob


def _pool_norm_u(x, y):
    """Smallest normalized radial distance u to any pool (u <= 1.0 inside water)."""
    best_u = 9.0
    for cx, cy, rx, ry, seed in POOLS:
        dx, dy = x - cx, y - cy
        d = math.hypot(dx, dy)
        if d < 1e-4:
            return 0.0
        th = math.atan2(dy, dx)
        rp = _pool_radius_at(cx, cy, rx, ry, th, seed)
        best_u = min(best_u, d / rp)
    return best_u


def _pool_depth(x, y):
    """Positive inside pool shoreline (u < 1.0), 0.0 outside."""
    u = _pool_norm_u(x, y)
    return max(0.0, 1.0 - u)


def _spot_clear_factor(x, y):
    """Returns 1.0 when within 0.55 m of any character spot, fading to 0.0 by 0.95 m."""
    f = 0.0
    for sx, sy, _ in INFO['mark'].values():
        d = math.hypot(x - sx, y - sy)
        if d < 0.95:
            t = max(0.0, min(1.0, (0.95 - d) / 0.40))
            f = max(f, t * t * (3.0 - 2.0 * t))
    return f


def _floor_z(x, y):
    """Packed wet dark sand floor height: flat 0.02 at spots & center, smooth basins under pools."""
    r = math.hypot(x, y)
    nval = 0.007 * noise.noise((x * 0.8, y * 0.8, 1.4)) + 0.003 * noise.noise((x * 2.6, y * 2.6, 5.2))
    u = _pool_norm_u(x, y)

    # Water sits at wz = 0.004; sand slopes gently from 0.02 at u=1.35 to 0.004 at u=1.0,
    # then dips gently down to -0.012 at pool center u=0.0 (1.6 cm below water surface).
    if u < 1.35:
        if u >= 1.0:
            t = (1.35 - u) / 0.35
            s = t * t * (3.0 - 2.0 * t)
            base = (0.02 + nval * (1.0 - s * 0.85)) * (1.0 - s) + 0.004 * s
        else:
            t = 1.0 - u
            s = t * t * (3.0 - 2.0 * t)
            base = 0.004 - 0.016 * s
    else:
        base = 0.02 + nval

    # Keep central 1.2 m light circle gently flat around 0.02
    if r < 1.35:
        cf = max(0.0, min(1.0, (1.35 - r) / 0.30))
        cf = cf * cf * (3.0 - 2.0 * cf)
        base = base * (1.0 - cf) + 0.02 * cf

    if r > 6.3:
        k = min(1.0, (r - 6.3) / 3.6)
        k = k * k
        base += k * (0.34 + 0.22 * noise.noise((x * 0.45, y * 0.45, 9.1)))

    flat = _spot_clear_factor(x, y)
    if flat > 0.0:
        base = base * (1.0 - flat) + 0.02 * flat
    return base


def _cave_ledge(bm, pos, yaw, sx, sy, sz, seed):
    """Jutting horizontal cave rock shelf / overhang with stratified layers."""
    src = bmesh.new()
    bmesh.ops.create_cube(src, size=1.0)
    bmesh.ops.subdivide_edges(src, edges=src.edges[:], cuts=4, use_grid_fill=True)
    svec = Vector((seed * 5.3, seed * 2.9, seed * 7.1))
    for v in src.verts:
        x, y, z = v.co.x * sx, v.co.y * sy, v.co.z * sz
        # Taper underside inward into dramatic overhang lip
        lip = 1.0 + 0.32 * (v.co.z)
        y *= lip
        n1 = noise.noise((x * 0.65 + svec.x, y * 0.65 + svec.y, z * 1.4 + svec.z)) * 0.24
        n2 = (1.0 - abs(noise.noise((x * 1.8 + svec.x, y * 1.8, z * 2.8 + svec.z)))) * 0.14
        n3 = noise.noise((x * 4.2, y * 4.2 + svec.y, z * 4.2)) * 0.045
        strata = 0.09 * math.sin(z * 7.5 + seed)
        d = Vector((x, y, z)).normalized() if max(abs(x), abs(y), abs(z)) > 1e-4 else Vector((0, -1, 0))
        v.co = Vector((x, y, z)) + d * (n1 + n2 + n3 + strata)
    bmesh.ops.recalc_face_normals(src, faces=src.faces[:])
    X = Matrix.Translation(pos) @ Matrix.Rotation(yaw, 4, 'Z')
    bmesh.ops.transform(src, matrix=X, verts=src.verts[:])
    _merge_bm(bm, src)


def _embedded_wall_opening(kind, pos, yaw, roll, seed):
    """Door or barred window of a village house swallowed into the cave rock wall at varied heights."""
    rng = random.Random(seed)
    md = pm('mud')
    wd = pm('wood')
    bw = pm('bluewood')
    m_dark = cm('q_below_wallhollow', (0.018, 0.015, 0.014), 0.96)
    m_iron = cm('q_below_iron', (0.12, 0.09, 0.075), 0.65, 0.72)

    obs = []
    if kind == 'window':
        # Barred village window set into mud plaster surround on rock wall
        obs.append(box('ew_mud', (1.18, 0.30, 1.02), (0.0, 0.18, 0.0), md, 0.45, 0.05, 0.035, 2, seed=seed))
        obs.append(box('ew_dark', (0.64, 0.14, 0.68), (0.0, 0.05, 0.0), m_dark, 1.0, 0.0))
        obs.append(box('ew_sill', (0.86, 0.24, 0.08), (0.0, -0.02, -0.37), wd, 0.8, 0.012))
        obs.append(box('ew_lint', (0.88, 0.22, 0.08), (0.0, -0.01, 0.37), wd, 0.8, 0.012))
        for sx in (-0.35, 0.35):
            obs.append(box('ew_jamb', (0.07, 0.20, 0.72), (sx, -0.01, 0.0), wd, 0.8, 0.01))
        for bx in (-0.19, -0.06, 0.07, 0.20):
            obs.append(cyl('ew_bar', (bx, -0.045, -0.34), (bx, -0.045, 0.34), 0.014, 0.014, m_iron, 6, 0.0, 1, 1))
        # Jagged rock rim cradling the window
        obs.append(rock((1.45, 0.55, 0.38), (0.0, 0.25, -0.56), 0.2, seed + 1.1))
        obs.append(rock((1.40, 0.55, 0.42), (0.0, 0.24, 0.58), -0.15, seed + 2.2))
    else:
        # Full village doorway with bluewood leaves embedded in rock
        obs.append(box('ed_mud_l', (0.42, 0.34, 2.08), (-0.70, 0.16, 0.0), md, 0.42, 0.05, 0.035, 2, seed=seed))
        obs.append(box('ed_mud_r', (0.42, 0.34, 2.08), (0.70, 0.16, 0.0), md, 0.42, 0.05, 0.035, 2, seed=seed + 1))
        obs.append(box('ed_mud_t', (1.76, 0.34, 0.34), (0.0, 0.16, 0.98), md, 0.42, 0.05, 0.03, 2, seed=seed + 2))
        obs.append(box('ed_dark', (0.94, 0.18, 1.78), (0.0, 0.12, -0.04), m_dark, 1.0, 0.0))
        for sx in (-0.50, 0.50):
            obs.append(box('ed_jamb', (0.09, 0.28, 1.84), (sx, 0.02, -0.04), wd, 0.8, 0.012))
        obs.append(box('ed_lintel', (1.22, 0.32, 0.11), (0.0, 0.01, 0.90), wd, 0.8, 0.015))
        obs.append(box('ed_sill', (1.20, 0.34, 0.10), (0.0, 0.0, -0.96), wd, 0.8, 0.015))

        # Two bluewood leaves (one slightly ajar to show dark hollow behind)
        for sx, ang in ((-1.0, -0.42), (1.0, 0.08)):
            hinge_x = sx * 0.45
            parts = [
                box('ed_leaf', (0.43, 0.05, 1.74), (-sx * 0.215, 0.0, -0.05), bw, 1.05, 0.008, seed=seed + int(sx * 5)),
                box('ed_bat1', (0.40, 0.025, 0.08), (-sx * 0.215, -0.035, 0.42), bw, 1.05, 0.005),
                box('ed_bat2', (0.40, 0.025, 0.08), (-sx * 0.215, -0.035, -0.45), bw, 1.05, 0.005),
                box('ed_ring', (0.055, 0.02, 0.055), (-sx * 0.37, -0.042, -0.02), m_iron, 1.0, 0.006),
            ]
            Hm = Matrix.Translation((hinge_x, -0.02, 0.0)) @ Matrix.Rotation(ang, 4, 'Z')
            bpy.context.view_layer.update()
            for p in parts:
                p.matrix_world = Hm @ p.matrix_world
            obs.extend(parts)

        # Rock ledge / framing boulders cradling the swallowed doorway + backing mass into cave wall
        obs.append(rock((1.85, 0.72, 0.46), (0.0, 0.18, -1.16), rng.uniform(-0.2, 0.2), seed + 4.4))

    obs.append(rock((2.8, 2.1, 2.6), (0.0, 1.12, 0.0), rng.uniform(-0.3, 0.3), seed + 9.1))
    _place_obs(obs, pos[0], pos[1], pos[2], 0.0, roll, yaw)
    return obs


def _build_cave_shell(light):
    """Sculpted rough stone cave with overhangs, ledges, deep cracks, swallowed doors, and 9 m well hole."""
    out = []
    m_cave = pm('rock', 0.96, 1.25)
    m_shaft = pm('stone', 0.94, 1.1)

    glow_cols = {
        'day': ((0.56, 0.78, 1.0), 16.0),
        'dawn': ((0.50, 0.68, 0.96), 11.0),
        'dusk': ((0.42, 0.60, 0.95), 9.0),
        'night': ((0.35, 0.56, 0.94), 7.5),
    }
    col, em = glow_cols.get(light, ((0.42, 0.62, 0.96), 10.0))
    m_glow = cm('q_below_wellglow', col, 0.9, 0.0, em)
    b = next(x for x in m_glow.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1.0)
    b.inputs['Emission Color'].default_value = (*col, 1.0)
    b.inputs['Emission Strength'].default_value = em

    bm = bmesh.new()
    n_ang = 96
    prof = [
        (1.00, -0.35),
        (1.01, 0.55),
        (0.99, 1.45),
        (0.95, 2.35),
        (0.98, 3.25),
        (0.92, 4.15),
        (0.88, 5.05),
        (0.86, 5.95),
        (0.82, 6.75),
        (0.75, 7.55),
        (0.64, 8.15),
        (0.50, 8.55),
        (0.36, 8.78),
        (0.22, 8.90),
        (0.10, 8.96),
        (0.00, 8.99),
    ]
    r_hole = 0.96

    rings = []
    for k, (rfac, z_base) in enumerate(prof):
        row = []
        t_h = k / (len(prof) - 1)
        for i in range(n_ang):
            a = 2.0 * math.pi * i / n_ang
            ca, sa = math.cos(a), math.sin(a)
            rx_max = 9.7 + 1.05 * noise.noise((ca * 1.3, sa * 1.3, 2.2))
            ry_max = 10.5 + 1.05 * noise.noise((ca * 1.3 + 3.0, sa * 1.3, 4.7))
            r_x = r_hole + (rx_max - r_hole) * rfac
            r_y = r_hole + (ry_max - r_hole) * rfac
            x = ca * r_x
            y = sa * r_y - 0.65 * rfac

            # Overhangs, horizontal ledges, deep cracks & hollows
            env = math.sin(min(1.0, t_h) * math.pi * 0.90)
            if k == len(prof) - 1:
                env = 0.04
            hollow = noise.noise((x * 0.28, y * 0.28, z_base * 0.35 + 1.1)) * (0.78 * env + 0.14)
            ledge = 0.42 * env * math.sin(z_base * 1.65 + noise.noise((ca * 2.0, sa * 2.0, 5.1)) * 2.2)
            ridge = (1.0 - abs(noise.noise((x * 0.72 + 4.3, y * 0.72, z_base * 0.85)))) * (0.44 * env + 0.08)
            # Deep vertical/diagonal fissures pushing outward into dark cracks
            crack_n = abs(noise.noise((ca * 3.4, sa * 3.4, z_base * 0.22 + 9.4)))
            crack = 0.85 * env * max(0.0, 1.0 - crack_n * 6.5) ** 2
            fine = noise.noise((x * 1.8, y * 1.8, z_base * 1.8)) * (0.14 * env + 0.03)

            radial_disp = hollow - ledge - ridge + crack + fine
            px = x + ca * radial_disp
            py = y + sa * radial_disp
            pz = z_base + noise.noise((x * 0.4, y * 0.4, z_base * 0.4 + 6.7)) * (0.28 * env + 0.04)

            # Enforce hard safety envelope outside camera box ((-6.8..6.8), (-7.8..6.2), (0.20..7.2))
            if k >= 9:
                if -7.05 <= px <= 7.05 and -8.05 <= py <= 6.45 and pz < 7.50:
                    pz = 7.50 + abs(fine) * 0.5
            else:
                if -7.15 < px < 7.15 and -8.15 < py < 6.55:
                    s = max(7.20 / max(0.1, abs(px)), 6.60 / max(0.1, abs(py)))
                    px *= min(1.30, s)
                    py *= min(1.30, s)
            row.append(bm.verts.new((px, py, pz)))
        rings.append(row)

    for j in range(len(rings) - 1):
        for i in range(n_ang):
            inext = (i + 1) % n_ang
            bm.faces.new((rings[j][i], rings[j + 1][i], rings[j + 1][inext], rings[j][inext]))

    out.append(finish(bm, 'cave_shell', m_cave, 0.32, True, (0.1, 0.2)))

    # Sculpted overhanging rock shelves & ledges jutting from the cave walls (outside box)
    bm_ledges = bmesh.new()
    ledge_specs = [
        ((-8.1, -3.4, 3.6), 1.45, (3.2, 1.5, 1.05), 1.1),
        ((-7.6, 3.4, 4.3), 0.95, (3.4, 1.6, 1.15), 2.3),
        ((-4.2, 7.9, 4.8), 0.35, (3.8, 1.7, 1.10), 3.7),
        ((1.8, 8.2, 4.5), -0.15, (3.6, 1.6, 1.15), 4.9),
        ((6.8, 5.2, 3.9), -0.75, (3.2, 1.5, 1.05), 6.2),
        ((8.2, -0.6, 4.2), -1.55, (3.5, 1.6, 1.15), 7.4),
        ((7.8, -4.6, 3.4), -2.05, (3.0, 1.4, 0.95), 8.6),
        ((-3.8, -8.9, 3.8), 2.85, (3.4, 1.5, 1.00), 9.8),
    ]
    for pos, yaw, sz, sd in ledge_specs:
        _cave_ledge(bm_ledges, pos, yaw, sz[0], sz[1], sz[2], sd)
    out.append(finish(bm_ledges, 'cave_overhang_ledges', m_cave, 0.38, True, (0.3, 0.5)))

    # Stone well shaft collar rising from ceiling opening
    bm_sh = bmesh.new()
    sh_seg = 36
    sh_zs = (8.82, 9.05, 9.28, 9.52)
    sh_rs = (0.98, 0.94, 0.93, 0.92)
    sh_rings = []
    for rz_val, zz in zip(sh_rs, sh_zs):
        row = []
        for i in range(sh_seg):
            a = 2.0 * math.pi * i / sh_seg
            rr = rz_val + noise.noise((math.cos(a) * 2.5, math.sin(a) * 2.5, zz * 2.0)) * 0.03
            row.append(bm_sh.verts.new((math.cos(a) * rr, math.sin(a) * rr, zz)))
        sh_rings.append(row)
    for j in range(len(sh_rings) - 1):
        for i in range(sh_seg):
            inext = (i + 1) % sh_seg
            bm_sh.faces.new((sh_rings[j][i], sh_rings[j + 1][i], sh_rings[j + 1][inext], sh_rings[j][inext]))
    out.append(finish(bm_sh, 'well_shaft_collar', m_shaft, 0.6, True, (0.0, 0.0)))

    # Pale blue glowing disc inside the top of the shaft hole, facing downward (-Z)
    bm_gl = bmesh.new()
    gl_seg = 32
    vc = bm_gl.verts.new((0.0, 0.0, 9.42))
    vr = [bm_gl.verts.new((math.cos(2.0 * math.pi * i / gl_seg) * 0.95,
                           math.sin(2.0 * math.pi * i / gl_seg) * 0.95, 9.42))
          for i in range(gl_seg)]
    for i in range(gl_seg):
        bm_gl.faces.new((vc, vr[(i + 1) % gl_seg], vr[i]))
    out.append(finish(bm_gl, 'well_glow_disc', m_glow, 1.0, False, (0.0, 0.0)))

    # Swallowed village doors & windows set into the cave rock wall at different heights:
    # 1. A blue door 3 m above the floor (back-left/center cave wall)
    out += _embedded_wall_opening('door', (-1.85, 8.20, 3.05), -0.18, 0.07, 701)
    # 2. A window with bars at floor height (back-right cave wall)
    out += _embedded_wall_opening('window', (1.95, 8.05, 0.54), -0.24, -0.04, 702)
    # 3. A door lying on its side embedded in the cave rock wall (back-right)
    out += _embedded_wall_opening('door', (5.45, 6.85, 1.95), -0.62, math.pi * 0.5 + 0.08, 703)
    # 4. High tilted barred window on left cave wall for depth across wide angles
    out += _embedded_wall_opening('window', (-7.75, -1.75, 2.55), 1.79, 0.16, 704)

    return out


def _build_floor_and_water():
    """Packed wet dark sand floor, pale 1.2 m central spot, smooth silt rims, smooth black pools."""
    out = []
    m_sand = pm('sand', 0.30, 0.90)
    m_pale1 = cm('q_below_palesand', (0.56, 0.50, 0.40), 0.94)
    m_pale2 = cm('q_below_palesand_rim', (0.42, 0.37, 0.29), 0.84)
    m_silt = cm('q_below_wetsilt', (0.032, 0.027, 0.022), 0.18)
    m_water = cm('q_below_water', (0.005, 0.008, 0.010), 0.025)

    # 1. Main packed wet sand floor grid (-10.5..10.5 x -11.2..10.0)
    bm_fl = bmesh.new()
    nx, ny = 108, 108
    x0, x1 = -10.5, 10.5
    y0, y1 = -11.2, 10.0
    V = {}
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        for j in range(ny + 1):
            y = y0 + (y1 - y0) * j / ny
            V[i, j] = bm_fl.verts.new((x, y, _floor_z(x, y)))
    for i in range(nx):
        for j in range(ny):
            bm_fl.faces.new((V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]))
    out.append(finish(bm_fl, 'cave_floor', m_sand, 0.45, True, (0.0, 0.0)))

    # 2. Paler floor circle of ~1.2 m radius under the well hole (softly blended two-tone disc)
    n_ang = 64
    bm_p1 = bmesh.new()
    bm_p2 = bmesh.new()

    def _pale_r(a, base_r):
        ca, sa = math.cos(a), math.sin(a)
        return base_r * (1.0 + 0.055 * noise.noise((ca * 2.2 + 1.5, sa * 2.2 + 3.7, 0.9)))

    vc = bm_p1.verts.new((0.0, 0.0, _floor_z(0.0, 0.0) + 0.0022))
    r_inner = [0.42, 0.84]
    rings_p1 = []
    for rr in r_inner:
        ring = []
        for k in range(n_ang):
            a = 2.0 * math.pi * k / n_ang
            rk = _pale_r(a, rr)
            px, py = math.cos(a) * rk, math.sin(a) * rk
            ring.append(bm_p1.verts.new((px, py, _floor_z(px, py) + 0.0020)))
        rings_p1.append(ring)
    for k in range(n_ang):
        kn = (k + 1) % n_ang
        bm_p1.faces.new((vc, rings_p1[0][k], rings_p1[0][kn]))
        bm_p1.faces.new((rings_p1[0][k], rings_p1[1][k], rings_p1[1][kn], rings_p1[0][kn]))

    r_rim = [0.82, 1.02, 1.20]
    rings_p2 = []
    for ri, rr in enumerate(r_rim):
        ring = []
        dz = 0.0014 - ri * 0.0002
        for k in range(n_ang):
            a = 2.0 * math.pi * k / n_ang
            rk = _pale_r(a, rr)
            px, py = math.cos(a) * rk, math.sin(a) * rk
            ring.append(bm_p2.verts.new((px, py, _floor_z(px, py) + dz)))
        rings_p2.append(ring)
    for ri in range(len(rings_p2) - 1):
        for k in range(n_ang):
            kn = (k + 1) % n_ang
            bm_p2.faces.new((rings_p2[ri][k], rings_p2[ri + 1][k], rings_p2[ri + 1][kn], rings_p2[ri][kn]))

    bm_p1.free(); bm_p2.free()      # the light from above draws the bright spot; painted discs showed as hard rings

    # 3. Smooth organic pools (72 edge points each, concentric rings) & smooth wet silt rims
    bm_w = bmesh.new()
    bm_silt = bmesh.new()
    wz = 0.004  # 1.6 cm above lowest sand (-0.012)
    p_seg = 72
    w_fracs = (0.20, 0.42, 0.64, 0.84, 1.01)
    silt_fracs = (0.88, 1.02, 1.16, 1.30)

    for cx, cy, rx, ry, seed in POOLS:
        # Smooth pool sheet clipped to 72-point irregular curve
        vc_w = bm_w.verts.new((cx, cy, wz))
        w_rings = []
        for f in w_fracs:
            ring = []
            for k in range(p_seg):
                a = 2.0 * math.pi * k / p_seg
                rk = _pool_radius_at(cx, cy, rx, ry, a, seed) * f
                ring.append(bm_w.verts.new((cx + math.cos(a) * rk, cy + math.sin(a) * rk, wz)))
            w_rings.append(ring)
        for k in range(p_seg):
            kn = (k + 1) % p_seg
            bm_w.faces.new((vc_w, w_rings[0][k], w_rings[0][kn]))
        for ri in range(len(w_rings) - 1):
            for k in range(p_seg):
                kn = (k + 1) % p_seg
                bm_w.faces.new((w_rings[ri][k], w_rings[ri + 1][k], w_rings[ri + 1][kn], w_rings[ri][kn]))

        # Smooth wet silt shoreline band following floor contour
        s_rings = []
        for fi, f in enumerate(silt_fracs):
            ring = []
            for k in range(p_seg):
                a = 2.0 * math.pi * k / p_seg
                rk = _pool_radius_at(cx, cy, rx, ry, a, seed) * f
                px, py = cx + math.cos(a) * rk, cy + math.sin(a) * rk
                ring.append(bm_silt.verts.new((px, py, _floor_z(px, py) + (-.004, .005, .006, -.009)[fi])))
            s_rings.append(ring)
        for ri in range(len(s_rings) - 1):
            for k in range(p_seg):
                kn = (k + 1) % p_seg
                bm_silt.faces.new((s_rings[ri][k], s_rings[ri + 1][k], s_rings[ri + 1][kn], s_rings[ri][kn]))

    out.append(finish(bm_w, 'black_water_sheets', m_water, 0.5, True, (0.0, 0.0)))
    out.append(finish(bm_silt, 'wet_silt_rims', m_silt, 0.5, True, (0.0, 0.0)))

    return out


def _cave_column(bm, base_xy, rx, ry, z0, z1, lean_xy, taper, is_pillar, n_ledges, seed, seg=18, rings=15):
    """Real stratified cave rock formation: tapering, leaning, layered ledges, 3-size crag noise."""
    src = bmesh.new()
    h = z1 - z0
    svec = Vector((seed * 7.3, seed * 3.1, seed * 5.7))
    tilt_x = math.sin(seed * 1.9) * 0.24
    tilt_y = math.cos(seed * 2.7) * 0.24

    R = []
    for j in range(rings + 1):
        t = j / rings
        # Vertical profile: flared base, optional ceiling flare for pillars, or taper for broken columns
        if is_pillar:
            base_f = 1.28 * ((1.0 - t) ** 2.4)
            top_f = 1.38 * (t ** 3.2)
            prof = taper + (1.0 - taper) * (0.5 + 0.5 * math.cos(t * math.pi * 2.0)) + base_f * 0.45 + top_f * 0.55
        else:
            prof = (1.22 - (1.22 - taper) * (t ** 0.78))

        # Horizontal sedimentary ledges & undercuts
        phi = t * n_ledges * math.pi * 2.0 + seed
        ledge = 0.16 * (math.sin(phi) + 0.45 * math.sin(2.0 * phi + 0.6)) * (0.35 + 0.65 * math.sin(t * math.pi))

        # Spine lean & organic S-bend
        cx = base_xy[0] + lean_xy[0] * (t ** 1.15) + noise.noise((t * 1.8, seed, 1.3)) * 0.32 * math.sin(t * math.pi)
        cy = base_xy[1] + lean_xy[1] * (t ** 1.15) + noise.noise((t * 1.8, seed, 5.8)) * 0.32 * math.sin(t * math.pi)

        row = []
        for k in range(seg):
            a = 2.0 * math.pi * k / seg
            ca, sa = math.cos(a), math.sin(a)
            px0 = ca * rx * prof
            py0 = sa * ry * prof
            pz0 = z0 + t * h
            if not is_pillar and j == rings:
                pz0 += tilt_x * ca + tilt_y * sa + noise.noise((ca * 2.0 + seed, sa * 2.0, seed)) * 0.28

            # Strong noise in three distinct scales (large ribs, medium ridged crags, small roughness)
            p_sample = Vector((cx + px0, cy + py0, pz0))
            n_large = noise.noise(p_sample * 0.44 + svec) * 0.36
            n_med = (1.0 - abs(noise.noise(p_sample * 1.35 + svec))) * 0.24 - 0.10
            n_small = noise.noise(p_sample * 3.6 + svec) * 0.065

            rad_scale = max(0.32, 1.0 + ledge + n_large + n_med + n_small)
            if j == rings and not is_pillar:
                rad_scale *= 0.86

            vx = cx + px0 * rad_scale
            vy = cy + py0 * rad_scale
            vz = pz0 + noise.noise(p_sample * 1.5 + svec) * 0.09 * (0.3 + 0.7 * math.sin(t * math.pi))
            row.append(src.verts.new((vx, vy, vz)))
        R.append(row)

    for j in range(rings):
        for k in range(seg):
            kn = (k + 1) % seg
            src.faces.new((R[j][k], R[j][kn], R[j + 1][kn], R[j + 1][k]))

    # Fractured stepped cap for broken columns
    if not is_pillar:
        top_c = sum((v.co for v in R[-1]), Vector()) / seg
        top_c.z += noise.noise((seed, 3.1, 7.2)) * 0.18 + 0.08
        v_top = src.verts.new(top_c)
        for k in range(seg):
            kn = (k + 1) % seg
            src.faces.new((R[-1][k], R[-1][kn], v_top))

    bmesh.ops.recalc_face_normals(src, faces=src.faces[:])
    _merge_bm(bm, src)


def _build_perimeter_rocks_and_roots():
    """Stratified cave rock columns (pillars + broken spires) and gnarled hanging ceiling roots."""
    rng = random.Random(107)
    out = []

    bm_cols = bmesh.new()
    # (base_xy, rx, ry, z0, z1, lean_xy, taper, is_pillar, n_ledges, seed)
    col_specs = [
        # 5 full floor-to-ceiling cave pillars (outside camera box)
        ((-7.6, 4.4), 0.95, 1.05, -0.35, 8.35, (0.45, -0.25), 0.68, True, 5.5, 11.1),
        ((-3.3, 8.1), 1.10, 0.92, -0.35, 8.55, (0.35, -0.45), 0.62, True, 6.0, 22.3),
        ((3.7, 7.9), 0.98, 1.12, -0.35, 8.45, (-0.30, -0.35), 0.65, True, 5.0, 33.7),
        ((7.8, 1.8), 1.05, 0.95, -0.35, 8.25, (-0.50, 0.20), 0.70, True, 6.5, 44.9),
        ((-7.7, -4.5), 1.00, 0.92, -0.35, 8.10, (0.40, 0.30), 0.66, True, 5.0, 55.2),
        # 7 broken, leaning, jagged rock formations of varied heights
        ((-8.1, -1.6), 1.15, 1.25, -0.30, 3.65, (0.45, 0.18), 0.58, False, 4.0, 66.4),
        ((-7.3, -6.5), 0.95, 1.05, -0.25, 2.75, (0.28, 0.35), 0.62, False, 3.5, 77.8),
        ((8.0, -2.3), 1.10, 1.20, -0.30, 3.95, (-0.42, 0.15), 0.55, False, 4.5, 88.1),
        ((7.4, -5.9), 0.98, 1.02, -0.25, 2.45, (-0.32, 0.28), 0.64, False, 3.0, 99.5),
        ((6.7, 5.9), 1.05, 0.95, -0.30, 3.30, (-0.35, -0.22), 0.60, False, 4.0, 110.3),
        ((-5.2, -8.8), 1.05, 0.90, -0.25, 2.95, (0.18, 0.42), 0.58, False, 3.5, 121.6),
        ((5.1, -8.7), 1.08, 0.88, -0.25, 2.60, (-0.22, 0.38), 0.62, False, 3.2, 132.9),
    ]
    for base_xy, rx, ry, z0, z1, lean_xy, taper, is_pil, n_ldg, sd in col_specs:
        _cave_column(bm_cols, base_xy, rx, ry, z0, z1, lean_xy, taper, is_pil, n_ldg, sd)

    # Plus a few low craggy floor stalagmites/outcrops near edges (away from spots & cameras)
    _cave_column(bm_cols, (-6.2, 3.6), 0.65, 0.55, -0.15, 1.45, (0.18, -0.10), 0.48, False, 2.5, 144.2, seg=14, rings=10)
    _cave_column(bm_cols, (4.4, -1.6), 0.58, 0.50, -0.15, 1.10, (-0.14, 0.12), 0.52, False, 2.2, 155.8, seg=14, rings=10)
    out.append(finish(bm_cols, 'cave_rock_columns', pm('rock', 0.95, 1.25), 0.45, True, (0.2, 0.4)))

    # 2. Gnarled roots hanging from the 9 m ceiling
    bm_roots = bmesh.new()
    m_root = cm('q_below_root', (0.10, 0.075, 0.052), 0.92)

    # (a) Shorter creeping roots bursting around the well shaft rim (above box z1=7.2)
    for k in range(12):
        a = k * (2.0 * math.pi / 12.0) + rng.uniform(-0.18, 0.18)
        r0 = rng.uniform(1.05, 2.85)
        sx, sy = math.cos(a) * r0, math.sin(a) * r0
        drop = rng.uniform(0.95, 1.65)
        z_top = 9.05
        pts, rads = [], []
        for s in range(6):
            t = s / 5.0
            wx = sx + math.cos(a + 0.5 * t) * (0.28 * t) + noise.noise((t * 3.0, k, 1.2)) * 0.12 * t
            wy = sy + math.sin(a + 0.5 * t) * (0.28 * t) + noise.noise((t * 3.0, k, 5.4)) * 0.12 * t
            wz = max(7.35, z_top - drop * t)
            pts.append((wx, wy, wz))
            rads.append(0.055 * (1.0 - 0.82 * t))
        _tube_bm(bm_roots, pts, rads, seg=6, cap0=True, cap1=True, wobble=0.14, seed=k * 3.1)
        fp0 = Vector(pts[2])
        fa = a + rng.uniform(-0.9, 0.9)
        fp1 = fp0 + Vector((math.cos(fa) * 0.22, math.sin(fa) * 0.22, -0.35))
        fp2 = fp1 + Vector((math.cos(fa) * 0.14, math.sin(fa) * 0.14, -0.32))
        fp2.z = max(7.35, fp2.z)
        _tube_bm(bm_roots, [fp0, fp1, fp2], [0.025, 0.014, 0.005], seg=5, cap0=False, cap1=True)

    # (b) Long dramatic gnarled hanging roots around perimeter (outside camera box)
    perim_anchors = [
        (-7.3, -4.8, 7.8, 4.4),
        (-7.4, -0.8, 7.9, 4.8),
        (-7.2, 3.2, 7.7, 4.2),
        (-5.0, 6.9, 7.6, 4.5),
        (-1.4, 7.1, 7.9, 4.6),
        (2.4, 6.9, 7.7, 4.3),
        (5.6, 6.5, 7.5, 4.1),
        (7.3, 3.0, 7.8, 4.7),
        (7.4, -1.2, 7.9, 4.5),
        (7.2, -4.9, 7.6, 4.2),
        (-4.5, -8.3, 7.3, 3.6),
        (4.3, -8.3, 7.4, 3.8),
        (-7.1, -6.9, 7.3, 3.5),
        (7.1, -6.8, 7.3, 3.6),
    ]
    for idx, (ax, ay, z_top, drop) in enumerate(perim_anchors):
        pts, rads = [], []
        drift_a = rng.uniform(0.0, 6.283)
        for s in range(8):
            t = s / 7.0
            wx = ax + math.cos(drift_a) * 0.25 * t + noise.noise((t * 3.2, idx * 2.1, 0.8)) * 0.22 * t
            wy = ay + math.sin(drift_a) * 0.25 * t + noise.noise((t * 3.2, idx * 2.1, 6.3)) * 0.22 * t
            if -6.95 < wx < 6.95 and -7.95 < wy < 6.35:
                wx, wy = ax, ay
            pts.append((wx, wy, z_top - drop * t))
            rads.append(rng.uniform(0.075, 0.115) * (1.0 - 0.85 * t))
        _tube_bm(bm_roots, pts, rads, seg=6, cap0=True, cap1=True, wobble=0.16, seed=idx * 5.7)

        for fi in (2, 4):
            fp0 = Vector(pts[fi])
            fa = drift_a + (1.0 if fi == 2 else -1.0) * rng.uniform(0.6, 1.4)
            fpts = [fp0]
            for s in range(1, 5):
                ft = s / 4.0
                fx = fp0.x + math.cos(fa) * 0.35 * ft + noise.noise((ft * 3.0, idx + fi, 2.0)) * 0.12 * ft
                fy = fp0.y + math.sin(fa) * 0.35 * ft + noise.noise((ft * 3.0, idx + fi, 8.0)) * 0.12 * ft
                if -6.95 < fx < 6.95 and -7.95 < fy < 6.35:
                    fx, fy = fp0.x, fp0.y
                fpts.append(Vector((fx, fy, fp0.z - rng.uniform(1.1, 2.1) * ft)))
            _tube_bm(bm_roots, fpts, [0.036 * (1.0 - 0.82 * (s / 4.0)) for s in range(5)], seg=5, cap0=False, cap1=True)

    out.append(finish(bm_roots, 'ceiling_roots', m_root, 0.8, True, (0.0, 0.0)))
    return out


def _sunk_house_front(seed, emerge_h, door_l_ang, door_r_ang, lean_x, lean_y, rz, loc, has_window=True):
    """Half-sunk leaning village mud house front with doors opening onto bare rough stone."""
    rng = random.Random(seed)
    md = pm('mud')
    wd = pm('wood')
    bw = pm('bluewood')
    th = pm('thatch')
    m_iron = cm('q_below_iron', (0.12, 0.09, 0.075), 0.65, 0.72)
    m_crack = cm('q_below_crack', (0.04, 0.03, 0.025), 0.96)

    obs = []
    w = rng.uniform(3.3, 3.8)
    d = 2.2
    door_top_z = max(0.70, emerge_h - 0.32)
    lintel_h = max(0.24, emerge_h - door_top_z)
    wall_top = emerge_h
    wall_bot = -0.60
    wall_h = wall_top - wall_bot
    wall_cz = (wall_top + wall_bot) * 0.5

    left_w = (w * 0.5 - 0.50)
    right_w = (w * 0.5 - 0.50)
    obs.append(box('sh_wl', (left_w, 0.34, wall_h), (-0.50 - left_w * 0.5, 0.17, wall_cz), md, 0.42, 0.06, 0.035, 3, seed=seed))
    obs.append(box('sh_wr', (right_w, 0.34, wall_h), (0.50 + right_w * 0.5, 0.17, wall_cz), md, 0.42, 0.06, 0.035, 3, seed=seed + 2))
    obs.append(box('sh_lintel_wall', (1.06, 0.34, lintel_h + 0.25), (0.0, 0.17, door_top_z + (lintel_h + 0.25) * 0.5 - 0.04), md, 0.42, 0.04, 0.025, 2, seed=seed + 4))

    obs.append(box('sh_side_l', (0.32, d, wall_h), (-w * 0.5 + 0.16, d * 0.5, wall_cz), md, 0.42, 0.06, 0.035, 3, seed=seed + 5))
    obs.append(box('sh_side_r', (0.32, d, wall_h), (w * 0.5 - 0.16, d * 0.5, wall_cz), md, 0.42, 0.06, 0.035, 3, seed=seed + 6))

    # Dark mud cracks on front wall
    for ci in range(4):
        cx = rng.uniform(-w * 0.42, w * 0.42)
        if abs(cx) < 0.65:
            cx = 1.05 if cx >= 0 else -1.05
        cz = rng.uniform(0.22, max(0.30, emerge_h - 0.20))
        obs.append(box('sh_crack', (0.016, 0.02, rng.uniform(0.22, 0.42)), (cx, -0.005, cz), m_crack, 1.0, 0.0, 0.0, 0, (0, rng.uniform(-0.4, 0.4), 0)))

    # Wooden door jambs + lintel
    jamb_h = door_top_z - wall_bot
    for sx in (-0.52, 0.52):
        obs.append(box('sh_jamb', (0.09, 0.38, jamb_h), (sx, 0.15, (door_top_z + wall_bot) * 0.5), wd, 0.8, 0.012))
    obs.append(box('sh_lintel', (1.22, 0.40, 0.11), (0.0, 0.15, door_top_z + 0.02), wd, 0.8, 0.015))

    # Two bluewood door leaves hinged at x = -0.475 and +0.475
    leaf_h = max(0.75, door_top_z - (-0.45))
    leaf_cz = door_top_z - leaf_h * 0.5 - 0.02
    for sx, ang in ((-1.0, door_l_ang), (1.0, door_r_ang)):
        hinge_x = sx * 0.475
        hinge_y = 0.02
        leaf_parts = [
            box('sh_leaf', (0.45, 0.045, leaf_h), (-sx * 0.225, 0.0, leaf_cz), bw, 1.05, 0.008, seed=seed + int(sx * 3)),
            box('sh_batten', (0.42, 0.025, 0.08), (-sx * 0.225, -0.032, door_top_z - 0.28), bw, 1.05, 0.005),
            box('sh_batten2', (0.42, 0.025, 0.08), (-sx * 0.225, -0.032, door_top_z - 0.78), bw, 1.05, 0.005),
            box('sh_ring', (0.055, 0.02, 0.055), (-sx * 0.39, -0.04, door_top_z - 0.52), m_iron, 1.0, 0.008),
        ]
        Hm = Matrix.Translation((hinge_x, hinge_y, 0.0)) @ Matrix.Rotation(ang, 4, 'Z')
        bpy.context.view_layer.update()
        for lp in leaf_parts:
            lp.matrix_world = Hm @ lp.matrix_world
        obs.extend(leaf_parts)

    # BARE ROUGH STONE blocking directly behind the open doorway
    obs.append(rock((1.45, 0.95, emerge_h + 0.35), (0.0, 0.62, (emerge_h + 0.1) * 0.44), rng.uniform(-0.4, 0.4), seed + 31.1))
    obs.append(rock((1.10, 0.75, emerge_h + 0.25), (rng.uniform(-0.18, 0.18), 0.42, (emerge_h + 0.05) * 0.40), rng.uniform(-0.6, 0.6), seed + 44.7))

    # Barred window on left front wall opening onto dark hollow/stone
    if has_window and emerge_h > 0.75:
        wx = -w * 0.30
        wz = max(0.55, emerge_h * 0.56)
        win_h = 0.44 if emerge_h > 1.35 else 0.34
        obs.append(box('sh_win_back', (0.46, 0.05, win_h), (wx, -0.025, wz), m_crack, 1.0, 0.0))
        obs.append(box('sh_win_top', (0.58, 0.14, 0.06), (wx, -0.04, wz + win_h * 0.5 + 0.02), wd, 0.8, 0.01))
        obs.append(box('sh_win_bot', (0.58, 0.14, 0.06), (wx, -0.04, wz - win_h * 0.5 - 0.02), wd, 0.8, 0.01))
        for bx in (-0.13, 0.0, 0.13):
            obs.append(cyl('sh_bar', (wx + bx, -0.065, wz - win_h * 0.52), (wx + bx, -0.065, wz + win_h * 0.52), 0.012, 0.012, wd, 6, 0.0, 1, 1))

    # Protruding roof beam ends + thatch overhang
    n_beams = int(w / 0.58)
    for bi in range(n_beams):
        bx = -w * 0.5 + 0.32 + bi * 0.58
        obs.append(cyl('sh_beam', (bx, -0.26, emerge_h - 0.10), (bx, 0.22, emerge_h - 0.08), 0.042, 0.038, wd, 7, 0.01, 1, 2))

    bm_th = bmesh.new()
    tnx, tny = 14, 8
    VT = {}
    for i in range(tnx + 1):
        for j in range(tny + 1):
            tx = (i / tnx - 0.5) * (w + 0.40)
            ty = -0.32 + (j / tny) * (d + 0.35)
            tz = emerge_h + 0.04 + 0.34 * (1.0 - abs(j / tny - 0.5) * 1.6) + noise.noise((tx * 2.0, ty * 2.0, seed)) * 0.05
            VT[i, j] = bm_th.verts.new((tx, ty, tz))
    for i in range(tnx):
        for j in range(tny):
            bm_th.faces.new((VT[i, j], VT[i + 1, j], VT[i + 1, j + 1], VT[i, j + 1]))
    res = bmesh.ops.extrude_face_region(bm_th, geom=bm_th.faces[:])
    for g in res['geom']:
        if isinstance(g, bmesh.types.BMVert):
            g.co.z -= 0.11
    bmesh.ops.recalc_face_normals(bm_th, faces=bm_th.faces[:])
    obs.append(finish(bm_th, 'sh_thatch', th, 0.55, True, (0.0, 0.0)))

    _place_obs(obs, loc[0], loc[1], 0.0, lean_x, lean_y, rz)

    # Rock mounding strictly around outer sides (keep doorway front at x_loc=0 clear!)
    for sx in (-1.0, 1.0):
        rx = loc[0] + math.cos(rz) * sx * (w * 0.45) - math.sin(rz) * 0.18
        ry = loc[1] + math.sin(rz) * sx * (w * 0.45) + math.cos(rz) * 0.18
        obs.append(rock((0.75, 0.55, 0.24), (rx, ry, 0.04), rng.uniform(0, 6.28), seed + sx * 7.3))

    return obs


def _split_house_by_rock(seed, emerge_h, rz, loc):
    """A high leaning village house literally split in two by a jagged cave rock wedge."""
    rng = random.Random(seed)
    md = pm('mud')
    wd = pm('wood')
    bw = pm('bluewood')
    th = pm('thatch')
    m_iron = cm('q_below_iron', (0.12, 0.09, 0.075), 0.65, 0.72)
    m_crack = cm('q_below_crack', (0.04, 0.03, 0.025), 0.96)

    obs = []
    d = 2.2
    door_top_z = emerge_h - 0.32
    wall_bot = -0.60
    wall_h = emerge_h - wall_bot
    wall_cz = (emerge_h + wall_bot) * 0.5

    # Left half (x in -2.15 .. -0.35), tilted left
    l_obs = []
    l_obs.append(box('sph_wl', (1.75, 0.34, wall_h), (-1.25, 0.17, wall_cz), md, 0.42, 0.05, 0.045, 3, seed=seed))
    l_obs.append(box('sph_sl', (0.32, d, wall_h), (-1.98, d * 0.5, wall_cz), md, 0.42, 0.05, 0.04, 3, seed=seed + 1))
    # Window with bars on left half
    wx, wz = -1.28, emerge_h * 0.56
    l_obs.append(box('sph_wb', (0.48, 0.05, 0.44), (wx, -0.025, wz), m_crack, 1.0, 0.0))
    l_obs.append(box('sph_wt', (0.58, 0.14, 0.06), (wx, -0.04, wz + 0.24), wd, 0.8, 0.01))
    l_obs.append(box('sph_wbot', (0.58, 0.14, 0.06), (wx, -0.04, wz - 0.24), wd, 0.8, 0.01))
    for bx in (-0.13, 0.0, 0.13):
        l_obs.append(cyl('sph_bar', (wx + bx, -0.065, wz - 0.22), (wx + bx, -0.065, wz + 0.22), 0.012, 0.012, wd, 6, 0.0, 1, 1))
    for bi in range(3):
        bx = -1.95 + bi * 0.58
        l_obs.append(cyl('sph_bm_l', (bx, -0.26, emerge_h - 0.10), (bx, 0.22, emerge_h - 0.08), 0.042, 0.038, wd, 7, 0.01, 1, 2))
    # Left torn thatch cap
    bm_th_l = bmesh.new()
    VT = {}
    for i in range(9):
        for j in range(7):
            tx = -2.25 + (i / 8.0) * 1.95
            ty = -0.32 + (j / 6.0) * (d + 0.30)
            tz = emerge_h + 0.04 + 0.32 * (1.0 - abs(j / 6.0 - 0.5) * 1.6) + noise.noise((tx * 2.1, ty * 2.1, seed)) * 0.06
            VT[i, j] = bm_th_l.verts.new((tx, ty, tz))
    for i in range(8):
        for j in range(6):
            bm_th_l.faces.new((VT[i, j], VT[i + 1, j], VT[i + 1, j + 1], VT[i, j + 1]))
    res = bmesh.ops.extrude_face_region(bm_th_l, geom=bm_th_l.faces[:])
    for g in res['geom']:
        if isinstance(g, bmesh.types.BMVert):
            g.co.z -= 0.11
    bmesh.ops.recalc_face_normals(bm_th_l, faces=bm_th_l.faces[:])
    l_obs.append(finish(bm_th_l, 'sph_th_l', th, 0.55, True, (0.0, 0.0)))
    _place_obs(l_obs, -0.18, 0.0, 0.0, 0.06, -0.13, 0.06)
    obs.extend(l_obs)

    # Right half (x in +0.35 .. +2.15), tilted right, holding the split doorway
    r_obs = []
    r_obs.append(box('sph_wr', (0.72, 0.34, wall_h), (1.76, 0.17, wall_cz), md, 0.42, 0.05, 0.045, 3, seed=seed + 3))
    r_obs.append(box('sph_w_mid', (0.28, 0.34, wall_h), (0.50, 0.17, wall_cz), md, 0.42, 0.04, 0.04, 2, seed=seed + 4))
    r_obs.append(box('sph_lint_w', (1.02, 0.34, 0.48), (1.12, 0.17, door_top_z + 0.22), md, 0.42, 0.04, 0.03, 2, seed=seed + 5))
    r_obs.append(box('sph_sr', (0.32, d, wall_h), (2.00, d * 0.5, wall_cz), md, 0.42, 0.05, 0.04, 3, seed=seed + 6))
    for sx in (0.64, 1.56):
        r_obs.append(box('sph_jamb', (0.09, 0.38, door_top_z - wall_bot), (sx, 0.15, (door_top_z + wall_bot) * 0.5), wd, 0.8, 0.012))
    r_obs.append(box('sph_lintel', (1.12, 0.40, 0.11), (1.10, 0.15, door_top_z + 0.02), wd, 0.8, 0.015))
    leaf_h = door_top_z + 0.45
    leaf_cz = door_top_z - leaf_h * 0.5 - 0.02
    for sx, ang in ((-1.0, -1.15), (1.0, 0.55)):
        hinge_x = 1.10 + sx * 0.42
        lp = [
            box('sph_leaf', (0.41, 0.045, leaf_h), (-sx * 0.205, 0.0, leaf_cz), bw, 1.05, 0.008, seed=seed + int(sx * 4)),
            box('sph_bat', (0.38, 0.025, 0.08), (-sx * 0.205, -0.032, door_top_z - 0.32), bw, 1.05, 0.005),
            box('sph_ring', (0.055, 0.02, 0.055), (-sx * 0.35, -0.04, door_top_z - 0.55), m_iron, 1.0, 0.008),
        ]
        Hm = Matrix.Translation((hinge_x, 0.02, 0.0)) @ Matrix.Rotation(ang, 4, 'Z')
        bpy.context.view_layer.update()
        for p in lp:
            p.matrix_world = Hm @ p.matrix_world
        r_obs.extend(lp)
    for bi in range(3):
        bx = 0.60 + bi * 0.58
        r_obs.append(cyl('sph_bm_r', (bx, -0.26, emerge_h - 0.10), (bx, 0.22, emerge_h - 0.08), 0.042, 0.038, wd, 7, 0.01, 1, 2))
    bm_th_r = bmesh.new()
    VT = {}
    for i in range(9):
        for j in range(7):
            tx = 0.30 + (i / 8.0) * 1.95
            ty = -0.32 + (j / 6.0) * (d + 0.30)
            tz = emerge_h + 0.04 + 0.32 * (1.0 - abs(j / 6.0 - 0.5) * 1.6) + noise.noise((tx * 2.1, ty * 2.1, seed + 9.0)) * 0.06
            VT[i, j] = bm_th_r.verts.new((tx, ty, tz))
    for i in range(8):
        for j in range(6):
            bm_th_r.faces.new((VT[i, j], VT[i + 1, j], VT[i + 1, j + 1], VT[i, j + 1]))
    res = bmesh.ops.extrude_face_region(bm_th_r, geom=bm_th_r.faces[:])
    for g in res['geom']:
        if isinstance(g, bmesh.types.BMVert):
            g.co.z -= 0.11
    bmesh.ops.recalc_face_normals(bm_th_r, faces=bm_th_r.faces[:])
    r_obs.append(finish(bm_th_r, 'sph_th_r', th, 0.55, True, (0.0, 0.0)))
    _place_obs(r_obs, 0.22, 0.08, 0.0, -0.05, 0.15, -0.08)
    obs.extend(r_obs)

    # Jagged rock wedge thrusting up right down the middle, splitting the house in two!
    bm_wedge = bmesh.new()
    _cave_column(bm_wedge, (0.02, 0.72), 0.75, 1.35, -0.30, emerge_h + 0.92, (0.04, -0.22), 0.44, False, 4.0, seed + 17.3, seg=16, rings=12)
    obs.append(finish(bm_wedge, 'split_house_rock', pm('rock', 0.95, 1.25), 0.45, True, (0.1, 0.3)))

    _place_obs(obs, loc[0], loc[1], 0.0, 0.0, 0.0, rz)
    return obs


def _build_sunk_houses():
    out = []
    # 1. Tall leaning house at 'housedoor' (-4.24, 1.88): front wall 1.88 m visible, door wide open onto rock
    #    House center (-4.80, 2.30) facing (-1.0, -0.5) -> rz = atan2(3.80, 2.80) = 0.9358 rad
    out += _sunk_house_front(101, 1.88, -2.35, 2.35, -0.04, 0.09, 0.9358, (-4.80, 2.30), True)

    # 2. Tall leaning house in back-center-left SPLIT IN TWO BY A ROCK (front wall 1.78 m visible)
    out += _split_house_by_rock(104, 1.78, -0.18, (-1.25, 7.15))

    # 3. Tall leaning house at back-right (front wall 1.68 m visible, door + window readable)
    out += _sunk_house_front(105, 1.68, -1.35, 0.85, 0.05, -0.12, -0.785, (5.45, 5.45), True)

    # 4. Left-mid leaning house (pushed out so wide[2] at (-5.4, -3.2) has > 3 m clearance)
    out += _sunk_house_front(102, 1.18, -1.10, 0.45, 0.09, 0.11, 1.55, (-7.15, -0.65), True)

    # 5. Far back-left sunk house
    out += _sunk_house_front(103, 1.35, -0.75, 1.25, -0.08, 0.12, 0.749, (-5.25, 5.65), True)

    # 6. Right-mid lower sunk house (clear of wide[3] at (5.2, -2.8))
    out += _sunk_house_front(106, 1.05, -1.25, 0.35, 0.10, -0.11, -1.46, (7.05, 0.25), False)
    return out


def _build_wall_scratches():
    """Names scratched on the walls as unreadable jagged stroke clusters (no readable letters)."""
    rng = random.Random(303)
    out = []
    bm = bmesh.new()
    m_scr = cm('q_below_scratch', (0.36, 0.33, 0.28), 0.96)

    # Rock wall backing slabs + scratch clusters facing inward
    clusters = [
        ((-5.15, 2.56, 0.95), 0.9358, 0.90, False),  # on bare stone visible inside House 1 doorway
        ((-6.75, 1.25, 1.20), 1.35, 1.10, True),     # left rock wall
        ((-7.65, -2.35, 1.25), 1.65, 1.15, True),    # front-left rock wall
        ((-4.65, 6.85, 1.25), 0.45, 1.15, True),     # back-left cave wall
        ((0.95, 7.65, 1.30), -0.10, 1.20, True),     # far back rock near 'far'
        ((7.35, 2.25, 1.25), -1.55, 1.15, True),     # right cave wall
        ((7.25, -2.10, 1.20), -1.85, 1.10, True),    # front-right cave wall
    ]

    for cidx, (pos, yaw, sc, add_slab) in enumerate(clusters):
        if add_slab:
            slab = box('scr_slab', (1.15 * sc, 0.45, 1.55 * sc), (0.0, 0.24, 0.0), pm('rock', 0.95, 1.2), 0.5, 0.08, 0.04, 3, seed=50 + cidx)
            _place_obs([slab], pos[0], pos[1], pos[2], 0.0, 0.0, yaw)
            out.append(slab)

        src = bmesh.new()
        n_rows = rng.randint(2, 3)
        for ri in range(n_rows):
            z_row = (ri - (n_rows - 1) * 0.5) * 0.14 * sc
            n_strokes = rng.randint(7, 12)
            x_cur = -0.26 * sc
            for si in range(n_strokes):
                h_str = rng.uniform(0.045, 0.095) * sc
                tilt = rng.uniform(-0.35, 0.35)
                y_jut = -0.025 if add_slab else 0.0
                w_str = 0.0045 * sc
                dx = math.sin(tilt) * h_str * 0.5
                dz = math.cos(tilt) * h_str * 0.5
                p0 = (x_cur - dx, y_jut, z_row - dz)
                p1 = (x_cur + rng.uniform(-0.008, 0.008), y_jut - 0.005, z_row)
                p2 = (x_cur + dx, y_jut, z_row + dz)
                _tube_bm(src, [p0, p1, p2], [w_str * 0.6, w_str, w_str * 0.6], seg=4, cap0=True, cap1=True)
                if rng.random() < 0.35:
                    _tube_bm(
                        src,
                        [(x_cur - 0.028 * sc, y_jut - 0.003, z_row + rng.uniform(-0.02, 0.02)),
                         (x_cur + 0.032 * sc, y_jut - 0.003, z_row + rng.uniform(-0.02, 0.02))],
                        [w_str * 0.7, w_str * 0.5],
                        seg=4, cap0=True, cap1=True,
                    )
                x_cur += rng.uniform(0.026, 0.052) * sc
        X = Matrix.Translation(pos) @ Matrix.Rotation(yaw, 4, 'Z')
        bmesh.ops.transform(src, matrix=X, verts=src.verts[:])
        _merge_bm(bm, src)

    out.append(finish(bm, 'wall_scratches', m_scr, 1.0, False, (0.0, 0.0)))
    return out


def _add_bucket_to_bm(bm, loc, rot, scale, seed, has_handle=True):
    """Low-poly (~165 tris) dented old rusty bucket."""
    src = bmesh.new()
    seg = 12
    prof = [
        (0.105, 0.000),
        (0.114, 0.022),
        (0.130, 0.125),
        (0.148, 0.255),
        (0.156, 0.275),
        (0.138, 0.275),
        (0.100, 0.028),
    ]
    R = []
    for i, (rp, zp) in enumerate(prof):
        row = []
        for k in range(seg):
            a = 2.0 * math.pi * k / seg
            ca, sa = math.cos(a), math.sin(a)
            dent = 1.0 + 0.12 * noise.noise((ca * 2.2 + seed, sa * 2.2, zp * 6.0 + seed))
            squash = 1.0 + 0.08 * math.cos(2.0 * a + seed)
            row.append(src.verts.new((ca * rp * dent * squash, sa * rp * dent / squash, zp)))
        R.append(row)

    v_bot = src.verts.new((0.0, 0.0, 0.002))
    v_in = src.verts.new((0.0, 0.0, 0.028))
    for i in range(len(prof) - 1):
        for k in range(seg):
            kn = (k + 1) % seg
            src.faces.new((R[i][k], R[i][kn], R[i + 1][kn], R[i + 1][k]))
    for k in range(seg):
        kn = (k + 1) % seg
        src.faces.new((v_bot, R[0][kn], R[0][k]))
        src.faces.new((v_in, R[-1][k], R[-1][kn]))

    if has_handle:
        hpts = []
        bend = (seed % 1.0 - 0.5) * 0.5
        for i in range(7):
            th = math.pi * i / 6.0
            hx = math.cos(th) * 0.150
            hy = math.sin(th) * 0.16 * math.sin(bend)
            hz = 0.268 + math.sin(th) * 0.17 * math.cos(bend)
            hpts.append((hx, hy, hz))
        _tube_bm(src, hpts, [0.0055] * 7, seg=4, cap0=True, cap1=True)

    bmesh.ops.recalc_face_normals(src, faces=src.faces[:])
    X = Matrix.Translation(loc) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Scale(scale, 4)
    bmesh.ops.transform(src, matrix=X, verts=src.verts[:])
    _merge_bm(bm, src)


def _build_buckets_and_ropes():
    """~130 rusty buckets in 3 sizes & dark rust tones (some half-sunk, 7 hanging on ropes) + fallen ropes."""
    rng = random.Random(404)
    m_rust = [
        cm('q_below_rust1', (0.13, 0.048, 0.022), 0.90, 0.38),
        cm('q_below_rust2', (0.075, 0.032, 0.018), 0.93, 0.28),
        cm('q_below_rust3', (0.052, 0.042, 0.036), 0.82, 0.55),
        cm('q_below_rust4', (0.17, 0.064, 0.026), 0.87, 0.42),
    ]
    bms = [bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()]
    size_tiers = (
        (0.65, 0.74),   # small
        (0.95, 1.06),   # medium
        (1.30, 1.44),   # large
    )

    # Low scattered clusters & strays (kept strictly outside r < 1.28 m center circle & all spots)
    centers = [
        (-1.65, 1.85, 0.90, 0.75),  # left-back low spill
        (1.45, 2.35, 0.95, 0.80),   # right-back low spill (north of cot)
        (-0.35, 2.75, 0.90, 0.70),  # back-center spill
        (2.45, -1.45, 0.75, 0.65),  # front-right scattered spill
    ]

    placed_xy = []
    n_floor_buckets = 123
    for idx in range(n_floor_buckets):
        bx = by = None
        if idx < 88:
            cx, cy, sx, sy = centers[idx % len(centers)]
            for _ in range(35):
                tx = cx + rng.gauss(0.0, sx * 0.52)
                ty = cy + rng.gauss(0.0, sy * 0.52)
                if math.hypot(tx, ty) > 1.32 and _spot_clear_factor(tx, ty) < 0.01 and _pool_norm_u(tx, ty) > 1.15:
                    if math.hypot(tx - 2.75, ty - 0.65) > 1.20 and math.hypot(tx - 1.35, ty + 0.55) > 0.65:
                        bx, by = tx, ty
                        break
        else:
            for _ in range(35):
                a = rng.uniform(0.0, 6.283)
                d = rng.uniform(1.38, 4.30)
                tx, ty = math.cos(a) * d, math.sin(a) * d
                if _spot_clear_factor(tx, ty) < 0.01 and _pool_norm_u(tx, ty) > 1.15:
                    if math.hypot(tx - 2.75, ty - 0.65) > 1.20 and math.hypot(tx - 1.35, ty + 0.55) > 0.65:
                        bx, by = tx, ty
                        break
        if bx is None:
            continue

        s_lo, s_hi = size_tiers[idx % 3]
        scale = rng.uniform(s_lo, s_hi)

        # About 30% half sunk into the damp sand; others low spill (max 2 stacked)
        half_sunk = (idx % 10 < 3)
        if half_sunk:
            bz = _floor_z(bx, by) - rng.uniform(0.07, 0.14) * scale
            rot = (rng.uniform(0.45, 1.35), rng.uniform(-0.6, 0.6), rng.uniform(0.0, 6.283))
        else:
            near_count = sum(1 for px, py in placed_xy if math.hypot(bx - px, by - py) < 0.34)
            bz = _floor_z(bx, by) + min(0.24, near_count * 0.09)
            if rng.random() < 0.18:
                rot = (rng.uniform(-0.20, 0.20), rng.uniform(-0.20, 0.20), rng.uniform(0.0, 6.283))
            else:
                rot = (rng.uniform(1.15, 2.25), rng.uniform(-0.7, 0.7), rng.uniform(0.0, 6.283))
                bz += 0.11 * scale
        placed_xy.append((bx, by))

        _add_bucket_to_bm(bms[idx % 4], (bx, by, bz), rot, scale, idx * 3.7, has_handle=(rng.random() < 0.68))

    # 7 buckets hanging on ropes from the ceiling at 2.5 to 4 m!
    bm_rp1 = bmesh.new()
    bm_rp2 = bmesh.new()
    m_rp1 = pm('weave')
    m_rp2 = cm('q_below_oldrope', (0.14, 0.11, 0.08), 0.94)

    hanging_specs = [
        (-1.65, 0.75, 2.75, 0),
        (1.85, 1.25, 3.30, 1),
        (-0.75, 2.35, 3.75, 2),
        (1.10, -1.95, 3.05, 1),
        (-2.55, -0.55, 3.55, 0),
        (2.75, -0.65, 2.65, 2),
        (0.35, 1.75, 3.90, 1),
    ]
    for hidx, (hx, hy, hz, tier) in enumerate(hanging_specs):
        s_lo, s_hi = size_tiers[tier]
        sc = rng.uniform(s_lo, s_hi)
        # Bucket hangs upright/slightly tipped with handle apex at hz + 0.43*sc
        tilt_x = rng.uniform(-0.18, 0.18)
        tilt_y = rng.uniform(-0.18, 0.18)
        yaw = rng.uniform(0.0, 6.283)
        _add_bucket_to_bm(bms[(hidx + 1) % 4], (hx, hy, hz), (tilt_x, tilt_y, yaw), sc, 90.0 + hidx * 4.3, has_handle=True)

        # Hanging rope from ceiling (z ~ 8.75..9.05) down to handle apex
        z_attach = hz + 0.42 * sc
        z_ceil = 8.95 if math.hypot(hx, hy) < 2.2 else 8.45
        rpts = []
        for s in range(9):
            t = s / 8.0
            wz = z_ceil + (z_attach - z_ceil) * t
            sway = math.sin(t * math.pi) * 0.08
            wx = hx + noise.noise((t * 2.5, hidx * 3.1, 1.4)) * sway
            wy = hy + noise.noise((t * 2.5, hidx * 3.1, 6.2)) * sway
            rpts.append((wx, wy, wz))
        _tube_bm(bm_rp1 if hidx % 2 == 0 else bm_rp2, rpts, [0.011] * 9, seg=5, cap0=True, cap1=True, wobble=0.06, seed=hidx * 3.3)

    out = [finish(bms[k], f'rusty_buckets_{k}', m_rust[k], 0.8, True, (0.0, 0.0)) for k in range(4)]

    # ~75 fallen broken/coiled rope pieces draped over buckets and wet sand (outside r < 1.25 m)
    for ridx in range(75):
        rx = ry = None
        if ridx < 50 and placed_xy:
            px, py = placed_xy[ridx % len(placed_xy)]
            tx = px + rng.uniform(-0.25, 0.25)
            ty = py + rng.uniform(-0.25, 0.25)
            if math.hypot(tx, ty) > 1.26 and _spot_clear_factor(tx, ty) < 0.05 and _pool_norm_u(tx, ty) > 1.15:
                rx, ry = tx, ty
        else:
            for _ in range(30):
                a = rng.uniform(0.0, 6.283)
                d = rng.uniform(1.32, 3.60)
                tx, ty = math.cos(a) * d, math.sin(a) * d
                if _spot_clear_factor(tx, ty) < 0.01 and _pool_norm_u(tx, ty) > 1.15 and math.hypot(tx - 2.75, ty - 0.65) > 1.15:
                    rx, ry = tx, ty
                    break
        if rx is None:
            continue

        rz_base = _floor_z(rx, ry) + (0.12 if ridx < 40 else 0.012)
        pts = []
        a0 = rng.uniform(0.0, 6.283)
        curl = rng.uniform(-0.55, 0.55)
        step = rng.uniform(0.07, 0.13)
        cx, cy = rx, ry
        for s in range(9):
            a0 += curl + rng.uniform(-0.35, 0.35)
            cx += math.cos(a0) * step
            cy += math.sin(a0) * step
            if math.hypot(cx, cy) < 1.24 or _spot_clear_factor(cx, cy) > 0.2:
                break
            cz = max(_floor_z(cx, cy) + 0.010, rz_base + (0.03 * math.sin(s * 0.9) if ridx < 40 else 0.0))
            pts.append((cx, cy, cz))
        if len(pts) >= 3:
            _tube_bm(bm_rp1 if ridx % 2 == 0 else bm_rp2, pts, [rng.uniform(0.008, 0.014)] * len(pts), seg=5, cap0=True, cap1=True, wobble=0.05, seed=ridx * 2.3)

    out.append(finish(bm_rp1, 'fallen_ropes_a', m_rp1, 1.0, True, (0.0, 0.0)))
    out.append(finish(bm_rp2, 'fallen_ropes_b', m_rp2, 1.0, True, (0.0, 0.0)))
    return out


def _build_stone_rotis():
    """Pile of rotis turned to stone just outside the pale-blue 1.2 m center circle."""
    rng = random.Random(505)
    bm = bmesh.new()
    m_roti = cm('q_below_stoneroti', (0.35, 0.33, 0.29), 0.94)

    cx, cy = 1.35, -0.55
    base_z = _floor_z(cx, cy)

    for idx in range(35):
        src = bmesh.new()
        seg = 14
        rad = rng.uniform(0.082, 0.108)
        thick = rng.uniform(0.013, 0.021)
        ring_top, ring_bot = [], []
        for k in range(seg):
            a = 2.0 * math.pi * k / seg
            ca, sa = math.cos(a), math.sin(a)
            rr = rad * (1.0 + 0.08 * noise.noise((ca * 2.5 + idx, sa * 2.5, idx * 1.7)))
            dz = 0.003 * noise.noise((ca * 2.0, sa * 2.0, idx * 3.1))
            ring_bot.append(src.verts.new((ca * rr, sa * rr, dz)))
            ring_top.append(src.verts.new((ca * rr * 0.96, sa * rr * 0.96, thick + dz)))
        v_bc = src.verts.new((0.0, 0.0, 0.0))
        v_tc = src.verts.new((0.0, 0.0, thick + rng.uniform(0.003, 0.011)))
        for k in range(seg):
            kn = (k + 1) % seg
            src.faces.new((ring_bot[k], ring_bot[kn], ring_top[kn], ring_top[k]))
            src.faces.new((v_bc, ring_bot[kn], ring_bot[k]))
            src.faces.new((v_tc, ring_top[k], ring_top[kn]))
        bmesh.ops.recalc_face_normals(src, faces=src.faces[:])

        if idx < 30:
            layer = idx // 5
            ang = rng.uniform(0.0, 6.283)
            r_off = max(0.0, (0.18 - layer * 0.025)) * rng.uniform(0.3, 1.0)
            rx = cx + math.cos(ang) * r_off
            ry = cy + math.sin(ang) * r_off
            rz = base_z + layer * 0.021 + rng.uniform(0.0, 0.008)
            tilt = (rng.uniform(-0.28, 0.28), rng.uniform(-0.28, 0.28), rng.uniform(0.0, 6.283))
        else:
            ang = rng.uniform(-1.2, 1.2)
            r_off = rng.uniform(0.22, 0.32)
            rx = cx + math.cos(ang) * r_off
            ry = cy + math.sin(ang) * r_off
            rz = _floor_z(rx, ry) + 0.003
            tilt = (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), rng.uniform(0.0, 6.283))

        X = Matrix.Translation((rx, ry, rz)) @ Euler(tilt, 'XYZ').to_matrix().to_4x4()
        bmesh.ops.transform(src, matrix=X, verts=src.verts[:])
        _merge_bm(bm, src)

    return [finish(bm, 'stone_rotis_pile', m_roti, 1.0, True, (0.0, 0.0))]


def _add_unlit_diya_to_bm(bm_clay, bm_wick, loc, rot, scale, seed):
    """Small hand-pinched unlit clay lamp (no flame, dried charred wick stub)."""
    src = bmesh.new()
    seg = 16
    prof = [
        (0.022, 0.000),
        (0.042, 0.012),
        (0.052, 0.028),
        (0.045, 0.030),
        (0.033, 0.016),
        (0.016, 0.009),
    ]
    R = []
    a_spout = -math.pi * 0.5
    for i, (rp, z) in enumerate(prof):
        row = []
        is_rim = i in (2, 3)
        for k in range(seg):
            a = 2.0 * math.pi * k / seg
            ca, sa = math.cos(a), math.sin(a)
            d_ang = abs(math.atan2(math.sin(a - a_spout), math.cos(a - a_spout)))
            sp = max(0.0, 1.0 - d_ang / 0.58) ** 2
            rr = rp + (0.017 * sp if is_rim else 0.006 * sp * (i / len(prof)))
            rr += noise.noise((ca * 3.0 + seed, sa * 3.0, z * 20.0)) * 0.0014
            row.append(src.verts.new((ca * rr, sa * rr, z)))
        R.append(row)

    v_bot = src.verts.new((0.0, 0.0, 0.0))
    v_top = src.verts.new((0.0, 0.0, 0.009))
    for i in range(len(prof) - 1):
        for k in range(seg):
            kn = (k + 1) % seg
            src.faces.new((R[i][k], R[i][kn], R[i + 1][kn], R[i + 1][k]))
    for k in range(seg):
        kn = (k + 1) % seg
        src.faces.new((v_bot, R[0][kn], R[0][k]))
        src.faces.new((v_top, R[-1][k], R[-1][kn]))
    bmesh.ops.recalc_face_normals(src, faces=src.faces[:])

    X = Matrix.Translation(loc) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Scale(scale, 4)
    bmesh.ops.transform(src, matrix=X, verts=src.verts[:])
    _merge_bm(bm_clay, src)

    wsrc = bmesh.new()
    _tube_bm(wsrc, [(0.0, -0.010, 0.014), (0.0, -0.044, 0.024)], [0.003, 0.002], seg=4, cap0=True, cap1=True)
    bmesh.ops.transform(wsrc, matrix=X, verts=wsrc.verts[:])
    _merge_bm(bm_wick, wsrc)


def _build_unlit_lamp_rows():
    """Rows of small unlit clay lamps along paths, water edge, and thresholds."""
    rng = random.Random(606)
    bm_clay = bmesh.new()
    bm_wick = bmesh.new()
    m_clay = pm('clay', 0.88)
    m_wick = cm('q_below_charwick', (0.04, 0.035, 0.03), 0.96)

    rows = [
        # 1. Prominent row beside 'lamps' spot (1.55, -3.15)
        [(1.80 + i * 0.17, -2.55 + 0.11 * i + math.sin(i * 0.5) * 0.06) for i in range(11)],
        # 2. Row along the dry eastern shoreline of Pool 1
        [(-1.72 - i * 0.08, -1.65 + i * 0.24) for i in range(9)],
        # 3. Row beside House 1 threshold (clear of 'housedoor' spot at -4.24, 1.88)
        [(-3.65 + i * 0.11, 2.55 + i * 0.14) for i in range(7)],
        # 4. Far-end row near 'far'
        [(0.35 + i * 0.22, 4.35 + math.cos(i * 0.6) * 0.08) for i in range(10)],
    ]

    for r_i, pts in enumerate(rows):
        for p_i, (lx, ly) in enumerate(pts):
            if math.hypot(lx, ly) < 1.25 or _spot_clear_factor(lx, ly) > 0.25 or _pool_norm_u(lx, ly) < 1.12:
                continue
            lz = _floor_z(lx, ly)
            tipped = (r_i == 0 and p_i == 4) or (r_i == 2 and p_i == 5)
            rot = (0.75, 0.35, rng.uniform(0.0, 6.283)) if tipped else (rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), rng.uniform(0.0, 6.283))
            if tipped:
                lz += 0.025
            _add_unlit_diya_to_bm(bm_clay, bm_wick, (lx, ly, lz), rot, rng.uniform(0.9, 1.15), r_i * 13 + p_i)

    return [
        finish(bm_clay, 'unlit_clay_lamps', m_clay, 1.2, True, (0.0, 0.0)),
        finish(bm_wick, 'unlit_lamp_wicks', m_wick, 1.0, False, (0.0, 0.0)),
    ]


def _build_bedroom_cot():
    """String cot with a normal bedroom quilt & pillow standing alone in the open."""
    out = props_out.charpai_out()
    m_quilt = pm('quilt', 0.88)
    m_pillow = cm('q_below_pillow', (0.74, 0.70, 0.63), 0.90)

    bm_q = bmesh.new()
    nx, ny = 18, 12
    x0, x1 = -0.88, 0.48
    y0, y1 = -0.49, 0.49
    T, B = {}, {}
    for i in range(nx + 1):
        u = i / nx
        x = x0 + (x1 - x0) * u
        for j in range(ny + 1):
            v = j / ny
            y = y0 + (y1 - y0) * v
            edge_y = max(0.0, (abs(y) - 0.42) / 0.07)
            sag = 0.032 * math.sin(math.pi * u) * math.sin(math.pi * v)
            fold = 0.008 * math.sin(u * 12.0 + v * 4.0) + 0.006 * noise.noise((x * 4.0, y * 4.0, 2.2))
            zb = 0.435 - sag - edge_y * edge_y * 0.075 + fold
            zt = zb + 0.022
            T[i, j] = bm_q.verts.new((x, y, zt))
            B[i, j] = bm_q.verts.new((x, y, zb))
    for i in range(nx):
        for j in range(ny):
            bm_q.faces.new((T[i, j], T[i + 1, j], T[i + 1, j + 1], T[i, j + 1]))
            bm_q.faces.new((B[i, j], B[i, j + 1], B[i + 1, j + 1], B[i + 1, j]))
            if j == 0:
                bm_q.faces.new((B[i, 0], B[i + 1, 0], T[i + 1, 0], T[i, 0]))
            if j == ny - 1:
                bm_q.faces.new((T[i, ny], T[i + 1, ny], B[i + 1, ny], B[i, ny]))
            if i == 0:
                bm_q.faces.new((T[0, j], T[0, j + 1], B[0, j + 1], B[0, j]))
            if i == nx - 1:
                bm_q.faces.new((B[nx, j], B[nx, j + 1], T[nx, j + 1], T[nx, j]))
    out.append(finish(bm_q, 'cot_quilt', m_quilt, 0.85, True, (0.0, 0.0)))

    bm_p = bmesh.new()
    bmesh.ops.create_cube(bm_p, size=1.0)
    bmesh.ops.subdivide_edges(bm_p, edges=bm_p.edges[:], cuts=4, use_grid_fill=True)
    for v in bm_p.verts:
        ux, uy, uz = v.co.x, v.co.y, v.co.z
        plump = math.cos(ux * math.pi * 0.82) * math.cos(uy * math.pi * 0.82)
        v.co = Vector((
            0.68 + ux * 0.34,
            uy * 0.56,
            0.455 + uz * (0.045 + 0.065 * max(0.0, plump)) + noise.noise((ux * 3.0, uy * 3.0, 1.5)) * 0.005,
        ))
    out.append(finish(bm_p, 'cot_pillow', m_pillow, 1.0, True, (0.0, 0.0)))

    return _place_obs(out, 2.75, 0.65, 0.02, 0.0, 0.0, math.radians(78))


def _build_extras():
    """Sunken clay pots and scattered stones away from spots and central circle."""
    out = []
    pot_specs = [
        ((-3.35, 3.25, -0.04), 0.95, (0.45, 0.25, 0.8)),
        ((-5.35, -0.45, -0.02), 0.85, (1.15, -0.20, 2.1)),
        ((4.15, 1.35, -0.03), 1.0, (-0.30, 0.55, 1.4)),
        ((4.85, -0.45, -0.04), 0.78, (0.85, 0.35, -1.1)),
        ((-2.05, 3.95, -0.02), 0.90, (0.12, -0.15, 0.4)),
    ]
    for idx, (loc, s, rot) in enumerate(pot_specs):
        p = pot(f'sunk_pot_{idx}', loc, s)
        p.rotation_euler = rot
        out.append(p)

    stone_locs = [
        (-4.9, 0.2, 20, 1.1),
        (-3.6, -3.5, 110, 0.9),
        (3.8, -3.2, 55, 1.0),
        (4.6, 1.6, 170, 1.15),
        (-1.2, 4.9, 85, 0.95),
        (2.4, 5.8, 230, 1.05),
        (-5.5, -4.6, 40, 1.2),
        (5.4, -4.5, 145, 1.1),
    ]
    for idx, (sx, sy, rz, sc) in enumerate(stone_locs):
        st_obs = props_out.stones(seed=20 + idx)
        _place_obs(st_obs, sx, sy, _floor_z(sx, sy), 0.0, 0.0, math.radians(rz), sc)
        out.extend(st_obs)

    return out


def build(light):
    main_obs = []
    main_obs += _build_cave_shell(light)
    main_obs += _build_floor_and_water()
    main_obs += _build_perimeter_rocks_and_roots()
    main_obs += _build_sunk_houses()
    main_obs += _build_wall_scratches()

    dress_obs = []
    dress_obs += _build_buckets_and_ropes()
    dress_obs += _build_stone_rotis()
    dress_obs += _build_unlit_lamp_rows()
    dress_obs += _build_bedroom_cot()
    dress_obs += _build_extras()

    return [join(main_obs, 'main'), join(dress_obs, 'dress')]
