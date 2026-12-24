# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
# speech: records only the lines that are new or changed, finds where every line starts and ends, and lays the episode out in time
from core.places import INDOOR
import os, re, sys, json, hashlib, subprocess, base64, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
import numpy as np, soundfile as sf
from scipy.signal import fftconvolve, butter, sosfiltfilt, resample_poly
HERE = os.path.dirname(os.path.abspath(__file__)); SR = 48000
MODEL = os.environ.get('GRIMLORE_TTS', 'gemini-3.8-flash-tts')
ALIGN_PY = os.environ.get('GRIMLORE_ALIGN_PY', sys.executable)
clean = lambda s: re.sub(r'[^a-z ]', '', s.lower().replace('-', ' ')).split()
KEEP = {}     # approved recordings: 'voice|hindi' -> name of the wav; they are never recorded again
def key(ep, i):
    c = ep['cast'][i['who']]; k = KEEP.get(c['voice'] + '|' + i['hi'])
    return k or hashlib.sha1('|'.join((c['voice'], i['hi'], i['style'])).encode()).hexdigest()[:12]
def lines(ep): return [(si, i) for si, s in enumerate(ep['scenes']) for i in s['items'] if i['k'] == 'line']
def takes(ep, D):
    """groups of lines that are recorded together: two speakers and at most 16 lines in one take; lines that exist are left alone.
    A conversation stays in one piece; short ones of the same two people, from any scene, share a take, because takes per day are counted"""
    out = []; seen = set()
    def put(si, L):
        for t in out:
            if t[2] and len(t[1]) + len(L) <= 16 and len({x['who'] for x in t[1] + L}) <= 2: t[1].extend(L); return
        out.append((si, L, True))
    for si, s in enumerate(ep['scenes']):
        cur = []
        for i in s['items']:
            if i['k'] != 'line': continue
            k = key(ep, i)
            if k in seen or os.path.exists(f'{D}/lines/{k}.wav'): continue
            seen.add(k); solo = 'well' in i['flags'] and ep['cast'][i['who']].get('model') is None
            if solo: out.append((si, [i], False)); continue
            if cur and (len({x['who'] for x in cur} | {i['who']}) > 2 or len(cur) >= 16): put(si, cur); cur = []
            cur.append(i)
        if cur: put(si, cur)
    return [(si, L) for si, L, _ in out]
def say(ep, note, L, out):
    K = os.environ.get('GEMINI_API_KEY', '').strip()
    if not K: raise SystemExit('GEMINI_API_KEY is not set in this environment')
    who = list(dict.fromkeys(i['who'] for i in L)); v = lambda n: {'prebuiltVoiceConfig': {'voiceName': n}}; C = ep['cast']
    parts = [{'text': i['hi'] + ' <long pause>', 'speechMetadata': ({'speaker': i['who']} if len(who) > 1 else {}) | {'style': i['style'] or 'natural, low, real'}} for i in L]
    sc = {'voiceConfig': v(C[who[0]]['voice'])} if len(who) == 1 else {'multiSpeakerVoiceConfig': {'speakerVoiceConfigs': [{'speaker': w, 'voiceConfig': v(C[w]['voice'])} for w in who]}}
    body = json.dumps({'contents': [{'parts': parts}], 'generationConfig': {'responseModalities': ['AUDIO'], 'speechConfig': sc}}).encode()
    for go in range(6):
        try:
            r = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent', body, {'content-type': 'application/json', 'x-goog-api-key': K})
            b = json.load(urllib.request.urlopen(r, timeout=170)); p = [x for x in b['candidates'][0].get('content', {}).get('parts', []) if 'inlineData' in x]
            if p: break
            why = 'no audio came back'
        except urllib.error.HTTPError as e:
            full = re.sub(r'\s+', ' ', e.read().decode(errors='replace').replace(K, '***')); why = f'HTTP {e.code} ' + full[:220]
            if e.code not in (429, 500, 503): raise SystemExit(why)
            if e.code == 429 and re.search('PerDay|per day', full): raise SystemExit('the free speech quota for today is used up (10 takes a day; it starts again at midnight in California, 13:30 in India). Finished takes are kept: run the same command again after that.')
        except Exception as e: why = type(e).__name__
        time.sleep(8 + 6 * go)
    else: raise SystemExit('speech failed six times: ' + why)
    d = p[0]['inlineData']; raw = base64.b64decode(d['data']); rate = re.search(r'rate=(\d+)', d['mimeType'])
    if raw[:4] == b'RIFF': open(out, 'wb').write(raw)
    else: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', rate.group(1) if rate else '24000', '-ac', '1', '-i', '-', out], input=raw, check=True)
def tight(y, keep=.55, over=.8):
    """a dead gap inside one line (nobody speaks, 26 dB under the loudest part) is shortened to a breath; returns the sound and the seconds taken out"""
    h = SR // 50; e = np.sqrt((y[:len(y)//h*h].reshape(-1, h)**2).mean(1) + 1e-12); q = e < e.max() * .05; out = []; p = i = 0
    while i < len(q):
        j = i
        while j < len(q) and q[j]: j += 1
        if i and j < len(q) and (j - i) * h > over * SR:
            c = int(keep * SR / 2); f = int(.02 * SR); l = y[p:i*h+c].copy(); l[-f:] *= np.linspace(1, 0, f); out.append(l); p = j*h - c; y = y.copy(); y[p:p+f] *= np.linspace(0, 1, f)
        i = max(j, i + 1)
    z = np.concatenate(out + [y[p:]]); return z, (len(y) - len(z)) / SR
