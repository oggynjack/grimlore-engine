# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
# acting: face keys and bone poses in plain words
import bpy, math
from mathutils import Vector, Matrix, Quaternion, Euler
FACE=dict(
 calm={'browInnerUp':.25,'mouthSmileLeft':.06,'mouthSmileRight':.06},
 fear={'browInnerUp':.95,'browOuterUpLeft':.35,'browOuterUpRight':.35,'eyeWideLeft':.75,'eyeWideRight':.75,'mouthStretchLeft':.25,'mouthStretchRight':.25,'jawOpen':.10,'mouthFrownLeft':.25,'mouthFrownRight':.25},
 sad={'browInnerUp':.9,'mouthFrownLeft':.45,'mouthFrownRight':.45,'eyeSquintLeft':.25,'eyeSquintRight':.25},
 smile={'browInnerUp':.2,'mouthSmileLeft':.75,'mouthSmileRight':.75,'cheekSquintLeft':.5,'cheekSquintRight':.5,'eyeSquintLeft':.3,'eyeSquintRight':.3},
 laugh={'browInnerUp':.35,'mouthSmileLeft':.95,'mouthSmileRight':.95,'cheekSquintLeft':.8,'cheekSquintRight':.8,'eyeSquintLeft':.7,'eyeSquintRight':.7,'jawOpen':.42,'mouthUpperUpLeft':.3,'mouthUpperUpRight':.3},
 surprise={'browInnerUp':.8,'browOuterUpLeft':.7,'browOuterUpRight':.7,'eyeWideLeft':.6,'eyeWideRight':.6,'jawOpen':.2},
 worry={'browInnerUp':.8,'mouthPressLeft':.3,'mouthPressRight':.3,'mouthFrownLeft':.25,'mouthFrownRight':.25,'eyeSquintLeft':.15,'eyeSquintRight':.15},
 asleep={'eyeBlinkLeft':1,'eyeBlinkRight':1,'browInnerUp':.1})
def keyname(kb,k):
    for q in (k,'!ex-'+k,'viseme_'+k):
        if q in kb: return q
def face(P,vals):
    for o in P['meshes']:
        kb=o.data.shape_keys.key_blocks
        for k in kb[1:]: k.value=0
        for k,v in vals.items():
            q=keyname(kb,k)
            if q: kb[q].value=max(0,min(1,v))
def aim(rig,bn,d,roll=0):
    """turn a bone so that it points along d (rig space), keeping its natural twist"""
    pb=rig.pose.bones[bn]; bpy.context.view_layer.update(); M=pb.matrix.copy(); cur=(M.to_3x3()@Vector((0,1,0))).normalized(); q=cur.rotation_difference(Vector(d).normalized())
    R=(q.to_matrix()@M.to_3x3()).to_4x4(); R.translation=M.translation
    if roll: R=Matrix.Translation(M.translation)@Matrix.Rotation(roll,4,Vector(d).normalized())@Matrix.Translation(-M.translation)@R
    pb.matrix=R; bpy.context.view_layer.update()
def turn(rig,bn,yaw=0,pitch=0,tilt=0):
    """turn a bone in rig axes, degrees: yaw to its left, pitch down, tilt to its left"""
    pb=rig.pose.bones[bn]; bpy.context.view_layer.update(); M=pb.matrix.copy(); t=M.translation.copy()
    R=Matrix.Rotation(math.radians(yaw),3,'Z')@Matrix.Rotation(math.radians(pitch),3,'X')@Matrix.Rotation(math.radians(tilt),3,'Y'); N=(R@M.to_3x3()).to_4x4(); N.translation=t; pb.matrix=N; bpy.context.view_layer.update()
def arm(rig,s,hand,pole=(0,.5,-1),point=None,roll=0):
    """two-bone reach: the wrist goes to hand (rig space)"""
    b=rig.pose.bones; bpy.context.view_layer.update(); A=b['upperarm01.'+s].head.copy(); E=b['lowerarm01.'+s].head.copy(); W=b['wrist.'+s].head.copy(); a=(E-A).length; c=(W-E).length
    T=Vector(hand); D=T-A; L=min(D.length,(a+c)*.995); D.normalize(); x=(a*a-c*c+L*L)/(2*L); h=math.sqrt(max(0,a*a-x*x)); pv=Vector(pole); pv=(pv-D*pv.dot(D)).normalized(); el=A+D*x+pv*h; wr=A+D*L
    for q in('upperarm02.','lowerarm02.'): b[q+s].rotation_quaternion=(1,0,0,0); b[q+s].rotation_mode='QUATERNION'
    aim(rig,'upperarm01.'+s,el-A); aim(rig,'lowerarm01.'+s,wr-b['lowerarm01.'+s].head)
    if point is not None: aim(rig,'wrist.'+s,point,roll)
def curl(rig,s,amt=.35,thumb=.2):
    for f in range(1,6):
        for j in range(1,4):
            n=f'finger{f}-{j}.{s}'
            if n not in rig.pose.bones: continue
            pb=rig.pose.bones[n]; pb.rotation_mode='XYZ'; pb.rotation_euler=(( thumb if f==1 else amt*(1+.1*f)),0,0)
def rest(rig):
    for b in rig.pose.bones: b.matrix_basis=Matrix.Identity(4)
