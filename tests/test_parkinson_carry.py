"""Previous-day Parkinson makeup uses original goals and actual-day timer/progress records."""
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

fixture={'checks':{},'rests':{},'balanceReset':{'id':'2026-12-17-balance-only','offset':0},
 'weekPlans':{'2026-12-07':{PAST:['paragraph','geo']},DAY:{DAY:['physics'],NEXT:[]}},
 'planNotes':{PAST:{'paragraph':'Dünün 20 paragraf sorusu','geo':'Kalan sayfalar'}},
 'sourcePlans':{PAST+'|geo':{'bookId':'pages','bookName':'PAGES','unit':'page','target':4,'days':{PAST:1}}},
 'questionVault':{'books':[{'id':'pages','name':'PAGES','subject':'geo','progressUnit':'page','totalUnits':20,'completedUnits':1,'createdAt':PAST,'progressUpdatedAt':PAST,'sourceTrack':{'base':0,'baseDay':PAST,'days':{PAST:1}}}],'questions':[]},
 'studyTimer':{'running':None,'sessions':[
   {'id':'yesterday-paragraph','day':PAST,'startedAt':PAST+'T06:00:00Z','endedAt':PAST+'T06:20:00Z','seconds':1200,'label':'Paragraf soru çözümü','taskKey':'paragraph'},
   {'id':'yesterday-geo','day':PAST,'startedAt':PAST+'T07:00:00Z','endedAt':PAST+'T07:10:00Z','seconds':600,'label':'PAGES · 4 sayfa','taskKey':'geo'}],
  'parkBudgets':{PAST:{'paragraph':20,'geo':10},DAY:{'physics':30}}}}
cloud=copy.deepcopy(fixture)

def daily(page):page.locator('[data-tab="daily"]').click()
def advance(page,seconds):page.clock.fast_forward(seconds*1000)
def carry_row(page,key):return page.locator(f'.parkRow[data-park-key="{key}"]')
def non_timer(page):return page.evaluate('Object.fromEntries(Object.entries(state).filter(([k])=>k!=="studyTimer"))')
def restore_json(page,saved):
 page.locator('[data-tab="backupTab"]').click()
 with page.expect_download() as d:page.locator('#export').click()
 backup=json.loads(Path(d.value.path()).read_text());assert backup['state']==saved
 page.locator('#import').set_input_files({'name':'carry.json','mimeType':'application/json','buffer':json.dumps(backup).encode()})
 assert state(page)==saved
 daily(page)
def change(page,day,slot,delta,workDay,key=''):
 return page.evaluate('([d,s,n,w,k])=>sourcePlanChange(d,s,n,w,k)',[day,slot,delta,workDay,key])

