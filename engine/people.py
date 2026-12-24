# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
# characters, built in code on the MakeHuman base mesh (CC0): body, face shapes, sewn clothes, hair
import bpy, importlib, math, os, sys, numpy as np
from mathutils import Vector, Matrix
HERE=os.path.dirname(os.path.abspath(__file__)); T=HERE+"/tex/"
X=bpy.utils.user_resource("EXTENSIONS").replace("\\","/"); D=X+"/.user/user_default/mpfb/data/"
def svc(m,c): return getattr(importlib.import_module("bl_ext.user_default.mpfb.services."+m),c)
HS=svc("humanservice","HumanService"); TS=svc("targetservice","TargetService"); FS=svc("faceservice","FaceService"); OS_=svc("objectservice","ObjectService")
TD=X+"/user_default/mpfb/data/targets/"
CAST={
 'meera':dict(m=dict(gender=0.12,age=.165,muscle=.45,weight=.46,height=.42,proportions=.6),skin='skin_meera',hair='elvs_double_mh_braid',brow='eyebrow001',
   f={'eyes/*-eye-scale-incr':1.0,'head/head-round':.5,'eyebrows/eyebrows-angle-up':.35,'eyebrows/eyebrows-trans-up':.3,'cheek/*-cheek-volume-incr':.45,'nose/nose-scale-vert-decr':.2,'nose/nose-width2-decr':.2,'mouth/mouth-scale-horiz-decr':.15,'eyes/*-eye-height2-incr':.3},top='mustard',skirt='rust',sleeve=.62,hem=.60),
 'tara':dict(m=dict(gender=0.06,age=.30,muscle=.45,weight=.42,height=.45,proportions=.7),skin='skin_tara',hair='elvs_french_braid_variation',brow='eyebrow001',
   f={'eyes/*-eye-scale-incr':.8,'eyebrows/eyebrows-angle-up':.3,'head/head-oval':.5,'nose/nose-width2-decr':.35,'mouth/mouth-lowerlip-volume-incr':.25,'eyes/*-eye-height2-incr':.2},top='teal',skirt='navy',sleeve=.8,hem=.50),
 'maa':dict(m=dict(gender=0.05,age=.60,muscle=.45,weight=.50,height=.45,proportions=.6),skin='skin_maa',hair='',brow='eyebrow001',
   f={'eyes/*-eye-scale-incr':.65,'eyebrows/eyebrows-angle-up':.55,'head/head-oval':.6,'nose/nose-hump-incr':.15,'nose/nose-width2-decr':.2,'cheek/*-cheek-bones-incr':.35,'eyes/*-eye-bag-incr':.3},top='maroon',skirt='wine',sleeve=.85,hem=.55),
 'girl':dict(m=dict(gender=0.10,age=.155,muscle=.40,weight=.36,height=.40,proportions=.6),skin='skin_girl',hair='',brow='eyebrow001',
   f={'eyes/*-eye-scale-incr':1.25,'head/head-oval':.7,'eyebrows/eyebrows-trans-up':.5,'nose/nose-width2-decr':.45,'mouth/mouth-scale-horiz-decr':.25,'eyes/*-eye-height2-incr':.5},top='pale',skirt='pale2',sleeve=.8,hem=.52),
 'man':dict(m=dict(gender=0.98,age=.68,muscle=.5,weight=.42,height=.5,proportions=.5),skin='skin_man',hair='short02',brow='eyebrow005',f={'head/head-oval':.3},top='white',skirt='white',sleeve=.9,hem=.5),
 'oldman':dict(like='man',m=dict(gender=0.98,age=.93,muscle=.30,weight=.34,height=.44,proportions=.35),skin='skin_oldman',hair='short02',brow='eyebrow005',
   f={'head/head-oval':.45,'nose/nose-hump-incr':.35,'cheek/*-cheek-bones-incr':.55,'eyes/*-eye-bag-incr':.7,'eyebrows/eyebrows-angle-up':.75},top='white',skirt='white',sleeve=.9,hem=.5),
 'dadi':dict(like='maa',m=dict(gender=0.05,age=.92,muscle=.30,weight=.42,height=.34,proportions=.35),skin='skin_dadi',hair='',brow='eyebrow001',
   f={'eyes/*-eye-scale-incr':.45,'eyebrows/eyebrows-angle-up':.5,'head/head-oval':.5,'nose/nose-hump-incr':.2,'cheek/*-cheek-bones-incr':.5,'eyes/*-eye-bag-incr':.7},top='ash',skirt='ash',veil='ash_f',sleeve=.85,hem=.55),
 'boy':dict(like='boy',m=dict(gender=0.92,age=.165,muscle=.45,weight=.44,height=.43,proportions=.6),skin='skin_boy',hair='',brow='eyebrow001',
   f={'eyes/*-eye-scale-incr':.9,'head/head-round':.4,'eyebrows/eyebrows-trans-up':.2,'nose/nose-width2-decr':.1,'eyes/*-eye-height2-incr':.25},top='sky',skirt='khaki',sleeve=.55,hem=.45),
}
def like(n): return CAST[n].get('like',n)
def mat(name,img=None,col=(1,1,1,1),rough=.6,alpha=False,double=False,metal=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value=rough; b.inputs['Base Color'].default_value=col; b.inputs['Metallic'].default_value=metal
    if img:
        t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(img,check_existing=True); nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
        if alpha:
            r=nt.nodes.new('ShaderNodeMath'); r.operation='ROUND'; nt.links.new(t.outputs['Alpha'],r.inputs[0]); nt.links.new((t if alpha=='blend' else r).outputs['Alpha' if alpha=='blend' else 0],b.inputs['Alpha'])
    m.use_backface_culling=not double; return m
def setmat(o,m): o.data.materials.clear(); o.data.materials.append(m); [setattr(p,'material_index',0) for p in o.data.polygons]
def grp(o,prefix):
    ids={g.index for g in o.vertex_groups if g.name.startswith(prefix)}
    return {v.index for v in o.data.vertices if any(g.group in ids and g.weight>.01 for g in v.groups)}
def world(o,name=None):
    dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); return e
