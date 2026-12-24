# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
# blender -b -P bake.py -- <work folder> look|glb <shot ids...>
#   look: one small picture of each shot, drawn on the processor      glb: the files the film engine plays
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from shot import *
import numpy as np
from mathutils import Quaternion
from core.vec import Q as _Q
XQ=_Q()
a=sys.argv[sys.argv.index('--')+1:]; WD,MODE,IDS=a[0],a[1],a[2:]; PLAN={d['id']:d for d in json.load(open(WD+'/plan.json',encoding='utf-8'))}; LD=json.load(open(WD+'/lips.json')); OUT=WD+'/film/media/'
def link(o,m): bpy.context.scene.collection.objects.link(o); return o
def small(sun=False):
    for m in bpy.data.materials:      # a mouth is wet, but it must not mirror the sky
        if sun and m.use_nodes and m.name.endswith(('_hair','_braid')):      # in hard window light oiled hair would look like a bald spot
            for n in m.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED': n.inputs['Roughness'].default_value=.58; n.inputs['Specular IOR Level'].default_value=.09
        elif m.use_nodes and m.name.endswith(('_hair','_braid')):
            for n in m.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED': n.inputs['Roughness'].default_value=max(.46,n.inputs['Roughness'].default_value); n.inputs['Specular IOR Level'].default_value=.22
        if m.use_nodes and m.name.endswith(('_teeth','_tongue')):
            for n in m.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED': n.inputs['Roughness'].default_value=.75; n.inputs['Specular IOR Level'].default_value=.12
    for m in bpy.data.materials:      # the old have grey brows
        if m.use_nodes and m.name.startswith(('oldman_brow','dadi_brow')):
            for n in m.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED':
                    for l in list(n.inputs['Base Color'].links): m.node_tree.links.remove(l)
                    n.inputs['Base Color'].default_value=(.62,.60,.56,1)
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.node_tree else []):
            if n.type=='TEX_IMAGE' and n.image and 'brown_eye' in n.image.filepath: n.image=bpy.data.images.load(HERE+'/tex/eye_dark.png',check_existing=True)
        if not m.node_tree or any(n.type=='MATH' for n in m.node_tree.nodes): continue
        for n in m.node_tree.nodes:
            if n.type=='TEX_IMAGE' and n.image:
                f=HERE+'/tex/j/'+os.path.splitext(os.path.basename(n.image.filepath.replace('\\','/')))[0]+'.jpg'
                if os.path.exists(f): n.image=bpy.data.images.load(f,check_existing=True)
