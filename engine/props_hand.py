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


def _xform(obs, mat):
    for ob in obs:
        ob.matrix_world = mat @ Matrix.LocRotScale(ob.location, ob.rotation_euler, ob.scale)
    return obs


def _lathe_wob(name, prof, m, loc=(0, 0, 0), seg=20, wob=0.0, seed=0, rot=(0, 0, 0), uvs=1.0, smooth=True):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    R = []
    for i, (r, z) in enumerate(prof):
        row = []
        for k in range(seg):
            a = 2.0 * math.pi * k / seg
            ca, sa = math.cos(a), math.sin(a)
            rr = r
            zz = z
            if wob and r > 0.004:
                rr = max(0.002, r + noise.noise((ca * 3.2, sa * 3.2, z * 24.0 + seed)) * wob)
                zz = z + noise.noise((ca * 3.2, sa * 3.2, z * 24.0 + seed + 7.1)) * (wob * 0.45)
            row.append(bm.verts.new((ca * rr, sa * rr, zz)))
        R.append(row)
    for i in range(len(prof) - 1):
        for k in range(seg):
            kn = (k + 1) % seg
            f = bm.faces.new((R[i][k], R[i][kn], R[i + 1][kn], R[i + 1][k]))
            for l, (a_idx, b_idx) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                l[uv].uv = (a_idx / seg * 2.0 * uvs, b_idx / max(1, len(prof) - 1) * uvs)
    ob = finish(bm, name, m, 0, smooth)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def _ring_torus(name, center, r_maj, r_min, m, seg_maj=20, seg_min=8, axis='Y', wob=0.0, seed=0):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    if axis == 'X':
        u_dir, v_dir, ax_dir = Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))
    elif axis == 'Y':
        u_dir, v_dir, ax_dir = Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0))
    else:
        u_dir, v_dir, ax_dir = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    c = Vector(center)
    R = []
    for i in range(seg_maj):
        a = 2.0 * math.pi * i / seg_maj
        rad = u_dir * math.cos(a) + v_dir * math.sin(a)
        rm = r_maj + (noise.noise((rad.x * 5.0, rad.y * 5.0, rad.z * 5.0 + seed)) * wob if wob else 0.0)
        row = []
        for k in range(seg_min):
            b = 2.0 * math.pi * k / seg_min
            p = c + rad * (rm + r_min * math.cos(b)) + ax_dir * (r_min * math.sin(b))
            row.append(bm.verts.new(p))
        R.append(row)
    for i in range(seg_maj):
        inext = (i + 1) % seg_maj
        for k in range(seg_min):
            knext = (k + 1) % seg_min
            f = bm.faces.new((R[i][k], R[inext][k], R[inext][knext], R[i][knext]))
            for l, (aa, bb) in zip(f.loops, ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))):
                l[uv].uv = (aa / seg_maj * 3.0, bb / seg_min)
    return finish(bm, name, m, 0, True)


def _ico(name, rad, scale, loc, m, sub=1, wob=0.0, seed=0, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=rad)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    if wob:
        _wobble(bm, wob, 22.0, seed)
    ob = finish(bm, name, m, 2.0, True)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


# ---------------------------------------------------------------------------
# HELD IN ONE HAND (origin at palm grip, front -y, up +z)
# ---------------------------------------------------------------------------

def lota():
    """Brass water vessel 12 cm tall, slightly hand-beaten and used."""
    m_brass = cm('h_lota_brass', (0.70, 0.52, 0.19), 0.32, 0.88)
    m_rim = cm('h_lota_tarnish', (0.48, 0.35, 0.14), 0.48, 0.82)
    prof = [
        (0.001, -0.062),
        (0.025, -0.062),
        (0.036, -0.053),
        (0.050, -0.030),
        (0.052, -0.005),
        (0.039, 0.020),
        (0.030, 0.036),
        (0.042, 0.056),
        (0.040, 0.058),
        (0.035, 0.055),
        (0.026, 0.036),
        (0.036, 0.018),
        (0.046, -0.010),
        (0.032, -0.048),
        (0.001, -0.052),
    ]
    pot_ob = _lathe_wob('h_lota', prof, m_brass, (0.0, 0.0, 0.0), seg=24, wob=0.0008, seed=1.3)
    band_prof = [
        (0.030, 0.034),
        (0.0315, 0.036),
        (0.0305, 0.039),
        (0.029, 0.037),
        (0.030, 0.034),
    ]
    neck_band = _lathe_wob('h_lota_band', band_prof, m_rim, (0.0, 0.0, 0.0), seg=24, wob=0.0004, seed=2.1)
    return [pot_ob, neck_band]


def cup():
    """Small hand-thrown clay cup (kulhad), ~8 cm tall."""
    m_clay = pm('clay', 0.84)
    prof = [
        (0.001, -0.038),
        (0.020, -0.038),
        (0.022, -0.029),
        (0.025, -0.012),
        (0.028, 0.006),
        (0.030, 0.024),
        (0.033, 0.041),
        (0.031, 0.042),
        (0.028, 0.039),
        (0.025, 0.015),
        (0.021, -0.015),
        (0.017, -0.031),
        (0.001, -0.033),
    ]
    ob = _lathe_wob('h_cup', prof, m_clay, (0.0, 0.0, 0.0), seg=22, wob=0.0007, seed=3.7)
    return [ob]


def doll():
    """Old rag doll 24 cm tall with stitched mouth and one button eye missing."""
    out = []
    m_skin = cm('h_doll_skin', (0.72, 0.61, 0.48), 0.92)
    m_dress = cm('h_doll_dress', (0.48, 0.17, 0.15), 0.90)
    m_hair = cm('h_doll_hair', (0.11, 0.08, 0.07), 0.94)
    m_btn = cm('h_doll_btn', (0.09, 0.07, 0.06), 0.42)
    m_thread = cm('h_doll_thread', (0.16, 0.12, 0.10), 0.90)

    # Head (z ~ 0.056..0.124)
    out.append(_ico('h_doll_head', 0.031, (0.98, 0.90, 1.10), (0.0, 0.0, 0.090), m_skin, sub=2, wob=0.0016, seed=4.1))

    # Stuffed torso + faded dress skirt (z ~ -0.040..0.058)
    dress_prof = [
        (0.001, -0.040),
        (0.038, -0.040),
        (0.032, -0.012),
        (0.024, 0.022),
        (0.022, 0.048),
        (0.013, 0.058),
        (0.001, 0.058),
    ]
    out.append(_lathe_wob('h_doll_dress', dress_prof, m_dress, (0.0, 0.0, 0.0), seg=14, wob=0.0015, seed=5.2))

    # Floppy stuffed arms
    for sx in (-1.0, 1.0):
        out.append(cyl('h_doll_arm', (sx * 0.022, 0.0, 0.044), (sx * 0.048, -0.010, -0.016), 0.010, 0.0085, m_skin, seg=8, wob=0.0012, rings=4))
        out.append(cyl('h_doll_sleeve', (sx * 0.020, 0.0, 0.045), (sx * 0.034, -0.005, 0.016), 0.0125, 0.013, m_dress, seg=8, wob=0.0008, rings=2))

    # Floppy stuffed legs & stitched feet down to z = -0.115
    for sx, dy in ((-1.0, -0.004), (1.0, 0.003)):
        out.append(cyl('h_doll_leg', (sx * 0.016, 0.0, -0.034), (sx * 0.020, dy, -0.104), 0.012, 0.0095, m_skin, seg=8, wob=0.0014, rings=4))
        out.append(box('h_doll_foot', (0.018, 0.028, 0.014), (sx * 0.020, dy - 0.007, -0.108), m_skin, 1.0, 0.004, 0.001, 0, (0.0, 0.0, sx * 0.12)))

    # Yarn hair tufts on top & sides
    hair_strands = [
        [(0.0, 0.0, 0.123), (-0.016, -0.008, 0.120), (-0.033, -0.004, 0.098), (-0.036, 0.004, 0.070)],
        [(0.0, 0.0, 0.123), (0.016, -0.008, 0.120), (0.033, -0.004, 0.098), (0.036, 0.004, 0.070)],
        [(0.0, 0.008, 0.123), (-0.018, 0.014, 0.116), (-0.032, 0.016, 0.088), (-0.032, 0.018, 0.064)],
        [(0.0, 0.008, 0.123), (0.018, 0.014, 0.116), (0.032, 0.016, 0.088), (0.032, 0.018, 0.064)],
        [(-0.006, -0.016, 0.120), (-0.014, -0.024, 0.110), (-0.024, -0.022, 0.096)],
        [(0.006, -0.016, 0.120), (0.014, -0.024, 0.110), (0.024, -0.022, 0.096)],
    ]
    for i, pts in enumerate(hair_strands):
        out.append(rope(f'h_doll_hair_{i}', pts, 0.0038, m_hair, seg=5, twist=40))

    # Left eye: intact dark button + thread stitch
    out.append(cyl('h_doll_eye_btn', (-0.011, -0.027, 0.094), (-0.012, -0.0315, 0.094), 0.0052, 0.0052, m_btn, seg=10, wob=0.0, rings=1))
    out.append(cyl('h_doll_eye_th1', (-0.013, -0.032, 0.092), (-0.010, -0.032, 0.096), 0.0008, 0.0008, m_thread, seg=4, wob=0.0, rings=1))

    # Right eye: missing button, only loose X thread stitches
    out.append(cyl('h_doll_miss_1', (0.008, -0.0285, 0.091), (0.015, -0.0285, 0.097), 0.0009, 0.0009, m_thread, seg=4, wob=0.0, rings=1))
    out.append(cyl('h_doll_miss_2', (0.008, -0.0285, 0.097), (0.015, -0.0285, 0.091), 0.0009, 0.0009, m_thread, seg=4, wob=0.0, rings=1))

    # Stitched mouth (slightly crooked smile + cross-stitches)
    mouth_pts = [(-0.011, -0.0275, 0.075), (-0.004, -0.0290, 0.073), (0.004, -0.0290, 0.0735), (0.011, -0.0270, 0.076)]
    out.append(rope('h_doll_mouth', mouth_pts, 0.0009, m_thread, seg=4, twist=0))
    for tx, tz in ((-0.007, 0.0735), (0.0, 0.0732), (0.007, 0.0745)):
        out.append(cyl('h_doll_stitch', (tx, -0.0295, tz - 0.003), (tx + 0.0006, -0.0295, tz + 0.003), 0.0007, 0.0007, m_thread, seg=4, wob=0.0, rings=1))

    return out


