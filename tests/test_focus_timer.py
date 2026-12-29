"""Large timer view and screen wake lock reuse the existing study clock without state mutations."""
import argparse,copy,functools,http.server,json,shutil,threading,urllib.request
from datetime import datetime,timedelta,timezone
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--supabase-js',type=Path);args=parser.parse_args()
root=Path(__file__).resolve().parents[1];cdn='https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2'
library=args.supabase_js.read_bytes() if args.supabase_js else urllib.request.urlopen(cdn,timeout=30).read()
KEY='yks-xp-final-v1';DAY='2026-12-14';PAST='2026-12-13';NEXT='2026-12-15';TOKEN='synthetic-source-binding-owner-1234567'
NOW=datetime(2026,12,14,6,tzinfo=timezone.utc)
contexts=[];errors=[];calls=[]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/'
def rpc(route):
    global cloud
    name=route.request.url.rsplit('/',1)[-1];body=route.request.post_data_json;calls.append(name)
    if name=='get_yks_rpg_owner_state' and body['raw_owner_token']==TOKEN:value=[{'state':cloud,'updated_at':DAY+'T06:00:00Z'}]
    elif name=='save_yks_rpg_state' and body['raw_owner_token']==TOKEN:cloud=copy.deepcopy(body['new_state']);value=DAY+'T06:00:00Z'
    elif name=='get_yks_rpg_coach_state':value=[{'state':cloud,'updated_at':DAY+'T06:00:00Z'}]
    elif name=='list_yks_rpg_plan_backups':value=[]
    else:raise AssertionError('Unexpected RPC: '+name)
    route.fulfill(json=copy.deepcopy(value))
def state(page):return page.evaluate('state')
def game(page):return page.evaluate('({xp:totals(),rank:rankWeights(today()),boss:boss(),streak:currentAndBestStreak(),quest:weekQuestStatus(monday(today()))})')

fixture={'checks':{PAST+'|geo':True},'rests':{},'balanceReset':{'id':'2026-12-17-balance-only','offset':0},
 'weekPlans':{'2026-12-07':{PAST:['geo']},DAY:{DAY:['paragraph','physics'],NEXT:['paragraph']}},
 'planNotes':{DAY:{'paragraph':'20 soru çöz, yanlışlarına bak'}},
 'studyTimer':{'running':None,'sessions':[{'id':'old-geo','day':PAST,'startedAt':PAST+'T06:00:00Z','endedAt':PAST+'T06:10:00Z','seconds':600,'taskKey':'geo','label':'Geometri'}],
               'parkBudgets':{DAY:{'paragraph':20,'physics':30},NEXT:{'paragraph':20}}}}
cloud=copy.deepcopy(fixture)

def daily(page):page.locator('[data-tab="daily"]').click()
def park_row(page,key='paragraph'):return page.locator(f'#parkDailyPanel .parkRow[data-park-key="{key}"]')
def analysis_box(page,key='paragraph'):return park_row(page,key).locator('.parkAnalysisChoice input')
def advance(page,seconds):page.clock.fast_forward(seconds*1000)
def non_timer(page):return page.evaluate('Object.fromEntries(Object.entries(state).filter(([k])=>k!=="studyTimer"))')
def restore_json(page,saved):
 page.locator('[data-tab="backupTab"]').click()
 with page.expect_download() as d:page.locator('#export').click()
 backup=json.loads(Path(d.value.path()).read_text());assert backup['state']==saved
 page.locator('#import').set_input_files({'name':'analysis.json','mimeType':'application/json','buffer':json.dumps(backup).encode()})
 assert state(page)==saved
 daily(page)