try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
  paragraph='makeup:'+PAST+'|paragraph';geo='makeup:'+PAST+'|geo'
  page=context(browser,fixture);daily(page);expect(page).to_have_title('YKS RPG V3.107')
  before=state(page);xp=page.evaluate('baseEarned()');today_rank=page.evaluate('rankWeights(today())')
  expect(page.locator('#parkDailyPanel')).to_contain_text('Önceki günlerden kalanlar')
  assert len(page.evaluate('parkCarryItems(today())'))==2
  expect(carry_row(page,paragraph)).to_contain_text('13 Aralık 2026')
  carry_row(page,paragraph).get_by_role('button',name='Telafiye başla',exact=True).click()
  run=page.evaluate('studyRunning()');assert run['day']==DAY and run['taskKey']==paragraph and run['parkMode']=='makeup'
  assert not page.evaluate('startStudyTimerForTask("physics","Fizik")')
  advance(page,60);page.locator('#studyTimerPause').click();advance(page,30)
  saved=state(page);page.reload(wait_until='networkidle');assert state(page)==saved;daily(page)
  page.locator('#studyTimerPause').click();advance(page,90);page.locator('#studyTimerStop').click()
  assert page.evaluate('studyDaySeconds(today(),false)')==150
  assert page.evaluate('studyDaySeconds("2026-12-13",false)')==1800
  assert page.evaluate('studyBreakSeconds(today(),false)')==30
  assert state(page)['studyTimer']['sessions'][:2]==before['studyTimer']['sessions']
  assert non_timer(page)=={k:v for k,v in before.items() if k!='studyTimer'}
  assert page.evaluate('baseEarned()')==xp and page.evaluate('rankWeights(today())')==today_rank
  carry_row(page,paragraph).locator('.parkAnalysisChoice input').check();advance(page,30);page.locator('#studyTimerStop').click()
  assert page.evaluate('studyDaySeconds(today(),false)')==180
  assert page.evaluate('studySubjectSummary(today()).find(x=>x.label.includes("Paragraf")).weekSeconds')==180
  assert page.evaluate('parkAnalysisSpent(today(),"makeup:2026-12-13|paragraph")')==30
  assert state(page)['studyTimer']['sessions'][-1]['parkMode']=='analysis'
  assert state(page)['weekPlans']==before['weekPlans'] and state(page)['sourcePlans']==before['sourcePlans']
  print('PASS: yesterday pool appears today; shared makeup/analysis clock records only today, pause/reload excludes break, original records/plan/Rank/XP preserved and weekly subject totals include only actual dates.')

  carry_row(page,paragraph).get_by_role('button',name='✓ Asıl görevi tamamla',exact=True).click()
  assert page.evaluate('isDone("2026-12-13","paragraph")')
  assert not page.evaluate('plannedTasks(today()).includes("paragraph")')
  assert page.evaluate('taskEarnedXP("2026-12-13","paragraph")')==page.evaluate('taskXP("2026-12-13","paragraph")')
  earned=page.evaluate('baseEarned()');assert not page.evaluate('parkCarrySetDone("makeup:2026-12-13|paragraph",true)')
  assert page.evaluate('baseEarned()')==earned
  expect(carry_row(page,paragraph).locator('.parkAnalysisChoice input')).to_be_enabled()
  saved=state(page);restore_json(page,saved)
  page.clock.set_system_time(NOW+timedelta(days=1));page.evaluate('selected=today();render()')
  assert not page.evaluate('parkCarryItems(today()).some(x=>x.key==="makeup:2026-12-13|paragraph")')
  assert page.evaluate('parkCarryItems(today()).some(x=>x.key==="makeup:2026-12-13|geo")')
  print('PASS: completion closes the original goal once, creates no current-day duplicate, persists JSON; completed item clears on the next day while older unfinished work remains available.')

  source=context(browser,fixture);daily(source);expect(carry_row(source,geo)).to_contain_text('Kalan sayfalar');old=state(source);carry_row(source,geo).get_by_role('button',name='Telafiye başla',exact=True).click();advance(source,60)
  carry_row(source,geo).get_by_role('button',name='+1',exact=True).click()
  assert state(source)['sourcePlans'][PAST+'|geo']['days']=={PAST:1,DAY:1}
  assert state(source)['questionVault']['books'][0]['sourceTrack']['days']=={PAST:1,DAY:1}
  assert state(source)['questionVault']['books'][0]['completedUnits']==2
  carry_row(source,geo).get_by_role('button',name='Bitir',exact=True).click()
  assert source.evaluate('studyRunning()') is None
  assert state(source)['sourcePlans'][PAST+'|geo']['days']=={PAST:1,DAY:3}
  assert source.evaluate('isDone("2026-12-13","geo")')
  carry_row(source,geo).get_by_role('button',name='−1',exact=True).click()
  assert state(source)['sourcePlans'][PAST+'|geo']['days']=={PAST:1,DAY:2}
  assert not source.evaluate('isDone("2026-12-13","geo")')
  assert state(source)['weekPlans']==old['weekPlans'] and source.evaluate('studyDaySeconds(today(),false)')==60
  saved=state(source);source.reload(wait_until='networkidle');assert state(source)==saved
  print('PASS: source page progress/finish/undo uses original task and book, writes actual today with yesterday units unchanged, grants only original XP and preserves timer/reload data.')

  # A missed scheduled quota must not consume today's independently planned quota.
  scheduled=copy.deepcopy(fixture);oldkey='source:'+PAST+'|geo';alias='makeup:'+PAST+'|'+oldkey
  scheduled['studyTimer']['parkBudgets'][PAST]={'paragraph':20,oldkey:10}
  scheduled['studyTimer']['sessions'][1]['taskKey']=oldkey
  scheduled['sourceSchedules']={PAST+'|geo':{'baseDays':{},'days':{PAST:2,DAY:2},'history':{}}}
  quota=context(browser,scheduled);daily(quota);old=state(quota)
  carry_row(quota,alias).get_by_role('button',name='Telafiye başla',exact=True).click();advance(quota,60)
  blocked=quota.evaluate('buildRecoveryPlan(["2026-12-13|geo"],"2026-12-15","2026-12-17")');assert 'error' in blocked
  carry_row(quota,alias).get_by_role('button',name='+1',exact=True).click()
  assert quota.evaluate('sourceAllocation("2026-12-13","geo","2026-12-13").done')==2
  assert quota.evaluate('sourceAllocation("2026-12-13","geo",today()).done')==0
  assert state(quota)['sourcePlans'][PAST+'|geo']['days']=={PAST:1,DAY:1}
  assert state(quota)['sourceSchedules'][PAST+'|geo']['makeupDays']=={PAST:{DAY:1}}
  assert not change(quota,PAST,'geo',-2,PAST)
  assert change(quota,PAST,'geo',1,DAY)
  assert quota.evaluate('sourceAllocation("2026-12-13","geo",today()).done')==1
  assert change(quota,PAST,'geo',-1,DAY,alias)
  assert quota.evaluate('sourceAllocation("2026-12-13","geo","2026-12-13").done')==1
  assert quota.evaluate('sourceAllocation("2026-12-13","geo",today()).done')==1
  assert change(quota,PAST,'geo',1,DAY,alias)
  saved=state(quota);quota.reload(wait_until='networkidle');assert state(quota)==saved;restore_json(quota,saved)
  assert quota.evaluate('sourceAllocation("2026-12-13","geo",today()).done')==1
  assert change(quota,PAST,'geo',1,DAY)
  assert quota.evaluate('isDone("2026-12-13","geo")')
  assert not change(quota,PAST,'geo',1,DAY,alias)
  assert quota.evaluate('taskEarnedXP("2026-12-13","geo")')==quota.evaluate('taskXP("2026-12-13","geo")')
  assert state(quota)['questionVault']['books'][0]['sourceTrack']['days']=={PAST:1,DAY:3}
  print('PASS: missed quota ledger credits only yesterday quota while recording actual today; independent today quota, +/− bounds, original XP, book progress, active-timer reschedule guard, reload/JSON all correct.')

  rescheduled=context(browser,scheduled);daily(rescheduled)
  assert change(rescheduled,PAST,'geo',1,DAY,alias)
  fresh=rescheduled.evaluate('buildRecoveryPlan(["2026-12-13|geo"],"2026-12-15","2026-12-17")');assert not fresh.get('error')
  assert rescheduled.evaluate('p=>applyRecoveryPlan(p)',fresh)
  sc=state(rescheduled)['sourceSchedules'][PAST+'|geo'];assert sc['history'][PAST]['done']==2 and 'makeupDays' not in sc
  assert not rescheduled.evaluate('parkCarryItems(today()).some(x=>x.key==="makeup:2026-12-13|source:2026-12-13|geo")')
  saved=state(rescheduled);rescheduled.reload(wait_until='networkidle');assert state(rescheduled)==saved
  assert state(rescheduled)['sourceSchedules'][PAST+'|geo']['history'][PAST]['done']==2
  print('PASS: re-distribution folds actual makeup into baseline and preserves old quota credit through normalization, without duplicate carry after routing remaining work elsewhere.')

  removed=context(browser,scheduled);daily(removed)
  carry_row(removed,alias).get_by_role('button',name='Telafiye başla',exact=True).click();advance(removed,20)
  books=state(removed)['questionVault'];assert removed.evaluate('ownerRemovePlan("2026-12-13",["geo"],true)')
  assert removed.evaluate('studyRunning()') is None and removed.evaluate('studyDaySeconds(today(),false)')==20
  assert state(removed)['questionVault']==books
  assert not removed.evaluate('parkCarryItems(today()).some(x=>x.key==="makeup:2026-12-13|source:2026-12-13|geo")')
  print('PASS: editing/removing original goal saves active carry timer and removes dangling pool reference, retaining source history.')

  # Previous transfer entry resolves to its original owner day, not the context or today.
  transferred=copy.deepcopy(fixture);origin='2026-12-12';tkey='transfer:'+origin+'|geo';talias='makeup:'+PAST+'|'+tkey
  transferred['weekPlans']['2026-12-07'][origin]=['geo'];transferred['weekPlans']['2026-12-07'][PAST]=['paragraph']
  transferred['sourcePlans']={};transferred['transfers']={origin+'|geo':{'from':origin,'to':PAST,'slot':'geo','baseline':0}}
  transferred['studyTimer']['parkBudgets'][PAST]={'paragraph':20,tkey:10};transferred['studyTimer']['sessions'][1]['taskKey']=tkey
  trans=context(browser,transferred);daily(trans);assert trans.evaluate('parkCarryItems(today()).some(x=>x.key==="makeup:2026-12-13|transfer:2026-12-12|geo")')
  carry_row(trans,talias).get_by_role('button',name='Telafiye başla',exact=True).click();advance(trans,10)
  carry_row(trans,talias).get_by_role('button',name='✓ Asıl görevi tamamla',exact=True).click()
  assert trans.evaluate('isDone("2026-12-12","geo")') and not trans.evaluate('plannedTasks(today()).includes("geo")')
  assert state(trans)['studyTimer']['sessions'][-1]['day']==DAY
  print('PASS: prior transfer makeup resolves original goal identity and XP date while recording actual-day time, without copying a plan task.')

  # An empty current plan must still show yesterday's pool; future contexts stay locked.
  empty=copy.deepcopy(fixture);empty['weekPlans'][DAY][DAY]=[];empty['studyTimer']['parkBudgets'].pop(DAY)
  no_plan=context(browser,empty);daily(no_plan);expect(no_plan.locator('#parkDailyPanel')).to_be_visible()
  assert no_plan.evaluate('parkItem(today(),"makeup:2026-12-13|paragraph")')
  no_plan.evaluate('selected="2026-12-15";render()')
  assert not no_plan.evaluate('startStudyTimerForTask("makeup:2026-12-13|paragraph","Paragraf")')
  for width,height in [(360,640),(768,1024),(360,900)]:
   source.set_viewport_size({'width':width,'height':height});no_overflow(source)
  daily(source);carry_row(source,geo).scroll_into_view_if_needed();source.screenshot(path='/tmp/yks-previous-makeup-360.png')
  print('PASS: prior pool works with no current tasks/budgets, stays locked on future day, and fits 360px/tablet viewport.')

  cloud=copy.deepcopy(fixture);owner=context(browser,owner=True);daily(owner)
  carry_row(owner,geo).get_by_role('button',name='Telafiye başla',exact=True).click();advance(owner,15)
  assert change(owner,PAST,'geo',1,DAY,geo);owner.locator('#studyTimerStop').click();owner.evaluate('syncToCloud(false)')
  second=context(browser,owner=True);assert state(second)['sourcePlans'][PAST+'|geo']['days']=={PAST:1,DAY:1}
  assert state(second)['studyTimer']['sessions'][-1]['taskKey']==geo
  coach=context(browser,coach=True);daily(coach);before=state(coach)
  expect(carry_row(coach,geo).get_by_role('button',name='Telafiye başla',exact=True)).to_be_disabled()
  assert not coach.evaluate('parkCarrySetDone("makeup:2026-12-13|paragraph",true)')
  assert not change(coach,PAST,'geo',1,DAY,geo)
  assert not coach.evaluate('startStudyTimerForTask("makeup:2026-12-13|geo","Geo")')
  assert state(coach)==before and not errors,errors
  print('PASS: existing cloud JSON carries original progress and actual-day carry sessions to second owner device; coach sees pool but cannot start, complete or edit; no schema/key changes or JS errors.')
  browser.close()
finally:server.shutdown()
