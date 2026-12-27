// Used only on the website, not inside Claude: sign-in, saved data, sign-ins page and documents.
const COLLS = ['jobs', 'people', 'machines', 'hours', 'equip', 'costs', 'extras', 'checks', 'permits', 'quotes', 'prices', 'studies', 'service', 'logs', 'pours', 'tickets', 'events', 'payments', 'types'];
export const TYPES = [['photos', 'Project photos'], ['plans', 'Plans and permits'], ['bid', 'Bid'], ['contract', 'Contract'], ['changes', 'Change orders'], ['invoices', 'Invoices'], ['receipts', 'Receipts'], ['other', 'Other files in the folder']];
const OPEN = ['photos', 'plans'];

async function call(a, body = {}) {
  let r;
  try { r = await fetch('api.php?a=' + a, { method: 'POST', headers: { 'X-Job-Tracker': '1', 'Content-Type': body instanceof Blob ? 'application/octet-stream' : 'application/json' }, body: body instanceof Blob ? body : JSON.stringify(body) }); }
  catch { throw { code: 'unavailable', message: 'No connection. Check your signal and try again.' }; }
  let j; try { j = await r.json(); } catch { throw { code: 'unavailable', message: 'The website did not answer. Try again.' }; }
  if (r.ok) return j;
  if (r.status === 401 && a !== 'state') { try { localStorage.removeItem('jt-cache'); } catch { } location.reload(); }
  throw { code: 'refused', message: j.error || 'That did not work.' };
}

