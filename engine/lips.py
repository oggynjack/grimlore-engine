# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
# mouth shapes for every video frame from the spoken words and the loudness of the recorded line
import re, numpy as np, soundfile as sf
VM={'aa':'viseme_aa','a':'viseme_aa','ai':'viseme_E','e':'viseme_E','ee':'viseme_I','i':'viseme_I','o':'viseme_O','oo':'viseme_U','u':'viseme_U','m':'viseme_PP','p':'viseme_PP','b':'viseme_PP','n':'viseme_nn','t':'viseme_DD','d':'viseme_DD','th':'viseme_TH','r':'viseme_RR','l':'viseme_nn','s':'viseme_SS','k':'viseme_kk','kh':'viseme_kk','h':'viseme_aa','y':'viseme_I','v':'viseme_FF','w':'viseme_U','g':'viseme_kk','j':'viseme_SS','c':'viseme_SS','z':'viseme_SS','f':'viseme_FF','q':'viseme_kk','x':'viseme_SS'}
def shapes(wav, ro):
    """list of {shape: weight}, one per 24 fps frame of the wav"""
    x, sr = sf.read(wav, dtype='float32'); n = int(len(x)*24/sr)+1; e = np.array([np.sqrt((x[int(i*sr/24):int((i+1.5)*sr/24)]**2).mean()+1e-12) if i*sr/24 < len(x) else 0 for i in range(n)])
    seq = []
    for w in re.findall(r'[a-z]+', ro.lower()): seq += [(q, 1.7 if q[0] in 'aeiou' else .8) for q in re.findall(r'aa|ai|ee|oo|th|kh|[a-z]', w)] + [('_', .35)]
    act = e/max(1e-6, np.percentile(e, 92)); on = np.clip((act-.10)*3, 0, 1); cum = np.cumsum(on+.04); cum /= cum[-1]; tot = sum(d for _, d in seq) or 1; pos = 0; names = sorted(set(VM.values())); tr = np.zeros((n, len(names)))
    for ph, d in seq:
        c = (pos+d/2)/tot; pos += d
        if ph in VM: tr[:, names.index(VM[ph])] += np.clip(1-abs(cum-c)/(d/tot*1.05), 0, 1)
    out = []
    for i in range(n):
        g = min(1, .25+.85*act[i])*on[i]; d = {names[j]: float(min(1, tr[i, j])*(on[i]*.9 if names[j] == 'viseme_PP' else g)) for j in range(len(names)) if tr[i, j] > .02}; d['jawOpen'] = float(.16*on[i]*min(1, act[i])); out.append(d)
    G = lambda i: out[min(max(i, 0), n-1)]; K = {k for d in out for k in d}
    return [{k: round((G(i-1).get(k, 0)+2*G(i).get(k, 0)+G(i+1).get(k, 0))/4, 3) for k in K if G(i-1).get(k, 0)+G(i).get(k, 0)+G(i+1).get(k, 0) > .004} for i in range(n)]
