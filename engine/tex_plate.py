# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
# a painted name on a plaster plate, scratched away until nobody can read it
import numpy as np, os, random; from PIL import Image, ImageDraw, ImageFilter
O=os.path.dirname(os.path.abspath(__file__))+'/tex/'; r=random.Random(8); R=np.random.default_rng(8); W,H=1024,512
def up(n,m): a=Image.fromarray((R.random((n,m))*255).astype('uint8')).resize((W,H),Image.BICUBIC); return np.asarray(a)/255.
n=up(5,9)*.5+up(18,34)*.3+up(90,170)*.2; base=np.array([206,190,160])[None,None]*(.72+.45*n[...,None]); im=Image.fromarray(base.clip(0,255).astype('uint8')); h=Image.fromarray((150+60*n).astype('uint8')); d=ImageDraw.Draw(im); g=ImageDraw.Draw(h)
red=(122,34,24)
for k in (22,34): d.rectangle([k,k,W-k,H-k],outline=red,width=5 if k==22 else 2)
def stroke(p,w,c): d.line(p,fill=c,width=w,joint='curve'); [d.ellipse([x-w/2,y-w/2,x+w/2,y+w/2],fill=c) for x,y in (p[0],p[-1])]
y0=175; stroke([(190,y0),(835,y0-6)],20,red)      # a head line with hanging strokes: writing, but no word
for x in range(225,830,88):
    a=r.uniform(-14,14); stroke([(x+a,y0),(x+a+6,y0+150+r.uniform(-14,20))],19,red); q=r.choice((0,1,2)); c=[(x+a,y0+70)]+[(x+a-52*np.sin(t*.52)*(1 if q else .7),y0+70+34*(1-np.cos(t*.52))*(1 if q<2 else -1)) for t in range(1,7)]; stroke(c,16,red)
im=Image.fromarray((np.asarray(im)*(.80+.3*up(40,80))[...,None]).clip(0,255).astype('uint8')); d=ImageDraw.Draw(im)
for i in range(120):      # the knife: dark grooves, a thin light lip under each
    x,y=r.gauss(512,190),r.gauss(255,58); L=r.uniform(70,330); a=r.choice((r.gauss(-.28,.07),r.gauss(-.28,.07),r.gauss(.22,.08))); w=r.choice((2,2,3,3,4,6)); p=[(x+np.cos(a)*L*q+r.uniform(-3,3),y+np.sin(a)*L*q+14*np.sin(q*2)+r.uniform(-3,3)) for q in (-.5,-.2,.1,.35,.5)]
    d.line([(u,v+w*.7) for u,v in p],fill=(214,200,170),width=max(1,w//2)); d.line(p,fill=r.choice(((52,38,27),(66,48,34),(44,31,23))),width=w,joint='curve'); g.line(p,fill=60,width=w,joint='curve')
for i in range(26):      # plaster broken off
    x,y=r.gauss(512,180),r.gauss(255,55); q=r.uniform(8,30); P=[(x+np.cos(k*.785)*q*r.uniform(.5,1.5),y+np.sin(k*.785)*q*r.uniform(.35,.9)) for k in range(8)]; d.polygon(P,fill=r.choice(((128,98,70),(112,84,60),(140,110,80)))); g.polygon(P,fill=100)
im=im.filter(ImageFilter.GaussianBlur(.8)); e=up(7,14); m=np.ones((H,W)); a=np.asarray(im).astype(float)*(.82+.28*e[...,None]); Image.fromarray(a.clip(0,255).astype('uint8')).save(O+'nameplate.jpg',quality=93)
z=np.asarray(h.filter(ImageFilter.GaussianBlur(1.6))).astype(float)/255; gx=(np.roll(z,-1,1)-np.roll(z,1,1))*2.2; gy=(np.roll(z,-1,0)-np.roll(z,1,0))*2.2; N=np.stack([-gx,gy,np.ones_like(z)],-1); N/=np.linalg.norm(N,axis=-1,keepdims=True); Image.fromarray(((N*.5+.5)*255).astype('uint8')).save(O+'nameplate_n.jpg',quality=93)
