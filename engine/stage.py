# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
# the stage: loads the cast, acts every shot as a function of time
import bpy, math, os, sys, json, ctypes, random
from mathutils import Vector, Matrix, Euler, Quaternion, noise
from mathutils.bvhtree import BVHTree
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import act, sets
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
def K(t,*k):
    if t<=k[0][0]: return k[0][1]
    for (a,x),(b,y) in zip(k,k[1:]):
        if t<=b: u=(t-a)/(b-a); u=u*u*(3-2*u); return x+(y-x)*u if not isinstance(x,(tuple,list)) else tuple(p+(q-p)*u for p,q in zip(x,y))
    return k[-1][1]
def mixf(a,b,u): return {k:a.get(k,0)*(1-u)+b.get(k,0)*u for k in set(a)|set(b)}
class Ch:
    def __init__(s,name,src,tint=None):
        with bpy.data.libraries.load(HERE+f'/lib/c_{src}.blend') as (f,t): t.objects=[o for o in f.objects]
        obs=[o for o in t.objects if o]; [bpy.context.collection.objects.link(o) for o in obs if o.name not in bpy.context.collection.objects and o.type in('MESH','ARMATURE')]
        s.name=name; s.src=src; s.rig=next(o for o in obs if o.type=='ARMATURE'); s.rig.name=name; s.obs=[o for o in obs if o.type=='MESH']; s.keyed=[o for o in s.obs if o.data.shape_keys]
        s.k=s.rig.dimensions.z/1.6; s.H=s.rig.dimensions.z; b=s.rig.data.bones; s.B=lambda n:b[n].head_local.copy(); s.sh=s.B('upperarm01.L'); s.hd=s.B('head'); s.hip=s.B('upperleg01.L').z; s.seed=sum(map(ord,name)); s.rig.rotation_mode='QUATERNION'
        for pb in s.rig.pose.bones: pb.rotation_mode='QUATERNION'
        s.P={'meshes':s.keyed}; s.F={}
        for i in(1,2,3,4,5):
            for sd in 'LR':
                for j in(1,2,3):
                    q=s.rig.pose.bones.get(f'finger{i}-{j}.{sd}'); 
                    if q: q.rotation_mode='XYZ'
        if tint:
            for o in s.obs:
                for m in o.data.materials:
                    for n in m.node_tree.nodes:
                        if n.type=='TEX_IMAGE' and os.path.exists(HERE+f'/tex/{tint}_'+os.path.basename(n.image.filepath.replace('\\','/'))): n.image=bpy.data.images.load(HERE+f'/tex/{tint}_'+os.path.basename(n.image.filepath.replace('\\','/')))
    def at(s,x,y,z=0,yaw=0,lie=False): s.rig.location=(x,y,z); s.rig.rotation_quaternion=Euler((math.radians(-90) if lie else 0,0,math.radians(yaw)),'XYZ').to_quaternion(); s.W=Matrix.LocRotScale(s.rig.location,s.rig.rotation_quaternion,None)
    def loc(s,p): return s.W.inverted()@Vector(p)
    def rest(s):
        for b in s.rig.pose.bones: b.matrix_basis=Matrix.Identity(4)
        s.F={}
    def idle(s,t,amp=1):
        r=s.rig; n=lambda f,q:noise.noise((t*f,s.seed*1.37+q,0)); act.turn(r,'spine03',n(.25,1)*1.2*amp,math.sin(t*2*math.pi/3.6+s.seed)*.7*amp,n(.2,2)*.8*amp)
    def arms(s,spread=.250,fw=-.07,curl=.32):
        k=s.k
        for sd,x in(('L',1),('R',-1)): act.arm(s.rig,sd,(x*spread*k,s.sh.y+fw*k,s.sh.z-.50*k),(x*.9,.8,-.2),point=(x*.05,-.12,-1)); act.curl(s.rig,sd,curl)
    def hand(s,sd,p,pole=None,point=None,curl=.35,roll=0): act.arm(s.rig,sd,s.loc(p),pole or ((.7 if sd=='L' else -.7),.5,-1),None if point is None else (s.W.to_3x3().inverted()@Vector(point)),roll); act.curl(s.rig,sd,curl)
    def look(s,p,w=.65,eyes=1,extra=(0,0,0)):
        q=s.loc(p); act.bpy.context.view_layer.update(); h=s.rig.pose.bones['head'].matrix.translation+Vector((0,-.05,.06))*s.k; d=q-h; yaw=math.degrees(math.atan2(d.x,-d.y)); pit=-math.degrees(math.atan2(d.z,math.hypot(d.x,d.y))); yaw=max(-75,min(75,yaw)); pit=max(-50,min(55,pit))
        act.turn(s.rig,'neck01',yaw*w*.35+extra[0]*.4,pit*w*.35+extra[1]*.4,extra[2]*.4); act.turn(s.rig,'head',yaw*w*.65+extra[0]*.6,pit*w*.65+extra[1]*.6,extra[2]*.6)
        ey=max(-26,min(26,yaw*(1-w)))*eyes; ep=max(-18,min(20,pit*(1-w)))*eyes
        for e in('eye.L','eye.R'): act.turn(s.rig,e,ey,ep)
        if ep>0: s.F['eyeLookDownLeft']=s.F['eyeLookDownRight']=min(1,ep/22)
    def face(s,*parts):
        for d in parts:
            for a,b in d.items(): s.F[a]=s.F.get(a,0)+b
    def blink(s,t,every=3.1,off=0):
        u=((t+off+s.seed*.37)%every); v=max(0,1-abs(u-.09)/.09); s.F['eyeBlinkLeft']=max(s.F.get('eyeBlinkLeft',0),v); s.F['eyeBlinkRight']=max(s.F.get('eyeBlinkRight',0),v)
    def lips(s,T,amt=.78):
        for a,b in LIP(T).items(): s.F[a]=s.F.get(a,0)+b*amt
    def apply(s): act.face(s.P,s.F)
    def sit(s,seat,floor=0,fw=.0):
        """thighs forward, shins down; the hips come to seat height"""
        for sd,x in(('L',1),('R',-1)): act.aim(s.rig,'upperleg01.'+sd,(x*.14,-1,-.12)); act.aim(s.rig,'lowerleg01.'+sd,(x*.03,-.06,-1)); act.aim(s.rig,'foot.'+sd,(x*.05,-1,-.35))
        s.rig.location.z=seat-s.hip+.055*s.k; s.W=Matrix.LocRotScale(s.rig.location,s.rig.rotation_quaternion,None)
    def walk(s,t,sp=1.0,step=.42,stiff=.5):
        """slow walk: feet planted by two-bone legs. returns distance walked"""
        k=s.k; ph=t*sp/(2*step*k); L=(s.B('lowerleg01.L')-s.B('upperleg01.L')).length+(s.B('foot.L')-s.B('lowerleg01.L')).length; b=s.rig.pose.bones
        bob=-.018*k*abs(math.cos(2*math.pi*ph)); b['root'].location=(0,0,0); act.turn(s.rig,'spine03',math.sin(2*math.pi*ph)*3*stiff,2,math.cos(2*math.pi*ph)*1.5*stiff)
        for sd,x,o in(('L',1,0),('R',-1,.5)):
            u=(ph+o)%1; st=step*k
            if u<.6: y=-st/2*1.0+st*1.2*(u/.6)-.1*st; z=0; hl=max(0,(u-.42)/.18)*.05*k
            else: v=(u-.6)/.4; vv=v*v*(3-2*v); y=st*.6-st*1.2*vv; z=math.sin(math.pi*v)*.055*k; hl=(1-v)*.05*k
            hp=s.B('upperleg01.'+sd); ft=Vector((hp.x*.85,s.B('foot.'+sd).y+y,s.B('foot.'+sd).z+z+hl)); A=b['upperleg01.'+sd].head.copy(); a=(s.B('lowerleg01.'+sd)-hp).length; c=(s.B('foot.'+sd)-s.B('lowerleg01.'+sd)).length; D=ft-A; l=min(D.length,(a+c)*.999); D.normalize(); q=(a*a-c*c+l*l)/(2*l); h=math.sqrt(max(0,a*a-q*q)); kn=A+D*q+Vector((0,-1,0))*h
            act.aim(s.rig,'upperleg01.'+sd,kn-A); act.aim(s.rig,'lowerleg01.'+sd,ft-b['lowerleg01.'+sd].head); act.aim(s.rig,'foot.'+sd,(x*.08,-1,-.42-(hl/k)*5))
        for sd,x,o in(('L',1,.5),('R',-1,0)): sw=math.sin(2*math.pi*(ph+o)+.6)*.07*stiff*2; act.arm(s.rig,sd,(x*.235*k,s.sh.y+(-.05-sw)*k,s.sh.z-.50*k),(x*.9,.8,-.2),point=(x*.05,-.12,-1)); act.curl(s.rig,sd,.3)
        return t*sp
