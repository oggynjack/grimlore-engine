# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
# everything that is heard besides the voices: wind, room air, footsteps, rope, door, creak, water, low dread.
# the recordings in sfx/ are CC0; water drops and the low tone are made here
from core.places import INDOOR
import os, numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt, resample_poly, fftconvolve
HERE = os.path.dirname(os.path.abspath(__file__)); SR = 48000; rn = np.random.default_rng(11); _C = {}
def rd(n):
    if n not in _C:
        f = next(f'{HERE}/sfx/{n}{e}' for e in ('.ogg', '.mp3', '.wav') if os.path.exists(f'{HERE}/sfx/{n}{e}')); x, sr = sf.read(f, dtype='float32', always_2d=True); x = resample_poly(x, SR, sr, axis=0) if sr != SR else x
        _C[n] = np.repeat(x, 2, 1) if x.shape[1] == 1 else x[:, :2]
    return _C[n]
def flt(x, kind, f, o=2): return sosfiltfilt(butter(o, f, kind, fs=SR, output='sos'), x, axis=0)
def rms(x, db): r = np.sqrt((x**2).mean()) + 1e-9; return x * 10**(db/20) / r
def peak(x, db): return x * 10**(db/20) / (np.abs(x).max() + 1e-9)
def _ir(n, d):
    t = np.arange(int(n*SR))/SR; i = rn.normal(0, 1, (len(t), 2)) * np.exp(-t*d)[:, None]; i = flt(i, 'band', [200, 3200]); return i/np.sqrt((i**2).sum(0))
WELL = _ir(2.6, 2.4)
def wet(x, a): y = np.zeros((len(x)+len(WELL), 2)); y[:len(x)] += x*(1-a*.5); w = np.stack([fftconvolve(x[:, c], WELL[:, c]) for c in (0, 1)], 1); y[:len(w)] += w*a; return y
def loop(x, n, off=0):
    """as long as needed, the joins crossfaded"""
    f = SR; L = len(x) - f; out = np.zeros((n + len(x), 2)); w = np.sin(np.linspace(0, np.pi/2, f))[:, None]; e = x.copy(); e[:f] *= w; e[-f:] *= w[::-1]; x = np.roll(x, off, 0) if 0 else e; p = 0
    while p < n: out[p:p+len(x)] += x; p += L
    return out[:n]
def drop():
    t = np.arange(int(.16*SR))/SR; f = rn.uniform(620, 980); s = np.sin(2*np.pi*(f*t + 900*t**2))*np.exp(-t*38)*np.minimum(1, t/.002) + rn.normal(0, .05, len(t))*np.exp(-t*160); return wet(np.repeat(s[:, None], 2, 1)*.5, 1.5)
def one(name):
    """one sound, already at its own natural level"""
    if name == 'door': c = peak(flt(rd('creak')[int(.6*SR):int(2.5*SR)], 'high', 160), -13); h = peak(rd('impactPlank_medium_002'), -9); y = np.zeros((int(2.6*SR), 2)); f = int(.3*SR); c = c.copy(); c[:f] *= np.linspace(0, 1, f)[:, None]; c[-f:] *= np.linspace(1, 0, f)[:, None]; y[:len(c)] += c; h = h[:len(y)-len(c)]; y[len(c):len(c)+len(h)] += h; return y
    if name == 'creak': return peak(rd('creak'), -14)
    if name == 'rope': c = rd('creak')[int(2.2*SR):int(4.6*SR)].copy(); f = int(.4*SR); c[:f] *= np.linspace(0, 1, f)[:, None]; c[-f:] *= np.linspace(1, 0, f)[:, None]; return peak(flt(c, 'band', [240, 2600]), -15)
    if name in ('drip', 'drop'): d = drop(); return peak(d, -15)
    if name == 'splash': return peak(wet(rd('splat_2') if os.path.exists(HERE + '/sfx/splat_2.mp3') else drop(), 1.1), -14)
    if name == 'bucket': return peak(wet(rd('impactTin_medium_001'), .7), -15)
    if name == 'knock': return peak(rd('impactWood_heavy_000'), -10)
    if name == 'thud': return peak(flt(rd('impactSoft_medium_001'), 'low', 900), -9)
    if name in ('steps', 'step'):
        y = np.zeros((int(3.6*SR), 2))
        for i in range(1 if name == 'step' else 5): s = peak(flt(rd(f'footstep_snow_00{i%5}'), 'low', 5200), -19 + rn.uniform(-2, 1)); a = int((i*.62 + rn.uniform(0, .05))*SR); s = s[:len(y)-a]; y[a:a+len(s)] += s
        return y
    if name == 'wind': w = loop(rd('wind2'), 6*SR); e = np.sin(np.linspace(0, np.pi, len(w)))**1.5; return rms(w, -27)*e[:, None]*1.6
    if name == 'drone': return tone(7, 1)
    return None