def photo():
    """Framed family photo 16 x 12 cm, plain soft faces, one figure scratched out."""
    out = []
    m_wood = pm('wood')
    m_back = cm('h_photo_back', (0.32, 0.26, 0.20), 0.90)
    m_paper = cm('h_photo_paper', (0.76, 0.69, 0.54), 0.86)
    m_fig1 = cm('h_photo_fig1', (0.38, 0.30, 0.22), 0.88)
    m_fig2 = cm('h_photo_fig2', (0.46, 0.36, 0.27), 0.88)
    m_face = cm('h_photo_face', (0.62, 0.52, 0.41), 0.86)
    m_scr = cm('h_photo_scratch', (0.86, 0.82, 0.74), 0.94)
    m_gouge = cm('h_photo_gouge', (0.16, 0.13, 0.10), 0.92)

    w, h = 0.16, 0.12
    cz = 0.052  # palm grips bottom frame rail around z=0
    rw = 0.013
    out.append(box('h_photo_top', (w, 0.014, rw), (0.0, 0.0, cz + h / 2 - rw / 2), m_wood, 2.0, 0.002))
    out.append(box('h_photo_bot', (w, 0.014, rw), (0.0, 0.0, cz - h / 2 + rw / 2), m_wood, 2.0, 0.002))
    out.append(box('h_photo_l', (rw, 0.014, h - 2 * rw), (-w / 2 + rw / 2, 0.0, cz), m_wood, 2.0, 0.002))
    out.append(box('h_photo_r', (rw, 0.014, h - 2 * rw), (w / 2 - rw / 2, 0.0, cz), m_wood, 2.0, 0.002))

    # Backing board & folded rear stand tab
    out.append(box('h_photo_back', (w - 0.014, 0.004, h - 0.014), (0.0, 0.004, cz), m_back, 1.0, 0.001))
    out.append(box('h_photo_prop', (0.036, 0.003, 0.068), (0.0, 0.012, cz - 0.010), m_back, 1.0, 0.001, 0.0, 0, (-0.18, 0.0, 0.0)))

    # Sepia photo paper sheet
    out.append(box('h_photo_sheet', (w - 0.024, 0.002, h - 0.024), (0.0, -0.001, cz), m_paper, 1.0, 0.0))

    # Three simple family figures (soft plain shapes, no facial features)
    figs = [
        (-0.036, 0.024, 0.044, 0.0095, 0.0115, cz - 0.024, cz + 0.010, m_fig1),
        (0.002, 0.026, 0.050, 0.0100, 0.0120, cz - 0.021, cz + 0.017, m_fig2),
        (0.038, 0.020, 0.034, 0.0080, 0.0095, cz - 0.029, cz - 0.003, m_fig1),
    ]
    for idx, (fx, tw, th, hrx, hrz, tz, hz, fm) in enumerate(figs):
        out.append(box(f'h_photo_body_{idx}', (tw, 0.0012, th), (fx, -0.0022, tz), fm, 1.0, 0.003))
        out.append(_ico(f'h_photo_head_{idx}', 1.0, (hrx, 0.0010, hrz), (fx, -0.0024, hz), m_face, sub=1))

    # Scratched-out middle figure (rough white paper tears + dark ink/nail gouges)
    cx_s, cz_s = 0.002, cz + 0.004
    scratches = [
        ((-0.014, -0.0033, cz_s - 0.016), (0.016, -0.0033, cz_s + 0.024), 0.0024, m_scr),
        ((-0.015, -0.0034, cz_s + 0.022), (0.015, -0.0034, cz_s - 0.018), 0.0022, m_scr),
        ((-0.012, -0.0035, cz_s + 0.004), (0.014, -0.0035, cz_s + 0.010), 0.0020, m_scr),
        ((-0.010, -0.0037, cz_s - 0.010), (0.012, -0.0037, cz_s + 0.018), 0.0011, m_gouge),
        ((-0.011, -0.0037, cz_s + 0.016), (0.011, -0.0037, cz_s - 0.012), 0.0011, m_gouge),
    ]
    for p0, p1, r, sm in scratches:
        out.append(cyl('h_photo_scratch', p0, p1, r, r * 0.8, sm, seg=5, wob=0.0005, rings=3))

    return out


def letter():
    """Folded yellow paper with ink lines, origin at lower palm grip."""
    out = []
    m_paper = cm('h_letter_paper', (0.84, 0.76, 0.48), 0.90)
    m_ink = cm('h_letter_ink', (0.12, 0.14, 0.26), 0.84)

    # Folded sheet built from two clean monotonic-Z panels meeting at the bottom crease
    w = 0.125
    thick = 0.0009
    nx = 6
    panels = [
        ('h_letter_sheet', [(0.000, -0.012), (-0.001, 0.020), (-0.002, 0.052), (-0.008, 0.082), (-0.016, 0.112)]),
        ('h_letter_flap', [(0.0015, -0.011), (0.006, 0.015), (0.012, 0.044)]),
    ]
    for nm, sec in panels:
        bm = bmesh.new()
        F, B = {}, {}
        ny = len(sec) - 1
        for i in range(nx + 1):
            u = i / nx - 0.5
            x = u * w
            for j, (yy, zz) in enumerate(sec):
                curl = 0.003 * (u ** 2) * (j / max(1, ny))
                wob_y = noise.noise((x * 18.0, zz * 18.0, 2.3)) * 0.0012
                F[i, j] = bm.verts.new((x, yy - curl + wob_y, zz))
                B[i, j] = bm.verts.new((x, yy - curl + wob_y + thick, zz))
        for i in range(nx):
            for j in range(ny):
                bm.faces.new((F[i, j], F[i + 1, j], F[i + 1, j + 1], F[i, j + 1]))
                bm.faces.new((B[i, j], B[i, j + 1], B[i + 1, j + 1], B[i + 1, j]))
                if j == 0:
                    bm.faces.new((B[i, 0], B[i + 1, 0], F[i + 1, 0], F[i, 0]))
                if j == ny - 1:
                    bm.faces.new((F[i, ny], F[i + 1, ny], B[i + 1, ny], B[i, ny]))
                if i == 0:
                    bm.faces.new((F[0, j], F[0, j + 1], B[0, j + 1], B[0, j]))
                if i == nx - 1:
                    bm.faces.new((B[nx, j], B[nx, j + 1], F[nx, j + 1], F[nx, j]))
        out.append(finish(bm, nm, m_paper, 2.0, True))

    # Handwritten wavy ink lines on the visible -y face
    line_specs = [
        (0.098, -0.048, 0.042, -0.0128),
        (0.086, -0.048, 0.046, -0.0096),
        (0.074, -0.048, 0.032, -0.0068),
        (0.042, -0.048, 0.045, -0.0024),
        (0.030, -0.048, 0.040, -0.0020),
        (0.016, 0.006, 0.046, -0.0016),
    ]
    for idx, (lz, x0, x1, ly) in enumerate(line_specs):
        pts = []
        for s in range(6):
            t = s / 5.0
            px = x0 + (x1 - x0) * t
            curl = 0.003 * ((px / w) ** 2) * ((lz + 0.012) / 0.124)
            pz = lz + math.sin(s * 2.1 + idx) * 0.0008
            pts.append((px, ly - curl - 0.0008, pz))
        out.append(rope(f'h_letter_ink_{idx}', pts, 0.0008, m_ink, seg=4, twist=0))

    return out


def key():
    """Big old forged iron key, 12 cm long, bow at palm, tip to -y."""
    out = []
    m_iron = cm('h_key_iron', (0.18, 0.15, 0.13), 0.56, 0.80)

    # Oval forged bow around (0, 0.003, 0)
    bm = bmesh.new()
    seg_m, seg_t = 18, 8
    R = []
    for i in range(seg_m):
        a = 2.0 * math.pi * i / seg_m
        ca, sa = math.cos(a), math.sin(a)
        cx, cy = ca * 0.018, 0.003 + sa * 0.015
        nx_v = Vector((ca, sa, 0.0)).normalized()
        row = []
        for k in range(seg_t):
            b = 2.0 * math.pi * k / seg_t
            p = Vector((cx, cy, 0.0)) + nx_v * (0.0032 * math.cos(b)) + Vector((0.0, 0.0, 0.0026 * math.sin(b)))
            row.append(bm.verts.new(p))
        R.append(row)
    for i in range(seg_m):
        inext = (i + 1) % seg_m
        for k in range(seg_t):
            kn = (k + 1) % seg_t
            bm.faces.new((R[i][k], R[inext][k], R[inext][kn], R[i][kn]))
    _wobble(bm, 0.0003, 40.0, 8.1)
    out.append(finish(bm, 'h_key_bow', m_iron, 2.0, True))

    # Collar + tapered shaft toward -y (y = -0.012..-0.102, total ~12 cm)
    out.append(cyl('h_key_collar', (0.0, -0.012, 0.0), (0.0, -0.022, 0.0), 0.0062, 0.0052, m_iron, seg=10, wob=0.0003, rings=2))
    out.append(cyl('h_key_shaft', (0.0, -0.020, 0.0), (0.0, -0.098, 0.0), 0.0044, 0.0038, m_iron, seg=10, wob=0.0003, rings=4))
    out.append(cyl('h_key_tip', (0.0, -0.098, 0.0), (0.0, -0.103, 0.0), 0.0038, 0.0020, m_iron, seg=8, wob=0.0, rings=1))

    # Warded bit hanging down (-z) near tip
    out.append(box('h_key_bit_main', (0.0036, 0.018, 0.016), (0.0, -0.088, -0.009), m_iron, 2.0, 0.0007))
    out.append(box('h_key_bit_tooth1', (0.0038, 0.005, 0.006), (0.0, -0.082, -0.019), m_iron, 2.0, 0.0006))
    out.append(box('h_key_bit_tooth2', (0.0038, 0.005, 0.006), (0.0, -0.094, -0.019), m_iron, 2.0, 0.0006))

    return out


def book():
    """Worn school notebook, palm gripping left spine edge at (0,0,0), cover to -y."""
    out = []
    m_cov = cm('h_book_cover', (0.20, 0.30, 0.44), 0.84)
    m_spine = cm('h_book_spine', (0.11, 0.10, 0.10), 0.90)
    m_pages = cm('h_book_pages', (0.82, 0.78, 0.65), 0.92)
    m_lbl = cm('h_book_label', (0.88, 0.85, 0.76), 0.88)
    m_ink = cm('h_book_ink', (0.16, 0.18, 0.28), 0.85)

    bw, bh, bt = 0.145, 0.200, 0.015

    # Worn cardboard covers (front & back) with slight dog-eared outer corners
    for sy, nm in ((-1.0, 'h_book_cov_f'), (1.0, 'h_book_cov_b')):
        bm = bmesh.new()
        nx, nz = 4, 5
        F, B = {}, {}
        for i in range(nx + 1):
            u = i / nx
            x = u * bw
            for j in range(nz + 1):
                v = j / nz - 0.5
                z = v * bh
                dog = 0.004 * sy * max(0.0, u - 0.75) * max(0.0, abs(v) - 0.32) * 20.0
                warp = 0.0015 * math.sin(u * 3.0) * math.cos(v * 2.5)
                y0 = sy * (bt / 2.0) + dog + warp
                y1 = y0 + sy * 0.0018
                va, vb = (y1, y0) if sy < 0 else (y0, y1)
                F[i, j] = bm.verts.new((x, va, z))
                B[i, j] = bm.verts.new((x, vb, z))
        for i in range(nx):
            for j in range(nz):
                bm.faces.new((F[i, j], F[i + 1, j], F[i + 1, j + 1], F[i, j + 1]))
                bm.faces.new((B[i, j], B[i, j + 1], B[i + 1, j + 1], B[i + 1, j]))
                if j == 0:
                    bm.faces.new((B[i, 0], B[i + 1, 0], F[i + 1, 0], F[i, 0]))
                if j == nz - 1:
                    bm.faces.new((F[i, nz], F[i + 1, nz], B[i + 1, nz], B[i, nz]))
                if i == 0:
                    bm.faces.new((F[0, j], F[0, j + 1], B[0, j + 1], B[0, j]))
                if i == nx - 1:
                    bm.faces.new((B[nx, j], B[nx, j + 1], F[nx, j + 1], F[nx, j]))
        out.append(finish(bm, nm, m_cov, 1.5, True))

    # Yellowed paper block inside
    out.append(box('h_book_pages', (bw - 0.006, bt - 0.001, bh - 0.006), (bw / 2.0 - 0.001, 0.0, 0.0), m_pages, 2.0, 0.0015, 0.0005, 1, seed=9))

    # Cloth tape spine binding wrapping left edge (x ~ 0)
    out.append(box('h_book_spine', (0.022, bt + 0.0045, bh + 0.001), (0.008, 0.0, 0.0), m_spine, 2.0, 0.003))

    # White paper name label on front cover (-y) + 2 ruled lines
    out.append(box('h_book_label', (0.068, 0.0012, 0.036), (0.080, -bt / 2.0 - 0.0022, 0.036), m_lbl, 1.0, 0.0004))
    out.append(box('h_book_lbl_l1', (0.052, 0.0008, 0.0014), (0.080, -bt / 2.0 - 0.0029, 0.042), m_ink, 1.0, 0.0))
    out.append(box('h_book_lbl_l2', (0.044, 0.0008, 0.0014), (0.076, -bt / 2.0 - 0.0029, 0.031), m_ink, 1.0, 0.0))

    return out