def sub(o,verts,name):
    """copy of the faces whose corners are all in verts"""
    n=o.copy(); n.data=o.data.copy(); n.name=name; bpy.context.collection.objects.link(n)
    if n.data.shape_keys:
        bpy.context.view_layer.objects.active=n; n.shape_key_clear() if hasattr(n,'shape_key_clear') else None
    import bmesh
    bm=bmesh.new(); bm.from_mesh(n.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in verts],context='VERTS'); bm.to_mesh(n.data); bm.free(); return n
def cyl_uv(o,ru,vlo,vhi,flip=False):
    me=o.data; uv=me.uv_layers[0] if me.uv_layers else me.uv_layers.new(); 
    for p in me.polygons:
        a=[]; 
        for li in p.loop_indices:
            c=me.vertices[me.loops[li].vertex_index].co; a.append(math.atan2(c.x,-c.y)/(2*math.pi))
        if max(a)-min(a)>.5: a=[x+1 if x<0 else x for x in a]
        for li,x in zip(p.loop_indices,a):
            z=me.vertices[me.loops[li].vertex_index].co.z; uv.data[li].uv=(x*ru,(z-vlo)/(vhi-vlo))
def inflate(o,d,zmin=None):
    me=o.data; n=[v.normal.copy() for v in me.vertices]
    for v,k in zip(me.vertices,n): v.co+=k*(d(v.co) if callable(d) else d)
def smooth(o,it,f=.5,keep=None):
    m=o.modifiers.new('s','SMOOTH'); m.iterations=it; m.factor=f; bpy.context.view_layer.objects.active=o
    with bpy.context.temp_override(object=o): 
        while o.modifiers[0]!=m: bpy.ops.object.modifier_move_up(modifier='s')
        bpy.ops.object.modifier_apply(modifier='s')
from mathutils.bvhtree import BVHTree
def meshobj(name,V,F,UV,rig,W,mt):
    """V verts, F faces, UV per vert, W list of {bone:weight}"""
    me=bpy.data.meshes.new(name); me.from_pydata(V,[],F); uv=me.uv_layers.new()
    for l in me.loops: uv.data[l.index].uv=UV[l.vertex_index]
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); g={}
    for i,w in enumerate(W):
        for b,x in w.items():
            if x>0: g.setdefault(b,o.vertex_groups.new(name=b) if b not in g else g[b]).add([i],x,'REPLACE')
    o.parent=rig; m=o.modifiers.new('arm','ARMATURE'); m.object=rig; me.materials.append(mt); [setattr(p,'use_smooth',True) for p in me.polygons]; return o
def tube(V,F,UV,W,pts,rads,wfn,sides=8,flat=None,ulen=1.0,normals=None):
    base=len(V); n=len(pts); up=Vector((0,0,1))
    for i,p in enumerate(pts):
        t=(pts[min(i+1,n-1)]-pts[max(i-1,0)]).normalized()
        if normals: b=normals[i]-t*normals[i].dot(t); b.normalize(); a=t.cross(b)
        else:
            a=t.cross(Vector((0,1,.02))); a.normalize(); b=a.cross(t)
        r=rads[i]; fl=flat if flat else 1
        for k in range(sides):
            q=2*math.pi*k/sides; V.append(p+a*math.cos(q)*r+b*math.sin(q)*r*fl); UV.append((k/sides*.35+ulen*.37,i/n*2)); W.append(wfn(i/(n-1)))
    for i in range(n-1):
        for k in range(sides): F.append((base+i*sides+k,base+i*sides+(k+1)%sides,base+(i+1)*sides+(k+1)%sides,base+(i+1)*sides+k))
    F.append(tuple(base+k for k in range(sides))[::-1]); F.append(tuple(base+(n-1)*sides+k for k in range(sides)))
def braid(V,F,UV,W,path,r0,turns,wfn):
    n=len(path)
    for s in range(3):
        pts=[];rad=[]
        for i,p in enumerate(path):
            u=i/(n-1); t=(path[min(i+1,n-1)]-path[max(i-1,0)]).normalized(); a=t.cross(Vector((0,1,.02))); a.normalize(); b=a.cross(t)
            ph=u*turns*2*math.pi+s*2*math.pi/3; k=r0*(1-.35*u); pts.append(p+a*math.sin(ph)*k*.95+b*math.sin(2*ph)*k*.42); rad.append(k*.62)
        tube(V,F,UV,W,pts,rad,wfn,8,None,s*.7)
