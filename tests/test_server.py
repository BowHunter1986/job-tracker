"""Runs the real server against a stand-in for Dropbox. Checks sign-in, project separation, hidden money, and documents."""
import http.server, json, os, re, socketserver, subprocess, tempfile, threading, time, urllib.request, urllib.error, urllib.parse, http.cookiejar
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AI, QB, SIZE, GEO, IMG = [], [], [], [], []; PAID, TOK = [0], [0, 0]; DAY = time.strftime('%Y-%m-%d')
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
    def do_GET(self):
        if self.path.startswith('/us/'): GEO.append(self.path); return self.out(200, {'places': [{'place name': 'Newport' if '97365' in self.path else 'Toledo', 'state abbreviation': 'OR', 'latitude': '44.64' if '97365' in self.path else '44.63', 'longitude': '-123.93'}]}) if '00000' not in self.path else self.out(404, {})
        if self.path.startswith('/geocoder/'):
            a = urllib.parse.parse_qs(self.path.split('?')[1])['address'][0]; GEO.append(a)
            return self.out(200, {'result': {'addressMatches': [{'coordinates': {'x': -121.3153, 'y': 44.0582}, 'addressComponents': {'city': 'BEND'}}] if 'Bend' in a else []}})
        if self.path.startswith('/points/'): GEO.append(self.path); return self.out(200, {'properties': {'forecast': 'https://api.weather.gov/fc' + ('2' if '44.06,-121.32' in self.path else '')}})
        if self.path.startswith('/v1/models/'): return self.out(200 if self.headers['Authorization'] == 'Bearer sk-test' else 401, {})
        if self.path == '/fc2': return self.out(200, {'properties': {'periods': [{'startTime': DAY + 'T06:00:00-08:00', 'isDaytime': True, 'temperature': 70, 'probabilityOfPrecipitation': {'value': 0}, 'shortForecast': 'Sunny'}]}})
        if self.path == '/fc': return self.out(200, {'properties': {'periods': [{'startTime': DAY + 'T06:00:00-08:00', 'isDaytime': True, 'temperature': 52, 'probabilityOfPrecipitation': {'value': 80}, 'shortForecast': 'Rain Likely'}, {'startTime': DAY + 'T18:00:00-08:00', 'isDaytime': False, 'temperature': 34, 'probabilityOfPrecipitation': {'value': None}, 'shortForecast': 'Clear'}]}})
        if self.path.startswith('/qb/v3/'): self.path = self.path[3:]; return self.qb({})
        self.out(200, b'FILE:' + self.path.encode(), 'text/plain')
    def qb(self, b):
        assert self.headers['Authorization'] == 'Bearer QA'; u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query); k = u.path.split('/')[4:]; QB.append((k, q, b))
        if k[0] == 'query':
            if ' Item ' in q['query'][0]: return self.out(200, {'QueryResponse': {'Item': [{'Id': '7', 'Name': 'Concrete', 'Type': 'Service'}, {'Id': '8', 'Name': 'Cat', 'Type': 'Category'}]}})
            return self.out(200, {'QueryResponse': {}})
        if k[0] == 'companyinfo': return self.out(200, {'CompanyInfo': {'CompanyName': 'Test & Co'}})
        if k[0] == 'invoice' and len(k) == 2: return self.out(200, {'Invoice': {'Id': k[1], 'TotalAmt': 7560, 'Balance': 7560 - PAID[0]}})
        t = k[0].capitalize(); self.out(200, {t: {'Id': {'customer': '55', 'estimate': '900', 'invoice': '901'}[k[0]], 'SyncToken': '0'}})
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get('Content-Length', 0))); k = self.path
        if k == '/qb/revoke': TOK[1] += 1; return self.out(200, {})
        if k == '/qb/token': TOK[0] += 1; return self.out(200, {'access_token': 'QA', 'refresh_token': 'QR', 'expires_in': 3600})
        if k.startswith('/v3/') or k.startswith('/qb/v3/'): self.path = k.replace('/qb', '', 1) if k.startswith('/qb') else k; return self.qb(json.loads(body or '{}'))
        if k == '/v1/images/edits':
            import base64, io; from PIL import Image
            m = json.loads(body); IMG.append(m); w, h = map(int, m['size'].split('x')); b = io.BytesIO(); Image.new('RGB', (w, h), (200, 30, 30)).save(b, 'JPEG'); return self.out(200, {'data': [{'b64_json': base64.b64encode(b.getvalue()).decode()}]})
        if k == '/claude':
            m = json.loads(body)
            if self.headers['x-api-key'] == 'sk-ant-bad': return self.out(401, {'error': {'message': 'invalid'}})
            if 'system' not in m: return self.out(200, {'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': 'OK'}]})
            if 'ready-mix concrete delivery' in m['system']: return self.out(200, {'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': json.dumps({'yards': 9.5, 'date': DAY, 'time': '07:42', 'truck': '118', 'number': 'T-5501'})}]})
            if 'You draft a proposal drawing' in m['system']: return self.out(200, {'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': json.dumps({'title': 'Shop <i>slab</i>', 'parts': [{'label': 'Slab', 'new': True, 'points': [{'x': 0, 'y': 0}, {'x': 20, 'y': 0}, {'x': 20, 'y': 30}, {'x': 0, 'y': 30}]}], 'thick': 4, 'base': 4, 'baseText': 'gravel', 'rebar': '#4', 'joint': 10, 'finish': 'broom', 'edgeW': 0, 'edgeD': 0, 'notes': [], 'assumed': ['4 inches thick']})}]})
            if 'size one slab area' in m['system']: SIZE.append(m['messages'][0]['content'][1]['text']); return self.out(200, {'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': json.dumps({'length': 30.04, 'lengthLow': 27, 'lengthHigh': 33, 'width': 20, 'widthLow': 18, 'widthHigh': 99999, 'basis': 'Scaled from the <b>board</b>.'})}]})
            if 'one receipt' in m['system']: return self.out(200, {'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': json.dumps({'total': 84.17, 'date': '1999-01-01', 'vendor': 'Copeland <i>Lumber</i>', 'items': 'Form boards and stakes', 'kind': '5383'})}]})
            AI.append((self.headers['x-api-key'], m))
            a = {'summary': 'About 20 by 36 feet.', 'measurements': [{'what': 'Driveway', 'value': 720, 'low': 680, 'high': 760, 'unit': 'sq ft', 'basis': 'Garage door'}], 'lines': [{'desc': '<b>Flatwork</b>', 'qty': 720, 'unit': 'sq ft'}], 'drawing': [{'label': 'Drive', 'closed': True, 'points': [{'x': 0, 'y': 0}, {'x': 20, 'y': 0}, {'x': 20, 'y': 36}, {'x': 0, 'y': 36}]}], 'questions': ['How thick?'], 'warnings': []}
            return self.out(200, {'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': json.dumps(a)}]})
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
            return self.out(200, {'metadata': pub(e), 'link': f'http://127.0.0.1:{DP}/dl/{urllib.parse.quote(e["name"])}'} if 'link' in k else pub(e))
        if k == 'files/list_folder':
            p = full(a['path']).lower(); return self.out(200, {'entries': [pub(e) for q, e in BOX.items() if q.startswith(p + '/')], 'cursor': 'c', 'has_more': False})
        if k == 'files/upload_session/start': s = nid(); SES[s] = b''; return self.out(200, {'session_id': s})
        if k == 'files/upload_session/append_v2': c = a['cursor']; assert len(SES[c['session_id']]) == c['offset']; SES[c['session_id']] += body; return self.out(200, {})
        if k == 'files/upload_session/finish': return self.out(200, pub(add(full(a['commit']['path']), 'file', SES[a['cursor']['session_id']])))
        if k == 'files/upload' and FULL[0]: return self.out(409, {'error_summary': 'path/insufficient_space/.'})
        if k == 'files/upload': return self.out(200, pub(add(a['path'], 'file', body)))
        if k == 'files/get_thumbnail_v2': return self.out(200, b'\xff\xd8\xff', 'image/jpeg')
        self.out(400, {'error_summary': 'unknown ' + k})
