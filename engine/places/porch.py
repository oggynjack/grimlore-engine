# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
from lib import *
import sys, random, math
from mathutils import Vector, Matrix, Euler, noise
import lib as _lib

sys.modules.setdefault('sets', _lib)
import props_out, props_in

INFO = dict(
    about="Porch of a lonely old man's mud house at the edge of a poor Thar desert village around 1990",
    indoor=False,
    floor=.02,
    front=(0, -6),
    mark={
        'a':      (-.64, -.15, (.64, -.15)),
        'b':      (.64, -.15, (-.64, -.15)),
        'mid':    (0.0, -2.20, (0.0, 1.50)),
        'far':    (-1.80, -8.20, (0.0, 1.00)),
        'door':   (-.10, 2.48, (-.10, -2.0)),
        'sit1':   (-.75, 1.18, (-.20, -3.0)),
        'sit2':   (.55, 1.18, (.10, -3.0)),
        'post':   (-1.62, .62, (.20, 1.20)),
        'lane':   (4.50, -3.10, (0.0, .50)),
        'crowd1': (-2.25, -1.55, (0.0, .30)),
        'crowd2': (-1.25, -3.15, (0.0, .30)),
        'crowd3': (1.45, -2.95, (0.0, .30)),
        'crowd4': (2.35, -1.25, (0.0, .30)),
    },
    wide=[
        ((-2.80, -5.60, 1.48), (.20, .90, 1.05), 34),
        ((3.10, -5.40, 1.45), (-.30, 1.00, 1.05), 35),
        ((-2.60, -3.50, 1.32), (.50, .80, 1.00), 30),
        ((5.40, -3.15, 1.52), (-.20, .90, 1.05), 36),
        ((-.20, -6.40, 1.58), (0.0, .60, 1.05), 38),
        ((1.40, -8.80, 3.10), (0.0, .60, .95), 38),
    ],
    box=None,
    lamps=[(-1.45, 1.08, 1.50)],
    things={'sign': ((-1.06, 2.98, 1.48), .85)},      # close-ups: [insert sign] = the scratched-out name
)


def _place_prop(mod, name, x, y, rz=0.0, s=1.0, z=0.0, *args, **kwargs):
    fn = mod.ALL.get(name) if hasattr(mod, 'ALL') else getattr(mod, name, None)
    if not fn:
        return []
    obs = [q for q in fn(*args, **kwargs) if q]
    if not obs:
        return []
    xf = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Scale(s, 4)
    bpy.context.view_layer.update()
    for q in obs:
        q.matrix_world = xf @ q.matrix_world
    return obs


def _desert_ground(rng):
    """Flat courtyard + lane at z=0.02, transitioning into Thar dunes at 14-60 m."""
    bm = bmesh.new()
    n = 130
    span = 156.0
    verts = {}

    def _lane_blend(x, y):
        if 1.8 <= x <= 18.0:
            dy = abs(y - (-3.10))
            if dy < 2.2:
                return 1.0 - max(0.0, (dy - 1.1) / 1.1)
        return 0.0

    def _height(x, y):
        r = math.hypot(x, y)
        lane_k = _lane_blend(x, y)
        # Keep acting area, porch approach, and lane flat around z=0.02
        if r < 11.0 or lane_k > 0.6:
            return 0.02
        # Smoothly blend from flat village edge to sweeping Thar sand dunes
        r_start = 14.5 if x > 8.0 else 11.5
        d_eff = max(0.0, r - r_start) * (1.0 - 0.85 * lane_k)
        k = max(0.0, min(1.0, d_eff / 26.0))
        k = k * k * (3.0 - 2.0 * k)
        # Wind-sculpted dune ridges behind (+Y) and to the desert side (-X)
        dune_base = noise.noise((x * 0.024 + 1.3, y * 0.032 - 0.8, 3.3))
        ridge = 1.0 - abs(noise.noise((x * 0.019 + 4.1, y * 0.028 + 2.2, 7.1))) * 2.1
        bias = 1.8 if (y > 8.0 or x < -10.0) else 0.7
        h_dune = k * (bias + 3.6 * dune_base + 4.2 * max(0.0, ridge))
        micro = (0.032 * noise.noise((x * 0.45, y * 0.45, 1.4)) +
                 0.012 * noise.noise((x * 1.9, y * 1.9, 2.7))) * max(0.0, min(1.0, (r - 11.0) / 5.0)) * (1.0 - lane_k)
        return 0.02 + h_dune + micro

    warp = lambda t: (abs(t) ** 1.65) * (1.0 if t >= 0 else -1.0) * (span * 0.5)
    for i in range(n + 1):
        gx = warp(i / n * 2.0 - 1.0)
        for j in range(n + 1):
            gy = warp(j / n * 2.0 - 1.0)
            verts[i, j] = bm.verts.new((gx, gy, _height(gx, gy)))

    for i in range(n):
        for j in range(n):
            bm.faces.new((verts[i, j], verts[i + 1, j], verts[i + 1, j + 1], verts[i, j + 1]))

    return [finish(bm, 'desert_ground', pm('sand', .97, .85), .32, True, (0.0, 0.0))]


def _courtyard_earth(rng):
    """Subtle swept mud/clay courtyard patch in front of the porch at z=0.022."""
    bm = bmesh.new()
    nx, ny = 18, 12
    verts = {}
    for i in range(nx + 1):
        u = i / nx
        x = -3.2 + u * 6.4
        for j in range(ny + 1):
            v = j / ny
            y = -2.4 + v * 3.7
            edge = min(u, 1.0 - u, v, 1.0 - v)
            wob = noise.noise((x * 1.4, y * 1.4, 5.2)) * 0.35
            fade = max(0.0, min(1.0, (edge + wob * 0.15) * 4.5))
            z = 0.010 + 0.018 * fade
            verts[i, j] = bm.verts.new((x + wob * 0.12 * (1.0 - fade), y + wob * 0.10 * (1.0 - fade), z))
    uv = bm.loops.layers.uv.verify()
    for i in range(nx):
        for j in range(ny):
            f = bm.faces.new((verts[i, j], verts[i + 1, j], verts[i + 1, j + 1], verts[i, j + 1]))
            for lp in f.loops:
                co = lp.vert.co
                lp[uv].uv = (co.x * 0.45, co.y * 0.45)
    return finish(bm, 'courtyard_earth', pm('mud', .95, .9), 0.0, True, (0.0, 0.0))