def torch(on=True):
    """Steel hand torch 18 cm, beam end looks to -y, glass emission 20 if on."""
    out = []
    m_steel = cm('h_torch_steel', (0.55, 0.56, 0.58), 0.34, 0.88)
    m_dark = cm('h_torch_switch', (0.08, 0.08, 0.08), 0.72)
    m_glass = (
        cm('h_torch_glass_on', (1.0, 0.94, 0.78), 0.12, 0.0, 20.0)
        if on else cm('h_torch_glass_off', (0.68, 0.74, 0.78), 0.16, 0.0, 0.0)
    )

    # Lathe along +Z rotated (+pi/2, 0, 0) so +Z maps to -Y
    # Tail cap at z=-0.080 (y=+0.080), head rim at z=+0.100 (y=-0.100)
    prof = [
        (0.001, -0.080),
        (0.017, -0.080),
        (0.019, -0.075),
        (0.019, -0.068),
        (0.017, -0.065),
        (0.017, 0.035),
        (0.020, 0.042),
        (0.027, 0.062),
        (0.029, 0.098),
        (0.026, 0.100),
        (0.024, 0.096),
        (0.022, 0.088),
        (0.009, 0.068),
        (0.001, 0.068),
    ]
    out.append(_lathe_wob('h_torch_body', prof, m_steel, (0.0, 0.0, 0.0), seg=24, wob=0.0002, seed=11.0, rot=(math.pi / 2.0, 0.0, 0.0)))

    # Grip knurling bands on barrel
    for gy in (-0.018, 0.002, 0.022, 0.042):
        out.append(_ring_torus('h_torch_ring', (0.0, gy, 0.0), 0.0172, 0.0012, m_dark, seg_maj=18, seg_min=6, axis='Y'))

    # Top thumb switch (+z)
    out.append(box('h_torch_switch_base', (0.011, 0.024, 0.005), (0.0, -0.032, 0.018), m_dark, 1.0, 0.0015))
    out.append(box('h_torch_switch_btn', (0.007, 0.010, 0.005), (0.0, -0.035 if on else -0.028, 0.0215), m_steel, 1.0, 0.001))

    # Front glass lens facing -y
    lens_prof = [
        (0.001, -0.002),
        (0.0235, -0.001),
        (0.0235, 0.002),
        (0.001, 0.003),
    ]
    out.append(_lathe_wob('h_torch_lens', lens_prof, m_glass, (0.0, -0.092, 0.0), seg=20, wob=0.0, rot=(math.pi / 2.0, 0.0, 0.0)))

    return out


def phone():
    """Cheap smartphone 15 cm tall, front screen facing -y with faint glow emission 2."""
    out = []
    m_body = cm('h_phone_body', (0.12, 0.12, 0.14), 0.48, 0.15)
    m_bezel = cm('h_phone_bezel', (0.03, 0.03, 0.035), 0.18, 0.05)
    m_screen = cm('h_phone_screen', (0.52, 0.66, 0.86), 0.14, 0.0, 2.0)
    m_cam = cm('h_phone_cam', (0.04, 0.04, 0.05), 0.15, 0.60)

    cz = 0.010  # palm grips slightly below center (phone spans z = -0.065..+0.085)
    out.append(box('h_phone_case', (0.073, 0.009, 0.150), (0.0, 0.0, cz), m_body, 1.0, 0.0035))
    out.append(box('h_phone_bezel', (0.069, 0.0016, 0.144), (0.0, -0.0044, cz), m_bezel, 1.0, 0.002))
    out.append(box('h_phone_screen', (0.062, 0.0008, 0.126), (0.0, -0.0052, cz + 0.002), m_screen, 1.0, 0.0))

    # Earpiece slot & side buttons
    out.append(box('h_phone_ear', (0.012, 0.0008, 0.002), (0.0, -0.0053, cz + 0.069), m_cam, 1.0, 0.0004))
    out.append(box('h_phone_vol', (0.0025, 0.002, 0.018), (0.0365, 0.0, cz + 0.025), m_body, 1.0, 0.0006))
    out.append(box('h_phone_pwr', (0.0025, 0.002, 0.010), (0.0365, 0.0, cz + 0.002), m_body, 1.0, 0.0006))

    # Cheap plastic rear camera bump (+y)
    out.append(box('h_phone_cam_bump', (0.018, 0.0025, 0.030), (-0.018, 0.005, cz + 0.048), m_cam, 1.0, 0.001))

    return out


def knife():
    """Worn kitchen knife, handle at palm (0,0,0), blade pointing -y, edge -z."""
    out = []
    m_wood = pm('wood')
    m_steel = cm('h_knife_steel', (0.62, 0.63, 0.64), 0.30, 0.90)
    m_rivet = cm('h_knife_rivet', (0.68, 0.56, 0.28), 0.36, 0.85)

    # Riveted wooden handle (y = -0.052..+0.056)
    out.append(box('h_knife_handle', (0.017, 0.108, 0.023), (0.0, 0.002, 0.0), m_wood, 2.0, 0.004, 0.0005, 1, seed=14))
    for ry in (-0.030, 0.004, 0.036):
        out.append(cyl('h_knife_rivet', (-0.009, ry, 0.0), (0.009, ry, 0.0), 0.0022, 0.0022, m_rivet, seg=8, wob=0.0, rings=1))

    # Steel bolster collar
    out.append(box('h_knife_bolster', (0.012, 0.012, 0.024), (0.0, -0.054, -0.001), m_steel, 1.0, 0.002))

    # Tapered steel blade (y = -0.058..-0.195), spine (+z) thicker than sharp edge (-z)
    bm = bmesh.new()
    # Profile slices along Y: (y, z_top, z_bot, half_thick_top)
    slices = [
        (-0.058, 0.012, -0.020, 0.0013),
        (-0.100, 0.012, -0.019, 0.0012),
        (-0.145, 0.011, -0.014, 0.0010),
        (-0.178, 0.010, -0.004, 0.0007),
        (-0.196, 0.009, 0.007, 0.0003),
    ]
    rings = []
    for yy, zt, zb, ht in slices:
        v_tl = bm.verts.new((-ht, yy, zt))
        v_tr = bm.verts.new((ht, yy, zt))
        v_br = bm.verts.new((0.00025, yy, zb))
        v_bl = bm.verts.new((-0.00025, yy, zb))
        rings.append((v_tl, v_tr, v_br, v_bl))
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        bm.faces.new((a[0], b[0], b[1], a[1]))  # top spine (+Z)
        bm.faces.new((a[1], b[1], b[2], a[2]))  # right bevel (+X)
        bm.faces.new((a[2], b[2], b[3], a[3]))  # cutting edge (-Z)
        bm.faces.new((a[3], b[3], b[0], a[0]))  # left bevel (-X)
    bm.faces.new((rings[0][0], rings[0][1], rings[0][2], rings[0][3]))
    bm.faces.new((rings[-1][3], rings[-1][2], rings[-1][1], rings[-1][0]))
    out.append(finish(bm, 'h_knife_blade', m_steel, 1.5, False))

    return out


def mirror():
    """Small hand mirror with a cracked glass face, front to -y."""
    out = []
    m_wood = pm('wood')
    m_glass = cm('h_mirror_glass', (0.85, 0.88, 0.90), 0.04, 0.96)
    m_crack = cm('h_mirror_crack', (0.06, 0.06, 0.07), 0.25, 0.20)

    # Turned wooden handle (z = -0.055..0.052)
    h_prof = [
        (0.001, -0.055),
        (0.009, -0.052),
        (0.012, -0.030),
        (0.010, 0.005),
        (0.012, 0.035),
        (0.009, 0.055),
        (0.001, 0.056),
    ]
    out.append(_lathe_wob('h_mirror_handle', h_prof, m_wood, (0.0, 0.0, 0.0), seg=14, wob=0.0004, seed=17.0))

    # Oval wooden frame centered at z = 0.112
    cz = 0.112
    bm_fr = bmesh.new()
    seg_m, seg_t = 22, 8
    R = []
    for i in range(seg_m):
        a = 2.0 * math.pi * i / seg_m
        ca, sa = math.cos(a), math.sin(a)
        cx, cz_i = ca * 0.048, cz + sa * 0.058
        rad = Vector((ca, 0.0, sa)).normalized()
        row = []
        for k in range(seg_t):
            b = 2.0 * math.pi * k / seg_t
            p = Vector((cx, 0.0, cz_i)) + rad * (0.007 * math.cos(b)) + Vector((0.0, 0.006 * math.sin(b), 0.0))
            row.append(bm_fr.verts.new(p))
        R.append(row)
    for i in range(seg_m):
        inext = (i + 1) % seg_m
        for k in range(seg_t):
            kn = (k + 1) % seg_t
            bm_fr.faces.new((R[i][k], R[inext][k], R[inext][kn], R[i][kn]))
    out.append(finish(bm_fr, 'h_mirror_frame', m_wood, 2.0, True))

    # Oval wooden backing plate built directly in XZ plane (y = 0.001..0.005)
    bm_bk = bmesh.new()
    seg_bk = 20
    vf_b = [bm_bk.verts.new((math.cos(2.0 * math.pi * k / seg_bk) * 0.047, 0.001, cz + math.sin(2.0 * math.pi * k / seg_bk) * 0.057)) for k in range(seg_bk)]
    vb_b = [bm_bk.verts.new((math.cos(2.0 * math.pi * k / seg_bk) * 0.047, 0.005, cz + math.sin(2.0 * math.pi * k / seg_bk) * 0.057)) for k in range(seg_bk)]
    bm_bk.faces.new(vf_b)
    bm_bk.faces.new(vb_b[::-1])
    for k in range(seg_bk):
        kn = (k + 1) % seg_bk
        bm_bk.faces.new((vf_b[k], vb_b[k], vb_b[kn], vf_b[kn]))
    out.append(finish(bm_bk, 'h_mirror_back', m_wood, 2.0, True))

    # Cracked mirror glass split into 3 slightly tilted shards around impact point (0.022, cz+0.025)
    ix, iz = 0.022, cz + 0.025
    shards = [
        (0.0, 0.02, -0.01, [(-0.043, cz - 0.042), (0.005, cz - 0.053), (0.042, cz - 0.025), (ix, iz), (-0.036, cz + 0.028)]),
        (0.025, -0.015, 0.02, [(ix, iz), (0.042, cz - 0.025), (0.044, cz + 0.018), (0.026, cz + 0.048)]),
        (-0.022, 0.015, -0.015, [(-0.036, cz + 0.028), (ix, iz), (0.026, cz + 0.048), (-0.008, cz + 0.053), (-0.034, cz + 0.040)]),
    ]
    for idx, (rx, rz, dy_off, poly) in enumerate(shards):
        bm_g = bmesh.new()
        yf = -0.0028 + dy_off * 0.03
        yb = 0.0005
        vf = [bm_g.verts.new((px, yf + (px - ix) * rx + (pz - iz) * rz, pz)) for px, pz in poly]
        vb = [bm_g.verts.new((px, yb, pz)) for px, pz in poly]
        bm_g.faces.new(vf)
        bm_g.faces.new(vb[::-1])
        n = len(poly)
        for i in range(n):
            inext = (i + 1) % n
            bm_g.faces.new((vf[i], vb[i], vb[inext], vf[inext]))
        out.append(finish(bm_g, f'h_mirror_shard_{idx}', m_glass, 1.0, False))

    # Crisp dark crack lines along the shard seams
    for p0, p1 in [((ix, -0.0033, iz), (-0.036, -0.0033, cz + 0.028)),
                   ((ix, -0.0033, iz), (0.042, -0.0033, cz - 0.025)),
                   ((ix, -0.0033, iz), (0.026, -0.0033, cz + 0.048))]:
        out.append(cyl('h_mirror_crack', p0, p1, 0.0008, 0.0006, m_crack, seg=4, wob=0.0003, rings=3))

    return out


def bell():
    """Small brass handbell, handle at palm (0,0,0), bell flaring downward."""
    out = []
    m_brass = cm('h_bell_brass', (0.74, 0.56, 0.21), 0.28, 0.90)
    m_clap = cm('h_bell_clapper', (0.36, 0.28, 0.14), 0.45, 0.84)

    prof = [
        (0.001, -0.068),
        (0.015, -0.068),
        (0.028, -0.088),
        (0.036, -0.094),
        (0.038, -0.095),
        (0.039, -0.091),
        (0.031, -0.072),
        (0.026, -0.048),
        (0.018, -0.032),
        (0.008, -0.024),
        (0.011, -0.018),
        (0.009, 0.0),
        (0.012, 0.028),
        (0.009, 0.046),
        (0.012, 0.054),
        (0.006, 0.060),
        (0.001, 0.062),
    ]
    out.append(_lathe_wob('h_bell_body', prof, m_brass, (0.0, 0.0, 0.0), seg=22, wob=0.0003, seed=19.0))
    out.append(cyl('h_bell_rod', (0.0, 0.0, -0.042), (0.0, 0.0, -0.090), 0.0018, 0.0018, m_clap, seg=6, wob=0.0, rings=1))
    out.append(_ico('h_bell_ball', 0.0055, (1.0, 1.0, 1.0), (0.0, 0.0, -0.092), m_clap, sub=1))

    return out