def cut(wav, spans, keys, D):
    x, sr = sf.read(wav, dtype='float32'); x = x if x.ndim == 1 else x.mean(1); x = resample_poly(x, SR // 1000, sr // 1000).astype('f4') if sr != SR else x; meta = {}
    for n, ((s, e, q), k) in enumerate(zip(spans, keys)):
        nx = spans[n+1][0] if n+1 < len(spans) and spans[n+1][0] > e else len(x)/SR; pv = spans[n-1][1] if n and spans[n-1][1] <= s else 0
        a = max(s-.16, pv, 0); b = min(e+.42, max(e+.05, nx-.17), len(x)/SR); y = x[int(a*SR):int(b*SR)].copy(); f = int(.02*SR); y[:f] *= np.linspace(0, 1, f); g = int(.09*SR); y[-g:] *= np.linspace(1, 0, g)
        y, less = tight(y); sf.write(f'{D}/lines/{k}.wav', y, SR); meta[k] = dict(score=round(q, 2), on=round(s-a, 2), off=round(e-a-less, 2), len=round(len(y)/SR, 2))
    return meta
def record(ep, D, again=()):
    os.makedirs(D + '/lines', exist_ok=True); os.makedirs(D + '/takes', exist_ok=True); mf = D + '/lines.json'; M = json.load(open(mf)) if os.path.exists(mf) else {}
    for k in again:
        if os.path.exists(f'{D}/lines/{k}.wav'): os.remove(f'{D}/lines/{k}.wav')
    T = takes(ep, D)
    if not T: return M, 0
    jobs = []
    for si, L in T: h = hashlib.sha1('|'.join(key(ep, i) for i in L).encode()).hexdigest()[:10]; jobs.append((ep['scenes'][si]['note'], L, f'{D}/takes/{h}.wav'))
    stop = []
    def one(j):
        if stop or (os.path.exists(j[2]) and not again): return
        try: say(ep, *j)
        except SystemExit as e: stop.append(str(e))
    with ThreadPoolExecutor(3) as P: list(P.map(one, jobs))
    jobs = [j for j in jobs if os.path.exists(j[2])]      # what was recorded is kept, even when the rest has to wait
    if not jobs: raise SystemExit(stop[0])
    q = [dict(wav=w, lines=[' '.join(clean(i['ro'])) for i in L]) for _, L, w in jobs]; json.dump(q, open(D + '/align_in.json', 'w'))
    r = subprocess.run([ALIGN_PY, HERE + '/align.py', D + '/align_in.json', D + '/align_out.json'], capture_output=True, text=True)
    if r.returncode: raise SystemExit('finding the line times failed: ' + r.stderr[-400:])
    for (_, L, w), sp in zip(jobs, json.load(open(D + '/align_out.json'))): M.update(cut(w, sp, [key(ep, i) for i in L], D))
    json.dump(M, open(mf, 'w'), indent=0)
    if stop: raise SystemExit(f'{len(jobs)} of {len(T)} takes are ready. ' + stop[0])
    return M, len(jobs)
# ---------- placing the lines in time
def guess(i):
    d = round(max(.7, len(clean(i['ro'])) / 2.35 + i['ro'].count('...') * .45) + .5, 2); return dict(score=1, on=.15, off=d - .3, len=d, est=1)
def mute(ep, D):
    """a film without voices: every line gets the length it would have and a murmur that only moves the lips; mix() leaves it out"""
    os.makedirs(D + '/lines', exist_ok=True); open(D + '/silent', 'w').close(); mf = D + '/lines.json'; M = json.load(open(mf)) if os.path.exists(mf) else {}
    for _, i in lines(ep):
        k = key(ep, i)
        if k in M: continue
        g = guess(i); t = np.arange(int(g['len']*SR))/SR; e = np.abs(np.sin(np.pi*2.9*t))**.7 * np.clip((t - g['on'])*12, 0, 1) * np.clip((g['off'] - t)*12, 0, 1); sf.write(f'{D}/lines/{k}.wav', (e*np.sin(2*np.pi*150*t)*.2).astype('f4'), SR); M[k] = g
    json.dump(M, open(mf, 'w'), indent=0)
def layout(ep, M):
    """gives every item its start second; returns the total length"""
    t = .5; prev = None
    for si, s in enumerate(ep['scenes']):
        s['t0'] = round(t - (.0 if si == 0 else .0), 2); wait = None; lastline = None
        if si == 0: s['t0'] = 0.0
        else: t += .9
        for i in s['items']:
            if i['k'] == 'wait': t += i['sec']; i['t'] = round(t - i['sec'], 2); wait = 1; continue
            if i['k'] != 'line': i['t'] = None; continue
            m = M.get(key(ep, i)) or guess(i); gap = 0 if wait else (.0 if lastline is None else .55 if lastline == i['who'] else .8)
            t += gap; i['t'] = round(t, 2); i['d'] = m['len']; i['on'] = round(t + m['on'], 2); i['off'] = round(t + m['off'], 2); t += m['len']; lastline = i['who']; wait = None
        t += .8; s['t1'] = round(t, 2)
    # shots, states, events and sounds happen between the lines around them
    for s in ep['scenes']:
        I = s['items']
        for n, i in enumerate(I):
            if i.get('t') is not None: continue
            a = next((x['off'] if x['k'] == 'line' else x['t'] + x['sec'] for x in reversed(I[:n]) if x['k'] in ('line', 'wait')), None); b = next((x['t'] for x in I[n:] if x['k'] in ('line', 'wait')), None)
            i['t'] = s['t0'] if a is None else (s['t1'] - .8 if b is None else round(max(a, b - .32) if b - a < .7 else a + (b - a) * .45, 2))
            if i['k'] in ('event', 'sound') and i.get('sec'): pass
    return ep['scenes'][-1]['t1']
# ---------- the finished sound
rn = np.random.default_rng(7)
def bp(x, a, b): return sosfiltfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)
def _ir(n=2.6, d=2.5):
    t = np.arange(int(n*SR))/SR; I = np.stack([bp(rn.normal(0, 1, len(t))*np.exp(-t*d), 180, 2600) for _ in 'lr'], 1); I *= np.minimum(1, t/.03)[:, None]; return I/np.sqrt((I**2).sum(0))
