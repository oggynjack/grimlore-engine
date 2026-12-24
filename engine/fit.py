# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
# blender -b -P fit.py -- meera tara ...   at most four bones per point (the renderer's limit), and the neck border moves exactly with the cloth under it
import bpy, sys, os
from mathutils.kdtree import KDTree
HERE = os.path.dirname(os.path.abspath(__file__))
def weights(o):
    names = {g.index: g.name for g in o.vertex_groups}; return [[(names[g.group], g.weight) for g in v.groups if g.weight > 1e-5] for v in o.data.vertices]
def put(o, W):
    for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    G = {}
    for i, w in enumerate(W):
        w = sorted(w, key=lambda x: -x[1])[:4]; s = sum(x for _, x in w) or 1
        for n, x in w: G.setdefault(n, None) or G.__setitem__(n, o.vertex_groups.new(name=n)); G[n].add([i], x/s, 'REPLACE')
def outward():
    """tubes that were built inside-out: the film renderer draws only the front of a face"""
    import bmesh
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.endswith(('_hair', '_braid', '_ribbon', '_piping', '_bangles', '_turban')): continue
        bm = bmesh.new(); bm.from_mesh(o.data); seen = set()
        for v0 in bm.verts:
            if v0 in seen: continue
            I = [v0]; seen.add(v0)
            for v in I:
                for e in v.link_edges:
                    w = e.other_vert(v)
                    if w not in seen: seen.add(w); I.append(w)
            F = {f for v in I for f in v.link_faces}; vol = sum(f.verts[0].co.dot(f.verts[i].co.cross(f.verts[i+1].co)) for f in F for i in range(1, len(f.verts)-1))
            if vol < 0 and not (o.name.endswith('_hair') and any(e.is_boundary for v in I for e in v.link_edges) and len(I) > 600): bmesh.ops.reverse_faces(bm, faces=list(F))
        bm.to_mesh(o.data); bm.free()
def fit():
    outward()
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]:
        W = weights(o); bones = {b.name for m in o.modifiers if m.type == 'ARMATURE' for b in m.object.data.bones}; W = [[(n, x) for n, x in w if n in bones] for w in W]
        if max((len(w) for w in W), default=0) > 4: put(o, W)
    for p in [o for o in bpy.data.objects if o.name.endswith('_piping')]:
        t = bpy.data.objects.get(p.name[:-7] + '_top')
        if not t: continue
        W = weights(t); k = KDTree(len(t.data.vertices)); [k.insert(t.matrix_world @ v.co, i) for i, v in enumerate(t.data.vertices)]; k.balance(); N = []
        for v in p.data.vertices:
            w = {}
            for _, i, d in k.find_n(p.matrix_world @ v.co, 16):
                for n, x in W[i]: w[n] = w.get(n, 0) + x/(d*d + 4e-4)
            N.append(list(w.items()))
        put(p, N)
if __name__ == '__main__':
    for n in sys.argv[sys.argv.index('--')+1:]:
        f = f'{HERE}/lib/c_{n}.blend'; bpy.ops.wm.open_mainfile(filepath=f); fit(); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=f, compress=True); print('FIT', n, os.path.getsize(f)//1024, 'KB')
