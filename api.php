<?php
// Job tracker server. All saved data and keys live in a private folder OUTSIDE the
// website folder, so a push never replaces them and visitors can never download them.
declare(strict_types=1);
ini_set('display_errors', '0');
date_default_timezone_set('America/Los_Angeles');

const TYPES = ['bid' => '01 Bid', 'contract' => '02 Contract', 'plans' => '03 Plans and Permits', 'photos' => '04 Photos', 'changes' => '05 Change Orders', 'invoices' => '06 Invoices', 'receipts' => '07 Receipts'];
const OPEN_TYPES = ['plans', 'photos'];          // what people without money access may see
const MAX_FILE = 524288000;                      // 500 MB
const MAX_CHUNK = 5242880;
const SCHEMA = [                                 // s = text, n = number or blank, b = yes/no, e = estimate list
  'jobs' => ['name' => 's', 'client' => 's', 'phone' => 's', 'address' => 's', 'status' => 's', 'start' => 's', 'end' => 's', 'price' => 'n', 'paid' => 'n', 'sqft' => 'n', 'est' => 'e', 'details' => 's', 'notes' => 's'],
  'people' => ['name' => 's', 'rate' => 'n', 'bill' => 'n', 'active' => 'b', 'order' => 'n'],
  'hours' => ['jobId' => 's', 'date' => 's', 'personId' => 's', 'name' => 's', 'rate' => 'n', 'bill' => 'n', 'hours' => 'n', 'note' => 's'],
  'machines' => ['name' => 's', 'rate' => 'n', 'bill' => 'n', 'active' => 'b', 'order' => 'n'],
  'equip' => ['jobId' => 's', 'date' => 's', 'personId' => 's', 'name' => 's', 'rate' => 'n', 'bill' => 'n', 'hours' => 'n', 'note' => 's'],
  'checks' => ['jobId' => 's', 'list' => 's', 'text' => 's', 'done' => 'b', 'doneBy' => 's', 'doneDate' => 's', 'order' => 'n'],
  'permits' => ['jobId' => 's', 'kind' => 's', 'number' => 's', 'agency' => 's', 'status' => 's', 'applied' => 's', 'expires' => 's', 'inspect' => 's', 'note' => 's', 'fileId' => 's'],
  'costs' => ['jobId' => 's', 'amount' => 'n', 'date' => 's', 'cat' => 's', 'vendor' => 's', 'note' => 's', 'billIn' => 'b', 'fileId' => 's'],
  'extras' => ['jobId' => 's', 'desc' => 's', 'amount' => 'n', 'date' => 's', 'status' => 's', 'how' => 's', 'okDate' => 's'],
];
const SHARED = ['people', 'machines'];           // lists not tied to one project
const CREW = ['hours', 'equip', 'checks'];       // what people without money access may add or change

class Stop extends Exception { public function __construct(public int $status, string $m) { parent::__construct($m); } }
function stop(int $s, string $m): never { throw new Stop($s, $m); }
function priv(): string { return getenv('JT_PRIVATE') ?: dirname(__DIR__) . '/private'; }
function q(string $sql, array $p = []): PDOStatement { $s = db()->prepare($sql); $s->execute($p); return $s; }
function one(string $sql, array $p = []): ?array { return q($sql, $p)->fetch() ?: null; }
function setting(string $k): ?string { return one('SELECT v FROM settings WHERE k=?', [$k])['v'] ?? null; }
function put(string $k, ?string $v): void { $v === null ? q('DELETE FROM settings WHERE k=?', [$k]) : q('INSERT INTO settings(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v', [$k, $v]); }
function bump(): void { put('rev', (string)((int)setting('rev') + 1)); }

function db(): PDO {
  static $db = null;
  if ($db) return $db;
  $dir = priv();
  if (!is_dir($dir) && !@mkdir($dir, 0700, true)) stop(503, 'Storage is not set up yet.');
  $old = umask(0077);
  $db = new PDO('sqlite:' . $dir . '/tracker.sqlite', null, null, [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION, PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC]);
  umask($old);
  $db->exec('PRAGMA busy_timeout=8000; PRAGMA foreign_keys=ON');
  if (!$db->query("SELECT 1 FROM sqlite_master WHERE name='settings'")->fetch()) $db->exec("
    PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, hash TEXT, admin INT NOT NULL DEFAULT 0, money INT NOT NULL DEFAULT 0, active INT NOT NULL DEFAULT 1);
    CREATE TABLE IF NOT EXISTS members(user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, job_id TEXT NOT NULL, PRIMARY KEY(user_id,job_id));
    CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, expires INT NOT NULL);
    CREATE TABLE IF NOT EXISTS invites(token TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, expires INT NOT NULL);
    CREATE TABLE IF NOT EXISTS fails(who TEXT NOT NULL, at INT NOT NULL);
    CREATE TABLE IF NOT EXISTS docs(coll TEXT NOT NULL, id TEXT NOT NULL, job_id TEXT, data TEXT NOT NULL, by_user TEXT, at INT, PRIMARY KEY(coll,id));
    CREATE TABLE IF NOT EXISTS folders(job_id TEXT PRIMARY KEY, folder_id TEXT UNIQUE NOT NULL, path TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS files(id TEXT PRIMARY KEY, job_id TEXT NOT NULL, type TEXT NOT NULL, name TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS uploads(id TEXT PRIMARY KEY, user_id TEXT NOT NULL, job_id TEXT NOT NULL, type TEXT NOT NULL, name TEXT NOT NULL, session TEXT NOT NULL, pos INT NOT NULL, size INT NOT NULL, at INT NOT NULL);
    CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT NOT NULL);");
  return $db;
}