# Mock device APIs to exercise both supported and unsupported tablet browsers.
DEVICE_MOCK=r'''(() => {
 window.deviceTest={requests:0,releases:0,fullscreenRequests:0,mode:'ok',hidden:false,tokens:[],deferred:[],fullscreen:null};const d=window.deviceTest;
 Object.defineProperty(document,'hidden',{get:()=>d.hidden,configurable:true});
 Object.defineProperty(document,'fullscreenElement',{get:()=>d.fullscreen,configurable:true});
 Element.prototype.requestFullscreen=function(){d.fullscreenRequests++;if(d.mode==='fullscreen-denied')return Promise.reject(new Error('unsupported'));d.fullscreen=this;document.dispatchEvent(new Event('fullscreenchange'));return Promise.resolve()};
 document.exitFullscreen=()=>{d.fullscreen=null;document.dispatchEvent(new Event('fullscreenchange'));return Promise.resolve()};
 const token=()=>{const t=new EventTarget();t.released=false;t.release=()=>{if(!t.released){t.released=true;d.releases++;t.dispatchEvent(new Event('release'))}return Promise.resolve()};d.tokens.push(t);return t};
 Object.defineProperty(navigator,'wakeLock',{configurable:true,value:{request:()=>{d.requests++;if(d.mode==='denied')return Promise.reject(new Error('denied'));if(d.mode==='pending')return new Promise(resolve=>d.deferred.push(()=>resolve(token())));return Promise.resolve(token())}}});
})()'''
def context(browser,initial=None,owner=False,coach=False,mode='ok'):
 ctx=browser.new_context(viewport={'width':360,'height':640},timezone_id='Europe/Istanbul',accept_downloads=True,reduced_motion='reduce');contexts.append(ctx)
 ctx.route(cdn,lambda r:r.fulfill(body=library,content_type='application/javascript'));ctx.route('**/rest/v1/rpc/*',rpc)
 ctx.add_init_script(DEVICE_MOCK)
 ctx.add_init_script(f"deviceTest.mode={json.dumps(mode)};"+("Object.defineProperty(navigator,'wakeLock',{value:undefined,configurable:true});" if mode=='unsupported' else ''))
 if initial is not None:ctx.add_init_script(f"if(!localStorage.getItem('{KEY}'))localStorage.setItem('{KEY}',{json.dumps(json.dumps(initial))})")
 if owner:ctx.add_init_script(f"localStorage.setItem('yks-rpg-owner-token-v1',{json.dumps(TOKEN)})")
 page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
 page.clock.install(time=NOW);page.clock.pause_at(NOW+timedelta(seconds=1));page.goto(url+('#coach=synthetic-source-binding-coach' if coach else ''),wait_until='networkidle');daily(page);return page

def start(page,analysis=False):
 assert page.evaluate('(analysis)=>startStudyTimerForTask("paragraph","Paragraf",{analysis})',analysis)
def open_focus(page):
 page.locator('#studyTimerFocusOpen').click();expect(page.locator('#timerFocus')).to_be_visible()
def shrink(page):
 page.locator('#timerFocusClose').click();expect(page.locator('#timerFocus')).to_be_hidden()
def awake(page,held=True):expect(page.locator('#studyWakeStatus')).to_contain_text('Ekran açık tutuluyor' if held else 'Çalışırken')
def no_focus_overflow(page):
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 assert page.locator('#timerFocusClose').evaluate('el=>el.scrollWidth<=el.clientWidth&&el.scrollHeight<=el.clientHeight')
 assert page.locator('#timerFocusTime').evaluate('el=>{const r=el.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth}')

