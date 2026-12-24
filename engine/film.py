# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
# turns the timed shots into the finished film. Works in small batches: a stop at any moment loses at most one batch,
# and every shot that is ready is never drawn again. One batch is baked while the one before it renders.
import os, re, sys, json, glob, time, shutil, subprocess
from threading import Thread
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 24; NOWIN = 0x08000000 if os.name == 'nt' else 0; LOW = 0x4000 if os.name == 'nt' else 0
FF = ['ffmpeg', '-v', 'error', '-y']
def free():
    try: return int(subprocess.run(['nvidia-smi', '--query-gpu=memory.free', '--format=csv,noheader,nounits'], capture_output=True, text=True, creationflags=NOWIN).stdout.split()[0])
    except Exception: return 99999
def gate(o, CF):
    """never fights another program for the card"""
    if '--force-gpu' in o: return
    said = 0
    while free() < CF['gpu_free_mb']:
        if '--wait' not in o: raise SystemExit(f"the graphics card is busy ({free()} MB free, {CF['gpu_free_mb']} needed). Nothing is lost: run the same command later, or add --wait")
        if not said: print('waiting for the graphics card', flush=True); said = 1
        time.sleep(60)
def nframes(f):
    r = subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip().strip(','); return int(r) if r.isdigit() else 0
def batches(S, todo, sec=42, most=12):
    out = []; cur = []; n = 0
    for d in S:
        if d['id'] not in todo: continue
        k = d['f1'] - d['f0']
        if cur and (n + k > sec*FPS or len(cur) >= most): out.append(cur); cur = []; n = 0
        cur.append(d); n += k
    return out + ([cur] if cur else [])
def clean(F, B):
    for d in B:
        for f in glob.glob(f"{F}/media/s{d['id']}_*.glb") + [f"{F}/cam{d['id']}.json"]:
            if os.path.exists(f): os.remove(f)
def bake(W, B, blender):
    ids = [d['id'] for d in B]; R = blender(W, 'glb', ids); ok = {r.split()[1] for r in R if r.startswith('GLB')}; miss = [i for i in ids if i not in ok]
    if miss: R += blender(W, 'glb', miss); ok = {r.split()[1] for r in R if r.startswith('GLB')}     # one more try, alone
    return [r for r in R if r.startswith('FAIL') and r.split()[1] not in ok], ok
def glowing(a, b):
    """copies a place; its lit windows get a deep orange, or the film engine would show them nearly white"""
    import struct
    x = open(a, 'rb').read(); n = struct.unpack('<I', x[12:16])[0]; j = json.loads(x[20:20+n])
    for m in j['materials']:
        if m['name'] == 'lampglow' and any(m.get('emissiveFactor', [0])): m['emissiveFactor'] = [1, .30, .05]; k = m.setdefault('extensions', {}).setdefault('KHR_materials_emissive_strength', {}); k['emissiveStrength'] = min(3.2, k.get('emissiveStrength', 1)*.6)
    s = json.dumps(j, separators=(',', ':')).encode(); s += b' '*(-len(s) % 4); r = x[20+n:]; open(b, 'wb').write(struct.pack('<4sII', b'glTF', 2, 20+len(s)+len(r)) + struct.pack('<I4s', len(s), b'JSON') + s + r)
_panes = {}
def panes(f):
    """where the lit windows of a place are (y up)"""
    if f in _panes: return _panes[f]
    import struct, numpy as np
    b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+n]); z = 28+n; P = []
    for k in j['nodes']:
        for q in j['meshes'][k['mesh']]['primitives'] if 'mesh' in k else []:
            if j['materials'][q['material']]['name'] != 'lampglow': continue
            a = j['accessors'][q['attributes']['POSITION']]; v = j['bufferViews'][a['bufferView']]; p = np.frombuffer(b, 'f4', a['count']*3, z+v.get('byteOffset', 0)+a.get('byteOffset', 0)).reshape(-1, 3); P.append(p*np.array(k.get('scale', [1, 1, 1]))+np.array(k.get('translation', [0, 0, 0])))
    C = []
    for p in (np.concatenate(P) if P else []):
        for c in C:
            if np.linalg.norm(np.mean(c, 0)-p) < .7: c.append(p); break
        else: C.append([p])
    _panes[f] = [[round(float(x), 3) for x in (np.min(c, 0)+np.max(c, 0))/2] for c in C]; return _panes[f]