// ---------- people and sessions
function https(): bool { return ($_SERVER['HTTPS'] ?? '') === 'on' || ($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '') === 'https'; }
function cookie_name(): string { return https() ? '__Host-jt' : 'jt'; }
function send_cookie(string $v, int $exp): void { setcookie(cookie_name(), $v, ['expires' => $exp, 'path' => '/', 'secure' => https(), 'httponly' => true, 'samesite' => 'Strict']); }
function me(): ?array {
  $t = $_COOKIE[cookie_name()] ?? '';
  return is_string($t) && $t !== '' ? one('SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=? AND s.expires>? AND u.active=1', [hash('sha256', $t), time()]) : null;
}
function need_user(): array { return me() ?? stop(401, 'Please sign in.'); }
function need_admin(): array { $u = need_user(); if (!$u['admin']) stop(403, 'Only an owner can do that.'); return $u; }
function money(array $u): bool { return $u['admin'] || $u['money']; }
function my_jobs(array $u): array { return array_column(q('SELECT job_id FROM members WHERE user_id=?', [$u['id']])->fetchAll(), 'job_id'); }
function can_job(array $u, string $job): bool { return $u['admin'] || one('SELECT 1 FROM members WHERE user_id=? AND job_id=?', [$u['id'], $job]); }
function need_job(array $u, string $job): array {
  $j = one("SELECT data FROM docs WHERE coll='jobs' AND id=?", [$job]);
  if (!$j || !can_job($u, $job)) stop(404, 'That project was not found.');
  return json_decode($j['data'], true);
}
function sign_in(string $uid): void {
  $t = bin2hex(random_bytes(32)); $exp = time() + 2592000;
  q('DELETE FROM sessions WHERE expires<?', [time()]);
  q('INSERT INTO sessions VALUES(?,?,?)', [hash('sha256', $t), $uid, $exp]);
  send_cookie($t, $exp);
}
function check_pw(string $p): string { if (strlen($p) < 10) stop(400, 'Use a password of at least 10 characters.'); if (strlen($p) > 72) stop(400, 'Use a password of 72 characters or fewer.'); return password_hash($p, PASSWORD_BCRYPT); }
function limit(array $who): void { q('DELETE FROM fails WHERE at<?', [time() - 900]); foreach ($who as $w => $max) if (one('SELECT count(*) n FROM fails WHERE who=?', [$w])['n'] >= $max) stop(429, 'Too many tries. Wait 15 minutes, then try again.'); }
function pub(array $u): array { return ['id' => $u['id'], 'name' => $u['name'], 'email' => $u['email'], 'admin' => (bool)$u['admin'], 'money' => money($u)]; }
function str(array $in, string $k, int $max = 200): string { $v = $in[$k] ?? ''; if (!is_string($v) || !mb_check_encoding($v, 'UTF-8') || mb_strlen($v) > $max) stop(400, 'Check what you entered.'); return trim($v); }
function email(array $in): string { $e = strtolower(str($in, 'email')); if (!filter_var($e, FILTER_VALIDATE_EMAIL)) stop(400, 'Enter a full email address.'); return $e; }
function rid(): string { return bin2hex(random_bytes(10)); }

