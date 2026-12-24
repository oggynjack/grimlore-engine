# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
# mud, sand, stone, wood, thatch, rope: drawn in code, tileable, with normal maps
import numpy as np, os
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom
from scipy.spatial import cKDTree
O=os.path.dirname(os.path.abspath(__file__))+"/tex/"; N=1024; R=np.random.default_rng(11)
def fbm(o=6,b=4,g=.55,sx=1,sy=1,n=N):
    a=np.zeros((n,n)); k=1; t=0
    for i in range(o):
        fx,fy=min(n,int(b*sx*2**i)),min(n,int(b*sy*2**i)); r=R.random((fy,fx)); r=np.pad(r,3,mode='wrap'); z=zoom(r,((n/fy),(n/fx)),order=3 if min(fx,fy)<300 else 1); oy,ox=int(3*n/fy),int(3*n/fx); a+=k*z[oy:oy+n,ox:ox+n]; t+=k; k*=g
    a/=t; return (a-a.min())/(a.max()-a.min())
def cells(n,sx=1,sy=1):
    P=R.random((n,2)); Q=np.concatenate([P+[i,j] for i in(-1,0,1) for j in(-1,0,1)]); ids=np.tile(np.arange(n),9); y,x=np.mgrid[0:N,0:N]/N; w=.012
    q=np.stack([x+w*(fbm(3,6)-.5)*3,y+w*(fbm(3,6)-.5)*3],-1); d,i=cKDTree(Q).query(q.reshape(-1,2),k=2); return (d[:,1]-d[:,0]).reshape(N,N)*np.sqrt(n), ids[i[:,0]].reshape(N,N)
