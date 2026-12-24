# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
import bpy,sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
import people,act; from mathutils import Vector
A=sys.argv[-1]; P=people.build(A); rig=P['rig']; k=rig.dimensions.z/1.6; HERE=os.path.dirname(os.path.abspath(__file__))
P['meshes']=[o for o in rig.children_recursive if o.type=='MESH' and o.data.shape_keys]; print('KEYS',[(o.name,len(o.data.shape_keys.key_blocks)) for o in P['meshes']], [x.name for x in P['body'].data.shape_keys.key_blocks][:20])
import fit; fit.fit()
bpy.ops.wm.save_as_mainfile(filepath=HERE+'/lib/c_'+A+'.blend')
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=16; s.cycles.use_denoising=True; s.render.threads_mode='FIXED'; s.render.threads=4
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.42,.55,1); w.node_tree.nodes['Background'].inputs[1].default_value=.6
def light(p,e,c,sz):
    l=bpy.data.lights.new('a','AREA'); l.energy=e; l.color=c; l.size=sz; o=bpy.data.objects.new('a',l); o.location=p; o.rotation_euler=(Vector((0,0,1))-Vector(p)).to_track_quat('-Z','Y').to_euler(); s.collection.objects.link(o)
light((-2.0,-2.4,2.4),110,(1,.82,.62),1.0); light((2.4,1.6,2.2),110,(.6,.75,1),1); bpy.ops.mesh.primitive_plane_add(size=20)
c=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',c); s.collection.objects.link(co); s.camera=co
def shot(p,q,lens,out,wh):
    co.location=p; co.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler(); c.lens=lens; s.render.resolution_x,s.render.resolution_y=wh; s.render.filepath=out; bpy.ops.render.render(write_still=True)
H=P['H']; sh=rig.data.bones['upperarm01.L'].head_local
h=rig.data.bones['head'].head_local; o=HERE+'/../episodes/_people/'
act.face(P,act.FACE['calm']); shot((.8*H,-2.3*H,.7*H),(0,0,.5*H),62,o+'p0.png'.replace('p0','p0'+A),(400,520))
act.turn(rig,'head',18,6,4)
for i,e in enumerate(['fear','laugh','worry']): act.face(P,act.FACE[e]); shot((h.x-.10,h.y-1.0,h.z+.05),(h.x,h.y,h.z+.045),85,o+f'p{i+1}{A}.png',(520,520))