def mkhair(name,b,rig,style,bone,k,matname='hair'):
    ro=random.Random(hash(style)%1000 if False else len(style)); hb=bone('head'); eye=bone('eye.L')
    me=b.data; vs=[v.co for v in me.vertices]; bv=BVHTree.FromPolygons(vs,[tuple(p.vertices) for p in me.polygons])
    top=max(v.z for v in vs); C=Vector((0,eye.y+.082*k*HK[like(name)],eye.z+.018*k)); S=top-C.z
    def d(az,el): return Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))
    def surf(v):
        h=bv.ray_cast(C+v*S*3,-v)[0]; return (h-C).length if h else S
    def hl(az):  # hairline elevation in degrees at |az| degrees
        return float(np.interp(abs(az),[0,16,32,46,58,70,84,98,112,130,150,180],[35,34,30,22,10,-1,-7,-13,-25,-32,-35,-36]))
    V,F,UV,W=[],[],[],[]
    # cap
    na,ne=72,26; idx={}
    for i in range(na):
        az=-180+360*i/na
        for j in range(ne+1):
            el=hl(az)+(90-hl(az))*j/ne; v=d(math.radians(az),math.radians(el)); r=surf(v); g=min(1,j/2.5)
            idx[i,j]=len(V); V.append(C+v*(r+(.0006+.0045*g)*k)); UV.append((i/na*9,j/ne)); W.append({'head':1})
    for i in range(na):
        for j in range(ne): F.append((idx[i,j],idx[(i+1)%na,j],idx[(i+1)%na,j+1],idx[i,j+1]))
    # combed strands from the parting to the gather points
    side={'two':(1,-1),'one':(1,-1),'bun':(1,-1)}[style]
    for s in side:
        gaz,gel=(128,-22) if style=='two' else (168,-26)
        g=d(math.radians(s*gaz),math.radians(gel))
        for q in range(64):
            u=(q+.5)/64; e0=36+u*144           # along the parting, over the crown to the back
            st=d(0,math.radians(e0)) if e0<=90 else d(math.pi,math.radians(180-e0)); st=(st+Vector((s*.012,0,0))).normalized()
            pts=[];nr=[];N=22; om=st.angle(g); lift=.0075+.004*ro.random()
            edge=Vector((s*math.sin(math.radians(62)),-math.cos(math.radians(62)),math.tan(math.radians(20)))).normalized()
            for i in range(N):
                t=i/(N-1); v=(st*math.sin((1-t)*om)+g*math.sin(t*om)).normalized()
                if e0<112:      # the front hair follows the hairline round the temple and over the ear
                    az=gaz*t; el=hl(az)+2.5+max(0,e0-36)*(1-t)**1.15*(1-.25*math.sin(math.pi*t)); w=1 if e0<84 else (112-e0)/28
                    f=d(math.radians(s*az),math.radians(min(89,el))) if e0<=88 else v
                    v=(f*w+v*(1-w)).normalized()
                r=surf(v); pts.append(r); nr.append(v)
            for _ in range(3): pts=[pts[0]]+[max(pts[i],(pts[i-1]+pts[i]+pts[i+1])/3) for i in range(1,N-1)]+[pts[-1]]
            P=[C+v*(r+(lift*min(1,.35+3*i/N))*k) for i,(v,r) in enumerate(zip(nr,pts))]
            tube(V,F,UV,W,P,[.0062*k*(1.15-.35*i/N) for i in range(N)],lambda t:{'head':1},5,.42,ro.random(),nr)
    cap=meshobj(name+'_hair',V,F,UV,rig,W,mat(name+'_hair',T+matname+'.png',rough=.38,double=True))
    # braids
    V,F,UV,W=[],[],[],[]; R=[[],[],[],[]]; sh=bone('upperarm01.L'); nk=bone('neck01'); ch=bone('spine01')
    bodyall=BVHTree.FromPolygons(CL[0],CL[1])
    def bez(cp,n=70):
        out=[]
        for i in range(n):
            t=i/(n-1)*(len(cp)-1); a=min(int(t),len(cp)-2); f=t-a; p0=cp[max(a-1,0)];p1=cp[a];p2=cp[a+1];p3=cp[min(a+2,len(cp)-1)]
            out.append(.5*((2*p1)+(p2-p0)*f+(2*p0-5*p1+4*p2-p3)*f*f+(3*p1-p0-3*p2+p3)*f**3))
        return out
    def push(P,r):
        for _ in range(3):
            for i,q in enumerate(P):
                if i<3: continue
                l,nn,ix,ds=bodyall.find_nearest(q)
                if l is None: continue
                if nn.y>.3 and nn.z<.6: nn=-nn if False else nn
                s_=(q-l).dot(nn)
                if s_<r: P[i]=l+nn*r
            P=[P[0]]+[(P[i-1]+P[i]*2+P[i+1])/4 for i in range(1,len(P)-1)]+[P[-1]]
        return P
    def front(x,z,off):  # a point resting on the clothes in front
        h=bodyall.ray_cast(Vector((x,-2,z)),Vector((0,1,0)))[0]; return Vector((x,(h.y if h else 0)-off,z))
    if style in('two','one'):
        for s in ((1,-1) if style=='two' else (1,)):
            az=128 if style=='two' else 150; v=d(math.radians(s*az),math.radians(-22)); st=C+v*(surf(v)+.012*k); r0=(.0155 if style=='two' else .021)*k
            x=s*(.085 if style=='two' else .075)*k; zt=sh.z+.012*k; h=bodyall.ray_cast(Vector((x*.95,nk.y-.0*k,zt+1)),Vector((0,0,-1)))[0]
            shp=(h if h else Vector((x,nk.y,zt)))+Vector((0,-.015*k,r0*.9)); ln=(.24 if style=='two' else .34)*k
            cp=[st,st+Vector((s*.012*k,.004*k,-.035*k)),Vector((x*.98,shp.y+.012*k,shp.z+.02*k)),front(x,shp.z-.055*k,r0*.9),front(x*.98,shp.z-.055*k-ln*.4,r0*.9),front(x*.95,shp.z-.055*k-ln,r0*.8)]
            wf=lambda t:{'head':max(0,1-t*4.2),'spine01':min(1,t*4.2)}
            pa=push(bez(cp),r0*1.02); braid(V,F,UV,W,pa,r0,7 if style=='two' else 9,wf)
            tip=pa[-1]; 
            for q in range(9):
                a=q*2.4; tube(V,F,UV,W,[tip+Vector((math.cos(a)*r0*.3,math.sin(a)*r0*.3,.01*k)),tip+Vector((math.cos(a)*r0*.6,math.sin(a)*r0*.5,-.02*k)),tip+Vector((math.cos(a)*r0*.35,math.sin(a)*r0*.3,-.05*k))],[r0*.34,r0*.36,r0*.08],lambda t:{'spine01':1},6)
            # red ribbon
            for zz,rr in ((.004,1.15),(-.004,1.2)): tube(*R,[tip+Vector((0,0,(zz+.004)*k)),tip+Vector((0,0,(zz-.004)*k))],[r0*rr*.8]*2,lambda t:{'spine01':1},12)
            for sg in(1,-1):
                lp=[tip+Vector((sg*r0*1.9*math.sin(t*math.pi)*(.6+.4*t),-r0*.8,(-.002+.018*math.sin(t*2*math.pi))*k)) for t in [i/12 for i in range(13)]]; tube(*R,lp,[r0*.30]*13,lambda t:{'spine01':1},6,.35)
                tube(*R,[tip+Vector((sg*r0*.2,-r0*.8,0)),tip+Vector((sg*r0*.9,-r0*.9,-.03*k)),tip+Vector((sg*r0*1.1,-r0*.7,-.055*k))],[r0*.3]*3,lambda t:{'spine01':1},6,.3)
    elif like(name) not in('man','maa','boy'):
        v=d(math.pi,math.radians(-14)); c0=C+v*(surf(v)+.024*k)
        for q in range(5):
            r=.034*k*(1-q*.17); pts=[c0+Vector((math.cos(t)*r,q*.008*k,math.sin(t)*r)) for t in [i/24*2*math.pi for i in range(25)]]; tube(V,F,UV,W,pts,[.0125*k]*25,lambda t:{'head':1},8,None,q*.3)
    out=[cap]
    if V: out.append(meshobj(name+'_braid',V,F,UV,rig,W,mat(name+'_braid',T+matname+'.png',rough=.4,double=True)))
    if R[0]: out.append(meshobj(name+'_ribbon',*R[:3],rig,R[3],mat(name+'_ribbon',col=(.55,.02,.02,1),rough=.55,double=True)))
    return out
