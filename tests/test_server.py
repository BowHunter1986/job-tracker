"""Runs the real server against a stand-in for Dropbox. Checks sign-in, project separation, hidden money, and documents."""
import http.server, json, os, re, socketserver, subprocess, tempfile, threading, time, urllib.request, urllib.error, urllib.parse, http.cookiejar
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX, SES, N = {}, {}, [0]          # path_lower -> entry
def nid(): N[0] += 1; return f'id:f{N[0]:06d}aa'
def full(p):
    if p.startswith('id:'):
        i, _, rest = p.partition('/'); e = next((e for e in BOX.values() if e['id'] == i), None)
        return None if not e else e['path_display'] + ('/' + rest if rest else '')
    return p
def add(p, tag, data=b''):
    e = {'.tag': tag, 'id': nid(), 'name': p.split('/')[-1], 'path_display': p, 'path_lower': p.lower()}
    if tag == 'file': e |= {'size': len(data), 'server_modified': '2026-12-27T01:00:00Z'}
    BOX[p.lower()] = e; e['_'] = data; return e
pub = lambda e: {k: v for k, v in e.items() if k != '_'}
class Dbx(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, c, o, ct='application/json'):
        b = o if isinstance(o, bytes) else json.dumps(o).encode(); self.send_response(c); self.send_header('Content-Type', ct); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self.out(200, b'FILE:' + self.path.encode(), 'text/plain')
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get('Content-Length', 0))); k = self.path
        if k == '/token':
            f = urllib.parse.parse_qs(body.decode()); assert 'client_secret' not in f
            return self.out(200, {'access_token': 'AT', 'refresh_token': 'RT', 'expires_in': 14400})
        assert self.headers['Authorization'] == 'Bearer AT'
        k = k.split('/', 2)[2]; a = json.loads(self.headers.get('Dropbox-API-Arg') or body or '{}') or {}
        nf = lambda: self.out(409, {'error_summary': 'path/not_found/.'})
        if k == 'files/create_folder_v2':
            p = full(a['path'])
            if p.lower() in BOX:
                if not a.get('autorename'): return self.out(409, {'error_summary': 'path/conflict/folder/.'})
                p += ' (1)'
            return self.out(200, {'metadata': pub(add(p, 'folder'))})
        if k in ('files/get_metadata', 'files/get_temporary_link', 'files/delete_v2'):
            p = full(a['path']); e = BOX.get((p or '').lower())
            if not e: return nf()
            if k.endswith('delete_v2'): del BOX[p.lower()]
            return self.out(200, {'metadata': pub(e), 'link': f'http://127.0.0.1:{DP}/dl/{e["name"]}'} if 'link' in k else pub(e))
        if k == 'files/list_folder':
            p = full(a['path']).lower(); return self.out(200, {'entries': [pub(e) for q, e in BOX.items() if q.startswith(p + '/')], 'cursor': 'c', 'has_more': False})
        if k == 'files/upload_session/start': s = nid(); SES[s] = b''; return self.out(200, {'session_id': s})
        if k == 'files/upload_session/append_v2': c = a['cursor']; assert len(SES[c['session_id']]) == c['offset']; SES[c['session_id']] += body; return self.out(200, {})
        if k == 'files/upload_session/finish': return self.out(200, pub(add(full(a['commit']['path']), 'file', SES[a['cursor']['session_id']])))
        if k == 'files/upload': return self.out(200, pub(add(a['path'], 'file', body)))
        if k == 'files/get_thumbnail_v2': return self.out(200, b'\xff\xd8\xff', 'image/jpeg')
        self.out(400, {'error_summary': 'unknown ' + k})