FULL = [False]
class T(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True
dsrv = T(('127.0.0.1', 0), Dbx); DP = dsrv.server_port; threading.Thread(target=dsrv.serve_forever, daemon=True).start()
SHOTS = tempfile.mkdtemp(); tmp = tempfile.mkdtemp(); CODE = 'ab' * 16
open(tmp + '/setup-code.txt', 'w').write(CODE)
json.dump([{'coll': 'jobs', 'id': 'j1', 'data': {'name': 'North slab', 'status': 'In progress', 'price': 17000, 'paid': 0, 'est': {}, 'notes': 'secret note', 'details': 'Slab 30 by 40', 'start': '2026-12-01'}},
           {'coll': 'jobs', 'id': 'j2', 'data': {'name': 'South wall', 'status': 'Bid', 'price': 99, 'est': {}}},
           {'coll': 'people', 'id': 'p1', 'data': {'name': 'Foreman', 'rate': 40, 'bill': 100, 'active': True, 'order': 1}},
           {'coll': 'machines', 'id': 'm1', 'data': {'name': 'Loader', 'rate': 30, 'bill': 120, 'active': True, 'order': 1}},
           {'coll': 'costs', 'id': 'c1', 'data': {'jobId': 'j1', 'amount': 1200, 'cat': '5383', 'billIn': True}}], open(tmp + '/import.json', 'w'))
import socket; s = socket.socket(); s.bind(('127.0.0.1', 0)); PP = s.getsockname()[1]; s.close()
php = subprocess.Popen(['php', '-S', f'127.0.0.1:{PP}', '-t', ROOT], env={**os.environ, 'JT_PRIVATE': tmp, 'JT_DROPBOX': f'http://127.0.0.1:{DP}', 'JT_MAIL': tmp + '/mail', 'JT_WX': f'http://127.0.0.1:{DP}', 'JT_CLAUDE': f'http://127.0.0.1:{DP}/claude', 'JT_OPENAI': f'http://127.0.0.1:{DP}', 'JT_QB': f'http://127.0.0.1:{DP}/qb', 'PHP_CLI_SERVER_WORKERS': '4'}, stderr=open(tmp + '/log', 'w'))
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
    tok = boss('invite', {'id': lid})[1]['token']; ok('7 characters refused, 8 accepted', C()('accept', {'token': tok, 'password': 'seven77'})[0] == 400 and C()('accept', {'token': tok, 'password': 'eight888'})[0] == 200)
    tok = boss('invite', {'id': lid})[1]['token']; lead('accept', {'token': tok, 'password': PW})
    ok('files list makes the project folders', boss('files', {'job': 'j1'})[0] == 200 and '/jobs/2026-12 north slab/04 photos' in BOX and '/jobs/2026-12 north slab/07 receipts' in BOX, list(BOX))
    d = crew('pull')[1]['docs']; t = json.dumps(d)
    ok('crew sees only their project', [j['id'] for j in d['jobs']] == ['j1'])
    ok('crew never receives money', not re.search(r'"price"|"paid"|"rate"|"bill"|secret|1200|17000', t) and d['costs'] == [], t)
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
    # quotes, Claude and QuickBooks
    L = [{'desc': "Slab, 5 inch", 'qty': 720, 'unit': 'sq ft', 'price': 10.5}]
    ok('quotes: lead can, crew cannot', w(lead, 'set', 'quotes', 'q9', {'jobId': 'j1', 'number': 1001, 'customer': "Pat O'Neil", 'email': 'pat@x.co', 'status': 'Accepted', 'lines': L, 'qbId': 'forged'}) == 200 and w(crew, 'set', 'quotes', 'q8', {'jobId': 'j1', 'lines': L}) == 403 and w(lead, 'set', 'prices', 'x', {'name': 'x', 'price': 1}) == 403)
    ok('bad quote lines refused', w(boss, 'set', 'quotes', 'q7', {'jobId': 'j1', 'lines': [{'desc': 'x', 'qty': '1', 'price': 2}]}) == 400)
    ok('crew receives no quotes', 'q9' not in json.dumps(crew('pull')[1]))
    ok('Claude needs a key first', lead('measure', {'job': 'j1', 'files': [pic]})[0] == 409 and lead('claude_key', {'key': 'sk-ant-secret1'})[0] == 403)
    boss('claude_key', {'key': 'sk-ant-secret1'})
    ok('Claude: project rules hold', crew('measure', {'job': 'j1', 'files': [pic]})[0] == 403 and lead('measure', {'job': 'j2', 'files': [far]})[0] == 404 and lead('measure', {'job': 'j1', 'files': [far]})[0] == 404 and AI == [])
    s1, r1 = lead('measure', {'job': 'j1', 'files': [pic], 'known': 'Garage door is 16 ft', 'ask': 'Size it'})
    ok('Claude: photo goes in, answer is saved', s1 == 200 and AI[0][0] == 'sk-ant-secret1' and any(c['type'] == 'image' for c in AI[0][1]['messages'][0]['content']) and 'Garage door is 16 ft' in json.dumps(AI[0][1]) and len(lead('pull')[1]['docs']['studies']) == 1, r1)
    import io; from PIL import Image; bj = io.BytesIO(); Image.new('RGB', (60, 90), 'white').save(bj, 'JPEG'); bj = bj.getvalue()
    ok('reading photos: receipts need money access, tickets do not', crew('read_photo&what=receipt', raw=bj)[0] == 403 and crew('read_photo&what=ticket', raw=bj)[1] == {'yards': 9.5, 'date': DAY, 'time': '07:42', 'truck': '118', 'number': 'T-5501'} and anon('read_photo&what=ticket', raw=bj)[0] == 401)
    rr = lead('read_photo&what=receipt', raw=bj)[1]; ok('a receipt is read, and an impossible date is dropped', rr == {'amount': 84.17, 'date': '', 'vendor': 'Copeland <i>Lumber</i>', 'note': 'Form boards and stakes', 'cat': '5383'} and lead('read_photo&what=receipt', raw=b'not a photo')[0] == 400, rr)
    sz = lead('read_photo&what=size&known=board%20is%208%20feet', raw=bj)[1]; ok('a slab is sized from a photo, for people who see money', sz == {'length': 30, 'lengthLow': 27, 'lengthHigh': 33, 'width': 20, 'widthLow': 18, 'widthHigh': 0, 'basis': 'Scaled from the <b>board</b>.'} and 'board is 8 feet' in SIZE[0] and crew('read_photo&what=size', raw=bj)[0] == 403, sz)
    ok('QuickBooks is owner only', lead('qb_quote', {'id': 'q9', 'what': 'Estimate'})[0] == 403 and boss('qb_quote', {'id': 'q9', 'what': 'Estimate'})[0] == 409)
    st = urllib.parse.parse_qs(boss('qb_start', {'client': 'cid', 'secret': 'topsecret', 'back': BASE})[1]['url'])['state'][0]
    ok('QuickBooks connects', boss('qb_finish', {'code': 'c', 'state': st, 'realm': '12345678'})[0] == 200)
    W1 = lambda c, id, d, op='set': c('write', {'coll': 'service', 'id': id, 'op': op, 'data': d})[0]
    base = {'machineId': 'm1', 'kind': 'Oil and filter', 'date': '2026-12-01', 'meter': 100, 'cost': 75, 'nextMeter': 102}
    ok('crew can log service but not its cost', W1(crew, 's1', base) == 200 and boss('pull')[1]['docs']['service'][0]['data']['cost'] is None)
    ok('owner logs service with a cost', W1(boss, 's2', {**base, 'kind': 'Repair', 'nextMeter': None}) == 200 and all('cost' not in s['data'] for s in crew('pull')[1]['docs']['service']))
    ok("crew cannot change others' service or delete any", W1(crew, 's2', base) == 403 and W1(crew, 's1', {}, 'delete') == 403)
    ok('service needs a real machine, kind and date', all(W1(boss, 's3', {**base, **x}) == 400 for x in ({'machineId': 'zz'}, {'kind': ''}, {'date': 'x'}, {'meter': -1})))
    n = len(BOX); r = {k: boss('test', {'what': k})[1] for k in ['dropbox', 'claude', 'quickbooks']}
    ok('connection tests pass and leave no file behind', all(v['ok'] for v in r.values()) and 'Test & Co' in r['quickbooks']['say'] and len(BOX) == n, r)
    boss('claude_key', {'key': 'sk-ant-bad'}); bad = boss('test', {'what': 'claude'})[1]; ok('a bad key shows as not working', not bad['ok'] and not boss('links')[1]['tests']['claude']['ok'], bad); boss('claude_key', {'key': 'sk-ant-secret1'})
    ok('only owners test connections', lead('test', {'what': 'claude'})[0] == 403 and crew('test', {'what': 'claude'})[0] == 403)
    lk = boss('links')[1]; ok('keys are never sent back', 'secret' not in json.dumps([lk, boss('state')[1], boss('dropbox_info')[1]]) and [i['name'] for i in lk['items']] == ['Concrete'], lk)
    ok('an item must be picked', boss('qb_quote', {'id': 'q9', 'what': 'Estimate'})[0] == 409); boss('qb_item', {'id': '7'}); QB.clear()
    ok('estimate goes to QuickBooks and is emailed', boss('qb_quote', {'id': 'q9', 'what': 'Estimate', 'send': True})[0] == 200)
    e = next(b for k, q, b in QB if k == ['estimate']); snd = [q for k, q, b in QB if k == ['estimate', '900', 'send']]
    ok('amounts and email are right', e['Line'][0]['Amount'] == 7560 and e['CustomerRef']['value'] == '55' and 'Id' not in e and snd[0]['sendTo'] == ['pat@x.co'] and "Pat O\\'Neil" in QB[0][1]['query'][0], QB)
    boss('qb_quote', {'id': 'q9', 'what': 'Invoice'}); boss('qb_quote', {'id': 'q9', 'what': 'Invoice'}); iv = [b for k, q, b in QB if k == ['invoice']]
    ok('one invoice only, linked to the estimate', len(iv) == 1 and iv[0]['LinkedTxn'][0]['TxnId'] == '900')
    pays = lambda: [d['data']['amount'] for d in boss('pull')[1]['docs']['payments']]
    ok('QuickBooks payments: owner only, and nothing yet', lead('qb_paid', {'job': 'j1'})[0] == 403 and boss('qb_paid', {'job': 'j2'})[0] == 400 and boss('qb_paid', {'job': 'j1'})[1]['added'] == 0 and pays() == [])
    PAID[0] = 2005; one1 = boss('qb_paid', {'job': 'j1'})[1]; two1 = boss('qb_paid', {'job': 'j1'})[1]; PAID[0] = 7560; three1 = boss('qb_paid', {'job': 'j1'})[1]
    ok('QuickBooks payments are added once, less what was already logged', (one1['added'], two1['added'], three1['added']) == (2000, 0, 5555) and pays() == [7555], (one1, two1, three1, pays())); w(boss, 'delete', 'payments', 'qb-j1')
    import sqlite3; z = sqlite3.connect(tmp + '/tracker.sqlite'); z.execute("UPDATE settings SET v='1' WHERE k='qb_exp'"); z.commit(); z.close(); n0 = TOK[0]
    th = [threading.Thread(target=boss, args=('test', {'what': 'quickbooks'})) for _ in range(4)]; [t.start() for t in th]; [t.join() for t in th]; ok('four people at once renew the QuickBooks key only once', TOK[0] == n0 + 1, TOK)
    b = boss('user_save', {'id': cid, 'name': 'crew', 'email': 'crew@x.co', 'on': False, 'jobs': []}); ok('turning off a sign-in ends it', crew('pull')[0] == 401 and C()('login', {'email': 'crew@x.co', 'password': PW})[0] == 403)
    BK = lambda: [e for e in BOX.values() if 'backups' in e['path_lower'] and e['.tag'] == 'file']; info = lambda: boss('dropbox_info')[1]['copy']
    zz = sqlite3.connect(tmp + '/tracker.sqlite', timeout=9)
    def past(h, k='copy_try'): zz.execute("UPDATE settings SET v=? WHERE k=?", [str(int(time.time() - h * 3600)), k]); zz.commit()
    a0 = anon('backup'); n1 = info()['at']; ok('a backup reaches Dropbox, and asking for it needs no sign-in and shows no data', a0 == (200, {'ok': True}) and len(BK()) == 1 and n1 > 0, (a0, BK()))
    BOX[BK()[0]['path_lower']]['_'] = b'old'; w(boss, 'set', 'jobs', 'zk', {'name': 'Late job', 'status': 'Bid', 'est': {}}); anon('backup'); ok('it waits a while between copies', BK()[0]['_'] == b'old'); past(4); anon('backup'); ok('then sends the newest work, in one file for the day', b'Late job' in BK()[0]['_'] and len(BK()) == 1)
    BOX[BK()[0]['path_lower']]['_'] = b'old'; past(4); anon('backup'); ok('nothing is sent when nothing changed', BK()[0]['_'] == b'old')
    ok('only an owner can ask for one now', anon('backup', {'now': True})[0] == 401 and crew('backup', {'now': True})[0] in (401, 403) and boss('backup', {'now': True})[1]['error'] is None and b'Late job' in BK()[0]['_'])
    FULL[0] = True; w(boss, 'update', 'jobs', 'zk', {'name': 'Late job 2'}); past(4); f0 = anon('backup'); ok('a copy that fails says so', f0 == (200, {'ok': False}) and info()['error'] == 'Dropbox is full.' and 'copyBad' not in boss('state')[1], (f0, info()))
    past(60, 'copy_at'); ok('after two days the owner is warned', boss('state')[1].get('copyBad') == 'Dropbox is full.' and 'copyBad' not in anon('state')[1]); FULL[0] = False; past(.3); ok('and it is tried again', anon('backup')[1]['ok'] and b'Late job 2' in BK()[0]['_'] and info()['error'] is None)
    # putting a backup back on an empty server
    t2 = tempfile.mkdtemp(); open(t2 + '/tracker.sqlite', 'wb').write(BK()[0]['_']); open(t2 + '/setup-code.txt', 'w').write('cd' * 16); s0 = socket.socket(); s0.bind(('127.0.0.1', 0)); P2 = s0.getsockname()[1]; s0.close(); p2 = subprocess.Popen(['php', '-S', f'127.0.0.1:{P2}', '-t', ROOT], env={**os.environ, 'JT_PRIVATE': t2, 'JT_WX': 'http://127.0.0.1:1'}, stderr=subprocess.DEVNULL); time.sleep(1); B0 = BASE; BASE = f'http://127.0.0.1:{P2}/'
    try:
        new = C(); r1 = new('state')[1]['setup']; r2 = C()('login', {'email': 'boss@x.co', 'password': PW})[0]; r3 = new('setup', {'code': 'cd' * 16, 'name': 'Boss', 'email': 'boss@x.co', 'password': 'another one 2'})[0]; d2 = new('pull')[1]
        ok('a backup can be put back: the owner sets a password and everything is there', r1 and r2 == 403 and r3 == 200 and d2['user']['admin'] and any(j['data']['name'] == 'Late job 2' for j in d2['docs']['jobs']) and any(j['id'] == 'j1' for j in d2['docs']['jobs']) and len([u for u in new('users')[1] if u['email'] == 'boss@x.co']) == 1, (r1, r2, r3))
        ok('and that setup link then stops working', C()('setup', {'code': 'cd' * 16, 'name': 'X', 'email': 'x@x.co', 'password': PW})[0] == 403)
    finally: p2.terminate(); BASE = B0
    w(boss, 'delete', 'jobs', 'zk')
    qx = [d['id'] for d in boss('pull')[1]['docs']['quotes'] if d['data']['jobId'] == 'j1'][:1]; fx = [f['id'] for f in boss('files', {'job': 'j1'})[1]]
    s, sh = boss('share_make', {'job': 'j1', 'files': fx[:1], 'quotes': qx}); tk = sh['token']; body = json.dumps(anon('shared', {'t': tk})[1])
    ok('a customer link opens what was picked, with no private notes or ids', s == 200 and 'secret note' not in body and fx[0] not in body and 'email' not in json.loads(body)['quotes'][0], body)
    def get(path):
        try: r = urllib.request.urlopen(BASE + path); return r.status, r.read(), dict(r.headers)
        except urllib.error.HTTPError as e: return e.code, b'', {}
    g1 = get(f'api.php?a=sdownload&t={tk}&i=0'); ok('and its files download under their own names', g1[0] == 200 and g1[1].startswith(b'FILE:') and 'attachment' in g1[2]['Content-Disposition'], g1)
    ok('a customer link reaches nothing else', get(f'api.php?a=sfile&t={tk}&i=1')[0] == 404 and get('api.php?a=sfile&t=' + 'a' * 40 + '&i=0')[0] == 404 and get('api.php?a=file&id=' + fx[0])[0] == 401 and anon('shared', {'t': 'x'})[0] == 404)
    ok('crew cannot make links, and picks must be in the project', crew('share_make', {'job': 'j1', 'files': fx[:1]})[0] in (401, 403, 404) and boss('share_make', {'job': 'j2', 'files': fx[:1]})[0] == 404)
    ls = boss('shares', {'job': 'j1'})[1]; ok('links can be turned off', len(ls) == 1 and ls[0]['opened'] and boss('share_off', {'id': ls[0]['id']})[0] == 200 and anon('shared', {'t': tk})[0] == 404, ls)
    mn = re.sub(r'<[^>]+>', '', open(ROOT + '/manual.html').read()); src = open(ROOT + '/index.html').read() + open(ROOT + '/hosted.js').read()
    names = ['Log work', 'Log expense', 'Add more', 'New quote', 'New drawing', 'Draw it with Claude', 'Make a photo with AI', 'They are signed', 'Not work on a home', 'Make the invoice', 'Email the invoice', 'Check QuickBooks', 'Add an extra', 'Add a payment', 'Size it from a photo', 'Measure from photos', 'Show the finished slab', 'CAD file', 'Concrete ticket', 'New job', 'Contracts', 'Undo']
    ok('the manual names buttons that exist', all(x in mn and x in src for x in names) and 'manual.html' in src and 'manual' in open(ROOT + '/.htaccess').read() and 'drawing' in open(ROOT + '/.htaccess').read(), [x for x in names if x not in mn or x not in src])
    # approving from a link
    w(boss, 'set', 'jobs', 'j5', {'name': 'New bid', 'status': 'Bid', 'price': 0, 'est': {}}); w(boss, 'set', 'quotes', 'a1', {'jobId': 'j5', 'number': 7, 'customer': 'Pat', 'email': 'pat@x.co', 'status': 'Sent', 'lines': L}); w(boss, 'set', 'extras', 'e1', {'jobId': 'j5', 'desc': 'Longer walk', 'amount': 500, 'status': 'waiting', 'date': '2026-12-26', 'answer': {'yes': True}})
    w(boss, 'set', 'extras', 'e2', {'jobId': 'j5', 'desc': 'Steps', 'amount': 900, 'status': 'waiting'})
    tk = boss('share_make', {'job': 'j5', 'quotes': ['a1'], 'extras': ['e1', 'e2']})[1]['token']; v = anon('shared', {'t': tk})[1]; A = lambda c, k, i, n, y=True: c('share_answer', {'t': tk, 'kind': k, 'i': i, 'name': n, 'yes': y, 'told': True})
    ok('a link shows what can be approved, without ids', v['quotes'][0]['state'] == 'open' and [x['state'] for x in v['extras']] == ['open', 'open'] and '"a1"' not in json.dumps(v) and '"e1"' not in json.dumps(v) and 'pat@x.co' not in json.dumps(v), v)
    ok('approving needs a name, a real item and a real link', A(anon, 'quotes', 0, ' ')[0] == 400 and A(anon, 'quotes', 5, 'Pat Lee')[0] == 400 and A(anon, 'jobs', 0, 'Pat Lee')[0] == 400 and anon('share_answer', {'t': 'a' * 40, 'kind': 'quotes', 'i': 0, 'name': 'Pat Lee', 'yes': True})[0] == 404)
    ok('nobody on staff can approve for the customer', A(boss, 'quotes', 0, 'Pat Lee')[0] == 403 and A(lead, 'quotes', 0, 'Pat Lee')[0] == 403)
    one = lambda coll, i: next(d['data'] for d in boss('pull')[1]['docs'][coll] if d['id'] == i)
    ok('an approval marks the quote and prices the bid', A(anon, 'quotes', 0, 'Pat  Lee')[1]['state'] == 'yes' and one('quotes', 'a1')['status'] == 'Accepted' and one('quotes', 'a1')['answer']['name'] == 'Pat Lee' and (one('jobs', 'j5')['price'], one('jobs', 'j5')['status']) == (7560, 'Scheduled'), one('quotes', 'a1'))
    ok('only one answer counts', A(anon, 'quotes', 0, 'Someone', False)[0] == 409 and one('quotes', 'a1')['status'] == 'Accepted')
    ok('no emails until an owner turns them on', not os.path.exists(tmp + '/mail') and lead('notify', {'on': True})[0] == 403 and boss('notify', {'on': True})[0] == 200)
    w(boss, 'update', 'extras', 'e1', {'amount': 800}); ok('a changed price cannot be approved from the old link', A(anon, 'extras', 0, 'Pat Lee')[0] == 409 and one('extras', 'e1')['status'] == 'waiting' and 'answer' not in one('extras', 'e1'))
    ok('an extra can be turned down', A(anon, 'extras', 1, 'Pat Lee', False)[0] == 200 and one('extras', 'e2')['status'] == 'declined' and one('extras', 'e2')['how'] == 'Pat Lee, online')
    ml = [json.loads(x) for x in open(tmp + '/mail')]; ok('then owners get one when a customer answers', len(ml) == 1 and ml[0][0] == 'boss@x.co' and ml[0][1] == 'Pat Lee turned down extra work for New bid' and '$900.00' in ml[0][2], ml); boss('notify', {'on': False})
    w(boss, 'update', 'quotes', 'a1', {'title': 'x', 'answer': {'yes': False}}); keep = one('quotes', 'a1'); w(boss, 'delete', 'quotes', 'a1'); w(boss, 'set', 'quotes', 'a1', {k: x for k, x in keep.items() if k != 'answer'}); ok('an approval cannot be edited, and survives delete and Undo', keep['answer']['yes'] and one('quotes', 'a1')['answer'] == keep['answer'], one('quotes', 'a1'))
    ok('the link list says who approved', boss('shares', {'job': 'j5'})[1][0]['answers'][0]['name'] == 'Pat Lee')
    w(boss, 'set', 'jobs', 'jb', {'name': 'Wall', 'client': 'Bo <b>', 'status': 'Finished', 'price': 1000, 'paid': 100, 'est': {}}); w(boss, 'set', 'extras', 'b1', {'jobId': 'jb', 'desc': 'Drain', 'amount': 200, 'status': 'approved', 'how': 'text'}); w(boss, 'set', 'extras', 'b2', {'jobId': 'jb', 'desc': 'Maybe', 'amount': 999, 'status': 'waiting'}); w(boss, 'set', 'payments', 'bp', {'jobId': 'jb', 'amount': 300.5, 'date': '2026-12-01', 'how': 'Check'})
    bill = lambda who, a, **k: who('share_make', {'job': 'jb', 'bill': {'what': 'Final payment', 'amount': a, 'by': '2027-01-15', 'note': 'Thanks', **k}})
    ok('a bill asks for no more than is owed, and is for owners', bill(boss, 799.51)[0] == 400 and bill(boss, 0)[0] == 400 and bill(boss, -5)[0] == 400 and bill(boss, '5')[0] == 400 and bill(crew, 5)[0] in (401, 403, 404))
    bt = bill(boss, 799.5)[1]['token']; bv = anon('shared', {'t': bt})[1]['bill']; ok('a bill adds up from what is saved, without unapproved extras', [bv['total'], bv['paid'], bv['owed'], bv['ask'], bv['by'], len(bv['lines'])] == [1200, 400.5, 799.5, 799.5, '2027-01-15', 2] and 'Maybe' not in json.dumps(bv) and 'Jensen' in bv['pay'], bv)
    ok('other links carry no bill', anon('shared', {'t': tk})[1]['bill'] is None)
    import sqlite3; z = sqlite3.connect(tmp + '/tracker.sqlite'); w(boss, 'set', 'extras', 'e3', {'jobId': 'j5', 'desc': 'Late', 'amount': 1, 'status': 'waiting'}); tk = boss('share_make', {'job': 'j5', 'extras': ['e3']})[1]['token']; z.execute('UPDATE shares SET at=at-31*86400'); z.commit(); ok('approving stops after 30 days, the link still opens', A(anon, 'extras', 0, 'Pat Lee')[0] == 409 and anon('shared', {'t': tk})[1]['extras'][0]['state'] == 'late')
    
    # signing: the PDF
    import base64, io as _io; from PIL import Image as _I
    def raw(u, c=None):
        try: x = urllib.request.build_opener().open(BASE.rstrip('/') + '/' + u); return x.status, x.headers.get('Content-Type'), x.read()
        except urllib.error.HTTPError as e: return e.code, '', e.read()
    bb = _io.BytesIO(); _I.new('RGB', (700, 200), 'white').save(bb, 'JPEG'); SG = 'data:image/jpeg;base64,' + base64.b64encode(bb.getvalue()).decode()
    ok('contract words: owners only', lead('contract')[0] == 403 and boss('contract', {'address': '1 Test Rd', 'rights': 'R1 (x) \\ é'})[0] == 200 and boss('contract')[1]['address'] == '1 Test Rd')
    LL = [{'desc': 'Long ' + 'word ' * 60 + str(i), 'qty': 2, 'unit': 'ea', 'price': 10} for i in range(25)]; w(boss, 'set', 'quotes', 'sg', {'jobId': 'j5', 'number': 9, 'customer': 'Pat', 'status': 'Sent', 'lines': LL, 'terms': 'Half now', 'note': 'x' * 400}); w(boss, 'set', 'extras', 'sx', {'jobId': 'j5', 'desc': 'Curb', 'amount': 300, 'status': 'waiting'})
    st = boss('share_make', {'job': 'j5', 'quotes': ['sg'], 'extras': ['sx']})[1]['token']; boss('contract', {'address': 'Moved', 'rights': 'R2'}); sv = lambda **k: anon('share_answer', {'t': st, 'kind': 'quotes', 'i': 0, 'name': 'Pat Lee', 'yes': True, 'told': True, **k})
    ok('no signed copy before signing, and a bad signature is refused', raw(f'api.php?a=spdf&t={st}&k=quotes&i=0')[0] == 404 and sv(sig='data:image/jpeg;base64,AAAA')[0] == 400 and sv(sig='<svg>')[0] == 400)
    sv(sig=SG); pf = raw(f'api.php?a=spdf&t={st}&k=quotes&i=0'); d0 = pf[2]
    ok('signing makes a PDF with the signature and more than one page', pf[0] == 200 and pf[1] == 'application/pdf' and d0.startswith(b'%PDF') and d0.rstrip().endswith(b'%%EOF') and bb.getvalue() in d0 and d0.count(b'/Type/Page/') >= 2 and b'$500.00' in d0, d0[:80])
    kp = [e for e in BOX.values() if 'quote 9 signed by pat lee' in e.get('path_lower', '')]; ok('a copy goes in the job folder in Dropbox', len(kp) == 1 and '/02 contract/' in kp[0]['path_lower'] and kp[0]['_'] == d0, [e.get('path_lower') for e in BOX.values()][-5:])
    ok('it holds the words the customer was sent, not later ones', b'1 Test Rd' in d0 and b'R1 \\(x\\)' in d0 and b'Moved' not in d0 and b'R2)' not in d0)
    ok('a contract for a home has the right to cancel, twice, with the last day', d0.count(b"NOTICE OF BUYER'S RIGHT TO CANCEL") == 2 and b'You, the buyer, may cancel this transaction at any time' in d0 and one('quotes', 'sg')['answer']['until'] > DAY and anon('shared', {'t': st})[1]['quotes'][0]['until'] == one('quotes', 'sg')['answer']['until'])
    w(boss, 'set', 'quotes', 'sh', {'jobId': 'j5', 'number': 11, 'customer': 'Pat', 'status': 'Sent', 'lines': L}); w(boss, 'set', 'quotes', 'sn', {'jobId': 'j5', 'number': 12, 'customer': 'Shop', 'status': 'Sent', 'lines': L, 'notices': 'no'}); w(boss, 'set', 'drawings', 'dr', {'jobId': 'j5', 'title': 'Slab <b>', 'date': '2026-12-27', 'spec': '{"parts":[]}'}); s2 = boss('share_make', {'job': 'j5', 'quotes': ['sh', 'sn'], 'drawings': ['dr']})[1]['token']; an = lambda i, **k: anon('share_answer', {'t': s2, 'kind': 'quotes', 'i': i, 'name': 'Pat Lee', 'yes': True, **k})
    ok('a homeowner must confirm being told out loud', an(0)[0] == 400 and an(0, told='yes')[0] == 400 and an(0, told=True)[0] == 200)
    ok('work that is not on a home has no right to cancel in it', an(1)[0] == 200 and b'RIGHT TO CANCEL' not in raw(f'api.php?a=spdf&t={s2}&k=quotes&i=1')[2] and 'until' not in one('quotes', 'sn')['answer'])
    ok('a drawing goes with the link and is named in the contract', anon('shared', {'t': s2})[1]['drawings'][0]['title'] == 'Slab <b>' and b'Slab <b>, dated December 27, 2026' in raw(f'api.php?a=spdf&t={s2}&k=quotes&i=0')[2] and boss('share_make', {'job': 'j1', 'drawings': ['dr']})[0] == 404)
    [w(boss, 'delete', c, i) for c, i in (('quotes', 'sh'), ('quotes', 'sn'), ('drawings', 'dr'))]
    # a drawing from words, and a finished photo
    dw = lead('draw', {'job': 'j1', 'desc': '20 by 30 slab'}); ok('Claude turns words into shapes', dw[0] == 200 and dw[1]['spec']['parts'][0]['pts'] == [[0, 0], [20, 0], [20, 30], [0, 30]] and dw[1]['assumed'] == ['4 inches thick'] and crew('draw', {'job': 'j1', 'desc': '20 by 30 slab'})[0] in (401, 403, 404) and boss('draw', {'job': 'j1', 'desc': 'x'})[0] == 400, dw)
    def img(w_, h_, f): q = _io.BytesIO(); _I.new('RGBA' if f == 'png' else 'RGB', (w_, h_)).save(q, f); return f'data:image/{f};base64,' + base64.b64encode(q.getvalue()).decode()
    pv = {'desc': 'Broom finished driveway', 'w': 1536, 'h': 1152, 'photo': img(1536, 1152, 'jpeg'), 'mark': img(1536, 1152, 'png')}
    ok('OpenAI is owner only and off at first', boss('slab_photo', pv)[0] == 409 and lead('openai_key', {'key': 'sk-x'})[0] == 403 and boss('openai_key', {'key': 'nope'})[0] == 400 and boss('openai_key', {'key': 'sk-test'})[0] == 200 and boss('test', {'what': 'openai'})[1]['ok'])
    pr = lead('slab_photo', pv); ok('the photo, the outline and the words go to OpenAI, and a picture comes back', pr[0] == 200 and pr[1]['photo'].startswith('data:image/jpeg') and IMG[0]['size'] == '1536x1152' and IMG[0]['markup']['image_url'] == pv['mark'] and 'Broom finished driveway' in IMG[0]['prompt'] and 'mask' not in IMG[0], pr[0])
    ok('a bad photo, or no sign-in, is refused', anon('slab_photo', pv)[0] == 401 and boss('slab_photo', {**pv, 'w': 1520})[0] == 400 and boss('slab_photo', {**pv, 'photo': pv['mark']})[0] == 400 and len(IMG) == 1 and 'sk-test' not in json.dumps([boss('links')[1], boss('state')[1]]))
    ok('it does not change, and strangers cannot open it', raw(f'api.php?a=spdf&t={st}&k=quotes&i=0')[2] == d0 and raw('api.php?a=pdf&k=quotes&id=sg')[0] == 401 and raw(f'api.php?a=spdf&t={"a" * 40}&k=quotes&i=0')[0] == 404 and raw(f'api.php?a=spdf&t={st}&k=extras&i=0')[0] == 404)
    ok('the signature stays out of the lists', 'sig' not in json.dumps(boss('pull')[1]['docs']['quotes']) and set(one('quotes', 'sg')['answer']) == {'yes', 'name', 'at', 'total', 'until'})
    # extras to QuickBooks
    ok('an extra is not billed before a yes', boss('qb_quote', {'kind': 'extras', 'id': 'sx', 'what': 'Invoice'})[0] == 409 and boss('qb_quote', {'kind': 'extras', 'id': 'sx', 'what': 'Estimate'})[0] == 400); anon('share_answer', {'t': st, 'kind': 'extras', 'i': 0, 'name': 'Pat Lee', 'yes': True}); QB.clear()
    q1 = [boss('qb_quote', {'kind': 'extras', 'id': 'sx', 'what': 'Invoice'}) for _ in range(2)]; iv = [b for k, q, b in QB if k == ['invoice']]
    ok('an approved extra becomes one invoice that names the job', [x[0] for x in q1] == [200, 200] and len(iv) == 1 and iv[0]['Line'][0]['Amount'] == 300 and 'New bid' in iv[0]['PrivateNote'] and 'Pat Lee' in iv[0]['PrivateNote'] and iv[0]['CustomerMemo']['value'].startswith(time.strftime('Job: %y-')) and 'New bid' in iv[0]['CustomerMemo']['value'] and lead('qb_quote', {'kind': 'extras', 'id': 'sx', 'what': 'Invoice'})[0] == 403, (q1, iv))
    xd = one('extras', 'sx'); ok('the extra is marked billed and keeps only its own fields', xd['status'] == 'billed' and xd['qbInvoice'] == '901' and xd['desc'] == 'Curb' and 'lines' not in xd and 'customer' not in xd, xd)
    PAID[0] = 300; ok("payments on an extra's invoice come back to the job", boss('qb_paid', {'job': 'j5'})[1]['paid'] == 300); PAID[0] = 0; [w(boss, 'delete', c, i) for c, i in (('payments', 'qb-j5'), ('quotes', 'sg'), ('extras', 'sx'))]
    z.execute('DROP TABLE answers'); z.commit(); z.close(); ok('a site already running gets new tables by itself', boss('shares', {'job': 'j5'})[0] == 200)
    # logs, pours, tickets, calendar, payments
    boss('user_save', {'id': cid, 'name': 'crew', 'email': 'crew@x.co', 'on': True, 'jobs': ['j1']}); crew = C(); crew('login', {'email': 'crew@x.co', 'password': PW}); D1 = {'jobId': 'j1', 'date': '2026-12-26'}
    ok('crew writes a log under their own name', w(crew, 'set', 'logs', 'l1', {**D1, 'work': 'Set forms', 'by': 'Boss'}) == 200 and one('logs', 'l1')['by'] == 'crew' and w(crew, 'set', 'logs', 'l9', {**D1, 'work': ' '}) == 400 and w(crew, 'set', 'logs', 'l9', {'jobId': 'j2', 'date': '2026-12-26', 'work': 'x'}) == 403)
    w(boss, 'set', 'logs', 'l2', {**D1, 'work': 'Checked grade'}); ok('crew changes only their own logs, even after the owner edits one', w(crew, 'update', 'logs', 'l2', {'work': 'x'}) == 403 and w(crew, 'delete', 'logs', 'l2') == 403 and w(boss, 'update', 'logs', 'l1', {'work': 'Set forms, checked'}) == 200 and w(crew, 'update', 'logs', 'l1', {'problems': 'Rain'}) == 200)
    ok('owners plan pours, crew adds tickets', w(crew, 'set', 'pours', 'p1', {**D1, 'what': 'Slab'}) == 403 and w(boss, 'set', 'pours', 'p1', {**D1, 'what': 'Slab', 'time': '07:00', 'ordered': 20}) == 200 and w(crew, 'set', 'tickets', 't1', {**D1, 'pourId': 'p1', 'yards': 10, 'time': '07:10'}) == 200 and w(crew, 'set', 'events', 'v1', {**D1, 'title': 'x'}) == 403)
    ok('bad tickets and times refused', all(w(boss, 'set', 'tickets', 't2', {**D1, 'yards': 9, **x}) == 400 for x in ({'yards': 0}, {'yards': 500}, {'time': '25:00'}, {'pourId': 'zz'}, {'date': 'x'})))
    ok('payments stay with people who see money', w(crew, 'set', 'payments', 'y1', {**D1, 'amount': 5}) == 403 and w(boss, 'set', 'payments', 'y1', {**D1, 'amount': 500}) == 200 and crew('pull')[1]['docs']['payments'] == [] and w(boss, 'set', 'payments', 'y2', {**D1, 'amount': 0}) == 400)
    f0 = boss('weather')[1]; ok('forecast: starts at Toledo and says so', f0['zip'] == '97391' and f0['place'] == 'Toledo, OR', f0); ok('forecast: highs, lows and rain by day', anon('weather')[0] == 401 and f0['days'][DAY] == {'hi': 52, 'lo': 34, 'rain': 80, 'text': 'Rain Likely'}, f0)
    w(boss, 'set', 'jobs', 'wb', {'name': 'Bend slab', 'client': 'Private Name', 'address': '100 NW Wall St, Bend', 'status': 'In progress', 'est': {}}); w(boss, 'set', 'jobs', 'wz', {'name': 'Rural', 'address': 'Mile 7 Forest Rd 97365', 'status': 'Bid', 'est': {}}); w(boss, 'set', 'jobs', 'wf', {'name': 'Old', 'address': '5 Bend Finished', 'status': 'Finished', 'est': {}}); f1 = boss('weather')[1]
    ok("forecast: each open job gets the weather at its own address, or its ZIP's", f1['points'][f1['jobs']['wb']][DAY]['text'] == 'Sunny' and f1['jobs']['wz'] == '44.64,-123.93' and 'wf' not in f1['jobs'] and f1['days'][DAY]['text'] == 'Rain Likely' and not any('Private' in x or 'Finished' in x for x in GEO), (f1, GEO))
    ok('forecast: a lead only gets jobs they are on', 'wb' not in lead('weather')[1]['jobs']); GEO.clear(); boss('weather'); ok('forecast: places and forecasts are remembered', not GEO, GEO)
    ok('forecast: only an owner sets the ZIP, and it must be real', crew('zip', {'zip': '97365'})[0] == 403 and boss('zip', {'zip': '9736'})[0] == 400 and boss('zip', {'zip': '00000'})[0] == 400 and boss('zip', {'zip': '97365'})[1] == {'zip': '97365', 'place': 'Newport, OR'} and boss('weather')[1]['place'] == 'Newport, OR'); boss('zip', {'zip': '97391'}); [w(boss, 'delete', 'jobs', x) for x in ('wb', 'wz', 'wf')]
    ty = {t['id']: t['data'] for t in boss('pull')[1]['docs']['types']}; w(boss, 'set', 'jobs', 'j6', {'name': 'Wall job', 'status': 'In progress', 'typeId': 'wall', 'starter': True, 'est': {}}); w(boss, 'set', 'jobs', 'j7', {'name': 'Plain', 'status': 'Bid', 'typeId': 'wall', 'est': {}}); ck = [c['data'] for c in boss('pull')[1]['docs']['checks']]
    ok('a new job starts with the list for its kind, once', len(ty) == 6 and [c['text'] for c in ck if c['jobId'] == 'j6'] and '\n'.join(c['text'] for c in sorted((c for c in ck if c['jobId'] == 'j6'), key=lambda c: c['order'])) == ty['wall']['steps'] and not [c for c in ck if c['jobId'] == 'j7'] and w(boss, 'update', 'jobs', 'j6', {'name': 'Wall', 'starter': True}) == 200 and len(boss('pull')[1]['docs']['checks']) == len(ck))
    ok('only owners change job types, and deleted ones stay gone', w(crew, 'update', 'types', 'wall', {'steps': 'x'}) == 403 and w(lead, 'set', 'types', 'q', {'name': 'x'}) == 403 and w(boss, 'delete', 'types', 'dirt') == 200 and len(boss('pull')[1]['docs']['types']) == 5); w(boss, 'delete', 'jobs', 'j6'); w(boss, 'delete', 'jobs', 'j7')
    OLDF = ['Call 811 and get utilities marked', 'Permit and plans on site', 'Corners and heights laid out', 'Footings dug and checked', 'Footing forms and rebar set', 'Footing inspection passed', 'Footings poured', 'Wall forms, rebar and anchor bolts set', 'Wall inspection passed', 'Walls poured', 'Forms stripped, drains and waterproofing in', 'Backfilled and site cleaned', 'Final photos taken']
    P = lambda k: {d['id']: d['data'] for d in boss('pull')[1]['docs'][k]}; Y = time.strftime('%y')
    w(boss, 'set', 'jobs', 'n1', {'name': 'One', 'status': 'Bid', 'est': {}}); a1 = P('jobs')['n1']['num']; w(boss, 'delete', 'jobs', 'n1'); w(boss, 'set', 'jobs', 'n2', {'name': 'Two', 'status': 'Bid', 'est': {}}); a2 = P('jobs')['n2']['num']
    ok('each job gets a number, and a deleted one is not used again', a1[:3] == Y + '-' and int(a2[3:]) == int(a1[3:]) + 1, (a1, a2))
    w(boss, 'set', 'jobs', 'n3', {'name': 'Three', 'status': 'Bid', 'est': {}}); ok('two jobs cannot share a number, and saving a job keeps its own', w(boss, 'update', 'jobs', 'n3', {'num': a2}) == 400 and w(boss, 'update', 'jobs', 'n3', {'name': 'Tres'}) == 200 and P('jobs')['n3']['num'][3:] == '%03d' % (int(a2[3:]) + 1) and w(boss, 'update', 'jobs', 'n3', {'num': 'A-7'}) == 200)
    ok('every job has a number', all(j.get('num') for j in P('jobs').values()))
    o = P('bidopts'); ok('bid wording to tick is there, for people who see prices', {x['kind'] for x in o.values()} == {'Included', 'Not included', 'Terms'} and not crew('pull')[1]['docs']['bidopts'] and w(crew, 'set', 'bidopts', 'zz', {'name': 'x', 'kind': 'Terms'}) == 403 and w(boss, 'set', 'bidopts', 'zz', {'name': 'x', 'kind': 'Odd'}) == 400)
    ok('the foundation lists came from the bid', P('types')['foundation']['steps'].startswith('Engineered plans in hand') and 'Vapor barrier' in P('types')['foundslab']['steps'])
    db0 = __import__('sqlite3').connect(tmp + '/tracker.sqlite', timeout=9)
    def rerun(steps): db0.execute("UPDATE docs SET data=json_set(data,'$.steps',?) WHERE coll='types' AND id='foundation'", [steps]); db0.execute("DELETE FROM docs WHERE coll='bidopts'"); db0.execute("DELETE FROM settings WHERE k='caught_up'"); db0.commit(); return P('types')['foundation']['steps']
    ok('a list the owner changed is left alone, and the first one is brought up to date', rerun('Mine') == 'Mine' and rerun('\n'.join(OLDF)).startswith('Engineered plans'))
    w(boss, 'set', 'quotes', 'bq', {'jobId': 'n2', 'number': 77, 'customer': 'Bo', 'status': 'Sent', 'notices': 'sub', 'lines': [{'desc': 'Foam', 'qty': 1, 'unit': 'allowance', 'price': 900}], 'scope': 'Footings\n5-inch slab', 'excl': 'Digging', 'terms': 'Payment: when done'})
    bt2 = boss('share_make', {'job': 'n2', 'quotes': ['bq']})[1]['token']; bs = anon('shared', {'t': bt2})[1]; ok('the customer sees what is and is not included, the job number, and a builder gets no homeowner notice', bs['num'] == a2 and bs['quotes'][0]['scope'] == 'Footings\n5-inch slab' and bs['quotes'][0]['excl'] == 'Digging' and 'home' not in bs['quotes'][0])
    ok('a builder can sign, and the contract lists it all', anon('share_answer', {'t': bt2, 'kind': 'quotes', 'i': 0, 'name': 'Bo Lee', 'yes': True})[0] == 200 and all(x in raw(f'api.php?a=spdf&t={bt2}&k=quotes&i=0')[2] for x in [b'What is included', b'- Footings', b'Not included', b'- Digging', b'Allowance', a2.encode()]))
    for x in ('n2', 'n3'): w(boss, 'delete', 'jobs', x)
    k = crew('feed_make')[1]['token']; cal = lambda t: get('api.php?a=calendar&k=' + t); g2 = cal(k); txt = g2[1].decode().replace('\r\n ', '')
    ok('calendar link: right jobs, right times, no prices', g2[0] == 200 and 'text/calendar' in g2[2]['Content-Type'] and 'SUMMARY:Pour: Slab\\, North slab' in txt and 'DTSTART:20261226T150000Z' in txt and 'South wall' not in txt and '17000' not in txt and 'secret' not in txt and all(len(l) <= 75 for l in g2[1].split(b'\r\n')), txt)
    k2 = crew('feed_make')[1]['token']; ok('a new calendar link ends the old one, and it can be turned off', cal(k)[0] == 404 and cal(k2)[0] == 200 and crew('feed_off')[0] == 200 and cal(k2)[0] == 404 and cal('')[0] == 404 and anon('feed_make')[0] == 401)
    lim = C(); codes = [lim('login', {'email': 'boss@x.co', 'password': 'nope'})[0] for _ in range(10)]; ok('password guessing is stopped', codes[-1] == 429)
    import glob, sqlite3; f = glob.glob(tmp + '/backups/*.sqlite')[0]; raw = sqlite3.connect(f); ok('daily backup holds no sign-ins or keys', raw.execute('select count(*) from docs').fetchone()[0] > 0 and raw.execute("select count(*) from sessions").fetchone()[0] == 0 and raw.execute("select count(*) from users where hash is not null").fetchone()[0] == 0 and raw.execute("select count(*) from settings where k like 'dbx_%' or k like 'qb_%' or k like 'ai_%'").fetchone()[0] == 0)
    go = lambda k: (g.evaluate(f"location.hash='{k}'"), g.wait_for_timeout(60))
    with sync_playwright() as p:                   # the real page, on a phone-sized screen
        br = p.chromium.launch(); g = br.new_context(viewport={'width': 375, 'height': 760}).new_page(); errs = []; g.on('pageerror', lambda e: errs.append(str(e)))
        g.route('**/*', lambda r: r.continue_() if '127.0.0.1' in r.request.url else r.abort())
        g.goto(BASE + 'index.html'); g.wait_for_selector('#a-email'); g.wait_for_timeout(600); g.screenshot(path=f'{SHOTS}/login.png'); g.fill('#a-email', 'lead@x.co'); g.fill('#a-password', PW); g.click('#auth button'); g.wait_for_selector('.job'); ok('page: sign in and see one project', g.locator('.job').count() == 1)
        g.click('.job'); g.click('[data-tab=files]'); g.wait_for_selector('text=dropped.pdf', timeout=8000)
        g.click('.acts [data-act=cost]'); g.fill('#f-amount', '55.10'); g.set_input_files('#f-file', {'name': 'receipt.jpg', 'mimeType': 'image/jpeg', 'buffer': b'abc'}); g.click('#fsave'); g.wait_for_selector('#dlg', state='hidden'); g.click('[data-tab=money]'); g.wait_for_selector('main >> text=Receipt', timeout=8000)
        ok('page: a cost with a receipt photo', any(e['path_lower'].endswith('07 receipts/receipt.jpg') for e in BOX.values()))
        wide = lambda: g.evaluate('document.documentElement.scrollWidth-innerWidth'); shot = lambda n: (g.wait_for_timeout(700), g.screenshot(path=f'{SHOTS}/{n}.png')); W = []
        for t in ['over', 'list', 'time', 'money', 'files']: g.click(f'[data-tab={t}]'); g.wait_for_timeout(400); W.append(wide()); shot(t)
        ok('page: Claude result shows as text, with a drawing', g.locator('.plan').count() == 1 and g.locator('.plan >> text=36 ft').count() >= 1)
        g.click('[data-act=quoteFrom]'); g.fill('[data-q=price]', '10'); g.wait_for_timeout(50); g.fill('#f-customer', 'Pat'); ok('page: quote adds up', '$7,200' in g.inner_text('#qtot')); shot('quoteform'); g.click('#fsave'); g.wait_for_selector('.sheet'); ok('page: names in quotes are never code', g.locator('.sheet b >> text=Flatwork').count() == 0 and '<b>Flatwork</b>' in g.inner_text('.sheet')); W.append(wide()); shot('quote')
        go('quotes'); W.append(wide()); shot('quotes'); g.click('[data-act=calc]'); g.fill('#f-l', '36'); g.fill('#f-w', '20'); g.fill('#f-t', '5'); ok('page: calculator', '12.25 yards to order (11.11 exact, 720 sq ft)' in g.inner_text('#cout'), g.inner_text('#cout')); shot('calc'); g.click('[data-act=close]')
        go('job-j1'); g.click('.acts [data-act=add]'); shot('add'); g.click('[data-act=close]'); g.click('.go[data-act=log]'); ok('page: log the day lists crew and machines', g.locator('.who').count() == 2); g.select_option('#f-jobId', 'j1')
        g.context.set_offline(True); g.locator('.who input').first.fill('6'); g.click('#fsave'); g.wait_for_selector('text=saved on this phone', timeout=8000); go('hours'); g.wait_for_selector('main >> text=6 h', timeout=5000); ok('page: hours saved with no signal', True); W.append(wide()); shot('offline')
        g.context.set_offline(False); g.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); g.wait_for_timeout(1500); ok('page: they send once the signal is back', [h['data']['hours'] for h in boss('pull')[1]['docs']['hours'] if h['data']['hours'] == 6] == [6] and g.inner_text('#note') == '')
        # a receipt photographed with no signal
        g.context.set_offline(True); go('job-j1'); g.click('.acts [data-act=cost]'); g.fill('#f-amount', '12'); g.fill('#f-note', 'Offline nails'); g.set_input_files('#f-file', {'name': 'IMG_0042.jpg', 'mimeType': 'image/jpeg', 'buffer': b'offline-bytes'}); g.click('#fsave'); g.wait_for_selector('#dlg', state='hidden'); g.click('[data-tab=money]'); g.wait_for_selector('main >> text=Photo waiting'); ok('page: a receipt photo is kept with no signal', '1 entry and 1 photo saved on this phone' in g.inner_text('#note'), g.inner_text('#note')); W.append(wide())
        g.reload(); g.click('[data-tab=money]'); g.wait_for_selector('main >> text=Photo waiting'); g.context.set_offline(False); g.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); g.wait_for_selector('main >> text=Photo waiting', state='detached', timeout=20000); g.wait_for_timeout(600)
        rc = next(d['data'] for d in boss('pull')[1]['docs']['costs'] if d['data'].get('note') == 'Offline nails'); up1 = next((e for e in BOX.values() if e['id'] == rc['fileId']), None); ok('page: it sends itself later and lands on the right expense', up1 and up1['_'] == b'offline-bytes' and '07 receipts/20' in up1['path_lower'] and up1['name'].endswith(' photo.jpg') and g.inner_text('#note') == '', (rc, up1 and up1['path_lower'], g.inner_text('#note')))
        g.click('.acts [data-act=cost]'); g.fill('#f-vendor', 'My words'); g.set_input_files('#f-file', {'name': 'r.jpg', 'mimeType': 'image/jpeg', 'buffer': bj}); g.wait_for_selector('.rd >> text=Filled in'); ok('page: the receipt fills in the form, but not over what was typed', [g.input_value('#f-' + k) for k in ('amount', 'vendor', 'cat', 'note')] == ['84.17', 'My words', '5383', 'Form boards and stakes']); W.append(wide()); g.screenshot(path=f'{SHOTS}/receipt.png'); g.click('#form [data-act=close]'); g.click('#form [data-act=close]')
        go('job-j1'); g.click('.acts [data-act=add]'); g.click('.grid2 [data-act=calc]'); g.click('text=Size it from a photo'); g.set_input_files('#f-size', {'name': 's.jpg', 'mimeType': 'image/jpeg', 'buffer': bj}); g.fill('#f-known', 'The board is 8 feet'); g.click('[data-act=sizeIt]'); g.wait_for_selector('#sizeout >> text=About 30 by 20 feet'); ok('page: a photo fills in the calculator, with a warning', g.input_value('#f-l') == '30' and 'yards to order' in g.inner_text('#cout') and 'Check with a tape' in g.inner_text('#sizeout') and '<b>board</b>' in g.inner_text('#sizeout')); W.append(wide()); g.click('#form [data-act=close]')
        bio = io.BytesIO(); Image.new('RGB', (900, 700), (60, 140, 50)).save(bio, 'JPEG'); g.click('.acts [data-act=add]'); g.click('.grid2 [data-act=slabPic]'); g.set_input_files('#f-slab', {'name': 'y.jpg', 'mimeType': 'image/jpeg', 'buffer': bio.getvalue()}); g.wait_for_selector('#shot canvas'); g.fill('#f-desc', 'Gray slab by the fence'); g.click('[data-act=paintIt]'); g.wait_for_selector('#slabseg >> text=AI photo'); g.wait_for_selector('#aimsg >> text=Look it over'); px = g.evaluate("()=>[...document.querySelector('#shot canvas').getContext('2d').getImageData(50,50,1,1).data]"); g.click('text=Quick drawing'); p2 = g.evaluate("()=>[...document.querySelector('#shot canvas').getContext('2d').getImageData(50,50,1,1).data]"); ok('page: the AI photo shows, and the drawn one is a tap away', px[0] > 150 and px[1] < 90 and p2[1] > 100, (px, p2)); W.append(wide()); g.locator('[data-dot="0"]').press('ArrowLeft'); W.append(wide()); g.click('#fsave'); g.wait_for_selector('#dlg', state='hidden'); sp = [e for e in BOX.values() if 'slab preview' in e.get('path_lower', '')]; im = Image.open(io.BytesIO(sp[-1]['_'])); a, b = im.getpixel((450, 480)), im.getpixel((20, 300)); ok('page: concrete is laid over the photo and kept with the job', im.size == (900, 700) and max(a) - min(a) < 30 and b[1] - b[0] > 50, (a, b))
        g.click('[data-act=tab][data-id=over]') if g.locator('[data-act=tab][data-id=over]').count() else None; g.click('.acts [data-act=add]'); g.click('.grid2 [data-act=drawing]'); g.fill('#f-desc', 'Shop slab 20 by 30'); g.click('[data-act=dwAsk]'); g.wait_for_selector('#dwmsg >> text=4 inches thick'); ok('page: a drawing comes from words, with what was filled in to check', g.input_value('#f-title') == 'Shop <i>slab</i>' and "20'-0" in g.inner_html('#dwg') and '600 sq ft' in g.inner_text('#dwg')); W.append(wide()); g.click('#fsave'); g.wait_for_selector('.dwb svg'); n1 = len(BOX); g.click('[data-act=dwKeep]'); g.wait_for_selector('text=The PDF and CAD file are in Plans'); sv2 = [e for e in BOX.values() if 'drawing' in e.get('path_lower', '')]; ok('page: the PDF and the CAD file are kept with the job', sorted(e['path_lower'][-3:] for e in sv2) == ['dxf', 'pdf'] and any(e['_'].startswith(b'%PDF') for e in sv2) and any(b'AC1009' in e['_'] for e in sv2)); W.append(wide())
        # a big phone photo gets smaller
        bio = io.BytesIO(); Image.effect_noise((4000, 3000), 90).convert('RGB').save(bio, 'JPEG', quality=92); g.click('[data-tab=files]'); g.click('main [data-act=upload]'); g.set_input_files('#f-files', {'name': 'image.jpg', 'mimeType': 'image/jpeg', 'buffer': bio.getvalue()}); g.click('#fsave'); g.wait_for_selector('#toast >> text=Uploaded', timeout=30000); bp = [e for e in BOX.values() if e['.tag'] == 'file' and '04 photos/20' in e['path_lower']][-1]; im = Image.open(io.BytesIO(bp['_'])); ok('page: a big photo is made smaller before sending', im.size == (2560, 1920) and len(bp['_']) < len(bio.getvalue()), im.size)
        go('job-j1'); ok('page: only owners get Delete on a job', g.locator('[data-act=jobDel]').count() == 0)
        go('jobs'); shot('jobs'); go('set-device'); g.click('[data-act=look][data-id=dark]'); go('jobs'); ok('page: dark mode stays on', g.evaluate('document.documentElement.dataset.theme') == 'dark'); shot('darkjobs'); g.click('.job'); g.click('[data-tab=over]'); shot('darkover'); g.reload(); g.wait_for_selector('.big'); ok('page: dark after reopening', g.evaluate('getComputedStyle(document.body).backgroundColor') == 'rgb(20, 20, 20)'); go('set-device'); g.click('[data-act=look][data-id=light]'); go('people'); shot('more'); go('jobs'); g.set_viewport_size({'width': 1200, 'height': 800}); shot('desktop'); g.set_viewport_size({'width': 375, 'height': 760})
        import sqlite3; z = sqlite3.connect(tmp + '/tracker.sqlite'); z.execute('DELETE FROM fails'); z.commit(); z.close()
        g = br.new_context(viewport={'width': 375, 'height': 1500}).new_page(); g.on('pageerror', lambda e: errs.append(str(e)))
        g.goto(BASE + 'index.html'); g.wait_for_selector('#a-email'); g.fill('#a-email', 'Boss@x.co'); g.fill('#a-password', PW); g.click('#auth button'); g.wait_for_selector('.job'); go('set-connections')
        w(boss, 'set', 'jobs', 'jd', {'name': 'Mistake job', 'status': 'In progress', 'price': 100, 'typeId': 'wall', 'starter': True, 'est': {}}); w(boss, 'set', 'hours', 'hd', {'jobId': 'jd', 'personId': 'p1', 'name': 'x', 'hours': 3, 'date': DAY}); has = lambda: sum(1 for k, l in boss('pull')[1]['docs'].items() for d in l if d['id'] == 'jd' or d['data'].get('jobId') == 'jd'); n0 = has()
        go('jobs'); g.reload(); g.wait_for_selector('.job >> text=Mistake job'); go('job-jd'); g.click('main [data-act=jobDel]'); ok('page: deleting a job asks first', 'Mistake job' in g.inner_text('#form') and '$100 is still owed' in g.inner_text('#form') and has() == n0, g.inner_text('#form')); g.wait_for_timeout(300); shot('jobdel'); g.click('#fsave'); g.wait_for_selector('#toast >> text=Job deleted'); ok('page: a job and everything on it goes', has() == 0 and g.evaluate('location.hash') == '#jobs' and not g.locator('#dlg').is_visible(), has())
        g.click('#toast button'); g.wait_for_selector('.job >> text=Mistake job'); g.wait_for_timeout(2500); ok('page: Undo brings all of it back', n0 > 2 and has() == n0, (n0, has())); w(boss, 'delete', 'jobs', 'jd'); w(boss, 'set', 'prices', 'pz', {'name': 'Broom <b>slab</b>', 'price': 9, 'unit': 'sq ft', 'active': True, 'order': 1}); w(boss, 'set', 'jobs', 'jq', {'name': 'Quote me', 'client': 'Q', 'email': 'q@x.co', 'status': 'Bid', 'sqft': 600, 'est': {}}); g.reload(); go('job-jq'); g.wait_for_selector('.acts [data-act=add]'); g.click('.acts [data-act=add]'); g.click('.grid2 [data-act=quote]'); g.locator('[data-price=pz]').check(); g.click('[data-act=qbump][data-id="20"]'); W.append(wide()); ok('page: a ticked price comes in with the square feet, and can be raised for one job', g.input_value('[data-q=qty]') == '600' and g.input_value('[data-q=price]') == '10.8' and '20% more' in g.inner_text('.usual') and 'Total $6,480' in g.inner_text('#qtot')); g.click('#fsave'); g.wait_for_selector('.sheet'); ok('page: the customer sees the new price, not the usual one', '$10.80' in g.inner_text('.sheet') and '$9' not in g.inner_text('.sheet'), g.inner_text('.sheet')); w(boss, 'delete', 'jobs', 'jq'); w(boss, 'delete', 'prices', 'pz')
        w(boss, 'set', 'jobs', 'jd', {'name': 'Day <b>job</b>', 'client': 'Pat Lee', 'phone': '541-555-0101', 'address': '9 NW Wall St, Bend', 'status': 'In progress', 'est': {}}); w(boss, 'set', 'pours', 'pd', {'jobId': 'jd', 'date': DAY, 'time': '09:30', 'what': 'Floor'}); w(boss, 'set', 'events', 'ed', {'jobId': 'jd', 'date': DAY, 'time': '07:15', 'title': 'Set forms'}); g.reload(); go('set-weather'); ok('page: Settings shows the default ZIP', g.input_value('#zip') == '97391'); g.fill('#zip', '1'); g.click('[data-act=zipSave]'); g.wait_for_selector('text=Enter a 5-digit ZIP'); g.fill('#zip', '97365'); g.click('[data-act=zipSave]'); g.wait_for_selector('text=Weather is set to Newport, OR'); W.append(wide())
        go('calendar'); g.wait_for_timeout(300); g.click(f'.cal [data-id="{DAY}"]'); pt = g.inner_text('#plan'); ok('page: a tapped date opens that day below, in time order, with the weather at the job', pt.index('7:15 AM') < pt.index('9:30 AM') and 'Day <b>job</b>' in pt and '9 NW Wall St, Bend' in pt and 'Sunny, 70°' in pt and 'Newport, OR' in pt and g.locator('#plan >> text=Call Pat').count() == 2 and g.locator('#plan').bounding_box()['y'] > g.locator('.cal').bounding_box()['y'], pt); W.append(wide()); g.click('#plan [data-act=pour]'); ok('page: a pour added from a day has that date', g.input_value('#f-date') == DAY); g.click('#form [data-act=close]'); g.click('#plan >> text=Close'); ok('page: the day closes again', not g.locator('#plan').count())
        w(boss, 'set', 'jobs', 'js', {'name': 'Start me', 'status': 'Bid', 'est': {}}); g.reload(); go('calendar'); g.wait_for_timeout(300); g.click('.plans [data-act=inspection]'); g.select_option('#f-permit', 'none') if g.locator('#f-permit').count() else None; g.select_option('#f-jobId', 'jd'); g.fill('#f-what', 'Rebar <b>'); g.fill('#f-date', DAY); g.fill('#f-time', '10:15'); W.append(wide()); g.click('#fsave'); g.wait_for_selector('#plan >> text=Rebar <b>'); ok('page: an inspection planned from the calendar opens on its day, with its time', '10:15 AM' in g.inner_text('#plan'), g.inner_text('#plan'))
        w(boss, 'set', 'permits', 'pq', {'jobId': 'jd', 'kind': 'Building', 'status': 'Approved', 'inspect': '2099-01-05', 'inspectTime': '08:00'}); ins = lambda: {d['id']: d['data'] for d in boss('pull')[1]['docs']['inspections']}
        ok('an inspection date sent the old way becomes an inspection', ins()['i-pq']['date'] == '2099-01-05' and ins()['i-pq']['permitId'] == 'pq' and next(d['data'] for d in boss('pull')[1]['docs']['permits'] if d['id'] == 'pq')['inspect'] == '')
        z = sqlite3.connect(tmp + '/tracker.sqlite'); z.execute("INSERT INTO docs VALUES('permits','old','jd',?,'u',1)", [json.dumps({'jobId': 'jd', 'kind': 'Old', 'status': 'Approved', 'inspect': '2099-02-03'})]); z.execute("DELETE FROM settings WHERE k='split_inspections'"); z.commit(); z.close(); boss('pull'); boss('pull')
        ok('dates entered before this change carry over, once', ins().get('i-old', {}).get('date') == '2099-02-03' and len(ins()) == 3, ins()); w(boss, 'delete', 'inspections', 'i-old'); w(boss, 'delete', 'permits', 'old')
        g.reload(); go('calendar'); g.wait_for_timeout(300); g.click(f'.cal [data-id="{DAY}"]')
        for nm in ('Footing', 'Final'): g.click('#plan [data-act=inspection]'); g.select_option('#f-permit', 'pq'); g.fill('#f-what', nm); g.click('#fsave'); g.wait_for_selector(f'#plan >> text=Inspection: {nm}')
        ok('page: one permit takes several inspections', sum(x['permitId'] == 'pq' for x in ins().values()) == 3); go('job-jd'); g.wait_for_selector('.insp'); ok('page: the job lists them under the permit', g.locator('.insp').count() == 4); W.append(wide()); g.click('.insp:has-text("Footing") [data-act=inspectionEdit]'); g.select_option('#f-result', 'Failed'); g.click('#fsave'); g.wait_for_selector('.insp >> text=Failed'); ok('a result must be one of the choices, and crew cannot plan', w(boss, 'update', 'inspections', 'i-pq', {'result': 'x'}) == 400 and w(boss, 'set', 'inspections', 'zz', {'jobId': 'jd', 'what': '', 'date': DAY}) == 400 and w(crew, 'set', 'inspections', 'zz', {'jobId': 'j1', 'what': 'x', 'date': DAY}) in (401, 403))
        for x in ins(): w(boss, 'delete', 'inspections', x)
        w(boss, 'delete', 'permits', 'pq'); g.reload(); go('calendar'); g.wait_for_timeout(300); g.click(f'.cal [data-id="{DAY}"]')
        g.click('#plan [data-act=jobStart]'); g.select_option('#f-jobId', 'js'); g.fill('#f-end', '2020-01-01'); g.click('#fsave'); g.wait_for_selector('#ferr >> text=before the first day'); g.fill('#f-end', ''); W.append(wide()); g.click('#fsave'); g.wait_for_selector('#plan >> text=Start me'); jx = next(d['data'] for d in boss('pull')[1]['docs']['jobs'] if d['id'] == 'js'); ok('page: a job start puts a bid on the schedule', (jx['start'], jx['status'], jx['name']) == (DAY, 'Scheduled', 'Start me'), jx); W.append(wide()); w(boss, 'delete', 'jobs', 'js')
        go('job-jd'); g.wait_for_selector('.week'); ok('page: the job shows its own week of weather', 'At the job' in g.inner_text('body') and '70°' in g.inner_text('.week') and g.locator('.week svg').count() == 1); W.append(wide()); [w(boss, 'delete', c, i) for c, i in (('pours', 'pd'), ('events', 'ed'), ('jobs', 'jd'))]
        go('set-prices'); g.wait_for_timeout(100); W.append(wide()); ok('page: the price list is in Settings', g.locator('main [data-act=price].go').count() == 1); go('set-connections')
        g.wait_for_function("document.querySelectorAll('.conn.ok').length===4", timeout=8000); ok('page: new connections test themselves and turn green', True); W.append(wide())
        boss('claude_key', {'key': 'sk-ant-bad'}); g.click('[data-conn=claude] [data-act=testLink]'); g.wait_for_selector('.conn.no >> text=did not accept the key'); ok('page: Test shows a problem in red', g.locator('.conn.ok').count() == 3)
        g.locator('.conns').scroll_into_view_if_needed(); g.wait_for_timeout(300); g.locator('section', has=g.locator('.conns')).screenshot(path=f'{SHOTS}/conn.png'); go('set-device'); g.click('[data-act=look][data-id=dark]'); go('set-connections'); g.wait_for_timeout(200); g.locator('section', has=g.locator('.conns')).screenshot(path=f'{SHOTS}/conndark.png')
        go('equipment'); g.wait_for_selector('.mach'); ok('page: job hours count toward service', 'About 103 hours' in g.inner_text('.mach') and 'Service due' in g.inner_text('.mach') and g.locator('nav .p .cnt').inner_text() == '1', g.inner_text('.mach')); W.append(wide()); g.set_viewport_size({'width': 375, 'height': 760}); g.screenshot(path=f'{SHOTS}/gear.png')
        g.click('.mach'); g.click('.acts [data-act=service]'); g.fill('#f-note', 'Changed oil <b>15W-40</b>'); g.fill('#f-meter', '103'); g.fill('#f-cost', '88.5'); g.fill('#f-nextMeter', '353'); g.screenshot(path=f'{SHOTS}/service.png'); g.click('#fsave'); g.wait_for_selector('main >> text=250 left'); ok('page: logging service clears the warning', g.locator('nav .cnt').count() == 0 and '$163.50 spent' in g.inner_text('main') and '<b>15W-40</b>' in g.inner_text('main')); W.append(wide()); g.screenshot(path=f'{SHOTS}/machine.png', full_page=True)
        g.set_viewport_size({'width': 320, 'height': 700}); W.append(wide()); g.screenshot(path=f'{SHOTS}/small.png'); g.set_viewport_size({'width': 375, 'height': 1500}); go('set-import')
        g.click('[data-act=importCsv]'); f1 = {'name': 'list.csv', 'mimeType': 'text/csv', 'buffer': 'Machine,Serial Number,unit,Cost per hour,Description\r\nLoader,SN1,hours,,"Big, ""red"" one"\r\nDump truck,VIN9,miles,"$1,020.50",\r\nBad one,,furlongs,,\r\n'.encode()}
        g.set_input_files('#f-csv', f1); g.wait_for_selector('#iout >> text=1 new'); t1 = g.inner_text('#iout'); ok('page: import says what it will do', '1 already here, will be updated' in t1 and 'Row 4: unit needs' in t1, t1); W.append(wide()); g.set_viewport_size({'width': 375, 'height': 760}); g.screenshot(path=f'{SHOTS}/import.png'); g.click('#fsave'); g.wait_for_selector('text=Imported 2')
        m2 = {d['data']['name']: d['data'] for d in boss('pull')[1]['docs']['machines']}; ok('page: import adds and updates', m2['Dump truck']['rate'] == 1020.5 and m2['Loader']['serial'] == 'SN1' and m2['Loader']['details'] == 'Big, "red" one' and m2['Loader']['rate'] == 30, m2)
        g.set_viewport_size({'width': 375, 'height': 1500})
        with g.expect_download() as dd: g.click('[data-act=csv][data-id=machines]')
        g.wait_for_timeout(300); g.click('[data-act=importCsv]'); g.set_input_files('#f-csv', {'name': 'x.csv', 'mimeType': 'text/csv', 'buffer': open(dd.value.path(), 'rb').read()}); g.wait_for_selector('#iout >> text=2 already here and the same'); ok('page: an export comes back in with no changes', 'new' not in g.inner_text('#iout')); g.click('[data-act=close]')
        go('jobs'); g.click('.job >> text=North slab'); g.set_viewport_size({'width': 375, 'height': 760}); g.click('main [data-act=send]'); g.wait_for_selector('#form >> text=Send to customer'); g.locator('#form input[name^="q-"]').last.check(); g.locator('#form input[name^="f-"]').first.check(); W.append(wide()); g.screenshot(path=f'{SHOTS}/send.png'); g.click('#fsave'); g.wait_for_selector('#form >> text=Send it'); g.screenshot(path=f'{SHOTS}/sendto.png'); msg = g.input_value('#f-msg'); ok('page: the message holds a customer link', '/share.html#' in msg, msg)
        c2 = br.new_context(viewport={'width': 375, 'height': 760}).new_page(); c2.on('pageerror', lambda e: errs.append(str(e))); c2.goto(msg.split(' ')[-1]); c2.wait_for_selector('h1 >> text=North slab'); ok('page: the customer sees the quote and photo, not code', '<b>Flatwork</b>' in c2.inner_text('main') and '$7,200.00' in c2.inner_text('main') and c2.locator('.pics img').count() == 1, c2.inner_text('main')); W.append(c2.evaluate('document.documentElement.scrollWidth-innerWidth')); c2.screenshot(path=f'{SHOTS}/customer.png', full_page=True)
        go2 = c2; go2.fill('.ans [name=n]', 'Pat Lee'); go2.click('.ans .yes'); go2.wait_for_selector('.err >> text=Please sign'); go2.check('.ans [name=typed]'); go2.check('.ans [name=ok]'); go2.check('.ans [name=told]'); go2.click('.ans .yes'); go2.wait_for_selector('.done >> text=by Pat Lee'); ok('page: the customer approves', True); go2.reload(); go2.wait_for_selector('.done >> text=by Pat Lee'); go2.screenshot(path=f'{SHOTS}/approved.png', full_page=True)
        g.click('[data-act=close]'); w(boss, 'set', 'pours', 'p7', {'jobId': 'j1', 'date': DAY, 'what': 'Walk <b>x</b>', 'time': '07:00', 'ordered': 12}); g.reload(); go('jobs'); g.wait_for_selector('main >> text=Show all', timeout=8000); g.click('[data-act=allTodo]'); g.wait_for_selector('main >> text=approved online', timeout=8000); g.wait_for_selector('main >> text=80% chance of rain', timeout=8000); ok('page: the first page shows the approval and warns about rain on a pour', True); W.append(wide()); g.wait_for_timeout(700); g.screenshot(path=f'{SHOTS}/first.png', full_page=True)
        go('job-j1'); g.click('.go[data-act=log]'); g.fill('#f-work', 'Poured the walk'); g.set_input_files('#f-pics', [{'name': 'a.jpg', 'mimeType': 'image/jpeg', 'buffer': b'abc'}, {'name': 'b.jpg', 'mimeType': 'image/jpeg', 'buffer': b'abcd'}]); ok('page: the forecast fills in the weather', g.input_value('#f-weather') == 'Rain' and g.input_value('#f-hi') == '52'); W.append(wide()); g.wait_for_timeout(400); g.screenshot(path=f'{SHOTS}/logday.png'); g.click('#fsave'); g.wait_for_selector('#dlg', state='hidden'); go('day-j1_' + DAY); g.wait_for_selector('.pics.day img'); ok('page: a day report with two photos', g.locator('.pics.day img').count() == 2 and 'Poured the walk' in g.inner_text('.sheet')); W.append(wide())
        go('calendar'); g.wait_for_timeout(700); W.append(wide()); g.screenshot(path=f'{SHOTS}/calendar.png', full_page=True); ok('page: the pour is on the calendar', 'Walk <b>x</b>' in g.inner_text('main')); g.click('nav .p'); g.wait_for_timeout(300); g.screenshot(path=f'{SHOTS}/moremenu.png'); ok('page: four buttons in the phone bar, the rest under More', g.locator('nav a:visible, nav button:visible').all_inner_texts() == ['Jobs', 'Quotes', 'Calendar', 'More'] and g.locator('.go-row button').count() == 3 and not g.locator('#acct').is_visible(), g.locator('nav a:visible, nav button:visible').all_inner_texts()); g.click('.go-row [data-id=hours]'); ok('page: and goes there', g.evaluate('location.hash') == '#hours')
        g.set_viewport_size({'width': 320, 'height': 640}); [(go(k), W.append(wide())) for k in ['jobs', 'calendar', 'hours', 'quotes', 'equipment', 'people', 'set-calendar', 'set-connections', 'set-signins', 'set-types', 'set-alerts', 'owed', 'job-j1']]; go('people'); g.wait_for_timeout(500); g.screenshot(path=f'{SHOTS}/settings320.png'); g.set_viewport_size({'width': 1200, 'height': 900}); go('jobs'); g.wait_for_timeout(700); g.screenshot(path=f'{SHOTS}/desk.png'); ok('page: the menu moves into the header on a wide screen', g.locator('header nav a:visible').count() == 4 and g.locator('#acct').is_visible() and not g.locator('nav .p').is_visible()); W.append(wide()); g.set_viewport_size({'width': 375, 'height': 760}); go('job-j1')
        g.click('[data-tab=files]'); g.wait_for_selector('text=Customer links'); g.set_viewport_size({'width': 375, 'height': 1500}); go('set-import')
        ok('disconnecting QuickBooks tells Intuit', boss('qb_off')[0] == 200 and TOK[1] == 1)
        boss('claude_key', {'key': ''}); go('set-connections'); g.reload(); g.wait_for_selector('.conn >> text=Not connected'); g.locator('section', has=g.locator('.conns')).screenshot(path=f'{SHOTS}/connoff.png')
        ok('page: fits a phone', set(W) == {0}, W); ok('page: no errors', errs == [], errs); print('screens in', SHOTS)
finally: php.terminate()
