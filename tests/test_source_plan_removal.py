"""Delete unfinished source-plan tasks without inflating fixed XP shares."""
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

fixture={'checks':{},'rests':{},'weekPlans':{'2026-12-14':{DAY:['geo','geo~2']}},
 'balanceReset':{'id':'2026-12-17-balance-only','offset':0},
 'sourcePlans':{DAY+'|geo':{'bookId':'a','bookName':'Kaynak A','unit':'test','target':2,'days':{DAY:1}},DAY+'|geo~2':{'bookId':'b','bookName':'Kaynak B','unit':'test','target':3,'days':{}}},
 'planNotes':{DAY:{'geo':'Devam eden not','geo~2':'Silinecek not'}},
 'questionVault':{'books':[{'id':id,'name':'Kaynak '+id.upper(),'subject':'geo','createdAt':DAY,'progressUnit':'test','totalUnits':20,'completedUnits':n,'progressUpdatedAt':DAY,'sourceTrack':{'base':0,'baseDay':DAY,'days':{DAY:n} if n else {}}} for id,n in [('a',1),('b',0),('c',0)]],'questions':[]},
 'studyTimer':{'running':None,'sessions':[{'id':'kept-time','day':DAY,'startedAt':DAY+'T06:00:00Z','endedAt':DAY+'T06:10:00Z','seconds':600,'label':'Kaynak A','taskKey':'geo'}]}}
accept_dialog=True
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
    page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept() if accept_dialog else d.dismiss())
    page.clock.install(time=NOW);page.clock.pause_at(NOW+timedelta(seconds=1))
    page.goto(url+('#coach=synthetic-selection-only' if coach else ''),wait_until='networkidle')
    page.locator('[data-tab="vaultTab"]').click()
    return page

def due_box(page,key):return page.locator(f'#vaultDueList [data-question-id="{key}"] input[type="checkbox"]')
def getq(page,key):return page.evaluate('(id)=>vaultQuestions().find(q=>q.id===id)',key)
def no_overflow(page):assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
def start_selected(page):page.locator('#vaultStartSelectedDue').click();page.clock.run_for(500)


def plan(page):
    page.locator('[data-tab="planTab"]').click()
    page.locator('#planWeek').fill(DAY);page.locator('#planWeek').dispatch_event('change')
def remove_button(page,book='B'):
    return page.locator(f'.planCard[data-date="{DAY}"] .planRow').filter(has_text='Kaynak '+book).get_by_role('button',name='Kaldır',exact=False)
def snapshot(page):return page.evaluate('state')

