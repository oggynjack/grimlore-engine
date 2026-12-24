# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
# one shot, built from the plan: who is where, what they do, and a camera that frames itself
from stage import *
import world
from world import MARK, FLOOR, MARKZ, BOX, WIDE, FRONT
V3=Vector; J=sets.join; rad=math.radians
A=act.FACE
A.update(cry={'browInnerUp':1,'mouthFrownLeft':.7,'mouthFrownRight':.7,'eyeSquintLeft':.6,'eyeSquintRight':.6,'mouthStretchLeft':.35,'mouthStretchRight':.35,'jawOpen':.08,'cheekSquintLeft':.3,'cheekSquintRight':.3},
 empty={'eyeWideLeft':.22,'eyeWideRight':.22,'mouthSmileLeft':.16,'mouthSmileRight':.16},
 anger={'browDownLeft':.8,'browDownRight':.8,'eyeSquintLeft':.3,'eyeSquintRight':.3,'mouthPressLeft':.5,'mouthPressRight':.5,'noseSneerLeft':.3,'noseSneerRight':.3},
 numb={'browInnerUp':.35,'eyeBlinkLeft':.22,'eyeBlinkRight':.22,'mouthFrownLeft':.15,'mouthFrownRight':.15})
def ease(u): u=max(0,min(1,u)); return u*u*(3-2*u)
def wrap(a): return (a+180)%360-180
class Shot:
    def __init__(s,d,LD):
        s.d=d; s.t0=d['f0']/24; s.t1=d['f1']/24; s.N=d['f1']-d['f0']; s.place=d['place']; s.set='well' if s.place=='lane' else s.place
        with bpy.data.libraries.load(HERE+f'/lib/set_{s.set}.blend') as (f,t): t.objects=[o for o in f.objects]
        s.stat=[o for o in t.objects if o and o.type=='MESH']; [bpy.context.collection.objects.link(o) for o in s.stat]; bpy.context.view_layer.update()
        V=[];F=[]
        for o in s.stat: n=len(V); V+=[o.matrix_world@v.co for v in o.data.vertices]; F+=[tuple(i+n for i in p.vertices) for p in o.data.polygons]
        s.bv=BVHTree.FromPolygons(V,F); s.T=d['people']; s.C={}; cnt={}
        for w in s.T:
            if not any(not st['off'] and t<s.t1 and (i+1==len(s.T[w]) or s.T[w][i+1][0]>s.t0) for i,(t,st) in enumerate(s.T[w])): continue
            c=d['cast'][w]; s.C[w]=Ch(w,c['model'],c.get('tint'))
        s.talk=d['talk']
        for l in s.talk: l['lip']=(LD.get(l['key']) or [{'jawOpen':.06+.06*abs(math.sin(i*.9))} for i in range(90)]) if not l['mute'] and l['who'] in s.C and l['off']>s.t0 and l['on']<s.t1 else []
        s.extra=[]; s.dh={}; s.items(); s.aimpt=None; s.solve()
    # ---- where and what
    def seg(s,w,T):
        L=s.T[w]; i=max([k for k,(t,_) in enumerate(L) if t<=T+1e-3] or [0]); return i
    def spot(s,w,st):
        """x, y, z, yaw of a state"""
        z=FLOOR[s.place]
        if 'at' in st: a=st['at']; x,y=a[0],a[1]; yaw=a[2] if len(a)>2 else world.yaw_to((x,y),(0,0))
        else: x,y,q=MARK[s.place][st['mark']]; yaw=world.yaw_to((x,y),q); z=MARKZ.get((s.place,st['mark']),z)
        if st.get('mark')=='deep' and not hasattr(s,'_d'): yaw=world.yaw_to((x,y),(.3,-1.4))
        if st.get('to') and st['to'] in s.T and st['pose']!='lie':
            o=s.T[st['to']]; q=o[s.seg(st['to'],s.t0)][1]
            if 'mark' in q or 'at' in q: p=s.spot(st['to'],{k:v for k,v in q.items() if k!='to'}); yaw=world.yaw_to((x,y),p[:2])
        if s.d['f']=='up' and st['pose']=='lean': r=math.hypot(x,y); u=1-(.44 if s.C[w].k<.95 else .30)/r; x*=u; y*=u; z+=.10 if s.C[w].k<.95 else 0
        return x,y,z,yaw
    def root(s,w,T):
        """position now, and the walking state: (x,y,z,yaw,walked distance or None, blend into the new pose 0..1)"""
        L=s.T[w]; i=s.seg(w,T); t,st=L[i]; q=s.spot(w,st)
        if i==0 or L[i-1][1]['off']: return (*q,None,1)
        p=s.root(w,t-.002)
        if st.get('go'):
            D=math.hypot(q[0]-p[0],q[1]-p[1]); sp=st.get('speed',.85); tw=max(.01,D/sp)
            if D>.12 and T-t<tw+.5:
                u=(T-t)/tw; e=min(1,u); d=D*(e-math.sin(2*math.pi*e)/(2*math.pi)*.25); f=d/D; dr=world.yaw_to(p,q); yaw=p[3]+wrap(dr-p[3])*ease((T-t)/.5)
                if u>=1: return (q[0],q[1],q[2],dr+wrap(q[3]-dr)*ease((T-t-tw)/.5),None,ease((T-t-tw)/.5))
                return (p[0]+(q[0]-p[0])*f,p[1]+(q[1]-p[1])*f,p[2]+(q[2]-p[2])*f,yaw,d,0)
            return (*q,None,1)
        if st.get('snap'): return (*q,None,1)
        b=ease((T-t)/st.get('in',.8)); return (p[0]+(q[0]-p[0])*b,p[1]+(q[1]-p[1])*b,p[2]+(q[2]-p[2])*b,p[3]+wrap(q[3]-p[3])*b,None,b)
    def state(s,w,T): return s.T[w][s.seg(w,T)][1]
    def here(s,w,T): L=s.T[w]; return w in s.C and T>=L[0][0]-1e-3 and not s.state(w,T)['off']
    def seatz(s,st): return .46 if st.get('mark','').startswith('bed') else None
    def headpos(s,w,T): return s.head0(w,T)+s.dh.get(w,V3())
    def head0(s,w,T):
        """quick place of the head, without posing"""
        c=s.C.get(w); x,y,z,yaw,wk,b=s.root(w,T); st=s.state(w,T); H=c.H if c else 1.4; k=H/1.6; p=st['pose']; f=V3((math.sin(rad(yaw)),-math.cos(rad(yaw)),0)); o=V3((x,y,z))
        if p=='lie': return V3((x,y,.575))+Euler((rad(-90),0,rad(yaw)),'XYZ').to_matrix()@(c.hd+V3((0,-.05,.05))*k)
        up=.93*H
        if p=='sit': up=(s.seatz(st)-c.hip+.055*k+.93*H) if s.seatz(st) else .93*H-c.hip+.16*k
        if p=='kneel': up=.93*H-c.hip+.16*k
        if p=='lean': return o+f*.20*k+V3((0,0,.90*H))
        return o+f*.07*k+V3((0,0,up))
    # ---- looking
    def aimat(s,w,T):
        st=s.state(w,T); q=st.get('look',''); me=s.headpos(w,T); x,y,z,yaw=s.root(w,T)[:4]; f=V3((math.sin(rad(yaw)),-math.cos(rad(yaw)),0))
        if q=='camera': return V3(s.cam(T)[0]) if s.ready else me+f*3
        if q in s.T and s.here(q,T): return s.headpos(q,T)
        if q=='well': return V3((0,0,.1 if me.z>0 else 1.6)) if s.set=='well' else me+f*3
        if q in('down','up','ahead','floor','away'): return me+f*(1.0 if q!='away' else 2)+V3((0,0,{'down':-.75,'floor':-1.1,'up':1.1,'ahead':0,'away':-.2}[q]))+(V3((-f.y,f.x,0))*2.2 if q=='away' else V3())
        if q in('house','sky'): return V3((0,3,1.5)) if q=='house' else me+f*2+V3((0,0,2.5))
        if q=='bucket': return V3((0,0,s.bucket(T)['z']+.3))
        if q=='lamp': return V3((-.09,1.5,1.5))
        if q in MARK[s.place]: m=MARK[s.place][q]; return V3((m[0],m[1],1.2 if q not in('window',) else 1.5))
        O=[o for o in s.C if o!=w and s.here(o,T)]
        if O and st['pose']!='lie':
            sp=[l['who'] for l in s.talk if l['on']-.25<=T<=l['off']+.5 and l['who'] in O]; return s.headpos(sp[-1] if sp else min(O,key=lambda o:(s.headpos(o,T)-me).length),T)
        if st['pose']=='lean': return V3((0,0,-.2))
        if st['pose']=='lie': return me+V3((-.3,-.25,1.5))
        return me+f*3+V3((0,0,-.12))
    def lookpos(s,w,T): P=[s.aimat(w,max(s.T[w][0][0],T-x)) for x in(0,.09,.18,.27,.36)]; return sum(P,V3())/5
    def say(s,w,T): return next((l for l in s.talk if l['who']==w and l['lip'] and l['on']-.2<=T<=l['off']+.2),None)
    # ---- posing
    def pose(s,w,st,T,r):
        c=s.C[w]; k=c.k; x,y,z,yaw,wk,b=r; p=st['pose']; do,_,arg=st['do'].partition(':'); c.rest()
        if wk is not None: c.at(x,y,z,yaw); sp=st.get('speed',.85); c.walk(wk/sp,sp,.40 if sp>.6 else .33,.42)
        elif p=='lie': c.at(x,y,.575,yaw,True); c.arms(.13,-.05); act.turn(c.rig,'spine03',0,math.sin(T*1.7+c.seed)*.5,0)
        elif p in('sit','kneel'):
            c.at(x,y,z,yaw); sz=s.seatz(st) if p=='sit' else None
            if sz: c.sit(sz)
            else:
                for sd,q in(('L',1),('R',-1)): act.aim(c.rig,'upperleg01.'+sd,(q*.20,-1,-.10)); act.aim(c.rig,'lowerleg01.'+sd,(-q*.10,1,-.10)); act.aim(c.rig,'foot.'+sd,(-q*.1,.9,-.35))
                c.rig.location.z=z-c.hip+.17*k; c.W=Matrix.LocRotScale(c.rig.location,c.rig.rotation_quaternion,None)
            c.idle(T); act.turn(c.rig,'spine03',0,4,0)
            for sd,q in(('L',1),('R',-1)): c.hand(sd,c.W@V3((q*.085*k,c.sh.y-.30*k,c.hip+(.13 if sz else .12)*k)),point=c.W.to_3x3()@V3((-q*.5,-.8,-.12)),curl=.45)
        elif p=='lean':
            c.at(x,y,z,yaw); c.idle(T); dn=st.get('look') in('well','down','floor','bucket') and c.k<.95; act.turn(c.rig,'spine03',0,19 if dn else 9,0); act.turn(c.rig,'spine01',0,9 if dn else 4,0); a=math.atan2(y,x)
            for sd,q in(('L',-1),('R',1)): h=V3((math.cos(a+q*.20)*1.02,math.sin(a+q*.20)*1.02,.80)); c.hand(sd,h,point=(-math.cos(a),-math.sin(a),-.12),curl=.25)
        else: c.at(x,y,z,yaw); c.idle(T); c.arms(.150 if c.k<.8 else .2)
        # what the hands do
        L=lambda q:c.W@V3((q[0]*k,c.sh.y+q[1]*k,c.sh.z+q[2]*k)); D=lambda v:c.W.to_3x3()@V3(v); o=s.C.get(arg)
        if do in('hold','give') and arg!='pot':
            e=ease(.5+.5*math.sin(T*.6))*.015; fw=-.30 if do=='hold' else -.46
            for sd,q in(('L',1),('R',-1)): c.hand(sd,L((q*.085,fw,-.27+e if do=='hold' else -.20+e)),pole=(q*.7,.4,-1),point=D((-q*.55,-.8,.10)),curl=.55)
        elif do=='lantern': c.hand('R',L((-.25,-.20,-.36)),pole=(-.8,.5,-.6),point=D((.05,-.35,-1)),curl=1.2)
        elif do=='pot' or arg=='pot': c.hand('L',L((.30,-.16,-.38)),pole=(1,.6,-.3),point=D((-.6,-.6,-.2)),curl=.5)
        elif do=='reach' and o: h=o.W@V3((0,o.sh.y,o.sh.z+.03)); v=c.W.inverted()@h; sd='L' if v.x>0 else 'R'; q=o.W@V3(((o.sh.x*.75)*(1 if (o.W.inverted()@c.W.translation).x>0 else -1),o.sh.y-.02,o.sh.z+.045*o.k)); c.hand(sd,q,point=(q-c.W@c.sh).normalized()+V3((0,0,-.25)),curl=.25)
        elif do=='hug' and o:
            f=(o.W.translation-c.W.translation); f.z=0; f.normalize(); n=V3((-f.y,f.x,0)); hz=(o.W@o.sh).z-.10*o.k; act.turn(c.rig,'spine03',0,7,0)
            for sd,q in(('L',1),('R',-1)): c.hand(sd,V3((o.W.translation.x,o.W.translation.y,hz-(.09 if q<0 else -.02)))+f*.10*o.k+n*q*.07,pole=(q*1,.1,-.4),point=f*.35-n*q,curl=.25)
        elif do=='cover' and o: h=o.W@(o.hd+V3((0,-.135,.012))*o.k) if not hasattr(o,'mouth') else o.mouth; v=c.W.inverted()@h; c.hand('L' if v.x>0 else 'R',h,point=(h-c.W@c.sh).normalized()*.5+V3((0,0,.25)),curl=.2)
        elif do=='cover':
            for sd,q in(('L',1),('R',-1)): c.hand(sd,c.W@V3((q*.050*k,c.hd.y-.135*k,c.hd.z-.02*k)),pole=(q*.9,-.1,-1),point=D((-q*.12,.10,1)),curl=.2)
        elif do=='point':
            q=s.headpos(arg,T) if arg in s.C else V3((0,0,.8)) if arg=='well' or arg not in MARK[s.place] else V3((*MARK[s.place][arg][:2],1.1)); v=c.W.inverted()@q; sd='L' if v.x>0 else 'R'; h=c.W@V3((c.sh.x*(1 if sd=='L' else -1),c.sh.y,c.sh.z)); d=(q-h).normalized(); c.hand(sd,h+d*.50*k,point=d,curl=.12)
        elif do=='eat':
            sd,q=('L',1) if arg=='left' else('R',-1); u=(T*.30+c.seed*.1)%1; m=ease(u/.28)*(1-ease((u-.42)/.25)); lo=V3((q*.10,-.30,-.40)); hi=V3((q*.05,(c.hd.y-c.sh.y)/k-.205,(c.hd.z-c.sh.z)/k-.165)); h=lo.lerp(hi,m); c.hand(sd,L(h),pole=(q*.8,.3,-1),point=D((-q*.4,-.35+.75*m,.25+.5*m)),curl=.75); c.hand('R' if sd=='L' else 'L',L((-q*.06,-.27,-.44)),point=D((q*.6,-.7,0)),curl=.35)
            if m>.8: c.F['jawOpen']=c.F.get('jawOpen',0)+.12
        elif do=='pull':
            P0=V3((-.163,0,2.27)); Q=c.W@V3((0,c.sh.y-.42*k,.80)); on=s.moving(T); ph=T*3.1
            for sd,q in(('L',0),('R',math.pi)): u=.5+.5*math.sin(ph+q); h=Q+(P0-Q)*(.16+(.16*u if on else (.13 if q else .02))); c.hand(sd,h,curl=1.25,point=(P0-Q).normalized().cross(V3((0,0,1)))*(1 if sd=='L' else -1))
            act.turn(c.rig,'spine03',0,6+4*math.sin(ph*2)*on,0)
        tie=arg if do=='tie' else next((a for a in s.C if a!=w and s.here(a,T) and s.state(a,T)['do']==f'tie:{w}'),None)
        if tie in s.C:
            q=s.C[tie]; h=((c.W@c.sh+q.W@q.sh)/2); h=V3(((c.W.translation.x+q.W.translation.x)/2,(c.W.translation.y+q.W.translation.y)/2,min((c.W@c.sh).z,(q.W@q.sh).z)-.24)); F_=D((0,-1,0)); F2=q.W.to_3x3()@V3((0,-1,0)); h+=(F_+F2)*.16; v=c.W.inverted()@h; sd='L' if v.x>0 else 'R'; wob=.008*math.sin(T*4.2)
            if do=='tie': c.hand(sd,h+V3((wob,0,.03)),point=(h-c.W@c.sh).normalized(),curl=.8); c.hand('R' if sd=='L' else 'L',h+V3((-wob,0,-.03)),point=(h-c.W@c.sh).normalized(),curl=.8)
            else: c.hand(sd,h,point=(h-c.W@c.sh).normalized(),curl=.4)
        # head, eyes, face, lips
        l=s.say(w,T); tk=0
        if l: tk=min(1,(T-l['on']+.2)/.3,(l['off']+.2-T)/.3)
        n=noise.noise((T*1.3,c.seed,5)); ex=(n*3*tk,noise.noise((T*2.1,c.seed,9))*4.5*tk,noise.noise((T*.5,c.seed,3))*3)
        face=A[st['face']]; asleep=st['face']=='asleep'
        if not asleep: c.look(tuple(s.lookpos(w,T)),.62 if p!='lie' else .7,1,ex)
        else: c.look(tuple(s.headpos(w,T)+(V3((-.15,-.3,1.4)) if p=='lie' else c.W.to_3x3()@V3((0,-1,-.8)))),.6,0)
        c.face({a:v*(.62 if tk and a in('mouthSmileLeft','mouthSmileRight','jawOpen','mouthFrownLeft','mouthFrownRight') else .92) for a,v in face.items()})
        if st['face']=='laugh': j=math.sin(T*13+c.seed); act.turn(c.rig,'spine01',0,j*.9,0); c.F['jawOpen']=c.F.get('jawOpen',0)*(.85+.15*j)
        if not asleep: c.blink(T,2.4+(c.seed%7)*.22,.4)
    def snap(s,c): return {b.name:(b.rotation_quaternion.copy() if b.rotation_mode=='QUATERNION' else tuple(b.rotation_euler),b.location.copy()) for b in c.rig.pose.bones},c.rig.location.copy(),c.rig.rotation_quaternion.copy(),dict(c.F)
    def frame(s,T):
        on=[w for w in s.C if s.here(w,T)]
        for w in on: r=s.root(w,T); s.C[w].at(*r[:4]); st=s.state(w,T); 
        for w in on:       # seat and bed heights before hands reach for each other
            c=s.C[w]; st=s.state(w,T); r=s.root(w,T)
            if st['pose'] in('sit','kneel') and r[4] is None: sz=s.seatz(st) if st['pose']=='sit' else None; c.rig.location.z=(sz-c.hip+.055*c.k) if sz else r[2]-c.hip+.17*c.k; c.W=Matrix.LocRotScale(c.rig.location,c.rig.rotation_quaternion,None)
        for w in s.C:
            c=s.C[w]
            if w not in on: c.rest(); c.at(0,0,-60); c.apply(); continue
            i=s.seg(w,T); t,st=s.T[w][i]; r=s.root(w,T); b=r[5]
            if r[4] is None and b<1 and i and not s.T[w][i-1][1]['off']:
                old=dict(s.T[w][i-1][1]); g=(r[0],r[1],r[2],r[3],None,1)
                if st.get('go'): old=dict(st,pose='stand',do='none')
                s.pose(w,old,T,g); a=s.snap(c); s.pose(w,st,T,g); 
                for pb in c.rig.pose.bones:
                    q,l=a[0][pb.name]
                    if pb.rotation_mode=='QUATERNION': pb.rotation_quaternion=q.slerp(pb.rotation_quaternion,b)
                    else: pb.rotation_euler=tuple(x+(y-x)*b for x,y in zip(q,pb.rotation_euler))
                    pb.location=l.lerp(pb.location,b)
                c.rig.location=a[1].lerp(c.rig.location,b); c.rig.rotation_quaternion=a[2].slerp(c.rig.rotation_quaternion,b); c.W=Matrix.LocRotScale(c.rig.location,c.rig.rotation_quaternion,None); c.F=mixf(a[3],c.F,b)
            else:
                s.pose(w,st,T,r)
                if i and T-t<.6 and not st.get('snap') and s.T[w][i-1][1]['face']!=st['face']: f0=A[s.T[w][i-1][1]['face']]; b=ease((T-t)/.6); c.F=mixf(f0,c.F,b)
            l=s.say(w,T)
            if l:
                # lip frames start at the start of the recording, which is a little before the first sound
                j=int((T-l['t'])*24)
                if 0<=j<len(l['lip']):
                    for a,v in l['lip'][j].items(): c.F[a]=c.F.get(a,0)+v*.8
            c.apply()
        s.place_items(T)
    # ---- bucket, door and other things that move
    def track(s,thing,T,vals,start,dur=2.0):
        v=start; 
        for t,th,to,sec in s.d['events']:
            if th!=thing or t>T or to not in vals: continue
            v=v+(vals[to]-v)*ease((T-t)/(sec or dur))
        return v
    def moving(s,T): return any(th=='bucket' and to in('up','rim','down','deep') and t<=T<=t+(sec or 2.4) for t,th,to,sec in s.d['events'])*1.0
    def bucket(s,T):
        z=s.track('bucket',T,dict(up=.98,rim=.72,down=-1.6,deep=-5.2),.92,2.4); a=.02*math.sin(T*2.35)+(.05 if s.moving(T) else 0)*math.sin(T*3.1)
        for t,th,to,sec in s.d['events']:
            if th=='bucket' and to=='swing' and t<=T: a+=.20*math.sin((T-t)*2.35)*ease((T-t)/1.2)
            if th=='bucket' and to=='tug' and t<=T: a+=sum(.10*math.exp(-(T-t-q)*3)*math.sin((T-t-q)*22)*(T>t+q) for q in(0,.75)); z+=sum(-.10*math.exp(-(T-t-q)*7)*(T>t+q) for q in(0,.75))
        return dict(z=z,ang=a,wheel=-z*5.2)
    def door(s,T): return s.track('door',T,dict(open=1.35,close=0,ajar=.35),0,1.4)
    def items(s):
        s.leaf=[]; Tm=(s.t0+s.t1)/2; s.ready=False; s.held=[]
        if s.set=='house':
            o,L=sets.front(); [bpy.data.objects.remove(x) for x in o]
            for sd,q in L: l=J(q,'leaf'+str(sd).replace('-','m')); l.location=(sd*.475,.05,.06); s.leaf.append((sd,l))
        if s.set=='well':
            s.wh=J(sets.pulley(),'pulley'); s.wh.location=(0,0,2.17); s.bk=J(sets.bucket(),'bucket'); s.rb=sets.rope('ropeB',sets.seg((0,0,0),(0,0,-1),60),.009,sets.pm('weave'),8,130)
            pu=next((w for w in s.C if any(st['do']=='pull' and t<s.t1 for t,st in s.T[w]) and s.state(w,s.t1-.05)['do']=='pull'),None)
            if pu: x,y,z,yaw=s.root(pu,s.t1-.05)[:4]; c=s.C[pu]; c.at(x,y,z,yaw); q=c.W@V3((0,c.sh.y-.42*c.k,.80)); g=c.W@V3((.35,-.2,.03)); s.extra.append(sets.rope('ropeA',sets.seg((-.163,0,2.27),tuple(q),40)+sets.seg(tuple(q),(g.x,g.y,.03),14),.012,sets.pm('weave')))
            else: s.extra.append(sets.rope('ropeA',sets.seg((-.163,0,2.27),(-1.24,.02,1.05),40)+[V3((-1.28+math.cos(i*.7)*.10,math.sin(i*.7)*.10,1.05+.012*i)) for i in range(30)],.012,sets.pm('weave')))
        if s.set=='room':
            lie=[w for w in s.C if s.here(w,Tm) and s.state(w,Tm)['pose']=='lie']
            for w in lie: s.C[w].rest(); s.C[w].at(*[*s.root(w,Tm)[:2],.575],s.root(w,Tm)[3],True); s.C[w].arms(.13,-.05)
            bpy.context.view_layer.update(); full=any(s.state(w,Tm).get('mark')=='lie.a' for w in lie)
            s.extra+=[quilt([s.C[w] for w in lie],(-.42,.93,.50,1.40) if full else (-.98,.90,.86 if any(s.here(w,Tm) and s.state(w,Tm).get('mark','').startswith('bed') for w in s.C) and lie else .50,1.42),flat=.44 if full else .45,lift=.02 if lie else .03,edge=[((s.C[w].W@s.C[w].hd).x+.235*s.C[w].k,(s.C[w].W@s.C[w].hd).y) for w in lie])]
            if lie: s.extra.append(pillow(-.76,1.20,.50,.1)); 
            s.extra.append(pillow(-.76,.72,.50) if full else pillow(-.80,1.18,.55) if not lie else pillow(-.74,.98,.62,.4))
            for q in s.extra[1:]: q.name='pillow'+str(s.extra.index(q))
        for t,th,to,sec in s.d['events']:
            if th=='wet' and to=='on' and t<s.t1 and not any(a[1]=='wet' and a[2]=='off' and t<a[0]<s.t1 for a in s.d['events']):
                m=sets.cm('wetmark',(.045,.030,.020),.06); path=[(-1.50+.13*i,1.02-.19*i) for i in range(9)] if s.set=='room' else [(.05*i,-.75-.42*i) for i in range(8)]
                for i,(x,y) in enumerate(path):
                    for q,sz in((0,1),(1,.70)):
                        X,Y=x+(.085 if i%2 else -.085),y-(.085 if q else 0); hit=s.bv.ray_cast(V3((X,Y,1.2)),V3((0,0,-1)))[0]; o=sets.lathe('wet',[(.001,.007),(.036*sz,.006),(.044*sz,-.004)],m,(X,Y,(hit.z if hit else 0)+.003),16); o.scale=(1,1.6 if not q else 1,1); s.extra.append(o)
                break
        for w in s.C:
            for t,st in s.T[w]:
                do,_,arg=st['do'].partition(':'); it={'lantern':'lantern','pot':'pot'}.get(do) or (arg if do in('hold','give') else 'roti' if do=='eat' else None)
                if it and t<s.t1 and not any(h[0]==w and h[1]==it for h in s.held): s.held.append((w,it,s.make(it,w)))
                if st.get('scarf') and st['scarf']!='off' and t<s.t1 and not any(h[0]==w and h[1]=='scarf2' for h in s.held): s.held.append((w,'scarf2',s.make('scarf2',w)))
    def make(s,it,w):
        n=f'{it}_{w}'; red=sets.cm('redcloth',(.55,.018,.016),.75)
        if it=='pot': return sets.pot(n,(0,0,0),.8)
        if it=='lantern': o=J(world.P('lantern',0,0),n); return o
        if it=='thali': return sets.lathe(n,[(.001,0),(.13,0),(.145,.018),(.14,.018),(.125,.006),(.001,.006)],sets.cm('brass',(.62,.42,.14),.35,.8))
        if it=='scarf':
            import bmesh; bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=22,v_segments=14,radius=1)
            for v in bm.verts: q=noise.noise(v.co*2.1)*.30+noise.noise(v.co*5)*.12; v.co=V3((v.co.x*.085*(1+q),v.co.y*.055*(1+q),v.co.z*.035*(1+q)))
            return sets.finish(bm,n,red,1,True)
        if it=='scarf2': # a cloth strip of length 1 along x that sags by 1
            import bmesh; bm=bmesh.new(); N=26; R=[]
            for i in range(N+1): u=i/N; z=-4*u*(1-u); q=.022*(1+.5*math.sin(u*9)); R.append([bm.verts.new((u,a*q,z+b)) for a,b in((-1,.02),(0,.05+.02*math.sin(u*14)),(1,.02),(0,-.01))])
            for i in range(N):
                for j in range(4): bm.faces.new((R[i][j],R[i][(j+1)%4],R[i+1][(j+1)%4],R[i+1][j]))
            return sets.finish(bm,n,red,1,True)
        import people      # a flat round bread, its picture laid on from above
        o=sets.lathe(n,[(.001,.004),(.03,.007),(.06,.004),(.088,.005),(.092,0),(.085,-.004),(.001,-.004)],people.mat('roti',HERE+'/tex/roti.png',rough=.85,double=True))
        uv=o.data.uv_layers[0].data
        for l in o.data.loops: v=o.data.vertices[l.vertex_index].co; uv[l.index].uv=(v.x/.19+.5,v.y/.19+.5)
        return o
    def wrist(s,c,sd): return c.W@c.rig.pose.bones['wrist.'+sd].head
    def palm(s,c,sd): b=c.rig.pose.bones; return c.W@(b['wrist.'+sd].head.lerp(b['finger3-1.'+sd].head,.9))
    def place_items(s,T):
        bpy.context.view_layer.update(); s.lamps=[]; far=V3((0,0,-60))
        for w,it,o in s.held:
            c=s.C[w]; on=s.here(w,T); st=s.state(w,T); do,_,arg=st['do'].partition(':'); o.rotation_mode='XYZ'; k=c.k; yaw=rad(s.root(w,T)[3])
            if it=='scarf2':
                q=st.get('scarf')
                if not on or not q or q=='off' or not (q=='bed' or (q in s.C and s.here(q,T))): o.location=far; continue
                b=V3((-.98,.47,.36)) if q=='bed' else None; best=min(((s.wrist(c,sd),x) for sd in 'LR' for x in ([b] if b else [s.wrist(s.C[q],z) for z in 'LR'])),key=lambda p:(p[0]-p[1]).length); a,b=best; d=b-a; L=max(.04,d.length); o.location=a; o.rotation_euler=(0,0,math.atan2(d.y,d.x)); o.rotation_euler=(0,-math.asin(max(-1,min(1,d.z/L))),math.atan2(d.y,d.x)); o.scale=(L,1,max(.03,math.sqrt(max(0,.62**2-L*L))*.42)); continue
            use=on and (do==it or arg==it or (do=='eat' and it=='roti'))
            if not use: o.location=far; continue
            if it=='pot': o.location=c.W@V3((.27*k,c.sh.y-.03,c.sh.z-.62*k)); continue
            if it=='lantern': p=s.palm(c,'R'); sw=.05*math.sin(T*2.2); o.location=p+V3((sw*.2,0,-.31)); o.rotation_euler=(sw,sw*.6,yaw); s.lamps.append(tuple(p+V3((0,0,-.17)))); continue
            if do=='eat': o.location=s.palm(c,'L' if arg=='left' else 'R')+V3((0,0,.012)); o.scale=(.42,.42,1); o.rotation_euler=(rad(58),rad(18),yaw); continue
            o.location=(s.palm(c,'L')+s.palm(c,'R'))/2+V3((0,0,.02)); o.rotation_euler=(0,0,yaw)
        if s.set=='well':
            q=s.bucket(T); h=V3((.19,0,2.17)); an=q['ang']; L=h.z-(q['z']+.46); s.rb.location=h; s.rb.rotation_euler=(0,an,0); s.rb.scale=(1,1,L); s.bk.location=h+Euler((0,an,0)).to_matrix()@V3((0,0,-L-.46)); s.bk.rotation_euler=(0,an,0); s.wh.rotation_euler=(0,q['wheel'],0)
        for sd,l in s.leaf: l.rotation_euler=(0,0,-sd*s.door(T))
    # ---- the camera
    def facing(s,w,T):
        v=s.lookpos(w,T)-s.headpos(w,T); v.z=0; st=s.state(w,T); yaw=s.root(w,T)[3]; f=V3((math.sin(rad(yaw)),-math.cos(rad(yaw)),0))
        if v.length<.2 or st.get('look')=='camera': return f
        v.normalize(); a=wrap(math.degrees(math.atan2(v.y,v.x)-math.atan2(f.y,f.x))); a=max(-65,min(65,a))*.6; return Matrix.Rotation(rad(a),3,'Z')@f
    def bodies(s,T):
        s.frame(T); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); s.body={}
        for w,c in s.C.items():
            if not s.here(w,T): continue
            V=[];F=[]
            for o in c.obs:
                if any(x in o.name for x in('lash','brow','high-poly','teeth','tongue')): continue
                e=o.evaluated_get(dg); m=e.to_mesh(); n=len(V); W=e.matrix_world.copy(); V+=[W@v.co for v in m.vertices]; F+=[tuple(i+n for i in p.vertices) for p in m.polygons]; e.to_mesh_clear()
            s.body[w]=BVHTree.FromPolygons(V,F); b=c.rig.pose.bones['head']; e=c.W@(b.matrix@b.bone.matrix_local.inverted()@(c.hd+V3((0,-.055,.055))*c.k)); s.dh[w]=e-s.head0(w,T)
    def blocked(s,p,q,but=()):
        d=q-p; L=d.length; n=0
        for w,b in s.body.items():
            if w in but: continue
            h=b.ray_cast(p,d/L,L-.10); n+=h[0] is not None
        return n
    def clear(s,p,q,skip=.12):
        d=q-p; L=d.length
        if L<.05: return True
        h=s.bv.ray_cast(p,d/L,L-skip); return h[0] is None
    def solve(s):
        d=s.d; f=d['f']; W=[w for w in d['who'] if w in s.C]; Ta=s.t0+.02; Tb=max(Ta,s.t1-.05); Tm=(Ta+Tb)/2; P=[w for w in s.C if s.here(w,Tm)]; s.W=W
        if not W and f in('close','mid','eyes','low','hands','feet','back','top','pov','two','over'): W=P[:2]
        if f in('two','over') and len(W)<2: f='mid'
        if not W and f not in('insert','well','up','wide'): f='wide'
        s.bodies(Tm); front=V3((*FRONT[s.place],0)); mv=d['move'] or {'wide':'push','insert':'still','eyes':'push','up':'still','pov':'still'}.get(f,'push'); slow=.5 if d['speed']=='slow' else 1; dur=s.t1-s.t0; amt=min(1,dur/6)*(1.6 if d['speed']=='hard' else 1)
        cand=[]     # (cost bias, camera, target, lens)
        hp=lambda w,T=Tm:s.headpos(w,T); rot=lambda v,a:Matrix.Rotation(rad(a),3,'Z')@v
        if f=='wide':
            for n,(p,q,l) in enumerate(WIDE[s.place]):
                if d['v'] is not None and n!=d['v']-1 and d['v']<=len(WIDE[s.place]): continue
                q=V3(q)
                if P: c=sum((hp(w) for w in P),V3())/len(P); q=q.lerp(V3((c.x,c.y,q.z)),.55)
                cand.append((n*1.5,V3(p),q,l))
        elif f=='insert':
            I={'bucket':((.19,0,s.bucket(Tm)['z']+.2),((-1.5,-2.6,1.55),(2.1,-2.4,1.5),(-2.2,2.0,1.5)),58),'rope':((.05,0,1.7),((-1.1,-2.3,1.25),(1.6,-2.2,1.2)),70),'wheel':((0,0,2.2),((-1.2,-1.9,1.5),(1.5,-1.8,1.55)),70),'water':((0,0,-5.5),((.25,-.35,2.3),),30),'sky':((0,30,16),((.5,-7,1.0),),24),
               'door':((0,0,1.1),((-.9,-2.9,1.25),(1.2,-2.7,1.2)),40) if s.set=='house' else ((-1.55,1.7,1.05),((-.55,-1.2,1.3),(-1.3,-1.6,1.2)),42),'lamp':((-.12,1.65,1.50),((-.55,.35,1.55),(.35,.35,1.5)),62),'window':((1.02,1.75,1.5),((.55,-.6,1.45),(1.4,-.5,1.45)),45),'floor':((-.75,.15,0),((.35,-1.5,.62),(-1.5,-1.4,.75)),42) if s.set=='room' else ((.2,-2.0,.05),((1.3,-4.0,.55),(-1.2,-3.8,.5)),50)}
            q,ps,l=I.get(d['thing'],I['sky']) if not(d['thing'] in('bucket','rope','wheel','water') and s.set!='well') else I['sky']; cand=[(i,V3(p),V3(q),l) for i,p in enumerate(ps)]
            if P and s.set=='well' and d['thing'] in('bucket','rope','wheel'): v=V3(ps[0])-V3((q[0],q[1],0)); cand+=[(4+abs(g)*.02,V3((q[0],q[1],0))+Matrix.Rotation(math.radians(g),3,'Z')@v,V3(q),l) for g in(35,-35,70,-70,105,-105,140,-140,180)]
        elif f=='well': n_=int(d['id'])%3; cand=[((i-n_)%3,V3(p),V3(q),l) for i,(p,q,l) in enumerate((((.15,-.62,2.75),(0,-.12,0),26),((-.62,.50,2.05),(.10,-.10,-.6),26),((.70,.58,1.80),(-.10,-.10,-1.1),26)))]
        elif f=='up': c=sum((hp(w) for w in P),V3((0,0,0)))/max(1,len(P)) if P else V3((0,0,1)); n_=V3((c.x,c.y,0)); n_=n_.normalized() if n_.length>.1 else V3((0,-1,0)); cand=[(0,n_*-.60+V3((0,0,-1.75)),(c*.8+n_*.0+V3((0,0,.02))) if P else V3((0,0,1.0)),30)]
        elif f=='top': c=sum((hp(w) for w in W),V3())/len(W); cand=[(i,c+V3((x,y,1.55 if s.set!='room' else 1.0)),c+V3((0,0,-.35)),24 if s.set!='room' else 20) for i,(x,y) in enumerate(((.12,-.55),(-.4,.4),(.5,.3)))]
        elif f=='pov': a=hp(W[0]); q=s.lookpos(W[0],Tm); cand=[(0,a+(q-a).normalized()*.16,q,32)]
        elif f=='two':
            a,b=hp(W[0]),hp(W[1]); c=(a+b)/2; ab=b-a; ab.z=0; L=max(ab.length,.25); n=V3((-ab.y,ab.x,0)); n=n.normalized() if n.length>.05 else V3((0,-1,0)); l=45
            for q in(1,-1):
                for g in(0,18,-18,35,-35,55,-55):
                    for h in(1,1.25): D=max(1.25,(L+.75)*l/36*1.02,(abs(a.z-b.z)+.55)*l/20.25)*h; v=rot(n*q,g); cand.append((abs(g)*.05+(h-1)*8+(6 if (v.dot((front-c).normalized())<0) else 0),c+v*D+V3((0,0,.02)),c+V3((0,0,-.13)),l))
        else:
            w=W[-1] if f=='over' else W[0]; a=hp(w); F=s.facing(w,Tm); st=s.state(w,Tm); lie=st['pose']=='lie'; k=s.C[w].k; o=hp(W[0]) if f=='over' else None
            D,l,dz,h={'close':(1.05,58,-.05,0),'eyes':(.78,72,.0,.02),'mid':(1.70,46,-.135,.0),'over':(0,50,-.05,0),'back':(1.5,45,-.10,.12),'low':(1.45,34,-.10,-.75),'hands':(.85,55,0,.28),'feet':(1.35,48,0,.30)}[f]; D*=.55+.45*k
            if f=='over':
                v=(o-a); v.z=0; L=v.length; v.normalize(); n=V3((-v.y,v.x,0))
                for q in(1,-1):
                    for b,x in((.62,.30),(.75,.38),(.50,.34),(.95,.42),(.75,.52),(.95,.66),(1.1,.85)): p=o+v*b+n*q*x+V3((0,0,.10 if o.z-a.z<.18 else -.02)); cand.append((b*4+(5 if (n*q).dot(front-a)<0 else 0),p,a.lerp(o,.06)+n*q*.05+V3((0,0,-.05)),max(38,min(75,34*(L+b)/ .95))))
            else:
                if st.get('mark')=='deep': D*=.62; l*=.60; h+=.10
                tz=a.copy(); s.aimpt=None
                if f=='hands': s.frame(Tm); c=s.C[w]; tz=(s.palm(c,'L')+s.palm(c,'R'))/2; h=.25
                if f=='feet': r=s.root(w,Tm); tz=V3((r[0],r[1],r[2]+.12))
                if f in('hands','feet'): s.aimpt=tz.copy()
                base=[28,-28,12,-12,45,-45,62,-62,80,-80] if f!='back' else [160,-160,180,145,-145,125,-125]
                gd=s.lookpos(w,Tm)-a; dn=max(0,min(.55,-gd.z/max(.2,gd.length)-.12)) if f in('close','mid','eyes') and not lie and not st.get('to') else 0
                if dn: base=[14,-14,28,-28,40,-40,0,55,-55]
                for g in base:
                    for m in(1,1.2,.85):
                        if lie: gz=s.lookpos(w,Tm)-a; gz=gz.normalized() if st['face']!='asleep' and gz.length>.1 else V3((-.1,-.35,.9)); v=(gz*.75+rot(V3((.12,-.62,.50)),g*.55)).normalized()*D*m; p=tz+v
                        else: v=rot(F,g)*D*m; p=tz+v+V3((0,0,(h if f!='low' else max(.32-tz.z,h))-dn*D*.95))
                        side=v.dot(front-a); q=tz+V3((0,0,dz)); 
                        if f in('close','mid','eyes','low'): lk=rot(F,0); r_=v.normalized(); sd=V3((-r_.y,r_.x,0)); q+=sd*(.085 if f!='mid' else .14)*(1 if sd.dot(lk)>0 else -1)*(.5 if f=='eyes' else 1)*D
                        cand.append(((abs(abs(g)-28) if f!='back' else abs(abs(g)-155))*.10+abs(m-1)*14+(3.5 if side<0 else 0),p,q,l))
        if d['side'] and len(cand)>1: cand=[(b,p,V3(q),l) for b,p,q,l in cand]; 
        # score: nothing in the way, inside the room, everybody readable
        B=BOX.get(s.place); best=[]; heads=[(w,hp(w)) for w in P]; subj=[V3(hp(w)) for w in W] or [h for _,h in heads]
        for b,p,q,l in cand:
            c=b
            if B: c+=60*sum(max(0,B[i][0]-p[i])+max(0,p[i]-B[i][1]) for i in range(3))+(25 if any(p[i]<B[i][0] or p[i]>B[i][1] for i in range(3)) else 0)
            deep=W and s.state(W[0],Tm).get('mark')=='deep'
            if deep: c+=200*max(0,math.hypot(p.x,p.y)-.70)
            if f not in('up','well'):
                n=s.bv.find_nearest(p); g=(n[0]-p).length if n[0] else 9; c+=60*max(0,.28-g)
                if s.set!='room' and p.z<.25 and not deep: c+=20
            if f not in('up','pov','insert','well'):
                for h in ([s.aimpt] if s.aimpt else subj): c+=0 if s.clear(p,h) else 40
                me_=W if f in('two','wide') else [W[-1] if f=='over' else W[0]] if W else []
                for i,h in enumerate([s.aimpt] if s.aimpt else [hp(w) for w in me_]): c+=45*min(1,s.blocked(p,h,[me_[i]] if i<len(me_) else ()))+(12*min(1,s.blocked(p,h+V3((0,0,-.30)),[me_[i]] if i<len(me_) else ())) if f not in('over','eyes') and not s.aimpt else 0)
                for w in me_:
                    if f not in('back','feet','hands'): cd=(p-hp(w)); cd.z=0; c+=max(0,-(cd.normalized().dot(s.facing(w,Tm)))+(.10 if f!='two' else -.1))*(16 if f!='wide' else 4)
                if s.blocked(p+V3((0,0,.0)),p+(q-p).normalized()*.55): c+=40
                if f in('mid','two','wide'): c+=sum(0 if s.clear(p,h+V3((0,0,-.35))) else 9 for h in subj)
                for w,h in heads:
                    if h in subj and f!='two': continue
                    for t_ in subj:      # another head between the camera and the subject
                        v=t_-p; L=v.length; v/=max(L,.01); x=(h-p).dot(v)
                        if .05<x<L-.12 and ((h-p)-v*x).length<(.17 if f!='over' else .02): c+=26
            if f=='insert':      # nobody stands in front of the thing
                L_=(q-p).length; fw=(q-p)/max(L_,.01); c+=30*min(1,s.blocked(p,q))
                for w,h in heads:
                    for z in(0,-.45): v=h+V3((0,0,z))-p; x=v.dot(fw); c+=18 if .1<x<L_+.3 and (v-fw*x).length/x*l/18<1.05 else 0
            if f=='two':      # both heads whole in the picture, also after the camera has moved in
                fw=(q-p).normalized(); r=fw.cross(V3((0,0,1))).normalized(); u=r.cross(fw)
                for h in subj: v=h+V3((0,0,.13))-p; x=max(.1,v.dot(fw)*.88); c+=40*max(0,abs(v.dot(u)/x)*l/18*16/9-.92)+40*max(0,abs(v.dot(r)/x)*l/18-.88)
            if f=='wide' and heads:
                fw=(q-p).normalized(); r=fw.cross(V3((0,0,1))).normalized(); u=r.cross(fw)
                for w,h in heads:
                    for z in(0,-.8): v=h+V3((0,0,z))-p; x=v.dot(fw); c+=(30 if x<.3 or abs(v.dot(r)/x)*l/18>.92 or abs(v.dot(u)/x)*l/18*16/9>.94 else 0)
                    c+=(h-p).length*.8
            best.append((c,p,q,l))
        best.sort(key=lambda x:x[0]); s.cost=round(best[0][0],1); s.key=(hp(W[-1] if f=='over' else W[0]) if W else hp(P[0]) if f=='up' and P else None); c,p,q,l=best[min(1,len(best)-1) if d['side'] else 0]; s.pick=(p.copy(),q.copy(),l)
        # the camera follows somebody who walks
        fol=(W[-1] if f=='over' else W[0]) if W and f not in('wide','top','two','pov','insert','well','up') else None; ref=hp(fol) if fol else None
        def follow(T):
            if not fol: return V3(),V3()
            Q=[s.headpos(fol,max(s.T[fol][0][0],min(max(T+x,Ta),Tb))) for x in(-.5,-.25,0,.25,.5)]; o=sum(Q,V3())/5-ref; o.z*=.5; return o*(.75 if o.length>.15 else .35),o
        R=random.Random(d['id']); ph=[R.uniform(0,99) for _ in range(4)]
        def cam(T):
            u=(T-s.t0)/max(.1,dur)*amt*slow; u=u if dur<2 else ease(u*.5/max(amt*slow,.01))*2*amt*slow*.5+u*.5; a,b=follow(T); P_,Q_=p+a,q+b; v=P_-Q_; r=v.length
            if mv=='push': v=v*(1-.17*u)
            elif mv=='pull': v=v*(1-.10+.19*u)
            elif mv in('left','right'): v=rot(v,(9 if mv=='right' else -9)*(u-.5*amt))
            elif mv=='rise': v=v+V3((0,0,.30*r*u*.6))
            elif mv=='drop': v=v+V3((0,0,.18*r*(1-u)))
            sh=(.016 if mv=='shake' else .0022 if f!='insert' else .0012)*max(.6,r); n=V3([noise.noise((T*(1.9 if mv=='shake' else .55),ph[i],0)) for i in range(3)])*sh
            c_=Q_+v+n
            if B: c_=V3([min(max(c_[i],B[i][0]),B[i][1]) for i in range(3)])
            fp=s.headpos(fol,T) if fol else Q_ if f in('insert','well','up','pov') or not W else sum((s.headpos(w,T) for w in W),V3())/len(W); return c_,Q_+n*.6,l,(fp-c_).length
        s.cam=cam; s.ready=True