import random
HK={'girl':.80,'meera':.80,'tara':.90,'maa':.95,'man':1.0,'boy':.84}; CL=[None,None]; DRAPE=True
def drape(name,rig,b,colliders,bone,k):
    """an odhni: laid over the head and shoulders, then settled by a cloth simulation"""
    eye=bone('eye.L'); nk=bone('neck01'); sh=bone('upperarm01.L'); hip=bone('upperleg01.L'); dg=bpy.context.evaluated_depsgraph_get()
    vv=[];ff=[]
    for o in colliders:
        n0=len(vv); m=o.evaluated_get(dg).data; vv+=[v.co.copy() for v in m.vertices]; ff+=[tuple(i+n0 for i in q.vertices) for q in m.polygons]
    bv=BVHTree.FromPolygons(vv,ff); C=Vector((0,eye.y+.082*k*HK[like(name)],eye.z+.018*k)); top=max(v.co.z for v in b.data.vertices)
    nt,ns=96,60; V=[];UV=[];F=[]; m=.021*k
    def out(P,mar):
        ax=Vector((0,C.y,min(P.z,C.z))) if P.z<C.z else C; d=(P-ax)
        if P.z<nk.z+.03*k: ax=Vector((max(-.11*k,min(.11*k,P.x*.8)),C.y,P.z)); d=P-ax; 
        L=d.length
        if L<1e-5: return P
        d/=L; h=bv.ray_cast(ax+d*.9*k,-d,.9*k)[0]
        return ax+d*max(L,(h-ax).length+mar) if h else P
    def E(t):   # front edge: chest, beside the face, over the parting, and down again
        a=abs(t); s=1 if t>=0 else -1
        z=np.interp(a,[0,.12,.25,.38,.5,.62,.8,1],[top-.004*k,top-.012*k,top-.05*k,eye.z-.01*k,eye.z-.09*k,sh.z+.02*k,sh.z-.09*k,sh.z-.26*k]); x=np.interp(a,[0,.12,.25,.38,.5,.62,.8,1],[0,.045*k,.083*k,.094*k,.098*k,.115*k,.118*k,.112*k])
        y=np.interp(a,[0,.12,.25,.38,.5,.62,.8,1],[C.y-.055*k,C.y-.052*k,C.y-.045*k,C.y-.030*k,C.y-.028*k,C.y-.06*k,C.y-.14*k,C.y-.17*k]); return Vector((s*x,y,z))
    def B(t):   # hem: from beside the hips round the back
        an=t*math.radians(118); r=.27*k; return Vector((math.sin(an)*r,C.y+math.cos(an)*r*.85,hip.z+.02*k+.10*k*abs(t)))
    for j in range(ns):
        s=j/(ns-1)
        for i in range(nt):
            t=2*i/(nt-1)-1; e=E(t); q=B(t); a=abs(t)
            # over the crown and down the back, a curved way
            over=Vector((q.x*.55,C.y+.13*k,np.interp(a,[0,.4,.7,1],[top-.02*k,eye.z,sh.z+.03*k,sh.z-.02*k])))
            P=e*(1-s)**2+over*2*s*(1-s)*1.0+q*s*s; fold=math.sin(t*34)*.012*k*min(1,s*1.6)
            P=out(P,m+.004*k+abs(fold)*.4+fold); V.append(P); UV.append((t*1.35,s*2.4))
    for j in range(ns-1):
        for i in range(nt-1): x=j*nt+i; F.append((x,x+1,x+nt+1,x+nt))
    me=bpy.data.meshes.new(name+'_odhni'); me.from_pydata(V,[],F); uv=me.uv_layers.new()
    for q in me.loops: uv.data[q.index].uv=UV[q.vertex_index]
    o=bpy.data.objects.new(name+'_odhni',me); bpy.context.collection.objects.link(o); smooth(o,8,.5)
    pin=o.vertex_groups.new(name='pin'); pin.add([i for i in range(nt) if abs(2*i/(nt-1)-1)<.42],1,'REPLACE'); cs=[]
    for c in colliders:
        m2=bpy.data.meshes.new_from_object(c.evaluated_get(dg)); q=bpy.data.objects.new('col',m2); bpy.context.collection.objects.link(q)
        if len(m2.polygons)>6000: de=q.modifiers.new('d','DECIMATE'); de.ratio=5000/len(m2.polygons)
        q.modifiers.new('c','COLLISION'); q.collision.thickness_outer=.012*k; q.collision.cloth_friction=30; cs.append(q)
    m=o.modifiers.new('cloth','CLOTH'); st=m.settings; st.quality=5; st.mass=.18; st.tension_stiffness=st.compression_stiffness=16; st.shear_stiffness=7; st.bending_stiffness=.25; st.air_damping=3; st.vertex_group_mass='pin'
    m.collision_settings.distance_min=.005*k; m.collision_settings.collision_quality=2; m.point_cache.frame_start=1; m.point_cache.frame_end=26; sc=bpy.context.scene
    for f in range(1,27): sc.frame_set(f); bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get(); m3=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=m3; [bpy.data.objects.remove(q) for q in cs]; sc.frame_set(1)
    smooth(o,2,.4)
    s=o.modifiers.new('sol','SOLIDIFY'); s.thickness=.003*k; s.offset=0; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='sol')
    o.vertex_groups.clear(); g={n:o.vertex_groups.new(name=n) for n in('head','spine01','spine03')}
    for v in o.data.vertices:
        h=max(0,min(1,(v.co.z-nk.z)/(.10*k))); sp=1-h; lo=max(0,min(1,(nk.z-.12*k-v.co.z)/(.25*k))); g['head'].add([v.index],h,'REPLACE'); g['spine01'].add([v.index],sp*(1-lo),'REPLACE'); g['spine03'].add([v.index],sp*lo,'REPLACE')
    o.parent=rig; a=o.modifiers.new('arm','ARMATURE'); a.object=rig; setmat(o,mat(name+'_odhni',T+CAST[name].get('veil','odhni')+'.png',rough=.8,double=True)); [setattr(p,'use_smooth',True) for p in o.data.polygons]; return o