IR = _ir(); SMALL = _ir(.5, 11)
def lev(x, db): r = np.sqrt(np.convolve(x**2, np.ones(2400)/2400, 'same')); a = r[r > r.max()*.18]; return x*10**(db/20)/np.sqrt((a**2).mean() + 1e-12)
def room(x, wet, lo=0, echo=0, far=0, ir=None):
    ir = IR if ir is None else ir
    if lo: x = sosfiltfilt(butter(2, lo, 'low', fs=SR, output='sos'), x)
    y = np.zeros((len(x)+len(ir)+SR, 2)); w = np.stack([fftconvolve(x, ir[:, c]) for c in (0, 1)], 1); w *= np.sqrt((x**2).mean())/np.sqrt((w[:len(x)]**2).mean() + 1e-12); y[:len(x)] += x[:, None]*(1-far); y[:len(w)] += w*wet
    for j in range(1, echo+1): o = int(.42*j*SR); y[o:o+len(x)] += x[:, None]*.42**j
    return y
def fx(x, i, place):
    f = i['flags']; whisper = 'whisper' in i['style'] or 'breath' in i['style']; db = -24 if whisper else -17 if 'shout' in i['style'] else -21
    db += (-3 if 'quiet' in f else 0) + (2 if 'loud' in f else 0)
    if 'well' in f: return room(lev(np.interp(np.arange(0, len(x)-1, .81), np.arange(len(x)), x), db-3), 1.1, 1800, 1, .45)
    if 'below' in f: return room(lev(x, db-1), .62, 3000, 1, .35)
    if 'far' in f: return room(lev(x, db-3), .30, 5200)
    if 'echo' in f: return room(lev(x, db-4), .9, 2200, 1, .6)
    if 'vo' in f or 'close' in f: return np.repeat(lev(x, db)[:, None], 2, 1)
    return room(lev(x, db), .13 if place in INDOOR else .05, 0, 0, 0, SMALL)
def mix(ep, D, total, out, beds=None):
    m = np.zeros((int((total + 3)*SR), 2)); T = []
    quiet = os.path.exists(D + '/silent')
    for si, i in [] if quiet else lines(ep):
        x, _ = sf.read(f"{D}/lines/{key(ep, i)}.wav", dtype='float32'); y = fx(x, i, ep['scenes'][si]['place']); a = int(i['t']*SR); y = y[:max(0, len(m)-a)]; m[a:a+len(y)] += y
    L = lambda f: float(re.findall(r'I:\s+(-?[\d.]+) LUFS', subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr)[-1])
    sf.write(D + '/_m.wav', m.astype('f4'), SR, subtype='FLOAT'); m *= 1 if quiet else 10**((-15.5 - L(D + '/_m.wav'))/20)
    if beds is not None: n = min(len(m), len(beds)); m[:n] += beds[:n]
    sf.write(D + '/_m.wav', m[:int(total*SR)].astype('f4'), SR, subtype='FLOAT')
    up = 0
    for _ in range(3):      # quiet films sound weak on a phone: up to -16, the limiter keeps the peaks
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', D + '/_m.wav', '-af', f'acompressor=threshold=-14dB:ratio=2.5:attack=8:release=160,volume={up:.1f}dB,alimiter=limit=0.85:attack=4:release=80:level=false', '-ar', '48000', '-b:a', '224k', out], check=True); l = L(out)
        if beds is None or l > -16.6 or up >= 6: break
        up = min(6, up - 16 - l)
    os.remove(D + '/_m.wav'); return round(l, 1)