// ---------- saved records
function clean(string $coll, array $d): array {
  $o = [];
  foreach ($d as $k => $v) {
    $t = SCHEMA[$coll][$k] ?? null;
    if (!$t) continue;
    if ($t === 's') { if (!is_string($v ?? '') || mb_strlen($v ?? '') > 5000) stop(400, "Check $k."); $o[$k] = $v ?? ''; }
    elseif ($t === 'n') { if ($v !== null && !is_int($v) && !is_float($v)) stop(400, "Check $k."); $o[$k] = $v; }
    elseif ($t === 'b') $o[$k] = (bool)$v;
    else { if (!is_array($v) || count($v) > 30) stop(400, 'Check the estimate.'); $e = []; foreach ($v as $c => $n) if (preg_match('/^(labor|equip|\d{4})$/', (string)$c) && ($n === null || is_int($n) || is_float($n))) $e[$c] = $n; $o[$k] = (object)$e; }
  }
  return $o;
}
function hide(string $coll, array $d): array {   // for people without money access
  if ($coll === 'jobs') unset($d['price'], $d['paid'], $d['est'], $d['notes']); else unset($d['rate'], $d['bill']);
  return $d;
}
function write(array $u, array $in): void {
  $coll = str($in, 'coll'); $id = str($in, 'id', 60); $op = str($in, 'op');
  if (!isset(SCHEMA[$coll]) || !preg_match('/^[\w-]{1,60}$/', $id) || !in_array($op, ['set', 'update', 'delete'], true)) stop(400, 'That could not be saved.');
  $row = one('SELECT * FROM docs WHERE coll=? AND id=?', [$coll, $id]);
  $old = $row ? json_decode($row['data'], true) : null;
  if ($op === 'update' && !$old) stop(404, 'That entry was deleted by someone else.');
  if ($op === 'delete' && !$old) return;
  $new = $op === 'delete' ? $old : array_merge($op === 'update' ? $old : [], clean($coll, is_array($in['data'] ?? null) ? $in['data'] : []));
  if (!$u['admin']) {
    if (in_array($coll, SHARED, true)) stop(403, 'Only an owner can change that list.');
    if ($coll === 'jobs') { if ($op !== 'update' || !money($u) || !can_job($u, $id)) stop(403, 'Only an owner can do that.'); }
    else {
      if (!money($u) && !in_array($coll, CREW, true)) stop(403, 'You do not have access to that.');
      foreach ([$old['jobId'] ?? null, $new['jobId'] ?? null] as $j) if ($j !== null && !can_job($u, $j)) stop(403, 'You are not on that project.');
    }
  }
  if ($op !== 'delete') {
    if ($coll === 'jobs' || in_array($coll, SHARED, true)) { if (trim($new['name'] ?? '') === '') stop(400, 'Enter a name.'); }
    elseif (!one("SELECT 1 FROM docs WHERE coll='jobs' AND id=?", [$new['jobId'] ?? ''])) stop(400, 'Pick a job.');
    if ($coll === 'checks') {
      if (trim($new['text'] ?? '') === '') stop(400, 'Enter the checklist item.');
      $new['doneBy'] = empty($new['done']) ? '' : (empty($old['done']) ? $u['name'] : $old['doneBy']);
    }
    if ($coll === 'hours' || $coll === 'equip') {
      if (!($new['hours'] > 0 && $new['hours'] <= 1000)) stop(400, 'Check the hours.');
      $from = $coll === 'hours' ? 'people' : 'machines';
      if (!money($u)) {                            // the server fills in the cost; it is never shown to them
        $p = one('SELECT data FROM docs WHERE coll=? AND id=?', [$from, $new['personId'] ?? '']);
        if ($old) { $new['rate'] = $old['rate'] ?? null; $new['bill'] = $old['bill'] ?? null; $new['name'] = $old['name']; $new['personId'] = $old['personId']; }
        elseif (!$p) stop(400, 'Pick from the list.');
        else { $p = json_decode($p['data'], true); $new['rate'] = $p['rate'] ?? null; $new['bill'] = $p['bill'] ?? null; $new['name'] = $p['name']; }
      }
    }
    q('INSERT INTO docs VALUES(?,?,?,?,?,?) ON CONFLICT(coll,id) DO UPDATE SET job_id=excluded.job_id,data=excluded.data,by_user=excluded.by_user,at=excluded.at',
      [$coll, $id, $coll === 'jobs' ? $id : ($new['jobId'] ?? null), json_encode($new, JSON_THROW_ON_ERROR | JSON_UNESCAPED_UNICODE), $u['id'], time()]);
  } else {
    q('DELETE FROM docs WHERE coll=? AND id=?', [$coll, $id]);
    if ($coll === 'jobs') q('DELETE FROM docs WHERE job_id=?', [$id]);   // files stay in Dropbox
  }
  bump();
}
function pull(array $u): array {
  $out = array_fill_keys(array_keys(SCHEMA), []); $mine = $u['admin'] ? null : array_flip(my_jobs($u));
  foreach (q('SELECT coll,id,job_id,data FROM docs') as $r) {
    if ($mine !== null && !in_array($r['coll'], SHARED, true) && !isset($mine[$r['job_id']])) continue;
    if (!money($u) && in_array($r['coll'], ['costs', 'extras'], true)) continue;
    $d = json_decode($r['data'], true);
    $out[$r['coll']][] = ['id' => $r['id'], 'data' => (object)(money($u) ? $d : hide($r['coll'], $d))];
  }
  return $out;
}