def _mud_platform(rng):
    """15 cm raised mud porch platform (top z=0.17 over floor z=0.02) with worn edges."""
    md = pm('mud')
    bm = bmesh.new()
    w, d = 5.90, 1.98
    y0, y1 = 1.15, 1.15 + d
    z0, z1 = 0.0, 0.17
    nx, ny, nz = 24, 10, 2

    def _pt(u, v, w_z):
        x = (u - 0.5) * w
        y = y0 + v * d
        z = z0 + w_z * (z1 - z0)
        # Keep top surface flat around sit1/sit2 and door; soften outer lip & corners
        n_edge = noise.noise((x * 2.1, y * 2.1, 4.4))
        if w_z > 0.5:
            # Slight worn dip near front edge & subtle bevel slump
            edge_dist = min(v * d, (0.5 - abs(u - 0.5)) * w)
            slump = max(0.0, 1.0 - edge_dist / 0.14) ** 2 * 0.014
            z -= slump + max(0.0, 1.0 - edge_dist / 0.35) * n_edge * 0.005
        else:
            x += n_edge * 0.025 * (1.0 - abs(u - 0.5) * 0.2)
            y += noise.noise((x * 2.1, y * 2.1, 9.1)) * 0.025
        # Keep sit1, sit2, door footprint level within 4 mm
        if abs(x - (-0.75)) < 0.35 and abs(y - 1.18) < 0.25 and w_z > 0.5:
            z = 0.17
        elif abs(x - 0.55) < 0.35 and abs(y - 1.18) < 0.25 and w_z > 0.5:
            z = 0.17
        elif abs(x - (-0.10)) < 0.45 and abs(y - 2.48) < 0.45 and w_z > 0.5:
            z = 0.17
        return Vector((x, y, z))

    grid = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            for k in range(nz + 1):
                if i in (0, nx) or j in (0, ny) or k in (0, nz):
                    grid[i, j, k] = bm.verts.new(_pt(i / nx, j / ny, k / nz))

    for i in range(nx):
        for j in range(ny):
            bm.faces.new((grid[i, j, nz], grid[i + 1, j, nz], grid[i + 1, j + 1, nz], grid[i, j + 1, nz]))
            bm.faces.new((grid[i, j, 0], grid[i, j + 1, 0], grid[i + 1, j + 1, 0], grid[i + 1, j, 0]))
    for i in range(nx):
        for k in range(nz):
            bm.faces.new((grid[i, 0, k], grid[i + 1, 0, k], grid[i + 1, 0, k + 1], grid[i, 0, k + 1]))
            bm.faces.new((grid[i, ny, k], grid[i, ny, k + 1], grid[i + 1, ny, k + 1], grid[i + 1, ny, k]))
    for j in range(ny):
        for k in range(nz):
            bm.faces.new((grid[0, j, k], grid[0, j, k + 1], grid[0, j + 1, k + 1], grid[0, j + 1, k]))
            bm.faces.new((grid[nx, j, k], grid[nx, j + 1, k], grid[nx, j + 1, k + 1], grid[nx, j, k + 1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    out = [finish(bm, 'porch_platform', md, .45, True, (0.1, 0.2))]

    # Exposed flaking brick/mud patch along the worn front-right platform step
    m_patch = cm('q_porch_brick', (.42, .25, .17), .95)
    for k, (px, py, sx, sy) in enumerate(((1.82, 1.15, .24, .06), (1.58, 1.15, .16, .05), (-2.12, 1.15, .22, .06))):
        out.append(box('step_patch', (sx, sy, .065), (px, py, .07 + (k % 2) * .02), m_patch, 1.0, .01, .005, 1, (0, 0, rng.uniform(-.08, .08)), True, seed=20 + k))
    return out


def _mud_house(rng):
    """Old man's mud house behind the porch (front wall face at y=3.05)."""
    md = pm('mud')
    wd = pm('wood')
    m_dark = cm('q_porch_dark', (.025, .020, .016), .95)
    m_crack = cm('q_porch_crack', (.14, .10, .07), .96)
    m_stain = cm('q_porch_soot', (.18, .14, .10), .96)
    out = []

    H = 2.75
    # Door opening: x in [-0.57, +0.37] (width 0.94, center -0.10), z in [0.17, 2.17]
    # Window opening: x in [1.30, 1.82], z in [1.18, 1.66]
    y_c = 3.26
    wall_d = 0.42  # front face at y = 3.26 - 0.21 = 3.05
    front_segs = [
        # Left of door: x -3.40 .. -0.57 (w=2.83, cx=-1.985)
        (2.83, -1.985, H, H * 0.5),
        # Above door: x -0.57 .. +0.37, z 2.17 .. H (w=0.94, cx=-0.10, sz=0.58, cz=2.46)
        (0.94, -0.10, H - 2.17, (H + 2.17) * 0.5),
        # Between door and window: x 0.37 .. 1.30 (w=0.93, cx=0.835)
        (0.93, 0.835, H, H * 0.5),
        # Below window: x 1.30 .. 1.82, z 0 .. 1.18 (w=0.52, cx=1.56, sz=1.18, cz=0.59)
        (0.52, 1.56, 1.18, 0.59),
        # Above window: x 1.30 .. 1.82, z 1.66 .. H (w=0.52, cx=1.56, sz=H-1.66, cz=(H+1.66)/2)
        (0.52, 1.56, H - 1.66, (H + 1.66) * 0.5),
        # Right of window: x 1.82 .. 3.40 (w=1.58, cx=2.61)
        (1.58, 2.61, H, H * 0.5),
    ]
    for idx, (sx, cx, sz, cz) in enumerate(front_segs):
        out.append(box('wall', (sx, wall_d, sz), (cx, y_c, cz), md, .42, .02 if sz > 1.5 else .01, .016, 4, seed=10 + idx))

    # Side walls, back wall, mud parapet, and dark interior box
    out.append(box('wall', (.44, 3.80, H), (-3.18, 4.95, H * 0.5), md, .42, .06, .028, 4, seed=21))
    out.append(box('wall', (.44, 3.80, H), (3.18, 4.95, H * 0.5), md, .42, .06, .028, 4, seed=22))
    out.append(box('wall', (6.80, .44, H), (0.0, 6.65, H * 0.5), md, .42, .06, .030, 4, seed=23))
    out.append(box('roof_slab', (6.95, 3.90, .24), (0.0, 4.95, H + .06), md, .40, .06, .022, 4, seed=24))
    # Low weathered mud parapet along roof edges
    for sz, pos in (((6.92, .26, .34), (0.0, 3.16, H + .22)),
                    ((6.92, .26, .32), (0.0, 6.72, H + .20)),
                    ((.26, 3.82, .32), (-3.28, 4.95, H + .20)),
                    ((.26, 3.82, .32), (3.28, 4.95, H + .20))):
        out.append(box('parapet', sz, pos, md, .42, .05, .026, 3, seed=25))

    # Interior dark box behind door and window so there is never an empty void
    out.append(box('dark_back', (4.40, .12, 2.50), (.40, 4.35, 1.35), m_dark, 1.0, 0.0))
    out.append(box('dark_left', (.12, 1.30, 2.50), (-1.40, 3.80, 1.35), m_dark, 1.0, 0.0))
    out.append(box('dark_right', (.12, 1.30, 2.50), (2.40, 3.80, 1.35), m_dark, 1.0, 0.0))
    out.append(box('dark_ceil', (4.40, 1.30, .12), (.40, 3.80, 2.55), m_dark, 1.0, 0.0))

    # Window frame, sill, and crooked wooden bars at x=1.56, y=3.05, z=1.18..1.66
    wx, wy, wz = 1.56, 3.07, 1.42
    out.append(box('win_sill', (.64, .18, .06), (wx, 3.04, 1.15), wd, .8, .012, .003, 1, seed=31))
    out.append(box('win_lintel', (.68, .18, .07), (wx, 3.04, 1.69), wd, .8, .012, .003, 1, seed=32))
    for sx in (-0.27, 0.27):
        out.append(box('win_jamb', (.06, .16, .48), (wx + sx, 3.05, wz), wd, .8, .008, .002, 1, seed=33))
    for bx in (-0.14, 0.0, 0.14):
        out.append(cyl('win_bar', (wx + bx, 3.04, 1.17), (wx + bx + rng.uniform(-.006, .006), 3.04, 1.67), .013, .012, wd, 7, .004, 1, 2))

    # Projecting roof pole ends above mud front wall
    for i in range(10):
        px = -2.95 + i * 0.65 + rng.uniform(-.03, .03)
        out.append(cyl('wall_beam_tip', (px, 2.86, H - .14), (px, 3.25, H - .12), .042, .040, wd, 8, .008, 1, 3))

    # Wall cracks and damp/soot base wear strips on the front mud wall
    for ci, (cx, cz, ang, ln, th) in enumerate((
        (-2.35, 1.72, .22, .68, .014),
        (-2.12, 1.25, -.18, .44, .010),
        (.72, 1.88, .14, .52, .012),
        (2.38, 1.12, -.25, .62, .013),
    )):
        out.append(box(f'wall_crack_{ci}', (th, .016, ln), (cx, 3.042, cz), m_crack, 1.0, .002, .003, 2, (0, ang, 0), False, seed=40 + ci))
    # Darkened base plaster wear above platform (left and right of door opening)
    out.append(box('wall_base_stain_l', (2.36, .025, .28), (-1.76, 3.045, .30), m_stain, 1.0, .005, .008, 3, seed=49))
    out.append(box('wall_base_stain_r', (2.56, .025, .28), (1.67, 3.045, .30), m_stain, 1.0, .005, .008, 3, seed=50))

    return out


def _plate():
    """a plaster plate with a painted name that somebody scratched away; the picture is tex/nameplate.jpg"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.verify(); cx, cy, cz, w, h = -1.06, 3.035, 1.48, .46, .23; nx, nz = 24, 12; V = {}; r = random.Random(4)
    for i in range(nx+1):
        for j in range(nz+1):
            u, v = i/nx, j/nz; e = min(u, 1-u)*w, min(v, 1-v)*h; edge = min(e); k = noise.noise((u*9, v*5, 2))*.006 if edge < .001 else 0
            V[i, j] = bm.verts.new((cx+(u-.5)*w+k, cy-.030+.012*max(0, 1-edge/.012)**2+noise.noise((u*4, v*3, 7))*.002, cz+(v-.5)*h+k))
    for i in range(nx):
        for j in range(nz):
            f = bm.faces.new((V[i, j], V[i+1, j], V[i+1, j+1], V[i, j+1]))
            for l, (a, b) in zip(f.loops, ((i, j), (i+1, j), (i+1, j+1), (i, j+1))): l[uv].uv = (a/nx, b/nz)
    for a, b, q in (((0, 0), (nx, 0), 1), ((nx, 0), (nx, nz), 1), ((nx, nz), (0, nz), 1), ((0, nz), (0, 0), 1)):
        n = max(abs(a[0]-b[0]), abs(a[1]-b[1])); P = [(a[0]+(b[0]-a[0])*s//n, a[1]+(b[1]-a[1])*s//n) for s in range(n+1)]; B = [bm.verts.new((V[c].co.x, cy+.01, V[c].co.z)) for c in P]
        for s in range(n):
            f = bm.faces.new((V[P[s+1]], V[P[s]], B[s], B[s+1]))
            for l in f.loops: l[uv].uv = (.02, .02)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return [finish(bm, 'nameplate', pm('nameplate', .9, 1.2), 0, True)]


def _scratched_nameplate(rng):
    """Painted plaster nameplate beside the door with deep knife scratches and no readable letters."""
    m_plaster = cm('q_porch_plaque', (.74, .69, .57), .90)
    m_border = cm('q_porch_plaqueborder', (.43, .17, .12), .88)
    m_gouge = cm('q_porch_scratchcore', (.22, .16, .12), .96)

    cx, cy, cz = -1.06, 3.035, 1.48
    pw, ph, pt = 0.44, 0.22, 0.022
    nx, nz = 34, 18

    # Chaotic knife-slash paths across the middle band (no letters, just violent gouges)
    slashes = [
        (-0.16, -0.02, 0.15, 0.02, 0.013, 0.014),
        (-0.15, 0.03, 0.16, -0.01, 0.012, 0.013),
        (-0.14, -0.04, 0.06, 0.05, 0.011, 0.011),
        (-0.08, 0.05, 0.14, -0.04, 0.012, 0.012),
        (-0.17, 0.00, 0.17, 0.005, 0.014, 0.016),
        (-0.12, -0.05, -0.02, 0.055, 0.010, 0.010),
        (0.01, -0.055, 0.11, 0.05, 0.010, 0.010),
        (-0.04, -0.04, -0.13, 0.04, 0.009, 0.010),
        (0.04, 0.045, 0.15, -0.03, 0.010, 0.010),
        (-0.11, 0.025, 0.09, 0.03, 0.011, 0.011),
        (-0.10, -0.03, 0.12, -0.025, 0.011, 0.011),
    ]

    def _seg_dist(px, pz, ax, az, bx, bz):
        vx, vz = bx - ax, bz - az
        l2 = vx * vx + vz * vz
        if l2 < 1e-9:
            return math.hypot(px - ax, pz - az)
        t = max(0.0, min(1.0, ((px - ax) * vx + (pz - az) * vz) / l2))
        return math.hypot(px - (ax + t * vx), pz - (az + t * vz))

    bm = bmesh.new()
    front = {}
    back = {}
    gouge_depth = {}
    for i in range(nx + 1):
        u = i / nx - 0.5
        for j in range(nz + 1):
            v = j / nz - 0.5
            lx = u * pw
            lz = v * ph
            # Chipped uneven plaster outer perimeter
            edge_n = noise.noise((lx * 14.0, lz * 14.0, 2.5)) * 0.006
            if abs(u) > 0.42:
                lx += edge_n
            if abs(v) > 0.38:
                lz += edge_n
            # Compute deepest knife slash at (lx, lz)
            gd = 0.0
            ridge = 0.0
            for ax, az, bx, bz, dep, wid in slashes:
                d = _seg_dist(lx, lz, ax, az, bx, bz)
                if d < wid:
                    gd = max(gd, dep * (1.0 - d / wid))
                elif d < wid * 1.8:
                    ridge = max(ridge, 0.0022 * (1.0 - (d - wid) / (wid * 0.8)))
            # Chipped bottom-right corner
            corner_chip = max(0.0, (u - 0.30) * (-v - 0.25)) * 0.25
            dy = gd - ridge + min(0.010, corner_chip) + noise.noise((lx * 18.0, lz * 18.0, 7.3)) * 0.0018
            gouge_depth[i, j] = gd + corner_chip
            front[i, j] = bm.verts.new((cx + lx, cy - pt + dy, cz + lz))
            back[i, j] = bm.verts.new((cx + lx, cy + 0.025, cz + lz))

    for i in range(nx):
        for j in range(nz):
            f_front = bm.faces.new((front[i, j], front[i + 1, j], front[i + 1, j + 1], front[i, j + 1]))
            avg_gd = 0.25 * (gouge_depth[i, j] + gouge_depth[i + 1, j] + gouge_depth[i + 1, j + 1] + gouge_depth[i, j + 1])
            f_front.material_index = 1 if avg_gd > 0.0038 else 0
            bm.faces.new((back[i, j], back[i, j + 1], back[i + 1, j + 1], back[i + 1, j]))
            if j == 0:
                bm.faces.new((back[i, 0], back[i + 1, 0], front[i + 1, 0], front[i, 0]))
            if j == nz - 1:
                bm.faces.new((front[i, nz], front[i + 1, nz], back[i + 1, nz], back[i, nz]))
            if i == 0:
                bm.faces.new((front[0, j], front[0, j + 1], back[0, j + 1], back[0, j]))
            if i == nx - 1:
                bm.faces.new((back[nx, j], back[nx, j + 1], front[nx, j + 1], front[nx, j]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.x * 2.0, lp.vert.co.z * 2.0)
    me = bpy.data.meshes.new('nameplate')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m_plaster)
    me.materials.append(m_gouge)
    ob = bpy.data.objects.new('nameplate', me)
    bpy.context.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = False
    out = [ob]

    # Faded painted border strips around plaque perimeter (broken where scratched)
    for bx, bz, sx, sz in (
        (0.0, 0.088, 0.37, 0.013),
        (0.0, -0.088, 0.32, 0.013),
        (-0.188, 0.0, 0.013, 0.18),
        (0.188, 0.02, 0.013, 0.14),
    ):
        out.append(box('plaque_border', (sx, .005, sz), (cx + bx, cy - pt - .0025, cz + bz), m_border, 1.0, .001, .001, 1, seed=60))

    # Tiny chipped flecks of old paint at the outer edges of the scratch zone (no readable glyph)
    for k in range(7):
        fx = cx + rng.uniform(-0.15, 0.15)
        fz = cz + rng.choice((-0.052, 0.055)) + rng.uniform(-0.008, 0.008)
        out.append(box(f'plaque_fleck_{k}', (rng.uniform(.012, .026), .004, rng.uniform(.008, .016)), (fx, cy - pt - .002, fz), m_border, 1.0, .001, 0, 0, (0, rng.uniform(-.4, .4), 0)))

    return out


def _carved_double_door(rng):
    """Old carved wooden double door (0.94 x 2.00 m) centered at x=-0.10, y=3.05, z=0.17..2.17."""
    wd = pm('wood')
    m_carve = cm('q_porch_carvewood', (.22, .14, .09), .84)
    m_iron = cm('q_porch_iron', (.15, .13, .12), .52, .80)
    out = []
    dx, dy, z0 = -0.10, 3.09, 0.17

    # Heavy doorframe jambs, threshold sill, and carved dentil lintel
    out.append(box('door_sill', (1.10, .46, .055), (dx, 3.24, z0 + .022), wd, .8, .010, .003, 1, seed=71))
    for sx in (-0.52, 0.52):
        out.append(box('door_jamb', (.10, .44, 1.98), (dx + sx, 3.24, z0 + 1.01), wd, .8, .012, .003, 2, seed=72))
    out.append(box('door_lintel', (1.28, .48, .14), (dx, 3.20, z0 + 2.04), wd, .8, .016, .004, 2, seed=73))
    # Carved notched dentils along lintel underside
    for k in range(9):
        lx = dx - 0.44 + k * 0.11
        out.append(box(f'lintel_tooth_{k}', (.055, .06, .045), (lx, 2.98, z0 + 1.955), m_carve, 1.0, .006))

    # Two carved door leaves (slightly weathered tilt on one leaf)
    for s in (-1.0, 1.0):
        lx = dx + s * 0.228
        yaw = 0.018 if s > 0 else -0.008
        parts = []
        # Base leaf plank
        parts.append(box('leaf_plank', (.44, .055, 1.92), (0.0, 0.0, 0.96), wd, .9, .008, .002, 2, seed=75 + int(s)))
        # Raised outer stiles and horizontal cross rails
        for rx in (-0.185, 0.185):
            parts.append(box('leaf_stile', (.065, .022, 1.90), (rx, -.032, 0.96), m_carve, 1.0, .005))
        for rz in (0.08, 0.72, 1.12, 1.84):
            parts.append(box('leaf_rail', (.42, .024, .085), (0.0, -.034, rz), m_carve, 1.0, .005))
        # Carved geometric panels: upper & lower diamond frame + 8-petal geometric rosette
        for pz, rh in ((0.40, 0.24), (1.48, 0.28)):
            # Geometric diamond border strips
            for a in (0.65, -0.65):
                parts.append(box('panel_diag', (.24, .016, .024), (0.0, -.030, pz + rh * 0.35), m_carve, 1.0, .003, 0, 0, (0, a, 0)))
                parts.append(box('panel_diag', (.24, .016, .024), (0.0, -.030, pz - rh * 0.35), m_carve, 1.0, .003, 0, 0, (0, -a, 0)))
            # Central wooden geometric rosette (8 notched petals + hub)
            parts.append(cyl('rosette_hub', (0.0, -.026, pz), (0.0, -.044, pz), .036, .028, m_carve, 8, 0, 1, 1))
            for pk in range(8):
                ang = pk * math.pi * 0.25
                px = math.cos(ang) * 0.068
                pzz = pz + math.sin(ang) * 0.068
                parts.append(box('rosette_petal', (.048, .014, .022), (px, -.032, pzz), m_carve, 1.0, .003, 0, 0, (0, -ang, 0)))
        # Iron studs along cross rails
        for rz in (0.72, 1.12):
            for sx_stud in (-0.12, 0.0, 0.12):
                parts.append(cyl('door_stud', (sx_stud, -.042, rz), (sx_stud, -.054, rz), .012, .006, m_iron, 8, 0, 1, 1))
        # Iron ring pull
        ring = lathe('door_ring', [(.028, -.005), (.035, -.005), (.035, .005), (.028, .005), (.028, -.005)], m_iron, (-s * 0.14, -.056, 0.96), 14)
        ring.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
        parts.append(ring)

        xf = Matrix.Translation((lx, dy, z0 + .05)) @ Matrix.Rotation(yaw, 4, 'Z')
        bpy.context.view_layer.update()
        for q in parts:
            q.matrix_world = xf @ q.matrix_world
        out.extend(parts)

    # Center iron hasp & heavy chain lock across the meeting stile
    out.append(box('door_hasp', (.24, .018, .036), (dx, dy - .052, z0 + 1.00), m_iron, 1.0, .004))
    out.append(box('door_lock', (.036, .018, .048), (dx + .08, dy - .062, z0 + .96), m_iron, 1.0, .005))
    return out


def _porch_posts_and_roof(rng):
    """Four crooked wooden posts supporting a low sagging thatch roof over the platform."""
    wd = pm('wood')
    wv = pm('weave')
    th = pm('thatch')
    out = []

    # 4 crooked wooden posts on the front edge of the platform (z=0.17 .. ~1.98)
    post_specs = [
        (-2.75, 1.28, -0.05, 0.03, 1.94),
        (-1.45, 1.28, 0.04, -0.04, 1.97),
        (1.35, 1.28, -0.03, -0.02, 1.96),
        (2.75, 1.28, 0.06, 0.02, 1.92),
    ]
    post_tops = []
    for idx, (px, py, lx, ly, pz_top) in enumerate(post_specs):
        p0 = (px, py, 0.14)
        p1 = (px + lx, py + ly, pz_top)
        out.append(cyl(f'porch_post_{idx}', p0, p1, .078, .062, wd, 10, .032, 1.0, 9))
        # Natural Y-forked crutch at top of post cradling the eaves beam
        for side in (-1.0, 1.0):
            out.append(cyl(f'post_fork_{idx}', (p1[0], p1[1], p1[2] - .14), (p1[0] + side * .03, p1[1] + side * .09, p1[2] + .10), .045, .028, wd, 7, .015, 1.0, 3))
        # Rope lashing under fork
        lash_pts = [(p1[0] + math.cos(t * 0.8) * 0.072, p1[1] + math.sin(t * 0.8) * 0.072, p1[2] - 0.12 + t * 0.006) for t in range(18)]
        out.append(rope(f'post_lash_{idx}', lash_pts, .010, wv, 6, 45))
        post_tops.append(Vector(p1))

    # Crooked horizontal front eaves beam resting in the 4 post forks (spanning x=-3.18 .. +3.18)
    beam_pts = [Vector((-3.18, 1.28, 1.93))] + post_tops + [Vector((3.18, 1.28, 1.91))]
    for i in range(len(beam_pts) - 1):
        out.append(cyl(f'eaves_beam_{i}', beam_pts[i], beam_pts[i + 1], .062, .058, wd, 9, .022, 1.0, 6))

    # Sloped wooden rafters from mud wall (y=3.12, z=2.44) down past eaves beam (y=1.28, z=1.99) to y=0.90
    n_rafters = 11
    for i in range(n_rafters):
        rx = -2.98 + i * (5.96 / (n_rafters - 1)) + rng.uniform(-.03, .03)
        z_back = 2.44 + rng.uniform(-.02, .02)
        z_eave = 1.91 + rng.uniform(-.02, .02)
        out.append(cyl(f'rafter_{i}', (rx, 3.12, z_back), (rx + rng.uniform(-.02, .02), 0.90, z_eave), .038, .032, wd, 7, .014, 1.0, 5))

    # Cross bamboo/stick purlins across rafters
    for j in range(6):
        t = j / 5.0
        py = 0.96 + t * 2.04
        pz = 1.97 + t * 0.50
        out.append(cyl(f'purlin_{j}', (-3.12, py, pz), (3.12, py, pz - .02), .020, .018, wd, 6, .016, 1.0, 10))

    # Thick ragged thatch roof mesh with sagging bays and uneven wind-blown eaves
    bm = bmesh.new()
    nx, ny = 36, 14
    verts = {}
    for i in range(nx + 1):
        u = i / nx
        x = -3.26 + u * 6.52
        for j in range(ny + 1):
            v = j / ny
            y = 0.78 + v * 2.34
            # Slight sag between rafters and rough organic thatch unevenness
            sag = 0.025 * abs(math.sin(u * math.pi * 10.0)) * (1.0 - v * 0.5)
            z = 1.97 + v * 0.54 - sag + noise.noise((x * 2.2, y * 2.4, 3.1)) * 0.045
            if j == 0:
                y += rng.uniform(-0.08, 0.04)
                z -= 0.03 + rng.uniform(0.0, 0.04)
            elif i in (0, nx):
                x += rng.uniform(-0.05, 0.05)
            verts[i, j] = bm.verts.new((x, y, z))

    uv = bm.loops.layers.uv.verify()
    for i in range(nx):
        for j in range(ny):
            f = bm.faces.new((verts[i, j], verts[i + 1, j], verts[i + 1, j + 1], verts[i, j + 1]))
            for lp, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uv].uv = (a / nx * 3.4, b / ny * 1.2)

    ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    for g in ext['geom']:
        if isinstance(g, bmesh.types.BMVert):
            g.co.z -= 0.12
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    out.append(finish(bm, 'porch_thatch_roof', th, 0.0, True))

    # Wind-anchor stones / sticks resting on top edge of thatch roof
    for sx, sy in ((-2.4, 1.45), (-0.8, 1.55), (0.9, 1.42), (2.5, 1.50)):
        out.append(rock((.22, .18, .10), (sx, sy, 2.16), rng.uniform(0, 3.14), rng.random() * 9.0))

    return out


def _hurricane_lantern(light):
    """Hurricane lantern hanging from the inner-left post (-1.45, 1.28) with flame at (-1.45, 1.08, 1.50)."""
    m_iron = cm('q_porch_lantern_iron', (.14, .12, .11), .55, .75)
    m_brass = cm('q_porch_lantern_brass', (.45, .33, .14), .48, .82)
    m_glow = cm('lampglow', (1.0, .42, .12), .6, 0, 6)
    out = []

    lx, ly, lz_bot = -1.45, 1.08, 1.36  # globe center at lz_bot + 0.14 = 1.50
    # Wooden peg + bent iron hook driven into the inner-left post (-1.45, 1.28)
    out.append(cyl('lantern_peg', (lx, 1.31, 1.72), (lx, 1.07, 1.74), .016, .013, pm('wood'), 7, .003, 1, 2))
    out.append(rope('lantern_hook', [(lx, 1.12, 1.75), (lx, 1.08, 1.74), (lx, 1.08, 1.66)], .0045, m_iron, 6, 0))

    # Lantern tank base (z=0..0.068 local)
    tank = [
        (.002, 0.0), (.072, 0.0), (.078, .009), (.074, .038),
        (.058, .056), (.038, .068), (.040, .078), (.002, .078),
    ]
    out.append(lathe('lantern_tank', tank, m_iron, (lx, ly, lz_bot), 18))
    # Brass filler cap
    out.append(cyl('lantern_cap', (lx + .048, ly - .026, lz_bot + .044), (lx + .056, ly - .031, lz_bot + .060), .009, .009, m_brass, 8, 0, 1, 1))

    # Side air-tubes rising from tank to chimney
    for sx in (-1.0, 1.0):
        pts = [
            (lx + sx * .066, ly, lz_bot + .038),
            (lx + sx * .082, ly, lz_bot + .072),
            (lx + sx * .082, ly, lz_bot + .174),
            (lx + sx * .054, ly, lz_bot + .210),
            (lx + sx * .028, ly, lz_bot + .222),
        ]
        out.append(rope('lantern_tube', pts, .0065, m_iron, 6, 0))

    # Chimney hood & wire guard + bail handle up to hook
    hood = [
        (.002, .202), (.042, .202), (.048, .210), (.030, .222),
        (.026, .248), (.044, .256), (.040, .266), (.018, .278), (.002, .280),
    ]
    out.append(lathe('lantern_hood', hood, m_iron, (lx, ly, lz_bot), 18))
    out.append(lathe('lantern_guard', [(.063, -.003), (.067, -.003), (.067, .003), (.063, .003), (.063, -.003)], m_iron, (lx, ly, lz_bot + .14), 18))
    bail = [(lx + math.cos(math.pi * i / 12.0) * .080, ly, lz_bot + .210 + math.sin(math.pi * i / 12.0) * .090) for i in range(13)]
    out.append(rope('lantern_bail', bail, .0032, m_iron, 5, 0))

    # Glowing glass globe centered at (lx, ly, lz_bot + 0.14) = (-1.45, 1.08, 1.50)
    globe = [
        (.030, .076), (.046, .090), (.058, .128),
        (.056, .168), (.044, .192), (.032, .202),
    ]
    out.append(lathe('lantern_globe', globe, m_glow, (lx, ly, lz_bot), 18))
    return out


def _hanging_bundles(rng):
    """Hanging cloth/jute bundles and dried herb bunches under the porch eaves & beam."""
    wv = pm('weave')
    th = pm('thatch')
    m_cloth1 = cm('q_porch_bundle_cloth', (.52, .44, .34), .92)
    m_cloth2 = cm('q_porch_bundle_red', (.44, .18, .13), .90)
    m_herb = cm('q_porch_herb_dry', (.28, .25, .14), .92)
    out = []

    def _cloth_bundle(cx, cy, z_top, rad, drop, mat, seed):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in bm.verts:
            u = v.co
            # Pinched neck at top, sagging teardrop sack below
            z_norm = (u.z + 1.0) * 0.5  # 0 bottom .. 1 top
            pinch = 0.25 + 0.75 * (1.0 - z_norm ** 2.2)
            pleat = 1.0 + 0.14 * math.sin(math.atan2(u.y, u.x) * 6.0) * z_norm
            co = Vector((
                cx + u.x * rad * pinch * pleat,
                cy + u.y * rad * pinch * pleat,
                z_top - drop * (1.0 - z_norm),
            ))
            co += Vector((
                noise.noise((co.x * 9.0, co.y * 9.0, seed)) * 0.008,
                noise.noise((co.x * 9.0, co.y * 9.0, seed + 3.0)) * 0.008,
                noise.noise((co.x * 9.0, co.y * 9.0, seed + 7.0)) * 0.006,
            ))
            v.co = co
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        res = [finish(bm, 'hang_bundle', mat, 1.4, True, (rng.random(), rng.random()))]
        # Cinched cord & hanger up to beam/rafter
        res.append(rope('bundle_cord', [(cx, cy, z_top - .03), (cx + .01, cy, z_top + .14), (cx - .02, cy + .03, z_top + .24)], .006, wv, 5, 35))
        neck = [(cx + math.cos(t * 1.1) * (rad * .28), cy + math.sin(t * 1.1) * (rad * .28), z_top - .04 + t * .003) for t in range(10)]
        res.append(rope('bundle_tie', neck, .005, wv, 5, 30))
        return res

    # Bundle 1: dusty cloth bundle hanging from left rafter near water stand
    out += _cloth_bundle(-2.05, 2.38, 1.98, 0.13, 0.28, m_cloth1, 1.1)
    # Bundle 2: tied faded red sack hanging inside outer-left post
    out += _cloth_bundle(-2.52, 1.48, 1.72, 0.10, 0.24, m_cloth2, 3.7)
    # Bundle 3: tied dry stalks / grass bundle hanging from right eaves beam
    bx, by, bz = 2.42, 1.42, 1.76
    out.append(rope('stalk_hang', [(bx, by, bz + .04), (bx, by - .02, bz + .22)], .005, wv, 5, 30))
    for k in range(10):
        ang = k * 0.628
        dx, dy = math.cos(ang) * 0.045, math.sin(ang) * 0.045
        out.append(cyl(f'herb_stem_{k}', (bx + dx * .25, by + dy * .25, bz + .05), (bx + dx, by + dy, bz - rng.uniform(.22, .30)), .010, .003, m_herb if k % 2 else th, 5, .006, 1, 3))

    return out


def _walking_stick_and_tools(rng):
    """Old man's walking stick, cotton quilt on cot, iron hoe, sickle, wooden block, mallet, winnowing tray."""
    wd = pm('wood')
    wv = pm('weave')
    ql = pm('quilt')
    m_iron = cm('q_porch_tool_iron', (.19, .17, .16), .58, .78)
    m_stick = cm('q_porch_stick_wood', (.26, .18, .11), .65)
    m_tray = cm('q_porch_soop', (.52, .41, .24), .88)
    out = []

    # 1. Gnarled walking stick leaning against mud wall beside the scratched plaque (x=-0.72, y=2.92, z=0.17)
    sx0, sy0, sz0 = -0.68, 2.86, 0.17
    sx1, sy1, sz1 = -0.78, 3.01, 1.06
    stick_pts = [
        (sx0, sy0, sz0),
        (-0.71, 2.91, 0.48),
        (-0.74, 2.96, 0.78),
        (sx1, sy1, sz1),
        (-0.79, 2.98, 1.13),
        (-0.75, 2.92, 1.15),
        (-0.71, 2.88, 1.11),
    ]
    out.append(rope('walking_stick', stick_pts, .015, m_stick, 8, 5))
    out.append(cyl('stick_ferrule', (sx0, sy0, sz0), (-0.69, 2.875, sz0 + .05), .016, .015, m_iron, 8, 0, 1, 1))

    # 2. Folded patchwork quilt & pillow on the string cot (cot is centered at 1.95, 2.38, 0.17)
    out.append(box('cot_quilt', (.78, .66, .075), (2.42, 2.38, .625), ql, 1.4, .032, .010, 3, (0.02, -0.04, 0.08), True, seed=81))
    out.append(box('cot_pillow', (.32, .52, .11), (1.28, 2.38, .635), cm('q_porch_pillow', (.62, .56, .46), .92), 1.0, .048, .012, 3, (0.0, 0.06, -0.10), True, seed=82))

    # 3. Iron hoe / spade (phawda) leaning against the outer-right post (2.75, 1.28)
    hx0, hy0, hz0 = 2.88, 1.42, 0.17
    hx1, hy1, hz1 = 2.78, 1.33, 1.22
    out.append(cyl('hoe_handle', (hx0, hy0, hz0 + .02), (hx1, hy1, hz1), .018, .016, wd, 8, .012, 1, 5))
    out.append(box('hoe_blade', (.19, .012, .22), (hx0 - .02, hy0 + .06, hz0 + .09), m_iron, 1.0, .004, .002, 1, (-0.52, 0.05, 0.2)))

    # 4. Weathered wooden chopping block + curved iron sickle + wooden mallet near right edge of platform (2.52, 1.62, 0.17)
    bx, by, bz = 2.48, 1.62, 0.17
    out.append(cyl('chop_block', (bx, by, bz), (bx, by, bz + .14), .13, .12, wd, 10, .014, 1, 3))
    # Iron sickle resting on chopping block
    sickle_pts = [(bx + .06, by - .07, bz + .148), (bx + .01, by - .01, bz + .148), (bx - .05, by + .04, bz + .148), (bx - .08, by + .01, bz + .148), (bx - .06, by - .04, bz + .148)]
    out.append(rope('sickle_blade', sickle_pts, .008, m_iron, 5, 0))
    out.append(cyl('sickle_grip', (bx + .06, by - .07, bz + .15), (bx + .12, by - .13, bz + .15), .014, .012, wd, 7, 0, 1, 2))
    # Small wooden mallet lying beside block on platform
    out.append(cyl('mallet_head', (2.18, 1.54, .21), (2.28, 1.59, .21), .036, .034, wd, 8, .003, 1, 2))
    out.append(cyl('mallet_handle', (2.23, 1.565, .20), (2.34, 1.38, .185), .014, .012, wd, 7, .004, 1, 2))

    # 5. Woven winnowing tray (soop) leaning back against the mud wall beside the cot (x=0.94, z=0.17)
    bm_tr = bmesh.new()
    tx, ty, tz = 0.94, 3.02, 0.17
    pts_tr = [(-0.18, -0.09, 0.0), (0.18, -0.09, 0.0), (0.17, 0.0, 0.38), (-0.17, 0.0, 0.38)]
    tvs = [bm_tr.verts.new((tx + x, ty + y, tz + z)) for x, y, z in pts_tr]
    bm_tr.faces.new(tvs)
    ext = bmesh.ops.extrude_face_region(bm_tr, geom=bm_tr.faces[:])
    for g in ext['geom']:
        if isinstance(g, bmesh.types.BMVert):
            g.co.y += 0.014
    bmesh.ops.recalc_face_normals(bm_tr, faces=bm_tr.faces[:])
    out.append(finish(bm_tr, 'winnow_tray', m_tray, 1.2, True, (0.0, 0.0)))
    # Raised rim around 3 sides of winnowing tray
    out.append(rope('winnow_rim', [(tx - .18, ty - .092, tz), (tx - .17, ty - .005, tz + .38), (tx + .17, ty - .005, tz + .38), (tx + .18, ty - .092, tz)], .012, wd, 6, 15))

    return out


def _cold_fireplace_extras(rng):
    """Extra cold ash scatter, hearth stones, and dead charred sticks around the cold chulha."""
    m_ash = cm('q_porch_coldash', (.24, .22, .20), .96)
    m_char = cm('q_porch_charwood', (.05, .045, .04), .96)
    out = []
    fx, fy, fz = -2.78, 0.42, 0.02

    # Scattered grey ash mound under & around front of cold fireplace
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in bm.verts:
        co = Vector((fx + v.co.x * 0.28 + 0.06, fy + v.co.y * 0.26 - 0.08, fz + max(0.0, 0.015 + v.co.z * 0.024)))
        co.z += noise.noise((co.x * 12.0, co.y * 12.0, 4.1)) * 0.004
        v.co = co
    out.append(finish(bm, 'cold_ash_pile', m_ash, 1.2, True, (0.0, 0.0)))

    # Three soot-darkened hearth stones & two dead half-burnt sticks
    for k, (dx, dy, s) in enumerate(((-.28, -.12, .12), (.26, -.08, .11), (.18, .22, .13))):
        out.append(rock((s, s * .8, s * .55), (fx + dx, fy + dy, fz + .01), rng.uniform(0, 3.14), 5.0 + k))
    out.append(cyl('dead_log_1', (fx - .14, fy - .24, fz + .025), (fx + .02, fy - .06, fz + .035), .022, .016, m_char, 7, .005, 1, 3))
    out.append(cyl('dead_log_2', (fx + .16, fy - .28, fz + .022), (fx + .04, fy - .10, fz + .030), .019, .014, pm('wood'), 7, .005, 1, 3))
    return out


def _broken_courtyard_walls(rng):
    """Jagged broken mud courtyard walls on the left edge and lane corner."""
    md = pm('mud')
    m_brick = cm('q_porch_mudbrick', (.38, .24, .16), .95)
    out = []

    def _ruin_segment(x0, y0, x1, y1, h_max, dip_t, seed):
        bm = bmesh.new()
        nx, nz = 16, 5
        a, b = Vector((x0, y0)), Vector((x1, y1))
        d = (b - a)
        nrm = Vector((-d.y, d.x)).normalized()
        F = [[None] * (nz + 1) for _ in range(nx + 1)]
        B = [[None] * (nz + 1) for _ in range(nx + 1)]
        for i in range(nx + 1):
            t = i / nx
            p = a.lerp(b, t)
            dip = 0.65 * math.exp(-((t - dip_t) / 0.16) ** 2)
            h = max(0.24, h_max * (0.45 + 0.55 * math.sin(t * math.pi) ** 0.5 - dip) + noise.noise((t * 4.5, seed, 1.2)) * 0.22)
            for j in range(nz + 1):
                u = j / nz
                z = h * u
                hw = 0.16 * (1.0 - 0.24 * u)
                nf = noise.noise((p.x * 2.4, p.y * 2.4, z * 2.5 + seed)) * 0.025
                nb = noise.noise((p.x * 2.4, p.y * 2.4, z * 2.5 + seed + 6.0)) * 0.025
                F[i][j] = bm.verts.new((p.x - nrm.x * (hw + nf), p.y - nrm.y * (hw + nf), z))
                B[i][j] = bm.verts.new((p.x + nrm.x * (hw + nb), p.y + nrm.y * (hw + nb), z))
        for i in range(nx):
            for j in range(nz):
                bm.faces.new((F[i][j], F[i + 1][j], F[i + 1][j + 1], F[i][j + 1]))
                bm.faces.new((B[i][j], B[i][j + 1], B[i + 1][j + 1], B[i + 1][j]))
            bm.faces.new((F[i][nz], F[i + 1][nz], B[i + 1][nz], B[i][nz]))
            bm.faces.new((B[i][0], B[i + 1][0], F[i + 1][0], F[i][0]))
        for j in range(nz):
            bm.faces.new((B[0][j], B[0][j + 1], F[0][j + 1], F[0][j]))
            bm.faces.new((F[nx][j], F[nx][j + 1], B[nx][j + 1], B[nx][j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        res = [finish(bm, 'broken_mud_wall', md, .45, True, (rng.random(), rng.random()))]
        # Fallen mud-brick chunks and rubble around the collapsed gap
        for k in range(6):
            rt = max(0.08, min(0.92, dip_t + rng.uniform(-0.22, 0.22)))
            rp = a.lerp(b, rt) + nrm * (rng.choice((-1.0, 1.0)) * rng.uniform(0.20, 0.42))
            sz = (rng.uniform(.14, .24), rng.uniform(.10, .18), rng.uniform(.07, .12))
            res.append(box('rubble_brick', sz, (rp.x, rp.y, sz[2] * 0.45), m_brick if k % 2 else md, 1.0, .012, .008, 1, (rng.uniform(-.2, .2), rng.uniform(-.2, .2), rng.uniform(0, 3.14)), True, seed=seed + k))
        return res

    # Main broken courtyard wall along left side (x=-3.75, y=+2.6 .. -2.1)
    out += _ruin_segment(-3.75, 2.75, -3.85, -2.15, 1.25, 0.56, 3.1)
    # Short broken wing wall bordering the mouth of the narrow lane (x=+3.45, y=+1.8 .. -1.4)
    out += _ruin_segment(3.45, 1.95, 3.70, -1.45, 1.10, 0.62, 7.4)
    # Low crumbled lane-side boundary wall along south edge of narrow lane
    out += _ruin_segment(4.20, -4.65, 6.45, -4.75, 0.92, 0.48, 11.2)
    return out


def _lane_and_neighbours(rng):
    """Narrow village lane running east (+X) between two neighbours' mud houses plus far village huts."""
    out = []
    # Neighbour House 1 (north side of narrow lane, facing -Y onto lane)
    out += house(3.7, 3.0, 2.35, (7.20, 0.20, 0.0), rz=-0.16, thatch=True, door=1, seed=101, lamp=True)
    # Neighbour House 2 (south side of narrow lane, facing +Y across lane toward House 1)
    out += house(3.8, 3.1, 2.42, (8.20, -6.20, 0.0), rz=2.98, thatch=False, door=1, seed=102, lamp=True)

    # Distant background village silhouettes down the lane (15-24 m away)
    out += house(3.6, 3.0, 2.30, (14.8, -0.40, 0.0), rz=-0.32, thatch=True, door=1, seed=103, lamp=False)
    out += house(4.0, 3.1, 2.40, (16.5, -6.80, 0.0), rz=2.75, thatch=True, door=1, seed=104, lamp=True)

    # Dried dung cakes (uple) stuck onto Neighbour House 1's sunny mud wall
    out += _place_prop(props_out, 'uple_wall', 7.20, -1.32, rz=-9.0, s=0.95, z=0.12, seed=1)
    # Extra clay water pots and basket beside Neighbour House 1 & House 2 along the lane edge
    out.append(pot('lane_pot_1', (5.45, -1.52, 0.02), 0.95))
    out.append(pot('lane_pot_2', (5.82, -1.46, 0.02), 0.68))
    out += _place_prop(props_out, 'basket', 6.45, -4.45, rz=35.0, s=0.9, z=0.02, seed=4)
    return out


def _far_clearing_ok(x, y):
    """Ensure scattered desert flora/stones stay clear of all spots, porch, lane, and camera lenses."""
    if -4.4 < x < 4.4 and -3.8 < y < 6.8:
        return False
    if 3.2 < x < 12.5 and -4.4 < y < -1.8:
        return False
    for sx, sy, _ in INFO['mark'].values():
        if math.hypot(x - sx, y - sy) < 1.35:
            return False
    for pos, _, _ in INFO['wide']:
        if math.hypot(x - pos[0], y - pos[1]) < 1.80:
            return False
    return True


def build(light):
    rng = random.Random(1990)
    main_obs = []
    dress_obs = []

    # Create 'lampglow' early so neighbour houses and the porch lantern share it cleanly
    cm('lampglow', (1.0, .42, .12), .6, 0, 6)

    # 1. Ground, swept courtyard earth, 15 cm mud platform, house, scratched nameplate, carved double door, porch & roof
    main_obs += _desert_ground(rng)
    main_obs.append(_courtyard_earth(rng))
    main_obs += _mud_platform(rng)
    main_obs += _mud_house(rng)
    main_obs += _plate()
    main_obs += _carved_double_door(rng)
    main_obs += _porch_posts_and_roof(rng)
    main_obs += _broken_courtyard_walls(rng)
    main_obs += _lane_and_neighbours(rng)

    # 2. Porch & courtyard dressing: lantern, string cot, water pots, bundles, walking stick, cold fireplace, tools
    dress_obs += _hurricane_lantern(light)
    dress_obs += _place_prop(props_out, 'charpai_out', 1.95, 2.38, rz=0.0, s=1.0, z=0.17)
    dress_obs += _place_prop(props_in, 'matka_stand', -2.30, 2.48, rz=16.0, s=1.0, z=0.17)
    dress_obs.append(pot('porch_pot_1', (-2.48, 1.82, 0.17), 0.92))
    dress_obs.append(pot('porch_pot_2', (-2.12, 1.96, 0.17), 0.68))
    dress_obs.append(pot('ground_pot_3', (-3.22, 1.38, 0.02), 1.02))
    dress_obs += _hanging_bundles(rng)
    dress_obs += _walking_stick_and_tools(rng)
    dress_obs += _place_prop(props_in, 'chulha', -2.78, 0.42, rz=-28.0, s=1.0, z=0.02, lit=False)
    dress_obs += _cold_fireplace_extras(rng)
    dress_obs += _place_prop(props_out, 'firewood', -3.32, 1.95, rz=82.0, s=0.85, z=0.02, seed=5)
    dress_obs += _place_prop(props_out, 'broom', 2.10, 1.45, rz=75.0, s=0.95, z=0.17)
    dress_obs += _place_prop(props_out, 'basket', -1.88, 2.68, rz=12.0, s=0.88, z=0.17, seed=9)

    # 3. Thorn fences, dead trees, distant khejri trees & haystack silhouettes
    dress_obs += fence((-3.85, -2.15), (-5.85, -4.60), 11)
    dress_obs += fence((-5.85, -4.60), (-9.20, -5.30), 12)
    dress_obs += fence((-3.65, 2.90), (-7.40, 4.90), 13)
    dress_obs += fence((3.55, 2.10), (5.55, 1.55), 14)
    dress_obs += fence((6.45, -4.75), (9.80, -4.55), 15)

    dress_obs += _place_prop(props_out, 'dead_tree', -5.45, 1.15, rz=38.0, s=1.05, z=0.02, seed=1)
    dress_obs += _place_prop(props_out, 'dead_tree', 3.40, -10.80, rz=-25.0, s=1.10, z=0.02, seed=2)

    # Distant background silhouettes (14 to 28 m away)
    dress_obs += _place_prop(props_out, 'khejri', -14.5, 9.5, rz=20.0, s=1.25, z=0.25, seed=1)
    dress_obs += _place_prop(props_out, 'khejri', 13.5, 10.2, rz=110.0, s=1.30, z=0.20, seed=2)
    dress_obs += _place_prop(props_out, 'khejri', -16.0, -11.5, rz=210.0, s=1.20, z=0.25, seed=3)
    dress_obs += _place_prop(props_out, 'khejri', 18.5, -13.5, rz=55.0, s=1.35, z=0.30, seed=4)
    dress_obs += _place_prop(props_out, 'haystack', 13.2, 3.8, rz=0.0, s=0.95, z=0.05, seed=3)
    dress_obs += _place_prop(props_out, 'wall_ruin', -11.5, -2.5, rz=65.0, s=1.0, z=0.02, seed=4)

    # 4. Sparse Thar desert scrub (thorn bushes along fences, aak, dry grass, stones)
    for idx, (tx, ty) in enumerate(((-4.65, -3.35), (-6.85, -4.85), (-4.70, 3.65), (4.65, 1.80), (7.60, -4.60))):
        dress_obs += _place_prop(props_out, 'thorn', tx, ty, rz=rng.uniform(0, 360), s=rng.uniform(.8, 1.1), z=0.02, seed=20 + idx)

    for i in range(42):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        dist = rng.uniform(4.2, 16.5)
        px = math.cos(ang) * dist
        py = math.sin(ang) * dist - 1.5
        if not _far_clearing_ok(px, py):
            continue
        kind = rng.choice(('grass', 'grass', 'grass', 'aak', 'stones'))
        dress_obs += _place_prop(props_out, kind, px, py, rz=rng.uniform(0, 360), s=rng.uniform(.75, 1.15), z=0.02, seed=100 + i)

    # Update warm lamp emission for the requested time of day
    m = M.get('lampglow')
    if m:
        b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        on = light in ('dusk', 'night', 'dawn')
        b.inputs['Base Color'].default_value = (.30, .16, .07, 1) if on else (.05, .035, .025, 1)
        b.inputs['Emission Color'].default_value = (1.0, .42, .12, 1)
        b.inputs['Emission Strength'].default_value = {'dusk': 3.5, 'night': 7.0, 'dawn': 1.5}.get(light, 0)

    return [join(main_obs, 'main'), join(dress_obs, 'dress')]
