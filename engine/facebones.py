# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
# turns shape-key face acting into a few dozen small bones under the head (raea's own morphs are unreliable)
import bpy, numpy as np
from mathutils import Vector, Matrix
def mouth(obs,rig):
    """closes the mouth inside: a dark hollow behind the teeth, seen only from within"""
    te=next((o for o in obs if o.name.endswith('_teeth') or 'teeth' in o.name),None)
    if not te or any(o.name.endswith('_hollow') for o in obs): return None
    P=np.empty(len(te.data.vertices)*3); (te.data.shape_keys.key_blocks[0].data if te.data.shape_keys else te.data.vertices).foreach_get('co',P); P=P.reshape(-1,3); a,b=P.min(0),P.max(0); m=(a+b)/2; r=(b-a)/2*[1.02,1.05,1.12]; n=20; V=[]; F=[]
    for i in range(n+1):
        for j in range(n): t,u=np.pi*i/n,2*np.pi*j/n; V.append(tuple(m+r*[np.sin(t)*np.cos(u),np.sin(t)*np.sin(u),np.cos(t)]))
    for i in range(n):
        for j in range(n): F.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))      # wound so that the faces look inwards
    me=bpy.data.meshes.new('hollow'); me.from_pydata(V,[],F); o=bpy.data.objects.new(rig.name+'_hollow',me); (te.users_collection[0] if te.users_collection else bpy.context.scene.collection).objects.link(o); o.parent=te.parent; o.matrix_world=te.matrix_world.copy()
    o.vertex_groups.new(name='head').add(list(range(len(V))),1.0,'REPLACE'); x=o.modifiers.new('rig','ARMATURE'); x.object=rig
    k=bpy.data.materials.get('mouth_hollow') or bpy.data.materials.new('mouth_hollow'); k.use_nodes=True; k.use_backface_culling=True; q=next(z for z in k.node_tree.nodes if z.type=='BSDF_PRINCIPLED'); q.inputs['Base Color'].default_value=(.022,.005,.004,1); q.inputs['Roughness'].default_value=1; q.inputs['Specular IOR Level'].default_value=0; me.materials.append(k); obs.append(o)
    # the skin that lines the mouth: dark red, or sunlight would make it shine white between the teeth
    for w in obs:
        if w.type!='MESH' or not w.data.materials or not any(x and x.name.endswith('_skin') for x in w.data.materials): continue
        d=w.data; X=np.empty(len(d.vertices)*3); (d.shape_keys.key_blocks[0].data if d.shape_keys else d.vertices).foreach_get('co',X); X=X.reshape(-1,3); l=bpy.data.materials.get('mouth_lining')
        if not l: l=bpy.data.materials.new('mouth_lining'); l.use_nodes=True; l.use_backface_culling=True; q=next(z for z in l.node_tree.nodes if z.type=='BSDF_PRINCIPLED'); q.inputs['Base Color'].default_value=(.05,.010,.008,1); q.inputs['Roughness'].default_value=.9; q.inputs['Specular IOR Level'].default_value=.05
        d.materials.append(l); n=0; R=r*[1.12,1.12,1.0]
        for f in d.polygons:
            v=X[list(f.vertices)]; c=v.mean(0); nn=np.cross(v[2]-v[0],v[-1]-v[1])
            if (((c-m)/R)**2).sum()<1 and nn@(c-m)<0: f.material_index=len(d.materials)-1; n+=1
        print('lining',rig.name,n)
    return o
def whole(me,P,L):
    """a tooth goes with one jaw only: a half and half tooth joins the row it stands in"""
    par=list(range(len(P)))
    def f(x):
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    for e in me.edges: a,b=e.vertices; par[f(a)]=f(b)
    R=np.array([f(i) for i in range(len(P))]); C=[np.where(R==r)[0] for r in np.unique(R)]; C=[c for c in C if len(c)<200]; L=L.copy(); lo=[P[c].mean(0)[2] for c in C if L[c].all()]; hi=[P[c].mean(0)[2] for c in C if not L[c].any()]
    if lo and hi:
        for c in C:
            if L[c].any() and not L[c].all(): z=P[c].mean(0)[2]; L[c]=abs(z-np.mean(lo))<abs(z-np.mean(hi))
    return L
