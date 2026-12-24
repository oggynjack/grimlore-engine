# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
# more people: textures for the old man, the grandmother and the boy
import numpy as np, os, glob
from PIL import Image, ImageFilter, ImageDraw
def packs():
    """folder of the asset packs MPFB installed, newest Blender first"""
    h=os.path.expanduser('~'); r=[os.environ.get('APPDATA','')+'/Blender Foundation/Blender',h+'/Library/Application Support/Blender',h+'/.config/blender']
    f=sorted((p for x in r for p in glob.glob(x+'/*/extensions/.user/user_default/mpfb/data/')),key=lambda p:[int(n) if n.isdigit() else 0 for n in p.replace('\\','/').split('/extensions/')[0].split('/')[-1].split('.')])
    if not f: raise SystemExit('MPFB asset packs not found: install the MPFB add-on in Blender and its system assets pack, see docs/ENGINE.md')
    return f[-1].replace('\\','/')
D=packs()
O=os.path.dirname(os.path.abspath(__file__))+"/tex/"
def skin(src,out,mul,warm=1.0):
    im=Image.open(D+src).convert('RGB').resize((2048,2048),Image.LANCZOS); a=np.asarray(im).astype(float)/255
    a=np.clip(a**warm*np.array(mul),0,1); Image.fromarray((a*255).astype('uint8')).save(out)
rng=np.random.default_rng(3)
def weave(h,w,amt=.10):
    y,x=np.mgrid[0:h,0:w]; n=np.asarray(Image.fromarray((rng.random((h//8,w//8))*255).astype('uint8')).resize((w,h),Image.BICUBIC))/255.
    return 1-amt+amt*(.5+.5*np.sin(x*2.1))*(.5+.5*np.sin(y*2.1))*1.2-amt*1.4*(n-.5)
def cloth(out,base,motif,border,n=9,border_h=.17,wear=.25):
    W=H=1024; im=Image.new('RGB',(W,H),base); d=ImageDraw.Draw(im); s=W/n
    for j in range(n+1):
        for i in range(n+1):
            cx=(i+(j%2)*.5)*s; cy=j*s; r=s*.17
            for k in range(8):
                t=k*np.pi/4; px,py=cx+np.cos(t)*r,cy+np.sin(t)*r; d.ellipse([px-r*.33,py-r*.33,px+r*.33,py+r*.33],fill=motif)
            d.ellipse([cx-r*.3,cy-r*.3,cx+r*.3,cy+r*.3],fill=border)
            d.ellipse([cx+s*.5-2.5,cy-2.5,cx+s*.5+2.5,cy+2.5],fill=motif)
    b=int(H*border_h); y0=H-b; d.rectangle([0,y0,W,H],fill=border)      # hem band is at the image bottom (v=0)
    d.rectangle([0,y0+b*.12,W,y0+b*.18],fill=base); d.rectangle([0,y0+b*.82,W,y0+b*.88],fill=base)
    m=16
    for i in range(m):
        x=(i+.5)*W/m; r=W/m*.36; cy=y0+b*.5
        d.polygon([(x,cy-r),(x+r*.8,cy),(x,cy+r),(x-r*.8,cy)],fill=base); d.polygon([(x,cy-r*.45),(x+r*.36,cy),(x,cy+r*.45),(x-r*.36,cy)],fill=motif)
    a=np.asarray(im.filter(ImageFilter.GaussianBlur(.8))).astype(float)/255*weave(H,W)[...,None]
    n=np.asarray(Image.fromarray((rng.random((9,9))*255).astype('uint8')).resize((W,H),Image.BICUBIC))/255.
    a=a*(1-wear*(n[...,None]-.35).clip(0,1)); Image.fromarray((a.clip(0,1)*255).astype('uint8')).save(out)
def field(out,base,motif,dot,n=9,wear=.3):
    W=H=1024; im=Image.new('RGB',(W,H),base); d=ImageDraw.Draw(im); s=W/n
    for j in range(n+1):
        for i in range(-1,n+1):
            cx=(i+(j%2)*.5)*s; cy=j*s
            for dx in (0,):
                r=s*.13
                for k in range(8):
                    t=k*np.pi/4; px,py=cx+np.cos(t)*r,cy+np.sin(t)*r; d.ellipse([px-r*.33,py-r*.33,px+r*.33,py+r*.33],fill=motif)
                d.ellipse([cx-r*.3,cy-r*.3,cx+r*.3,cy+r*.3],fill=dot)
    a=np.asarray(im.filter(ImageFilter.GaussianBlur(.8))).astype(float)/255*weave(H,W)[...,None]
    n_=np.asarray(Image.fromarray((rng.random((9,9))*255).astype('uint8')).resize((W,H),Image.BICUBIC))/255.
    a=a*(1-wear*(n_[...,None]-.35).clip(0,1)); Image.fromarray((a.clip(0,1)*255).astype('uint8')).save(out)
skin("skins/old_asian_male/old_lightskinned_male_diffuse2.png",O+"skin_oldman.png",(.78,.67,.58),1.12)
skin("skins/old_asian_female/old_lightskinned_female_diffuse2.png",O+"skin_dadi.png",(.72,.60,.51),1.15)
skin("skins/young_asian_male/young_lightskinned_male_diffuse3.png",O+"skin_boy.png",(.80,.655,.545),1.12)
cloth(O+"ash.png",(176,170,160),(120,122,128),(96,100,112),wear=.35); cloth(O+"sky.png",(96,128,150),(92,124,146),(80,110,134),wear=.35); cloth(O+"khaki.png",(118,98,70),(114,94,67),(98,80,56),wear=.35)
field(O+"ash_f.png",(182,176,166),(134,136,142),(110,114,124),12,.35); field(O+"sky_f.png",(100,132,154),(97,129,151),(97,129,151),6,.4); field(O+"khaki_f.png",(118,98,70),(116,96,68),(116,96,68),6,.4)
W,H=512,512; x=np.arange(W); r=np.random.default_rng(5); l=np.convolve(r.random(W),np.ones(3)/3,'same'); l=(l-l.min())/(l.max()-l.min())
a=np.repeat((.35+.65*l)[None,:],H,0)*(.85+.15*np.sin(np.arange(H)/H*6.28))[:,None]
Image.fromarray((np.stack([a*300,a*296,a*286],-1)).clip(0,250).astype('uint8')).save(O+"hair_white.png")
