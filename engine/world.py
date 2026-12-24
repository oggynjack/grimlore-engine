# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
# the places: where people can stand, what is in the picture, where a wide camera may go
import bpy, math, os, sys, random
from mathutils import Vector, Matrix, Euler
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import sets
try: import props
except Exception as e: props=None; print('NO PROPS',e)
def yaw_to(p,q): d=Vector(q[:2])-Vector(p[:2]); return math.degrees(math.atan2(d.x,-d.y))
C=(0,0)
# mark: (x, y, looks at (x,y))   z of the floor per place
MARK={
 'well':{'rim.s':(.34,-1.42,C),'rim.sw':(-.80,-1.22,C),'rim.se':(1.02,-1.02,C),'rim.n':(0,1.42,C),'rim.ne':(.88,1.12,C),'rim.nw':(-.88,1.12,C),'near.s':(.15,-2.35,C),'near.e':(2.35,-.75,C),'near.w':(-2.35,-.75,C),'near.n':(.2,2.4,C),'path':(1.5,-4.4,C),'far':(-3.6,-7.0,C),'out':(5.0,-9.5,C),'deep':(0,.22,(.2,-2)),'crowd1':(-2.5,-2.3,C),'crowd2':(-1.75,-2.95,C),'crowd3':(2.2,-2.5,C),'crowd4':(2.9,-1.9,C)},
 'lane':{'a':(-.62,-7.4,(.6,-7.4)),'b':(.62,-7.4,(-.6,-7.4)),'c':(.05,-6.45,(0,-7.6)),'d':(-1.5,-6.4,(0,-7.6)),'mid':(0,-8.7,(0,-5)),'far':(2.6,-11.5,(0,-7)),'tree':(3.3,-7.6,(0,-7.6)),'crowd1':(-1.9,-8.2,(0,-7.4)),'crowd2':(-1.3,-8.9,(0,-7.4)),'crowd3':(1.6,-8.5,(0,-7.4)),'crowd4':(2.1,-7.8,(0,-7.4))},
 'house':{'door':(.0,-.10,(0,-5)),'in':(0,.95,(0,-5)),'step':(.08,-.62,(0,-5)),'yard.l':(-.95,-1.55,(.4,-1.55)),'yard.r':(.75,-1.60,(-.9,-1.55)),'yard.c':(0,-2.0,(0,-9)),'out':(-1.3,-4.3,(0,0)),'far':(2.6,-6.6,(0,0)),'crowd1':(-2.3,-2.6,(0,-1)),'crowd2':(-1.6,-3.3,(0,-1)),'crowd3':(1.9,-2.9,(0,-1)),'crowd4':(2.7,-2.1,(0,-1))},
 'room':{'bed.a':(-.46,.62,(0,-1.2)),'bed.b':(.42,.62,(-.1,-1.2)),'lie.a':(.40,.70,(5,.7)),'lie.b':(.58,1.16,(5,1.16)),'floor.a':(-.55,-.55,(.5,-.55)),'floor.b':(.55,-.55,(-.5,-.55)),'floor.c':(0,-1.35,(0,0)),'door':(-1.52,1.22,(-.6,-1)),'window':(1.22,1.20,(1.05,3)),'mid':(0,-.75,(0,-3)),'stove':(1.45,-1.55,(0,-1))}}
FLOOR={'well':.02,'lane':.02,'house':.05,'room':0}
MARKZ={('well','deep'):-4.0,('house','door'):.10,('house','in'):.10}
FLAME=(-.09,1.56,1.50)
FRONT={'well':(0,-6),'lane':(0,-14),'house':(0,-6),'room':(0,-3)}
BOX={'room':((-2.12,2.12),(-3.45,1.55),(.12,2.28))}
# wide camera places: position, target, lens
WIDE={
 'well':[((-1.9,-6.3,1.62),(.2,-.3,1.10),36),((4.1,-5.2,1.45),(0,-.6,1.0),38),((-4.3,-3.6,1.25),(0,-.5,1.05),38),((.6,-8.2,2.6),(0,0,.95),40),((4.4,3.6,1.7),(-.2,-.6,.9),36),((-3.9,3.4,2.0),(.2,-.6,.9),36)],
 'lane':[((0,-12.6,1.55),(0,-7.0,1.10),40),((-4.6,-9.4,1.4),(.2,-7.2,1.05),40),((4.4,-10.2,1.6),(-.2,-7.3,1.05),40),((.2,-2.9,1.7),(0,-8.0,1.0),38)],
 'house':[((-1.2,-5.2,1.35),(.1,-.4,1.10),36),((2.2,-5.0,1.45),(0,-.6,1.05),36),((-3.1,-3.6,1.25),(.2,-.9,1.0),34),((.2,-7.4,2.0),(0,-.5,1.15),40)],
 'room':[((-1.35,-2.75,1.45),(.05,.75,.78),30),((1.65,-2.55,1.55),(-.15,.75,.78),30),((.1,-3.35,1.30),(0,.8,.85),32),((1.75,.35,1.75),(-.6,-.6,.55),26)]}
