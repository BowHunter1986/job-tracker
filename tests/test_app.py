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
  go=lambda k:(g.evaluate(f"location.hash='{k}'"),g.wait_for_timeout(40))
  opens=lambda:g.evaluate("document.querySelectorAll('#form details').forEach(d=>d.open=true)")
  def shut():
    g.click('#form [data-act=close]')
    if g.evaluate("document.querySelector('#dlg').open"):g.click('#form [data-act=close]')
  def person(n,r):
    g.click('[data-act=person].go');g.fill('#f-name',n);g.fill('#f-rate',r);save()
  go('set-people');person('Owner','');person('Foreman','40');person('Helper <b>','80');wide('people')
  go('jobs');g.click('[data-act=job]');same('a new job starts as a bid',g.input_value('#f-status'),'Bid');g.select_option('#f-status','In progress');g.fill('#f-name','Test driveway');g.fill('#f-client','Pat Lee');g.fill('#f-price','$17,000');opens();g.fill('#f-sqft','1700');g.fill('#f-e-labor','1500');g.fill('#f-e-5381','6000')
  g.screenshot(path='/tmp/form.png');save()
  g.click('.go[data-act=log]');g.fill('#f-work','Set <b>forms</b>')
  for i,h in enumerate(['20','20','14']): g.locator('.who input').nth(i).fill(h)
  save();print('log',repr(g.inner_text('#toast')));same('sound after saving',g.evaluate('jtPlayed.at(-1)'),'chime')
  g.click('[data-tab=time]');same('one form makes the log too',g.evaluate('Object.values(S.logs)[0].work'),'Set <b>forms</b>');g.click('[data-act=dayOpen]');t=g.inner_text('.sheet');same('day report',['Set <b>forms</b>' in t,'20 hours' in t],[True,True]);wide('report');g.screenshot(path='/tmp/report.png',full_page=True);g.click('#pg a');g.click('[data-tab=over]')
  def cost(a,cat,bill):
    g.click('.acts [data-act=cost]');g.fill('#f-amount',a);g.select_option('#f-cat',cat)
    if not bill:g.uncheck('#f-billIn')
    save()
  cost('6480','5381',False);cost('1200','5383',True)
  same('left',g.inner_text('.big'),'$7,400')
  g.click('.acts [data-act=add]');g.click('.grid2 [data-act=extra]');g.fill('#f-desc','Longer walk.');g.fill('#f-amount','1000');save()
  print('waiting left',g.inner_text('.big'));g.click('[data-tab=money]');g.click('[data-act=ask]');print(g.input_value('#f-msg'));shut()
  g.click('[data-act=extraEdit]');same('approval fields hidden until needed',g.locator('#f-how').is_visible(),False);g.select_option('#f-status','approved');save();print('err:',g.inner_text('#ferr'));g.fill('#f-how','Pat, text');save()
  g.click('[data-tab=over]');same('approved left',g.inner_text('.big'),'$8,400');wide('job');g.screenshot(path='/tmp/job.png',full_page=True)
  g.click('[data-tab=money]');g.locator('[data-act=costEdit]').first.click();g.click('[data-act=del]');g.wait_for_timeout(60);g.click('[data-tab=over]');x=g.inner_text('.big');g.click('#toast button');g.wait_for_timeout(60);print('del/undo',x,g.inner_text('.big'))
  g.click('.go[data-act=log]');print('had',g.locator('[data-had]').all_inner_texts());g.click('[data-act=all8]');same('everyone 8',g.locator('.who input').first.input_value(),'8');g.click('[data-act=less] >> nth=0');same('half hour steps',g.locator('.who input').first.input_value(),'7.5');g.fill('#f-date','2031-01-02');g.click('[data-act=same]');same('same as last time',[x.input_value() for x in g.locator('.who input').all()],['20','20','14']);shut()
  # a pour, its trucks, and the calendar
  g.click('[data-tab=time]');g.click('[data-act=pour]');g.fill('#f-what','Driveway');g.fill('#f-date',g.evaluate('new Date().toLocaleDateString("en-CA")'));g.fill('#f-ordered','20');save()
  def load(y):
    g.click('section:has(h2:text("Pours")) >> [data-act=ticket] >> nth=0');g.fill('#f-yards',y);g.fill('#f-truck','7');save()
  load('10');t=g.inner_text('main');same('yards to go',['10 of 20 yards in' in t,'10 to go' in t],[True,True]);load('10.5');same('over the order','0.5 over the order' in g.inner_text('main'),True);wide('pours');g.screenshot(path='/tmp/pours.png',full_page=True)
  go('calendar');same('calendar has the pour',g.locator('.band .k-Pour').count(),1);wide('calendar');g.screenshot(path='/tmp/calendar.png',full_page=True);go('jobs');wide('first page');g.screenshot(path='/tmp/first.png',full_page=True)
  go('jobs');g.click('.job');g.click('[data-tab=money]');g.click('[data-act=payment]');same('payment starts empty',g.input_value('#f-amount'),'');g.click('[data-act=payAll]');same('all of it in one press',g.input_value('#f-amount'),'18000');g.fill('#f-amount','5000');save();same('partly paid','$13,000 to go' in g.inner_text('#pay'),True);go('owed');same('owed by customer',['$13,000' in g.inner_text('main'),'Pat Lee' in g.inner_text('main')],[True,True]);wide('owed');go('jobs');g.click('.job');g.click('[data-tab=money]');g.click('[data-act=payment]');g.click('[data-act=payAll]');save();g.wait_for_timeout(250);same('paid in full',[g.evaluate('jtPlayed.at(-1)'),'paid in full' in g.inner_text('#pay')],['finish',True]);g.screenshot(path='/tmp/money.png',full_page=True)
  # job types: a new job gets its list and shows the next step
  go('set-types');g.click('[data-act=type].go');g.fill('#f-name','Patio');g.fill('#f-steps','Dig\n\n Pour <b>it</b> \nClean up');save();same('blank lines dropped',g.evaluate('Object.values(S.types)[0].steps'),'Dig\nPour <b>it</b>\nClean up');wide('job types')
  go('jobs');g.click('[data-act=job]');g.select_option('#f-status','In progress');g.fill('#f-client','Al Reyes');g.select_option('#f-typeId',label='Patio');save();g.wait_for_timeout(100);same('named by itself',g.evaluate("Object.values(S.jobs).pop().name"),'Reyes patio');same('starter list',g.evaluate("Object.values(S.checks).map(c=>c.text)"),['Dig','Pour <b>it</b>','Clean up'])
  nx=lambda:g.locator('.next b').inner_text();same('next step',nx(),'Dig');g.click('[data-act=stepDone]');g.wait_for_timeout(80);same('then the next one',nx(),'Pour <b>it</b>');g.click('#toast button');g.wait_for_timeout(80);same('undo a step',[nx(),g.evaluate('jtPlayed.at(-1)')],['Dig','whoosh'])
  for k in range(3):g.click('[data-act=stepDone]');g.wait_for_timeout(80)
  same('last step celebrates',[g.evaluate('jtPlayed.at(-1)'),nx()],['finish','All steps are done. Finish the job']);wide('next step');g.click('[data-act=jobStat]');g.wait_for_timeout(80);same('job finished',g.locator('main .tag').first.inner_text(),'Finished')
  g.click('[data-tab=over]');g.click('[data-act=jobDel]');g.click('#fsave');g.wait_for_timeout(80);go('jobs');g.click('.job')
  # a repeat customer: the past job is copied into a new one
  g.evaluate("()=>{const j=Object.entries(S.jobs).find(([i,x])=>x.name==='Test driveway')[0];S.jobs[j].address='1 Oak St';claude.use('db').then(d=>{d.doc('quotes/old').set({jobId:j,number:1001,date:'2026-01-05',title:'Driveway',customer:'Pat Lee',status:'Accepted',lines:[{desc:'Broom slab',qty:700,unit:'sq ft',price:9}],scope:'Fiber',excl:'Digging',terms:'Payment: when done'})})}");g.wait_for_timeout(80)
  go('quotes');g.locator('main [data-act=quote]').first.click();save();same('asks first',g.inner_text('#ferr'),'Say if this is a repeat customer.')
  g.select_option('#f-who','new');g.fill('#f-customer','pat LEE');g.locator('#f-customer').blur();same('knows the name','already a customer' in g.inner_text('#qwho'),True)
  g.select_option('#f-who','rep');g.select_option('#f-cust','pat lee');g.select_option('#f-like',index=1);same('copied',[g.input_value('.ql [data-q=qty]'),g.input_value('#f-scope'),g.input_value('#f-excl'),g.input_value('#f-title'),'spent' in g.inner_text('#again')],['700','Fiber','Digging','Driveway',True]);wide('repeat')
  g.fill('#f-raddr','2 Elm St');save();g.wait_for_timeout(150);n=g.evaluate("Object.values(S.jobs).find(j=>j.notes?.startsWith('Copied from'))");same('a new job of its own',[n['client'],n['address'],n['status'],n['sqft'],n['paid'],g.evaluate("Object.values(S.jobs).find(j=>j.name==='Test driveway').address")],['Pat Lee','2 Elm St','Bid',1700,0,'1 Oak St'])
  g.evaluate("()=>{const n=Object.entries(S.jobs).find(([i,j])=>j.notes?.startsWith('Copied from'))[0];claude.use('db').then(d=>{for(const k of['quotes','checks'])for(const[i,x]of Object.entries(S[k]||{}))if(k==='quotes'||x.jobId===n)d.doc(k+'/'+i).delete();d.doc('jobs/'+n).delete()})}");g.wait_for_timeout(100);go('jobs');g.click('.job')
  # pump rentals, and the pump cannot be in two places
  go('calendar');g.click('[data-act=pumpOut]');g.fill('#f-client','Coast Co');g.fill('#f-price','800');d=g.input_value('#f-date');save();g.wait_for_timeout(100);same('rental on its day','Pump rental: Coast Co' in g.inner_text('#plan'),True)
  g.click('#plan [data-act=pour]');g.fill('#f-what','Slab');same('truck needs no pump',[g.inner_text('#pbusy'),g.is_visible('#f-pumpTime')],['',False]);g.select_option('#f-place','own');same('pump is taken',['rented to Coast Co' in g.inner_text('#pbusy'),g.is_visible('#f-pumpTime'),g.is_visible('#f-pump')],[True,True,False]);wide('pour');shut()
  go('jobs');g.click('.stats [data-id=Scheduled]');same('only scheduled jobs',[g.locator('.jobc h2').all_inner_texts(),g.locator('.stats button').count()],[['Coast Co pump rental'],4]);g.click('.next button');g.wait_for_timeout(80);g.click('.stats [data-id=Finished]');same('rental done',g.locator('.jobc h2').all_inner_texts(),['Coast Co pump rental'])
  g.evaluate("()=>{const i=Object.entries(S.jobs).find(([i,j])=>j.kind==='pump')[0];claude.use('db').then(d=>d.doc('jobs/'+i).delete())}");g.wait_for_timeout(60);g.click('text=Show everything');g.click('.job')
  # machine rates: minimum, day rate, move-in by the mile or from a hauler
  j=g.evaluate("async()=>{const d=await claude.use('db'),j=Object.entries(S.jobs).find(([i,x])=>x.name==='Test driveway')[0],m=(i,x)=>d.doc('machines/'+i).set({active:true,order:9,...x});await m('q1',{name:'Digger',bill:175,minHours:4,op:'in',move:'own',moveFee:250,moveMiles:10,moveRate:8});await m('q2',{name:'Big digger',bill:195,move:'hire',movePct:15});await m('q3',{name:'Lift',bill:90,day:450});for(const[i,p,n,h,x]of[['w1','q1','Digger',2,{bill:175,min:4}],['w2','q3','Lift',3,{bill:90,day:450}],['w3','q3','Lift',2,{bill:90,day:450}],['w4','q2','Big digger',2,{bill:195,rate:100}]])await d.doc('equip/'+i).set({jobId:j,personId:p,name:n,hours:h,date:'2026-03-02',rate:null,...x});return j}");g.wait_for_timeout(80)
  go('job-'+j);same('machine cost: charge, one day, or own cost','$1,000' in g.inner_text('.figs'),True)
  g.click('.acts [data-act=add]');g.click('.grid2 [data-act=moveIn]');g.select_option('#f-machineId','q1');g.fill('#f-miles','25');same('by the mile',g.input_value('#f-bill'),'370');g.fill('#f-miles','6');same('first miles are in',g.input_value('#f-bill'),'250');g.select_option('#f-machineId','q2');g.fill('#f-cost','600');same('hauler plus 15%',[g.input_value('#f-bill'),g.is_visible('#f-miles')],['690',False]);wide('move');save();g.wait_for_timeout(80)
  same('move-in counts at what it cost','$600 move-in' in g.inner_text('.figs'),True);g.click('[data-tab=money],[role=tab][data-id=money]');t=g.inner_text('main');same('charge with the minimum',['4 machine hours at $175, with the 4-hour minimum' in t,'5 machine hours at $90' in t,'Move-in: Big digger' in t],[True]*3)
  go('machine-q2');same('where it is','At Test driveway since' in g.inner_text('main'),True)
  go('job-'+j);g.click('[role=tab][data-id=over]');g.locator('[data-act=quote]').first.click();g.locator('summary',has_text='Equipment and move-in').click();g.select_option('#eqm','q1');g.click('[data-act=eqadd][data-id=move]');same('miles are needed',g.inner_text('#ferr'),'Enter the miles to the job, one way.');g.fill('#eq-mi','25');g.click('[data-act=eqadd][data-id=move]');g.click('[data-act=eqadd][data-id=hour]');n=g.locator('.ql');same('on the quote',[n.nth(n.count()-2).locator('[data-q=price]').input_value(),n.last.locator('[data-q=desc]').input_value(),n.last.locator('[data-q=qty]').input_value()],['370','Digger with operator','4']);n.last.locator('[data-q=qty]').fill('2');same('minimum note','4-hour minimum' in n.last.locator('.usual').inner_text(),True);shut()
  g.evaluate("async()=>{const d=await claude.use('db');for(const i of['w1','w2','w3','w4'])await d.doc('equip/'+i).delete();for(const i of['q1','q2','q3'])await d.doc('machines/'+i).delete();for(const i of Object.keys(S.moves))await d.doc('moves/'+i).delete()}");g.wait_for_timeout(80);g.evaluate("localStorage.removeItem('jt-draft')");go('jobs');g.click('.job')
  # typing is not lost by a stray press, or by the phone closing the page
  g.click('[data-tab=money]');g.click('[data-act=payment]');g.fill('#f-note','Check 88');g.click('#form [data-act=close]');same('a second press is needed',[g.evaluate("document.querySelector('#dlg').open"),g.inner_text('#form [data-act=close]')],[True,'Throw it away?']);g.wait_for_timeout(500);d=g.evaluate("JSON.parse(localStorage.getItem('jt-draft')).v.note");same('kept on the device',d,'Check 88')
  g.evaluate("location.hash='jobs'");g.wait_for_timeout(80);same('offered again',g.locator('[data-act=draftOpen]').count(),1);wide('draft');g.click('[data-act=draftOpen]');same('comes back',g.input_value('#f-note'),'Check 88');shut();same('gone once thrown away',g.evaluate("localStorage.getItem('jt-draft')"),None);go('jobs');g.click('.job');g.click('[data-tab=money]')
  # a returning customer fills in by itself, and the calculator hands over its yards
  g.click('[data-act=job]');g.fill('#f-phone','541-555-0100');save();go('jobs');g.click('[data-act=job]');g.fill('#f-client','pat lee');g.locator('#f-client').blur();same('returning customer',g.input_value('#f-phone'),'541-555-0100');shut()
  go('quotes');g.click('[data-act=calc]');g.fill('#cx-l','36');g.fill('#cx-w','20');g.fill('#cx-t','5');g.click('#cpour');same('calculator starts a pour',g.input_value('#f-ordered'),'12.25');shut()
  # each shape asks for its own sizes
  C=lambda **k:[g.fill('#cx-'+i,v) for i,v in k.items()];K=lambda k:g.click(f'#cx [data-id={k}]');O=lambda:g.inner_text('#cout')
  g.click('[data-act=calc]');K('footing');C(l='120',w='16',t='8');same('footing',O(),'4.50 yards to order (3.95 exact, 160 sq ft)');K('wall');same('length stays',g.input_value('#cx-l'),'120');C(w='4',t='8');same('wall',O(),'13.25 yards to order (11.85 exact, 480 sq ft of wall)');K('pier');same('no length on a pier',g.locator('#cx-l').count(),0);C(w='24',t='3',n='3');same('piers',O(),'1.25 yards to order (1.05 exact)');wide('calc');shut()
  g.evaluate("async()=>{const d=await claude.use('db');await d.doc('prices/zf').set({name:'Footings',unit:'cubic yard',price:500,active:true,order:90})}");g.wait_for_timeout(80);go('quotes');g.click('[data-act=quote]');g.locator('summary',has_text='Concrete calculator').click();K('footing');same('price is picked',g.input_value('#cx-by'),'zf');C(l='120',w='16',t='8');g.click('#cxadd');L=lambda:[g.locator('.ql').last.locator(f'[data-q={q}]').input_value() for q in('desc','qty','unit','price')]
  same('footing on the quote',L(),['Footings: 120 ft long, 16 in wide, 8 in deep','4.5','cubic yard','500']);K('slab');g.evaluate("async()=>{const d=await claude.use('db');await d.doc('prices/zg').set({name:'Flatwork, 4 inch',unit:'sq ft',price:10,active:true,order:91})}");g.wait_for_timeout(80);K('wall');K('slab');C(l='36',w='20',t='5');same('wrong thickness is flagged',[g.input_value('#cx-by'),g.inner_text('#cxw')],['zg','That price is for 4 inches. Yours is 5.']);C(t='4');same('right thickness is not',g.is_visible('#cxw'),False);same('terms are not another job’s',g.input_value('#f-terms'),'Payment is due in full when the work is finished. Price is good for 30 days.');g.select_option('#cx-by','sq');C(l='36',w='20',t='5');g.click('#cxadd');same('slab on the quote',L(),['Slab: 36 by 20 ft, 5 in thick','720','sq ft','']);wide('quote calc');shut();g.evaluate("async()=>{const d=await claude.use('db');await d.doc('prices/zf').delete();await d.doc('prices/zg').delete();localStorage.removeItem('jt-draft')}");g.wait_for_timeout(80);go('people')
  go('hours');wide('hours');g.click('[data-act=payroll]');t=g.input_value('#f-msg');same('payroll text',['Owner: 20' in t,'over 40' in t],[True,False]);shut();print(g.inner_text('tbody').replace('\n',' | '));g.screenshot(path='/tmp/hours.png',full_page=True)
  go('set-people');g.locator('.list [data-act=person]').first.click();g.fill('#f-rate','100');save()
  go('set-import')
  for k in range(4):g.locator('[data-act=csv]').nth(k).click()
  g.wait_for_timeout(50);print(g.evaluate('saved[0].data'))
  go('jobs');wide('jobs');g.emulate_media(color_scheme='dark');g.screenshot(path='/tmp/jobs.png',full_page=True)
  g.click('.job');same('greg costed',g.inner_text('.big'),'$6,400');g.click('[data-act=job]');g.click('[data-act=del]');print(g.inner_text('#form'));g.screenshot(path='/tmp/del.png');g.click('#fsave');g.wait_for_timeout(80);print('after',g.evaluate('Object.fromEntries(Object.entries(S).map(([k,v])=>[k,Object.keys(v).length]))'));same('page errors',errs,[])
  h=c.browser.new_page();h.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file') else r.abort());h.goto('file://'+ROOT+'/index.html');h.wait_for_timeout(200);same('without a database',h.inner_text('#view h2'),'The job tracker did not load')