def aimcam(co,c,cam): p,q,l,_=cam; co.location=p; co.rotation_euler=(q-p).to_track_quat('-Z','Y').to_euler(); c.lens=l
def look(d,k):
    sc=bpy.context.scene; S=Shot(d,LD); small(); sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=int(os.environ.get('SPP','8')); sc.cycles.use_denoising=True; sc.cycles.max_bounces=4; sc.cycles.diffuse_bounces=2; sc.cycles.transparent_max_bounces=10; sc.render.threads_mode='FIXED'; sc.render.threads=3; W=int(os.environ.get('W','480')); sc.render.resolution_x=W; sc.render.resolution_y=W*9//16; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=90
    li=d['light']; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; rm=S.set=='room'
    amb,st,sun=dict(day=((.50,.62,.80),1.0,((52,-48),(1,.87,.68),4.4)),dawn=((.52,.50,.62),.8,((76,-60),(1,.70,.45),3.2)),dusk=((.40,.36,.50),.75,((74,-62) if S.set=='house' else (66,148),(1,.56,.30),3.4)),night=((.07,.11,.24),.6,((52,52),(.50,.66,1),1.7)))[li]
    if rm: amb,st=((.14,.18,.30),.9) if li=='night' else ((.45,.46,.52),.8)
    bg.inputs[0].default_value=(*amb,1); bg.inputs[1].default_value=st
    def lamp(t,p,e,c,sz=.05,to=None,**kw):
        l=bpy.data.lights.new('l',t); l.energy=e; l.color=c; o=link(bpy.data.objects.new('l',l),0); o.location=p
        if t=='SUN': l.angle=.03
        elif t=='SPOT': l.spot_size=.7; l.shadow_soft_size=.25
        else: l.shadow_soft_size=sz
        if to is not None: o.rotation_euler=(V3(to)-V3(p)).to_track_quat('-Z','Y').to_euler()
        return o
    if not rm: o=lamp('SUN',(0,0,9),sun[2],sun[1]); o.rotation_euler=(rad(sun[0][0]),0,rad(sun[0][1]))
    else:
        lamp('POINT',(-.09,1.48,1.58),15,(1,.50,.18),.03); lamp('POINT',(-1.25,-1.35,1.65),110,(1,.66,.42),.45); lamp('SPOT',(2.2,4.6,3.6),420 if li=='night' else 260,(.45,.62,1) if li=='night' else (1,.86,.66),to=(.4,.2,.6))
    c=bpy.data.cameras.new('c'); co=link(bpy.data.objects.new('c',c),0); sc.camera=co; TS=[float(x) for x in os.environ.get('AT','.45').split(',')]
    lp=[]
    if S.key is not None and li!='day': p0=S.cam((S.t0+S.t1)/2)[0]; v=(p0-S.key); v.z=0; v=Matrix.Rotation(rad(48),3,'Z')@v.normalized(); lamp('POINT',S.key+v*1.1+V3((0,0,.45)),24 if (li=='night' and not rm) else 9,(.62,.76,1) if (li=='night' and not rm) else (1,.78,.58),.35)
    for i,u in enumerate(TS):
        T=S.t0+(S.t1-S.t0)*u; S.frame(T); [bpy.data.objects.remove(x) for x in lp]; lp=[lamp('POINT',q,26,(1,.55,.22),.04) for q in S.lamps]; aimcam(co,c,S.cam(T)); sc.render.filepath=f"{WD}/look/{d['id']}{'_'+str(i) if len(TS)>1 else ''}.jpg"; bpy.ops.render.render(write_still=True)
    print('LOOK',d['id'],d['f'],'cost',S.cost,round(time.time()-T0,1),flush=True)
def save(name,anim,obs):
    for o in bpy.data.objects: o.select_set(o in obs)
    bpy.ops.export_scene.gltf(use_selection=True,filepath=OUT+name+'.glb',export_format='GLB',export_image_format='AUTO',export_jpeg_quality=88,export_animations=anim,export_animation_mode='SCENE',export_force_sampling=True,export_frame_range=True,export_anim_slide_to_zero=True,export_morph=False,export_skins=True,export_influence_nb=4,export_yup=True,export_apply=False,export_cameras=False,export_lights=False,export_def_bones=False,export_optimize_animation_size=True,export_tangents=False)