def J(o,n): return sets.join(o,n)
def P(name,x,y,rz=0,s=1,z=0,*a,**k):
    """one prop from the prop library, put in its place; a prop that is missing or broken is left out and named"""
    f=getattr(props,name,None) if props else None
    if not f: print('PROP missing',name); return []
    try: o=[q for q in f(*a,**k) if q]
    except Exception as e: print('PROP broken',name,type(e).__name__,e); return []
    X=Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(rz),4,'Z')@Matrix.Scale(s,4)
    bpy.context.view_layer.update()
    for q in o: q.matrix_world=X@q.matrix_world
    return o
def dress_out(house):
    o=[]; r=random.Random(5)
    if not house:
        o+=P('khejri',5.6,-3.2,20,1,0,1)+P('khejri',-7.6,-2.6,200,1.1,0,2)+P('khejri',3.9,7.6,80,1.15,0,3)+P('dead_tree',-3.3,4.1,40,1,0,1)+P('dead_tree',4.6,-7.9,10,1.05,0,2)+P('khejri',-5.2,-9.6,130,1.1,0,4)+P('khejri',-13,8,0,1.3,0,5)+P('khejri',14,6,60,1.3,0,6)
        o+=P('cart',-4.9,-4.4,-35)+P('trough',-3.0,1.3,65)+P('haystack',6.9,1.3,0,1,0,1)+P('shrine',3.4,3.0,-20)+P('clothesline',-6.1,1.9,20,1,0,1)+P('firewood',-4.35,3.75,15,1,0,1)+P('uple_wall',5.75,3.15,-24,1,0,1)+P('charpai_out',5.0,-.9,70)+P('wall_ruin',-8.9,-5.6,60,1,0,1)+P('wall_ruin',8.6,-5.8,-50,1,0,2)
        o+=P('goat',-3.75,.35,140,1,0,1)+P('goat',6.0,-1.9,-60,.92,0,2)+P('basket',-3.5,3.0,0,1,0,1)+P('camel_far',12.5,-3.5,70)+P('uple_wall',-7.35,-11.75,12,1,0,2)+P('charpai_out',2.9,-13.4,95)+P('cart',7.0,-10.4,130)+P('haystack',-3.6,-12.9,0,.9,0,2)
        for i in range(46):
            a=r.uniform(0,6.283); d=r.uniform(2.6,17); x,y=math.cos(a)*d,math.sin(a)*d-2
            if abs(x)<1.6 and y<0: continue
            o+=P(r.choice(('grass','grass','grass','aak','stones','thorn')),x,y,r.uniform(0,360),r.uniform(.75,1.15),0,i)
    else:
        o+=P('khejri',4.6,-3.4,30,1,0,1)+P('khejri',-5.4,-6.4,200,1.1,0,2)+P('dead_tree',3.4,-9.4,10,1.1,0,2)+P('uple_wall',2.75,-.02,0,1,.0,1)+P('mandana',-1.35,-.035,0,1,.95,1)+P('mandana',1.15,-.035,0,.8,1.0,2)+P('charpai_out',-2.55,-1.15,8)+P('firewood',2.45,-.75,85,1,0,1)+P('broom',-.82,-.35,20)+P('basket',1.95,-1.15,0,1,0,1)+P('toran',0,-.12,0,1,1.93)+P('clothesline',-3.9,-3.6,65,1,0,1)+P('goat',3.5,-2.1,-120,1,0,1)+P('wall_ruin',-4.6,-2.4,80,1,0,1)+P('wall_ruin',4.7,-1.2,95,1,0,2)+P('cart',3.4,-6.2,120)+P('trough',-3.2,-5.7,30)+P('haystack',-7.4,-3.2,0,1,0,1)+P('grindstone',-1.75,-.62,0)
        for i in range(30):
            x,y=r.uniform(-8,8),r.uniform(-13,-1.6)
            if abs(x)<1.7 and y>-6: continue
            o+=P(r.choice(('grass','grass','aak','stones')),x,y,r.uniform(0,360),r.uniform(.7,1.1),0,i)
    return o
