# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
# the places, built in code: village with the well, the room, the house front with a working door
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, noise
HERE=os.path.dirname(os.path.abspath(__file__)); T=HERE+"/tex/"; M={}
def pm(n,rough=.92,nstr=1.0,tint=None):
    if n in M: return M[n]
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; b=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value=rough
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(T+n+'.jpg',check_existing=True); nt.links.new(t.outputs[0],b.inputs['Base Color'])
    q=nt.nodes.new('ShaderNodeTexImage'); q.image=bpy.data.images.load(T+n+'_n.jpg',check_existing=True); q.image.colorspace_settings.name='Non-Color'; k=nt.nodes.new('ShaderNodeNormalMap'); k.inputs['Strength'].default_value=nstr; nt.links.new(q.outputs[0],k.inputs['Color']); nt.links.new(k.outputs[0],b.inputs['Normal']); M[n]=m; return m
def cm(n,c,rough=.7,metal=0,em=0):
    if n in M: return M[n]
    m=bpy.data.materials.new(n); m.use_nodes=True; b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if em: b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=em
    M[n]=m; return m
def finish(bm,name,m,uvs=1.0,smooth=False,off=None):
    bm.normal_update(); uv=bm.loops.layers.uv.verify(); o=off or (random.random(),random.random())
    if uvs:
        for f in bm.faces:
            n=f.normal; a=max(range(3),key=lambda i:abs(n[i]))
            for l in f.loops:
                c=l.vert.co; p=(c.y,c.z) if a==0 else (c.x,c.z) if a==1 else (c.x,c.y); l[uv].uv=(p[0]*uvs+o[0],p[1]*uvs+o[1])
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth=smooth
    return ob
def rock(size,loc,rz,seed):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=5,use_grid_fill=True); s=Vector((seed*7.3,seed*3.1,seed*5.7))
    for v in bm.verts:
        c=v.co*2; q=c.normalized()*1.18; c=c*.70+q*.30; w=Vector((c.x*size[0]/2,c.y*size[1]/2,c.z*size[2]/2)); w+=c.normalized()*(noise.noise(w*5+s)*.028+noise.noise(w*14+s)*.010); v.co=w
    o=finish(bm,'st',pm('rock',.95,1.2),.9,True); o.location=loc; o.rotation_euler=(random.uniform(-.03,.03),random.uniform(-.03,.03),rz); return o
def box(name,size,loc,m,uvs=.5,bev=.02,rough=0,sub=0,rot=(0,0,0),smooth=True,seed=0):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); 
    for v in bm.verts: v.co=Vector((v.co.x*size[0],v.co.y*size[1],v.co.z*size[2]))
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,min(size)*.45),segments=2,affect='EDGES')
    if sub: bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if e.calc_length()>.18],cuts=sub,use_grid_fill=True)
    if rough:
        bm.normal_update()
        for v in bm.verts: q=v.co+(Vector(loc) if name=='wall' else Vector((seed*3.1,seed*1.7,0))); v.co+=v.normal*(noise.noise(q*1.6)*rough+noise.noise(q*5)*rough*.35)
    ob=finish(bm,name,m,uvs,smooth,((loc[0] if size[0]>size[1] else loc[1])*uvs+40.13,loc[2]*uvs+.31) if name=='wall' else None); ob.location=loc; ob.rotation_euler=rot; return ob
def cyl(name,p0,p1,r0,r1,m,seg=10,wob=0,uvs=1,rings=8,cap=True):
    p0,p1=Vector(p0),Vector(p1); d=(p1-p0); L=d.length; q=Vector((0,0,1)).rotation_difference(d.normalized()).to_matrix(); bm=bmesh.new(); R=[]; s=random.random()*50
    for i in range(rings+1):
        t=i/rings; r=r0+(r1-r0)*t; w=Vector((noise.noise((s,t*3,0)),noise.noise((s+9,t*3,0)),0))*wob; R.append([bm.verts.new(p0+q@(Vector((math.cos(2*math.pi*k/seg)*r*(1+.0 if not wob else 1+.12*noise.noise((k*1.7,t*4,s))),math.sin(2*math.pi*k/seg)*r,t*L))+w)) for k in range(seg)])
    uv=bm.loops.layers.uv.verify()
    for i in range(rings):
        for k in range(seg):
            f=bm.faces.new((R[i][k],R[i][(k+1)%seg],R[i+1][(k+1)%seg],R[i+1][k]))
            for l,(a,b) in zip(f.loops,((k,i),(k+1,i),(k+1,i+1),(k,i+1))): l[uv].uv=(a/seg*max(.12,r0*6)*uvs+s,b/rings*L*uvs)
    if cap: bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
    return finish(bm,name,m,0,True)
