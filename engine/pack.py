# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
# blender -b -P pack.py -- people|places|props      turns the .blend library into plain files (assets/) that need no Blender any more
import bpy, sys, os, json, math, glob, shutil, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); OUT = HERE + '/assets/'
import sets, world, facebones
from mathutils import Vector as V3
KEYS = set('''browInnerUp browOuterUpLeft browOuterUpRight browDownLeft browDownRight mouthSmileLeft mouthSmileRight eyeWideLeft eyeWideRight mouthStretchLeft mouthStretchRight jawOpen mouthFrownLeft mouthFrownRight
 eyeSquintLeft eyeSquintRight cheekSquintLeft cheekSquintRight mouthUpperUpLeft mouthUpperUpRight mouthPressLeft mouthPressRight eyeBlinkLeft eyeBlinkRight noseSneerLeft noseSneerRight eyeLookDownLeft eyeLookDownRight
 viseme_aa viseme_E viseme_I viseme_O viseme_U viseme_PP viseme_nn viseme_DD viseme_TH viseme_RR viseme_SS viseme_kk viseme_FF'''.split())
def base(i): return i.filepath.replace('\\', '/').split('/')[-1]      # basename() takes //tex/x.png for a network drive
def clean(): bpy.ops.wm.read_factory_settings(use_empty=True); sets.M.clear()
def small():
    for m in bpy.data.materials:      # a mouth is wet, but it must not mirror the sky
        if m.use_nodes and m.name.endswith(('_teeth','_tongue')):
            for n in m.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED': n.inputs['Roughness'].default_value=.75; n.inputs['Specular IOR Level'].default_value=.12
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.node_tree else []):
            if n.type != 'TEX_IMAGE' or not n.image: continue
            if 'brown_eye' in n.image.filepath: n.image = bpy.data.images.load(HERE+'/tex/eye_dark.png', check_existing=True)
            f = HERE+'/tex/j/'+base(n.image).rsplit('.', 1)[0]+'.jpg'
            if os.path.exists(f): n.image = bpy.data.images.load(f, check_existing=True)
def glb(name, obs, **k):
    for o in bpy.data.objects: o.select_set(o in obs)
    os.makedirs(os.path.dirname(OUT+name), exist_ok=True)
    bpy.ops.export_scene.gltf(use_selection=True, filepath=OUT+name+'.glb', export_format='GLB', export_image_format='AUTO', export_jpeg_quality=88, export_animations=False, export_yup=True, export_apply=False, export_cameras=False, export_lights=False, **k)
    print('PACK', name, round(os.path.getsize(OUT+name+'.glb')/1e6, 2), 'MB', flush=True)
def tris(o):
    me = o.data; me.calc_loop_triangles(); f = np.empty(len(me.loop_triangles)*3, 'i4'); me.loop_triangles.foreach_get('vertices', f); v = np.empty(len(me.vertices)*3, 'f4'); me.vertices.foreach_get('co', v); return v.reshape(-1, 3), f.reshape(-1, 3)
def people():
    only = sys.argv[sys.argv.index('people')+1:]
    for f in sorted(glob.glob(HERE+'/lib/c_*.blend')):
        if only and os.path.basename(f)[2:-6] not in only: continue
        n = os.path.basename(f)[2:-6]; bpy.ops.wm.open_mainfile(filepath=f); rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); obs = [o for o in bpy.data.objects if o.type == 'MESH']; B = rig.data.bones; names = [b.name for b in B]; ix = {q: i for i, q in enumerate(names)}
        V = []; F = []; J = []; W = []; tag = []; at = 0; T = {}
        for o in obs:
            t = o.name
            for m in o.data.materials:
                for q in m.node_tree.nodes:
                    if q.type == 'TEX_IMAGE' and q.image: T.setdefault(base(q.image), []).append(m.name)
            if any(x in t for x in ('lash', 'brow', 'high-poly', 'teeth', 'tongue', 'beard', 'locks')): continue
            v, tr = tris(o); g = {x.index: ix.get(x.name, 0) for x in o.vertex_groups}; j = np.zeros((len(v), 4), 'u1'); w = np.zeros((len(v), 4), 'f4')
            for i, p in enumerate(o.data.vertices):
                for c, e in enumerate(sorted(p.groups, key=lambda e: -e.weight)[:4]): j[i, c] = g[e.group]; w[i, c] = e.weight
            w /= np.maximum(1e-9, w.sum(1))[:, None]; V.append(v); F.append(tr+at); J.append(j); W.append(w); tag.append(np.full(len(tr), 1 if 'odhni' in t else 0, 'u1')); at += len(v)
        os.makedirs(OUT+'people', exist_ok=True)
        np.savez_compressed(OUT+f'people/{n}.npz', names=np.array(names), parent=np.array([ix[b.parent.name] if b.parent else -1 for b in B], 'i2'), rest=np.array([[list(r) for r in b.matrix_local] for b in B], 'f8'), height=rig.dimensions.z, V=np.concatenate(V), F=np.concatenate(F), J=np.concatenate(J), W=np.concatenate(W), cloth=np.concatenate(tag))
        facebones.mouth(obs, rig)
        for o in obs:
            if o.data.shape_keys:
                for kb in list(o.data.shape_keys.key_blocks)[1:]:
                    if kb.name.replace('!ex-', '') not in KEYS: o.shape_key_remove(kb)
                if len(o.data.shape_keys.key_blocks) == 1: o.shape_key_clear()
        small(); glb(f'people/{n}', [rig]+obs, export_morph=True, export_morph_normal=True, export_try_sparse_sk=True, export_skins=True, export_def_bones=False)