def matchbox():
    """Partially open cardboard matchbox with striker strip and matchsticks peeking out."""
    out = []
    m_slv = cm('h_match_sleeve', (0.78, 0.66, 0.22), 0.85)
    m_lbl = cm('h_match_label', (0.68, 0.15, 0.10), 0.82)
    m_strk = cm('h_match_striker', (0.22, 0.11, 0.09), 0.94)
    m_tray = cm('h_match_tray', (0.58, 0.46, 0.30), 0.90)
    m_stick = cm('h_match_wood', (0.76, 0.65, 0.46), 0.86)
    m_head = cm('h_match_head', (0.48, 0.10, 0.08), 0.78)

    w, d, h = 0.036, 0.016, 0.052
    # Outer open sleeve (4 walls)
    out.append(box('h_match_front', (w, 0.0015, h), (0.0, -d / 2.0, 0.0), m_slv, 2.0, 0.0005))
    out.append(box('h_match_back', (w, 0.0015, h), (0.0, d / 2.0, 0.0), m_slv, 2.0, 0.0005))
    out.append(box('h_match_l', (0.0015, d, h), (-w / 2.0, 0.0, 0.0), m_slv, 2.0, 0.0005))
    out.append(box('h_match_r', (0.0015, d, h), (w / 2.0, 0.0, 0.0), m_slv, 2.0, 0.0005))

    # Label block on -y & rough striker strip on +x
    out.append(box('h_match_lbl', (w * 0.74, 0.0008, h * 0.74), (0.0, -d / 2.0 - 0.0009, 0.0), m_lbl, 1.0, 0.0003))
    out.append(box('h_match_striker', (0.0008, d * 0.78, h * 0.90), (w / 2.0 + 0.0008, 0.0, 0.0), m_strk, 1.0, 0.0002))

    # Inner tray pushed up by 1.3 cm along +z
    tz = 0.013
    out.append(box('h_match_tray_b', (w - 0.004, d - 0.004, 0.002), (0.0, 0.0, tz - h / 2.0 + 0.002), m_tray, 2.0, 0.0004))
    out.append(box('h_match_tray_f', (w - 0.004, 0.0014, h - 0.004), (0.0, -(d - 0.005) / 2.0, tz), m_tray, 2.0, 0.0004))
    out.append(box('h_match_tray_k', (w - 0.004, 0.0014, h - 0.004), (0.0, (d - 0.005) / 2.0, tz), m_tray, 2.0, 0.0004))
    out.append(box('h_match_tray_l', (0.0014, d - 0.004, h - 0.004), (-(w - 0.005) / 2.0, 0.0, tz), m_tray, 2.0, 0.0004))
    out.append(box('h_match_tray_r', (0.0014, d - 0.004, h - 0.004), ((w - 0.005) / 2.0, 0.0, tz), m_tray, 2.0, 0.0004))

    # 5 matchsticks peeking out of the top
    for i, (mx, my, mz, tilt) in enumerate(((-0.009, -0.001, 0.025, 0.04), (-0.003, 0.001, 0.029, -0.02), (0.003, -0.002, 0.026, 0.03), (0.009, 0.001, 0.028, -0.05), (0.000, 0.003, 0.023, 0.01))):
        out.append(box(f'h_match_stick_{i}', (0.0022, 0.0022, 0.040), (mx, my, mz), m_stick, 1.0, 0.0003, 0.0, 0, (0.0, tilt, 0.0)))
        out.append(_ico(f'h_match_head_{i}', 0.0020, (0.9, 0.9, 1.3), (mx + math.sin(tilt) * 0.020, my, mz + 0.020), m_head, sub=1))

    return out


def candle(lit=True):
    """Dripping wax candle ~16 cm tall, flame emission 25 if lit."""
    out = []
    m_wax = cm('h_candle_wax', (0.86, 0.81, 0.68), 0.46)
    m_wick = cm('h_candle_wick', (0.06, 0.05, 0.04), 0.95)

    prof = [
        (0.001, -0.075),
        (0.0145, -0.075),
        (0.0142, -0.020),
        (0.0138, 0.040),
        (0.0140, 0.072),
        (0.0125, 0.076),
        (0.0095, 0.071),
        (0.0040, 0.068),
        (0.001, 0.068),
    ]
    out.append(_lathe_wob('h_candle_body', prof, m_wax, (0.0, 0.0, 0.0), seg=18, wob=0.0005, seed=21.0))

    # Frozen wax drip trails down the side
    drips = [
        [(-0.011, -0.008, 0.073), (-0.0125, -0.009, 0.056), (-0.0122, -0.0085, 0.036)],
        [(0.006, -0.0125, 0.072), (0.0065, -0.0135, 0.048), (0.0062, -0.0132, 0.022)],
        [(0.010, 0.009, 0.073), (0.011, 0.0095, 0.058)],
    ]
    for i, pts in enumerate(drips):
        out.append(rope(f'h_candle_drip_{i}', pts, 0.0022, m_wax, seg=5, twist=0))

    # Charred curved wick
    out.append(rope('h_candle_wick', [(0.0, 0.0, 0.068), (0.001, -0.001, 0.077), (0.002, -0.002, 0.084)], 0.0013, m_wick, seg=5, twist=20))

    if lit:
        m_flame = cm('h_candle_flame', (1.0, 0.52, 0.12), 0.85, 0.0, 25.0)
        f_prof = [
            (0.0008, 0.0),
            (0.0048, 0.005),
            (0.0062, 0.012),
            (0.0040, 0.022),
            (0.0016, 0.030),
            (0.0006, 0.035),
        ]
        out.append(_lathe_wob('h_candle_flame', f_prof, m_flame, (0.002, -0.002, 0.082), seg=10, wob=0.0))

    return out


def mask():
    """Old painted wooden face mask 22 cm tall, calm expression, real empty eye holes."""
    out = []
    m_wood = cm('h_mask_wood', (0.36, 0.21, 0.12), 0.78)
    m_red = cm('h_mask_red', (0.62, 0.14, 0.10), 0.84)
    m_cream = cm('h_mask_cream', (0.80, 0.74, 0.60), 0.86)

    # Curved wooden shell (12 x 14 grid) with real open eye holes at (i=2..4, j=8..10) & (i=8..10, j=8..10)
    bm = bmesh.new()
    nx, nz = 12, 14
    thick = 0.009
    F, B = {}, {}
    hole_quads = {(2, 8), (3, 8), (2, 9), (3, 9), (8, 8), (9, 8), (8, 9), (9, 9)}

    for i in range(nx + 1):
        u = i / nx * 2.0 - 1.0  # -1..1
        for j in range(nz + 1):
            v = j / nz * 2.0 - 1.0  # -1..1
            # Oval silhouette tapering slightly toward chin (v < 0)
            w_scale = 0.074 * math.sqrt(max(0.12, 1.0 - 0.72 * (v ** 2))) * (0.86 + 0.14 * (v + 1.0) * 0.5)
            x = u * w_scale
            z = v * 0.110
            # Curve back toward +y at sides & top/bottom
            curve_y = 0.032 * (u ** 2) + 0.016 * (v ** 2) - 0.028
            # Gentle brow & cheek relief
            brow = -0.005 * math.exp(-((v - 0.36) / 0.14) ** 2) * (1.0 - 0.4 * (u ** 2))
            cheek = -0.004 * math.exp(-((v + 0.05) / 0.25) ** 2) * math.exp(-((abs(u) - 0.45) / 0.25) ** 2)
            yf = curve_y + brow + cheek
            yb = yf + thick
            F[i, j] = bm.verts.new((x, yf, z))
            B[i, j] = bm.verts.new((x, yb, z))

    for i in range(nx):
        for j in range(nz):
            if (i, j) in hole_quads:
                continue
            bm.faces.new((F[i, j], F[i + 1, j], F[i + 1, j + 1], F[i, j + 1]))
            bm.faces.new((B[i, j], B[i, j + 1], B[i + 1, j + 1], B[i + 1, j]))
            if j == 0 or (i, j - 1) in hole_quads:
                bm.faces.new((B[i, j], B[i + 1, j], F[i + 1, j], F[i, j]))
            if j == nz - 1 or (i, j + 1) in hole_quads:
                bm.faces.new((F[i, j + 1], F[i + 1, j + 1], B[i + 1, j + 1], B[i, j + 1]))
            if i == 0 or (i - 1, j) in hole_quads:
                bm.faces.new((F[i, j], F[i, j + 1], B[i, j + 1], B[i, j]))
            if i == nx - 1 or (i + 1, j) in hole_quads:
                bm.faces.new((B[i + 1, j], B[i + 1, j + 1], F[i + 1, j + 1], F[i + 1, j]))

    _wobble(bm, 0.0008, 20.0, 23.4)
    out.append(finish(bm, 'h_mask_shell', m_wood, 1.5, True))

    # Calm wooden nose bridge & calm closed lips
    out.append(box('h_mask_nose', (0.015, 0.014, 0.044), (0.0, -0.029, 0.008), m_wood, 1.5, 0.005, 0.0004, 0, (-0.16, 0.0, 0.0)))
    out.append(box('h_mask_lip_u', (0.028, 0.007, 0.006), (0.0, -0.028, -0.042), m_red, 1.0, 0.0025))
    out.append(box('h_mask_lip_l', (0.024, 0.006, 0.005), (0.0, -0.026, -0.048), m_red, 1.0, 0.0022))

    # Forehead red tikka & painted folk cheek stripes
    out.append(box('h_mask_tikka', (0.008, 0.003, 0.022), (0.0, -0.028, 0.056), m_red, 1.0, 0.001))
    for sx in (-1.0, 1.0):
        out.append(box('h_mask_stripe', (0.016, 0.003, 0.005), (sx * 0.040, -0.021, -0.018), m_cream, 1.0, 0.001, 0.0, 0, (0.0, sx * 0.25, -sx * 0.35)))

    return out


def toy_horse():
    """Small hand-carved wooden horse with 4 wheels, head looking toward -y."""
    out = []
    m_wood = cm('h_toy_wood', (0.64, 0.45, 0.26), 0.76)
    m_paint = cm('h_toy_paint', (0.64, 0.16, 0.12), 0.80)
    m_wheel = cm('h_toy_wheel', (0.28, 0.17, 0.10), 0.82)

    # Carved body, arched neck, head facing -y, ears, tail
    out.append(box('h_toy_body', (0.036, 0.108, 0.042), (0.0, 0.004, 0.0), m_wood, 2.0, 0.006))
    out.append(box('h_toy_neck', (0.026, 0.032, 0.062), (0.0, -0.042, 0.036), m_wood, 2.0, 0.005, 0.0, 0, (0.38, 0.0, 0.0)))
    out.append(box('h_toy_head', (0.024, 0.048, 0.024), (0.0, -0.064, 0.064), m_wood, 2.0, 0.005, 0.0, 0, (0.32, 0.0, 0.0)))
    for sx in (-1.0, 1.0):
        out.append(box('h_toy_ear', (0.006, 0.008, 0.014), (sx * 0.008, -0.052, 0.082), m_wood, 2.0, 0.002))
    out.append(box('h_toy_tail', (0.010, 0.028, 0.014), (0.0, 0.064, 0.002), m_paint, 2.0, 0.003, 0.0, 0, (-0.55, 0.0, 0.0)))

    # Painted saddle blanket
    out.append(box('h_toy_saddle', (0.040, 0.044, 0.022), (0.0, 0.006, 0.014), m_paint, 2.0, 0.003))

    # 4 legs down to wooden wheel base plank
    for sx in (-0.012, 0.012):
        for sy in (-0.038, 0.042):
            out.append(cyl('h_toy_leg', (sx, sy, -0.014), (sx, sy, -0.040), 0.0065, 0.0055, m_wood, seg=7, wob=0.0003, rings=2))
    out.append(box('h_toy_base', (0.052, 0.126, 0.009), (0.0, 0.002, -0.043), m_paint, 2.0, 0.002))

    # 2 axles & 4 wooden disc wheels touching z = -0.062
    for ay in (-0.042, 0.044):
        out.append(cyl('h_toy_axle', (-0.038, ay, -0.044), (0.038, ay, -0.044), 0.003, 0.003, m_wheel, seg=6, wob=0.0, rings=1))
        for sx in (-1.0, 1.0):
            out.append(cyl('h_toy_wheel', (sx * 0.031, ay, -0.044), (sx * 0.038, ay, -0.044), 0.018, 0.018, m_wheel, seg=14, wob=0.0004, rings=1))

    return out


# ---------------------------------------------------------------------------
# STANDING ON THE FLOOR (origin at floor centre z=0, front -y)
# ---------------------------------------------------------------------------