def room_front():
    md=sets.pm('mud'); wd=sets.pm('wood'); W=2.3; y=-3.78; o=[sets.box('wall',(2*W+.4,.3,2.45),(0,y-.15,1.225),md,.42,0,.03,5,seed=9)]
    o+=[sets.box('wf',(.95,.16,1.95),(.9,y+.04,.95),wd,.8,.015),sets.box('dl',(.80,.08,1.78),(.9,y+.09,.9),sets.pm('bluewood'),1.05,.01)]
    o+=P('shelf_pots',-1.1,y+.02,180,1,1.35,1)+P('trunk',-1.55,-3.25,175)+P('matka_stand',1.95,-2.75,-90)+P('chulha',1.85,-1.25,-90)+P('mat',0,-.62,0)+P('pegs_clothes',-2.29,-.35,90,1,1.55,1)+P('pegs_clothes',2.29,.35,-90,1,1.6,2)+P('basket',-1.95,.15,0,1,0,2)+P('grindstone',-1.75,-2.15,30)+P('mandana',2.29,-.55,-90,.8,.85,3)+P('broom',2.12,-3.2,-60)
    return o
def extra(place):
    """a place that is one file of its own: places/<name>.py"""
    if not os.path.exists(HERE+f'/places/{place}.py'): return None
    import importlib.util as u; sys.modules['lib']=sets; q=u.spec_from_file_location('place_'+place,HERE+f'/places/{place}.py'); m=u.module_from_spec(q); q.loader.exec_module(m); return m
def build(place,light='day'):
    """everything that never moves, as joined objects"""
    out=[]; own=extra(place)
    if own: out=own.build(light)
    elif place in('well','lane'):
        out.append(J(sets.village(),'village')); d=dress_out(False)
        if d: out.append(J(d,'dress'))
    elif place=='house':
        o,L=sets.front(); [bpy.data.objects.remove(x) for _,q in L for x in q]; out+=[J(o,'front'),J(sets.ground(False),'ground')]; h=[]
        for a in((3.8,3.2,2.35,(-9.5,-6.2,0),1.2,True,1,1,True),(4.0,3.2,2.4,(8.6,-8.4,0),-2.1,True,1,2,True),(3.8,3.1,2.4,(-3.4,-14.5,0),2.9,False,1,3),(3.8,3.1,2.4,(5.0,-16.0,0),3.4,True,1,4)): h+=sets.house(*a)
        out.append(J(h,'houses')); d=dress_out(True)
        if d: out.append(J(d,'dress'))
    else:
        out.append(J(sets.room(),'room')); c=J(sets.charpai(),'charpai'); c.rotation_euler=(0,0,math.pi/2); c.location=(-.02,.95,0); out.append(c); d=room_front(); out.append(J(d,'dress'))
    m=sets.M.get('lampglow')
    if m:
        b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); on=light in('dusk','night'); b.inputs['Base Color'].default_value=(.30,.16,.07,1) if on else (.05,.035,.025,1); b.inputs['Emission Color'].default_value=(1,.42,.12,1); b.inputs['Emission Strength'].default_value={'dusk':3,'night':7}.get(light,0)
    return out
if __name__=='__main__':
    # blender -b -P world.py -- well night     saves the place as a .blend (for posing) and a .glb (for the film)
    pl,li=sys.argv[-2:]; bpy.ops.wm.read_factory_settings(use_empty=True); build(pl,li); tri=sum(len(p.vertices)-2 for o in bpy.data.objects if o.type=='MESH' for p in o.data.polygons)
    if li=='day': bpy.ops.wm.save_as_mainfile(filepath=HERE+f'/lib/set_{pl}.blend')
    bpy.ops.export_scene.gltf(filepath=HERE+f'/lib/{pl}_{li}.glb',export_format='GLB',export_image_format='AUTO',export_jpeg_quality=88,export_animations=False,export_yup=True,export_apply=False,export_cameras=False,export_lights=False)
    print('SET',pl,li,tri,'triangles',round(os.path.getsize(HERE+f'/lib/{pl}_{li}.glb')/1e6,1),'MB')