def prep(W, B):
    """writes the batch for the renderer and puts places and skies next to it"""
    F = W + '/film'; Q = []; t = 0
    for d in B:
        c = json.load(open(f"{F}/cam{d['id']}.json")); n = d['f1'] - d['f0']; sf = f"{c['set']}_{c['light']}"
        for x in (sf + '.glb', f"sky_{'dusk' if c['light'] == 'dawn' else c['light']}.png"):
            a, b = f'{HERE}/lib/{x}', f'{F}/media/{x}'
            if not os.path.exists(b) or os.path.getmtime(b) < max(os.path.getmtime(a), os.path.getmtime(__file__)): glowing(a, b) if x.endswith('.glb') else shutil.copy(a, b)
        for x in {i['prop'] for i in c['items'] + c['still']}: shutil.copy(f'{HERE}/assets/props/{x}.glb', f'{F}/media/p_{x}.glb')
        c['panes'] = panes(f'{HERE}/lib/{sf}.glb') if c['light'] in ('night', 'dusk') and c['set'] != 'room' else []
        Q.append(dict(id=d['id'], len=n, setfile=sf, thing=c.get('thing', ''), **{'from': t}, **{k: c[k] for k in ('f0', 'n', 'set', 'light', 'f', 'key', 'files', 'cam', 'lamps', 'well', 'beams', 'glow', 'inside', 'look', 'shine', 'items', 'still', 'panes')})); t += n
    open(F + '/batch.ts', 'w').write(f'export const LENGTH = {t};\nexport const SHOTS: any[] = {json.dumps(Q)};\n')
    shutil.copy(HERE + '/film/film.tsx', F + '/film.tsx'); return Q, t