def chair():
    """Old wooden chair, seat top exactly 0.45 m."""
    out = []
    wd = pm('wood')
    seat_thick = 0.026
    seat_cz = 0.45 - seat_thick / 2.0  # top surface exactly at z = 0.450

    # 3-plank worn wooden seat (top strictly flat at 0.450)
    for sy in (-0.130, 0.0, 0.130):
        out.append(box('h_chair_plank', (0.42, 0.126, seat_thick), (0.0, sy, seat_cz), wd, 1.2, 0.004, 0.0, 0))

    # Front legs (z = 0..0.432) & tall back posts (z = 0..0.90)
    for sx in (-1.0, 1.0):
        out.append(cyl('h_chair_leg_f', (sx * 0.185, -0.175, 0.0), (sx * 0.175, -0.165, 0.432), 0.022, 0.020, wd, seg=8, wob=0.003, rings=4))
        out.append(cyl('h_chair_leg_b', (sx * 0.185, 0.185, 0.0), (sx * 0.175, 0.165, 0.440), 0.022, 0.021, wd, seg=8, wob=0.003, rings=4))
        out.append(cyl('h_chair_post_b', (sx * 0.175, 0.165, 0.435), (sx * 0.180, 0.215, 0.900), 0.021, 0.017, wd, seg=8, wob=0.003, rings=5))

    # Apron rails & lower stretchers
    for sy in (-0.165, 0.165):
        out.append(box('h_chair_apron_fb', (0.35, 0.024, 0.045), (0.0, sy, 0.405), wd, 1.2, 0.004))
    for sx in (-0.175, 0.175):
        out.append(box('h_chair_apron_lr', (0.024, 0.33, 0.045), (sx, 0.0, 0.405), wd, 1.2, 0.004))
        out.append(cyl('h_chair_str_lr', (sx, -0.170, 0.15), (sx, 0.172, 0.15), 0.013, 0.013, wd, seg=7, wob=0.002, rings=3))
    out.append(cyl('h_chair_str_f', (-0.18, -0.170, 0.18), (0.18, -0.170, 0.18), 0.013, 0.013, wd, seg=7, wob=0.002, rings=3))
    out.append(cyl('h_chair_str_b', (-0.18, 0.175, 0.12), (0.18, 0.175, 0.12), 0.013, 0.013, wd, seg=7, wob=0.002, rings=3))

    # 2 worn backrest slats
    out.append(box('h_chair_slat1', (0.36, 0.018, 0.068), (0.0, 0.205, 0.81), wd, 1.2, 0.004, 0.002, 1, (-0.11, 0.0, 0.0), seed=3))
    out.append(box('h_chair_slat2', (0.36, 0.018, 0.056), (0.0, 0.188, 0.65), wd, 1.2, 0.004, 0.002, 1, (-0.11, 0.0, 0.0), seed=5))

    return out


def stool():
    """Old wooden stool, ~0.40 m tall, splayed legs and plank top."""
    out = []
    wd = pm('wood')
    h = 0.40
    # 2 worn top planks
    for sy in (-0.082, 0.082):
        out.append(box('h_stool_top', (0.34, 0.160, 0.026), (0.0, sy, h - 0.013), wd, 1.2, 0.005, 0.0015, 1, seed=7))

    # 4 splayed legs + apron rails + stretchers
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            out.append(cyl('h_stool_leg', (sx * 0.145, sy * 0.145, 0.0), (sx * 0.125, sy * 0.125, h - 0.020), 0.020, 0.018, wd, seg=8, wob=0.003, rings=4))
    for sy in (-0.125, 0.125):
        out.append(box('h_stool_ap_x', (0.25, 0.022, 0.042), (0.0, sy, h - 0.045), wd, 1.2, 0.003))
        out.append(cyl('h_stool_str_x', (-0.138, sy * 1.1, 0.13), (0.138, sy * 1.1, 0.13), 0.012, 0.012, wd, seg=7, wob=0.002, rings=2))
    for sx in (-0.125, 0.125):
        out.append(box('h_stool_ap_y', (0.022, 0.25, 0.042), (sx, 0.0, h - 0.045), wd, 1.2, 0.003))
        out.append(cyl('h_stool_str_y', (sx * 1.1, -0.138, 0.15), (sx * 1.1, 0.138, 0.15), 0.012, 0.012, wd, seg=7, wob=0.002, rings=2))

    return out


def table():
    """Old wooden table, 0.75 m high, with small front drawer."""
    out = []
    wd = pm('wood')
    m_knob = cm('h_table_knob', (0.22, 0.14, 0.08), 0.70)

    top_t = 0.028
    top_cz = 0.75 - top_t / 2.0  # top strictly at 0.750
    w, d = 1.10, 0.68

    # 3 beveled top planks
    for sy in (-0.226, 0.0, 0.226):
        out.append(box('h_table_plank', (w, 0.222, top_t), (0.0, sy, top_cz), wd, 0.9, 0.004, 0.0, 0))

    # 4 sturdy legs (z = 0..0.725)
    lx, ly = 0.47, 0.27
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            out.append(cyl('h_table_leg', (sx * lx, sy * ly, 0.0), (sx * lx, sy * ly, 0.726), 0.028, 0.025, wd, seg=8, wob=0.003, rings=5))

    # Apron frame + drawer face on -y + lower stretchers
    out.append(box('h_table_ap_back', (lx * 2.0, 0.024, 0.095), (0.0, ly, 0.675), wd, 0.9, 0.003))
    out.append(box('h_table_ap_fl', (0.28, 0.024, 0.095), (-0.33, -ly, 0.675), wd, 0.9, 0.003))
    out.append(box('h_table_ap_fr', (0.28, 0.024, 0.095), (0.33, -ly, 0.675), wd, 0.9, 0.003))
    out.append(box('h_table_drawer', (0.36, 0.026, 0.088), (0.0, -ly - 0.006, 0.675), wd, 1.0, 0.004))
    out.append(cyl('h_table_knob', (0.0, -ly - 0.018, 0.675), (0.0, -ly - 0.036, 0.675), 0.008, 0.013, m_knob, seg=10, wob=0.0, rings=2))
    for sx in (-1.0, 1.0):
        out.append(box('h_table_ap_side', (0.024, ly * 2.0, 0.095), (sx * lx, 0.0, 0.675), wd, 0.9, 0.003))
        out.append(cyl('h_table_str_y', (sx * lx, -ly, 0.16), (sx * lx, ly, 0.16), 0.016, 0.016, wd, seg=7, wob=0.002, rings=3))
    out.append(cyl('h_table_str_x', (-lx, 0.0, 0.16), (lx, 0.0, 0.16), 0.016, 0.016, wd, seg=7, wob=0.002, rings=4))

    return out


def cradle():
    """Wooden swinging cradle 0.8 m wide, standing on z=0, front -y."""
    out = []
    wd = pm('wood')
    m_blue = pm('bluewood')
    m_iron = cm('h_cradle_iron', (0.16, 0.14, 0.13), 0.52, 0.78)
    m_cloth = cm('h_cradle_cloth', (0.76, 0.70, 0.56), 0.92)

    # Two A-frame end stands at x = +/- 0.39 (total span ~0.82 m)
    for sx in (-1.0, 1.0):
        ex = sx * 0.39
        out.append(box('h_cradle_skid', (0.042, 0.52, 0.036), (ex, 0.0, 0.018), wd, 1.0, 0.005))
        out.append(cyl('h_cradle_a_f', (ex, -0.21, 0.030), (ex, 0.0, 0.77), 0.020, 0.017, wd, seg=8, wob=0.002, rings=5))
        out.append(cyl('h_cradle_a_b', (ex, 0.21, 0.030), (ex, 0.0, 0.77), 0.020, 0.017, wd, seg=8, wob=0.002, rings=5))
        out.append(cyl('h_cradle_brace', (ex, -0.15, 0.24), (ex, 0.15, 0.24), 0.014, 0.014, wd, seg=7, wob=0.002, rings=2))
        out.append(_ico('h_cradle_finial', 0.024, (1.0, 1.0, 1.25), (ex, 0.0, 0.795), wd, sub=1))

    # Top crossbar + bottom frame stretcher
    out.append(cyl('h_cradle_top_bar', (-0.43, 0.0, 0.76), (0.43, 0.0, 0.76), 0.019, 0.019, wd, seg=10, wob=0.002, rings=4))
    out.append(cyl('h_cradle_bot_bar', (-0.39, 0.0, 0.055), (0.39, 0.0, 0.055), 0.016, 0.016, wd, seg=8, wob=0.002, rings=4))

    # Swinging slatted wooden crib basket (slightly tilted around X as if rocking)
    crib = []
    bw, bd = 0.64, 0.36
    z_bot, z_top = 0.30, 0.54
    crib.append(box('h_cradle_bed', (bw, bd, 0.022), (0.0, 0.0, z_bot), m_blue, 1.2, 0.004))
    crib.append(box('h_cradle_matt', (bw - 0.04, bd - 0.04, 0.036), (0.0, 0.0, z_bot + 0.026), m_cloth, 1.5, 0.012, 0.003, 1, seed=11))
    # Top rails & end panels
    for sy in (-bd / 2.0 + 0.012, bd / 2.0 - 0.012):
        crib.append(box('h_cradle_rail_fb', (bw, 0.024, 0.026), (0.0, sy, z_top), m_blue, 1.2, 0.004))
    for sx in (-bw / 2.0 + 0.012, bw / 2.0 - 0.012):
        crib.append(box('h_cradle_end', (0.024, bd, z_top - z_bot + 0.02), (sx, 0.0, (z_bot + z_top) / 2.0), m_blue, 1.2, 0.004))
        # Suspension bars up to crossbar pivot
        crib.append(cyl('h_cradle_susp_f', (sx, -bd * 0.42, z_top), (sx, 0.0, 0.76), 0.010, 0.009, m_iron, seg=6, wob=0.0, rings=2))
        crib.append(cyl('h_cradle_susp_b', (sx, bd * 0.42, z_top), (sx, 0.0, 0.76), 0.010, 0.009, m_iron, seg=6, wob=0.0, rings=2))
    # Vertical side slats along front (-y) & back (+y)
    for k in range(7):
        sx = -0.24 + k * 0.08
        for sy in (-bd / 2.0 + 0.012, bd / 2.0 - 0.012):
            crib.append(cyl('h_cradle_slat', (sx, sy, z_bot + 0.01), (sx, sy, z_top - 0.01), 0.007, 0.007, wd, seg=6, wob=0.001, rings=1))

    pivot = Vector((0.0, 0.0, 0.76))
    swing_mat = Matrix.Translation(pivot) @ Matrix.Rotation(0.06, 4, 'X') @ Matrix.Translation(-pivot)
    _xform(crib, swing_mat)
    out.extend(crib)

    return out


def swing():
    """Rope swing with wooden seat, seat top exactly 0.45, ropes up to z=3.6."""
    out = []
    wd = pm('wood')
    wv = pm('weave')

    seat_t = 0.028
    seat_cz = 0.45 - seat_t / 2.0  # seat top strictly at z = 0.450
    out.append(box('h_swing_seat', (0.48, 0.20, seat_t), (0.0, 0.0, seat_cz), wd, 1.2, 0.005, 0.0, 0))

    # Two twisted ropes looping under seat ends (x = +/- 0.205) and rising up to z = 3.60
    for sx in (-1.0, 1.0):
        rx = sx * 0.205
        # Whipped rope knot beneath seat
        out.append(_ring_torus('h_swing_knot', (rx, 0.0, 0.412), 0.015, 0.009, wv, seg_maj=12, seg_min=6, axis='Z', wob=0.001, seed=sx))
        pts = []
        n_seg = 16
        for i in range(n_seg + 1):
            t = i / n_seg
            z = 0.415 + (3.60 - 0.415) * t
            # Very gentle slack curve near top
            x = rx + sx * (0.012 * math.sin(math.pi * t))
            y = 0.008 * math.sin(math.pi * t * 1.5)
            pts.append((x, y, z))
        out.append(rope('h_swing_rope', pts, 0.0105, wv, seg=7, twist=45))

    return out