def lathe(name,prof,m,loc=(0,0,0),seg=24,uvs=1,two=False):
    bm=bmesh.new(); uv=bm.loops.layers.uv.verify(); R=[[bm.verts.new((math.cos(2*math.pi*k/seg)*r,math.sin(2*math.pi*k/seg)*r,z)) for k in range(seg)] for r,z in prof]
    for i in range(len(prof)-1):
        for k in range(seg):
            f=bm.faces.new((R[i][k],R[i][(k+1)%seg],R[i+1][(k+1)%seg],R[i+1][k]))
            for l,(a,b) in zip(f.loops,((k,i),(k+1,i),(k+1,i+1),(k,i+1))): l[uv].uv=(a/seg*2*uvs,b/len(prof)*uvs)
    o=finish(bm,name,m,0,True); o.location=loc; return o
def rope(name,pts,r,m,seg=8,twist=60):
    bm=bmesh.new(); uv=bm.loops.layers.uv.verify(); n=len(pts); pts=[Vector(p) for p in pts]; R=[]; L=0
    for i,p in enumerate(pts):
        t=(pts[min(i+1,n-1)]-pts[max(i-1,0)]).normalized(); a=t.cross(Vector((.3,1,.1))).normalized(); b=t.cross(a); L+=(p-pts[i-1]).length if i else 0
        R.append([bm.verts.new(p+(a*math.cos(2*math.pi*k/seg)+b*math.sin(2*math.pi*k/seg))*r*(1+.16*math.cos(3*(2*math.pi*k/seg)+L*twist))) for k in range(seg)])
    for i in range(n-1):
        for k in range(seg):
            f=bm.faces.new((R[i][k],R[i][(k+1)%seg],R[i+1][(k+1)%seg],R[i+1][k]))
            for l,(a,b) in zip(f.loops,((k,i),(k+1,i),(k+1,i+1),(k,i+1))): l[uv].uv=(a/seg*.3+b*.02,b/n*4)
    return finish(bm,name,m,0,True)
def seg(a,b,n): a,b=Vector(a),Vector(b); return [a+(b-a)*i/n for i in range(n+1)]
def pot(name,loc,s=1): return lathe(name,[(0.001,0),(.10*s,.0),(.17*s,.06*s),(.20*s,.15*s),(.17*s,.25*s),(.09*s,.31*s),(.075*s,.34*s),(.105*s,.375*s),(.095*s,.38*s),(.062*s,.34*s),(.07*s,.30*s),(.001,.2*s)],pm('clay',.8),loc)
def well():
    out=[]; random.seed(4); st=pm('stone'); z=0
    for c,(hh,n) in enumerate(((.27,17),(.25,18),(.20,15))):
        for i in range(n):
            a=(i+.5*(c%2)+random.uniform(-.06,.06))/n*2*math.pi; w=2*math.pi*1.02/n*random.uniform(.93,.99); d=.30 if c<2 else .42; h=hh*random.uniform(.93,1.02); R=1.02 if c<2 else 1.0
            o=rock((w*1.05,d,h*1.04),(math.cos(a)*R,math.sin(a)*R,z+hh/2),a+math.pi/2,random.random()*9); out.append(o)
        z+=hh*.985
    bm=bmesh.new(); s=48; rs=[(.90,.66),(.88,-.5),(.88,-2),(.88,-4),(.88,-7)]; R=[[bm.verts.new((math.cos(2*math.pi*k/s)*r,math.sin(2*math.pi*k/s)*r,zz)) for k in range(s)] for r,zz in rs]; uv=bm.loops.layers.uv.verify()
    for i in range(len(rs)-1):
        for k in range(s):
            f=bm.faces.new((R[i][(k+1)%s],R[i][k],R[i+1][k],R[i+1][(k+1)%s]))
            for l,(a,b) in zip(f.loops,((k+1,i),(k,i),(k,i+1),(k+1,i+1))): l[uv].uv=(a/s*4,rs[b][1]*.7)
    out.append(finish(bm,'shaft',st,0,True)); wd=pm('wood'); out.append(lathe('water',[(.001,-6.4),(.5,-6.4),(.9,-6.4)],cm('wellwater',(.006,.010,.014),.06),(0,0,0),32))
    for x in(-1.28,1.28):
        out.append(cyl('post',(x,0,-.2),(x*.97,0,2.45),.085,.07,wd,12,.035)); s=1 if x>0 else -1
        out.append(cyl('fork',(x*.97,0,2.35),(x*.97+.13,.02,2.72),.052,.034,wd,8,.02)); out.append(cyl('fork',(x*.97,0,2.35),(x*.97-.13,-.02,2.72),.052,.034,wd,8,.02))
        out.append(rope('lash',[(x*.97+math.cos(t*.7)*.092,math.sin(t*.7)*.092,2.36+t*.0045) for t in range(44)],.013,pm('weave')))
    out.append(cyl('beam',(-1.62,0,2.52),(1.62,0,2.55),.068,.06,wd,12,.04)); return out
