"""Wrong-analysis phase reuses the Parkinson timer without XP or solve-budget changes."""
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

try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
  page=context(browser,fixture);daily(page);expect(page).to_have_title('YKS RPG V3.107')
  mechanics=game(page);before=non_timer(page);initial_sessions=state(page)['studyTimer']['sessions']
  assert park_row(page).locator('.parkRowActions').evaluate('(el)=>el.children[0].tagName==="LABEL"&&el.children[1].tagName==="BUTTON"')
  park_row(page).get_by_role('button',name='▶ Başlat',exact=True).click()
  assert page.evaluate('studyRunning().parkMode')=='main'
  advance(page,18*60)
  analysis_box(page).check()
  assert page.evaluate('studyRunning().parkMode')=='analysis'
  assert page.evaluate('parkSpent(today(),"paragraph")')==18*60
  assert state(page)['studyTimer']['sessions'][-1]['seconds']==18*60
  expect(page.locator('#parkClock')).to_contain_text('Yanlış analizi')
  expect(analysis_box(page,'physics')).to_be_disabled()
  run=page.evaluate('studyRunning()')
  assert not page.evaluate('startStudyTimerForTask("physics","Fizik")')
  assert not page.evaluate('parkToggleAnalysis(today(),"physics",true)')
  assert page.evaluate('studyRunning()')==run
  advance(page,5*60);page.locator('#studyTimerPause').click();advance(page,120)
  assert page.evaluate('runningStudySeconds()')==300 and page.evaluate('parkAnalysisSpent(today(),"paragraph",true)')==300
  saved=state(page);page.reload(wait_until='networkidle');assert state(page)==saved
  expect(analysis_box(page)).to_be_checked()
  assert page.evaluate('studyRunning().parkMode')=='analysis'
  page.locator('#studyTimerPause').click();advance(page,120);analysis_box(page).uncheck()
  assert page.evaluate('studyRunning()') is None
  assert page.evaluate('parkSpent(today(),"paragraph")')==1080
  assert page.evaluate('parkAnalysisSpent(today(),"paragraph")')==420
  assert page.evaluate('studyTaskSeconds(today(),"paragraph")')==1500
  assert page.evaluate('studyDaySeconds(today(),false)')==1500
  assert page.evaluate('studyBreakSeconds(today(),false)')==120
  assert state(page)['studyTimer']['sessions'][-1]['parkMode']=='analysis'
  assert state(page)['studyTimer']['sessions'][-1]['taskKey']=='paragraph'
  assert state(page)['studyTimer']['sessions'][0]==initial_sessions[0]
  assert game(page)==mechanics and non_timer(page)==before
  print('PASS: 18-minute solve -> one-click analysis, shared clock and one-active-session protection; pause/reload/resume saves 7 net analysis minutes and excludes 2-minute break; no checks/XP/Rank/Boss/streak/quest mutation.')

  saved=state(page);restore_json(page,saved)
  assert page.evaluate('parkSpent(today(),"paragraph")')==1080 and page.evaluate('parkAnalysisSpent(today(),"paragraph")')==420
  expect(park_row(page)).to_contain_text('Yanlış analizi · 00:07:00 ek süre')
  expect(park_row(page)).to_contain_text('Çözüm 18 dk')
  page.locator('#studySubjectSummary summary').click()
  assert page.evaluate('studySubjectSummary(today()).find(x=>x.label.includes("Paragraf")).daySeconds')==1500
  page.locator('details.studyTimerSessions').filter(has=page.locator('#studySessionList')).locator('summary').click()
  expect(page.locator('#studySessionList')).to_contain_text('Yanlış analizi')
  print('PASS: real JSON export/import retains analysis markers; history labels distinguish analysis; same subject/day/week totals include solve plus analysis exactly once.')

  ontime=context(browser,fixture);daily(ontime);base=non_timer(ontime);basegame=game(ontime)
  park_row(ontime).get_by_role('button',name='▶ Başlat',exact=True).click();advance(ontime,20*60)
  assert ontime.evaluate('studyRunning()') is None and ontime.evaluate('parkExhausted(today(),"paragraph")')
  expect(ontime.locator('.parkPool').get_by_role('button',name='Telafiye başla',exact=True)).to_be_enabled()
  expect(analysis_box(ontime)).to_be_enabled();analysis_box(ontime).check();advance(ontime,7*60)
  assert ontime.evaluate('studyRunning().parkMode')=='analysis'
  analysis_box(ontime).uncheck()
  assert ontime.evaluate('parkSpent(today(),"paragraph")')==1200
  assert ontime.evaluate('parkAnalysisSpent(today(),"paragraph")')==420
  assert ontime.evaluate('studyDaySeconds(today(),false)')==1620
  assert ontime.evaluate('parkExhausted(today(),"paragraph")')
  assert game(ontime)==basegame and non_timer(ontime)==base
  print('PASS: 20 + 7 = 27 net minutes; analysis can start from freely accessible makeup pool while another main task is pending; solve budget remains 20 minutes and main/makeup rules stay intact.')

  # Makeup is immediately available even while another main task is unfinished.
  unlocked_data=copy.deepcopy(fixture)
  unlocked_data['studyTimer']['sessions'].append({'id':'budget-used','day':DAY,'startedAt':DAY+'T05:00:00Z','endedAt':DAY+'T05:20:00Z','seconds':1200,'label':'Paragraf','taskKey':'paragraph'})
  unlocked=context(browser,unlocked_data);daily(unlocked);base=non_timer(unlocked);basegame=game(unlocked)
  assert unlocked.evaluate('parkMainPending(today()).some(x=>x.key==="physics")')
  expect(park_row(unlocked).get_by_role('button',name='Telafiye başla',exact=True)).to_be_enabled()
  park_row(unlocked).get_by_role('button',name='Telafiye başla',exact=True).click()
  assert unlocked.evaluate('studyRunning().parkMode')=='makeup'
  active=unlocked.evaluate('studyRunning()')
  assert not unlocked.evaluate('startStudyTimerForTask("physics","Fizik")')
  assert unlocked.evaluate('studyRunning()')==active
  advance(unlocked,120);unlocked.locator('#studyTimerPause').click();advance(unlocked,30)
  unlocked.locator('#studyTimerPause').click();advance(unlocked,60);unlocked.locator('#studyTimerStop').click()
  assert unlocked.evaluate('parkSpent(today(),"paragraph")')==1380
  assert unlocked.evaluate('studyBreakSeconds(today(),false)')==30
  assert not unlocked.evaluate('isDone(today(),"physics")') and not unlocked.evaluate('isDone(today(),"paragraph")')
  assert non_timer(unlocked)==base and game(unlocked)==basegame
  park_row(unlocked,'physics').get_by_role('button',name='▶ Başlat',exact=True).click()
  assert unlocked.evaluate('studyRunning().taskKey')=='physics'
  advance(unlocked,30);unlocked.locator('#studyTimerStop').click()
  assert unlocked.evaluate('studyDaySeconds(today(),false)')==1410
  assert unlocked.evaluate('parkSpent(today(),"paragraph")')==1380
  print('PASS: makeup starts while physics is unfinished, pauses/resumes and saves exact net time; single-clock rule, free return to main tasks, XP and completion state preserved.')

  late_data=copy.deepcopy(fixture);late_data['checks'][DAY+'|physics']=True
  late_data['studyTimer']['sessions'].append({'id':'spent-paragraph','day':DAY,'startedAt':DAY+'T05:00:00Z','endedAt':DAY+'T05:20:00Z','seconds':1200,'label':'Paragraf','taskKey':'paragraph'})
  late=context(browser,late_data);daily(late);base=non_timer(late);mechanics=game(late)
  park_row(late).get_by_role('button',name='Telafiye başla',exact=True).click()
  assert late.evaluate('studyRunning().parkMode')=='makeup';advance(late,5*60)
  analysis_box(late).check();advance(late,2*60);late.locator('#studyTimerStop').click()
  assert late.evaluate('parkSpent(today(),"paragraph")')==1500
  assert late.evaluate('parkAnalysisSpent(today(),"paragraph")')==120
  assert late.evaluate('studyTaskSeconds(today(),"paragraph")')==1620
  assert non_timer(late)==base and game(late)==mechanics
  print('PASS: late solve in makeup can switch directly to analysis, preserving 25 minutes solution + 2 analysis minutes without duplicate time or rewards.')

  completed=copy.deepcopy(fixture);completed['checks'][DAY+'|paragraph']=True
  completed['studyTimer']['sessions'].append({'id':'early-complete','day':DAY,'startedAt':DAY+'T05:00:00Z','endedAt':DAY+'T05:18:00Z','seconds':1080,'label':'Paragraf','taskKey':'paragraph'})
  done=context(browser,completed);daily(done);mechanics=game(done);base=non_timer(done)
  expect(analysis_box(done)).to_be_enabled();analysis_box(done).check();advance(done,25*60)
  assert done.evaluate('studyRunning().parkMode')=='analysis'
  assert done.evaluate('parkCheckDeadline()') is False
  assert done.evaluate('parkSpent(today(),"paragraph",true)')==1080
  done.locator('#studyTimerStop').click()
  assert done.evaluate('parkAnalysisSpent(today(),"paragraph")')==1500
  expect(done.locator('#parkDailyPanel .parkTitle')).to_contain_text('Kazanılan 2 dk')
  assert non_timer(done)==base and game(done)==mechanics
  sid=state(done)['studyTimer']['sessions'][-1]['id'];done.evaluate('id=>openStudySessionEditor(id)',sid)
  expect(done.locator('#studySessionEditorDay')).to_contain_text('Yanlış analizi kaydı')
  done.locator('#studySessionMinutes').fill('3');done.locator('#studySessionSeconds').fill('0')
  assert done.evaluate('saveStudySessionEdit()')
  assert done.evaluate('parkAnalysisSpent(today(),"paragraph")')==180
  assert done.evaluate('parkSpent(today(),"paragraph")')==1080
  assert state(done)['studyTimer']['sessions'][-1]['parkMode']=='analysis'
  print('PASS: completed/early tasks retain analysis checkbox; analysis runs beyond budget without auto-stop, retains earned 2 minutes, and existing session editor preserves its phase while changing measured duration.')

  # Future/past dates and other active clocks cannot be changed through the new control.
  blocked=context(browser,fixture);daily(blocked)
  assert not blocked.evaluate('parkToggleAnalysis("2026-12-15","paragraph",true)')
  blocked.evaluate('selected="2026-12-15";render()');expect(analysis_box(blocked)).to_be_disabled()
  original=state(blocked);assert not blocked.evaluate('parkToggleAnalysis(today(),"paragraph",true)') and state(blocked)==original
  blocked.evaluate('selected=today();render()');analysis_box(blocked).check();analysis_box(blocked).uncheck()
  assert not any(x.get('parkMode')=='analysis' for x in state(blocked)['studyTimer']['sessions'])
  for width,height in [(360,640),(768,1024),(360,900)]:
   ontime.set_viewport_size({'width':width,'height':height});no_overflow(ontime)
   assert park_row(ontime).evaluate('(el)=>el.scrollWidth<=el.clientWidth')
  assert park_row(ontime).locator('.parkRowActions').evaluate('(el)=>el.querySelector("label").getBoundingClientRect().right<=el.querySelector("button").getBoundingClientRect().left')
  park_row(ontime).scroll_into_view_if_needed();ontime.screenshot(path='/tmp/yks-park-analysis-360.png')
  print('PASS: future/other-day controls locked, zero-duration analysis creates no fake session; checkbox stays immediately left of Start in 360px/tablet layouts with no overflow.')

  cloud=copy.deepcopy(fixture);owner=context(browser,owner=True);daily(owner)
  assert owner.evaluate('parkToggleAnalysis(today(),"paragraph",true)');advance(owner,30)
  owner.evaluate('syncToCloud(false)');assert cloud['studyTimer']['running']['parkMode']=='analysis'
  second=context(browser,owner=True);assert state(second)['studyTimer']['running']['parkMode']=='analysis'
  coach=context(browser,coach=True);daily(coach);before=state(coach)
  expect(analysis_box(coach)).to_be_checked();expect(analysis_box(coach)).to_be_disabled()
  assert not coach.evaluate('parkToggleAnalysis(today(),"paragraph",false)')
  assert not coach.evaluate('startStudyTimerForTask("paragraph","Paragraf",{analysis:true})')
  advance(coach,60);assert state(coach)==before
  owner.locator('#studyTimerStop').click();owner.evaluate('syncToCloud(false)')
  assert cloud['studyTimer']['sessions'][-1]['parkMode']=='analysis'
  assert not errors,errors
  print('PASS: existing owner/second-device/coach JSON RPC carries live and saved analysis markers; coach reads active checkbox but cannot mutate data; legacy sessions preserved; no schema/key changes or JS errors.')
  browser.close()
finally:server.shutdown()