// ---------- Dropbox
function http(string $url, array $headers, ?string $body): array {
  $c = curl_init($url); $h = [];
  curl_setopt_array($c, [CURLOPT_POST => true, CURLOPT_POSTFIELDS => $body ?? '', CURLOPT_HTTPHEADER => $headers, CURLOPT_RETURNTRANSFER => true, CURLOPT_CONNECTTIMEOUT => 10, CURLOPT_TIMEOUT => 90]);
  $r = curl_exec($c); $s = (int)curl_getinfo($c, CURLINFO_HTTP_CODE);
  if ($r === false) stop(502, 'Dropbox did not answer. Try again in a minute.');
  return [$s, (string)$r];
}
function dbx_url(string $k): string { $b = getenv('JT_DROPBOX'); return $b ? "$b/$k" : ['api' => 'https://api.dropboxapi.com/2', 'content' => 'https://content.dropboxapi.com/2', 'token' => 'https://api.dropboxapi.com/oauth2/token'][$k]; }
function dbx_token(bool $fresh = false): string {
  $r = setting('dbx_refresh') ?? stop(409, 'Dropbox is not connected yet.');
  if (!$fresh && (int)setting('dbx_exp') > time() + 120) return (string)setting('dbx_access');
  [$s, $b] = http(dbx_url('token'), ['Content-Type: application/x-www-form-urlencoded'], http_build_query(['grant_type' => 'refresh_token', 'refresh_token' => $r, 'client_id' => setting('dbx_key')]));
  $j = json_decode($b, true);
  if ($s !== 200) stop(502, 'Dropbox needs to be connected again. An owner can do that on the People page.');
  put('dbx_access', $j['access_token']); put('dbx_exp', (string)(time() + (int)$j['expires_in']));
  return $j['access_token'];
}
// Returns the answer, or the error text when $soft is on.
function dbx(string $call, ?array $arg, ?string $bytes = null, bool $soft = false): array|string {
  $json = json_encode($arg, JSON_THROW_ON_ERROR);   // plain ASCII, as the header form needs
  for ($i = 0; $i < 3; $i++) {
    $h = ['Authorization: Bearer ' . dbx_token($i > 0 && ($s ?? 0) === 401)];
    if ($bytes === null) { $h[] = 'Content-Type: application/json'; [$s, $b] = http(dbx_url('api') . "/$call", $h, $json); }
    else { $h[] = 'Content-Type: application/octet-stream'; $h[] = "Dropbox-API-Arg: $json"; [$s, $b] = http(dbx_url('content') . "/$call", $h, $bytes); }
    if ($s === 429 || $s >= 500) { sleep(1); continue; }
    if ($s !== 401) break;
  }
  if ($s === 200) return $call === 'files/get_thumbnail_v2' ? ['bytes' => $b] : (json_decode($b, true) ?? []);
  $e = json_decode($b, true)['error_summary'] ?? "error $s";
  if ($soft) return $e;
  error_log("job tracker: dropbox $call: $e");
  stop(502, 'Dropbox could not do that. Try again in a minute.');
}
function safe_name(string $n): string { $n = trim(preg_replace('/[\/\\\\<>:"|?*\x00-\x1f]+/u', ' ', $n) ?? '', " .\t"); $n = preg_replace('/\s+/u', ' ', $n); return mb_substr($n, 0, 150) ?: 'Untitled'; }
function root(): string { return rtrim((string)setting('dbx_root'), '/'); }
// Makes the project folder with one folder per document type, once, and remembers it by Dropbox id.
function folder(string $job, array $data): array {
  if ($f = one('SELECT * FROM folders WHERE job_id=?', [$job])) {
    $m = dbx('files/get_metadata', ['path' => $f['folder_id']], null, true);
    if (is_array($m)) {
      if ($m['path_lower'] !== $f['path']) q('UPDATE folders SET path=? WHERE job_id=?', [$m['path_lower'], $job]);
      return ['folder_id' => $f['folder_id'], 'path' => $m['path_lower']];
    }
    if (!str_contains($m, 'not_found')) stop(502, 'Dropbox could not open the project folder. Try again in a minute.');
    q('DELETE FROM folders WHERE job_id=?', [$job]);
  }
  $start = preg_match('/^\d{4}-\d\d/', $data['start'] ?? '') ? substr($data['start'], 0, 7) : date('Y-m');
  $path = root() . '/' . $start . ' ' . safe_name($data['name']);
  $m = dbx('files/create_folder_v2', ['path' => $path], null, true);
  if (is_array($m)) $m = $m['metadata'];
  elseif (str_contains($m, 'conflict')) {          // same name exists: use it only if no other project does
    $m = dbx('files/get_metadata', ['path' => $path]);
    if (($m['.tag'] ?? '') !== 'folder' || one('SELECT 1 FROM folders WHERE folder_id=?', [$m['id']])) $m = dbx('files/create_folder_v2', ['path' => $path, 'autorename' => true])['metadata'];
  } else stop(502, 'Dropbox could not make the project folder.');
  q('INSERT INTO folders VALUES(?,?,?)', [$job, $m['id'], $m['path_lower']]);
  foreach (TYPES as $t) { $r = dbx('files/create_folder_v2', ['path' => $m['id'] . '/' . $t], null, true); if (is_string($r) && !str_contains($r, 'conflict')) error_log("job tracker: folder $t: $r"); }
  return ['folder_id' => $m['id'], 'path' => $m['path_lower']];
}
function type_of(string $path, string $folder): ?string {   // null = not inside this project
  if (!str_starts_with($path, $folder . '/')) return null;
  $first = explode('/', substr($path, strlen($folder) + 1));
  return count($first) > 1 ? (array_search($first[0], array_map('strtolower', TYPES), true) ?: 'other') : 'other';
}
function can_type(array $u, string $t): bool { return money($u) || in_array($t, OPEN_TYPES, true); }
function files(array $u, string $job): array {
  $f = folder($job, need_job($u, $job)); $all = [];
  $r = dbx('files/list_folder', ['path' => $f['folder_id'], 'recursive' => true, 'limit' => 1000]);
  for ($i = 0; $i < 10; $i++) {
    foreach ($r['entries'] as $e) if ($e['.tag'] === 'file' && ($t = type_of($e['path_lower'], $f['path']))) $all[] = ['id' => $e['id'], 'name' => $e['name'], 'type' => $t, 'size' => $e['size'], 'at' => $e['server_modified']];
    if (!$r['has_more']) break;
    $r = dbx('files/list_folder/continue', ['cursor' => $r['cursor']]);
  }
  db()->beginTransaction();
  q('DELETE FROM files WHERE job_id=?', [$job]);
  foreach ($all as $e) q('INSERT OR REPLACE INTO files VALUES(?,?,?,?)', [$e['id'], $job, $e['type'], $e['name']]);
  db()->commit();
  return array_values(array_filter($all, fn($e) => can_type($u, $e['type'])));
}
function need_file(array $u, string $id): array {
  $f = one('SELECT f.*, d.path FROM files f JOIN folders d ON d.job_id=f.job_id WHERE f.id=?', [$id]);
  if (!$f || !can_job($u, $f['job_id']) || !can_type($u, $f['type'])) stop(404, 'That file was not found.');
  return $f;
}
// One copy a day, kept 14 days here and also sent to Dropbox without sign-ins or keys.
function backup(): void {
  if (setting('backup') === date('Y-m-d')) return;
  put('backup', date('Y-m-d'));
  $dir = priv() . '/backups'; @mkdir($dir, 0700, true); $f = $dir . '/' . date('Y-m-d') . '.sqlite'; @unlink($f);
  db()->exec('VACUUM INTO ' . db()->quote($f)); chmod($f, 0600);
  $b = new PDO("sqlite:$f"); $b->exec("DELETE FROM sessions; DELETE FROM invites; DELETE FROM fails; DELETE FROM uploads; DELETE FROM settings WHERE k LIKE 'dbx_%'; UPDATE users SET hash=NULL; VACUUM"); $b = null;
  foreach (array_slice(array_reverse(glob("$dir/*.sqlite")), 14) as $x) unlink($x);
  if (setting('dbx_refresh')) dbx('files/upload', ['path' => root() . '/_Job Tracker Backups/' . basename($f), 'mode' => 'overwrite', 'mute' => true], (string)file_get_contents($f), true);
}

