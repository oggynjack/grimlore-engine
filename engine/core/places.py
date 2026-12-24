# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
"""the places: where people can stand, what is in the picture, where a wide camera may go"""
C=(0,0)
# mark: (x, y, looks at (x,y))   z of the floor per place
MARK={
 'well':{'rim.s':(.34,-1.42,C),'rim.sw':(-.80,-1.22,C),'rim.se':(1.02,-1.02,C),'rim.n':(0,1.42,C),'rim.ne':(.88,1.12,C),'rim.nw':(-.88,1.12,C),'near.s':(.15,-2.35,C),'near.e':(2.35,-.75,C),'near.w':(-2.35,-.75,C),'near.n':(.2,2.4,C),'path':(1.5,-4.4,C),'far':(-3.6,-7.0,C),'out':(5.0,-9.5,C),'deep':(0,.22,(.2,-2)),'crowd1':(-2.5,-2.3,C),'crowd2':(-1.75,-2.95,C),'crowd3':(2.2,-2.5,C),'crowd4':(2.9,-1.9,C)},
 'lane':{'a':(-.62,-7.4,(.6,-7.4)),'b':(.62,-7.4,(-.6,-7.4)),'c':(.05,-6.45,(0,-7.6)),'d':(-1.5,-6.4,(0,-7.6)),'mid':(0,-8.7,(0,-5)),'far':(2.6,-11.5,(0,-7)),'tree':(3.3,-7.6,(0,-7.6)),'crowd1':(-1.9,-8.2,(0,-7.4)),'crowd2':(-1.3,-8.9,(0,-7.4)),'crowd3':(1.6,-8.5,(0,-7.4)),'crowd4':(2.1,-7.8,(0,-7.4))},
 'house':{'door':(.0,-.10,(0,-5)),'in':(0,.95,(0,-5)),'step':(.08,-.62,(0,-5)),'yard.l':(-.95,-1.55,(.4,-1.55)),'yard.r':(.75,-1.60,(-.9,-1.55)),'yard.c':(0,-2.0,(0,-9)),'out':(-1.3,-4.3,(0,0)),'far':(2.6,-6.6,(0,0)),'crowd1':(-2.3,-2.6,(0,-1)),'crowd2':(-1.6,-3.3,(0,-1)),'crowd3':(1.9,-2.9,(0,-1)),'crowd4':(2.7,-2.1,(0,-1))},
 'room':{'bed.a':(-.46,.62,(0,-1.2)),'bed.b':(.42,.62,(-.1,-1.2)),'lie.a':(.40,.70,(5,.7)),'lie.b':(.58,1.16,(5,1.16)),'floor.a':(-.55,-.55,(.5,-.55)),'floor.b':(.55,-.55,(-.5,-.55)),'floor.c':(0,-1.35,(0,0)),'door':(-1.52,1.22,(-.6,-1)),'window':(1.22,1.20,(1.05,3)),'mid':(0,-.75,(0,-3)),'stove':(1.45,-1.55,(0,-1))}}
FLOOR={'well':.02,'lane':.02,'house':.05,'room':0}
MARKZ={('well','deep'):-4.0,('house','door'):.10,('house','in'):.10}
FLAME=(-.09,1.56,1.50)
FRONT={'well':(0,-6),'lane':(0,-14),'house':(0,-6),'room':(0,-3)}
BOX={'room':((-2.12,2.12),(-3.45,1.55),(.12,2.28))}
# wide camera places: position, target, lens
WIDE={
 'well':[((-1.9,-6.3,1.62),(.2,-.3,1.10),36),((4.1,-5.2,1.45),(0,-.6,1.0),38),((-4.3,-3.6,1.25),(0,-.5,1.05),38),((.6,-8.2,2.6),(0,0,.95),40),((4.4,3.6,1.7),(-.2,-.6,.9),36),((-3.9,3.4,2.0),(.2,-.6,.9),36)],
 'lane':[((0,-12.6,1.55),(0,-7.0,1.10),40),((-4.6,-9.4,1.4),(.2,-7.2,1.05),40),((4.4,-10.2,1.6),(-.2,-7.3,1.05),40),((.2,-2.9,1.7),(0,-8.0,1.0),38)],
 'house':[((-1.2,-5.2,1.35),(.1,-.4,1.10),36),((2.2,-5.0,1.45),(0,-.6,1.05),36),((-3.1,-3.6,1.25),(.2,-.9,1.0),34),((.2,-7.4,2.0),(0,-.5,1.15),40)],
 'room':[((-1.35,-2.75,1.45),(.05,.75,.78),30),((1.65,-2.55,1.55),(-.15,.75,.78),30),((.1,-3.35,1.30),(0,.8,.85),32),((1.75,.35,1.75),(-.6,-.6,.55),26)]}
# places made later: assets/places/<name>.json, written by pack.py from places/<name>.py
import json, os, glob
INDOOR={'room'}; LAMP={}; SEAT={}; LOOKS={}; ABOUT={}; THINGS={}
for f in sorted(glob.glob(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/assets/places/*.json')):
    n=os.path.basename(f)[:-5]; j=json.load(open(f,encoding='utf-8')); MARK[n]={k:tuple(v) for k,v in j['mark'].items()}; FLOOR[n]=j['floor']; FRONT[n]=tuple(j['front']); WIDE[n]=[(tuple(a),tuple(b),c) for a,b,c in j['wide']]; ABOUT[n]=j.get('about','')
    if j.get('box'): BOX[n]=tuple(tuple(x) for x in j['box'])
    if j.get('indoor'): INDOOR.add(n)
    LAMP[n]=[tuple(x) for x in j.get('lamps',[])]; LOOKS[n]=j.get('look',''); THINGS[n]={k:(tuple(q),r) for k,(q,r) in j.get('things',{}).items()}; MARKZ.update({(n,k):z for k,z in j.get('z',{}).items()}); SEAT.update({(n,k):z for k,z in j.get('seat',{}).items()})