def mirror_stand():
    """Tall mirror in a carved wooden frame, standing on z=0, front -y."""
    out = []
    wd = pm('wood')
    m_glass = cm('h_mstand_glass', (0.85, 0.88, 0.90), 0.04, 0.96)

    # Trestle feet & turned side uprights (x = +/- 0.28)
    for sx in (-1.0, 1.0):
        ux = sx * 0.28
        out.append(box('h_ms_foot', (0.055, 0.42, 0.048), (ux, 0.0, 0.024), wd, 1.0, 0.008))
        out.append(box('h_ms_toe_f', (0.048, 0.06, 0.026), (ux, -0.20, 0.013), wd, 1.0, 0.006))
        out.append(box('h_ms_toe_b', (0.048, 0.06, 0.026), (ux, 0.20, 0.013), wd, 1.0, 0.006))
        up_prof = [
            (0.001, 0.04), (0.024, 0.04), (0.022, 0.22), (0.026, 0.28),
            (0.019, 0.45), (0.020, 1.25), (0.025, 1.38), (0.018, 1.46),
            (0.023, 1.51), (0.010, 1.57), (0.001, 1.59),
        ]
        out.append(_lathe_wob('h_ms_post', up_prof, wd, (ux, 0.0, 0.0), seg=12, wob=0.0005, seed=sx))
    out.append(cyl('h_ms_stretcher', (-0.28, 0.0, 0.14), (0.28, 0.0, 0.14), 0.018, 0.018, wd, seg=8, wob=0.002, rings=3))

    # Tilted carved mirror frame (pivoted around z=0.88)
    fr = []
    fw, fh, cz = 0.46, 1.26, 0.88
    rw = 0.044
    fr.append(box('h_ms_fr_top', (fw, 0.036, rw), (0.0, 0.0, cz + fh / 2.0 - rw / 2.0), wd, 1.2, 0.006))
    fr.append(box('h_ms_fr_bot', (fw, 0.036, rw), (0.0, 0.0, cz - fh / 2.0 + rw / 2.0), wd, 1.2, 0.006))
    fr.append(box('h_ms_fr_l', (rw, 0.036, fh - 2 * rw), (-fw / 2.0 + rw / 2.0, 0.0, cz), wd, 1.2, 0.006))
    fr.append(box('h_ms_fr_r', (rw, 0.036, fh - 2 * rw), (fw / 2.0 - rw / 2.0, 0.0, cz), wd, 1.2, 0.006))

    # Carved crest crown at top + corner rosettes
    fr.append(box('h_ms_crown1', (0.34, 0.032, 0.045), (0.0, 0.0, cz + fh / 2.0 + 0.020), wd, 1.2, 0.008))
    fr.append(box('h_ms_crown2', (0.18, 0.032, 0.038), (0.0, 0.0, cz + fh / 2.0 + 0.056), wd, 1.2, 0.008))
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            fr.append(_ico('h_ms_rosette', 0.020, (1.0, 0.45, 1.0), (sx * (fw / 2.0 - rw / 2.0), -0.018, cz + sz * (fh / 2.0 - rw / 2.0)), wd, sub=1))

    # Backing board & glass mirror
    fr.append(box('h_ms_back', (fw - 0.04, 0.008, fh - 0.04), (0.0, 0.010, cz), wd, 1.0, 0.002))
    fr.append(box('h_ms_glass', (fw - 2 * rw + 0.004, 0.004, fh - 2 * rw + 0.004), (0.0, -0.008, cz), m_glass, 1.0, 0.0))

    pivot = Vector((0.0, 0.0, cz))
    _xform(fr, Matrix.Translation(pivot) @ Matrix.Rotation(-0.07, 4, 'X') @ Matrix.Translation(-pivot))
    out.extend(fr)

    return out


def clock():
    """Old pendulum wall clock, back on plane y=0, front -y."""
    out = []
    wd = pm('wood')
    m_dark = cm('h_clock_dark', (0.04, 0.035, 0.03), 0.90)
    m_dial = cm('h_clock_dial', (0.85, 0.80, 0.66), 0.82)
    m_brass = cm('h_clock_brass', (0.72, 0.54, 0.20), 0.30, 0.88)
    m_hands = cm('h_clock_hands', (0.08, 0.07, 0.06), 0.45)

    # Wooden wall clock housing (y from 0.0 back plane to -0.105 front, z = 0.02..0.64)
    out.append(box('h_clock_back', (0.28, 0.018, 0.56), (0.0, -0.009, 0.32), wd, 1.2, 0.004))
    out.append(box('h_clock_l', (0.028, 0.088, 0.56), (-0.126, -0.052, 0.32), wd, 1.2, 0.004))
    out.append(box('h_clock_r', (0.028, 0.088, 0.56), (0.126, -0.052, 0.32), wd, 1.2, 0.004))
    out.append(box('h_clock_top', (0.31, 0.108, 0.032), (0.0, -0.054, 0.61), wd, 1.2, 0.006))
    out.append(box('h_clock_crown', (0.22, 0.095, 0.044), (0.0, -0.050, 0.645), wd, 1.2, 0.007))
    out.append(box('h_clock_bot', (0.30, 0.105, 0.036), (0.0, -0.052, 0.022), wd, 1.2, 0.006))

    # Dark pendulum chamber cavity & lower window frame
    out.append(box('h_clock_cavity', (0.22, 0.020, 0.32), (0.0, -0.026, 0.19), m_dark, 1.0, 0.0))
    out.append(box('h_clock_mid', (0.26, 0.088, 0.022), (0.0, -0.052, 0.35), wd, 1.2, 0.004))
    for sx in (-0.096, 0.096):
        out.append(box('h_clock_win_s', (0.018, 0.016, 0.28), (sx, -0.096, 0.19), wd, 1.2, 0.003))

    # Brass pendulum hanging slightly off-center inside cavity
    pend = [
        cyl('h_clock_pend_rod', (0.0, -0.055, 0.34), (0.0, -0.055, 0.12), 0.0025, 0.0025, m_brass, seg=6, wob=0.0, rings=1),
        cyl('h_clock_pend_bob', (0.0, -0.048, 0.115), (0.0, -0.062, 0.115), 0.032, 0.032, m_brass, seg=16, wob=0.0, rings=1),
    ]
    piv = Vector((0.0, -0.055, 0.34))
    _xform(pend, Matrix.Translation(piv) @ Matrix.Rotation(0.08, 4, 'Y') @ Matrix.Translation(-piv))
    out.extend(pend)

    # Upper clock dial face (z = 0.475) + brass bezel + 12 ticks + hands
    cz = 0.475
    out.append(box('h_clock_dial_box', (0.224, 0.072, 0.215), (0.0, -0.056, cz), wd, 1.2, 0.004))
    out.append(cyl('h_clock_dial', (0.0, -0.091, cz), (0.0, -0.096, cz), 0.088, 0.088, m_dial, seg=22, wob=0.0, rings=1))
    out.append(_ring_torus('h_clock_bezel', (0.0, -0.096, cz), 0.090, 0.0065, m_brass, seg_maj=22, seg_min=6, axis='Y'))
    for k in range(12):
        a = k * math.pi / 6.0
        tx = math.sin(a) * 0.074
        tz = cz + math.cos(a) * 0.074
        out.append(box('h_clock_tick', (0.004, 0.002, 0.011), (tx, -0.097, tz), m_hands, 1.0, 0.0, 0.0, 0, (0.0, a, 0.0)))
    out.append(box('h_clock_hr', (0.006, 0.002, 0.044), (-0.014, -0.0985, cz + 0.010), m_hands, 1.0, 0.0005, 0.0, 0, (0.0, -0.85, 0.0)))
    out.append(box('h_clock_min', (0.004, 0.002, 0.062), (0.012, -0.0995, cz + 0.020), m_hands, 1.0, 0.0005, 0.0, 0, (0.0, 0.50, 0.0)))

    return out


def tv():
    """Old box CRT television on a small wooden stand, floor z=0, front -y."""
    out = []
    wd = pm('wood')
    m_cab = cm('h_tv_cabinet', (0.28, 0.16, 0.09), 0.56)
    m_bez = cm('h_tv_bezel', (0.14, 0.14, 0.15), 0.48)
    m_scr = cm('h_tv_screen', (0.12, 0.16, 0.15), 0.10, 0.15)
    m_ant = cm('h_tv_antenna', (0.58, 0.60, 0.62), 0.30, 0.85)
    m_knob = cm('h_tv_knob', (0.72, 0.70, 0.65), 0.40, 0.30)

    # Small wooden stand (z = 0..0.50)
    out.append(box('h_tv_st_top', (0.62, 0.42, 0.026), (0.0, 0.0, 0.487), wd, 1.0, 0.005))
    out.append(box('h_tv_st_shelf', (0.54, 0.34, 0.020), (0.0, 0.0, 0.15), wd, 1.0, 0.004))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            out.append(cyl('h_tv_st_leg', (sx * 0.27, sy * 0.17, 0.0), (sx * 0.25, sy * 0.16, 0.48), 0.017, 0.022, wd, seg=8, wob=0.001, rings=3))

    # Box CRT television sitting on stand (z = 0.50..0.94)
    out.append(box('h_tv_box', (0.54, 0.34, 0.44), (0.0, 0.01, 0.72), m_cab, 1.0, 0.016))
    out.append(box('h_tv_rear_cone', (0.32, 0.12, 0.28), (0.0, 0.20, 0.72), m_bez, 1.0, 0.014))
    out.append(box('h_tv_bezel', (0.51, 0.022, 0.41), (0.0, -0.162, 0.72), m_bez, 1.0, 0.010))

    # Slightly bulged CRT glass screen on left-center of front face
    bm_s = bmesh.new()
    bmesh.ops.create_cube(bm_s, size=1.0)
    bmesh.ops.subdivide_edges(bm_s, edges=bm_s.edges[:], cuts=2, use_grid_fill=True)
    for v in bm_s.verts:
        ux, uy, uz = v.co.x, v.co.y, v.co.z
        bulge = -0.018 * max(0.0, 1.0 - (ux * 1.9) ** 2) * max(0.0, 1.0 - (uz * 1.9) ** 2) if uy < 0 else 0.0
        v.co = Vector((-0.045 + ux * 0.36, -0.170 + uy * 0.016 + bulge, 0.72 + uz * 0.31))
    out.append(finish(bm_s, 'h_tv_screen', m_scr, 1.0, True))

    # Right control panel: 2 rotary dials + speaker grille slats
    for kz in (0.81, 0.73):
        out.append(cyl('h_tv_knob', (0.195, -0.172, kz), (0.195, -0.190, kz), 0.018, 0.015, m_knob, seg=12, wob=0.0, rings=1))
    for k in range(5):
        out.append(box(f'h_tv_slat_{k}', (0.072, 0.005, 0.006), (0.195, -0.173, 0.58 + k * 0.020), m_cab, 1.0, 0.001))

    # Rabbit-ear V antenna on top
    out.append(box('h_tv_ant_base', (0.07, 0.05, 0.022), (0.0, -0.04, 0.95), m_bez, 1.0, 0.004))
    out.append(cyl('h_tv_ant_l', (-0.01, -0.04, 0.96), (-0.19, 0.02, 1.22), 0.004, 0.002, m_ant, seg=6, wob=0.0, rings=2))
    out.append(cyl('h_tv_ant_r', (0.01, -0.04, 0.96), (0.21, -0.02, 1.20), 0.004, 0.002, m_ant, seg=6, wob=0.0, rings=2))

    return out


