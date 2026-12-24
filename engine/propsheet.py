# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
# quick look at every prop, processor only:  blender -b -P propsheet.py -- props_out 0 2
import bpy,sys,os,math,traceback; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
import importlib,sets; from mathutils import Vector
mod,a,b=sys.argv[-3:]; m=importlib.import_module(mod); N=list(m.ALL)[int(a)::int(b)]; ONLY=os.environ.get('ONLY'); N=[n for n in N if not ONLY or n in ONLY.split(',')]
for n in N:
    bpy.ops.wm.read_factory_settings(use_empty=True); sets.M.clear()
    try: o=[q for q in m.ALL[n]() if q] if not m.ALL[n].__code__.co_argcount or m.ALL[n].__defaults__ else [q for q in m.ALL[n](1) if q]
    except Exception as e: print('BROKEN',n,type(e).__name__,e,traceback.extract_tb(e.__traceback__)[-1].lineno); continue
    bpy.context.view_layer.update(); V=[q.matrix_world@v.co for q in o for v in q.data.vertices]; T=sum(len(p.vertices)-2 for q in o for p in q.data.polygons); lo=Vector([min(v[i] for v in V) for i in range(3)]); hi=Vector([max(v[i] for v in V) for i in range(3)]); c=(lo+hi)/2; R=(hi-lo).length/2
    print('PROP',n,T,'tri','size',[round(x,2) for x in hi-lo],'z0',round(lo.z,2),'y',round(lo.y,2),round(hi.y,2)); s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=10; s.cycles.use_denoising=True; s.render.threads_mode='FIXED'; s.render.threads=4; s.render.resolution_x=s.render.resolution_y=300
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.6,.68,.8,1); l=bpy.data.lights.new('s','SUN'); l.energy=3.5; l.angle=.05; lo_=bpy.data.objects.new('s',l); lo_.rotation_euler=(.8,.2,-.7); s.collection.objects.link(lo_)
    bpy.ops.mesh.primitive_plane_add(size=60,location=(0,0,lo.z if lo.z>-.2 else 0)); bpy.context.object.data.materials.append(sets.pm('sand'))
    k=bpy.data.cameras.new('c'); k.lens=50; ko=bpy.data.objects.new('c',k); s.collection.objects.link(ko); s.camera=ko; d=Vector((-.45,-1,.42)).normalized(); ko.location=c+d*R*3.1; ko.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); s.render.filepath=f'{H}/../ag/p/{n}.png'; bpy.ops.render.render(write_still=True)