def pulley():
    wd=pm('wood'); o=[]; m=2.17
    for y in(-.045,.045): o.append(lathe('rim',[(.21,-.014),(.21,.014),(.165,.014),(.165,-.014),(.21,-.014)],wd,(0,0,0),30)); o[-1].rotation_euler=(math.pi/2,0,0); o[-1].location=(0,y,0)
    o.append(lathe('groove',[(.185,-.04),(.185,.04)],wd,(0,0,0),30)); o[-1].rotation_euler=(math.pi/2,0,0)
    for k in range(6): a=k*math.pi/3; o.append(cyl('sp',(math.cos(a)*.02,0,math.sin(a)*.02),(math.cos(a)*.18,0,math.sin(a)*.18),.018,.015,wd,8,0,1,2))
    o.append(cyl('hub',(0,-.09,0),(0,.09,0),.035,.035,wd,12,0,1,2)); return o
def bucket():
    ir=cm('iron',(.17,.14,.12),.55,.75); wd=pm('wood'); o=[lathe('b',[(.001,0),(.105,0),(.112,.02),(.15,.26),(.158,.265),(.158,.285),(.143,.285),(.14,.26),(.102,.03),(.001,.03)],ir,(0,0,0),28)]
    for z,r in((.07,.124),(.19,.142)): o.append(lathe('bn',[(r,-.008),(r+.007,-.008),(r+.007,.008),(r,.008)],ir,(0,0,z),28))
    o.append(rope('hd',[(math.cos(math.pi*i/16)*.15,0,.27+math.sin(math.pi*i/16)*.19) for i in range(17)],.0065,ir,8,0)); return o
