# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
"""GRIMLORE ENGINE: one episode file in, one finished 3D film out.
  python grimlore.py doctor                      says what is missing and which level this computer can do
  python grimlore.py new    <episode>            writes a small working episode to start from
  python grimlore.py words                       every word an episode may use
  python grimlore.py check  <episode>            finds mistakes and weak story points (free, instant)
  python grimlore.py voice  <episode>            records new lines only, shows the real length
  python grimlore.py look   <episode> [shots]    one small picture of every shot on contact sheets
  python grimlore.py make   <episode> [shots]    renders what changed, then writes the finished film
  python grimlore.py status <episode>            what is done, what is left
 options: --level low|medium|high (without it the best one this computer can do)  --again <line numbers> (record these lines again)
          --silent (a test film with captions and sounds but no voices; needs no speech key)
          high level only: --wait (until the graphics card is free)  --force-gpu  --draft (half size)"""
import os, sys, json, subprocess, hashlib, glob, time, shutil, re
HERE = os.path.dirname(os.path.abspath(__file__)); 
def settings():
    """config.json is optional: what is not written there is looked for in the usual places"""
    f = HERE + '/config.json'; c = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}; nt = os.name == 'nt'; own = os.path.dirname(HERE) + ('/.venv/Scripts/python.exe' if nt else '/.venv/bin/python'); up = os.path.expanduser('~')
    P = dict(python=[own, sys.executable], align_python=[c.get('python') or own, sys.executable],
             blender=[shutil.which('blender')] + sorted(glob.glob('C:/Program Files/Blender Foundation/Blender */blender.exe'), key=lambda p: [int(x) for x in re.findall(r'\d+', p)], reverse=True) + ['/Applications/Blender.app/Contents/MacOS/Blender'],
             raea=[shutil.which('raea'), up + ('/.raea/bin/raea.exe' if nt else '/.raea/bin/raea')])
    for k, L in P.items():
        if not c.get(k): c[k] = next((p for p in L if p and os.path.exists(p)), '')
    return {'jobs': 4, 'gpu_free_mb': 4200} | c
CF = settings()
if __name__ == '__main__' and os.path.abspath(sys.executable).lower() != os.path.abspath(CF['python']).lower() and os.path.exists(CF['python']): sys.exit(subprocess.call([CF['python'], os.path.abspath(__file__)] + sys.argv[1:]))
sys.path.insert(0, HERE); sys.stdout.reconfigure(encoding='utf-8', errors='replace'); os.environ['GRIMLORE_ALIGN_PY'] = CF['align_python']; LEVEL = None; SILENT = '--silent' in sys.argv
def die(m): print(m); sys.exit(1)
try: import script, plan, voice
except ModuleNotFoundError as e: die(f"{e.name} is not installed yet. In the main folder run:  python setup.py")
from core import draw
NOWIN = 0x08000000 if os.name == 'nt' else 0; LOW = 0x4000 if os.name == 'nt' else 0
def load(f):
    if not os.path.exists(f): die(f'no such file: {f}')
    ep, E = script.read(f)
    if E: die(f'{len(E)} mistake(s) in {os.path.basename(f)}:\n  ' + '\n  '.join(E[:25]))
    W = os.path.splitext(os.path.abspath(f))[0] + ('_silent' if SILENT else '') + '_work'; os.makedirs(W + '/voice', exist_ok=True); k = os.path.dirname(os.path.abspath(f)) + '/approved/keep.json'
    if os.path.exists(k):
        voice.KEEP.update(json.load(open(k, encoding='utf-8'))); os.makedirs(W + '/voice/lines', exist_ok=True); m = json.load(open(os.path.dirname(k) + '/lines.json')); mf = W + '/voice/lines.json'; M = json.load(open(mf)) if os.path.exists(mf) else {}
        for i in {voice.KEEP.get(ep['cast'][x['who']]['voice'] + '|' + x['hi']) for _, x in voice.lines(ep)} - {None}:
            if not os.path.exists(f'{W}/voice/lines/{i}.wav'): shutil.copy(f'{os.path.dirname(k)}/{i}.wav', f'{W}/voice/lines/{i}.wav')
            M[i] = m[i]
        json.dump(M, open(mf, 'w'), indent=0)
    return ep, W