def draw(W, B, CF, draft, out):
    F = W + '/film'; Q, t = prep(W, B); raw = F + '/raw.mp4'
    if os.path.exists(raw): os.remove(raw)
    r = subprocess.run([CF['raea'], 'render', 'film.tsx', '-o', 'raw.mp4', '--quality', 'high' if draft else 'master'] + (['--scale', '0.5'] if draft else []), cwd=F, capture_output=True, text=True, encoding='utf-8', errors='replace', env=os.environ | {'RAEA_OFFLINE': '1'}, creationflags=NOWIN)
    open(F + '/render.log', 'w', encoding='utf-8').write(r.stdout + r.stderr); n = nframes(raw) if os.path.exists(raw) else 0
    if n != t: bad = [l for l in (r.stdout + r.stderr).splitlines() if 'REFUSED' in l or 'rror' in l][:3]; raise SystemExit(f"the renderer stopped ({n} of {t} pictures): {' | '.join(bad)[:400]}. Full text: {F}/render.log")
    for q in Q:
        o = f"{out}/{q['id']}.mp4"; subprocess.run(FF + ['-i', raw, '-vf', f"trim=start_frame={q['from']}:end_frame={q['from']+q['len']},setpts=PTS-STARTPTS" + ('' if draft else ',crop=1904:1070:8:2,scale=1920:1080:flags=lanczos'), '-frames:v', str(q['len']), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-threads', '6', o], check=True, creationflags=NOWIN | LOW)
        if nframes(o) != q['len']: raise SystemExit(f"shot {q['id']} has the wrong length")
    os.remove(raw)
# ---------- words on the picture
def h(t): return f'{int(t//3600)}:{int(t//60)%60:02d}:{t%60:05.2f}'
def split(s, most=44):
    """short captions: breaks after punctuation first, then at the middle word"""
    s = s.strip()
    if len(s) <= most: return [s]
    c = [m.end() for m in re.finditer(r'[.,!?] ', s)] or [m.end() for m in re.finditer(' ', s)]; k = min(c, key=lambda x: abs(x - len(s)/2))
    if not .22 < k/len(s) < .78: k = min([m.end() for m in re.finditer(' ', s)], key=lambda x: abs(x - len(s)/2))
    return split(s[:k], most) + split(s[k:], most)
def words(ep, total, title_at):
    o = '[Script Info]\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 2\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,Italic,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n'
    o += 'Style: C,Anton,70,&H00F2F6FA,&H00101010,&H80000000,0,0,1,3.2,1,2,160,160,66,1\nStyle: K,Anton,78,&H00C8D8FF,&H00101010,&H80000000,0,1,1,3.2,1,2,160,160,66,1\nStyle: T,IM FELL English SC,250,&H00E6EEF5,&H00000000,&H00000000,0,0,1,0,0,5,0,0,0,1\n[Events]\nFormat: Layer,Start,End,Style,Text\n'
    ev = lambda l, a, b, s, x: f'Dialogue: {l},{h(a)},{h(b)},{s},{x}\n'; dark = lambda a, b, al, f: ev(1, a, b, 'T', f'{{\\an7\\pos(0,0)\\1c&H000000&\\1a&H{al}&\\fad({f})\\p1}}m 0 0 l 1920 0 1920 1080 0 1080{{\\p0}}')
    L = [i for s in ep['scenes'] for i in s['items'] if i['k'] == 'line']
    for n, i in enumerate(L):
        P = split(i['ro']); N = sum(map(len, P)); a = i['on'] - .05; b = min(i['off'] + .25, L[n+1]['on'] - .06 if n+1 < len(L) else 9e9); t = a
        for p in P: e = t + (b - a)*len(p)/N; o += ev(0, t, e, 'K' if ep['cast'][i['who']].get('model') is None else 'C', p.strip()); t = e
    o += dark(title_at, title_at + 3.6, '58', '500,500') + ev(2, title_at + .3, title_at + 3.5, 'T', f"{{\\pos(960,520)\\fs260\\fsp18\\fad(600,400)}}{ep['head']['title']}") + ev(2, title_at + .7, title_at + 3.5, 'T', f"{{\\pos(960,740)\\fs64\\fsp6\\fad(600,400)}}{ep['head'].get('part', '')}")
    if ep['head'].get('next'): o += ev(2, total + 1.0, total + 6.6, 'T', f"{{\\pos(960,470)\\fs52\\fsp8\\1a&H50&\\fad(500,500)}}{ep['head'].get('card', 'Agle Episode Mein')}") + ''.join(ev(2, total + 1.4, total + 6.6, 'T', f"{{\\pos(960,{580+92*n})\\fs78\\fad(700,500)}}{x}") for n, x in enumerate(split(ep['head']['next'], 40)))
    return o
def finish(ep, W, S, total, src, out, draft):
    import voice, sound
    F = W + '/film'; D = W + '/voice'; TAIL = 7.0 if ep['head'].get('next') else 1.0; end = S[-1]['f1']/FPS
    ta = next((s['t0'] for s in ep['scenes'][1:] if s['t0'] > 38), ep['scenes'][min(1, len(ep['scenes'])-1)]['t0'])
    open(F + '/w.ass', 'w', encoding='utf-8').write(words(ep, end, ta)); lv = voice.mix(ep, D, end + TAIL, W + '/film.mp3', sound.beds(ep, end + TAIL))
    open(F + '/list.txt', 'w').write(''.join(f"file '{src}/{d['id']}.mp4'\n" for d in S)); fd = 'fonts'
    if not os.path.isdir(F + '/fonts'): shutil.copytree(HERE + '/film/fonts', F + '/fonts')
    v = f"[0:v]fade=t=out:st={end-.55:.2f}:d=0.55,tpad=stop_mode=add:stop_duration={TAIL}:color=black,{'scale=1920:1080,' if draft else ''}ass=w.ass:fontsdir=fonts,fade=t=in:d=0.4,format=yuv420p[v]"
    subprocess.run(FF + ['-f', 'concat', '-safe', '0', '-i', 'list.txt', '-i', W + '/film.mp3', '-filter_complex', v, '-map', '[v]', '-map', '1:a', '-t', f'{end+TAIL:.2f}', '-c:v', 'libx264', '-preset', 'fast', '-crf', '24' if draft else '18', '-maxrate', '9M', '-bufsize', '18M', '-c:a', 'aac', '-b:a', '224k', '-movflags', '+faststart', '-threads', '8', out], check=True, cwd=F, creationflags=NOWIN | LOW)
    return lv, end + TAIL
def make(ep, W, S, total, o, blender, stale, mark, CF, ids=()):
    F = W + '/film'; draft = '--draft' in o; K = 'draft' if draft else 'render'; src = F + ('/draft' if draft else '/shots'); os.makedirs(F + '/media', exist_ok=True); os.makedirs(src, exist_ok=True); T0 = time.time()
    todo = {i for i in stale(W, K, S)} | {d['id'] for d in S if not os.path.exists(f"{src}/{d['id']}.mp4")}
    if ids: todo &= set(ids)
    B = batches(S, todo); print(f"{len(todo)} of {len(S)} shots to draw, {len(B)} batch(es)", flush=True); nxt = {}
    def go(n): nxt[n] = bake(W, B[n], blender)
    th = None
    if B: gate(o, CF); go(0)
    for n, b in enumerate(B):
        if th: th.join()
        bad, ok = nxt.pop(n)
        if bad: print('\n'.join(bad)); raise SystemExit('baking failed; fix these shots and run the same command again')
        if n + 1 < len(B): th = Thread(target=go, args=(n+1,)); th.start()
        else: th = None
        try: gate(o, CF); draw(W, b, CF, draft, src)
        except SystemExit:
            if th: th.join(); clean(F, B[n+1])
            clean(F, b); raise
        mark(W, K, [d['id'] for d in b], S); clean(F, b); el = time.time() - T0; print(f'batch {n+1}/{len(B)} ready, {el/60:.1f} min, about {el/(n+1)*(len(B)-n-1)/60:.0f} min left', flush=True)
    left = [d['id'] for d in S if not os.path.exists(f"{src}/{d['id']}.mp4")]
    if left: print(f'{len(left)} shot(s) still to draw; the film is put together when all are ready'); return
    out = f"{os.path.dirname(W)}/{os.path.basename(W)[:-5]}{'_draft' if draft else ''}.mp4"; lv, sec = finish(ep, W, S, total, src, out, draft)
    print(f'FILM OK: {out} | {sec/60:.2f} min, {os.path.getsize(out)/1e6:.0f} MB, loudness {lv}, took {(time.time()-T0)/60:.0f} min')
def browser(ep, W, S, total, level, staged, stale, mark, draw, mem, ids=()):
    """levels low and medium: a page draws the staged shots, one after the other. A stop loses at most one shot"""
    F = W + '/film'; src = f'{F}/{level}'; os.makedirs(src, exist_ok=True); T0 = time.time(); n = {d['id']: d['f1'] - d['f0'] for d in S}
    todo = [d['id'] for d in S if d['id'] in set(stale(W, level, S)) or not os.path.exists(f"{src}/{d['id']}.mp4")]; todo = [i for i in todo if not ids or i in ids]; print(f'{len(todo)} of {len(S)} shots to draw, level {level}', flush=True); al = sum(n[i] for i in todo); done = [0, 0.]
    for k in range(0, len(todo), 10):      # small groups keep the disk and the memory of the page small
        for go in range(2):
            B = [i for i in todo[k:k+10] if go == 0 or i not in good]
            if not B: break
            o, R = staged(W, S, set(B)); bad = [(i, e) for i, _, e in R if e]
            if bad: raise SystemExit('staging failed: ' + '; '.join(f'{i} {e}' for i, e in bad))
            def tell(i, x, j):
                if nframes(f'{src}/{i}.mp4') == n[i]: mark(W, level, [i], S); done[0] += n[i]
                else: j.err.append(f'{i}: wrong length'); j.ok.remove(i)
                el = time.time() - T0; print(f"shot {i} ready, {done[0]*100//al}%, {x['ms']} ms a picture, about {el/max(1, done[0])*(al-done[0])/60:.0f} min left", flush=True)
            j = draw.Job(B, o, src, level, soft=mem < 1900, tell=tell).run(); good = set(j.ok); shutil.rmtree(o, ignore_errors=True)
            if j.err: print('stopped: ' + ' | '.join(j.err)[:500] + (', trying again' if go == 0 else ''), flush=True)
        if len(good & set(todo[k:k+10])) == 0 and j.err: raise SystemExit('the picture page stopped twice; nothing is lost, run the same command again')
    left = [d['id'] for d in S if not os.path.exists(f"{src}/{d['id']}.mp4")]
    if left: print(f'{len(left)} shot(s) still to draw; the film is put together when all are ready'); return
    out = f"{os.path.dirname(W)}/{os.path.basename(W)[:-5]}{'' if level == 'high' else '_'+level}.mp4"; lv, sec = finish(ep, W, S, total, src, out, level == 'low'); print(f'FILM OK: {out} | {sec/60:.2f} min, {os.path.getsize(out)/1e6:.0f} MB, loudness {lv}, took {(time.time()-T0)/60:.0f} min')