def glb(d,k):
    """the staging is the shared one (core/), the same at every level; here it moves the full rigs and becomes files for the film engine"""
    import facebones; from core.shot import Shot as Stage; from core.out import Y,place
    from core.places import LOOKS,LAMP
    S=Stage(d,LD); N=S.N; sc=bpy.context.scene; sc.render.fps=24; sc.frame_start=0; sc.frame_end=N; W=list(S.C); H={w:Ch(w,S.C[w].src,S.C[w].tint) for w in W}
    for h in H.values():
        for o in h.obs:
            for m in o.modifiers: m.show_viewport=False
        for pb in h.rig.pose.bones: pb.rotation_mode='QUATERNION'
    skip={w:{b.name for b in H[w].rig.data.bones['head'].children_recursive if not b.name.startswith('eye.')} for w in W}; vals={}; prev={}; cam=[]; lamps=[]; beams=[]; glow=[]; items={}
    for w in W:
        mv={H[w].rig.data.bones[n].name for n in S.C[w].P.names if n in H[w].rig.data.bones}; lost=[n for n in S.C[w].P.names if n not in mv]
        if lost: raise RuntimeError(f'{w}: bones differ, pack the person again: {lost[:4]}')
    def turned(q,i):
        q=Quaternion((q.w,q.x,q.y,q.z))
        if i in prev and q.dot(prev[i])<0: q.negate()
        prev[i]=q; return q
    for f in range(N+1):
        T=S.t0+f/24; S.frame(T)
        for w in W:
            c=S.C[w]; h=H[w]; r=h.rig; r.location=tuple(c.W.p); r.rotation_quaternion=turned(c.W.q,(w,)); r.keyframe_insert('location',frame=f); r.keyframe_insert('rotation_quaternion',frame=f)
            for n,b in zip(c.P.names,c.basis):
                if n in skip[w]: continue
                pb=r.pose.bones[n]
                if b is None: pb.rotation_quaternion=turned(XQ,(w,n)); pb.location=(0,0,0)
                else: pb.rotation_quaternion=turned(b.q,(w,n)); pb.location=tuple(b.p)
                pb.keyframe_insert('rotation_quaternion',frame=f)
                if n=='root' or (b is not None and b.p.length>1e-5): pb.keyframe_insert('location',frame=f)
            h.F=c.F; h.apply()
            for o in h.keyed:
                for kb in o.data.shape_keys.key_blocks[1:]: vals.setdefault((o.name,kb.name),[0]*(N+1))[f]=kb.value
        for i,(x,s) in S.things.items(): items.setdefault(i,[]).append(spot(place(x,s)))
        p,q,l,fo=S.cam(T); cam.append([Y(p),Y(q),round(2*math.atan(18/l*9/16),5),round(fo,3)]); lamps.append([Y(x) for x in S.lamps]); beams.append([Y(p)+Y(v) for p,v in S.beams]); glow.append(S.glow(T))
    for h in H.values(): facebones.convert(h,vals,N); facebones.mouth(h.obs,h.rig)
    for h in H.values():
        for o in h.obs:
            for m in o.modifiers: m.show_viewport=True
    small(S.inside and d['light'] in('day','dawn')); files=[]
    for i,h in enumerate(H.values()):
        ob=[h.rig]+[o for o in h.obs if o.name in sc.objects]; ob+=[o for o in sc.objects if o.type=='MESH' and o.parent==h.rig and o not in ob]; ob=[o for o in ob if not (d['f']=='up' and any(x in o.name for x in ('skirt','tail')))]   # from inside the well a skirt would show through the wall
        n=f"s{d['id']}_{i}"; save(n,True,ob); files.append([n,True])
    made=[]
    for m in S.made:
        me=bpy.data.meshes.new(m.name); me.from_pydata([tuple(map(float,v)) for v in m.P],[],[tuple(map(int,v)) for v in np.asarray(m.F).reshape(-1,3)]); u=me.uv_layers.new(name='uv')
        for l in me.loops: u.data[l.index].uv=tuple(map(float,m.UV[l.vertex_index]))
        for q in me.polygons: q.use_smooth=True
        me.materials.append(sets.pm(m.mat,.9)); made.append(link(bpy.data.objects.new(m.name,me),0))
    if made: n=f"s{d['id']}_made"; save(n,False,made); files.append([n,False])
    json.dump(dict(f0=d['f0'],n=N,set=S.set,place=d['place'],light=d['light'],f=d['f'],thing=d.get('thing',''),key=(Y(S.key) if S.key is not None else None),files=files,cam=cam,lamps=lamps if any(lamps) else [],beams=beams if any(beams) else [],glow=glow,inside=S.inside,look=LOOKS.get(S.set,''),shine=[Y(x) for x in LAMP.get(S.set,[])],
        items=[dict(prop=a[0],at=v) for a,v in items.items()],still=[dict(prop=n,at=spot(place(x,s))) for n,x,s in S.still],well=S.set=='well'),open(f"{WD}/film/cam{d['id']}.json",'w'))
    print('GLB',d['id'],N,'frames cost',S.cost,round(time.time()-T0,1),flush=True)
def spot(a):
    """turn as x y z w, then place, then size  ->  place, angles round x y z, size"""
    x,y,z,w=a[:4]; m=Quaternion((w,x,y,z)).to_matrix(); b=math.asin(max(-1,min(1,m[0][2])))
    e=(math.atan2(-m[1][2],m[2][2]),b,math.atan2(-m[0][1],m[0][0])) if abs(m[0][2])<.999999 else (math.atan2(m[2][1],m[1][1]),b,0)
    return [round(float(v),5) for v in (*a[4:7],*e,*a[7:10])]
for k in IDS:
    T0=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sets.M.clear(); bpy.context.scene.collection
    try: (look if MODE=='look' else glb)(PLAN[k],k)
    except Exception as e:
        import traceback; tb=traceback.extract_tb(e.__traceback__); print('FAIL',k,type(e).__name__,e,'|',' < '.join(f'{x.name}:{x.lineno}' for x in tb[-3:]),flush=True)