def tone(sec, bell=0):
    """a low uneasy tone that is felt more than heard"""
    t = np.arange(int(sec*SR))/SR; s = sum(a*np.sin(2*np.pi*f*t + 1.6*np.sin(2*np.pi*.11*k*t + k)) for k, (f, a) in enumerate(((58.3, 1), (61.7, .7), (87.1, .35), (116.9, .22), (174.2, .10)), 1)); n = flt(rn.normal(0, 1, (len(t), 2)), 'band', [90, 420])*.5; y = np.stack([s, np.roll(s, 900)], 1)*.4 + n
    return rms(y, -31)*(np.sin(np.linspace(0, np.pi, len(t)))**.8)[:, None] if bell else rms(y, -36)
def beds(ep, total, duck=()):
    n = int((total + 9)*SR); m = np.zeros((n, 2)); W = {k: loop(rms(rd('wind%d' % k), 0), n) for k in (1, 2, 3)}
    def put(x, t, g=0.):
        a = int(max(0, t)*SR); x = x[:max(0, n-a)]; m[a:a+len(x)] += x*10**(g/20)
    quiet = []
    for s in ep['scenes']:
        a, b = int(s['t0']*SR), int(s['t1']*SR); f = min(int(.7*SR), max(1, (b-a)//3)); env = np.ones(b-a+f); env[:f] = np.linspace(0, 1, f); env[-f:] = np.linspace(1, 0, f); nt = s['light'] == 'night'; seg = slice(a, min(n, a+len(env))); e = env[:seg.stop-a, None]
        if s['place'] in INDOOR: m[seg] += flt(W[1][seg], 'low', 420)*e*10**(-39/20)
        else: m[seg] += (flt(W[2][seg], 'low', 2400)*10**((-34 if nt else -38)/20) + (flt(W[3][seg], 'high', 300)*10**(-43/20) if nt else 0))*e
        if nt: m[seg] += tone((b-a)/SR + 1)[:seg.stop-a]*e*(.8 if s['place'] in INDOOR else 1)
        for i in s['items']:
            t = i.get('t') or 0
            if i['k'] == 'sound':
                if i['name'] == 'silence': quiet.append((t, t + 2.4)); continue
                x = one(i['name'])
                if x is not None: put(x, t, i.get('vol') or 0)
            elif i['k'] == 'event':
                th, to = i['thing'], i['to']
                if th == 'door' and to in ('open', 'close'): put(one('door'), t, -3)
                elif th == 'bucket' and to in ('up', 'rim', 'down', 'deep'): put(one('rope'), t, -4); put(one('bucket' if to in ('up', 'rim') else 'splash'), t + (i.get('sec') or 2.4) - .15, -4)
                elif th == 'bucket' and to in ('tug', 'swing'): put(one('rope'), t, -2)
            elif i['k'] == 'state' and i['s'].get('go') and i['who'] not in ('well',): put(one('steps'), t + .1, -4)
    fi = np.ones(n)
    for a, b in quiet: A, B, f = int(a*SR), int(b*SR), int(.12*SR); fi[A:B] = 0; fi[max(0, A-f):A] = np.linspace(1, 0, min(f, A)); g = SR; fi[B:B+g] = np.linspace(0, 1, g)[:len(fi[B:B+g])]
    return m*fi[:, None]