def timed(ep, W, need=True):
    mf = W + '/voice/lines.json'
    if SILENT: voice.mute(ep, W + '/voice')
    M = json.load(open(mf)) if os.path.exists(mf) else {}
    miss = [i['n'] for _, i in voice.lines(ep) if voice.key(ep, i) not in M]
    if miss and not need: print(f'{len(miss)} line(s) are not recorded yet; their length is estimated')
    if miss and need: die(f'{len(miss)} line(s) have no recording yet (script lines {miss[:12]}...). Run: python grimlore.py voice <episode>')
    total = voice.layout(ep, M); S = plan.build(ep)
    for d in S:
        L = {(x['who'], round(x['on'], 2)): x for x in d['talk']}
    al = {(i['who'], i['on']): (voice.key(ep, i), i['t']) for _, i in voice.lines(ep)}
    code = CODE()
    for d in S:
        for x in d['talk']: x['key'], x['t'] = al[(x['who'], x['on'])]
        d['hash'] = hashlib.sha1((code + json.dumps(d, sort_keys=True)).encode()).hexdigest()[:12]
    json.dump(S, open(W + '/plan.json', 'w', encoding='utf-8'), ensure_ascii=False); 
    lf = W + '/lips.json'; LP = json.load(open(lf)) if os.path.exists(lf) else {}; new = [(voice.key(ep, i), i['ro']) for _, i in voice.lines(ep) if voice.key(ep, i) in M and voice.key(ep, i) not in LP]
    if new or not os.path.exists(lf):
        import lips; LP.update({k: lips.shapes(f'{W}/voice/lines/{k}.wav', r) for k, r in new}); json.dump(LP, open(lf, 'w'))
    return S, total
def ram():
    """free memory of the computer in MB"""
    if os.name != 'nt':
        try: return os.sysconf('SC_AVPHYS_PAGES')*os.sysconf('SC_PAGE_SIZE')/1e6
        except Exception: return 1e6
    import ctypes; b = ctypes.create_string_buffer(64); ctypes.memmove(b, (64).to_bytes(4, 'little'), 4)
    return int.from_bytes(b.raw[16:24], 'little')/1048576 if ctypes.windll.kernel32.GlobalMemoryStatusEx(b) else 1e6
