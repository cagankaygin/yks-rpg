"""Capacity-aware recovery, safe undo, persistence and 360px journeys with synthetic state."""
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
KEY='yks-xp-final-v1';DAY='2026-12-14';ORIGIN='2026-12-13';NEXT='2026-12-15'
NOW=datetime(2026,12,14,6,tzinfo=timezone.utc)
TOKEN='synthetic-recovery-owner-123456789'

def book(id,name,unit,total):
    return {'id':id,'name':name,'subject':'geo','createdAt':ORIGIN,'progressUnit':unit,
            'totalUnits':total,'completedUnits':0,'progressUpdatedAt':ORIGIN,
            'sourceTrack':{'base':0,'baseDay':ORIGIN,'days':{}}}
fixture={'checks':{'2026-12-12|extra:bio':True},'rests':{},
 'weekPlans':{'2026-12-07':{ORIGIN:['geo']},DAY:{DAY:[],NEXT:[]}},
 'balanceReset':{'id':'2026-12-17-balance-only','offset':0},
 'sourcePlans':{ORIGIN+'|geo':{'bookId':'pages','bookName':'Bağımsız Sayfalar','unit':'page','target':4,'days':{}}},
 'questionVault':{'books':[book('pages','Bağımsız Sayfalar','page',40),book('lesson','Konu Anlatımı','section',6),book('test','Soru Bankası','page',50)],'questions':[]},
 'planNotes':{ORIGIN:{'geo':'Kayıtlı eski plan notu'}},
 'studyTimer':{'running':None,'sessions':[{'id':'kept-timer','day':ORIGIN,'startedAt':ORIGIN+'T06:00:00Z','endedAt':ORIGIN+'T06:10:00Z','seconds':600,'label':'Eski oturum','taskKey':'geo'}]},
 'rewardBuys':[],'chestClaims':{}}
roadmap={'title':'Fonksiyonlar','lessonBookId':'lesson','testBookId':'test','start':DAY,
         'sections':[{'pages':'1–4','tests':2},{'pages':'5–9','tests':1}]}
accept_dialog=True;dialogs=[];contexts=[];errors=[];calls=[];cloud=copy.deepcopy(fixture)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'

def rpc(route):
    global cloud
    name=route.request.url.rsplit('/',1)[-1];body=route.request.post_data_json;calls.append(name)
    if name=='get_yks_rpg_owner_state' and body['raw_owner_token']==TOKEN:value=[{'state':cloud,'updated_at':DAY+'T06:00:00Z'}]
    elif name=='save_yks_rpg_state' and body['raw_owner_token']==TOKEN:cloud=copy.deepcopy(body['new_state']);value=DAY+'T06:00:00Z'
    elif name=='get_yks_rpg_coach_state':value=[{'state':cloud,'updated_at':DAY+'T06:00:00Z'}]
    elif name=='list_yks_rpg_plan_backups':value=[]
    else:raise AssertionError('Unexpected RPC: '+name)
    route.fulfill(json=copy.deepcopy(value))

def dialog(d):
    dialogs.append(d.message)
    if accept_dialog:d.accept()
    else:d.dismiss()

def context(browser,initial=None,owner=False,coach=False):
    ctx=browser.new_context(viewport={'width':360,'height':900},timezone_id='Europe/Istanbul',accept_downloads=True,reduced_motion='reduce');contexts.append(ctx)
    ctx.route(cdn,lambda r:r.fulfill(body=library,content_type='application/javascript'));ctx.route('**/rest/v1/rpc/*',rpc)
    if initial is not None:ctx.add_init_script(f"if(!localStorage.getItem('{KEY}'))localStorage.setItem('{KEY}',{json.dumps(json.dumps(initial))})")
    if owner:ctx.add_init_script(f"localStorage.setItem('yks-rpg-owner-token-v1',{json.dumps(TOKEN)})")
    page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',dialog)
    page.clock.install(time=NOW);page.clock.pause_at(NOW+timedelta(seconds=1))
    page.goto(url+('#coach=synthetic-recovery-coach' if coach else ''),wait_until='networkidle')
    return page

