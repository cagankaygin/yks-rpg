"""All recorded review outcomes count toward mandatory daily analysis, once per question."""
import argparse, copy, functools, http.server, json, shutil, threading, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--supabase-js',type=Path)
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
cdn='https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2'
library=args.supabase_js.read_bytes() if args.supabase_js else urllib.request.urlopen(cdn,timeout=30).read()
KEY='yks-xp-final-v1';DAY='2026-12-14';TOKEN='synthetic-due-selection-owner-123456789'
NOW=datetime(2026,12,14,6,tzinfo=timezone.utc)

def question(key,book,due,stage=1,result='solved',difficulty='rankC',active=True,mastered=False):
    return {'id':key,'sourceType':'book','bookId':book,'topic':'Tekrar konusu','page':'12','questionNo':key,
            'addedAt':'2026-11-01','firstEligibleAt':'2026-11-08','active':active,'successStage':stage,
            'lastResult':result,'lastAttemptAt':'2026-12-01' if active else '', 'nextDueAt':due,
            'mastered':mastered,'difficulty':difficulty,'history':[{'date':'2026-12-01','result':result,'difficulty':difficulty}] if active else []}

fixture={'checks':{'2026-11-16|geo':True},'rests':{},'weekPlans':{'2026-12-14':{DAY:[]}},
         'balanceReset':{'id':'2026-12-17-balance-only','offset':0},
         'vaultGoalDays':{DAY:{'goals':[2,2,1,0,0,0],'entries':{}}},
         'questionVault':{'books':[{'id':id,'name':name,'subject':subject,'createdAt':'2026-11-01','totalUnits':100,'completedUnits':10,'progressUnit':'test'} for id,name,subject in [('geo','Geometri kaynağı','geo'),('math','Matematik kaynağı','mathStudy'),('physics','Fizik kaynağı','physics'),('ayt','AYT kaynağı','aytMath')]],'questions':[
             question('geo-late','geo','2026-12-10',stage=0,result='failed',difficulty='rankB'),
             question('math-late','math','2026-12-12'),
             question('geo-today','geo',DAY),
             question('physics-today','physics',DAY,difficulty='rankB'),
             question('geo-future','geo','2026-12-20'),
             question('ready-math','math','',stage=0,result=None,active=False),
             question('mastered','geo','',stage=3,mastered=True),
             question('ayt-due','ayt',DAY),
         ]}}
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
cloud=copy.deepcopy(fixture);contexts=[];errors=[];calls=[]

def rpc(route):
    global cloud
    name=route.request.url.rsplit('/',1)[-1];body=route.request.post_data_json;calls.append(name)
    if name=='get_yks_rpg_owner_state' and body['raw_owner_token']==TOKEN: value=[{'state':cloud,'updated_at':DAY+'T06:00:00Z'}]
    elif name=='save_yks_rpg_state' and body['raw_owner_token']==TOKEN: cloud=copy.deepcopy(body['new_state']);value=DAY+'T06:00:00Z'
    elif name=='get_yks_rpg_coach_state':value=[{'state':cloud,'updated_at':DAY+'T06:00:00Z'}]
    elif name=='list_yks_rpg_plan_backups':value=[]
    else:raise AssertionError('Unexpected RPC: '+name)
    route.fulfill(json=copy.deepcopy(value))

def context(browser,initial=None,owner=False,coach=False):
    ctx=browser.new_context(viewport={'width':360,'height':900},timezone_id='Europe/Istanbul',accept_downloads=True,reduced_motion='reduce');contexts.append(ctx)
    ctx.route(cdn,lambda r:r.fulfill(body=library,content_type='application/javascript'));ctx.route('**/rest/v1/rpc/*',rpc)
    if initial is not None:ctx.add_init_script(f"if(!localStorage.getItem('{KEY}'))localStorage.setItem('{KEY}',{json.dumps(json.dumps(initial))})")
    if owner:ctx.add_init_script(f"localStorage.setItem('yks-rpg-owner-token-v1',{json.dumps(TOKEN)})")
    page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
    page.clock.install(time=NOW);page.clock.pause_at(NOW+timedelta(seconds=1))
    page.goto(url+('#coach=synthetic-selection-only' if coach else ''),wait_until='networkidle')
    page.locator('[data-tab="vaultTab"]').click()
    return page

def due_box(page,key):return page.locator(f'#vaultDueList [data-question-id="{key}"] input[type="checkbox"]')
def getq(page,key):return page.evaluate('(id)=>vaultQuestions().find(q=>q.id===id)',key)
def no_overflow(page):assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
def start_selected(page):page.locator('#vaultStartSelectedDue').click();page.clock.run_for(500)

def review(page,key,result):
    page.evaluate('id=>startVaultSession([id])',key)
    page.locator({'solved':'#vaultSolved','partial':'#vaultPartial','failed':'#vaultFailed'}[result]).click()
    page.clock.run_for(50)