def blender(W, mode, ids, env={}):
    """several Blenders side by side, each with its own share; prints only failures"""
    if not ids: return []
    n = min(CF.get('jobs', 4), len(ids), max(1, int((ram() - 1200)//2700))); P = []; out = []     # one Blender needs about 2.6 GB
    for j in range(n): P.append(subprocess.Popen([CF['blender'], '-b', '-P', HERE + '/bake.py', '--', W, mode] + ids[j::n], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', env=os.environ | {'OPENBLAS_NUM_THREADS': '2'} | env, creationflags=NOWIN | LOW))
    from threading import Thread
    def rd(p):
        tail = []
        for l in p.stdout:
            if l.startswith(('LOOK', 'GLB', 'FAIL', 'PROP')): out.append(l.strip())
            elif 'Error' in l or l.startswith('  File'): tail.append(l.strip())
        if tail and not any(x.startswith(('LOOK', 'GLB')) for x in out): out.append('FAIL blender ' + ' | '.join(tail[-3:]))
    T = [Thread(target=rd, args=(p,)) for p in P]; [t.start() for t in T]; [t.join() for t in T]; return out
def sheet(W, S, ids, name='sheet'):
    from PIL import Image, ImageDraw, ImageFont
    D = {d['id']: d for d in S}; ft = ImageFont.truetype(HERE + '/film/fonts/Anton-Regular.ttf', 17); files = []; C = 5; w, h = 380, 214
    for p in range(0, len(ids), 30):
        q = ids[p:p+30]; im = Image.new('RGB', (C*w, -(-len(q)//C)*(h+24)), (18, 18, 20)); g = ImageDraw.Draw(im)
        for n, i in enumerate(q):
            f = f'{W}/look/{i}.jpg'; x, y = n % C*w, n//C*(h+24); d = D[i]
            if os.path.exists(f): im.paste(Image.open(f).convert('RGB').resize((w-4, h)), (x, y))
            g.text((x+4, y+h+1), f"{i}  L{d['line']}  {d['f']} {' '.join(d['who'])}{' *' if d['auto'] else ''}  {(d['f1']-d['f0'])/24:.1f}s", font=ft, fill=(235, 225, 200))
        o = f'{W}/{name}{p//30+1}.jpg'; im.save(o, quality=86); files.append(o)
    return files
def done(W): f = W + '/done.json'; return json.load(open(f)) if os.path.exists(f) else {}
def mark(W, k, ids, S): d = done(W); d.setdefault(k, {}).update({x['id']: x['hash'] for x in S if x['id'] in ids}); json.dump(d, open(W + '/done.json', 'w'))
CORE = ['core/vec.py', 'core/body.py', 'core/solid.py', 'core/places.py', 'core/shot.py', 'core/out.py', 'lips.py', 'web/player.js']; HIGH = ['core/vec.py', 'core/body.py', 'core/solid.py', 'core/places.py', 'core/shot.py', 'core/out.py', 'stage.py', 'act.py', 'lips.py', 'bake.py', 'facebones.py', 'film.py', 'film/film.tsx']
def CODE(): return hashlib.sha1(b''.join(open(HERE + '/' + f, 'rb').read() for f in (HIGH if LEVEL == 'high' else CORE)) + ''.join(f'{os.path.basename(f)}{os.path.getsize(f)}' for f in sorted(glob.glob(HERE + ('/lib/*.blend' if LEVEL == 'high' else '/assets/*/*')))).encode()).hexdigest()[:8]
def stale(W, k, S): d = done(W).get(k, {}); return [x['id'] for x in S if d.get(x['id']) != x['hash']]
def stage(a):
    """one shot to numbers; runs in several processes side by side"""
    d, lips, o, at = a
    from core import out
    try: s = out.shot(d, lips, o, at); return d['id'], s.cost, None
    except Exception as e:
        import traceback; t = traceback.extract_tb(e.__traceback__)[-1]; return d['id'], 0, f'{type(e).__name__}: {e} ({os.path.basename(t.filename)}:{t.lineno})'
def staged(W, S, ids, at=None):
    from concurrent.futures import ProcessPoolExecutor
    L = json.load(open(W + '/lips.json')); o = W + ('/look/stage' if at else '/film/stage'); k = lambda d: {x['key']: L[x['key']] for x in d['talk'] if x['key'] in L}; T = [(d, k(d), o, at) for d in S if d['id'] in ids]
    if len(T) < 6: return o, [stage(t) for t in T]
    with ProcessPoolExecutor(max(1, min(CF.get('jobs', 4), (os.cpu_count() or 4)//2))) as p: return o, list(p.map(stage, T, chunksize=2))
def setfiles(S):
    need = sorted({(('well' if d['place'] == 'lane' else d['place']), d['light']) for d in S})
    miss = [n for n in need if not os.path.exists(f'{HERE}/lib/{n[0]}_{n[1]}.glb') or not os.path.exists(f'{HERE}/lib/set_{n[0]}.blend')]
    miss = sorted(set(miss) | {(p, 'day') for p, _ in miss if not os.path.exists(f'{HERE}/lib/set_{p}.blend')}); P = [subprocess.Popen([CF['blender'], '-b', '-P', HERE + '/world.py', '--', *n], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN | LOW) for n in miss]; [p.wait() for p in P]
NEW = '''title: NAME
part: Episode 1
next: The question that pulls people to the next episode?
cast meera: model=meera voice=Leda | ten, small honest voice
cast maa: model=maa voice=Gacrux | her mother, tired, holds everything back
cast well: voice=Enceladus | the well, breath more than voice

== room night What is felt in this scene, in one sentence; the actors read it.
@ meera bed.a fear look=window
[close meera push]
MEERA (whispered, guilty): मैंने झूठ बोला था। | Maine jhooth bola tha.
WELL well (long drawn out breathy whisper): मीरा... | Meera...
~ 1.2
@ maa door worry look=meera
[over maa meera]
MAA (low, afraid): किसने पुकारा? | Kisne pukaara?
'''
def card():
    """name, total memory in MB of the graphics card, as far as the system tells"""
    try: n, m = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader,nounits'], capture_output=True, text=True, creationflags=NOWIN).stdout.splitlines()[0].split(', '); return n, int(m)
    except Exception: pass
    if os.name != 'nt': return '', 0
    r = subprocess.run(['powershell', '-NoProfile', '-Command', "Get-ItemProperty 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Class\\{4d36e968-e325-11ce-bfc1-08002be10318}\\0*' -ea 0 | % { $_.DriverDesc + '|' + [int64]($_.'HardwareInformation.qwMemorySize'/1MB) }"], capture_output=True, text=True, creationflags=NOWIN).stdout.split('\n')
    c = [(x.split('|')[0], int(x.split('|')[1])) for x in r if '|' in x and x.strip().split('|')[1].isdigit()]; return max(c, key=lambda x: x[1], default=('', 0))
def best():
    """the highest level this computer can do"""
    if CF.get('level') in ('low', 'medium', 'high'): return CF['level']
    m = card()[1]; return 'high' if m >= 6000 and all(os.path.exists(CF.get(k) or '') for k in ('blender', 'raea')) else 'medium' if m >= 1900 else 'low'
def doctor():
    bad = 0
    def say(ok, what, fix=''): nonlocal bad; bad += not ok; print(('ok    ' if ok else 'MISSING  ') + what + ('' if ok else '  ->  ' + fix))
    for n, what, mods in (('python', 'Python parts', 'numpy scipy soundfile PIL'), ('align_python', 'speech timing', 'torch torchaudio soundfile')):
        r = subprocess.run([CF[n], '-c', f'import importlib.util as u;print(*[m for m in "{mods}".split() if not u.find_spec(m)])'], capture_output=True, text=True, creationflags=NOWIN) if CF[n] else None; miss = r.stdout.split() if r and r.returncode == 0 else ['python']; say(not miss, what + (f" (without {', '.join(miss)})" if miss else ''), 'python setup.py, in the main folder')
    say(bool(shutil.which('ffmpeg')), 'ffmpeg', 'install ffmpeg from ffmpeg.org and restart the terminal'); say(bool(draw.browser()), 'a browser that can draw', 'install Chrome or Edge')
    say(all(os.path.exists(f'{HERE}/assets/{f}') for f in ('people/meera.glb', 'places/well.glb', 'props/pot.glb', 'sky/night.jpg')), 'people, places and things in assets/', 'download the repository again'); g = shutil.disk_usage(HERE).free/1e9; say(g > 6, f'disk: {g:.0f} GB free', 'free some space'); n, m = card(); L = best()
    print(f"\ngraphics card: {n or 'none found'}{f', {m} MB' if m else ''}\nLEVEL {L.upper()}: " + dict(low='1280x720, works without a graphics card; about 0.7 seconds a picture on the processor, much faster with any card', medium='1920x1080 with soft shadows, on the graphics card', high='1920x1080 with the full renderer')[L])
    if L != 'high': print('level high needs: a card with 6 GB or more' + ''.join(f', {t}' for k, t in (('blender', 'Blender 5.0 or newer from blender.org'), ('raea', 'raea from raea.io')) if not os.path.exists(CF.get(k) or '')))
    if not os.environ.get('GEMINI_API_KEY'): print('no speech key yet: films with voices need a free one from aistudio.google.com in the environment variable GEMINI_API_KEY; until then use --silent')
    print('READY' if not bad else f'STOP: {bad} thing(s) missing')
def main():
    global LEVEL
    if '--level' in sys.argv: k = sys.argv.index('--level'); LEVEL = (sys.argv[k+1:k+2] or [''])[0]; del sys.argv[k:k+2]
    if LEVEL not in (None, 'low', 'medium', 'high'): die('--level is low, medium or high')
    if sys.argv[1:2] == ['doctor']: return doctor()
    if sys.argv[1:2] == ['words']:
        s = script; J = ' '.join; print('PLACES ' + J(s.PLACES) + '   LIGHT ' + J(s.LIGHTS)); [print(f'  spots in {p}: ' + J(m)) for p, m in s.MARKS.items()]; [print(n, J(v)) for n, v in (('MODELS', sorted(os.path.basename(f)[:-4] for f in glob.glob(HERE+'/assets/people/*.npz'))), ('things to carry (do=carry: or hold:)', s.SMALL), ('things for the scene (+ chair mid 40)', s.BIG), ('POSE', s.POSES), ('FACE', s.FACES), ('LOOK= a name or', s.LOOKS), ('DO=', s.DOES), ('  items for hold: give:', s.ITEMS), ('SHOT', s.FRAMES), ('  camera move', s.MOVES), ('  insert of', s.INSERTS), ('VOICE FLAG', s.FLAGS), ('! SOUND', s.SOUNDS))]; [print(f'* {a} ' + ' | '.join(b)) for a, b in s.EVENTS.items()]; return
    if sys.argv[1:2] == ['new'] and len(sys.argv) > 2:
        if os.path.exists(sys.argv[2]): die('that file exists already')
        open(sys.argv[2], 'w', encoding='utf-8').write(NEW); print('written: ' + sys.argv[2]); return
    a = [x for x in sys.argv[1:] if not x.startswith('--')]; o = [x for x in sys.argv[1:] if x.startswith('--')]
    if len(a) < 2 or a[0] not in ('check', 'voice', 'look', 'make', 'status'): die(__doc__)
    LEVEL = LEVEL or best(); cmd, f = a[0], a[1]; again = []
    if '--again' in o: k = sys.argv.index('--again'); again = [int(x) for x in sys.argv[k+1:] if x.isdigit()]
    ids = [x.zfill(3) for x in a[2:] if x.isdigit()] if not again else []; ep, W = load(f); T0 = time.time()
    if cmd == 'check':
        Q, est = script.story(ep); L = voice.lines(ep); print(f"OK: {len(ep['scenes'])} scenes, {len(L)} lines, about {est/60:.1f} minutes. Written shots: {sum(i['k']=='shot' for s in ep['scenes'] for i in s['items'])}; the rest is covered automatically."); [print('STORY:', q) for q in Q]; return
    if cmd == 'voice' and SILENT: die('--silent is for look and make: those films need no voices')
    if cmd == 'voice':
        bad = {voice.key(ep, i) for _, i in voice.lines(ep) if i['n'] in again}; bad2 = bad - set(voice.KEEP.values())
        M, n = voice.record(ep, W + '/voice', bad2); S, total = timed(ep, W); low = [(i['n'], M[voice.key(ep, i)]['score']) for _, i in voice.lines(ep) if M[voice.key(ep, i)]['score'] < .35]
        lv = voice.mix(ep, W + '/voice', total, W + '/voice.mp3'); print(f'VOICE OK: {n} new take(s), {total/60:.2f} minutes, {len(S)} shots, loudness {lv}. Listen: {W}/voice.mp3'); [print('STORY:', q) for q in script.story(ep, total=total)[0]]; [print('SHOT:', q) for q in plan.notes(S)]
        long = [(i['n'], M[voice.key(ep, i)]['len']) for _, i in voice.lines(ep) if M[voice.key(ep, i)]['len'] > 2.5 * voice.guess(i)['len'] + 1.5]
        if long: print('BROKEN recording, far too long (script line, seconds):', long, '-> record again with: voice <episode> --again', *[n for n, _ in long])
        if low: print('CHECK by ear, the words may be wrong (script line, score):', low, '-> record again with: voice <episode> --again', *[n for n, _ in low])
        return
    if cmd == 'look': LEVEL, want = 'low', LEVEL     # the pictures come from the shared staging, whatever the level
    S, total = timed(ep, W, cmd == 'make'); allid = [d['id'] for d in S]
    if cmd == 'look':
        os.makedirs(W + '/look', exist_ok=True); st = ids or stale(W, 'look', S); o, R = staged(W, S, set(st), [.45]); bad = [(i, e) for i, _, e in R if e]; cost = {i: c for i, c, _ in R}; go = [i for i, _, e in R if not e]
        j = draw.Job(go, o, W + '/look', 'look', soft=card()[1] < 1900, still=True, tell=lambda *a: None).run() if go else None; ok = j.ok if j else []; mark(W, 'look', ok, S); shutil.rmtree(o, ignore_errors=True)
        F = sheet(W, S, ids or allid, 'pick' if ids else 'sheet'); print(f'LOOK OK: {len(ok)} drawn in {time.time()-T0:.0f} s. Look at: ' + ', '.join(F)); [print('FAIL', *b) for b in bad]; [print('FAIL', e) for e in (j.err if j else [])]; [print('SHOT:', q) for q in plan.notes(S)]
        far = [i for i, c in cost.items() if c > 24]
        if far: print('CAMERA is blocked or far off in shots', far, '-> look at these first; try another shot word, "flip", or move the person')
        return
    if cmd == 'status':
        d = done(W); print(f"{total/60:.2f} min, {len(S)} shots | pictures left {len(stale(W,'look',S))} | level {LEVEL} | render left {len(stale(W, 'render' if LEVEL == 'high' else LEVEL, S))} | film: {'yes' if os.path.exists(W+'/../'+os.path.basename(W)[:-5]+'.mp4') else 'no'}"); return
    import film
    if LEVEL == 'high': setfiles(S); film.make(ep, W, S, total, o, blender, stale, mark, CF, ids)
    else: film.browser(ep, W, S, total, LEVEL, staged, stale, mark, draw, card()[1], ids)
if __name__ == '__main__': main()