def save(name,rgb,h,s=4.0):
    Image.fromarray((np.clip(rgb,0,1)*255).astype('uint8')).save(O+name+'.jpg',quality=92)
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))*s*4; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*s*4; n=np.stack([-gx,gy,np.ones_like(h)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); Image.fromarray(((n*.5+.5)*255).astype('uint8')).save(O+name+'_n.jpg',quality=93)
def mix(a,b,t): t=np.clip(t,0,1)[...,None]; return np.array(a)*(1-t)+np.array(b)*t
f1,f2,f3=fbm(7,3),fbm(6,8),fbm(4,40)
e,_=cells(46); crack=np.clip(1-e/.013,0,1)*np.clip((f1-.52)*6,0,1)
patch=np.clip((fbm(6,3)-.62)*14,0,1)
straw=gaussian_filter((R.random((N,N))>.9988).astype(float),(.8,5),mode='wrap')+gaussian_filter((R.random((N,N))>.9988).astype(float),(4,.9),mode='wrap'); straw=np.clip(straw*18,0,1)
h=.5*f1+.25*f2+.08*f3-.20*crack-.22*patch+.05*straw
c=mix((.60,.42,.27),(.74,.56,.37),f1*.7+f2*.3); c=mix((0,0,0),(1,1,1),np.ones((N,N)))*c; c=c*(1-.38*crack[...,None]); c=c*(1-patch[...,None])+np.array((.47,.30,.19))*(.85+.3*f2[...,None])*patch[...,None]; c+=straw[...,None]*np.array((.12,.10,.05)); c*=(.9+.2*f3[...,None]); save('mud',c,h,5)
f=fbm(6,3); rip=np.sin((np.mgrid[0:N,0:N][0]/N*26+fbm(4,3)*3.2)*2*np.pi)*.5+.5; h=.55*f+.10*rip*fbm(3,3)+.10*fbm(3,120); save('sand',mix((.70,.52,.33),(.84,.67,.45),f*.75+rip*.12)*(.93+.14*fbm(3,150)[...,None]),h,3.2)
e,i=cells(40); g=np.clip(e/.10,0,1); g=g*g*(3-2*g); t=R.random(60)[i%60]; h=.55*g+.22*fbm(6,8)*g+.10*t*g; c=mix((.50,.41,.32),(.70,.60,.47),t*.7+.3*f2)*(.42+.58*g[...,None])*(.86+.28*fbm(5,20)[...,None]); save('stone',c,h,6)
f=fbm(7,4); g2=fbm(6,14); sp=np.clip((fbm(5,40)-.76)*6,0,1); save('rock',mix((.42,.34,.27),(.68,.57,.44),f*.7+g2*.3)*(1-.22*sp[...,None]),.6*f+.4*g2-.10*sp,6)
gr=fbm(6,3,.6,sx=9,sy=.6); gf=fbm(4,10,.7,sx=10,sy=.4); h=.6*gr+.4*gf; c=mix((.23,.15,.095),(.44,.31,.20),gr*.6+gf*.4); save('wood',c,h,4)
b=np.abs(((np.mgrid[0:N,0:N][1]/N*5)%1)-.5)*2; gap=np.clip((b-.955)*24,0,1); worn=np.clip((fbm(6,5,.6,sx=4,sy=.7)-.60)*9,0,1); c=mix((.055,.215,.29),(.12,.36,.44),gr); c=c*(1-worn[...,None])+mix((.27,.19,.13),(.42,.31,.22),gf)*worn[...,None]; save('bluewood',c*(1-.85*gap[...,None]),.35*gr+.2*gf-.8*gap-.12*worn,4)
s=fbm(5,4,.8,sx=26,sy=1.4); s2=fbm(4,12,.8,sx=16,sy=.8); lay=((np.mgrid[0:N,0:N][0]/N*4+s2*.22)%1); h=.7*s+.3*s2-.35*np.clip((lay-.86)*7,0,1); c=mix((.30,.22,.12),(.66,.52,.31),s*.6+s2*.4)*(.55+.45*np.clip(1.25-lay**4,0,1)[...,None]); save('thatch',c,h,5)
y,x=np.mgrid[0:N,0:N]/N*16; a=np.abs(np.sin(np.pi*x)); bb=np.abs(np.sin(np.pi*y)); ov=((np.floor(x)+np.floor(y))%2)==0; h=np.where(ov,a,bb); tw=np.sin((x+y)*2*np.pi*3)*.12; c=mix((.40,.30,.18),(.76,.63,.43),h*.85+tw+.1); save('weave',c*(.85+.3*f2[...,None]),h+tw,2.5)
# patchwork quilt
im=np.zeros((N,N,3)); hq=np.zeros((N,N)); pal=[(.52,.13,.10),(.72,.46,.15),(.16,.33,.34),(.60,.27,.14),(.32,.13,.17),(.74,.60,.38),(.20,.24,.38)]; m=8; S=N//m; yy,xx=np.mgrid[0:S,0:S]/S
for j in range(m):
    for k in range(m):
        a,b2=R.choice(len(pal),2,replace=False); t=R.integers(4); u=[(np.sin(xx*31.4)>.55),((xx-.5)**2+(yy-.5)**2<.07),((np.sin(xx*25)*np.sin(yy*25))>.45),(np.abs(xx-.5)+np.abs(yy-.5)<.34)][t]; q=np.where(u[...,None],pal[b2],pal[a]); im[j*S:(j+1)*S,k*S:(k+1)*S]=q; hq[j*S:(j+1)*S,k*S:(k+1)*S]=np.minimum(1,np.minimum(np.minimum(xx,1-xx),np.minimum(yy,1-yy))*9)
st=(np.abs((np.mgrid[0:N,0:N][0]%32)-16)>14)&((np.mgrid[0:N,0:N][1]//7)%2==0); im=np.where(st[...,None],im*.6+.36,im); save('quilt',im*(.72+.4*f2[...,None])*(.86+.14*hq[...,None]),hq*.4-.25*st+.1*f3,3)
g=fbm(5,5); c=mix((.50,.23,.12),(.70,.37,.21),g); save('clay',c,g*.4+.12*np.sin(np.mgrid[0:N,0:N][0]/N*2*np.pi*40),1.5)
print('ok')
