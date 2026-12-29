"""Manual question-count notes for current and carried Parkinson makeup, without unit/XP conversion."""
import argparse,copy,functools,http.server,json,shutil,threading,urllib.request
from datetime import datetime,timedelta,timezone
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--supabase-js',type=Path);args=parser.parse_args()
root=Path(__file__).resolve().parents[1];cdn='https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2'
library=args.supabase_js.read_bytes() if args.supabase_js else urllib.request.urlopen(cdn,timeout=30).read()
KEY='yks-xp-final-v1';DAY='2026-12-14';PAST='2026-12-13';NEXT='2026-12-15';TOKEN='synthetic-source-binding-owner-1234567'
NOW=datetime(2026,12,14,6,tzinfo=timezone.utc)
def book(id,unit='section',subject='geo',completed=0):
    return {'id':id,'name':id.upper(),'subject':subject,'progressUnit':unit,'totalUnits':12,'completedUnits':completed,'createdAt':PAST,
            'progressUpdatedAt':DAY,'sourceTrack':{'base':0,'baseDay':PAST,'days':{DAY:completed} if completed else {}}}
fixture={'checks':{'2026-10-05|tyt':True,'2026-12-12|extra:bio':True},'rests':{},'balanceReset':{'id':'2026-12-17-balance-only','offset':0},
 'weekPlans':{'2026-12-07':{PAST:['geo']},DAY:{DAY:['geo'],NEXT:['geo']}},'planNotes':{DAY:{'geo':'Fonksiyonlar konu anlatımı'},PAST:{'geo':'Eski plan notu'}},
 'questionVault':{'books':[book('lesson'),book('pages','page'),book('other','section','physics')],'questions':[]},
 'studyTimer':{'running':None,'sessions':[{'id':'kept-timer','day':DAY,'startedAt':DAY+'T06:00:00Z','endedAt':DAY+'T06:10:00Z','seconds':600,'label':'Geometri','taskKey':'geo'}]}}
accept_dialog=True;cloud=copy.deepcopy(fixture);contexts=[];errors=[];calls=[]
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
def context(browser,initial=None,owner=False,coach=False):
    ctx=browser.new_context(viewport={'width':360,'height':900},timezone_id='Europe/Istanbul',accept_downloads=True,reduced_motion='reduce');contexts.append(ctx)
    ctx.route(cdn,lambda r:r.fulfill(body=library,content_type='application/javascript'));ctx.route('**/rest/v1/rpc/*',rpc)
    if initial is not None:ctx.add_init_script(f"if(!localStorage.getItem('{KEY}'))localStorage.setItem('{KEY}',{json.dumps(json.dumps(initial))})")
    if owner:ctx.add_init_script(f"localStorage.setItem('yks-rpg-owner-token-v1',{json.dumps(TOKEN)})")
    page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept() if accept_dialog else d.dismiss())
    page.clock.install(time=NOW);page.clock.pause_at(NOW+timedelta(seconds=1));page.goto(url+('#coach=synthetic-source-binding-coach' if coach else ''),wait_until='networkidle')
    plan(page);return page
def plan(page):
    page.locator('[data-tab="planTab"]').click();page.locator('#planWeek').fill(DAY);page.locator('#planWeek').dispatch_event('change')
def row(page,day=DAY):return page.locator(f'.planCard[data-date="{day}"] .planRow').first
def state(page):return page.evaluate('state')
def game(page):return page.evaluate('({xp:totals(),rank:rankWeights(today()),boss:boss(),streak:currentAndBestStreak(),quest:weekQuestStatus(monday(today()))})')
def no_overflow(page):
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    for modal in page.locator('dialog[open]').all():assert modal.evaluate('el=>el.scrollWidth<=el.clientWidth')

fixture={'checks':{},'rests':{},'balanceReset':{'id':'2026-12-27-balance-only','offset':0},
 'weekPlans':{'2026-12-07':{PAST:[]},DAY:{DAY:['geo','physics'],NEXT:[]}},
 'sourcePlans':{DAY+'|geo':{'bookId':'tests','bookName':'Geometri Testleri','unit':'test','target':3,'days':{DAY:1}}},
 'planNotes':{DAY:{'geo':'Eksik kalan soruları telafi et'}},
 'questionVault':{'books':[{'id':'tests','name':'Geometri Testleri','subject':'geo','progressUnit':'test','totalUnits':30,'completedUnits':1,'createdAt':PAST,'progressUpdatedAt':DAY,'sourceTrack':{'base':0,'baseDay':PAST,'days':{DAY:1}}}],'questions':[]},
 'studyTimer':{'running':None,'sessions':[{'id':'used-budget','day':DAY,'startedAt':DAY+'T05:00:00Z','endedAt':DAY+'T05:20:00Z','seconds':1200,'label':'Geometri Testleri · 3 test','taskKey':'geo'}],'parkBudgets':{DAY:{'geo':20,'physics':30}}}}