def snapshot(page):return page.evaluate('state')
def no_overflow(page):assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
def go_day(page,days):
    page.clock.set_system_time(NOW+timedelta(days=days,seconds=1))
    page.evaluate('selected=today();week=monday(today());render()')
def source_change(page,key,delta,work_day):
    return page.evaluate('([key,delta,day])=>{const r=recoveryRef(key);return sourcePlanChange(r.day,r.slot,delta,day)}',[key,delta,work_day])
def distribute(page,keys,start=DAY,end='2026-12-19'):
    preview=page.evaluate('([keys,start,end])=>sourceDistributionPreview(keys,start,end)',[keys,start,end])
    assert not preview.get('error'),preview
    return preview

def restore_json(page,saved):
    page.locator('[data-tab="backupTab"]').click()
    with page.expect_download() as d:page.locator('#export').click()
    backup=json.loads(Path(d.value.path()).read_text());assert backup['state']==saved
    page.locator('#import').set_input_files({'name':'recovery.json','mimeType':'application/json','buffer':json.dumps(backup).encode()})
    assert snapshot(page)==saved

def smart(page,keys,start=NEXT,end='2026-12-20',options=None,estimates=None,excluded=None):
    value=page.evaluate('([k,s,e,o,m,x])=>buildRecoveryPlan(k,s,e,o,m,x)',[keys,start,end,options or {},estimates or {},excluded or []])
    assert not value.get('error'),value
    return value

def apply(page,preview):return page.evaluate('p=>applyRecoveryPlan(p)',preview)

def assert_limits(preview):
    for day in preview['days']:
        assert day['added']<=max(0,day['limit']-day['reserved'])
        assert day['added']<=max(0,day['safe']-day['load'])
        if day['skip']:assert day['added']==0