class T(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True
dsrv = T(('127.0.0.1', 0), Dbx); DP = dsrv.server_port; threading.Thread(target=dsrv.serve_forever, daemon=True).start()
tmp = tempfile.mkdtemp(); CODE = 'ab' * 16
open(tmp + '/setup-code.txt', 'w').write(CODE)
json.dump([{'coll': 'jobs', 'id': 'j1', 'data': {'name': 'North slab', 'status': 'In progress', 'price': 17000, 'paid': 0, 'est': {}, 'notes': 'secret note', 'details': 'Slab 30 by 40', 'start': '2026-12-01'}},
           {'coll': 'jobs', 'id': 'j2', 'data': {'name': 'South wall', 'status': 'Bid', 'price': 99, 'est': {}}},
           {'coll': 'people', 'id': 'p1', 'data': {'name': 'Foreman', 'rate': 40, 'bill': 100, 'active': True, 'order': 1}},
           {'coll': 'machines', 'id': 'm1', 'data': {'name': 'Loader', 'rate': 30, 'bill': 120, 'active': True, 'order': 1}},
           {'coll': 'costs', 'id': 'c1', 'data': {'jobId': 'j1', 'amount': 1200, 'cat': '5383', 'billIn': True}}], open(tmp + '/import.json', 'w'))
import socket; s = socket.socket(); s.bind(('127.0.0.1', 0)); PP = s.getsockname()[1]; s.close()
php = subprocess.Popen(['php', '-S', f'127.0.0.1:{PP}', '-t', ROOT], env={**os.environ, 'JT_PRIVATE': tmp, 'JT_DROPBOX': f'http://127.0.0.1:{DP}', 'PHP_CLI_SERVER_WORKERS': '4'}, stderr=open(tmp + '/log', 'w'))
BASE = f'http://127.0.0.1:{PP}/'
class C:
    def __init__(s): s.o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def __call__(s, a, body=None, hdr=True, raw=None, get=False):
        r = urllib.request.Request(BASE + 'api.php?a=' + a, None if get else raw if raw is not None else json.dumps(body or {}).encode(), {'X-Job-Tracker': '1'} if hdr else {})
        try: x = s.o.open(r); b = x.read(); return x.status, (b if get else json.loads(b))
        except urllib.error.HTTPError as e: return e.code, json.loads(e.read())
def ok(what, cond, info=''):
    print('ok  ' if cond else 'FAIL', what, '' if cond else info); assert cond, (what, info, open(tmp + '/log').read()[-1500:])
try:
    for _ in range(50):
        try: urllib.request.urlopen(BASE + 'index.html'); break
        except OSError: time.sleep(.1)
    anon, boss, crew, lead = C(), C(), C(), C(); PW = 'correct horse 1'
    ok('nothing without signing in', all(anon(a)[0] == 401 for a in ['pull', 'write', 'users', 'files', 'upload_start', 'dropbox_start', 'invite', 'user_save']))
    ok('other sites cannot post', boss('state', hdr=False)[0] == 400)
    ok('wrong setup code refused', anon('setup', {'code': 'x' * 32, 'name': 'X', 'email': 'x@x.co', 'password': PW})[0] == 403)
    ok('owner setup', boss('setup', {'code': CODE, 'name': 'Boss', 'email': 'Boss@x.co', 'password': PW})[0] == 200)
    ok('setup only works once', anon('setup', {'code': CODE, 'name': 'X', 'email': 'x@x.co', 'password': PW})[0] == 403 and not os.path.exists(tmp + '/import.json'))
    r = boss('dropbox_start', {'key': 'abcdef1234567', 'root': '/Jobs', 'back': BASE + 'index.html'})[1]; st = urllib.parse.parse_qs(r['url'])['state'][0]
    ok('Dropbox sign-in needs the right state', boss('dropbox_finish', {'code': 'c', 'state': 'bad'})[0] == 403)
    st = urllib.parse.parse_qs(boss('dropbox_start', {'key': 'abcdef1234567', 'root': '/Jobs', 'back': BASE + 'index.html'})[1]['url'])['state'][0]
    ok('Dropbox connects', boss('dropbox_finish', {'code': 'c', 'state': st})[0] == 200)
    def person(c, name, money, jobs):
        i = boss('user_save', {'id': '', 'name': name, 'email': name + '@x.co', 'money': money, 'on': True, 'jobs': jobs})[1]['id']; t = boss('invite', {'id': i})[1]['token']
        assert c('accept', {'token': t, 'password': PW})[0] == 200 and C()('accept', {'token': t, 'password': PW})[0] == 403; return i
    cid = person(crew, 'crew', False, ['j1']); lid = person(lead, 'lead', True, ['j1'])
    ok('short password refused', C()('accept', {'token': boss('invite', {'id': lid})[1]['token'], 'password': 'short'})[0] == 400)
    ok('files list makes the project folders', boss('files', {'job': 'j1'})[0] == 200 and '/jobs/2026-12 north slab/04 photos' in BOX and '/jobs/2026-12 north slab/07 receipts' in BOX, list(BOX))
    d = crew('pull')[1]['docs']; t = json.dumps(d)
    ok('crew sees only their project', [j['id'] for j in d['jobs']] == ['j1'])
    ok('crew never receives money', not re.search(r'price|paid|"rate"|"bill"|secret|1200|17000', t) and d['costs'] == [], t)
    ok('crew sees the details', 'Slab 30 by 40' in t)
    w = lambda c, op, coll, i, data=None: c('write', {'op': op, 'coll': coll, 'id': i, 'data': data or {}})[0]
    ok('crew logs hours and machine hours', w(crew, 'set', 'hours', 'h1', {'jobId': 'j1', 'personId': 'p1', 'name': 'zzz', 'hours': 8, 'rate': 1, 'bill': 1, 'date': '2026-12-26'}) == 200 and w(crew, 'set', 'equip', 'q1', {'jobId': 'j1', 'personId': 'm1', 'hours': 3, 'date': '2026-12-26'}) == 200)
    d = boss('pull')[1]['docs']; h, q1 = d['hours'][0]['data'], d['equip'][0]['data']
    ok('the server fills in rates', (h['rate'], h['bill'], h['name'], q1['rate'], q1['bill']) == (40, 100, 'Foreman', 30, 120), (h, q1))
    ok('crew cannot reach other projects', w(crew, 'set', 'hours', 'h2', {'jobId': 'j2', 'personId': 'p1', 'hours': 8}) == 403 and w(crew, 'update', 'hours', 'h1', {'jobId': 'j2'}) == 403 and crew('files', {'job': 'j2'})[0] == 404)
    ok('crew cannot change money or lists', all(w(crew, 'set', c, 'z', {'jobId': 'j1', 'name': 'x', 'amount': 1}) == 403 for c in ['costs', 'extras', 'permits', 'people', 'machines', 'jobs']) and w(crew, 'update', 'jobs', 'j1', {'price': 1}) == 403)
    ok('lead can edit their job but not make or delete one', w(lead, 'update', 'jobs', 'j1', {'paid': 5}) == 200 and w(lead, 'set', 'jobs', 'j9', {'name': 'x'}) == 403 and w(lead, 'delete', 'jobs', 'j1') == 403 and w(lead, 'update', 'jobs', 'j2', {'paid': 5}) == 403)
    ok('only owners manage sign-ins', all(c(a, {'id': cid})[0] == 403 for c in (crew, lead) for a in ['users', 'user_save', 'invite', 'dropbox_start', 'dropbox_off', 'dropbox_info']))
    w(boss, 'set', 'checks', 'k1', {'jobId': 'j1', 'text': 'Call 811', 'done': False}); w(crew, 'update', 'checks', 'k1', {'done': True, 'doneBy': 'fake'})
    ok('checklist records who ticked it', boss('pull')[1]['docs']['checks'][0]['data']['doneBy'] == 'crew')
    def up(c, job, typ, name, data):
        s, r = c('upload_start', {'job': job, 'type': typ, 'name': name, 'size': len(data)})
        if s != 200: return s, r
        for p in range(0, len(data), 4194304): assert c(f'upload_chunk&id={r["id"]}&pos={p}', raw=data[p:p + 4194304])[0] == 200
        return c('upload_finish', {'id': r['id']})
    big = os.urandom(9_000_000)
    s, r = up(crew, 'j1', 'photos', '../a/pour.jpg', big); pic = r['id']
    ok('a 9 MB photo arrives whole, in Photos', s == 200 and next(e for e in BOX.values() if e['id'] == pic)['_'] == big and next(e for e in BOX.values() if e['id'] == pic)['path_lower'].startswith('/jobs/2026-12 north slab/04 photos/'), r)
    ok('crew cannot add invoices or use other projects', up(crew, 'j1', 'invoices', 'i.pdf', b'x')[0] == 403 and up(crew, 'j2', 'photos', 'i.jpg', b'x')[0] == 404)
    inv = up(boss, 'j1', 'invoices', 'inv.pdf', b'x')[1]['id']; far = up(boss, 'j2', 'photos', 'far.jpg', b'x')[1]['id']
    add('/Jobs/2026-12 North slab/03 Plans and Permits/dropped.pdf', 'file', b'x'); add('/Jobs/2026-12 North slab/loose.pdf', 'file', b'x')
    n = lambda c: sorted(f['name'] for f in c('files', {'job': 'j1'})[1])
    ok('files dropped into Dropbox show up', 'dropped.pdf' in n(boss) and 'loose.pdf' in n(boss))
    ok('crew list leaves out invoices and unsorted files', n(crew) == ['a pour.jpg', 'dropped.pdf'] or set(n(crew)) & {'inv.pdf', 'loose.pdf'} == set(), n(crew))
    boss('files', {'job': 'j2'}); g = lambda c, i, a='file': c(f'{a}&id={urllib.parse.quote(i)}', get=True)[0]
    ok('opening files follows the same rules', g(crew, pic) == 200 and g(crew, inv) == 404 and g(crew, far) == 404 and g(lead, inv) == 200 and g(anon, pic) == 401 and g(crew, far, 'thumb') == 404 and g(crew, pic, 'thumb') == 200)
    ok('crew cannot delete files, lead can', crew('file_delete', {'id': pic})[0] == 403 and lead('file_delete', {'id': far})[0] == 404 and lead('file_delete', {'id': inv})[0] == 200)
    add('/Jobs/2026-12 Twin', 'folder'); w(boss, 'set', 'jobs', 't1', {'name': 'Twin', 'start': '2026-12-01'}); w(boss, 'set', 'jobs', 't2', {'name': 'Twin', 'start': '2026-12-01'}); boss('files', {'job': 't1'}); boss('files', {'job': 't2'})
    ok('two projects never share a folder', '/jobs/2026-12 twin (1)' in BOX)
    b = boss('user_save', {'id': cid, 'name': 'crew', 'email': 'crew@x.co', 'on': False, 'jobs': []}); ok('turning off a sign-in ends it', crew('pull')[0] == 401 and C()('login', {'email': 'crew@x.co', 'password': PW})[0] == 403)
    bk = [e for e in BOX.values() if 'backups' in e['path_lower'] and e['.tag'] == 'file']
    lim = C(); codes = [lim('login', {'email': 'boss@x.co', 'password': 'nope'})[0] for _ in range(10)]; ok('password guessing is stopped', codes[-1] == 429)
    import glob, sqlite3; f = glob.glob(tmp + '/backups/*.sqlite')[0]; raw = sqlite3.connect(f); ok('daily backup holds no sign-ins or keys', raw.execute('select count(*) from docs').fetchone()[0] > 0 and raw.execute("select count(*) from sessions").fetchone()[0] == 0 and raw.execute("select count(*) from users where hash is not null").fetchone()[0] == 0 and raw.execute("select count(*) from settings where k like 'dbx_%'").fetchone()[0] == 0)
    with sync_playwright() as p:                   # the real page, on a phone-sized screen
        br = p.chromium.launch(); g = br.new_context(viewport={'width': 375, 'height': 760}).new_page(); errs = []; g.on('pageerror', lambda e: errs.append(str(e)))
        g.route('**/*', lambda r: r.continue_() if '127.0.0.1' in r.request.url else r.abort())
        g.goto(BASE + 'index.html'); g.fill('#a-email', 'lead@x.co'); g.fill('#a-password', PW); g.click('#auth button'); g.wait_for_selector('.job'); ok('page: sign in and see one project', g.locator('.job').count() == 1)
        g.click('.job'); g.wait_for_selector('text=dropped.pdf', timeout=8000) if g.locator('[data-tab=files]').count() == 0 else (g.click('[data-tab=files]'), g.wait_for_selector('text=dropped.pdf', timeout=8000))
        if g.locator('[data-tab=costs]').count(): g.click('[data-tab=costs]')
        g.locator('main [data-act=cost]').first.click(); g.fill('#f-amount', '55.10'); g.set_input_files('#f-file', {'name': 'receipt.jpg', 'mimeType': 'image/jpeg', 'buffer': b'abc'}); g.click('#fsave'); g.wait_for_selector('main >> text=Receipt', timeout=8000)
        ok('page: a cost with a receipt photo', any(e['path_lower'].endswith('07 receipts/receipt.jpg') for e in BOX.values()))
        ok('page: fits a phone', g.evaluate('document.documentElement.scrollWidth-innerWidth') == 0); g.screenshot(path=tmp + '/page.png', full_page=True); ok('page: no errors', errs == [], errs); print('screens in', tmp)
finally: php.terminate()