def fan():
    """Old vintage table fan, floor z=0, blowing toward -y."""
    out = []
    m_enamel = cm('h_fan_enamel', (0.24, 0.38, 0.35), 0.44, 0.30)
    m_blade = cm('h_fan_blade', (0.58, 0.60, 0.62), 0.30, 0.85)
    m_wire = cm('h_fan_wire', (0.48, 0.50, 0.52), 0.38, 0.80)
    m_btn = cm('h_fan_btn', (0.82, 0.78, 0.68), 0.60)

    # Heavy cast base + 3 speed buttons
    base_prof = [
        (0.001, 0.0), (0.105, 0.0), (0.108, 0.014), (0.095, 0.032),
        (0.068, 0.044), (0.026, 0.048), (0.001, 0.048),
    ]
    out.append(_lathe_wob('h_fan_base', base_prof, m_enamel, (0.0, 0.02, 0.0), seg=20, wob=0.0005, seed=29.0))
    for bx in (-0.028, 0.0, 0.028):
        out.append(box('h_fan_btn', (0.015, 0.018, 0.012), (bx, -0.056, 0.034), m_btn, 1.0, 0.002))

    # Gooseneck stand + bullet motor shell
    out.append(cyl('h_fan_neck', (0.0, 0.04, 0.042), (0.0, 0.06, 0.30), 0.018, 0.015, m_enamel, seg=10, wob=0.0, rings=3))
    mot_prof = [
        (0.001, -0.08), (0.024, -0.078), (0.045, -0.055), (0.052, -0.015),
        (0.052, 0.035), (0.038, 0.048), (0.001, 0.048),
    ]
    out.append(_lathe_wob('h_fan_motor', mot_prof, m_enamel, (0.0, 0.06, 0.31), seg=18, rot=(math.pi / 2.0, 0.0, 0.0)))

    # Spinner cap & 4 pitched metal blades at y = -0.02
    cz = 0.31
    out.append(cyl('h_fan_shaft', (0.0, 0.02, cz), (0.0, -0.03, cz), 0.008, 0.008, m_blade, seg=8, wob=0.0, rings=1))
    out.append(_lathe_wob('h_fan_cap', [(0.001, -0.012), (0.024, -0.012), (0.022, 0.012), (0.008, 0.024), (0.001, 0.026)], m_blade, (0.0, -0.025, cz), seg=14, rot=(math.pi / 2.0, 0.0, 0.0)))
    for k in range(4):
        a = k * math.pi / 2.0 + 0.35
        blade = box(f'h_fan_blade_{k}', (0.058, 0.003, 0.120), (0.0, 0.0, 0.075), m_blade, 1.0, 0.002, 0.0, 0, (0.0, 0.0, 0.42))
        rot_y = Matrix.Translation((0.0, -0.020, cz)) @ Matrix.Rotation(a, 4, 'Y')
        _xform([blade], rot_y)
        out.append(blade)

    # Wire safety cage rings + 6 radial wire guards
    out.append(_ring_torus('h_fan_cage_f', (0.0, -0.055, cz), 0.145, 0.0035, m_wire, seg_maj=22, seg_min=6, axis='Y'))
    out.append(_ring_torus('h_fan_cage_m', (0.0, -0.022, cz), 0.168, 0.0040, m_wire, seg_maj=22, seg_min=6, axis='Y'))
    out.append(_ring_torus('h_fan_cage_b', (0.0, 0.015, cz), 0.142, 0.0035, m_wire, seg_maj=22, seg_min=6, axis='Y'))
    out.append(_ring_torus('h_fan_hub_ring', (0.0, -0.072, cz), 0.026, 0.003, m_wire, seg_maj=14, seg_min=5, axis='Y'))
    for k in range(6):
        a = k * math.pi / 3.0
        ca, sa = math.cos(a), math.sin(a)
        pts = [
            (ca * 0.026, -0.072, cz + sa * 0.026),
            (ca * 0.145, -0.055, cz + sa * 0.145),
            (ca * 0.168, -0.022, cz + sa * 0.168),
            (ca * 0.142, 0.015, cz + sa * 0.142),
            (ca * 0.050, 0.032, cz + sa * 0.050),
        ]
        out.append(rope(f'h_fan_rib_{k}', pts, 0.0024, m_wire, seg=4, twist=0))

    return out


def radio():
    """1980s portable boombox / cassette radio, floor z=0, front -y."""
    out = []
    m_body = cm('h_radio_body', (0.15, 0.15, 0.16), 0.54, 0.18)
    m_metal = cm('h_radio_metal', (0.62, 0.63, 0.64), 0.34, 0.84)
    m_cone = cm('h_radio_cone', (0.07, 0.07, 0.075), 0.88)
    m_dial = cm('h_radio_dial', (0.82, 0.78, 0.64), 0.38)
    m_red = cm('h_radio_red', (0.76, 0.14, 0.10), 0.50)

    w, d, h = 0.44, 0.125, 0.24
    out.append(box('h_radio_box', (w, d, h), (0.0, 0.0, h / 2.0 + 0.005), m_body, 1.0, 0.008))
    out.append(box('h_radio_trim', (w - 0.02, 0.005, h - 0.03), (0.0, -d / 2.0 - 0.002, h / 2.0 + 0.005), m_metal, 1.0, 0.002))

    # Two front speakers
    for sx in (-0.142, 0.142):
        out.append(_ring_torus('h_radio_spk_ring', (sx, -d / 2.0 - 0.005, 0.105), 0.056, 0.0055, m_metal, seg_maj=18, seg_min=6, axis='Y'))
        out.append(cyl('h_radio_spk_cone', (sx, -d / 2.0 - 0.002, 0.105), (sx, -d / 2.0 - 0.007, 0.105), 0.052, 0.018, m_cone, seg=16, wob=0.0, rings=1))

    # Central cassette deck door + spools + upper frequency dial
    out.append(box('h_radio_cass', (0.115, 0.008, 0.082), (0.0, -d / 2.0 - 0.005, 0.088), m_body, 1.0, 0.003))
    out.append(box('h_radio_cass_win', (0.078, 0.004, 0.036), (0.0, -d / 2.0 - 0.009, 0.092), m_cone, 1.0, 0.001))
    for rx in (-0.018, 0.018):
        out.append(cyl('h_radio_reel', (rx, -d / 2.0 - 0.010, 0.092), (rx, -d / 2.0 - 0.012, 0.092), 0.009, 0.009, m_dial, seg=10, wob=0.0, rings=1))

    out.append(box('h_radio_dial_bg', (0.140, 0.005, 0.032), (0.0, -d / 2.0 - 0.005, 0.185), m_dial, 1.0, 0.001))
    out.append(box('h_radio_needle', (0.004, 0.003, 0.028), (-0.022, -d / 2.0 - 0.008, 0.185), m_red, 1.0, 0.0))

    # Top push buttons, side tuning knob, carrying handle & aerial antenna
    for k in range(5):
        out.append(box(f'h_radio_btn_{k}', (0.014, 0.018, 0.010), (-0.044 + k * 0.022, -0.025, h + 0.008), m_metal, 1.0, 0.001))
    out.append(cyl('h_radio_knob', (w / 2.0, 0.0, 0.16), (w / 2.0 + 0.016, 0.0, 0.16), 0.015, 0.014, m_metal, seg=12, wob=0.0, rings=1))
    handle_pts = [(-0.15, 0.0, h + 0.004), (-0.14, 0.0, h + 0.056), (0.14, 0.0, h + 0.056), (0.15, 0.0, h + 0.004)]
    out.append(rope('h_radio_handle', handle_pts, 0.0075, m_metal, seg=6, twist=0))
    out.append(cyl('h_radio_ant', (-0.17, 0.038, h + 0.004), (-0.28, 0.055, h + 0.25), 0.0035, 0.0020, m_metal, seg=6, wob=0.0, rings=2))

    return out


def bicycle():
    """Old black roadster bicycle leaning slightly, floor z=0, front to -y."""
    out = []
    m_blk = cm('h_bike_black', (0.05, 0.05, 0.055), 0.38, 0.45)
    m_tire = cm('h_bike_tire', (0.07, 0.07, 0.075), 0.88)
    m_chr = cm('h_bike_chrome', (0.55, 0.56, 0.58), 0.32, 0.88)
    m_sad = cm('h_bike_saddle', (0.24, 0.13, 0.08), 0.68)
    m_lamp = cm('h_bike_lamp', (0.78, 0.76, 0.64), 0.20, 0.10)

    r_maj, r_min = 0.308, 0.022
    wz = r_maj + r_min  # 0.330 -> bottom of wheel touches z=0
    y_f, y_b = -0.53, 0.53

    # Rear wheel + front wheel (front wheel turned slightly around Z)
    rear_parts = []
    front_parts = []

    for w_list, cy in ((rear_parts, y_b), (front_parts, y_f)):
        w_list.append(_ring_torus('h_bike_tire', (0.0, cy, wz), r_maj, r_min, m_tire, seg_maj=18, seg_min=6, axis='X'))
        w_list.append(_ring_torus('h_bike_rim', (0.0, cy, wz), r_maj - 0.018, 0.009, m_chr, seg_maj=18, seg_min=5, axis='X'))
        w_list.append(cyl('h_bike_hub', (-0.036, cy, wz), (0.036, cy, wz), 0.014, 0.014, m_chr, seg=8, wob=0.0, rings=1))
        for k in range(10):
            a = k * math.pi / 5.0
            sx_off = 0.016 if (k % 2 == 0) else -0.016
            w_list.append(cyl('h_bike_spk', (sx_off, cy, wz), (0.0, cy + math.cos(a) * (r_maj - 0.022), wz + math.sin(a) * (r_maj - 0.022)), 0.0018, 0.0018, m_chr, seg=4, wob=0.0, rings=1, cap=False))

    # Rear mudguard
    for k in range(7):
        a0 = -0.4 + k * 0.38
        a1 = a0 + 0.38
        rear_parts.append(cyl('h_bike_fend_r', (0.0, y_b + math.cos(a0) * 0.345, wz + math.sin(a0) * 0.345), (0.0, y_b + math.cos(a1) * 0.345, wz + math.sin(a1) * 0.345), 0.020, 0.020, m_blk, seg=5, wob=0.0, rings=1, cap=False))

    # Diamond frame tubes
    bb = (0.0, 0.12, 0.29)
    seat_top = (0.0, 0.23, 0.78)
    head_bot = (0.0, -0.37, 0.61)
    head_top = (0.0, -0.33, 0.78)
    frame_parts = [
        cyl('h_bike_seat_tube', bb, seat_top, 0.015, 0.015, m_blk, seg=6, wob=0.0, rings=1),
        cyl('h_bike_top_tube', seat_top, head_top, 0.014, 0.014, m_blk, seg=6, wob=0.0, rings=1),
        cyl('h_bike_down_tube', bb, head_bot, 0.016, 0.016, m_blk, seg=6, wob=0.0, rings=1),
        cyl('h_bike_head_tube', head_bot, head_top, 0.018, 0.018, m_blk, seg=6, wob=0.0, rings=1),
    ]
    for sx in (-0.036, 0.036):
        frame_parts.append(cyl('h_bike_chainstay', (sx * 0.4, bb[1], bb[2]), (sx, y_b, wz), 0.010, 0.008, m_blk, seg=5, wob=0.0, rings=1))
        frame_parts.append(cyl('h_bike_seatstay', (sx * 0.4, seat_top[1] - 0.02, seat_top[2] - 0.04), (sx, y_b, wz), 0.009, 0.007, m_blk, seg=5, wob=0.0, rings=1))

    # Saddle & seatpost
    frame_parts.append(cyl('h_bike_post', seat_top, (0.0, 0.25, 0.87), 0.012, 0.012, m_chr, seg=6, wob=0.0, rings=1))
    frame_parts.append(box('h_bike_saddle', (0.13, 0.21, 0.042), (0.0, 0.26, 0.885), m_sad, 1.0, 0.014))
    frame_parts.append(box('h_bike_sad_nose', (0.055, 0.09, 0.032), (0.0, 0.16, 0.880), m_sad, 1.0, 0.012))

    # Crankset & pedals
    frame_parts.append(cyl('h_bike_chainring', (0.016, bb[1], bb[2]), (0.024, bb[1], bb[2]), 0.088, 0.088, m_chr, seg=14, wob=0.0, rings=1))
    frame_parts.append(cyl('h_bike_crank_r', (0.028, bb[1], bb[2]), (0.028, bb[1] - 0.04, bb[2] - 0.15), 0.009, 0.008, m_chr, seg=5, wob=0.0, rings=1))
    frame_parts.append(cyl('h_bike_crank_l', (-0.028, bb[1], bb[2]), (-0.028, bb[1] + 0.04, bb[2] + 0.15), 0.009, 0.008, m_chr, seg=5, wob=0.0, rings=1))
    frame_parts.append(box('h_bike_ped_r', (0.085, 0.065, 0.018), (0.065, bb[1] - 0.04, bb[2] - 0.15), m_tire, 1.0, 0.003))
    frame_parts.append(box('h_bike_ped_l', (0.085, 0.065, 0.018), (-0.065, bb[1] + 0.04, bb[2] + 0.15), m_tire, 1.0, 0.003))

    # Front fork, stem, swept handlebars & vintage headlamp (turned slightly around steering axis)
    for sx in (-0.036, 0.036):
        front_parts.append(cyl('h_bike_fork', (sx * 0.4, head_bot[1], head_bot[2]), (sx, y_f, wz), 0.011, 0.009, m_blk, seg=5, wob=0.0, rings=1))
    front_parts.append(cyl('h_bike_stem', head_top, (0.0, -0.31, 0.92), 0.012, 0.012, m_chr, seg=6, wob=0.0, rings=1))
    hb_pts = [(-0.24, -0.22, 0.93), (-0.18, -0.33, 0.94), (0.0, -0.35, 0.93), (0.18, -0.33, 0.94), (0.24, -0.22, 0.93)]
    front_parts.append(rope('h_bike_hbar', hb_pts, 0.011, m_chr, seg=6, twist=0))
    for sx in (-1.0, 1.0):
        front_parts.append(cyl('h_bike_grip', (sx * 0.19, -0.31, 0.938), (sx * 0.245, -0.215, 0.93), 0.014, 0.014, m_tire, seg=7, wob=0.0, rings=1))
    front_parts.append(cyl('h_bike_lamp_b', (0.0, -0.35, 0.69), (0.0, -0.42, 0.69), 0.026, 0.034, m_blk, seg=10, wob=0.0, rings=1))
    front_parts.append(cyl('h_bike_lamp_l', (0.0, -0.415, 0.69), (0.0, -0.425, 0.69), 0.030, 0.030, m_lamp, seg=10, wob=0.0, rings=1))

    # Steer front assembly slightly (-0.16 rad around front wheel contact)
    steer_piv = Vector((0.0, y_f, 0.0))
    _xform(front_parts, Matrix.Translation(steer_piv) @ Matrix.Rotation(-0.16, 4, 'Z') @ Matrix.Translation(-steer_piv))

    # Kickstand on +x side touching z=0 after lean
    theta = 0.095
    frame_parts.append(cyl('h_bike_stand', (0.025, 0.18, 0.28), (0.155, 0.22, 0.155 * math.sin(theta) + 0.002), 0.007, 0.006, m_blk, seg=5, wob=0.0, rings=1))

    all_parts = rear_parts + frame_parts + front_parts
    # Lean around Y and lift slightly so tires rest cleanly on z = 0
    lean_mat = Matrix.Translation((0.0, 0.0, r_min * (1.0 - math.cos(theta)))) @ Matrix.Rotation(theta, 4, 'Y')
    _xform(all_parts, lean_mat)
    out.extend(all_parts)

    return out