def saved(page):return page.evaluate('state')
try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),headless=True,args=['--no-sandbox'])
  first=copy.deepcopy(fixture);first['vaultGoalDays'][DAY]['goals']=[1,2,1,0,0,0]
  page=context(browser,first);base=page.evaluate('baseEarned()');books=saved(page)['questionVault']['books']
  for key,result,expected in [('geo-late','failed',1),('geo-today','partial',2),('math-late','solved',3),('physics-today','failed',4)]:
   review(page,key,result)
   assert page.evaluate('vaultGoalProgress(today()).done')==expected
   assert page.evaluate('(id)=>state.vaultGoalDays[today()].entries[id].result',key)==result
  assert page.evaluate('isDone(today(),VAULT_GOAL_KEY)') is True
  assert page.evaluate('baseEarned()')==base+40
  assert saved(page)['teacherQuestions']==[]
  assert getq(page,'geo-late')['successStage']==0 and getq(page,'geo-late')['nextDueAt']=='2026-12-21'
  assert getq(page,'geo-today')['successStage']==1 and getq(page,'geo-today')['nextDueAt']=='2026-12-21'
  assert getq(page,'math-late')['successStage']==2 and getq(page,'math-late')['nextDueAt']=='2027-01-11'
  assert not any(getq(page,k)['mastered'] for k in ['geo-late','geo-today','math-late','physics-today'])
  assert saved(page)['questionVault']['books']==books
  review(page,'geo-late','failed');assert page.evaluate('vaultGoalProgress(today()).done')==4 and page.evaluate('baseEarned()')==base+40
  review(page,'geo-late','solved');assert page.evaluate('vaultGoalProgress(today()).done')==4 and page.evaluate('baseEarned()')==base+40
  before=saved(page);page.reload(wait_until='networkidle');assert saved(page)==before
  page.locator('[data-tab="daily"]').click();expect(page.locator('#tasks')).to_contain_text('sonuçlarının hepsi analiz sayılır');no_overflow(page)
  page.locator('[data-tab="backupTab"]').click()
  with page.expect_download() as d:page.locator('#export').click()
  backup=json.loads(Path(d.value.path()).read_text());assert backup['state']==before
  page.locator('#import').set_input_files({'name':'analysis.json','mimeType':'application/json','buffer':json.dumps(backup).encode()});assert saved(page)==before
  print('PASS: solved/partial/failed all count, failed needs no teacher link, one credit per question/day and fixed XP; actual review dates/stages/mastery unchanged; reload/JSON/360px.')

  repair=copy.deepcopy(first)
  for q in repair['questionVault']['questions']:
   if q['id'] in ['geo-late','geo-today']:
    result='failed' if q['id']=='geo-late' else 'partial';q['history'].append({'date':DAY,'result':result,'difficulty':q['difficulty']});q['lastAttemptAt']=DAY;q['lastResult']=result;q['nextDueAt']='2026-12-21'
  repair['vaultGoalDays'][DAY]['entries']={'math-late':{'group':0,'result':'solved','first':False,'repeat':True,'creditedOn':DAY},'physics-today':{'group':2,'result':'teacher','first':False,'repeat':True,'creditedOn':DAY}}
  repair['vaultGoalDays']['2026-12-13']={'goals':[1,0,0,0,0,0],'entries':{}}
  fixed=context(browser,repair);assert fixed.evaluate('vaultGoalProgress(today()).done')==4
  assert fixed.evaluate('state.vaultGoalDays["2026-12-13"]')==repair['vaultGoalDays']['2026-12-13']
  assert fixed.evaluate('state.vaultGoalDays[today()].entries["physics-today"].result')=='teacher'
  for key in ['geo-late','geo-today']:assert getq(fixed,key)['history']==next(q for q in repair['questionVault']['questions'] if q['id']==key)['history']
  before=saved(fixed);fixed.reload(wait_until='networkidle');assert saved(fixed)==before
  cross=copy.deepcopy(repair);cross['vaultGoalDays'][DAY]['entries']={};cross['vaultGoalDays']['2026-12-13']['entries']={'geo-late':{'group':1,'result':'failed','first':False,'repeat':True,'creditedOn':DAY}}
  other=context(browser,cross);assert 'geo-late' not in other.evaluate('state.vaultGoalDays[today()].entries')
  excluded=copy.deepcopy(first)
  for q in excluded['questionVault']['questions']:
   if q['id'] in ['ayt-due','physics-today']:
    q['history'].append({'date':DAY,'result':'failed'});q['lastAttemptAt']=DAY;q['lastResult']='failed'
    if q['id']=='physics-today':q['difficulty']='outside'
  ignored=context(browser,excluded);assert ignored.evaluate('vaultGoalProgress(today()).done')==0
  print('PASS: today-only repair recovers prior failed/partial analyses, retains teacher/solved records, changes no past quota/history; makeup dedupe, phase/outside rules retained.')

  cloud=copy.deepcopy(repair);owner=context(browser,owner=True);owner.clock.run_for(1500)
  expect(owner.locator('#cloudStatus')).to_have_text('Kaydedildi')
  assert cloud['vaultGoalDays'][DAY]['entries']['geo-late']['result']=='failed'
  second=context(browser,owner=True);assert second.evaluate('vaultGoalProgress(today()).done')==4
  coach=context(browser,coach=True);coach.clock.run_for(1);before=saved(coach)
  assert coach.evaluate('reconcileVaultGoalAttempts(today())') is False
  coach.evaluate('logVaultGoal(vaultQuestions()[0],today(),"failed",false,false);recordVaultResult("failed")')
  assert saved(coach)==before;assert not errors,errors
  print('PASS: existing mocked cloud/second device preserve outcomes and goal credit; coach readonly, no JavaScript errors.')
  browser.close()
finally:
 for ctx in contexts:
  try:ctx.close()
  except Exception:pass
 server.shutdown()