// ---------- requests
function run(string $a, array $in): mixed {
  switch ($a) {
    case 'state':
      $u = me();
      return ['user' => $u ? pub($u) : null, 'setup' => !one('SELECT 1 FROM users'), 'dropbox' => (bool)setting('dbx_refresh')];
    case 'setup':                                  // first owner only, with the one-time code from the private folder
      $ip = 'setup'; limit([$ip => 10]);
      $code = trim((string)@file_get_contents(priv() . '/setup-code.txt'));
      if (one('SELECT 1 FROM users') || strlen($code) < 20 || !hash_equals($code, str($in, 'code'))) { q('INSERT INTO fails VALUES(?,?)', [$ip, time()]); stop(403, 'This setup link does not work.'); }
      $id = rid(); $name = str($in, 'name') ?: stop(400, 'Enter your name.');
      q('INSERT INTO users VALUES(?,?,?,?,1,1,1)', [$id, email($in), $name, check_pw(is_string($in['password'] ?? null) ? $in['password'] : '')]);
      $seed = json_decode((string)@file_get_contents(priv() . '/import.json'), true);
      foreach (is_array($seed) ? $seed : [] as $d) if (isset(SCHEMA[$d['coll']])) q('INSERT OR IGNORE INTO docs VALUES(?,?,?,?,?,?)', [$d['coll'], $d['id'], $d['coll'] === 'jobs' ? $d['id'] : ($d['data']['jobId'] ?? null), json_encode(clean($d['coll'], $d['data']), JSON_UNESCAPED_UNICODE), $id, time()]);
      @unlink(priv() . '/setup-code.txt'); @unlink(priv() . '/import.json');
      bump(); sign_in($id); return ['ok' => true];
    case 'login':
      $e = email($in); $ip = 'ip ' . ($_SERVER['REMOTE_ADDR'] ?? ''); limit([$ip => 20, "email $e" => 8]);
      $u = one('SELECT * FROM users WHERE email=? AND active=1', [$e]);
      $ok = password_verify(is_string($in['password'] ?? null) ? $in['password'] : '', $u['hash'] ?? '$2y$10$usesomesillystringfore7hnbRJHxXVLeakoG8K30oukPsA.ztMG');
      if (!$u || !$u['hash'] || !$ok) { foreach ([$ip, "email $e"] as $w) q('INSERT INTO fails VALUES(?,?)', [$w, time()]); stop(403, 'That email and password do not match.'); }
      q('DELETE FROM fails WHERE who=?', ["email $e"]); sign_in($u['id']); return ['ok' => true];
    case 'logout':
      q('DELETE FROM sessions WHERE token=?', [hash('sha256', (string)($_COOKIE[cookie_name()] ?? ''))]); send_cookie('', 1); return ['ok' => true];
    case 'accept':                                 // choose a password from a one-time link
      limit(['invite' => 60]);
      $t = one('SELECT * FROM invites WHERE token=? AND expires>?', [hash('sha256', str($in, 'token')), time()]);
      if (!$t) { q('INSERT INTO fails VALUES(?,?)', ['invite', time()]); stop(403, 'This link has expired or was already used. Ask for a new one.'); }
      $h = check_pw(is_string($in['password'] ?? null) ? $in['password'] : '');
      q('UPDATE users SET hash=? WHERE id=?', [$h, $t['user_id']]); q('DELETE FROM invites WHERE user_id=?', [$t['user_id']]); q('DELETE FROM sessions WHERE user_id=?', [$t['user_id']]);
      if (!one('SELECT 1 FROM users WHERE id=? AND active=1', [$t['user_id']])) stop(403, 'This sign-in is turned off.');
      sign_in($t['user_id']); return ['ok' => true];

    case 'pull':
      $u = need_user(); $rev = setting('rev') ?? '0';
      try { backup(); } catch (Throwable $e) { error_log('job tracker: backup: ' . $e->getMessage()); }
      return ($in['since'] ?? null) === $rev ? ['rev' => $rev] : ['rev' => $rev, 'user' => pub($u), 'docs' => pull($u)];
    case 'write':
      $u = need_user(); db()->beginTransaction();
      try { write($u, $in); db()->commit(); } catch (Throwable $e) { db()->rollBack(); throw $e; }
      return ['ok' => true];

    case 'users':
      need_admin();
      return array_map(fn($u) => pub($u) + ['on' => (bool)$u['active'], 'ready' => $u['hash'] !== null, 'seesMoney' => (bool)$u['money'], 'jobs' => my_jobs($u)], q('SELECT * FROM users ORDER BY name')->fetchAll());
    case 'user_save':
      $me = need_admin(); $id = str($in, 'id'); $name = str($in, 'name') ?: stop(400, 'Enter a name.'); $e = email($in);
      $admin = !empty($in['admin']) ? 1 : 0; $on = !empty($in['on']) ? 1 : 0;
      if ($id === $me['id'] && (!$admin || !$on)) stop(400, 'You cannot remove your own owner access.');
      if (one('SELECT 1 FROM users WHERE email=? AND id<>?', [$e, $id])) stop(400, 'Someone already uses that email.');
      db()->beginTransaction();
      if ($id === '') { $id = rid(); q('INSERT INTO users VALUES(?,?,?,NULL,?,?,?)', [$id, $e, $name, $admin, !empty($in['money']) ? 1 : 0, $on]); }
      elseif (!q('UPDATE users SET email=?,name=?,admin=?,money=?,active=? WHERE id=?', [$e, $name, $admin, !empty($in['money']) ? 1 : 0, $on, $id])->rowCount()) { db()->rollBack(); stop(404, 'That person was not found.'); }
      q('DELETE FROM members WHERE user_id=?', [$id]);
      foreach (is_array($in['jobs'] ?? null) ? $in['jobs'] : [] as $j) if (is_string($j) && one("SELECT 1 FROM docs WHERE coll='jobs' AND id=?", [$j])) q('INSERT OR IGNORE INTO members VALUES(?,?)', [$id, $j]);
      if (!$on) { q('DELETE FROM sessions WHERE user_id=?', [$id]); q('DELETE FROM invites WHERE user_id=?', [$id]); }
      bump(); db()->commit(); return ['id' => $id];
    case 'invite':
      need_admin(); $u = one('SELECT * FROM users WHERE id=? AND active=1', [str($in, 'id')]) ?? stop(404, 'That person was not found.');
      $t = bin2hex(random_bytes(24)); q('DELETE FROM invites WHERE user_id=?', [$u['id']]); q('INSERT INTO invites VALUES(?,?,?)', [hash('sha256', $t), $u['id'], time() + 259200]);
      return ['token' => $t];

    case 'files': return files(need_user(), str($in, 'job'));
    case 'upload_start':
      $u = need_user(); $job = str($in, 'job'); need_job($u, $job); $t = str($in, 'type'); $size = $in['size'] ?? 0;
      if (!isset(TYPES[$t]) || !can_type($u, $t)) stop(403, 'You cannot add that kind of document.');
      if (!is_int($size) || $size < 1 || $size > MAX_FILE) stop(400, 'Files can be up to 500 MB, and not empty.');
      q('DELETE FROM uploads WHERE at<?', [time() - 86400]);
      $s = dbx('files/upload_session/start', ['close' => false], ''); $id = rid();
      q('INSERT INTO uploads VALUES(?,?,?,?,?,?,0,?,?)', [$id, $u['id'], $job, $t, safe_name(str($in, 'name', 400)), $s['session_id'], $size, time()]);
      return ['id' => $id, 'chunk' => 4194304];
    case 'upload_finish':
      $u = need_user(); $up = one('SELECT * FROM uploads WHERE id=? AND user_id=?', [str($in, 'id'), $u['id']]) ?? stop(404, 'That upload was not found.');
      $f = folder($up['job_id'], need_job($u, $up['job_id']));
      if (!can_type($u, $up['type'])) stop(403, 'You cannot add that kind of document.');
      if ($up['pos'] !== $up['size']) stop(400, 'The upload did not finish. Try again.');
      $m = dbx('files/upload_session/finish', ['cursor' => ['session_id' => $up['session'], 'offset' => $up['size']], 'commit' => ['path' => $f['folder_id'] . '/' . TYPES[$up['type']] . '/' . $up['name'], 'mode' => 'add', 'autorename' => true]], '');
      q('DELETE FROM uploads WHERE id=?', [$up['id']]); q('INSERT OR REPLACE INTO files VALUES(?,?,?,?)', [$m['id'], $up['job_id'], $up['type'], $m['name']]); return ['id' => $m['id']];
    case 'file_delete':
      $u = need_user(); if (!money($u)) stop(403, 'Only an owner or someone with money access can delete documents.');
      $f = need_file($u, str($in, 'id'));
      $m = dbx('files/get_metadata', ['path' => $f['id']]);
      if (type_of($m['path_lower'], $f['path']) === null) stop(404, 'That file is no longer in this project.');
      dbx('files/delete_v2', ['path' => $f['id']]); q('DELETE FROM files WHERE id=?', [$f['id']]); return ['ok' => true];

    case 'dropbox_start':                          // PKCE sign-in, so no app secret is ever stored
      need_admin(); $key = str($in, 'key') ?: (string)setting('dbx_key'); if (!preg_match('/^[a-z0-9]{10,30}$/', $key)) stop(400, 'Enter the Dropbox app key.');
      $rootp = str($in, 'root'); if ($rootp !== '' && !preg_match('~^/[^\\\\]+$~u', $rootp)) stop(400, 'The folder needs to start with /');
      $v = rtrim(strtr(base64_encode(random_bytes(48)), '+/', '-_'), '='); $st = bin2hex(random_bytes(16));
      put('dbx_pending', json_encode(['v' => $v, 'state' => $st, 'key' => $key, 'root' => rtrim($rootp, '/'), 'back' => str($in, 'back')]));
      return ['url' => 'https://www.dropbox.com/oauth2/authorize?' . http_build_query(['client_id' => $key, 'response_type' => 'code', 'redirect_uri' => str($in, 'back'), 'state' => $st, 'token_access_type' => 'offline', 'code_challenge_method' => 'S256', 'code_challenge' => rtrim(strtr(base64_encode(hash('sha256', $v, true)), '+/', '-_'), '=')])];
    case 'dropbox_finish':
      need_admin(); $p = json_decode((string)setting('dbx_pending'), true); put('dbx_pending', null);
      if (!$p || !hash_equals($p['state'], str($in, 'state'))) stop(403, 'That Dropbox sign-in expired. Start it again.');
      [$s, $b] = http(dbx_url('token'), ['Content-Type: application/x-www-form-urlencoded'], http_build_query(['grant_type' => 'authorization_code', 'code' => str($in, 'code', 500), 'client_id' => $p['key'], 'code_verifier' => $p['v'], 'redirect_uri' => $p['back']]));
      $j = json_decode($b, true); if ($s !== 200 || empty($j['refresh_token'])) stop(502, 'Dropbox did not accept that. Start it again.');
      if ($p['key'] !== setting('dbx_key') || $p['root'] !== root()) { q('DELETE FROM folders'); q('DELETE FROM files'); }
      foreach (['dbx_key' => $p['key'], 'dbx_root' => $p['root'], 'dbx_refresh' => $j['refresh_token'], 'dbx_access' => $j['access_token'], 'dbx_exp' => (string)(time() + (int)$j['expires_in'])] as $k => $v) put($k, $v);
      return ['ok' => true];
    case 'dropbox_info': need_admin(); return ['on' => (bool)setting('dbx_refresh'), 'key' => setting('dbx_key'), 'root' => (string)setting('dbx_root')];
    case 'dropbox_off': need_admin(); if (setting('dbx_refresh')) dbx('auth/token/revoke', null, null, true); foreach (['dbx_refresh', 'dbx_access', 'dbx_exp'] as $k) put($k, null); return ['ok' => true];
  }
  stop(404, 'Not found.');
}