try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
  page=context(browser,fixture);expect(page).to_have_title('YKS RPG V3.112')
  base=non_timer(page);mechanics=game(page)
  expect(page.locator('#parkTimerFocusOpen')).to_be_disabled();assert park_row(page).locator('[data-park-focus]').count()==0
  park_row(page).get_by_role('button',name='▶ Başlat',exact=True).click();awake(page)
  expect(page.locator('#parkTimerFocusOpen')).to_be_enabled();expect(park_row(page).locator('[data-park-focus]')).to_be_visible()
  page.locator('#parkDailyPanel').screenshot(path='/tmp/yks-park-focus-button.png')
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
  expect(page.locator('#timerFocus')).to_be_hidden();assert page.evaluate('deviceTest.fullscreenRequests')==0
  before_open=state(page);page.locator('#parkTimerFocusOpen').click();expect(page.locator('#timerFocusTime')).to_have_text('20:00');assert state(page)==before_open
  assert page.evaluate('document.querySelector("main").inert&&document.fullscreenElement===document.getElementById("timerFocus")')
  advance(page,60);expect(page.locator('#timerFocusTime')).to_have_text('19:00')
  assert abs(float(page.locator('#timerFocusProgress').evaluate('el=>el.style.strokeDashoffset'))-5)<.01
  saved=state(page);shrink(page);assert state(page)==saved and page.evaluate('studyRunning()') is not None;awake(page)
  park_row(page).locator('[data-park-focus]').click();page.keyboard.press('Escape');expect(page.locator('#timerFocus')).to_be_hidden();assert not page.evaluate('document.querySelector("main").inert')
  open_focus(page);page.evaluate('document.exitFullscreen()');expect(page.locator('#timerFocus')).to_be_hidden()
  live=page.evaluate('studyRunning()');page.evaluate('navigateStudyDay("2026-12-15")');expect(page.locator('#parkTimerFocusOpen')).to_be_disabled()
  page.evaluate('navigateStudyDay(today())');expect(page.locator('#parkTimerFocusOpen')).to_be_enabled();assert page.evaluate('studyRunning()')==live
  print('PASS: Parkinson header and running-row entry points reuse the same timer; idle/future controls disabled and opening never mutates state.')
  page.evaluate('deviceTest.hidden=true;document.dispatchEvent(new Event("visibilitychange"))');assert page.evaluate('deviceTest.tokens.every(t=>t.released)')
  page.evaluate('deviceTest.hidden=false;document.dispatchEvent(new Event("visibilitychange"))');awake(page)
  saved=state(page);page.reload(wait_until='networkidle');assert state(page)==saved;expect(page.locator('#timerFocus')).to_be_hidden();awake(page)
  open_focus(page);advance(page,19*60)
  expect(page.locator('#timerFocusTime')).to_have_text('00:00');expect(page.locator('#timerFocusBadge')).to_have_text('Tamamlandı')
  assert page.evaluate('studyRunning()') is None and state(page)['studyTimer']['sessions'][-1]['seconds']==1200
  assert non_timer(page)==base and game(page)==mechanics
  shrink(page);awake(page,False);assert page.evaluate('deviceTest.tokens.every(t=>t.released)')
  print('PASS: 20:00 ->19:00 ->00:00 real budget, exact existing deadline, no auto-fullscreen, tap/Escape/native exit only shrink; XP/checks/Rank/Boss/streak/quest unchanged; reload retains timer; wake release/reacquire and stop release.')

  analysis=context(browser,fixture);start(analysis,True);park_row(analysis).locator('[data-park-focus]').click();advance(analysis,75)
  expect(analysis.locator('#timerFocusCaption')).to_have_text('YANLIŞ ANALİZİ');expect(analysis.locator('#timerFocusTime')).to_have_text('01:15');shrink(analysis)
  analysis.locator('#studyTimerPause').click();open_focus(analysis);advance(analysis,30)
  expect(analysis.locator('#timerFocusCaption')).to_have_text('MOLA SÜRESİ');assert analysis.evaluate('runningStudySeconds()')==75
  shrink(analysis);analysis.locator('#studyTimerPause').click();open_focus(analysis);expect(analysis.locator('#timerFocusTime')).to_have_text('01:15')
  shrink(analysis);analysis.locator('#studyTimerStop').click()
  assert analysis.evaluate('startStudyBreak("short")');open_focus(analysis);expect(analysis.locator('#timerFocusTime')).to_have_text('05:00');advance(analysis,310)
  expect(analysis.locator('#timerFocusCaption')).to_have_text('MOLA AŞIMI');expect(analysis.locator('#timerFocusTime')).to_have_text('+00:10');assert analysis.evaluate('studyBreakRunning()') is not None
  shrink(analysis);analysis.locator('#studyBreakEnd').click();awake(analysis,False)
  makeup=context(browser,fixture);start(makeup);advance(makeup,1200);start(makeup);assert makeup.evaluate('studyRunning().parkMode')=='makeup'
  park_row(makeup).locator('[data-park-focus]').click();advance(makeup,125);expect(makeup.locator('#timerFocusCaption')).to_have_text('TELAFİ SÜRESİ');expect(makeup.locator('#timerFocusTime')).to_have_text('02:05')
  print('PASS: analysis/makeup show elapsed; free pause freezes work; structured break countdown and silent overrun continue independently.')

  long=copy.deepcopy(fixture);long['studyTimer']['parkBudgets'][DAY]['paragraph']=120
  tablet=context(browser,long);start(tablet);tablet.evaluate('studyRunning().label="Fonksiyonlar · Çok uzun bir kaynak ve ders adı · Bölüm testleri ve yanlış analizi"');open_focus(tablet)
  expect(tablet.locator('#timerFocusTime')).to_have_text('02:00:00')
  for width,height in [(360,640),(360,800),(768,1024),(1280,800),(800,360)]:
   tablet.set_viewport_size({'width':width,'height':height});no_focus_overflow(tablet)
  tablet.set_viewport_size({'width':360,'height':800});tablet.screenshot(path='/tmp/yks-focus-mobile.png')
  tablet.set_viewport_size({'width':768,'height':1024});tablet.screenshot(path='/tmp/yks-focus-tablet.png')
  shrink(tablet);tablet.evaluate('stopStudyTimer();state.studyTimer.sessions=[];state.studyTimer.parkBudgets[today()].paragraph=20;render()');start(tablet);tablet.locator('#parkTimerFocusOpen').click();advance(tablet,65)
  tablet.screenshot(path='/tmp/yks-focus-refined-tablet.png');tablet.set_viewport_size({'width':360,'height':800});tablet.screenshot(path='/tmp/yks-focus-refined-mobile.png')
  print('PASS: long task names / HH:MM:SS fit 360px portrait, 768px tablet, 1280px desktop and 800x360 landscape without overflow.')

  denied=context(browser,fixture,mode='denied');start(denied);expect(denied.locator('#studyWakeStatus')).to_contain_text('açık tutulamadı');advance(denied,5)
  assert denied.evaluate('deviceTest.requests')==1
  denied.evaluate('deviceTest.mode="ok"');denied.locator('#studyWakeRetry').click();awake(denied)
  denied.evaluate('deviceTest.tokens.at(-1).release()');expect(denied.locator('#studyWakeRetry')).to_be_visible();advance(denied,3);assert denied.evaluate('deviceTest.requests')==2
  denied.locator('#studyWakeRetry').click();awake(denied)
  unsupported=context(browser,fixture,mode='unsupported');start(unsupported);open_focus(unsupported);expect(unsupported.locator('#timerFocusWake')).to_contain_text('desteklemiyor');shrink(unsupported)
  fallback=context(browser,fixture,mode='fullscreen-denied');start(fallback);open_focus(fallback);assert fallback.evaluate('document.fullscreenElement') is None;advance(fallback,10);expect(fallback.locator('#timerFocusTime')).to_have_text('19:50');shrink(fallback)
  pending=context(browser,fixture,mode='pending');start(pending);pending.locator('#studyTimerStop').click();pending.evaluate('deviceTest.deferred.shift()()');assert pending.evaluate('deviceTest.tokens.every(t=>t.released)')
  pending2=context(browser,fixture,mode='pending');start(pending2);pending2.evaluate('deviceTest.hidden=true;document.dispatchEvent(new Event("visibilitychange"))');pending2.evaluate('deviceTest.hidden=false;document.dispatchEvent(new Event("visibilitychange"))');pending2.evaluate('deviceTest.mode="ok";deviceTest.deferred.shift()()');awake(pending2)
  assert pending2.evaluate('deviceTest.requests')==2 and pending2.evaluate('deviceTest.tokens[0].released')
  print('PASS: unsupported/denied wake lock, manual retry, system release, no denial loop, pending request after stop/visibility race, fullscreen rejection fallback.')

  owner=context(browser,fixture,owner=True);start(owner);advance(owner,10);owner.wait_for_timeout(1800)
  assert 'save_yks_rpg_state' in calls
  cloud=state(owner);coach=context(browser,coach=True);before=state(coach)
  assert coach.evaluate('COACH_MODE');assert coach.evaluate('deviceTest.requests')==0
  expect(coach.locator('#studyTimerFocusOpen')).to_be_enabled();expect(coach.locator('#parkTimerFocusOpen')).to_be_enabled();coach.locator('#parkTimerFocusOpen').click();awake(coach);shrink(coach)
  park_row(coach).locator('[data-park-focus]').click();shrink(coach)
  assert state(coach)==before and coach.evaluate('studyRunning()') is not None
  assert coach.evaluate('deviceTest.tokens.every(t=>t.released)')
  expect(coach.locator('#studyTimerStop')).to_be_disabled()
  # Real import/export continues to carry only the existing timer data.
  export=context(browser,fixture);start(export);advance(export,15);export.locator('#studyTimerStop').click();saved=state(export);restore_json(export,saved)
  assert 'timerFocus' not in saved and 'timerWakeLock' not in saved
  assert not errors,errors
  print('PASS: owner cloud JSON unchanged, coach view-only with no automatic wake, export/import retain timers and no UI-only fields; no JavaScript errors.')
  browser.close()
finally:
 for ctx in contexts:
  try:ctx.close()
  except Exception:pass
 server.shutdown()
