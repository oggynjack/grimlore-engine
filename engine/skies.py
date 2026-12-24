# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
# three skies as wrap-around pictures: day haze, dusk, and night with stars and a moon
import numpy as np; from PIL import Image; from scipy.ndimage import gaussian_filter as G, zoom
W,H=4096,2048; r=np.random.default_rng(4); el=np.linspace(90,-90,H)[:,None]; az=np.linspace(0,360,W,endpoint=False)[None]
def grad(st):
    e=np.array([s[0] for s in st]); c=np.array([s[1] for s in st],float); o=np.argsort(e); return np.stack([np.interp(el[:,0],e[o],c[o,i]) for i in range(3)],-1)[:,None]*np.ones((1,W,1))
def fb(sx,sy,s): 
    a=0
    for i,(q,w) in enumerate(((1,1),(2,.5),(4,.28),(8,.15))): n=r.random((sy*q,sx*q)); n=np.concatenate([n,n[:,:2]],1); a=a+w*zoom(n,(H/n.shape[0],W*1.0/(n.shape[1]-2)),order=3,mode='nearest')[:H,:W]
    a=(a-a.min())/(a.max()-a.min()); return a
def out(a,n): a=a+r.normal(0,.9,a.shape); Image.fromarray(a.clip(0,255).astype('uint8')).save(f'film/media/{n}.png')
day=grad([(90,(38,92,176)),(35,(66,132,206)),(14,(120,176,224)),(5,(176,204,222)),(0,(224,212,186)),(-90,(190,168,130))]); c=np.clip((fb(6,14,1)-.56)*3.2,0,1)*np.clip(el/14,0,1)*np.clip((70-el)/40,0,1); day=day*(1-.55*c[...,None])+np.array([244,238,226])*.55*c[...,None]; out(day,'sky_day')
dk=grad([(90,(30,34,78)),(45,(54,50,104)),(22,(120,78,112)),(9,(214,116,84)),(0,(250,164,96)),(-90,(120,78,60))]); c=np.clip((fb(5,26,2)-.50)*3.4,0,1)*np.clip(el/6,0,1)*np.clip((50-el)/30,0,1); dk=dk*(1-.6*c[...,None])+np.array([255,150,92])*np.clip((34-el)/34,.25,1)[...,None]*.6*c[...,None]; out(dk,'sky_dusk')
ng=grad([(90,(5,8,22)),(40,(9,15,38)),(12,(19,31,66)),(0,(38,54,96)),(-90,(14,18,30))]); st=np.zeros((H,W)); n=5200; y=r.integers(0,int(H*.52),n); x=r.integers(0,W,n); st[y,x]=r.pareto(1.5,n).clip(0,9)*46; st=G(st,.75,mode='wrap')*3.2; ng+=st[...,None]*np.array([.92,.96,1.1])*np.clip(el/10,0,1)[...,None]
out(ng,'sky_night'); print('skies ok')
