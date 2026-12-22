"""Selected due reviews reuse current subject grouping, review schedules and goal logging."""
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

try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),headless=True,args=['--no-sandbox'])
        page=context(browser,fixture)
        expect(page).to_have_title('YKS RPG V3.100')
        assert page.evaluate('today()')==DAY
        assert page.locator('#vaultDueList input[type="checkbox"]').count()==4
        assert due_box(page,'ayt-due').count()==0 # Existing TYT-only phase is respected.
        expect(page.locator('#vaultStartSelectedDue')).to_be_disabled()
        expect(page.locator('#vaultDueSelectedCount')).to_have_text('0')
        initial=page.evaluate('state');stored=page.evaluate('localStorage.getItem(KEY)');xp=page.evaluate('totals()')
        # The free pool and today's reviews have independent selections.
        page.locator('#vaultReadyDetails').evaluate('(el)=>el.open=true')
        page.locator('#vaultReadyList input[type="checkbox"]').check()
        for key in ['math-late','geo-today','geo-late']:due_box(page,key).check()
        expect(page.locator('#vaultDueSelectedCount')).to_have_text('3')
        expect(page.locator('#vaultSelectedCount')).to_have_text('1')
        assert page.evaluate('state')==initial and page.evaluate('localStorage.getItem(KEY)')==stored
        assert page.evaluate('totals()')==xp
        expect(page.locator('#vaultDueList [data-question-id="geo-late"] .vaultDue')).to_have_class('vaultDue late')
        expect(page.locator('#vaultDueList [data-question-id="geo-today"] .vaultDot')).to_have_class('vaultDot solved')
        no_overflow(page)
        start_selected(page)
        # Preserve the existing grouping by lesson and due priority inside each lesson.
        assert page.evaluate('vaultSessionIds')==['geo-late','geo-today','math-late']
        assert page.evaluate('vaultSessionGoalDay')==DAY
        assert page.evaluate('state')==initial
        for result in ['solved','solved','partial']:
            page.locator({'solved':'#vaultSolved','partial':'#vaultPartial'}[result]).click();page.clock.run_for(100)
        expect(page.locator('#vaultSessionPanel')).to_be_hidden()
        assert getq(page,'geo-late')['successStage']==1 and getq(page,'geo-late')['nextDueAt']=='2026-12-28'
        assert getq(page,'geo-today')['successStage']==2 and getq(page,'geo-today')['nextDueAt']=='2027-01-11'
        assert getq(page,'math-late')['successStage']==1 and getq(page,'math-late')['nextDueAt']=='2026-12-21'
        originals={q['id']:q for q in initial['questionVault']['questions']}
        for key in ['physics-today','geo-future','ready-math','mastered','ayt-due']:assert getq(page,key)==originals[key],key
        assert due_box(page,'physics-today').count()==1
        assert page.evaluate('vaultSelectedDue.size')==0
        assert page.evaluate('[...vaultSelectedReady]')==['ready-math']
        entries=page.evaluate('state.vaultGoalDays[today()].entries')
        assert set(entries)=={'geo-late','geo-today','math-late'}
        assert entries['math-late']['result']=='partial'
        assert all(e['creditedOn']==DAY for e in entries.values())
        assert page.evaluate('state.vaultGoalDays[today()].goals')==initial['vaultGoalDays'][DAY]['goals']
        assert page.evaluate('state.checks')==initial['checks']
        assert page.evaluate('totals()')==xp
        print('PASS: only selected due/late questions enter the grouped session; selection writes no state/XP; 14/28/7-day results unchanged, unselected/future/mastered/ready records untouched, actual-day analysis credit for all selected results.')

        filters=context(browser,fixture)
        due_box(filters,'geo-late').check();due_box(filters,'geo-today').check()
        due_box(filters,'geo-late').uncheck();expect(filters.locator('#vaultDueSelectedCount')).to_have_text('1')
        filters.locator('#vaultReadyDetails').evaluate('(el)=>el.open=true')
        filters.locator('#vaultFilterDifficulty').select_option('rankB')
        expect(filters.locator('#vaultDueSelectedCount')).to_have_text('0')
        expect(filters.locator('#vaultStartSelectedDue')).to_be_disabled()
        filters.locator('#vaultSelectAllDue').click()
        assert filters.evaluate('vaultSelectedDue.size')==2
        filters.locator('#vaultClearDueSelection').click()
        assert filters.evaluate('vaultSelectedDue.size')==0
        filters.locator('#vaultFilterDifficulty').select_option('rankS')
        expect(filters.locator('#vaultSelectAllDue')).to_be_disabled()
        filters.evaluate('startVaultDueSession(true)');assert filters.evaluate('vaultSessionIds')==[]
        filters.locator('#vaultFilterDifficulty').select_option('')
        filters.locator('#vaultSelectAllDue').click();expect(filters.locator('#vaultDueSelectedCount')).to_have_text('4')
        # Even an injected future/locked-phase ID is revalidated at session start.
        filters.evaluate('vaultSelectedDue.add("geo-future");vaultSelectedDue.add("ayt-due")')
        start_selected(filters)
        assert filters.evaluate('vaultSessionIds')==['geo-late','geo-today','math-late','physics-today']
        filters.locator('#vaultStopSession').click();filters.locator('#vaultClearDueSelection').click()
        filters.locator('#vaultStartDue').click();filters.clock.run_for(500)
        assert filters.evaluate('vaultSessionIds')==['geo-late','geo-today','math-late','physics-today']
        print('PASS: check/uncheck, select all/clear, filtered counts and empty state; hidden selections pruned, future/phase-ineligible IDs excluded; original all-due action and free-pool selection still work.')

        stale=context(browser,fixture)
        due_box(stale,'geo-late').check();due_box(stale,'math-late').check()
        stale.evaluate('deleteVaultQuestion("geo-late")')
        assert stale.evaluate('[...vaultSelectedDue]')==['math-late']
        start_selected(stale);assert stale.evaluate('vaultSessionIds')==['math-late']
        # A selected question that becomes mastered must not skip the next selected one.
        mastery_fixture=copy.deepcopy(fixture)
        mastery_fixture['questionVault']['questions'][0].update(successStage=2,lastResult='solved')
        mastery=context(browser,mastery_fixture)
        due_box(mastery,'geo-late').check();due_box(mastery,'math-late').check();start_selected(mastery)
        mastery.locator('#vaultSolved').click();mastery.clock.run_for(100)
        assert getq(mastery,'geo-late')['mastered']
        assert mastery.evaluate('vaultSessionIds[vaultSessionIndex]')=='math-late'
        assert mastery.evaluate('[...vaultSelectedDue]')==['math-late']
        mastery.locator('#closeVaultMasteryCelebration').click();mastery.locator('#vaultFailed').click()
        assert getq(mastery,'math-late')['successStage']==0 and getq(mastery,'math-late')['nextDueAt']=='2026-12-21'
        print('PASS: deleting a selected question prunes its selection; mastery celebration does not skip the next selected question; failed repeat still schedules seven days.')

        # Results persist through localStorage/JSON and the unchanged state RPCs.
        saved=page.evaluate('state')
        page.reload(wait_until='networkidle');assert page.evaluate('state')==saved
        page.locator('[data-tab="backupTab"]').click()
        with page.expect_download() as d:page.locator('#export').click()
        backup=json.loads(Path(d.value.path()).read_text());assert backup['state']==saved
        page.locator('#import').set_input_files({'name':'selected-due.json','mimeType':'application/json','buffer':json.dumps(backup).encode()})
        assert page.evaluate('state')==saved
        cloud=copy.deepcopy(fixture)
        owner=context(browser,owner=True)
        due_box(owner,'geo-today').check();start_selected(owner)
        owner.locator('#vaultPartial').click();owner.clock.run_for(1000)
        expect(owner.locator('#cloudStatus')).to_have_text('Kaydedildi')
        assert next(q for q in cloud['questionVault']['questions'] if q['id']=='geo-today')['nextDueAt']=='2026-12-21'
        assert next(q for q in cloud['questionVault']['questions'] if q['id']=='physics-today')['nextDueAt']==DAY
        second=context(browser,owner=True)
        assert getq(second,'geo-today')['nextDueAt']=='2026-12-21'
        coach=context(browser,coach=True);coach.clock.run_for(1)
        for key in ['geo-late','math-late','physics-today']:expect(due_box(coach,key)).to_be_disabled()
        for id in ['vaultStartDue','vaultStartSelectedDue','vaultSelectAllDue','vaultClearDueSelection']:expect(coach.locator('#'+id)).to_be_disabled()
        before=coach.evaluate('state')
        coach.evaluate('startVaultDueSession(true);startVaultDueSession();document.getElementById("vaultSelectAllDue").onclick();document.getElementById("vaultClearDueSelection").onclick()')
        assert coach.evaluate('state')==before and coach.evaluate('vaultSessionIds')==[]
        for item in [page,filters,stale,mastery,owner,second,coach]:no_overflow(item)
        assert not errors,errors
        print('PASS: JSON export/import/reload preserve results; mock owner RPC sync and second device retain only actual reviews; coach sees disabled selections, cannot start/write; 360px and no JS errors.')
        browser.close()
finally:
    for ctx in contexts:
        try:ctx.close()
        except Exception:pass
    server.shutdown()