def cupboard():
    """Steel almirah 1.8 m tall, one door open 12 cm with black inside, front -y."""
    out = []
    m_steel = cm('h_cupboard_steel', (0.32, 0.42, 0.38), 0.46, 0.55)
    m_black = cm('h_cupboard_black', (0.015, 0.015, 0.015), 0.92)
    m_chr = cm('h_cupboard_handle', (0.72, 0.74, 0.76), 0.26, 0.90)

    w, d, h = 0.90, 0.46, 1.80
    z_base = 0.06
    t = 0.025

    # 4 short legs (z = 0..0.06)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            out.append(box('h_cup_foot', (0.055, 0.055, z_base), (sx * (w / 2.0 - 0.05), sy * (d / 2.0 - 0.05), z_base / 2.0), m_steel, 1.0, 0.004))

    # Hollow outer steel carcass
    body_h = h - z_base
    cz = z_base + body_h / 2.0
    out.append(box('h_cup_side_l', (t, d, body_h), (-w / 2.0 + t / 2.0, 0.0, cz), m_steel, 0.8, 0.004))
    out.append(box('h_cup_side_r', (t, d, body_h), (w / 2.0 - t / 2.0, 0.0, cz), m_steel, 0.8, 0.004))
    out.append(box('h_cup_back', (w - 2 * t, t, body_h), (0.0, d / 2.0 - t / 2.0, cz), m_steel, 0.8, 0.003))
    out.append(box('h_cup_top', (w, d, t), (0.0, 0.0, h - t / 2.0), m_steel, 0.8, 0.005))
    out.append(box('h_cup_bot', (w, d, t), (0.0, 0.0, z_base + t / 2.0), m_steel, 0.8, 0.004))

    # Black interior liners & shelves
    iw = w - 2 * t - 0.004
    id_d = d - t - 0.03
    ih = body_h - 2 * t - 0.004
    out.append(box('h_cup_blk_b', (iw, 0.006, ih), (0.0, d / 2.0 - t - 0.003, cz), m_black, 1.0, 0.0))
    out.append(box('h_cup_blk_l', (0.006, id_d, ih), (-w / 2.0 + t + 0.003, 0.005, cz), m_black, 1.0, 0.0))
    out.append(box('h_cup_blk_r', (0.006, id_d, ih), (w / 2.0 - t - 0.003, 0.005, cz), m_black, 1.0, 0.0))
    out.append(box('h_cup_blk_t', (iw, id_d, 0.006), (0.0, 0.005, h - t - 0.003), m_black, 1.0, 0.0))
    out.append(box('h_cup_blk_bt', (iw, id_d, 0.006), (0.0, 0.005, z_base + t + 0.003), m_black, 1.0, 0.0))
    for sz in (0.48, 0.92, 1.36):
        out.append(box('h_cup_shelf', (iw - 0.01, id_d - 0.02, 0.016), (0.0, 0.01, sz), m_black, 1.0, 0.001))

    # Doors (z = z_base + t .. h - t)
    door_w = (w - 2 * t - 0.004) / 2.0  # ~0.423 m
    door_h = body_h - 2 * t - 0.006
    dy = -d / 2.0 + 0.011

    # Left door (closed)
    out.append(box('h_cup_door_l', (door_w, 0.020, door_h), (-door_w / 2.0 - 0.001, dy, cz), m_steel, 0.8, 0.004))
    out.append(box('h_cup_hnd_l', (0.014, 0.016, 0.14), (-0.045, dy - 0.016, 0.98), m_chr, 1.0, 0.003))

    # Right door (hinged at outer right edge, swung open 12 cm toward -y)
    door_r = [
        box('h_cup_door_r', (door_w, 0.020, door_h), (door_w / 2.0 + 0.001, dy, cz), m_steel, 0.8, 0.004),
        box('h_cup_hnd_r', (0.014, 0.016, 0.14), (0.045, dy - 0.016, 0.98), m_chr, 1.0, 0.003),
        box('h_cup_lock_r', (0.024, 0.006, 0.042), (0.045, dy - 0.012, 0.84), m_chr, 1.0, 0.002),
    ]
    hinge = Vector((door_w + 0.001, dy, cz))
    ang_open = math.asin(0.12 / door_w)  # inner edge moves -0.12 m along Y
    _xform(door_r, Matrix.Translation(hinge) @ Matrix.Rotation(ang_open, 4, 'Z') @ Matrix.Translation(-hinge))
    out.extend(door_r)

    return out


def suitcase():
    """Old worn leather suitcase standing on z=0, front -y."""
    out = []
    m_brown = cm('h_suit_brown', (0.34, 0.20, 0.11), 0.72)
    m_strap = cm('h_suit_strap', (0.18, 0.10, 0.06), 0.78)
    m_brass = cm('h_suit_brass', (0.68, 0.52, 0.20), 0.34, 0.86)
    m_tag = cm('h_suit_tag', (0.80, 0.74, 0.58), 0.88)

    w, d, h = 0.60, 0.20, 0.42
    zf = 0.014
    # 4 bottom studs
    for sx in (-0.23, 0.23):
        for sy in (-0.065, 0.065):
            out.append(cyl('h_suit_foot', (sx, sy, 0.0), (sx, sy, zf + 0.002), 0.012, 0.014, m_strap, seg=8, wob=0.0, rings=1))

    # Main leather case
    cz = zf + h / 2.0
    out.append(box('h_suit_body', (w, d, h), (0.0, 0.0, cz), m_brown, 1.0, 0.018, 0.002, 1, seed=31))

    # 8 corner leather protector caps
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                out.append(box('h_suit_corner', (0.055, 0.048, 0.055), (sx * (w / 2.0 - 0.022), sy * (d / 2.0 - 0.019), cz + sz * (h / 2.0 - 0.022)), m_strap, 1.0, 0.008))

    # 2 buckled leather straps & 2 brass clasps
    for sx in (-0.155, 0.155):
        out.append(box('h_suit_strap', (0.028, d + 0.010, h + 0.008), (sx, 0.0, cz), m_strap, 1.0, 0.003))
        out.append(box('h_suit_clasp', (0.036, 0.014, 0.038), (sx, -d / 2.0 - 0.006, cz + h / 2.0 - 0.055), m_brass, 1.0, 0.003))

    # Curved top leather carrying handle + dangling paper luggage tag
    out.append(box('h_suit_h_mount_l', (0.028, 0.032, 0.014), (-0.075, 0.0, zf + h + 0.003), m_brass, 1.0, 0.003))
    out.append(box('h_suit_h_mount_r', (0.028, 0.032, 0.014), (0.075, 0.0, zf + h + 0.003), m_brass, 1.0, 0.003))
    h_pts = [(-0.075, 0.0, zf + h + 0.006), (-0.068, 0.0, zf + h + 0.048), (0.0, 0.0, zf + h + 0.056), (0.068, 0.0, zf + h + 0.048), (0.075, 0.0, zf + h + 0.006)]
    out.append(rope('h_suit_handle', h_pts, 0.010, m_strap, seg=6, twist=0))
    out.append(box('h_suit_tag', (0.045, 0.002, 0.078), (0.088, -0.045, zf + h - 0.015), m_tag, 1.0, 0.001, 0.0, 0, (0.28, -0.18, 0.12)))

    return out


def signboard():
    """Crooked wooden signboard with paint scratched away, standing on z=0, front -y."""
    out = []
    wd = pm('wood')
    m_paint = cm('h_sign_paint', (0.82, 0.78, 0.68), 0.88)
    m_text = cm('h_sign_text', (0.14, 0.13, 0.12), 0.90)
    m_nail = cm('h_sign_nail', (0.18, 0.14, 0.12), 0.65, 0.78)

    # Crooked wooden post (z = 0..1.18)
    out.append(cyl('h_sign_post', (0.0, 0.0, 0.0), (0.055, 0.015, 1.18), 0.036, 0.030, wd, seg=8, wob=0.006, rings=5))
    out.append(box('h_sign_collar', (0.14, 0.14, 0.045), (0.0, 0.0, 0.022), wd, 1.0, 0.014, 0.006, 1, seed=41))

    # Two uneven crooked wooden planks nailed to front (-y)
    plank_specs = [
        (0.98, 0.05, 0.04, 0.68, 0.145),
        (0.82, 0.04, -0.06, 0.64, 0.138),
    ]
    for idx, (pz, px, tilt, pw, ph) in enumerate(plank_specs):
        pl = [box(f'h_sign_plank_{idx}', (pw, 0.024, ph), (px, -0.042, pz), wd, 1.0, 0.004, 0.003, 1, seed=43 + idx)]
        # Chipped/scratched-away paint patches leaving bare wood exposed in irregular gaps
        patches = [
            (-0.22, 0.015, 0.18, 0.115),
            (-0.02, -0.020, 0.14, 0.085),
            (0.16, 0.012, 0.21, 0.110),
            (-0.12, -0.042, 0.09, 0.045),
            (0.26, -0.035, 0.08, 0.055),
        ]
        for pid, (ox, oz, sw, sh) in enumerate(patches):
            pl.append(box(f'h_sign_paint_{idx}_{pid}', (sw, 0.003, sh), (px + ox, -0.055, pz + oz), m_paint, 1.0, 0.001, 0.001, 1, seed=50 + pid))
        # Partially scratched-off dark painted lettering strips
        for lid, (lx, lw) in enumerate(((-0.18, 0.12), (0.04, 0.09), (0.19, 0.10))):
            pl.append(box(f'h_sign_txt_{idx}_{lid}', (lw, 0.002, 0.022), (px + lx, -0.057, pz + 0.005 * (lid % 2)), m_text, 1.0, 0.0005))
        # Rusty nail heads
        for nx in (-0.015, 0.020):
            pl.append(cyl(f'h_sign_nail_{idx}', (px + nx, -0.053, pz), (px + nx, -0.059, pz), 0.0045, 0.0045, m_nail, seg=6, wob=0.0, rings=1))

        piv = Vector((px, -0.042, pz))
        _xform(pl, Matrix.Translation(piv) @ Matrix.Rotation(tilt, 4, 'Y') @ Matrix.Translation(-piv))
        out.extend(pl)

    return out


ALL = {
    'lota': lota,
    'cup': cup,
    'doll': doll,
    'photo': photo,
    'letter': letter,
    'key': key,
    'book': book,
    'torch': torch,
    'phone': phone,
    'knife': knife,
    'mirror': mirror,
    'bell': bell,
    'matchbox': matchbox,
    'candle': candle,
    'mask': mask,
    'toy_horse': toy_horse,
    'chair': chair,
    'stool': stool,
    'table': table,
    'cradle': cradle,
    'swing': swing,
    'mirror_stand': mirror_stand,
    'clock': clock,
    'tv': tv,
    'fan': fan,
    'radio': radio,
    'bicycle': bicycle,
    'cupboard': cupboard,
    'suitcase': suitcase,
    'signboard': signboard,
}
