# SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
"""draws staged shots in a browser that is already on the computer (Chrome, Edge, Brave...). No Blender, no graphics card needed.
Each shot becomes one .mp4 (or one .jpg for a single picture)."""
import http.server, json, os, shutil, subprocess, sys, tempfile, threading, time
ENG = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WIN = os.name == 'nt'; NOWIN = 0x08000000 if WIN else 0; LOWP = 0x4000 if WIN else 0
TRACE = os.environ.get('GRIMLORE_TRACE'); LEVEL = dict(low=dict(w=1280, h=720, q=dict(shadow=1024, soft=0, taps=14, ao=0, samples=4)), medium=dict(w=1920, h=1080, q=dict(shadow=2048, soft=1, taps=40, ao=1, samples=4)), look=dict(w=480, h=270, q=dict(shadow=512, soft=0, taps=8, ao=0, samples=4)))
TYPES = {'.js': 'text/javascript', '.html': 'text/html', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png'}
def browser():
    if os.environ.get('GRIMLORE_BROWSER'): return os.environ['GRIMLORE_BROWSER']
    P = [os.environ.get(k, '') + x for k in ('ProgramFiles', 'ProgramFiles(x86)', 'LocalAppData') for x in ('/Google/Chrome/Application/chrome.exe', '/Microsoft/Edge/Application/msedge.exe', '/BraveSoftware/Brave-Browser/Application/brave.exe')] if WIN else ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge']
    return next((p for p in sorted(P, key=lambda p: 'chrome' not in p) if os.path.exists(p)), None) or next((x for x in map(shutil.which, ('google-chrome', 'chromium', 'chromium-browser', 'microsoft-edge', 'chrome')) if x), None)
class Job:
    def __init__(s, ids, shots, out, level='low', soft=False, cores=0, tell=print, still=False, size=None):
        s.todo = list(ids); s.shots = shots; s.out = out; s.L = LEVEL[level]; s.w, s.h = size or (s.L['w'], s.L['h']); s.soft = soft; s.cores = cores; s.tell = tell; s.still = still; s.ff = {}; s.info = {}; s.ok = []; s.err = []; s.card = ''; s.beat = time.time(); s.end = threading.Event(); s.now = None; s.wait = 240
    def open(s, id):
        a = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{s.w}x{s.h}', '-r', '24', '-i', '-']; a += ['-q:v', '2', '-update', '1', f'{s.out}/{id}.jpg'] if s.still else ['-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-pix_fmt', 'yuv420p', '-threads', '4', f'{s.out}/{id}.part.mp4']
        return subprocess.Popen(a, stdin=subprocess.PIPE, creationflags=NOWIN | LOWP)
    def shut(s, id, good):
        f = s.ff.pop(id, None)
        if not f: return
        f.stdin.close(); bad = f.wait(60) or not good; p = f'{s.out}/{id}.part.mp4'
        if not s.still and os.path.exists(p): os.remove(p) if bad else os.replace(p, f'{s.out}/{id}.mp4')
        if good and not bad: s.ok.append(id)
    def run(s):
        exe = browser()
        if not exe: raise SystemExit('no browser found: install Chrome or Edge, or put its path in GRIMLORE_BROWSER')
        os.makedirs(s.out, exist_ok=True); job = s
        class H(http.server.BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'
            def log_message(h, *a): pass
            def reply(h, b=b'', t='text/plain', c=200): h.send_response(c); h.send_header('content-type', t); h.send_header('content-length', str(len(b))); h.end_headers(); h.wfile.write(b)
            def do_GET(h):
                u = h.path.split('?')[0]; job.beat = time.time(); TRACE and print('GET', u, flush=True)
                if u == '/': return h.reply(open(ENG+'/web/player.html', 'rb').read(), 'text/html')
                if u == '/job': return h.reply(json.dumps(dict(w=job.w, h=job.h, q=job.L['q'])).encode())
                if u == '/next': job.now = job.todo.pop(0) if job.todo else None; return h.reply((job.now or '').encode())
                r = next((d for k, d in (('/web/', ENG+'/web/'), ('/assets/', ENG+'/assets/'), ('/shot/', job.shots+'/')) if u.startswith(k)), None); f = r and os.path.realpath(r+u.split('/', 2)[2])
                if not f or not f.startswith(os.path.realpath(r)) or not os.path.isfile(f): return h.reply(b'', c=404)
                h.reply(open(f, 'rb').read(), TYPES.get(os.path.splitext(f)[1], 'application/octet-stream'))
            def do_POST(h):
                b = h.rfile.read(int(h.headers.get('content-length') or 0)); u = h.path.split('/'); job.beat = time.time(); TRACE and print('POST', h.path, len(b), flush=True)
                if u[1] == 'frame':
                    if u[2] not in job.ff: job.ff[u[2]] = job.open(u[2])
                    if len(b) != job.w*job.h*4: return h.reply(c=400)
                    job.ff[u[2]].stdin.write(b)
                elif u[1] == 'card': job.card = b.decode()
                elif u[1] == 'done': job.shut(u[2], True); i = job.info[u[2]] = json.loads(b); job.tell(u[2], i, job)
                elif u[1] == 'error': job.err.append(f'{job.now}: '+b.decode('utf-8', 'replace')[:600]); job.end.set()
                elif u[1] == 'bye': job.end.set()
                h.reply()
        sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); sv.daemon_threads = True; sv.handle_error = lambda *a: None; threading.Thread(target=sv.serve_forever, daemon=True).start(); prof = tempfile.mkdtemp(prefix='player_')
        a = [exe, '--headless=new', f'--user-data-dir={prof}', '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-background-networking', '--mute-audio', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--force-color-profile=srgb', f'--window-size={s.w},{s.h}', '--enable-unsafe-swiftshader']+(['--use-gl=angle', '--use-angle=swiftshader'] if s.soft else ['--ignore-gpu-blocklist', '--force_high_performance_gpu'])+[f'http://127.0.0.1:{sv.server_address[1]}/']
        old = None
        if WIN and s.cores:      # the browser and all its helpers inherit the cores of this process
            import ctypes; k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p; me = ctypes.c_void_p(k.GetCurrentProcess()); x, y = ctypes.c_size_t(), ctypes.c_size_t(); k.GetProcessAffinityMask(me, ctypes.byref(x), ctypes.byref(y)); old = x.value; k.SetProcessAffinityMask(me, ctypes.c_size_t((1 << s.cores)-1))
        p = subprocess.Popen(a, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN | LOWP)
        if old: k.SetProcessAffinityMask(me, ctypes.c_size_t(old))
        s.beat = time.time()
        try:
            while not s.end.wait(1):
                if p.poll() is not None: s.err.append(f'{s.now}: the browser closed'); break
                if time.time()-s.beat > s.wait: s.err.append(f'{s.now}: no picture for 4 minutes'); break
        finally:
            subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True, creationflags=NOWIN) if WIN else p.kill()
            for i in list(s.ff): s.shut(i, False)
            sv.shutdown(); time.sleep(.5); shutil.rmtree(prof, ignore_errors=True)
        return s
