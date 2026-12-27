import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
STUB='''(()=>{const S={},L={};let n=0;const fire=k=>(L[k]||[]).forEach(f=>f(snap(k)));
const snap=k=>({docs:Object.entries(S[k]||{}).map(([id,d])=>({id,exists:true,data:()=>JSON.parse(JSON.stringify(d))})),metadata:{fromCache:false}});
const doc=p=>{const[k,i]=p.split('/');return{id:i,set:async d=>{(S[k]??={})[i]=JSON.parse(JSON.stringify(d));fire(k)},update:async d=>{if(!S[k]?.[i])throw{code:'invalid_argument'};Object.assign(S[k][i],JSON.parse(JSON.stringify(d)));fire(k)},delete:async()=>{delete S[k]?.[i];fire(k)}}};
window.S=S;window.saved=[];const db={doc,collection:k=>({doc:()=>doc(k+'/x'+(++n)),onSnapshot:f=>{(L[k]??=[]).push(f);setTimeout(()=>f(snap(k)),10);return()=>{}}})};
window.claude={use:async x=>x==='db'?db:x==='downloads'?{save:async f=>saved.push(f)}:null}})()'''
with sync_playwright() as p:
  b=p.chromium.launch();c=b.new_context(viewport={'width':375,'height':760},color_scheme='light');g=c.new_page()
  errs=[];g.on('pageerror',lambda e:errs.append(str(e)));g.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'ERR_' not in m.text else None)
  g.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file') else r.abort())
  g.add_init_script(STUB);g.goto('file://'+ROOT+'/index.html');g.wait_for_timeout(200)
  def same(what,got,want):
    print(what,got);assert got==want,f'{what}: got {got}, want {want}'
  wide=lambda t:same(t+' overflow',g.evaluate('document.documentElement.scrollWidth-innerWidth'),0)
  save=lambda:(g.click('#fsave'),g.wait_for_timeout(60))
  def person(n,r):
    g.click('[data-act=person].go');g.fill('#f-name',n);g.fill('#f-rate',r);save()
  g.click('a[href="#people"]');person('Owner','');person('Foreman','40');person('Helper <b>','80');wide('people')
  g.click('a[href="#jobs"]');g.click('[data-act=job]');g.fill('#f-name','Test driveway');g.fill('#f-client','Pat Lee');g.fill('#f-price','$17,000');g.fill('#f-sqft','1700');g.fill('#f-e-labor','1500');g.fill('#f-e-5381','6000')
  g.screenshot(path='/tmp/form.png');save()
  g.click('.go[data-act=log]')
  for i,h in enumerate(['20','20','14']): g.locator('.who input').nth(i).fill(h)
  save();print('log',repr(g.inner_text('#toast')))
  def cost(a,cat,bill):
    g.click('main [data-act=cost]');g.fill('#f-amount',a);g.select_option('#f-cat',cat)
    if not bill:g.uncheck('#f-billIn')
    save()
  cost('6480','5381',False);cost('1200','5383',True)
  same('left',g.inner_text('.big'),'$7,400')
  g.click('main [data-act=extra]');g.fill('#f-desc','Longer walk.');g.fill('#f-amount','1000');save()
  print('waiting left',g.inner_text('.big'));g.click('[data-tab=money]');g.click('[data-act=ask]');print(g.input_value('#f-msg'));g.click('[data-act=close]')
  g.click('[data-act=extraEdit]');g.select_option('#f-status','approved');save();print('err:',g.inner_text('#ferr'));g.fill('#f-how','Pat, text');save()
  g.click('[data-tab=over]');same('approved left',g.inner_text('.big'),'$8,400');wide('job');g.screenshot(path='/tmp/job.png',full_page=True)
  g.click('[data-tab=money]');g.locator('[data-act=costEdit]').first.click();g.click('[data-act=del]');g.wait_for_timeout(60);g.click('[data-tab=over]');x=g.inner_text('.big');g.click('#toast button');g.wait_for_timeout(60);print('del/undo',x,g.inner_text('.big'))
  g.click('.go[data-act=log]');print('had',g.locator('[data-had]').all_inner_texts());g.click('[data-act=close]')
  g.click('a[href="#hours"]');wide('hours');print(g.inner_text('tbody').replace('\n',' | '));g.screenshot(path='/tmp/hours.png',full_page=True)
  g.click('a[href="#people"]');g.locator('.list [data-act=person]').first.click();g.fill('#f-rate','100');save()
  for k in range(4):g.locator('[data-act=csv]').nth(k).click()
  g.wait_for_timeout(50);print(g.evaluate('saved[0].data'))
  g.click('a[href="#jobs"]');wide('jobs');g.emulate_media(color_scheme='dark');g.screenshot(path='/tmp/jobs.png',full_page=True)
  g.click('.job');same('greg costed',g.inner_text('.big'),'$6,400');g.click('[data-act=job]');g.click('[data-act=del]');print(g.inner_text('[data-act=del]'));g.click('[data-act=del]');g.wait_for_timeout(80);print('after',g.evaluate('Object.fromEntries(Object.entries(S).map(([k,v])=>[k,Object.keys(v).length]))'));same('page errors',errs,[])
  h=c.browser.new_page();h.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file') else r.abort());h.goto('file://'+ROOT+'/index.html');h.wait_for_timeout(200);same('without a database',h.inner_text('#view h2'),'The job tracker did not load')