def LIP(T): return {}
def quilt(chs,box,cell=.035,lift=.02,name='quilt',edge=None,flat=.44):
    """a quilt laid over whoever is on the bed: a height field that rests on them and hangs over the edge; edge = (x, y) under each chin, where the cloth begins"""
    dg=bpy.context.evaluated_depsgraph_get(); V=[];F=[]
    for c in chs:
        for o in c.obs:
            if 'odhni' in o.name: continue
            m=o.evaluated_get(dg).to_mesh(); n=len(V); W=o.evaluated_get(dg).matrix_world; V+=[W@v.co for v in m.vertices]; F+=[tuple(i+n for i in p.vertices) for p in m.polygons]
    bv=BVHTree.FromPolygons(V,F); x0,x1,y0,y1=box; X0=lambda y: max([x0]+[x0+(e-x0)*max(0,min(1,1.9-abs(y-q)/.17)) for e,q in (edge or [])]); nx,ny=int((x1-x0)/cell),int((y1-y0)/cell); import numpy as np; H=np.zeros((nx+1,ny+1))
    for i in range(nx+1):
        for j in range(ny+1):
            h=bv.ray_cast(Vector((X0(y0+(y1-y0)*j/ny)+(x1-X0(y0+(y1-y0)*j/ny))*i/nx,y0+(y1-y0)*j/ny,3)),Vector((0,0,-1)))[0]; H[i,j]=max(flat,h.z if h else flat)
    R=np.zeros((2*nx+1,2*ny+1))       # thin things (a plait) lie between the points of the cloth: look twice as closely, and let the cloth clear them
    for i in range(2*nx+1):
        for j in range(2*ny+1):
            h=bv.ray_cast(Vector((X0(y0+(y1-y0)*j/ny/2)+(x1-X0(y0+(y1-y0)*j/ny/2))*i/nx/2,y0+(y1-y0)*j/ny/2,3)),Vector((0,0,-1)))[0]; R[i,j]=h.z if h else flat
    P=np.pad(R,2,mode='edge'); K=np.max([P[a:a+2*nx+1,b:b+2*ny+1] for a in range(5) for b in range(5)],0)[::2,::2]; H=np.maximum(H,K)
    G=H.copy()
    for _ in range(26):
        P=np.pad(G,1,mode='edge'); A=(P[:-2,1:-1]+P[2:,1:-1]+P[1:-1,:-2]+P[1:-1,2:])/4; G=np.maximum(A,H)
    for _ in range(5): P=np.pad(G,1,mode='edge'); G=(P[:-2,1:-1]+P[2:,1:-1]+P[1:-1,:-2]+P[1:-1,2:]+2*G)/6
    bm=bmesh=__import__('bmesh'); bm=bmesh.new(); uv=bm.loops.layers.uv.verify(); Q={}
    for i in range(nx+1):
        for j in range(ny+1):
            y=y0+(y1-y0)*j/ny; x=X0(y)+(x1-X0(y))*i/nx; w=noise.noise((x*3.2,y*3.2,1))*.012+noise.noise((x*9,y*7,4))*.006; Q[i,j]=bm.verts.new((x+w,y,G[i,j]+lift+w))
    drop=[]
    for q in range(1,9):   # the front edge hangs down
        for i in range(nx+1): x=X0(y0)+(x1-X0(y0))*i/nx; f=math.sin(x*22)*.012*q/8+noise.noise((x*5,q*.3,2))*.02*q/8; Q[i,-q]=bm.verts.new((x,y0-.03*min(1,q/2)-f*.8-.006*q,G[i,0]+lift-.004*q*q*.0-q*.034))
    for i in range(nx):
        for j in range(-8,ny):
            f=bm.faces.new((Q[i,j],Q[i+1,j],Q[i+1,j+1],Q[i,j+1]))
            for l,(a,b) in zip(f.loops,((i,j),(i+1,j),(i+1,j+1),(i,j+1))): l[uv].uv=(a*cell*.78,b*cell*.78)
    o=sets.finish(bm,name,sets.pm('quilt',.9),0,True); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.022; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='s'); return o
def pillow(x,y,z,rz=0,s=1):
    import bmesh; bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=28,v_segments=16,radius=1)
    for v in bm.verts: c=v.co; e=.55; f=lambda a:math.copysign(abs(a)**e,a); v.co=Vector((f(c.x)*.17*s,f(c.y)*.30*s,c.z*.055*s*(1-.35*max(abs(f(c.x)),abs(f(c.y)))**3)))
    o=sets.finish(bm,'pillow',sets.cm('linen',(.62,.55,.44),.95),1,True); o.location=(x,y,z); o.rotation_euler=(0,0,rz); return o