def house(w,d,h,loc,rz=0,thatch=True,door=1,seed=0,lamp=False):
    random.seed(seed); o=[]; md=pm('mud'); X=Matrix.Translation(loc)@Matrix.Rotation(rz,4,'Z')
    o.append(box('h',(w,d,h),(0,0,h/2-.05),md,.42,.10,.05,4,seed=seed)); o.append(box('pl',(w+.35,d+.35,.22),(0,0,.06),md,.42,.08,.04,3,seed=seed+3)); wd=pm('wood')
    if door:
        o.append(box('fr',(1.0,.16,1.72),(w*.14,-d/2-.01,.95),wd,.8,.02)); o.append(box('dr',(.82,.10,1.6),(w*.14,-d/2-.06,.92),pm('bluewood'),.8,.01)); o.append(box('wn',(.42,.08,.42),(-w*.24,-d/2-.02,1.35),cm('lampglow' if lamp else 'dark',(1,.48,.14) if lamp else (.03,.022,.018),.9),1,.0)); 
        for a in(-.13,0,.13): o.append(cyl('br',(-w*.24+a,-d/2-.07,1.14),(-w*.24+a,-d/2-.07,1.56),.012,.012,wd,6,0,1,1))
        o.append(box('sl',(.62,.13,.07),(-w*.24,-d/2-.03,1.61),wd,.8,.015))
    for i in range(int(w/.55)): o.append(cyl('bm',(-w/2+.35+i*.55,-d/2-.28,h-.22),(-w/2+.35+i*.55,-d/2+.1,h-.20),.045,.045,wd,8,.01,1,3))
    if thatch:
        bm=bmesh.new(); nx,ny=26,18; ov=.38; V={}
        for i in range(nx+1):
            for j in range(ny+1):
                x=(i/nx-.5)*(w+ov*2); y=(j/ny-.5)*(d+ov*2.2); t=1-abs(j/ny-.5)*2; z=h-.18+t*.95-.10*(1-t)**3+noise.noise((x*2.2,y*2.2,seed))*.06+random.uniform(-.025,.025); V[i,j]=bm.verts.new((x+random.uniform(-.02,.02),y+(random.uniform(-.05,.03) if j in(0,ny) else 0),z))
        uv=bm.loops.layers.uv.verify()
        for i in range(nx):
            for j in range(ny):
                f=bm.faces.new((V[i,j],V[i+1,j],V[i+1,j+1],V[i,j+1]))
                for l,(a,b) in zip(f.loops,((i,j),(i+1,j),(i+1,j+1),(i,j+1))): v=(b/ny if b<=ny/2 else 1-b/ny); l[uv].uv=(a/nx*w*.45,v*2*.72)
        r=bmesh.ops.extrude_face_region(bm,geom=bm.faces[:]); [setattr(v.co,'z',v.co.z-.16) for v in r['geom'] if isinstance(v,bmesh.types.BMVert)]; bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); o.append(finish(bm,'th',pm('thatch'),0,True))
        for s in(-1,1):   # gable
            bm=bmesh.new(); a=[bm.verts.new((s*w/2*.985,-d/2,h-.1)),bm.verts.new((s*w/2*.985,d/2,h-.1)),bm.verts.new((s*w/2*.985,0,h+.68))]; bm.faces.new(a if s>0 else a[::-1]); o.append(finish(bm,'gb',md,.42))
    else:
        for p,sz in(((0,-d/2+.08,h+.1),(w,.22,.4)),((0,d/2-.08,h+.1),(w,.22,.4)),((-w/2+.08,0,h+.1),(.22,d,.4)),((w/2-.08,0,h+.1),(.22,d,.4))): o.append(box('pr',sz,p,md,.42,.07,.05,3,seed=seed+p[0]))
    for x in o: x.matrix_world=X@Matrix.LocRotScale(x.location,x.rotation_euler,None)
    return o
def fence(p0,p1,seed):
    random.seed(seed); o=[]; a,b=Vector((*p0,0)),Vector((*p1,0)); n=int((b-a).length/.13); wd=pm('wood')
    for i in range(n): p=a+(b-a)*i/n; q=p+Vector((random.uniform(-.14,.14),random.uniform(-.14,.14),random.uniform(.7,1.15))); o.append(cyl('f',(p.x,p.y,-.05),q,.014,.007,wd,5,.03,1,3,False))
    for z in(.35,.68): o.append(cyl('f',(a.x,a.y,z),(b.x,b.y,z+.04),.016,.014,wd,6,.05,1,10,False))
    return o
def ground(hole=True):
    bm=bmesh.new(); n=150; S=150; V={}
    def H(x,y):
        r=math.hypot(x,y); k=max(0,min(1,(r-19)/26)); k=k*k*(3-2*k); d=noise.noise((x*.022,y*.034,3.3)); rd=1-abs(noise.noise((x*.018+4,y*.03,7)))*2.2
        w=.0 if r<1.0 else 1; return (k*(3.2+4.2*d+3.4*max(0,rd))+(.035*noise.noise((x*.5,y*.5,1))+.012*noise.noise((x*2.1,y*2.1,2)))*w*(0.3 if r<1.6 else 1))
    f=lambda t:(abs(t)**1.75)*(1 if t>=0 else -1)*S/2
    for i in range(n+1):
        for j in range(n+1): x,y=f(i/n*2-1),f(j/n*2-1); V[i,j]=bm.verts.new((x,y,H(x,y)))
    for i in range(n):
        for j in range(n):
            q=[V[i,j],V[i+1,j],V[i+1,j+1],V[i,j+1]]; c=sum((v.co for v in q),Vector())/4
            if not hole or math.hypot(c.x,c.y)>.93: bm.faces.new(q)
    return [finish(bm,'ground',pm('sand',.97,.8),.35,True,(0,0))]