def fit(X,B,it=14):
    """X (rows x verts) ~ T (rows x B) @ A, A >= 0, at most 3 bones a vertex, sum <= 1"""
    n2=(X**2).sum(0); idx=[int(n2.argmax())]; d=((X-X[:,idx[0]][:,None])**2).sum(0); d=np.minimum(d,n2)
    for _ in range(B-1): i=int(d.argmax()); idx.append(i); d=np.minimum(d,((X-X[:,i][:,None])**2).sum(0))
    T=X[:,idx].copy(); A=np.zeros((B,X.shape[1]))
    def cd(A,G,C,M,n):
        for _ in range(n):
            for b in range(B):
                if G[b,b]>1e-14: A[b]=np.maximum(0,A[b]+(C[b]-G[b]@A)/G[b,b])*(1 if M is None else M[b])
        return A
    for k in range(it):
        G=T.T@T; C=T.T@X; A=cd(A,G,C,None,10 if k else 25); th=np.sort(A,0)[-3]; M=(A>=th)&(A>0); A=cd(A*M,G,C,M,8); s=A.sum(0); A/=np.maximum(1,s)
        if k<it-1: T=X@A.T@np.linalg.inv(A@A.T+1e-6*np.eye(B)*max(1e-9,np.trace(A@A.T)/B))
    T=X@A.T@np.linalg.inv(A@A.T+1e-6*np.eye(B)*max(1e-9,np.trace(A@A.T)/B)); return T,A