export async function connect(app) {
  const { $, esc, draw, toast } = app;
  for (const [rel, href] of [['manifest', 'manifest.json'], ['apple-touch-icon', 'icon-180.png']]) { const l = document.createElement('link'); l.rel = rel; l.href = href; document.head.append(l); }
  navigator.serviceWorker?.register('sw.js').catch(() => {});
  // The last copy stays on this phone so the app opens with no signal. Signing out clears it.
  const store = { get: k => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { } }, clear: () => { for (const k of ['jt-cache', 'jt-queue', 'jt-wx']) try { localStorage.removeItem(k); } catch { } } };
  const kept = store.get('jt-cache'); let st;
  try { st = await call('state'); } catch (x) { if (x.code !== 'unavailable' || !kept) throw x; st = { ...kept.st, user: kept.user }; }
  const form = (title, text, fields, button, submit) => new Promise(done => {
    $('nav').hidden = true; $('header').hidden = true;
    $('#view').innerHTML = `<form class="card" id="auth" style="max-width:460px;width:100%;margin:auto;display:grid;gap:14px"><img class="fl" src="${app.dark() ? 'logo-full-dark' : 'logo-full'}.webp" alt="" style="width:min(260px,80%);height:auto;margin:6px auto 10px"><h2>${title}</h2>${text ? `<p class="soft">${text}</p>` : ''}${fields.map(([id, label, type, auto]) => `<label>${label}<input id="a-${id}" name="${id}" type="${type}" autocomplete="${auto}" required></label>`).join('')}<p class="bad" id="aerr" role="alert"></p><button class="go">${button}</button></form>`;
    $('#auth').onsubmit = async e => {
      e.preventDefault(); const b = $('#auth button'); b.disabled = true; $('#aerr').textContent = '';
      try { await submit(Object.fromEntries(new FormData($('#auth')))); done(); } catch (x) { $('#aerr').textContent = x.message; b.disabled = false; }
    };
  });
  const same = v => { if (v.password !== v.again) throw { message: 'The two passwords are different.' }; };
  const secret = location.hash.match(/^#(setup|invite)-([a-f0-9]+)$/);
  const pw = [['password', 'New password, 8 or more characters', 'password', 'new-password'], ['again', 'Password again', 'password', 'new-password']];
  if (secret?.[1] === 'invite') {
    await form('Choose your password', 'You will use it with your email to sign in.', pw, 'Save and sign in', async v => { same(v); await call('accept', { token: secret[2], password: v.password }); });
    location.replace('./'); return new Promise(() => {});
  }
  if (!st.user) {
    if (st.setup && secret) { await form('Set up the job tracker', 'This makes you the owner. You can add other people next.', [['name', 'Your name', 'text', 'name'], ['email', 'Email', 'email', 'username'], ...pw], 'Create my sign-in', async v => { same(v); await call('setup', { ...v, code: secret[2] }); }); }
    else if (st.setup) { $('nav').hidden = true; $('#view').innerHTML = '<div class="card"><h2>Almost ready</h2><p>The owner needs to open the setup link first.</p></div>'; return null; }
    else await form('Sign in', '', [['email', 'Email', 'email', 'username'], ['password', 'Password', 'password', 'current-password']], 'Sign in', v => call('login', v));
    location.replace('./' + (secret ? '' : location.hash)); location.reload(); return new Promise(() => {});
  }

  if (kept && kept.user.id !== st.user.id) store.clear();
  const back = location.origin + location.pathname, qs = new URLSearchParams(location.search);
  if (qs.get('state')) {                          // returning from Dropbox
    history.replaceState(null, '', location.pathname + '#set-connections');
    if (qs.get('state').startsWith('qb')) { if (qs.get('code')) try { await call('qb_finish', { code: qs.get('code'), state: qs.get('state'), realm: qs.get('realmId') || '' }); toast('QuickBooks is connected. Pick the item for quotes next.'); } catch (x) { toast(x.message); } }
    else if (qs.get('code')) try { await call('dropbox_finish', { code: qs.get('code'), state: qs.get('state') }); st.dropbox = true; toast('Dropbox is connected'); } catch (x) { toast(x.message); }
    else toast('Dropbox was not connected');
  }
  $('nav').hidden = false; $('header').hidden = false; $('nav').classList.toggle('few', !st.user.money);

  const me = st.user, subs = {}, snaps = kept?.user.id === st.user.id ? kept.docs : {}; if (kept?.user.id === st.user.id) for (const k of COLLS) snaps[k] ||= [];   // lists added by an update start empty
  let rev = null, busy = null, late = 0;
  const snap = k => ({ docs: (snaps[k] || []).map(d => ({ id: d.id, exists: true, data: () => d.data })), metadata: { fromCache: false } });
  // Entries made with no signal wait here and go in order once there is one. Ids are made on the phone, so nothing is saved twice.
  let queue = store.get('jt-queue') || [];
  const keep = () => store.set('jt-queue', queue), waiting = () => app.note(queue.length ? `${queue.length} ${queue.length > 1 ? 'entries' : 'entry'} saved on this phone. Will send when there is signal.` : '');
  function local({ op, coll, id, data }) {
    const l = [...(snaps[coll] || [])], i = l.findIndex(d => d.id === id);
    if (op === 'delete') { if (i >= 0) l.splice(i, 1); } else { const d = { id, data: { ...(op === 'update' && i >= 0 ? l[i].data : {}), ...data } }; i >= 0 ? l[i] = d : l.push(d); }
    snaps[coll] = l; (subs[coll] || []).forEach(f => f(snap(coll)));
  }
  async function flush() {
    while (queue.length) {
      try { await call('write', queue[0]); } catch (x) { if (x.code === 'unavailable') { waiting(); throw x; } toast('One entry was not accepted: ' + x.message); rev = null; }
      queue.shift(); keep(); rev = null;
    }
  }
  async function pull() {
    await flush();
    const j = await call('pull', { since: rev }); late = 0; app.note('');
    if (!j.docs) return;
    rev = j.rev; const was = JSON.stringify([me.admin, me.money]); Object.assign(me, j.user); if (JSON.stringify([me.admin, me.money]) !== was) location.reload();
    for (const k of COLLS) { snaps[k] = j.docs[k]; }
    for (const k of COLLS) (subs[k] || []).forEach(f => f(snap(k)));
    store.set('jt-cache', { user: me, st: { dropbox: st.dropbox, claude: st.claude, quickbooks: st.quickbooks }, docs: snaps });
  }
  const refresh = () => busy ||= pull().catch(() => { if (queue.length) waiting(); else if (++late > 2) app.note('This may be out of date. Check your signal.'); }).finally(() => busy = null);
  const write = async (op, p, data) => { const [coll, id] = p.split('/'); const e = { op, coll, id, data };
    if (queue.length) { queue.push(e); keep(); local(e); refresh(); return; }
    try { await call('write', e); } catch (x) { if (x.code !== 'unavailable') throw x; queue.push(e); keep(); local(e); waiting(); return; }
    if (busy) await busy; await refresh(); };
  const uid = () => [...crypto.getRandomValues(new Uint8Array(10))].map(b => b.toString(16).padStart(2, '0')).join('');
  const doc = p => ({ id: p.split('/')[1], set: d => write('set', p, d), update: d => write('update', p, d), delete: () => write('delete', p) });
  const db = { doc, collection: k => ({ doc: () => doc(k + '/' + uid()), onSnapshot: f => { (subs[k] ||= []).push(f); if (snaps[k]) f(snap(k)); else refresh(); } }) };
  setTimeout(refresh);                           // the kept copy shows first; get anything new right away
  setInterval(() => { if (!document.hidden) refresh(); }, 15000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) { refresh(); const j = app.job(); if (j) load(j); } });

  // The forecast, kept for when there is no signal.
  let wx = store.get('jt-wx') || { days: {} };
  const loadWx = async () => { if (document.hidden) return; try { wx = await call('weather'); store.set('jt-wx', wx); draw(); } catch { } };
  setTimeout(loadWx, 500); setInterval(loadWx, 3600000);

  // ---------- documents
  const F = {}; let up = '';
  const size = n => n > 1e6 ? (n / 1e6).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1e3)) + ' KB';
  async function load(job) {
    const f = F[job] ||= {}; if (f.busy || !st.dropbox) return; f.busy = true;
    try { const l = await call('files', { job }), s = JSON.stringify(l); if (f.s !== s || f.err) { Object.assign(f, { s, list: l, err: '' }); if (app.job() === job) draw(); } }
    catch (x) { const e = x.message; if (f.err !== e) { f.err = e; if (app.job() === job) draw(); } }
    finally { f.busy = false; }
  }
  setInterval(() => { const j = app.job(); if (j && !document.hidden && !up) load(j); }, 30000);
  const types = () => TYPES.filter(t => me.money || OPEN.includes(t[0]));
  function docs(job) {
    if (!st.dropbox) return `<section class="card"><h2>Documents</h2><p class="soft">${me.admin ? 'Connect Dropbox in Settings to store photos, plans and invoices here.' : 'Documents are not turned on yet.'}</p></section>`;
    const f = F[job] || {}; if (!f.list && !f.busy && !f.err) setTimeout(() => load(job));
    const g = types().map(([k, n]) => [k, n, (f.list || []).filter(x => x.type === k)]).filter(x => x[2].length);
    return `<section class="card"><div class="row sp"><h2>Documents</h2><div class="row">${me.money ? `<button type="button" data-act="measure" data-id="${esc(job)}">Measure with Claude</button>` : ''}<button type="button" class="go" data-act="upload" data-id="${esc(job)}">Add documents</button></div></div><p class="small soft">Kept in this project's Dropbox folder. Anything added there shows here too.</p>
      <p role="status" id="upmsg">${esc(up)}</p>${f.err ? `<p class="bad">${esc(f.err)}</p>` : ''}${!f.list && !f.err ? '<p class="soft">Loading documents…</p>' : ''}${f.list && !g.length ? '<p class="soft">No documents yet.</p>' : ''}
      ${g.map(([k, n, l]) => `<h3 style="margin-top:16px">${n}</h3>${k === 'photos' ? `<div class="pics">${l.map(x => `<a href="api.php?a=file&id=${encodeURIComponent(x.id)}" target="_blank" rel="noopener"><img loading="lazy" alt="${esc(x.name)}" src="api.php?a=thumb&id=${encodeURIComponent(x.id)}"></a>`).join('')}</div>` : ''}<ul class="list">${l.map(x => `<li><div><a href="api.php?a=file&id=${encodeURIComponent(x.id)}" target="_blank" rel="noopener">${esc(x.name)}</a><br><span class="small soft">${size(x.size)}, ${new Date(x.at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}</span></div><a href="api.php?a=download&id=${encodeURIComponent(x.id)}" download>Download</a>${me.money ? `<button type="button" class="link bad" data-act="fileDel" data-id="${esc(x.id)}">Delete</button>` : ''}</li>`).join('')}</ul>`).join('')}</section>${sent(job)}`;
  }
  // ---------- sending things to the customer: a private link to just what was picked, which the person texts or emails themselves
  const S = {};
  async function loadSent(job) { try { S[job] = await call('shares', { job }); } catch { S[job] = S[job] || []; } if (app.job() === job) draw(); }
  function sent(job) {
    if (!me.money) return ''; if (!S[job]) { S[job] = []; setTimeout(() => loadSent(job)); }
    const d = t => new Date(t * 1000).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
    return S[job].length ? `<section class="card"><h2>Customer links</h2><p class="small soft">Anyone with the link can open it until it runs out.</p><ul class="list">${S[job].map(x => `<li><div>${esc(x.what)}<br><span class="small soft">Made ${d(x.at)}, works until ${d(x.expires)}${x.opened ? `, opened ${d(x.opened)}` : ', not opened yet'}</span>${(x.answers || []).map(a => `<br><b class="small ${a.yes ? 'yes' : 'bad'}">${esc(a.what)} ${a.yes ? 'approved' : 'turned down'} by ${esc(a.name)}, ${d(a.at)}</b>`).join('')}</div><button type="button" class="link bad" data-act="shareOff" data-id="${esc(x.id)}">Turn off</button></li>`).join('')}</ul></section>` : '';
  }
  async function one(job, type, f, say) {
    const s = await call('upload_start', { job, type, name: f.name, size: f.size }); let pos = 0, tries = 0;
    while (pos < f.size) {
      say(Math.round(pos / f.size * 100) + '%');
      try { pos = (await call(`upload_chunk&id=${s.id}&pos=${pos}`, f.slice(pos, pos + s.chunk))).pos; tries = 0; }
      catch (x) { if (x.code !== 'unavailable' || ++tries > 5) throw x; say('waiting for signal'); await new Promise(r => setTimeout(r, 3000 * tries)); }
    }
    return (await call('upload_finish', { id: s.id })).id;
  }
  async function send(job, type, list) {
    const say = t => { up = t; const e = $('#upmsg'); if (e) e.textContent = t; }, bad = []; let n = 0;
    addEventListener('beforeunload', hold);
    for (const f of list) {
      n++;
      try {
        await one(job, type, f, t => say(`Uploading ${n} of ${list.length}: ${f.name}, ${t}`));
      } catch (x) { bad.push(`${f.name}: ${x.message}`); }
    }
    removeEventListener('beforeunload', hold); say(bad.length ? 'Not uploaded. ' + bad.join(' ') : ''); if (bad.length < list.length) toast('Uploaded'); await load(job); up = bad.length ? up : '';
  }
  const hold = e => e.preventDefault();

  // ---------- sign-ins and Dropbox settings (owner)
  let users = null, box = null;
  async function loadUsers() { try { [users, box] = await Promise.all([call('users'), call('dropbox_info')]); draw(); } catch (x) { toast(x.message); } }
  function admin() {
    if (!me.admin) return '';
    if (!users) { setTimeout(loadUsers); return '<section class="card"><h2>Sign-ins</h2><p class="soft">Loading…</p></section>'; }
    return `<section class="card"><div class="row sp"><h2>Sign-ins</h2><button type="button" class="go" data-act="user">Add a sign-in</button></div><p class="small soft">Owners see everything. Everyone else sees only the projects you pick.</p><ul class="list">${users.map(u => `<li><div>${esc(u.name)}<br><span class="small soft">${esc(u.email)}, ${!u.on ? 'turned off' : u.admin ? 'owner' : `${u.jobs.length} project${u.jobs.length === 1 ? '' : 's'}, ${u.seesMoney ? 'sees money' : 'no prices or pay'}`}${u.on && !u.ready ? ', has not signed in yet' : ''}</span></div>${u.on ? `<button type="button" class="link" data-act="invite" data-id="${esc(u.id)}">${u.ready ? 'Reset password' : 'Get link'}</button>` : ''}<button type="button" class="link" data-act="user" data-id="${esc(u.id)}">Edit</button></li>`).join('')}</ul></section>`;
  }
  // ---------- Claude and QuickBooks
  let links = null, lbusy = false;
  const testing = new Set();
  async function loadLinks() {
    if (lbusy) return; lbusy = true; try { links = await call('links'); } catch (x) { links = { err: x.message, items: [], tests: {} }; } lbusy = false;
    if (!links.err) { st.claude = links.claude; st.quickbooks = links.qb && links.item; } draw();
    // A new connection is tested once by itself, so green always means it really worked.
    for (const [k, on] of [['dropbox', box?.on], ['claude', links.claude], ['quickbooks', links.qb]]) if (on && !links.tests[k]) test(k);
  }
  async function test(k) {
    if (testing.has(k)) return; testing.add(k); draw();
    let r; try { r = await call('test', { what: k }); } catch (x) { r = { ok: false, say: x.message, at: Date.now() / 1000 }; }
    testing.delete(k); if (links) links.tests[k] = r; draw();
  }
  function link1(k, name, on, off, note, buttons, more = '') {
    const t = links.tests[k], busy = testing.has(k), c = !on || busy || !t ? '' : t.ok ? 'ok' : 'no';
    return `<div class="conn ${c}" data-conn="${k}"><div class="row sp"><h3>${name}</h3><b class="stat" role="status">${!on ? 'Not connected' : busy ? 'Testing…' : c === 'ok' ? '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12l5 5L20 6"/></svg>Connected' : c === 'no' ? 'Not working' : 'Not tested'}</b></div>
      <p class="small">${on ? (t && !busy ? `${esc(t.say)} Tested ${new Date(t.at * 1000).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' })}. ` : '') + note : off}</p>${more}
      <div class="row">${on ? `<button type="button" data-act="testLink" data-id="${k}"${busy ? ' disabled' : ''}>Test</button>` : ''}${buttons}</div></div>`;
  }
  function outside() {
    if (!me.admin) return ''; if (!box) { setTimeout(loadUsers); return '<section class="card"><p class="soft">Loading…</p></section>'; }
    if (!links) { setTimeout(loadLinks); return '<section class="card"><p class="soft">Loading…</p></section>'; }
    if (links.err) return `<section class="card"><h2>Connections</h2><p class="bad">${esc(links.err)}</p></section>`;
    const b = (act, text, go) => `<button type="button" class="${go || ''}" data-act="${act}">${text}</button>`;
    return `<section class="card"><div class="conns" style="margin:0">
      ${link1('dropbox', 'Dropbox', box.on, 'Documents and photos need this.', box.root ? `Project folders are in ${esc(box.root)}.` : '', box.on ? b('dropOff', 'Disconnect', 'link') : b('dropbox', 'Connect Dropbox', 'go'))}
      ${link1('claude', 'Claude', links.claude, 'Measures from photos. Add an API key from platform.claude.com.', `${links.today} of 40 photo checks used today.`, b('claudeKey', links.claude ? 'Change key' : 'Add key', links.claude ? 'link' : 'go'))}
      ${link1('quickbooks', 'QuickBooks', links.qb, 'Sends quotes and invoices. It needs a QuickBooks developer app first.', links.item ? '' : 'Pick an item below to finish.', links.qb ? b('qbOff', 'Disconnect', 'link') : b('qbKeys', 'Connect QuickBooks', 'go'), links.qb && links.items.length ? `<label>Item to use on quote lines<select id="qbitem"><option value="">Pick one</option>${links.items.map(i => `<option value="${esc(i.id)}"${i.id === links.item ? ' selected' : ''}>${esc(i.name)}</option>`).join('')}</select></label>` : '')}
    </div></section>`;
  }
  // For the Settings tiles: a colour and a few words for each connection.
  function status() {
    if (me.admin && !users) setTimeout(loadUsers); else if (me.admin && !links && !lbusy) setTimeout(loadLinks);
    const one = (k, on) => { const t = links?.tests?.[k]; return !on ? ['new', 'Not connected'] : testing.has(k) ? ['info', 'Testing'] : t && !t.ok ? ['alert', 'Not working'] : t ? ['ok', 'Working'] : ['info', 'Connected']; };
    return { people: users && `${users.filter(u => u.on).length} ${users.filter(u => u.on).length === 1 ? 'person' : 'people'}`, dropbox: one('dropbox', st.dropbox), claude: one('claude', st.claude), quickbooks: links?.qb && !links.item ? ['warn', 'Pick an item'] : one('quickbooks', st.quickbooks), feed: st.feed ? ['ok', 'Link is on'] : ['new', 'Off'] };
  }
  // The calendar link: read only, for Google, Apple or Outlook.
  let feed = '';
  const calCard = () => `<section class="card"><h2>Google Calendar</h2><p class="soft" style="margin-top:6px">Shows jobs, pours, pump times and inspections in your own calendar, with no prices. It goes one way: make changes here, not in Google. Google checks for changes on its own schedule, often every several hours, so trust this app on pour day.</p>
    ${feed ? `<label style="margin-top:14px">Your private link<input id="feedurl" readonly value="${esc(feed)}"></label><div class="row" style="margin-top:10px"><button type="button" class="go" data-act="feedCopy">Copy the link</button><a class="btn" href="${esc(feed.replace(/^https?/, 'webcal'))}">Add on iPhone</a></div><ol style="padding-left:22px"><li>On a computer, open Google Calendar.</li><li>Next to Other calendars, press +, then From URL.</li><li>Paste the link and press Add calendar. It shows on your phone too.</li></ol><p class="small soft">Copy it now. It is not shown again. Anyone who has it can see your schedule.</p>` : ''}
    <div class="row" style="margin-top:14px">${feed ? '' : `<button type="button" class="${st.feed ? '' : 'go'}" data-act="feedMake">${st.feed ? 'Make a new link' : 'Get my calendar link'}</button>`}${st.feed ? '<button type="button" class="link bad" data-act="feedOff">Turn it off</button>' : ''}</div></section>`;
  document.addEventListener('change', async e => { if (e.target.id === 'qbitem') try { await call('qb_item', { id: e.target.value }); toast('Saved'); loadLinks(); } catch (x) { toast(x.message); } });
  // The owner types keys here. They go straight to the private folder on the server and are never shown again.
  const secretBox = (id, label) => `<label>${label}<input type="password" id="f-${id}" name="${id}" autocomplete="off"></label>`;
  const { FORMS, F: fld, D } = app;
  FORMS.claudeKey = () => ({ title: 'Claude API key', fields: [fld('k', '', 'html', secretBox('key', 'Key, starting with sk-ant-') + '<p class="small soft">Leave blank and save to remove it.</p>')], async save(v) { await call('claude_key', { key: v.key.trim() }); await loadLinks(); } });
  FORMS.qbKeys = () => ({ title: 'Connect QuickBooks', fields: [fld('k', '', 'html', `<p class="small soft">From your app at developer.intuit.com, under Production keys. Its redirect address must be ${esc(back)}</p>` + secretBox('client', 'Client ID') + secretBox('secret', 'Client secret'))], async save(v) { const r = await call('qb_start', { client: v.client.trim(), secret: v.secret.trim(), back }); location.href = r.url; await new Promise(() => { }); } });
  FORMS.measure = job => {
    const pics = (F[job]?.list || []).filter(x => x.type === 'photos' || /\.(jpe?g|png|heic|webp)$/i.test(x.name)).slice(0, 60);
    if (!st.claude) return { title: 'Measure with Claude', fields: [fld('h', '', 'html', '<p>Claude is not connected yet. An owner can add the key in Settings.</p>')], info: 1 };
    return { title: 'Measure with Claude', saveText: 'Measure', busyText: 'Claude is looking at the photos. This can take a minute or two.', fields: [
      fld('p', '', 'html', pics.length ? `<p class="small soft">Pick up to 6 photos.</p><div class="pics pick">${pics.map(x => `<label><input type="checkbox" name="pic-${esc(x.id)}"><img alt="${esc(x.name)}" loading="lazy" src="api.php?a=thumb&id=${encodeURIComponent(x.id)}"></label>`).join('')}</div>` : '<p>Add photos to this project first.</p>'),
      fld('known', 'One real size you can see', 'text', '', { help: 'For example: the garage door is 16 feet wide. This makes a big difference.' }), fld('ask', 'What do you need?', 'area', '', { help: 'For example: size the driveway and give yards at 5 inches' })],
      long: 1, async save(v) { const files = Object.keys(v).filter(k => k.startsWith('pic-') && v[k]).map(k => k.slice(4)); if (!files.length || files.length > 6) throw new app.Bad('Pick 1 to 6 photos.'); await call('measure', { job, files, known: v.known.trim(), ask: v.ask.trim() }); await refresh(); app.tab('files'); } };
  };
  FORMS.user = id => {
    const u = (users || []).find(x => x.id === id) || { on: true, jobs: [] };
    return { title: id ? 'Edit sign-in' : 'Add a sign-in', fields: [fld('name', 'Name', 'text', u.name), fld('email', 'Email', 'text', u.email), fld('admin', 'Owner: sees and changes everything', 'check', u.admin), fld('money', 'Can see prices, costs and pay on their projects', 'check', u.seesMoney), fld('on', 'Sign-in is on', 'check', u.on), fld('h', '', 'html', '<h3>Projects</h3><p class="soft small">They see only the ones ticked. Owners see all of them.</p>'), ...D.jobs.map(j => fld('j-' + j.id, esc(j.name), 'check', u.jobs.includes(j.id)))],
      async save(v) { const r = await call('user_save', { id: id || '', name: v.name, email: v.email, admin: v.admin, money: v.money, on: v.on, jobs: D.jobs.filter(j => v['j-' + j.id]).map(j => j.id) }); await loadUsers(); if (!id) setTimeout(() => invite(r.id)); } };
  };
  let share = null;
  const url = t => `${new URL('share.html', location.href.split('#')[0])}#${t}`, hi = j => `Hi${j.client ? ' ' + j.client.split(' ')[0] : ''}, this is Jensen Custom Construction`;
  const mailOf = (j, job) => j.email || D.quotes.filter(q => q.jobId === job && q.email).pop()?.email || '';
  FORMS.sendPick = arg => {
    const [job, qid] = arg.split('|'), l = F[job]?.list || [], qs = D.quotes.filter(q => q.jobId === job), xs = D.extras.filter(x => x.jobId === job && x.status === 'waiting'), box = (id, text, on) => `<label class="chk"><input type="checkbox" name="${id}"${on ? ' checked' : ''}>${text}</label>`;
    const g = types().map(([k, n]) => [k, n, l.filter(x => x.type === k)]).filter(x => x[2].length);
    if (!qs.length && !xs.length && !l.length) return { title: 'Send to customer', info: 1, fields: [fld('h', '', 'html', `<p>There is nothing to send yet. Make a quote${st.dropbox ? ' or add photos and files' : ', or connect Dropbox to add photos and files'} first.</p>`)] };
    return { title: 'Send to customer', saveText: 'Next', quiet: 1, long: 1, fields: [
      ...(qs.length || xs.length ? [fld('n', '', 'html', '<p class="soft small">They can approve quotes and extra work right on the page, for 30 days.</p>')] : []),
      ...(qs.length ? [fld('q', '', 'html', '<h3>Quotes</h3>' + qs.map(q => box('q-' + esc(q.id), `Quote ${esc(q.number)}${q.title ? ', ' + esc(q.title) : ''}`, q.id === qid)).join(''))] : []),
      ...(xs.length ? [fld('x', '', 'html', '<h3>Extra work</h3>' + xs.map(x => box('x-' + esc(x.id), esc(x.desc))).join(''))] : []),
      ...g.map(([k, n, l]) => fld('g' + k, '', 'html', `<h3>${n}</h3>` + (k === 'photos' ? `<div class="pics pick">${l.map(x => `<label><input type="checkbox" name="f-${esc(x.id)}"><img alt="${esc(x.name)}" loading="lazy" src="api.php?a=thumb&id=${encodeURIComponent(x.id)}"></label>`).join('')}</div>` : l.map(x => box('f-' + esc(x.id), esc(x.name))).join('')))),
      ...(l.length ? [fld('d', '', 'html', '<button type="button" data-act="grab">Download the picked files</button>')] : [])],
      async save(v) {
        const on = p => Object.keys(v).filter(k => k.startsWith(p) && v[k]).map(k => k.slice(2)), quotes = on('q-'), extras = on('x-'), files = on('f-'); if (!quotes.length && !extras.length && !files.length) throw new app.Bad('Tick what you want to send.');
        const j = D.jobs.find(x => x.id === job) || {}, r = await call('share_make', { job, quotes, extras, files });
        const what = [quotes.length && (quotes.length > 1 ? 'your quotes' : 'your quote'), extras.length && 'the extra work', files.length && (files.length > 1 ? 'some files' : 'a file')].filter(Boolean), last = what.pop(), list = (what.length ? what.join(', ') + ' and ' : '') + last;
        share = { phone: j.phone || '', email: mailOf(j, job), msg: `${hi(j)}. Here ${what.length || quotes.length > 1 || last === 'some files' ? 'are' : 'is'} ${list} for ${j.name}.${quotes.length || extras.length ? ' You can approve on the page.' : ''} Open it here: ${url(r.token)}` };
        loadSent(job); setTimeout(() => app.open('sendTo'));
      } };
  };
  FORMS.sendTo = () => share && ({ title: 'Send it', copy: 1, fields: [fld('msg', 'Message', 'area', share.msg), fld('phone', 'Phone', 'tel', share.phone, { half: 1 }), fld('email', 'Email', 'text', share.email, { half: 1 }),
    fld('b', '', 'html', '<div class="row"><button type="button" class="go" data-act="sendText">Text</button><button type="button" class="go" data-act="sendMail">Email</button></div><p class="soft small" style="margin-top:8px">This opens your own texts or email with the message filled in, and you press send. Texting works from a phone. The link works for 60 days.</p>')] });
  let link = '';
  FORMS.link = () => ({ title: 'Send them this link', copy: 1, fields: [fld('msg', 'Text or email it to them yourself. It works once, for 3 days, and lets them choose a password.', 'area', link)] });
  const invite = async id => { try { link = back + '#invite-' + (await call('invite', { id })).token; app.open('link'); } catch (x) { toast(x.message); } };
  FORMS.upload = job => ({ title: 'Add documents', fields: [fld('type', 'Kind of document', 'select', 'photos', { opts: types().filter(t => t[0] !== 'other') }), fld('files', '', 'html', '<label>Files<input type="file" id="f-files" multiple></label>')],
    async save(v) { const l = [...$('#f-files').files]; if (!l.length) throw new app.Bad('Pick at least one file.'); setTimeout(() => send(job, v.type, l)); } });
  const qbDo = (what, send) => async (id, b) => {
    if (send && !b.dataset.sure) { const q = D.quotes.find(x => x.id === id); b.dataset.sure = 1; b.textContent = `Email it to ${q?.email || 'the customer'}?`; return; }
    b.disabled = true; try { await call('qb_quote', { id, what, send }); await refresh(); toast(send ? 'Emailed from QuickBooks' : 'Saved in QuickBooks'); draw(); } catch (x) { b.disabled = false; toast(x.message); }
  };
  const acts = {
    async dropbox(id, b) { b.disabled = true; try { location.href = (await call('dropbox_start', { back })).url; } catch (x) { b.disabled = false; toast(x.message); } },
    qbEst: qbDo('Estimate'), qbEstSend: qbDo('Estimate', true), qbInv: qbDo('Invoice'), qbInvSend: qbDo('Invoice', true),
    async qbOff(id, b) { if (!b.dataset.sure) { b.dataset.sure = 1; b.textContent = 'Disconnect QuickBooks?'; return; } try { await call('qb_off'); loadLinks(); } catch (x) { toast(x.message); } },
    async signOut(id, b) { if (queue.length && !b.dataset.sure) { b.dataset.sure = 1; b.textContent = 'Entries are still waiting to send. Sign out and lose them?'; return; } try { await call('logout'); } catch (x) { if (x.code === 'unavailable') { toast(x.message); return; } } store.clear(); location.replace('./'); location.reload(); },
    async feedMake(id, b) { if (st.feed && !b.dataset.sure) { b.dataset.sure = 1; b.textContent = 'The old link will stop working. Make a new one?'; return; } b.disabled = true; try { feed = `${back.replace(/[^/]*$/, '')}api.php?a=calendar&k=${(await call('feed_make')).token}`; st.feed = true; toast('Calendar link is on', null, 'chime'); } catch (x) { toast(x.message, null, 'bonk'); } draw(); },
    async feedCopy() { try { await navigator.clipboard.writeText(feed); toast('Copied', null, 'tick'); } catch { $('#feedurl').select(); toast('Press and hold the link to copy it'); } },
    async feedOff(id, b) { if (!b.dataset.sure) { b.dataset.sure = 1; b.textContent = 'Turn off the link?'; return; } try { await call('feed_off'); st.feed = false; feed = ''; toast('That link no longer works', null, 'untick'); } catch (x) { toast(x.message, null, 'bonk'); } draw(); },
    invite, testLink: test,
    async askSend(id, b) {                         // one extra, ready to approve
      const e = D.extras.find(x => x.id === id), j = D.jobs.find(x => x.id === e?.jobId); if (!j) return; b.disabled = true;
      try { const r = await call('share_make', { job: j.id, extras: [id] }); share = { phone: j.phone || '', email: mailOf(j, j.id), msg: `${hi(j)} about ${j.name}. Extra work: ${String(e.desc).replace(/[.\s]+$/, '')}. Price: $${(+e.amount).toLocaleString('en-US')}, added to the job total. Please approve it before we start on it. Approve here: ${url(r.token)}` }; loadSent(j.id); app.open('sendTo'); } catch (x) { toast(x.message, null, 'bonk'); }
      b.disabled = false;
    },
    async send(id, b) { const job = id.split('|')[0]; b.disabled = true; if (st.dropbox) { try { (F[job] ||= {}).list = await call('files', { job }); } catch (x) { toast(x.message); } } b.disabled = false; app.open('sendPick', id); },
    sendText() { const p = $('#f-phone').value.replace(/[^\d+]/g, ''); if (!p) { $('#ferr').textContent = 'Enter a phone number.'; return; } location.href = `sms:${p}?&body=${encodeURIComponent($('#f-msg').value)}`; },
    sendMail() { const e = $('#f-email').value.trim(); if (!/^\S+@\S+\.\S+$/.test(e)) { $('#ferr').textContent = 'Enter an email address.'; return; } location.href = `mailto:${encodeURIComponent(e).replace('%40', '@')}?subject=${encodeURIComponent('From Jensen Custom Construction')}&body=${encodeURIComponent($('#f-msg').value)}`; },
    async grab(id, b) {
      const l = [...document.querySelectorAll('#form input[name^="f-"]:checked')].map(x => x.name.slice(2)); if (!l.length) { $('#ferr').textContent = 'Tick the files to download.'; return; }
      b.disabled = true; for (const f of l) { const a = document.createElement('a'); a.href = 'api.php?a=download&id=' + encodeURIComponent(f); a.download = ''; document.body.append(a); a.click(); a.remove(); await new Promise(r => setTimeout(r, 900)); } b.disabled = false;
    },
    async shareOff(id, b) { if (!b.dataset.sure) { b.dataset.sure = 1; b.textContent = 'Turn off this link?'; return; } try { await call('share_off', { id }); toast('That link no longer works'); } catch (x) { toast(x.message); } loadSent(app.job()); },
    async fileDel(id, b) { if (!b.dataset.sure) { b.dataset.sure = 1; b.textContent = 'Delete from Dropbox?'; return; } b.disabled = true; try { await call('file_delete', { id }); toast('Deleted. Dropbox keeps deleted files for a while.'); } catch (x) { toast(x.message); } load(app.job()); },
    async dropOff(id, b) { if (!b.dataset.sure) { b.dataset.sure = 1; b.textContent = 'Disconnect Dropbox?'; return; } try { await call('dropbox_off'); st.dropbox = false; await loadUsers(); loadLinks(); } catch (x) { toast(x.message); } },
  };
  const dl = { save: async ({ filename, data }) => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([data], { type: 'text/csv' })); a.download = filename; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); } };
  const attach = async (job, type, f, say) => { const id = await one(job, type, f, say); setTimeout(() => load(job)); return id; };
  return { db, dl, me, docs, conns: outside, status, calCard, wx: () => wx.days || {}, admin, acts, attach, dropbox: () => st.dropbox, qb: () => st.quickbooks };
}
