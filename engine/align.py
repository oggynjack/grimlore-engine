# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
# finds the start and end second of every spoken line in a take (runs on the processor). The model reads letters a to z, so any language works that is written in Roman letters
import sys,json,warnings; warnings.filterwarnings('ignore')
import numpy as np,torch,torchaudio,soundfile as sf
torch.set_num_threads(6); B=torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H; M=B.get_model(); D={c.lower():i for i,c in enumerate(B.get_labels())}; F=torchaudio.functional; out=[]
def sounding(x,sr):
    """stretches where somebody is heard, up to 32 dB under the loud parts; gaps under half a second belong to them"""
    h=sr//50; e=20*np.log10(np.sqrt((x[:len(x)//h*h].reshape(-1,h)**2).mean(1))+1e-7); on=e>np.percentile(e,95)-32; I=[]; i=0
    while i<len(on):
        if not on[i]: i+=1; continue
        j=i
        while j<len(on) and on[j:j+25].any(): j+=1
        I.append((i/50,j/50)); i=j
    return I
for q in json.load(open(sys.argv[1])):
    x,sr=sf.read(q['wav'],dtype='float32'); x=x if x.ndim==1 else x.mean(1); w=F.resample(torch.tensor(x)[None],sr,16000); T=[]; own=[]
    for n,l in enumerate(q['lines']):
        for k in l.split() or ['a']:
            if T: T.append(D['|']); own.append(-1)
            T+=[D[c] for c in k]; own+=[n]*len(k)
    with torch.inference_mode(): e=torch.log_softmax(M(w)[0],-1); a,s=F.forced_align(e,torch.tensor([T],dtype=torch.int32),blank=0)
    t=F.merge_tokens(a[0],s[0].exp()); r=w.shape[1]/e.shape[1]/16000; o=[]; I=sounding(x,sr)
    for n in range(len(q['lines'])): p=[t[i] for i in range(len(T)) if own[i]==n]; o.append([p[0].start*r,p[-1].end*r,sum(z.score for z in p)/len(p)])
    for n,l in enumerate(o):      # a line ends where its sound ends, not in the middle of it and not in the next line's first breath
        nx=o[n+1][0] if n+1<len(o) else len(x)/sr; k=next((i for i,(a,b) in enumerate(I) if a<=l[1]<=b),None)
        if k is None: continue
        a,b=I[k]
        if a>l[0] and l[1]-a<.15 and nx-l[1]<.3 and k and I[k-1][1]>l[0]: l[1]=I[k-1][1]
        elif l[1]<b<min(nx,l[1]+1.2): l[1]=b
    out.append([[round(a,3),round(b,3),c] for a,b,c in o])
json.dump(out,open(sys.argv[2],'w'))