KEEP='jawOpen mouthSmileLeft mouthSmileRight mouthFrownLeft mouthFrownRight viseme_aa viseme_E viseme_O viseme_U viseme_PP'.split()
def fuzz(name,b,rig,teeth,bone,k):
    """real strands: a white beard and moustache, or a boy's short hair. every strand moves with the skin point it grows from"""
    ro=random.Random(7); me=b.data; me.calc_loop_triangles(); co=[v.co.copy() for v in me.vertices]; no=[v.normal.copy() for v in me.vertices]; tv=[v.co for v in teeth.data.vertices]; mz=sum(v.z for v in tv)/len(tv); my=min(v.y for v in tv); eye=bone('eye.L'); hb=bone('head'); down=Vector((0,0,-1))
    top=max(v.z for v in co)
    def beard(p,n):      # chance to grow here, length, droop
        x,z=abs(p.x)/k,(p.z-mz)/k
        if p.y>my+.075*k: return 0,0,0
        if .009<z<.027 and x<.034 and p.y<my+.02*k: return 1.0,.020+.012*x/.034,.55
        if z<-.013 and z>-.075 and x<.062 and n.z<.55: q=max(0,1-x/.066); return .35+.65*q,.012+.030*q*min(1,(-z-.008)/.03),.8
        if -.07<z<.012 and .036<x<.080: return .40,.010,.6
        return 0,0,0
    def short(p,n):
        z=(p.z-eye.z)/k; front=(p.y-eye.y)/k
        if z>.062-.030*min(1,max(0,front/.06)) and z>.02 or (front>.085 and z>-.045): return 1.0,.026+.016*ro.random(),.25
        return 0,0,0
    fn=beard if name=='oldman' else short; T_=[]; A=[]
    for q in me.loop_triangles:
        a,c,d=q.vertices; m=(co[a]+co[c]+co[d])/3; w,_,_=fn(m,q.normal)
        if w>0: T_.append((a,c,d)); A.append((co[c]-co[a]).cross(co[d]-co[a]).length*w)
    if not T_: print('NO FUZZ',name); return []
    N=2300 if name=='oldman' else 6500; V,F,UV,W=[],[],[],[]; root=[]; gn={g.index:g.name for g in b.vertex_groups}; seg=5
    for a,c,d in ro.choices(T_,A,k=N):
        u,v=ro.random(),ro.random(); u,v=(1-u,1-v) if u+v>1 else (u,v); p=co[a]*(1-u-v)+co[c]*u+co[d]*v; n=(no[a]*(1-u-v)+no[c]*u+no[d]*v).normalized(); w,L,g=fn(p,n)
        if w<=0: continue
        L*=k*ro.uniform(.65,1.25); r=max(((1-u-v,a),(u,c),(v,d)))[1]
        if name=='boy': run=Vector((p.x*.6,(p.y-hb.y-.02*k)*.35-.5*(p.y<hb.y),-.35)); f=(run-n*run.dot(n)); f=(f.normalized()+Vector((ro.uniform(-.5,.5),ro.uniform(-.5,.5),ro.uniform(-.2,.4)))*.7).normalized(); lift=.55
        else: side=Vector((math.copysign(1,p.x) if abs(p.x)>.002*k else ro.choice((-1,1)),0,-.55)) if (p.z-mz)>.005*k else Vector((p.x*3,-.12,-1)); f=(side-n*side.dot(n)*.8).normalized(); f=(f+Vector((ro.uniform(-.3,.3),ro.uniform(-.3,.3),ro.uniform(-.2,.2)))).normalized(); lift=.42
        s=f.cross(n).normalized(); s=(s*ro.uniform(.5,1)+n*ro.uniform(-.5,.5)).normalized(); wd=(.0011 if name=='oldman' else .0015)*k; bs=len(V); q=ro.random()
        for i in range(seg+1):
            e=i/seg; c_=p-n*.001*k+(f*(e)+n*lift*e*(1-.55*e)+down*g*e*e*.55)*L; h=wd*(1-.85*e**2); V+=[c_-s*h,c_+s*h]; UV+=[(q,e),(q+.004,e)]; ws=sorted(((x.weight,gn[x.group]) for x in me.vertices[r].groups if gn[x.group] in rig.data.bones),reverse=True)[:4]; W+=[{y:x for x,y in ws}]*2; root+=[r]*2
            if i: j=bs+i*2; F.append((j-2,j-1,j+1,j)); F.append((j,j+1,j-1,j-2))
    # both sides are drawn, so back faces get their own points
    V2=len(V); F=[f if i%2==0 else tuple(x+V2 for x in f) for i,f in enumerate(F)]; V=V+V; UV=UV+UV; W=W+W; root=root+root
    o=meshobj(name+('_beard' if name=='oldman' else '_locks_hair'),V,F,UV,rig,W,mat(name+('_beard' if name=='oldman' else '_locks_hair'),T+('hair_white' if name=='oldman' else 'hair')+'.png',rough=.7,double=True))
    kb=me.shape_keys.key_blocks if me.shape_keys else []; o.shape_key_add(name='Basis')
    for q in kb:
        if q.name.replace('!ex-','') not in KEEP: continue
        dl={r:q.data[r].co-kb[0].data[r].co for r in set(root)}
        if max((x.length for x in dl.values()),default=0)<.0004: continue
        s=o.shape_key_add(name=q.name,from_mix=False)
        for i,r in enumerate(root):
            x=dl[r]
            if x.length>1e-6: s.data[i].co=o.data.vertices[i].co+x
    print('FUZZ',name,len(F),'faces',len(o.data.shape_keys.key_blocks),'keys'); return [o]