try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),headless=True,args=['--no-sandbox'])
        page=context(browser,fixture);plan(page);original=snapshot(page)
        assert page.evaluate('[taskXP(today(),"geo"),taskXP(today(),"geo~2"),baseEarned()]')==[50,75,25]
        expect(remove_button(page,'A')).to_be_disabled();expect(remove_button(page)).to_be_enabled()
        accept_dialog=False;remove_button(page).click();assert snapshot(page)==original
        accept_dialog=True;remove_button(page).click()
        assert page.evaluate('plannedTasks(today())')==['geo']
        assert page.evaluate('[taskXP(today(),"geo"),baseEarned()]')==[50,25]
        assert page.evaluate('state.sourceXPBudgets')=={DAY+'|geo':50}
        assert page.evaluate('state.sourcePlans[today()+"|geo"]')==original['sourcePlans'][DAY+'|geo']
        assert page.evaluate('state.sourcePlans[today()+"|geo~2"]') is None
        assert page.evaluate('state.planNotes[today()]')=={'geo':'Devam eden not'}
        for key in ['questionVault','studyTimer','checks','rewardBuys','chestClaims']:
            assert page.evaluate(f'state.{key}')==original[key],key
        backup=page.evaluate('state.manualPlanBackups[0]')
        assert backup['plans'][DAY]==['geo','geo~2'] and backup['sources'][DAY+'|geo~2']['target']==3
        assert page.evaluate('sourcePlanReserved("b")')==0
        no_overflow(page)
        # Finishing the original source task still pays its original 50 XP total.
        page.evaluate('sourcePlanChange(today(),"geo",1,today())')
        assert page.evaluate('[taskEarnedXP(today(),"geo"),baseEarned()]')==[50,50]
        assert page.evaluate('vaultBook("a").completedUnits')==2
        assert page.evaluate('addSourcePlan(add(today(),1),"b",3,"")')
        assert page.evaluate('taskXP(add(today(),1),"geo")')==125
        assert page.evaluate('taskXP(today(),"geo")')==50
        saved=snapshot(page)
        page.reload(wait_until='networkidle');assert snapshot(page)==saved
        page.locator('[data-tab="backupTab"]').click()
        with page.expect_download() as d:page.locator('#export').click()
        backup=json.loads(Path(d.value.path()).read_text());assert backup['state']==saved
        page.locator('#import').set_input_files({'name':'source-removal.json','mimeType':'application/json','buffer':json.dumps(backup).encode()})
        assert snapshot(page)==saved
        print('PASS: confirmed UI deletion bypasses only XP-distribution lock; cancel leaves all data exact; remaining 50 XP share/25 earned XP preserved, no uplift, original progress/timers/checks retained, backup captured, capacity freed, finish/reload/JSON stable.')

        # Repeated deletions keep exact rounding and never reallocate removed shares.
        three=copy.deepcopy(fixture);three['weekPlans'][DAY][DAY]=['geo','geo~2','geo~3']
        three['sourcePlans'][DAY+'|geo~3']={'bookId':'c','bookName':'Kaynak C','unit':'test','target':5,'days':{}}
        rounding=context(browser,three);plan(rounding)
        assert rounding.evaluate('[taskXP(today(),"geo"),taskXP(today(),"geo~2"),taskXP(today(),"geo~3"),baseEarned()]')==[25,38,62,12]
        remove_button(rounding,'B').click();assert rounding.evaluate('[taskXP(today(),"geo"),taskXP(today(),"geo~3")]')==[25,62]
        remove_button(rounding,'C').click();assert rounding.evaluate('[taskXP(today(),"geo"),baseEarned()]')==[25,12]
        mixed=copy.deepcopy(fixture);del mixed['sourcePlans'][DAY+'|geo'];mixed['checks'][DAY+'|geo']=True
        mixed_page=context(browser,mixed);plan(mixed_page)
        assert mixed_page.evaluate('taskXP(today(),"geo")')==63
        remove_button(mixed_page).click()
        assert mixed_page.evaluate('[taskXP(today(),"geo"),baseEarned()]')==[63,63]
        # A never-started group keeps the normal dynamic allocation behavior.
        fresh=copy.deepcopy(fixture);fresh['sourcePlans'][DAY+'|geo']['days']={};fresh['questionVault']['books'][0].update(completedUnits=0,sourceTrack={'base':0,'baseDay':DAY,'days':{}})
        not_started=context(browser,fresh);plan(not_started);remove_button(not_started).click()
        assert not_started.evaluate('taskXP(today(),"geo")')==125
        assert not_started.evaluate('state.sourceXPBudgets')=={}
        assert not_started.evaluate('addSourcePlan(today(),"b",3,"")')
        assert not_started.evaluate('[taskXP(today(),"geo"),taskXP(today(),"geo~2")]')==[50,75]
        print('PASS: repeated deletion retains rounding; mixed ordinary/source slots stay fixed even after last source disappears; never-started groups still redistribute normally and can add sources.')

        # Reorder/started/transfer guards remain; only removal of unfinished slots is relaxed.
        guards=context(browser,fixture);plan(guards);before=snapshot(guards)
        assert guards.evaluate('setDayPlan(today(),["geo~2","geo"])') is False
        assert guards.evaluate('removePlannedLesson(today(),"geo")') is False
        assert snapshot(guards)==before
        # Frozen XP metadata is included in manual snapshots as well as complete JSON.
        assert rounding.evaluate('captureManualPlan(monday(today())).xpBudgets')=={DAY+'|geo':25}
        assert rounding.evaluate('normalizeManualPlanBackups([captureManualPlan(monday(today()))])[0].xpBudgets')=={DAY+'|geo':25}
        # Existing cloud state transport carries the shares to a second device/coach.
        cloud=copy.deepcopy(fixture)
        owner=context(browser,owner=True);plan(owner);remove_button(owner).click();owner.clock.run_for(1000)
        expect(owner.locator('#cloudStatus')).to_have_text('Kaydedildi')
        assert cloud['sourceXPBudgets']=={DAY+'|geo':50}
        second=context(browser,owner=True);assert second.evaluate('taskXP(today(),"geo")')==50
        coach=context(browser,coach=True);plan(coach);coach.clock.run_for(1);before=snapshot(coach)
        assert coach.evaluate('setDayPlan(today(),[]);writeDayPlan(today(),[])') is False
        assert snapshot(coach)==before
        for item in [page,rounding,mixed_page,not_started,owner,second,coach]:no_overflow(item)
        assert not errors,errors
        print('PASS: progressed tasks and reordering remain protected; manual snapshots keep XP metadata; mock cloud/second device/coach readonly and 360px checks pass, no JS errors.')
        browser.close()
finally:
    for ctx in contexts:
        try:ctx.close()
        except Exception:pass
    server.shutdown()