header('Cache-Control: no-store'); header('X-Content-Type-Options: nosniff');
try {
  $a = is_string($_GET['a'] ?? null) ? $_GET['a'] : '';
  if ($_SERVER['REQUEST_METHOD'] === 'GET') {
    $u = need_user(); $f = need_file($u, is_string($_GET['id'] ?? null) ? $_GET['id'] : '');
    if ($a === 'thumb') {
      $t = dbx('files/get_thumbnail_v2', ['resource' => ['.tag' => 'path', 'path' => $f['id']], 'format' => 'jpeg', 'size' => 'w256h256', 'mode' => 'fitone_bestfit'], '', true);
      if (is_string($t)) stop(404, 'No preview.');
      header('Content-Type: image/jpeg'); header('Cache-Control: private, max-age=86400'); echo $t['bytes']; exit;
    }
    if ($a !== 'file') stop(404, 'Not found.');
    $l = dbx('files/get_temporary_link', ['path' => $f['id']]);
    if (($now = type_of($l['metadata']['path_lower'], $f['path'])) === null || !can_type($u, $now)) stop(404, 'That file is no longer in this project.');
    header('Referrer-Policy: no-referrer'); header('Location: ' . $l['link'], true, 302); exit;
  }
  // The custom header and same-site cookie stop other websites from acting as the person.
  if ($_SERVER['REQUEST_METHOD'] !== 'POST' || ($_SERVER['HTTP_X_JOB_TRACKER'] ?? '') !== '1') stop(400, 'Bad request.');
  if ($a === 'upload_chunk') {
    $u = need_user(); $b = (string)file_get_contents('php://input', false, null, 0, MAX_CHUNK + 1); $n = strlen($b);
    $up = one('SELECT * FROM uploads WHERE id=? AND user_id=?', [(string)($_GET['id'] ?? ''), $u['id']]) ?? stop(404, 'That upload was not found.');
    if ((int)($_GET['pos'] ?? -1) !== $up['pos']) $out = ['pos' => $up['pos']];
    else {
      if ($n < 1 || $n > MAX_CHUNK || $up['pos'] + $n > $up['size']) stop(400, 'The upload did not match the file.');
      dbx('files/upload_session/append_v2', ['cursor' => ['session_id' => $up['session'], 'offset' => $up['pos']], 'close' => false], $b);
      q('UPDATE uploads SET pos=pos+? WHERE id=?', [$n, $up['id']]); $out = ['pos' => $up['pos'] + $n];
    }
  } else {
    $in = json_decode((string)file_get_contents('php://input', false, null, 0, 300000), true);
    $out = run($a, is_array($in) ? $in : []);
  }
  header('Content-Type: application/json'); echo json_encode($out, JSON_THROW_ON_ERROR);
} catch (Stop $e) {
  http_response_code($e->status); header('Content-Type: application/json'); echo json_encode(['error' => $e->getMessage()]);
} catch (Throwable $e) {
  error_log('job tracker: ' . $e->getMessage() . ' line ' . $e->getLine());
  http_response_code(500); header('Content-Type: application/json'); echo json_encode(['error' => 'Something went wrong. Try again.']);
}