def turban(name,b,rig,bone,k):
    eye=bone('eye.L'); V,F,UV,W=[],[],[],[]; c=Vector((0,eye.y+.085*k,eye.z+.062*k))
    for q in range(9):
        a0=q*.9; tl=.28*math.sin(q*1.7); r=(.088-.0085*max(0,q-3))*k; z=(q*.0085-.008)*k
        pts=[c+Vector((math.cos(t)*r*.86,math.sin(t)*r*1.08,z+tl*.05*k*math.sin(t+a0))) for t in [i/40*2*math.pi for i in range(41)]]; tube(V,F,UV,W,pts,[.0145*k]*41,lambda t:{'head':1},10,1.0,q*.2,[ (p-c).normalized() for p in pts])
    V2=len(V); return meshobj(name+'_turban',V,F,UV,rig,W,mat(name+'_turban',T+'white_f.png',rough=.9,double=True))
def bangles(name,rig,bone,k,n,col):
    V,F,UV,W=[],[],[],[]
    for s in('L','R'):
        w=bone('wrist.'+s); e=bone('lowerarm02.'+s); ax=(e-w).normalized(); a=ax.cross(Vector((0,1,0))).normalized(); bb=ax.cross(a)
        for q in range(n):
            c=w+ax*(.012+.0095*q)*k; r=(.0275+.0006*q)*k; pts=[c+a*math.cos(t)*r+bb*math.sin(t)*r*.92 for t in [i/20*2*math.pi for i in range(21)]]
            tube(V,F,UV,W,pts,[.0033*k]*21,lambda t,s=s:{'lowerarm02.'+s:1},6,1.0,0,[(p-c).normalized() for p in pts])
    return meshobj(name+'_bangles',V,F,UV,rig,W,mat(name+'_bangles',col=col,rough=.28,metal=1))