def village():
    o=ground()+well()
    for a in ((3.8,3.2,2.35,(-6.2,5.2,0),.45,True,1,1,True),(4.2,3.4,2.5,(6.6,5.0,0),-.42,False,1,2,True),(3.4,3,2.3,(-1.2,10.4,0),.06,True,1,3,True),(3.8,3.2,2.4,(4.0,13.2,0),-.15,False,1,4),(3.6,3.0,2.3,(-8.8,11.5,0),.3,False,1,5,True),(4.4,3.4,2.5,(10.8,10.6,0),-.6,True,1,6),(3.6,3,2.3,(-11.5,2.0,0),1.1,True,1,7),(3.8,3.1,2.4,(11.6,1.6,0),-1.2,False,1,8,True),(3.4,3,2.2,(-4.6,17,0),.1,True,1,9),(3.6,3,2.3,(9.5,17.5,0),-.3,True,1,10),(3.8,3.2,2.4,(-6.5,-13.5,0),2.8,True,1,11,True),(4.2,3.3,2.45,(1.2,-16.0,0),3.2,False,1,12,True),(3.7,3.1,2.35,(8.6,-13.0,0),3.6,True,1,13)): o+=house(*a)
    o+=fence((-4.4,7.3),(-2.9,9.0),1)+fence((2.0,9.2),(4.6,7.2),2)+fence((-10.2,6.2),(-8.4,7.6),3)+fence((8.6,7.0),(10.6,7.6),4)
    for i,(x,y,s) in enumerate(((-4.4,3.1,1),(-4.0,3.35,.7),(4.9,3.0,1.05),(5.4,2.75,.75),(1.55,-.55,.8),(1.95,-.2,.62),(-7.9,3.3,.9))): o.append(pot('pot',(x,y,-.02),s))
    return o