def places():
    want = sys.argv[sys.argv.index('places')+1:] or ['well', 'house', 'room']
    for s in want:
        bpy.ops.wm.open_mainfile(filepath=HERE+f'/lib/set_{s}.blend'); V = []; F = []; at = 0
        for o in [o for o in bpy.data.objects if o.type == 'MESH']:
            v, f = tris(o); M = np.array(o.matrix_world); V.append(v@M[:3, :3].T+M[:3, 3]); F.append(f+at); at += len(v)
        os.makedirs(OUT+'places', exist_ok=True); np.savez_compressed(OUT+f'places/{s}.npz', V=np.concatenate(V).astype('f4'), F=np.concatenate(F)); shutil.copy(next(x for x in (HERE+f'/lib/{s}_{l}.glb' for l in ('night', 'dusk', 'day')) if os.path.exists(x)), OUT+f'places/{s}.glb'); print('PACK', s, at, 'points', round(os.path.getsize(OUT+f'places/{s}.glb')/1e6, 1), 'MB'); info(s)
def props():
    import shot; mk = shot.Shot.make; J = sets.join; clean()
    def one(n, o): o.name = n; o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); small(); glb('props/'+n, [o]+list(o.children))
    o, L = sets.front(); [bpy.data.objects.remove(x) for x in o]
    for sd, q in L: one('leaf_l' if sd < 0 else 'leaf_r', J(q, 'leaf')); print('LEAF', sd)
    one('pulley', J(sets.pulley(), 'pulley')); one('bucket', J(sets.bucket(), 'bucket')); one('rope', sets.rope('ropeB', sets.seg((0, 0, 0), (0, 0, -1), 60), .009, sets.pm('weave'), 8, 130))
    for it in ('pot', 'lantern', 'thali', 'scarf', 'scarf2', 'roti'): one(it, mk(None, it, 'x'))
    one('pillow', shot.pillow(0, 0, 0)); one('wet', sets.lathe('wet', [(.001, .007), (.036, .006), (.044, -.004)], sets.cm('wetmark', (.045, .030, .020), .06), (0, 0, 0), 16))
    for m in ('quilt', 'weave'): one('mat_'+m, sets.box('b', (.1, .1, .1), (0, 0, 0), sets.pm(m, .9)))
def info(s):
    """the numbers of a place that came as a file: spots with their floor height, cameras, lamps"""
    m = world.extra(s)
    if not m: return
    I = dict(m.INFO); dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; z = {}
    for k, (x, y, _) in I['mark'].items():
        q = sorted(p.z for ok, p, *_ in (sc.ray_cast(dg, V3((x+a, y+b, 1.7)), V3((0, 0, -1))) for a, b in ((0, 0), (.15, 0), (-.15, 0), (0, .15), (0, -.15))) if ok); h = q[len(q)//2] if q else I['floor']
        if h > .7: print('SPOT', s, k, 'is not on the floor:', round(h, 2)); h = I['floor']
        if abs(h-I['floor']) > .02: z[k] = round(h, 3)
    json.dump(dict(I, z=z), open(OUT+f'places/{s}.json', 'w', encoding='utf-8'), indent=1)
def hand():
    import props_hand as H; clean()
    for n, f in H.ALL.items():
        clean(); o = [q for q in f() if q]; bpy.context.view_layer.update(); j = sets.join(o, n) if len(o) > 1 else o[0]; small(); glb('props/'+n, [j])
if __name__ == '__main__': {'people': people, 'places': places, 'props': props, 'hand': hand}[next(a for a in sys.argv if a in ('people', 'places', 'props', 'hand'))]()