def neckcut(o,bone,k):
    # a round open neckline, its edge pulled onto a clean ellipse
    import bmesh; n=bone('neck01'); bm=bmesh.new(); bm.from_mesh(o.data); cz=n.z+.012*k; A,B,cy=.076*k,.080*k,n.y-.014*k
    e=lambda c:math.hypot(c.x/A,(c.y-cy)/B)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z>cz-.075*k and e(v.co)<1],context='VERTS')
    for v in bm.verts:
        if v.is_boundary and v.co.z>cz-.11*k and e(v.co)<2.6 and abs(v.co.x)<.13*k:
            q=e(v.co); v.co.x/=q; v.co.y=cy+(v.co.y-cy)/q
    bm.to_mesh(o.data); bm.free()
def piping(name,o,rig,bone,k,col):
    n=bone('neck01'); me=o.data; cnt={}
    for q in me.polygons:
        for e_ in q.edge_keys: cnt[e_]=cnt.get(e_,0)+1
    vs={i for e_,c in cnt.items() if c==1 for i in e_ if me.vertices[i].co.z>n.z-.12*k and abs(me.vertices[i].co.x)<.10*k}
    cy=n.y-.014*k; P=sorted([me.vertices[i].co.copy() for i in vs],key=lambda c:math.atan2(c.x,-(c.y-cy)))
    if len(P)<6: return None
    for _ in range(4): P=[(P[i-1]+P[i]*2+P[(i+1)%len(P)])/4 for i in range(len(P))]
    P=P+[P[0],P[1]]; V,F,UV,W=[],[],[],[]; tube(V,F,UV,W,P,[.0058*k]*len(P),lambda t:{'spine01':1},8)
    return meshobj(name+'_piping',V,F,UV,rig,W,mat(name+'_piping',col=col,rough=.7))