def room():
    md=pm('mud'); wd=pm('wood'); o=[]; W,D,H=2.3,1.75,2.45
    o.append(box('floor',(2*W+1,7,.2),(0,-1.4,-.1),md,.40,.01,.012,6,seed=2))
    # back wall with window (x .75..1.45, z 1.15..1.85), niche near x -.15
    for sx,x,sz,z in((.62+W+.1,(.62-W-.1)/2+.0,H,H/2),(W+.1-1.42,(W+.1+1.42)/2,H,H/2),(.80,1.02,1.12,.56),(.80,1.02,H-1.86,(H+1.86)/2)): o.append(box('wall',(sx,.3,sz),(x,D+.15,z),md,.42,.0,.022,4,seed=1))
    for sx,x,sz,z in((.9,1.02,.06,1.13),(.9,1.02,.06,1.87),): o.append(box('wf',(sx,.34,sz),(x,D+.12,z),wd,.8,.012))
    for x in(.60,1.44): o.append(box('wf',(.06,.34,.74),(x,D+.12,1.5),wd,.8,.012))
    for x in(.88,1.02,1.16): o.append(cyl('bar',(x,D+.2,1.15),(x,D+.2,1.86),.013,.013,wd,8,0,1,2))
    for s,x,a in((-1,.60,-1.95),(1,1.44,1.95)): o.append(box('sh',(.40,.035,.70),(x+s*.13,D-.20,1.5),pm('bluewood'),1.0,.008,0,0,(0,0,s*.95+math.pi)))
    o.append(box('wl',(.3,2*D+2,H),(-W-.15,-1.0,H/2),md,.42,0,.03,5,seed=6)); o.append(box('wr',(.3,2*D+2,H),(W+.15,-1.0,H/2),md,.42,0,.03,5,seed=8))
    # niche with the diya: an arched recess painted on by geometry
    nx,nz=-.12,1.42; bm=bmesh.new(); arch=[(-.15,0),(-.15,.24),(-.10,.33),(0,.42),(.10,.33),(.15,.24),(.15,0)]
    f=[bm.verts.new((nx+a*1.02,D-.035,nz+b)) for a,b in arch]; g=[bm.verts.new((nx+a*.86,D+.02,nz+b*.95+.01)) for a,b in arch]; ff=[bm.verts.new((nx+a*1.32,D-.035,nz-.035+b*1.14)) for a,b in arch]
    for i in range(7): j=(i+1)%7; bm.faces.new((f[i],f[j],g[j],g[i])); bm.faces.new((ff[i],ff[j],f[j],f[i]))
    bm.faces.new(g); 
    e=[bm.verts.new((v.co.x,D+.02,v.co.z)) for v in ff]
    for i in range(7): j=(i+1)%7; bm.faces.new((e[i],e[j],ff[j],ff[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); o.append(finish(bm,'niche',md,.6)); o.append(lathe('diya',[(.001,0),(.035,.0),(.058,.025),(.062,.034),(.052,.03),(.001,.018)],pm('clay'),(nx,D-.045,nz+.005),20))
    o.append(lathe('flame',[(.001,.0),(.006,.006),(.0095,.016),(.007,.030),(.0035,.043),(.001,.056)],cm('flame',(1,.42,.10),.9,0,60),(nx+.03,D-.062,nz+.038),12))
    o.append(box('shelf',(.36,.13,.035),(nx,D-.045,nz-.02),md,.6,.012))
    # door on the left wall side of the back wall
    dx=-1.55; o.append(box('df',(1.04,.12,1.92),(dx,D-.02,.94),wd,.8,.015)); 
    for s in(-1,1): o.append(box('dl',(.43,.07,1.78),(dx+s*.218,D-.08,.90),pm('bluewood'),1.05,.01,seed=s))
    for z in(.45,1.35):
        for s in(-1,1): o.append(box('db',(.41,.03,.09),(dx+s*.218,D-.125,z),pm('bluewood'),1.05,.006))
    ir=cm('iron',(.17,.14,.12),.55,.75); o.append(box('latch',(.30,.022,.035),(dx,D-.145,1.02),ir,1,.004)); 
    for s in(-1,1): o.append(lathe('ring',[(.030,-.005),(.037,-.005),(.037,.005),(.030,.005),(.030,-.005)],ir,(dx+s*.07,D-.15,1.14),16)); o[-1].rotation_euler=(math.pi/2,0,0)
    for i in range(9): y=D-.1-i*.52; o.append(cyl('rf',(-W-.1,y,H+.02),(W+.1,y,H+.03),.055,.05,wd,10,.03))
    o.append(box('roof',(2*W+.6,2*D+2.4,.1),(0,-1.0,H+.14),pm('thatch'),.5,0)); o.append(pot('pot',(1.85,1.35,0),1.1)); o.append(pot('pot',(2.05,.98,0),.75)); o.append(pot('pot',(-.72,1.45,0),.8)); o.append(cyl('stk',(2.12,1.5,0),(2.2,1.62,1.5),.02,.016,wd,8,.02))
    return o
def charpai():
    wd=pm('wood'); o=[]; w,l,h=.98,1.92,.42
    for x in(-w/2,w/2):
        for y in(-l/2,l/2): o.append(lathe('leg',[(.001,0),(.028,0),(.034,.05),(.026,.09),(.040,.16),(.043,.30),(.036,.37),(.043,.44),(.030,.50),(.001,.51)],wd,(x,y,0),16))
        o.append(cyl('rl',(x,-l/2,h),(x,l/2,h),.030,.030,wd,12,.006))
    for y in(-l/2,l/2): o.append(cyl('rl',(-w/2,y,h),(w/2,y,h),.030,.030,wd,12,.006))
    bm=bmesh.new(); n=16; V={}
    for i in range(n+1):
        for j in range(n+1): u,v=i/n,j/n; V[i,j]=bm.verts.new(((u-.5)*w,(v-.5)*l,h+.022-.05*math.sin(math.pi*u)*math.sin(math.pi*v)))
    for i in range(n):
        for j in range(n): bm.faces.new((V[i,j],V[i+1,j],V[i+1,j+1],V[i,j+1]))
    s=finish(bm,'mat',pm('weave'),1.5,True); sm=s.modifiers.new('s','SOLIDIFY'); sm.thickness=.02; bpy.context.view_layer.objects.active=s; bpy.ops.object.modifier_apply(modifier='s'); o.append(s); return o
def front():
    """house front for the door shot; the two leaves are returned apart, hinged at their outer edge"""
    md=pm('mud'); wd=pm('wood'); o=[]; H=2.5
    for sx,x,sz,z in((2.6,-1.82,H,H/2),(3.4,2.22,H,H/2),(1.08,0,H-1.9,(H+1.9)/2)): o.append(box('wall',(sx,.34,sz),(x,.17,z),md,.42,0 if abs(x)<.1 else .05,.03,5,seed=5))
    for x in(-.53,.53): o.append(box('jb',(.10,.40,1.95),(x,.16,.96),wd,.8,.015))
    o.append(box('li',(1.26,.42,.12),(0,.16,1.94),wd,.8,.02)); o.append(rock((1.75,.62,.17),(0,-.28,.05),0,3.3)); o.append(box('pl',(7,.5,.24),(0,-.02,.05),md,.42,.09,.03,4,seed=9)); o.append(box('in',(1.6,1.6,2.4),(0,1.3,1.2),cm('dark',(.03,.022,.018),.95),1,0)); bpy.data.objects.remove(o.pop()); o.append(box('bk',(2.6,.1,2.6),(0,1.9,1.3),cm('dark',(.03,.022,.018),.95),1,0)); [o.append(box('bk',(.1,1.55,2.6),(x,1.12,1.3),cm('dark',(.03,.022,.018),.95),1,0)) for x in(-1.2,1.2)]; o.append(box('bk',(2.6,1.55,.1),(0,1.12,2.5),cm('dark',(.03,.022,.018),.95),1,0))
    for i in range(11): x=-2.9+i*.62; o.append(cyl('bm',(x,-.36,2.32),(x,.2,2.36),.045,.045,wd,8,.01,1,3))
    bm=bmesh.new(); V={}; nx,ny=40,10; random.seed(3)
    for i in range(nx+1):
        for j in range(ny+1): x=(i/nx-.5)*7.4; t=j/ny; V[i,j]=bm.verts.new((x,-.72+t*2+random.uniform(-.03,.03)*(t==0),2.36+t*.95+noise.noise((x*2,t*3,1))*.05+random.uniform(-.015,.015)))
    uv=bm.loops.layers.uv.verify()
    for i in range(nx):
        for j in range(ny):
            f=bm.faces.new((V[i,j],V[i+1,j],V[i+1,j+1],V[i,j+1]))
            for l,(a,b) in zip(f.loops,((i,j),(i+1,j),(i+1,j+1),(i,j+1))): l[uv].uv=(a/nx*3.6,b/ny)
    r=bmesh.ops.extrude_face_region(bm,geom=bm.faces[:]); [setattr(v.co,'z',v.co.z-.13) for v in r['geom'] if isinstance(v,bmesh.types.BMVert)]; bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); o.append(finish(bm,'th',pm('thatch'),0,True))
    random.seed(8)
    for i in range(16): z=1.98-i*.022; a=i*2.4; o.append(cyl('ch',(.86+math.cos(a)*.012,-.05+math.sin(a)*.012,z),(.86+math.cos(a)*.035,-.055+math.sin(a)*.03,z-.075),.009,.002,cm('chilli',(.42,.03,.02),.4),6,0,1,3))
    o.append(pot('pot',(1.35,-.55,0),1)); o.append(pot('pot',(1.72,-.42,0),.7)); o.append(pot('pot',(-1.35,-.5,0),1.15)); L=[]
    for s in(-1,1):
        q=[box('leaf',(.475,.05,1.82),(-s*.2375,0,.91),pm('bluewood'),1.05,.008,seed=s)]
        for z in(.40,1.42): q.append(box('b',(.44,.03,.10),(-s*.2375,-.035,z),pm('bluewood'),1.05,.006))
        q.append(lathe('ring',[(.034,-.005),(.042,-.005),(.042,.005),(.034,.005),(.034,-.005)],cm('iron',(.17,.14,.12),.55,.75),(-s*.42,-.045,1.02),16)); q[-1].rotation_euler=(math.pi/2,0,0); L.append((s,q))
    return o,L
def join(obs,name):
    bpy.ops.object.select_all(action='DESELECT'); 
    for x in obs: x.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]; bpy.ops.object.transform_apply(location=True,rotation=True,scale=True); bpy.ops.object.join(); r=bpy.context.view_layer.objects.active; r.name=name; return r