try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),headless=True,args=['--no-sandbox'])
        key=ORIGIN+'|geo'
        page=context(browser,fixture);initial=snapshot(page);xp=page.evaluate('baseEarned()');preview=smart(page,[key]);assert_limits(preview)
        assert {e['day']:e['amount'] for e in preview['entries']}=={NEXT:1,'2026-12-18':1,'2026-12-19':1,'2026-12-20':1}
        assert preview['deferred']==[] and preview['minutes']==32
        assert snapshot(page)==initial
        accept_dialog=False;assert apply(page,preview) is False;assert snapshot(page)==initial
        accept_dialog=True;assert apply(page,preview);assert page.evaluate('baseEarned()')==xp
        assert page.evaluate('recoveryUndoReason()')==''
        saved=snapshot(page);page.reload(wait_until='networkidle');assert snapshot(page)==saved
        assert page.evaluate('recoveryUndoReason()')==''
        restore_json(page,saved);assert page.evaluate('recoveryUndoReason()')==''
        assert page.evaluate('undoRecoveryPlan()') is True
        undone=snapshot(page)
        for field in ['sourcePlans','sourceSchedules','sourceXPBudgets','checks','studyTimer','planNotes','questionVault','weekPlans','chestClaims','rewardBuys']:
            assert undone[field]==initial[field],field
        print('PASS: pure weighted/capacity preview, exact cancellation, original XP, persisted undo, reload and real JSON export/import preserve original progress/books/checks/timers/notes/plan.')

        large=copy.deepcopy(fixture);large['sourcePlans'][key]['target']=300;large['questionVault']['books'][0]['totalUnits']=500
        heavy=context(browser,large);pp=smart(heavy,[key]);assert_limits(pp)
        deferred=pp['deferred'][0]['amount'];assert 0<pp['total']<300 and pp['total']+deferred==300
        assert apply(heavy,pp);ss=snapshot(heavy);assert ss['sourceSchedules'][key]['deferred']==deferred
        heavy.reload(wait_until='networkidle');assert snapshot(heavy)==ss
        assert heavy.evaluate('recoveryNeedsPlan(recoveryGoal("2026-12-13|geo"))') is True
        assert heavy.evaluate('sourcePlanReserved("pages")')==300
        assert heavy.evaluate('baseEarned()')==xp
        print('PASS: huge backlog never exceeds safe minute cap; unapportioned pages stay deferred, reload safely, retain one book reservation and create zero XP.')

        mixed=copy.deepcopy(fixture);mixed['weekPlans']['2026-12-07'][ORIGIN]=['geo','physics','bio']
        mixed['sourcePlans'][key]['target']=30
        mixed['sourcePlans'][ORIGIN+'|bio']={'free':True,'bookId':'','bookName':'Biyoloji testleri','unit':'test','target':8,'days':{}}
        mix=context(browser,mixed);keys=[key,ORIGIN+'|physics',ORIGIN+'|bio'];oldxp=mix.evaluate('Object.fromEntries(plannedTasks("2026-12-13").map(k=>[k,taskXP("2026-12-13",k)]))');before=snapshot(mix)
        mm=smart(mix,keys,options={'subjects':1});assert_limits(mm)
        for d in mm['days']:assert len(d['subjects'])<=1
        assert any(e['key']==ORIGIN+'|physics' and e['amount']==1 for e in mm['entries'])
        assert all(e['amount']==1 for e in mm['entries'] if e['key']==ORIGIN+'|physics')
        assert apply(mix,mm)
        assert mix.evaluate('sourcePlan("2026-12-13","physics").unit')=='task'
        assert mix.evaluate('Object.fromEntries(plannedTasks("2026-12-13").map(k=>[k,taskXP("2026-12-13",k)]))')==oldxp
        assert mix.evaluate('plannedTasks("2026-12-13")')==mixed['weekPlans']['2026-12-07'][ORIGIN]
        assert mix.evaluate('baseEarned()')==xp
        mix.reload(wait_until='networkidle');assert mix.evaluate('recoveryUndoReason()')==''
        assert mix.evaluate('undoRecoveryPlan()');assert snapshot(mix)['sourcePlans']==before['sourcePlans']
        print('PASS: batch mixes Normal/pages/tests with one-subject cap; native Normal becomes one original recovery slot, remains indivisible, siblings keep XP budgets; undo removes only temporary scheduling metadata.')

        busy=copy.deepcopy(fixture);busy['weekPlans'][DAY][NEXT]=['physics']
        bp=context(browser,busy);pv=smart(bp,[key],start=NEXT,end=NEXT,options={'capacity':{'3':60},'buffer':15});assert not pv['entries'] and pv['deferred'][0]['amount']==4
        old=snapshot(bp);assert not apply(bp,pv);assert snapshot(bp)==old
        # Existing stopwatch time cannot be treated as newly free room after completing work.
        bp.evaluate('state.studyTimer.sessions.push({id:"today-used",day:"2026-12-15",seconds:30000,taskKey:"physics",label:"Fizik"})')
        exhausted=smart(bp,[key],start=NEXT,end=NEXT);assert exhausted['total']==0
        print('PASS: main plan and already spent study time consume capacity; a fully blocked preview cannot mutate state.')

        rests=copy.deepcopy(fixture);rests['rests'][NEXT]=True
        rp=context(browser,rests);restricted=smart(rp,[key],excluded=['2026-12-18'])
        assert_limits(restricted);assert not any(e['day'] in [NEXT,'2026-12-18'] for e in restricted['entries'])
        assert rp.evaluate('buildRecoveryPlan(["2026-12-13|geo"],"2026-12-15","2026-12-20",{}, {"2026-12-13|geo":0}).error')
        print('PASS: rest/excluded dates receive no work; zero/invalid unit estimates rejected.')

        chain=copy.deepcopy(mixed);chain['recoveryChains']=[[ORIGIN+'|physics',ORIGIN+'|bio']]
        cp=context(browser,chain);linked=smart(cp,[ORIGIN+'|bio',ORIGIN+'|physics'])
        phys=[e['day'] for e in linked['entries'] if e['key']==ORIGIN+'|physics'];bio=[e['day'] for e in linked['entries'] if e['key']==ORIGIN+'|bio']
        assert phys and bio and min(bio)>=max(phys)
        blocked=smart(cp,[ORIGIN+'|bio']);assert not blocked['entries'] and 'bağlantılı' in blocked['deferred'][0]['reason']
        print('PASS: prerequisites place predecessor first; selecting only a blocked successor defers work rather than breaking its learning order.')

        stale=context(browser,fixture);pv=smart(stale,[key]);stale.evaluate('state.sourcePlans["2026-12-13|geo"].days["2026-12-13"]=1');old=snapshot(stale)
        assert not apply(stale,pv);assert snapshot(stale)==old
        progressing=context(browser,fixture);pv=smart(progressing,[key],start=DAY,end='2026-12-19');assert apply(progressing,pv)
        assert source_change(progressing,key,1,DAY)
        assert progressing.evaluate('recoveryUndoReason()')
        protected=snapshot(progressing);assert not progressing.evaluate('undoRecoveryPlan()');assert snapshot(progressing)==protected
        weights=progressing.evaluate('rankWeights(today())');earned=progressing.evaluate('baseEarned()')
        again=smart(progressing,[key]);assert apply(progressing,again)
        assert progressing.evaluate('rankWeights(today())')==weights
        assert progressing.evaluate('baseEarned()')==earned
        assert snapshot(progressing)['sourcePlans'][key]['days']==protected['sourcePlans'][key]['days']
        progressing.reload(wait_until='networkidle');assert progressing.evaluate('rankWeights(today())')==weights
        print('PASS: stale previews rejected; work blocks destructive undo; remaining-only replan keeps today historical Rank, completed book units and earned XP through reload.')

        # An existing recovery schedule consumes the daily recovery cap too.
        capped=copy.deepcopy(mixed);capped['sourcePlans'][key]['target']=300;capped['questionVault']['books'][0]['totalUnits']=500
        cap=context(browser,capped);first=smart(cap,[key]);assert apply(cap,first)
        second=smart(cap,[ORIGIN+'|bio'],start=NEXT,end=NEXT)
        assert second['days'][0]['reserved']==56 and second['total']==0
        ignored=smart(cap,[ORIGIN+'|bio'],start=NEXT,end=NEXT,estimates={key:0})
        assert ignored['days'][0]['reserved']==56 and ignored['total']==0
        before=snapshot(cap);assert not apply(cap,second);assert snapshot(cap)==before
        cap.evaluate('state.sourceSchedules["2026-12-13|geo"].days["2026-12-15"]-=1')
        changed=smart(cap,[ORIGIN+'|bio'],start=NEXT,end=NEXT,estimates={ORIGIN+'|bio':8})
        assert changed['total']==1 and changed['days'][0]['added']==8
        cap.evaluate('state.sourceSchedules["2026-12-13|geo"].days["2026-12-15"]+=1')
        before=snapshot(cap);assert not apply(cap,changed);assert snapshot(cap)==before
        oldday=context(browser,fixture);pv=smart(oldday,[key]);assert apply(oldday,pv);go_day(oldday,1)
        assert oldday.evaluate('recoveryUndoReason()') and not oldday.evaluate('undoRecoveryPlan()')
        print('PASS: existing recovery consumes extra-minute cap; changing another allocation invalidates preview; next-day undo cannot erase past quotas.')

        # Explicit historical entry points remain available without pulling all legacy auto-plans into debt.
        historic=copy.deepcopy(fixture);historic['weekPlans']['2026-12-07']['2026-12-10']=['bio']
        hp=context(browser,historic);hp.evaluate('openSourceDistribution(["2026-12-10|bio"])')
        expect(hp.locator('dialog[open]')).to_have_count(1)
        assert hp.locator('input[data-recovery-key="2026-12-10|bio"]').is_checked()
        hp.locator('dialog[open]').get_by_role('button',name='Vazgeç',exact=True).click()
        print('PASS: explicit older task distribution works while historical default plans are not automatically turned into new debt.')

        # Mobile user journey: batch selection, exclusions, confirmation, daily scheduled work.
        ui=context(browser,fixture);hub=ui.locator('#recoveryHub');hub.locator('summary').first.click()
        hub.get_by_role('button',name='🧭 Kurtarma planı hazırla',exact=True).click();modal=ui.locator('dialog[open]')
        expect(modal.locator('.distributionDay')).to_have_count(6)
        assert modal.evaluate('(el)=>el.scrollWidth<=el.clientWidth');no_overflow(ui)
        modal.get_by_role('button',name='Önizlemeyi incele',exact=True).click()
        modal.locator('.distributionDay').first.get_by_label('Bu günü kullan',exact=True).uncheck()
        assert modal.locator('.distributionDay').first.inner_text().find('Dağıtıma kapalı')>=0
        before=snapshot(ui);modal.get_by_role('button',name='Vazgeç',exact=True).click();assert snapshot(ui)==before
        hub.get_by_role('button',name='🧭 Kurtarma planı hazırla',exact=True).click();modal=ui.locator('dialog[open]')
        modal.get_by_label('Başlangıç',exact=True).fill(DAY);modal.get_by_label('Başlangıç',exact=True).dispatch_event('change')
        modal.get_by_label('Bitiş (dahil)',exact=True).fill('2026-12-19');modal.get_by_label('Bitiş (dahil)',exact=True).dispatch_event('change')
        modal.get_by_role('button',name='Önizlemeyi incele',exact=True).click()
        ui.screenshot(path='/tmp/yks-sustainable-recovery-360.png')
        for width,height in [(360,640),(768,1024),(360,900)]:
            ui.set_viewport_size({'width':width,'height':height});no_overflow(ui)
            assert modal.evaluate('(el)=>el.scrollWidth<=el.clientWidth')
        modal.get_by_role('button',name='Planı düzenle',exact=True).click()
        expect(modal.get_by_label('Başlangıç',exact=True)).to_have_value(DAY)
        modal.get_by_role('button',name='Önizlemeyi incele',exact=True).click()
        modal.get_by_role('button',name='Dağılımı onayla',exact=True).click();expect(ui.locator('dialog[open]')).to_have_count(0)
        expect(ui.locator('#tasks')).to_contain_text('Bugünün payı 0/1 sayfa')
        no_overflow(ui)
        print('PASS: actual 360px mobile batch planner, skip-day switches, exact cancel, apply and daily quota controls; no horizontal overflow.')

        cloud=copy.deepcopy(snapshot(heavy));owner=context(browser,owner=True);assert snapshot(owner)['sourceSchedules']==cloud['sourceSchedules']
        owner.evaluate('syncToCloud(false)');owner.wait_for_timeout(500)
        assert 'save_yks_rpg_state' in calls and cloud['recoveryPlanner']==snapshot(owner)['recoveryPlanner']
        coach=context(browser,coach=True);before=snapshot(coach);assert before['sourceSchedules']==cloud['sourceSchedules']
        assert not coach.evaluate('applyRecoveryPlan(buildRecoveryPlan(["2026-12-13|geo"],"2026-12-15","2026-12-20"))')
        assert not coach.evaluate('undoRecoveryPlan()')
        coach.evaluate('openRecoveryPlanner()');assert coach.locator('dialog[open]').count()==0
        assert snapshot(coach)==before
        no_overflow(coach)
        print('PASS: existing owner/coach Supabase JSON RPC carries queued plans/preferences/undo; coach sees schedules but all new writes blocked; no schema/token changes.')
        assert not errors,errors
        browser.close()
finally:server.shutdown()