def build(name,loc=(0,0,0)):
    c=CAST[name]; kd=like(name); md=TS.get_default_macro_info_dict(); md.update(c['m']); md['race']={'asian':.45,'caucasian':.42,'african':.13}; md['cupsize']=.35 if kd!='maa' else .5
    b=HS.create_human(macro_detail_dict=md); b.name=name
    for k,v in c['f'].items():
        for s in (('l','r') if '*' in k else ('',)):
            TS.load_target(b,TD+k.replace('*',s)+'.target.gz',weight=v)
    TS.bake_targets(b); rig=HS.add_builtin_rig(b,"default"); rig.name=name+'_rig'
    FS.load_targets(b,load_microsoft_visemes=False,load_meta_visemes=True,load_arkit_faceunits=True)
    import glob
    def asset(kind,n,t): return HS.add_mhclo_asset(glob.glob(D+f"{kind}/{n}/*.mhclo")[0],b,asset_type=t,subdiv_levels=0)
    eye=asset('eyes','high-poly','Eyes'); teeth=asset('teeth','teeth_base','Teeth'); tongue=asset('tongue','tongue01','Tongue')
    brow=asset('eyebrows',c['brow'],'Eyebrows'); lash=asset('eyelashes','eyelashes01','Eyelashes')
    FS.interpolate_targets(b)
    setmat(b,mat(name+'_skin',T+c['skin']+'.png',rough=.52)); setmat(eye,mat(name+'_eye',D+'eyes/materials/brown_eye.png',rough=.08,alpha='blend'))
    setmat(teeth,mat(name+'_teeth',D+'teeth/teeth_base/teeth.png',rough=.25)); setmat(tongue,mat(name+'_tongue',D+'tongue/tongue01/tongue01_diffuse.png',rough=.4))
    bi=glob.glob(D+f"eyebrows/{c['brow']}/*.png")[0]; setmat(brow,mat(name+'_brow',bi,rough=.8,alpha='blend',double=True))
    setmat(lash,mat(name+'_lash',D+'eyelashes/eyelashes01/eyelashes01.png',rough=.8,alpha='blend',double=True))
    # --- clothes from the base mesh's own cloth helpers
    H=max(v.co.z for v in b.data.vertices if v.index in grp(b,'body') ) if False else rig.dimensions.z
    bone=lambda n:rig.data.bones[n].head_local
    hipz=bone('upperleg01.L').z; kneez=bone('lowerleg01.L').z; ank=bone('foot.L').z; shz=bone('upperarm01.L').z; nz=bone('neck01').z
    el=bone('lowerarm01.L'); wr=bone('wrist.L'); sh=bone('upperarm01.L')
    tg=grp(b,'helper-tights'); sk=grp(b,'helper-skirt')
    armdir=(wr-sh).normalized(); L=(wr-sh).length
    def armt(co): q=Vector((abs(co.x),co.y,co.z))-sh; return q.dot(armdir)/L
    cut=c['sleeve']
    keep={i for i in tg if (b.data.vertices[i].co.z>hipz-.02) and (abs(b.data.vertices[i].co.x)<sh.x or armt(b.data.vertices[i].co)<cut)}
    top=sub(b,keep,name+'_top'); 
    skz=[b.data.vertices[i].co.z for i in sk]; s0,s1=min(skz),max(skz)
    skirt=sub(b,sk,name+'_skirt'); tail=sub(b,{i for i in sk if b.data.vertices[i].co.z>s1-(s1-s0)*c['hem']},name+'_tail')
    k0=rig.dimensions.z/1.6; b_clothes=[(top,.014),(skirt,.012),(tail,.022)]
    for o,d in b_clothes:
        m=o.modifiers
        for x in list(m):
            if x.type!='ARMATURE': m.remove(x)
        s=m.new('sub','SUBSURF'); s.levels=2 if o is not top else 1; s.render_levels=s.levels
        bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_move_to_index(modifier='sub',index=0); bpy.ops.object.modifier_apply(modifier='sub')
    smooth(top,6); neckcut(top,bone,k0); inflate(top,lambda co:.012+.010*max(0,min(1,armt(co))) if abs(co.x)>sh.x else .012)
    def flare(o,np_,amp,wide,zlow,zhigh,r0):
        for v in o.data.vertices:
            t=max(0,min(1,(zhigh-v.co.z)/(zhigh-zlow))); a=math.atan2(v.co.x,v.co.y); cx,cy=0,ctr.y
            dx,dy=v.co.x-cx,v.co.y-cy; r=math.hypot(dx,dy) or 1; f=(np_*a)
            k=r+r0+wide*t**.9+amp*t**.8*(math.sin(f)+.35*math.sin(2.7*f+1.3))
            v.co.x=cx+dx/r*k; v.co.y=cy+dy/r*k
    ctr=(bone('upperleg01.L')+bone('upperleg01.R'))/2; k=rig.dimensions.z/1.6
    smooth(skirt,8); smooth(tail,8)
    flare(skirt,26,.020*k,(.10 if kd not in('man','boy') else .0)*k,s0,s1,.006); flare(tail,14,.012*k,(.075 if kd not in('man','boy') else .02)*k,s1-(s1-s0)*c['hem'],s1,.020)
    lo=min(v.co.z for v in skirt.data.vertices); sc=(s1-(ank-.02*k))/(s1-lo)
    for v in skirt.data.vertices: v.co.z=s1-(s1-v.co.z)*sc
    cyl_uv(skirt,4,min(v.co.z for v in skirt.data.vertices),min(v.co.z for v in skirt.data.vertices)+.62*k); tl=min(v.co.z for v in tail.data.vertices)
    cyl_uv(tail,3,tl,tl+.6*k); cyl_uv(top,3,tl,tl+.6*k)
    for o,t in ((top,c['top']+'_f'),(tail,c['top']),(skirt,c['skirt'])):
        setmat(o,mat(o.name,T+t+'.png',rough=.86,double=True)); [setattr(p,'use_smooth',True) for p in o.data.polygons]
    # the body under the clothes is removed: only head, neck, forearms, hands and feet stay
    import bmesh
    body=grp(b,'body'); nk=bone('neck01')
    def vis(co):
        if abs(co.x)>sh.x*.9 and armt(co)>cut-.12: return True
        if co.z<ank+.10*k: return True
        return co.z>nk.z-.10*k and abs(co.x)<.125*k
    kill=[v.index for v in b.data.vertices if v.index not in body or not vis(v.co)]
    bpy.context.view_layer.objects.active=b
    for x in list(b.modifiers):
        if x.type=='MASK': b.modifiers.remove(x)
    bm=bmesh.new(); bm.from_mesh(b.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[bm.verts[i] for i in kill],context='VERTS'); bm.to_mesh(b.data); bm.free()
    for o in [b,eye,teeth,tongue,brow,lash]: [setattr(p,'use_smooth',True) for p in o.data.polygons]
    vv=[];ff=[]
    for o in (top,tail,skirt):
        n0=len(vv); vv+=[v.co.copy() for v in o.data.vertices]; ff+=[tuple(i+n0 for i in q.vertices) for q in o.data.polygons]
    CL[0],CL[1]=vv,ff; ex=mkhair(name,b,rig,{'meera':'two','tara':'one','maa':'bun','man':'bun','boy':'bun','girl':'two'}[kd],bone,k,'hair_white' if name in('oldman','dadi') else 'hair_grey' if kd=='man' else 'hair_wet' if kd=='girl' else 'hair')
    if kd=='maa' and DRAPE:
        import act; q=rig.data.bones['upperarm01.L'].head_local
        for sd,x in(('L',1),('R',-1)): act.arm(rig,sd,(x*.155*k,q.y-.03*k,q.z-.52*k),(x*.4,1,-.3))
        ex.append(drape(name,rig,b,[b,ex[0],top,tail],bone,k)); act.rest(rig)
    pc={'girl':(.30,.30,.27,1),'meera':(.42,.05,.03,1),'tara':(.72,.42,.1,1),'maa':(.72,.40,.09,1),'man':(.6,.56,.48,1),'boy':(.16,.22,.30,1)}[kd]; pi_=piping(name,top,rig,bone,k,pc)
    if pi_: ex.append(pi_)
    if kd=='man': ex.append(turban(name,b,rig,bone,k))
    if kd not in('man','boy'): ex.append(bangles(name,rig,bone,k,{'meera':3,'tara':4,'maa':7,'girl':1}[kd],(.95,.93,.86,1) if kd=='maa' else (.83,.55,.2,1)))
    if name=='boy': [bpy.data.objects.remove(o) for o in ex if o.name.endswith('_hair')]; ex=[o for o in ex if 'boy' in repr(o) and 'removed' not in repr(o)]      # the strands are his hair, no cap under them
    if name in('oldman','boy'): ex+=fuzz(name,b,rig,teeth,bone,k)
    rig.location=loc
    return dict(name=name,rig=rig,body=b,eye=eye,extra=ex,teeth=teeth,brow=brow,lash=lash,top=top,skirt=skirt,tail=tail,H=rig.dimensions.z)