cloud=copy.deepcopy(fixture)
def daily(page):page.locator('[data-tab="daily"]').click()
def pool_row(page,key='geo'):return page.locator(f'#parkDailyPanel .parkRow[data-park-key="{key}"]')
def remaining_input(page,key='geo'):return pool_row(page,key).locator('.parkRemainingForm input')
def save_note(page,value,key='geo'):
 remaining_input(page,key).fill(str(value));pool_row(page,key).locator('.parkRemainingForm').get_by_role('button',name='Kaydet',exact=True).click()
def rest_state(page):return page.evaluate('Object.fromEntries(Object.entries(state).filter(([k])=>k!=="studyTimer"))')
def advance(page,seconds):page.clock.fast_forward(seconds*1000)
def restore_json(page,saved):
 page.locator('[data-tab="backupTab"]').click()
 with page.expect_download() as d:page.locator('#export').click()
 backup=json.loads(Path(d.value.path()).read_text());assert backup['state']==saved
 page.locator('#import').set_input_files({'name':'questions.json','mimeType':'application/json','buffer':json.dumps(backup).encode()})
 assert state(page)==saved
 daily(page)

try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
  page=context(browser,fixture);daily(page);expect(page).to_have_title('YKS RPG V3.111')
  before=state(page);mechanics=game(page);non_timer=rest_state(page)
  expect(pool_row(page)).to_contain_text('2 test kaldı')
  expect(pool_row(page,'physics').locator('.parkRemainingForm')).to_have_count(0)
  expect(remaining_input(page)).to_have_value('')
  save_note(page,17)
  expect(pool_row(page)).to_contain_text('17 soru kaldı')
  assert '2 test kaldı' not in pool_row(page).inner_text()
  assert state(page)['studyTimer']['parkRemainingQuestions']=={DAY:{'geo':17}}
  assert game(page)==mechanics and rest_state(page)==non_timer
  assert state(page)['studyTimer']['sessions']==before['studyTimer']['sessions'] and state(page)['studyTimer']['running'] is None
  assert state(page)['sourcePlans'][DAY+'|geo']['unit']=='test' and state(page)['sourcePlans'][DAY+'|geo']['target']==3
  saved=state(page);page.reload(wait_until='networkidle');assert state(page)==saved;daily(page)
  expect(remaining_input(page)).to_have_value('17');restore_json(page,saved)
  print('PASS: pool accepts 17 questions instead of 2 tests; actual units/progress/book/XP/Rank/Boss/streak/quest/timer records unchanged; reload and real JSON round-trip retain the note.')

  save_note(page,0);expect(pool_row(page)).to_contain_text('0 soru kaldı')
  assert not page.evaluate('parkDone(today(),"geo")') and game(page)==mechanics
  saved=state(page);page.reload(wait_until='networkidle');assert state(page)==saved;daily(page);expect(remaining_input(page)).to_have_value('0')
  save_note(page,'');expect(pool_row(page)).to_contain_text('2 test kaldı')
  assert state(page)['studyTimer']['parkRemainingQuestions']=={}
  for invalid in [-1,1.5,10001]:
   before=state(page);save_note(page,invalid);assert state(page)==before
   expect(pool_row(page).locator('.parkRemainingStatus')).to_be_visible()
  assert not page.evaluate('parkSetRemainingQuestions(today(),"physics",5)')
  assert not page.evaluate('parkSetRemainingQuestions("2026-12-15","geo",5)')
  save_note(page,9)
  print('PASS: zero is preserved without completing or awarding XP; blank restores native units; negative/fraction/oversize values and main/future task writes are rejected without mutation.')

  pool_row(page).get_by_role('button',name='Telafiye başla',exact=True).click();advance(page,60);run=page.evaluate('studyRunning()')
  save_note(page,8)
  assert page.evaluate('studyRunning()')==run and page.evaluate('runningStudySeconds()')==60
  pool_row(page).locator('.parkAnalysisChoice input').check();advance(page,30);page.locator('#studyTimerStop').click()
  assert page.evaluate('parkSpent(today(),"geo")')==1260 and page.evaluate('parkAnalysisSpent(today(),"geo")')==30
  assert page.evaluate('studyDaySeconds(today(),false)')==1290
  assert game(page)==mechanics and state(page)['studyTimer']['parkRemainingQuestions'][DAY]['geo']==8
  for width,height in [(360,640),(768,1024),(360,900)]:
   page.set_viewport_size({'width':width,'height':height});no_overflow(page)
   assert pool_row(page).evaluate('(el)=>el.scrollWidth<=el.clientWidth')
  pool_row(page).scroll_into_view_if_needed();page.screenshot(path='/tmp/yks-makeup-questions-360.png')
  assert page.evaluate('sourcePlanChange(today(),"geo",1,today())')
  assert page.evaluate('parkRemainingWork(today(),"geo")')=='8 soru'
  assert page.evaluate('sourcePlanChange(today(),"geo",1,today())')
  assert page.evaluate('parkRemainingWork(today(),"geo")')=='0 soru'
  assert page.evaluate('sourcePlanChange(today(),"geo",-1,today())')
  expect(remaining_input(page)).to_have_value('8')
  print('PASS: editing count while running never restarts timer; makeup/analysis remain separate and measured once; test completion is explicit, count is manual, undo keeps last count; 360px/tablet layout fits.')

  old=copy.deepcopy(fixture);old['weekPlans']['2026-12-07'][PAST]=['geo'];old['weekPlans'][DAY][DAY]=['physics']
  old['sourcePlans']={PAST+'|geo':{'bookId':'tests','bookName':'Geometri Testleri','unit':'test','target':3,'days':{PAST:1}}}
  old['studyTimer']['sessions'][0].update({'day':PAST,'startedAt':PAST+'T05:00:00Z','endedAt':PAST+'T05:20:00Z'})
  old['studyTimer']['parkBudgets']={PAST:{'geo':20},DAY:{'physics':30}}
  old['studyTimer']['parkRemainingQuestions']={PAST:{'geo':17}}
  old['questionVault']['books'][0]['sourceTrack']={'base':0,'baseDay':PAST,'days':{PAST:1}}
  carried=context(browser,old);daily(carried);key='makeup:'+PAST+'|geo'
  expect(remaining_input(carried,key)).to_have_value('17');save_note(carried,12,key)
  assert state(carried)['studyTimer']['parkRemainingQuestions']=={PAST:{'geo':12}}
  carried.clock.set_system_time(NOW+timedelta(days=1));carried.evaluate('selected=today();render()')
  expect(remaining_input(carried,key)).to_have_value('12')
  assert carried.evaluate('parkRemainingWork(today(),"makeup:2026-12-13|geo")')=='12 soru'
  snapshot=state(carried);assert carried.evaluate('ownerRemovePlan("2026-12-13",["geo"],true)')
  after=state(carried);assert after['studyTimer']['parkRemainingQuestions']=={}
  assert after['planHistory'][-1]['record']['parkRemainingQuestions']=={PAST:{'geo':12}}
  assert after['manualPlanBackups'][0]['parkRemainingQuestions']=={PAST:{'geo':12}}
  assert after['questionVault']==snapshot['questionVault']
  saved=state(carried);carried.reload(wait_until='networkidle');assert state(carried)==saved
  print('PASS: yesterday/older carry uses one original question count across dates; removing original cleans active note but archives and backs it up without changing book progress.')

  scheduled=copy.deepcopy(old);sourcekey='source:'+PAST+'|geo';alias='makeup:'+PAST+'|'+sourcekey
  scheduled['studyTimer']['sessions'][0]['taskKey']=sourcekey
  scheduled['studyTimer']['parkBudgets'][PAST]={sourcekey:20};scheduled['studyTimer']['parkRemainingQuestions']={}
  scheduled['sourceSchedules']={PAST+'|geo':{'baseDays':{},'days':{PAST:2,DAY:1},'history':{}}}
  quota=context(browser,scheduled);daily(quota);before=state(quota)
  save_note(quota,11,alias)
  assert state(quota)['studyTimer']['parkRemainingQuestions']=={PAST:{sourcekey:11}}
  assert state(quota)['sourceSchedules']==before['sourceSchedules'] and state(quota)['sourcePlans']==before['sourcePlans']
  assert quota.evaluate('sourcePlanChange("2026-12-13","geo",1,today(),"makeup:2026-12-13|source:2026-12-13|geo")')
  assert quota.evaluate('parkRemainingWork(today(),"makeup:2026-12-13|source:2026-12-13|geo")')=='0 soru'
  assert quota.evaluate('sourceAllocation("2026-12-13","geo",today()).done')==0
  saved=state(quota);restore_json(quota,saved)
  print('PASS: scheduled quota notes bind original quota identity, never change source allocation; actual unit progress stays independent and JSON retains both note and cross-day ledger.')

  cloud=copy.deepcopy(fixture);owner=context(browser,owner=True);daily(owner);save_note(owner,23)
  owner.evaluate('syncToCloud(false)')
  assert cloud['studyTimer']['parkRemainingQuestions']=={DAY:{'geo':23}}
  second=context(browser,owner=True);daily(second);expect(remaining_input(second)).to_have_value('23')
  coach=context(browser,coach=True);daily(coach);before=state(coach)
  expect(remaining_input(coach)).to_have_value('23');expect(remaining_input(coach)).to_be_disabled()
  expect(pool_row(coach).locator('.parkRemainingForm button')).to_be_disabled()
  assert not coach.evaluate('parkSetRemainingQuestions(today(),"geo",7)') and state(coach)==before
  assert owner.evaluate('vaultMondayExempt("2026-12-28")')
  assert state(owner)['balanceReset']['id']=='2026-12-27-balance-only'
  assert not errors,errors
  print('PASS: existing Supabase JSON/second owner/coach carry question notes; coach sees read-only values; latest Monday exemption and balance-reset marker preserved; no new schema/key or JS errors.')
  browser.close()
finally:server.shutdown()