def convert(c,vals,N,B=56):
    rig=c.rig; bones=rig.data.bones; hd=bones['head']; under={b.name for b in hd.children_recursive if not b.name.startswith('eye.')}
    solid=[]; D=[];own=[];names=sorted({k for (o,k) in vals if o in {x.name for x in c.keyed}}); W=np.zeros((N+1,len(names)))
    for i,k in enumerate(names): W[:,i]=next(v for (o,q),v in vals.items() if q==k and o in {x.name for x in c.keyed})
    use=[i for i in range(len(names)) if np.abs(W[:,i]).max()>.01]; W=W[:,use]; names=[names[i] for i in use]
    for o in c.keyed:
        if any('eye.' in g.name for g in o.vertex_groups) and 'high-poly' in o.name: continue
        if 'teeth' in o.name or 'tongue' in o.name: solid.append(o); continue
        kb=o.data.shape_keys.key_blocks; n=len(o.data.vertices); base=np.empty(n*3); kb[0].data.foreach_get('co',base); d=np.zeros((len(names),n,3))
        for i,k in enumerate(names):
            if k in kb: a=np.empty(n*3); kb[k].data.foreach_get('co',a); d[i]=(a-base).reshape(n,3)
        v=np.where(np.abs(d).max((0,2))>2e-5)[0]; D.append(d[:,v]); own+=[(o,int(x)) for x in v]
    D=np.concatenate(D,1); fr=sorted(set(range(0,N+1,max(1,N//45)))|{int(W[:,i].argmax()) for i in range(W.shape[1])}); X=np.einsum('fk,kvc->fcv',W[fr],D).reshape(len(fr)*3,-1); B=min(B,X.shape[1])
    T,A=fit(X,B); E=(X-T@A).reshape(len(fr),3,-1); err=np.sqrt((E**2).sum(1)); al=A@A.T; Xa=np.einsum('fk,kvc->fcv',W,D).reshape((N+1)*3,-1); Ta=(Xa@A.T@np.linalg.inv(al+1e-6*np.eye(B)*np.trace(al)/B)).reshape(N+1,3,B)
    # lower teeth and tongue: one solid piece that follows the jaw exactly (best rigid move for every frame)
    jt=None; low={}
    te=next((o for o in solid if 'teeth' in o.name),None)
    if te:
        kb=te.data.shape_keys.key_blocks; n=len(te.data.vertices); P=np.empty(n*3); kb[0].data.foreach_get('co',P); P=P.reshape(n,3); dt=np.zeros((len(names),n,3))
        for i,k in enumerate(names):
            if k in kb: a=np.empty(n*3); kb[k].data.foreach_get('co',a); dt[i]=a.reshape(n,3)-P
        if 'jawOpen' in names or np.abs(dt).max()>1e-4:
            m=np.sqrt((dt**2).sum(2)).max(0); L=whole(te.data,P,m>.45*m.max()); low=set(np.where(L)[0].tolist()); Q=P[L]; q0=Q.mean(0); jt=[]
            for f in range(N+1):
                Z=Q+np.einsum('k,kvc->vc',W[f],dt[:,L]); z0=Z.mean(0); u,_,vt=np.linalg.svd((Q-q0).T@(Z-z0)); s=np.diag([1,1,np.sign(np.linalg.det(vt.T@u.T))]); jt.append((vt.T@s@u.T,z0,q0))
    # the bones
    bpy.context.view_layer.objects.active=rig; rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); eb=rig.data.edit_bones; h=eb['head']
    for i in range(B): b=eb.new(f'fb{i:02d}'); b.head=h.head+Vector((0,0,.01)); b.tail=b.head+Vector((0,0,.02)); b.parent=h; b.use_connect=False
    if jt: b=eb.new('jawpiece'); b.head=Vector(jt[0][2]); b.tail=b.head+Vector((0,0,.02)); b.parent=h; b.use_connect=False
    for n in under:
        if n in eb: eb.remove(eb[n])
    bpy.ops.object.mode_set(mode='OBJECT')
    # weights: everything rigid to the head goes to 'head', then part of it to the face bones
    for o in c.obs:
        g=o.vertex_groups; bad=[x for x in g if x.name in under]
        if bad:
            H=g.get('head') or g.new(name='head'); bi={x.index for x in bad}; add={}
            for v in o.data.vertices:
                s=sum(e.weight for e in v.groups if e.group in bi)
                if s>0: H.add([v.index],s,'ADD')
            for x in list(bad): g.remove(x)
    by={}
    for j,(o,v) in enumerate(own): by.setdefault(o.name,[]).append((v,j))
    for o in c.keyed:
        if o.name in by:
            g=o.vertex_groups; H=g.get('head') or g.new(name='head'); fg=[g.new(name=f'fb{i:02d}') for i in range(B)]
            for v,j in by[o.name]:
                w={g[e.group].name:e.weight for e in o.data.vertices[v].groups}; tot=sum(w.values()) or 1; wh=w.get('head',0)
                if wh<=0: continue
                for b in np.nonzero(A[:,j]>.004)[0]: fg[b].add([v],float(wh*A[b,j]),'REPLACE')
                H.add([v],float(wh*max(0,1-A[:,j].sum())),'REPLACE')
        elif o in solid:
            g=o.vertex_groups; [g.remove(x) for x in list(g)]; H=g.new(name='head'); J=g.new(name='jawpiece') if jt else None
            for v in o.data.vertices: (J if jt and ('tongue' in o.name or v.index in low) else H).add([v.index],1.0,'REPLACE')
        o.shape_key_clear()
    R=[bones[f'fb{i:02d}'].matrix_local.to_3x3().inverted() for i in range(B)]
    for i in range(B):
        pb=rig.pose.bones[f'fb{i:02d}']; pb.rotation_mode='QUATERNION'
        for f in range(N+1): pb.location=R[i]@Vector(Ta[f,:,i]); pb.keyframe_insert('location',frame=f)
    if jt:
        pb=rig.pose.bones['jawpiece']; pb.rotation_mode='QUATERNION'; Bm=bones['jawpiece'].matrix_local.to_3x3(); Bi=Bm.inverted(); pq=None
        for f,(R_,z0,q0) in enumerate(jt):
            pb.location=Bi@(Vector(z0-q0)+Vector((0,.0015,-.0035))); q=(Bi@Matrix(R_.tolist())@Bm).to_quaternion()
            if pq and q.dot(pq)<0: q.negate()
            pq=q; pb.rotation_quaternion=q; pb.keyframe_insert('location',frame=f); pb.keyframe_insert('rotation_quaternion',frame=f)
        print('JAW',c.name,'lower verts',len(low),'of',n_ if (n_:=len(te.data.vertices)) else 0,'max move mm',round(max(np.linalg.norm(z-q) for _,z,q in jt)*1000,1))
    print(f'FACE {c.name} shapes {len(names)} verts {X.shape[1]} bones {len(rig.data.bones)} error mm mean {err.mean()*1000:.3f} p99 {np.percentile(err,99)*1000:.2f} max {err.max()*1000:.2f} of motion {np.sqrt((X.reshape(len(fr),3,-1)**2).sum(1)).max()*1000:.1f}',flush=True)
