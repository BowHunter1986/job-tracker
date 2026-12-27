"""Runs the real server against a stand-in for Dropbox. Checks sign-in, project separation, hidden money, and documents."""
import http.server, json, os, re, socketserver, subprocess, tempfile, threading, time, urllib.request, urllib.error, urllib.parse, http.cookiejar
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AI, QB = [], []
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
        if self.path.startswith('/qb/v3/'): self.path = self.path[3:]; return self.qb({})
        self.out(200, b'FILE:' + self.path.encode(), 'text/plain')
    def qb(self, b):
        assert self.headers['Authorization'] == 'Bearer QA'; u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query); k = u.path.split('/')[4:]; QB.append((k, q, b))
        if k[0] == 'query':
            if ' Item ' in q['query'][0]: return self.out(200, {'QueryResponse': {'Item': [{'Id': '7', 'Name': 'Concrete', 'Type': 'Service'}, {'Id': '8', 'Name': 'Cat', 'Type': 'Category'}]}})
            return self.out(200, {'QueryResponse': {}})
        if k[0] == 'companyinfo': return self.out(200, {'CompanyInfo': {'CompanyName': 'Test & Co'}})
        t = k[0].capitalize(); self.out(200, {t: {'Id': {'customer': '55', 'estimate': '900', 'invoice': '901'}[k[0]], 'SyncToken': '0'}})
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get('Content-Length', 0))); k = self.path
        if k == '/qb/token': return self.out(200, {'access_token': 'QA', 'refresh_token': 'QR', 'expires_in': 3600})
        if k.startswith('/v3/') or k.startswith('/qb/v3/'): self.path = k.replace('/qb', '', 1) if k.startswith('/qb') else k; return self.qb(json.loads(body or '{}'))
        if k == '/claude':
            m = json.loads(body)
            if self.headers['x-api-key'] == 'sk-ant-bad': return self.out(401, {'error': {'message': 'invalid'}})
            if 'system' not in m: return self.out(200, {'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': 'OK'}]})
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
        if k == 'files/upload': return self.out(200, pub(add(a['path'], 'file', body)))
        if k == 'files/get_thumbnail_v2': return self.out(200, b'\xff\xd8\xff', 'image/jpeg')
        self.out(400, {'error_summary': 'unknown ' + k})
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
php = subprocess.Popen(['php', '-S', f'127.0.0.1:{PP}', '-t', ROOT], env={**os.environ, 'JT_PRIVATE': tmp, 'JT_DROPBOX': f'http://127.0.0.1:{DP}', 'JT_CLAUDE': f'http://127.0.0.1:{DP}/claude', 'JT_QB': f'http://127.0.0.1:{DP}/qb', 'PHP_CLI_SERVER_WORKERS': '4'}, stderr=open(tmp + '/log', 'w'))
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
    b = boss('user_save', {'id': cid, 'name': 'crew', 'email': 'crew@x.co', 'on': False, 'jobs': []}); ok('turning off a sign-in ends it', crew('pull')[0] == 401 and C()('login', {'email': 'crew@x.co', 'password': PW})[0] == 403)
    bk = [e for e in BOX.values() if 'backups' in e['path_lower'] and e['.tag'] == 'file']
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
    lim = C(); codes = [lim('login', {'email': 'boss@x.co', 'password': 'nope'})[0] for _ in range(10)]; ok('password guessing is stopped', codes[-1] == 429)
    import glob, sqlite3; f = glob.glob(tmp + '/backups/*.sqlite')[0]; raw = sqlite3.connect(f); ok('daily backup holds no sign-ins or keys', raw.execute('select count(*) from docs').fetchone()[0] > 0 and raw.execute("select count(*) from sessions").fetchone()[0] == 0 and raw.execute("select count(*) from users where hash is not null").fetchone()[0] == 0 and raw.execute("select count(*) from settings where k like 'dbx_%' or k like 'qb_%' or k like 'ai_%'").fetchone()[0] == 0)
    with sync_playwright() as p:                   # the real page, on a phone-sized screen
        br = p.chromium.launch(); g = br.new_context(viewport={'width': 375, 'height': 760}).new_page(); errs = []; g.on('pageerror', lambda e: errs.append(str(e)))
        g.route('**/*', lambda r: r.continue_() if '127.0.0.1' in r.request.url else r.abort())
        g.goto(BASE + 'index.html'); g.wait_for_selector('#a-email'); g.wait_for_timeout(600); g.screenshot(path=f'{SHOTS}/login.png'); g.fill('#a-email', 'lead@x.co'); g.fill('#a-password', PW); g.click('#auth button'); g.wait_for_selector('.job'); ok('page: sign in and see one project', g.locator('.job').count() == 1)
        g.click('.job'); g.click('[data-tab=files]'); g.wait_for_selector('text=dropped.pdf', timeout=8000)
        g.locator('main [data-act=cost]').first.click(); g.fill('#f-amount', '55.10'); g.set_input_files('#f-file', {'name': 'receipt.jpg', 'mimeType': 'image/jpeg', 'buffer': b'abc'}); g.click('#fsave'); g.wait_for_selector('#dlg', state='hidden'); g.click('[data-tab=money]'); g.wait_for_selector('main >> text=Receipt', timeout=8000)
        ok('page: a cost with a receipt photo', any(e['path_lower'].endswith('07 receipts/receipt.jpg') for e in BOX.values()))
        wide = lambda: g.evaluate('document.documentElement.scrollWidth-innerWidth'); shot = lambda n: (g.wait_for_timeout(250), g.screenshot(path=f'{SHOTS}/{n}.png')); W = []
        for t in ['over', 'list', 'time', 'money', 'files']: g.click(f'[data-tab={t}]'); g.wait_for_timeout(400); W.append(wide()); shot(t)
        ok('page: Claude result shows as text, with a drawing', g.locator('.plan').count() == 1 and g.locator('.plan >> text=36 ft').count() >= 1)
        g.click('[data-act=quoteFrom]'); g.fill('[data-q=price]', '10'); g.fill('#f-customer', 'Pat'); ok('page: quote adds up', '$7,200' in g.inner_text('#qtot')); shot('quoteform'); g.click('#fsave'); g.wait_for_selector('.sheet'); ok('page: names in quotes are never code', g.locator('.sheet b >> text=Flatwork').count() == 0 and '<b>Flatwork</b>' in g.inner_text('.sheet')); W.append(wide()); shot('quote')
        g.click('nav a[href="#quotes"]'); W.append(wide()); shot('quotes'); g.click('[data-act=calc]'); g.fill('#f-l', '36'); g.fill('#f-w', '20'); g.fill('#f-t', '5'); ok('page: calculator', '12.25 yards to order (11.11 exact, 720 sq ft)' in g.inner_text('#cout'), g.inner_text('#cout')); shot('calc'); g.click('[data-act=close]')
        g.click('nav [data-act=add]'); shot('add'); g.click('.grid2 [data-act=log]'); ok('page: Add opens hours', g.locator('.who').count() == 2); g.select_option('#f-jobId', 'j1')
        g.context.set_offline(True); g.locator('.who input').first.fill('6'); g.click('#fsave'); g.wait_for_selector('text=saved on this phone', timeout=8000); g.click('nav a[href="#hours"]'); g.wait_for_selector('main >> text=6 h', timeout=5000); ok('page: hours saved with no signal', True); W.append(wide()); shot('offline')
        g.context.set_offline(False); g.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); g.wait_for_timeout(1500); ok('page: they send once the signal is back', [h['data']['hours'] for h in boss('pull')[1]['docs']['hours'] if h['data']['hours'] == 6] == [6] and g.inner_text('#note') == '')
        g.click('nav a[href="#jobs"]'); shot('jobs'); g.click('#look'); ok('page: dark mode stays on', g.evaluate('document.documentElement.dataset.theme') == 'dark'); shot('darkjobs'); g.click('.job'); g.click('[data-tab=over]'); shot('darkover'); g.reload(); g.wait_for_selector('.big'); ok('page: dark after reopening', g.evaluate('getComputedStyle(document.body).backgroundColor') == 'rgb(20, 20, 20)'); g.click('nav a[href="#people"]'); g.click('[data-act=look][data-id=light]'); shot('more'); g.click('nav a[href="#jobs"]'); g.set_viewport_size({'width': 1200, 'height': 800}); shot('desktop'); g.set_viewport_size({'width': 375, 'height': 760})
        import sqlite3; z = sqlite3.connect(tmp + '/tracker.sqlite'); z.execute('DELETE FROM fails'); z.commit(); z.close()
        g = br.new_context(viewport={'width': 375, 'height': 1500}).new_page(); g.on('pageerror', lambda e: errs.append(str(e)))
        g.goto(BASE + 'index.html'); g.wait_for_selector('#a-email'); g.fill('#a-email', 'Boss@x.co'); g.fill('#a-password', PW); g.click('#auth button'); g.wait_for_selector('.job'); g.click('nav a[href="#people"]')
        g.wait_for_function("document.querySelectorAll('.conn.ok').length===3", timeout=8000); ok('page: new connections test themselves and turn green', True); W.append(wide())
        boss('claude_key', {'key': 'sk-ant-bad'}); g.click('[data-conn=claude] [data-act=testLink]'); g.wait_for_selector('.conn.no >> text=did not accept the key'); ok('page: Test shows a problem in red', g.locator('.conn.ok').count() == 2)
        g.locator('.conns').scroll_into_view_if_needed(); g.wait_for_timeout(300); g.locator('section', has=g.locator('.conns')).screenshot(path=f'{SHOTS}/conn.png'); g.click('#look'); g.wait_for_timeout(200); g.locator('section', has=g.locator('.conns')).screenshot(path=f'{SHOTS}/conndark.png')
        g.click('nav a[href="#equipment"]'); g.wait_for_selector('.mach'); ok('page: job hours count toward service', 'About 103 hours' in g.inner_text('.mach') and 'Service due' in g.inner_text('.mach') and g.inner_text('nav .cnt') == '1', g.inner_text('.mach')); W.append(wide()); g.set_viewport_size({'width': 375, 'height': 760}); g.screenshot(path=f'{SHOTS}/gear.png')
        g.click('.mach'); g.click('.acts [data-act=service]'); g.fill('#f-note', 'Changed oil <b>15W-40</b>'); g.fill('#f-meter', '103'); g.fill('#f-cost', '88.5'); g.fill('#f-nextMeter', '353'); g.screenshot(path=f'{SHOTS}/service.png'); g.click('#fsave'); g.wait_for_selector('main >> text=250 left'); ok('page: logging service clears the warning', g.locator('nav .cnt').count() == 0 and '$163.50 spent' in g.inner_text('main') and '<b>15W-40</b>' in g.inner_text('main')); W.append(wide()); g.screenshot(path=f'{SHOTS}/machine.png', full_page=True)
        g.set_viewport_size({'width': 320, 'height': 700}); W.append(wide()); g.screenshot(path=f'{SHOTS}/small.png'); g.set_viewport_size({'width': 375, 'height': 1500}); g.click('nav a[href="#people"]')
        g.click('[data-act=importCsv]'); f1 = {'name': 'list.csv', 'mimeType': 'text/csv', 'buffer': 'Machine,Serial Number,unit,Cost per hour,Description\r\nLoader,SN1,hours,,"Big, ""red"" one"\r\nDump truck,VIN9,miles,"$1,020.50",\r\nBad one,,furlongs,,\r\n'.encode()}
        g.set_input_files('#f-csv', f1); g.wait_for_selector('#iout >> text=1 new'); t1 = g.inner_text('#iout'); ok('page: import says what it will do', '1 already here, will be updated' in t1 and 'Row 4: unit needs' in t1, t1); W.append(wide()); g.set_viewport_size({'width': 375, 'height': 760}); g.screenshot(path=f'{SHOTS}/import.png'); g.click('#fsave'); g.wait_for_selector('text=Imported 2')
        m2 = {d['data']['name']: d['data'] for d in boss('pull')[1]['docs']['machines']}; ok('page: import adds and updates', m2['Dump truck']['rate'] == 1020.5 and m2['Loader']['serial'] == 'SN1' and m2['Loader']['details'] == 'Big, "red" one' and m2['Loader']['rate'] == 30, m2)
        g.set_viewport_size({'width': 375, 'height': 1500})
        with g.expect_download() as dd: g.click('[data-act=csv][data-id=machines]')
        g.wait_for_timeout(300); g.click('[data-act=importCsv]'); g.set_input_files('#f-csv', {'name': 'x.csv', 'mimeType': 'text/csv', 'buffer': open(dd.value.path(), 'rb').read()}); g.wait_for_selector('#iout >> text=2 already here and the same'); ok('page: an export comes back in with no changes', 'new' not in g.inner_text('#iout')); g.click('[data-act=close]')
        g.click('nav a[href="#jobs"]'); g.click('.job >> text=North slab'); g.set_viewport_size({'width': 375, 'height': 760}); g.click('main [data-act=send]'); g.wait_for_selector('#form >> text=Send to customer'); g.locator('#form input[name^="q-"]').last.check(); g.locator('#form input[name^="f-"]').first.check(); W.append(wide()); g.screenshot(path=f'{SHOTS}/send.png'); g.click('#fsave'); g.wait_for_selector('#form >> text=Send it'); g.screenshot(path=f'{SHOTS}/sendto.png'); msg = g.input_value('#f-msg'); ok('page: the message holds a customer link', '/share.html#' in msg, msg)
        c2 = br.new_context(viewport={'width': 375, 'height': 760}).new_page(); c2.on('pageerror', lambda e: errs.append(str(e))); c2.goto(msg.split(': ')[-1]); c2.wait_for_selector('h1 >> text=North slab'); ok('page: the customer sees the quote and photo, not code', '<b>Flatwork</b>' in c2.inner_text('main') and '$7,200.00' in c2.inner_text('main') and c2.locator('.pics img').count() == 1, c2.inner_text('main')); W.append(c2.evaluate('document.documentElement.scrollWidth-innerWidth')); c2.screenshot(path=f'{SHOTS}/customer.png', full_page=True)
        g.click('[data-act=close]'); g.click('[data-tab=files]'); g.wait_for_selector('text=Customer links'); g.set_viewport_size({'width': 375, 'height': 1500}); g.click('nav a[href="#people"]')
        boss('claude_key', {'key': ''}); g.reload(); g.wait_for_selector('.conn >> text=Not connected'); g.locator('section', has=g.locator('.conns')).screenshot(path=f'{SHOTS}/connoff.png')
        ok('page: fits a phone', set(W) == {0}, W); ok('page: no errors', errs == [], errs); print('screens in', SHOTS)
finally: php.terminate()
