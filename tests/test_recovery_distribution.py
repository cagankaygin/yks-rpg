"""Source recovery allocations for classic tasks, with isolated data."""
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

try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),headless=True,args=['--no-sandbox'])
        page=context(browser,fixture);initial=snapshot(page);base=page.evaluate('baseEarned()');budget=page.evaluate('taskXP("2026-12-13","geo")')
        assert initial['sourceSchedules']=={}
        # Whole page counts follow the user's weekly capacity, never an XP multiplier.
        weighted=distribute(page,[ORIGIN+'|geo'],NEXT,'2026-12-20')
        assert {e['day']:e['amount'] for e in weighted['entries']}=={
            '2026-12-15':1,'2026-12-18':1,'2026-12-19':1,'2026-12-20':1}
        assert snapshot(page)==initial
        weekly_fixture=copy.deepcopy(fixture);weekly_fixture['sourcePlans'][ORIGIN+'|geo']['target']=16
        weekly=context(browser,weekly_fixture)
        full_week=distribute(weekly,[ORIGIN+'|geo'],DAY,'2026-12-20')
        assert [e['amount'] for e in full_week['entries']]==[2,3,1,1,3,3,3]
        light_only=distribute(weekly,[ORIGIN+'|geo'],'2026-12-16','2026-12-17')
        assert [e['amount'] for e in light_only['entries']]==[8,8]
        assert sum(e['amount'] for e in full_week['entries'])==16
        assert weekly.evaluate('baseEarned()')==base
        rest_fixture=copy.deepcopy(fixture);rest_fixture['rests']['2026-12-18']=True
        rest=context(browser,rest_fixture)
        rest_preview=distribute(rest,[ORIGIN+'|geo'],NEXT,'2026-12-20')
        assert sum(e['amount'] for e in rest_preview['entries'])==4
        assert '2026-12-18' not in {e['day'] for e in rest_preview['entries']}
        # Previously saved even allocations are kept verbatim until a new preview is approved.
        old_fixture=copy.deepcopy(fixture)
        old_fixture['sourceSchedules']={ORIGIN+'|geo':{'baseDays':{},'days':{
            '2026-12-14':1,'2026-12-15':1,'2026-12-16':1,'2026-12-17':1},'history':{}}}
        old=context(browser,old_fixture);old_before=snapshot(old)
        assert old_before['sourceSchedules']==old_fixture['sourceSchedules']
        distribute(old,[ORIGIN+'|geo'],NEXT,'2026-12-20')
        assert snapshot(old)==old_before
        old.reload(wait_until='networkidle');assert snapshot(old)==old_before
        print('PASS: weekly pages use intensive/medium/light shares 3:2:1; small totals favor intensive days, light-only ranges and rest exclusions conserve counts, old saved schedules remain unchanged.')
        initial_weights=page.evaluate('Array.from({length:6},(_,i)=>rankWeights(add(today(),i)).total)')
        preview=distribute(page,[ORIGIN+'|geo'])
        assert len(preview['entries'])==4 and sum(e['amount'] for e in preview['entries'])==4
        assert all(e['amount']==1 for e in preview['entries'])
        assert len({e['day'] for e in preview['entries']})==4
        assert all(DAY<=e['day']<='2026-12-19' for e in preview['entries'])
        accept_dialog=False
        assert page.evaluate('p=>scheduleSourceDistribution(p)',preview) is False
        assert snapshot(page)==initial
        accept_dialog=True
        assert page.evaluate('p=>scheduleSourceDistribution(p)',preview) is True
        current=snapshot(page)
        assert len(current['sourcePlans'])==len(initial['sourcePlans'])
        for field in ['sourcePlans','weekPlans','questionVault','studyTimer','checks','rewardBuys','chestClaims','planNotes']:
            assert current[field]==initial[field],field
        assert page.evaluate('baseEarned()')==base
        assert current['manualPlanBackups']
        weights=page.evaluate('Array.from({length:6},(_,i)=>rankWeights(add(today(),i)).total)')
        assert abs(sum(w-b for w,b in zip(weights,initial_weights))-budget)<0.00001,(weights,initial_weights,budget)
        first=preview['entries'][0]['day'];assert first==DAY
        stale=distribute(page,[ORIGIN+'|geo'],NEXT,'2026-12-20')
        assert source_change(page,ORIGIN+'|geo',1,DAY) is True
        assert source_change(page,ORIGIN+'|geo',1,DAY) is False
        assert page.evaluate('baseEarned()')==base+budget//4
        assert page.evaluate('vaultBook("pages").completedUnits')==1
        assert page.evaluate('sourceAllocation("2026-12-13","geo",today())')=={'target':1,'done':1}
        # Rescheduling redistributes only the three remaining pages, retaining completed work.
        progressed=snapshot(page)
        assert page.evaluate('p=>scheduleSourceDistribution(p)',stale) is False
        assert snapshot(page)==progressed
        completed_day_rank=page.evaluate('rankWeights(today())')
        renewed=distribute(page,[ORIGIN+'|geo'],NEXT,'2026-12-20')
        assert sum(e['amount'] for e in renewed['entries'])==3
        assert page.evaluate('p=>scheduleSourceDistribution(p)',renewed) is True
        saved=snapshot(page);assert saved['sourcePlans'][ORIGIN+'|geo']['days']=={DAY:1}
        overlap=distribute(page,[ORIGIN+'|geo'])
        assert page.evaluate('p=>scheduleSourceDistribution(p)',overlap) is False
        assert snapshot(page)==saved
        assert page.evaluate('rankWeights(today())')==completed_day_rank
        assert page.evaluate('sourceIncomingAllocations(today())[0].historic') is True
        assert page.evaluate('sourceIncomingAllocations(today())[0].allocation.done')==1
        page.reload(wait_until='networkidle');assert snapshot(page)==saved
        restore_json(page,saved)
        for i,entry in enumerate(renewed['entries']):
            days=(datetime.fromisoformat(entry['day'])-datetime.fromisoformat(DAY)).days
            go_day(page,days)
            assert source_change(page,ORIGIN+'|geo',entry['amount'],entry['day']) is True
        assert page.evaluate('baseEarned()')==base+budget
        assert page.evaluate('sourcePlanCount(sourcePlan("2026-12-13","geo"))')==4
        assert page.evaluate('vaultBook("pages").completedUnits')==4
        assert snapshot(page)['studyTimer']==initial['studyTimer']
        no_overflow(page)
        print('PASS: four pages across six dates remain four pages/no cloned plan; cancel exact, quotas enforced, remaining-only reschedule and one original XP budget; timers/history, reload/JSON preserved.')

        missed=context(browser,fixture)
        missed_preview=distribute(missed,[ORIGIN+'|geo'])
        assert missed.evaluate('p=>scheduleSourceDistribution(p)',missed_preview) is True
        go_day(missed,1)
        missed_rank=missed.evaluate('rankWeights("2026-12-14")')
        missed_replan=distribute(missed,[ORIGIN+'|geo'],NEXT,'2026-12-20')
        assert missed.evaluate('p=>scheduleSourceDistribution(p)',missed_replan) is True
        assert missed.evaluate('rankWeights("2026-12-14")')==missed_rank
        assert missed.evaluate('sourceIncomingAllocations("2026-12-14")[0].allocation.done')==0
        assert missed.evaluate('sourceIncomingAllocations("2026-12-14")[0].allocation.target')==1
        missed_saved=snapshot(missed);missed.reload(wait_until='networkidle');assert snapshot(missed)==missed_saved
        print('PASS: stale previews rejected without mutation; completed and missed historical daily quotas/Rank weights survive remaining-only redistribution and reload.')

        # Scheduling freezes a subject's XP shares even before any unit is done.
        frozen_fixture=copy.deepcopy(fixture)
        frozen_fixture['sourcePlans'][DAY+'|geo']=frozen_fixture['sourcePlans'].pop(ORIGIN+'|geo')
        frozen_fixture['weekPlans']['2026-12-07'][ORIGIN]=[]
        frozen_fixture['weekPlans'][DAY][DAY]=['geo']
        frozen=context(browser,frozen_fixture)
        frozen_preview=distribute(frozen,[DAY+'|geo'],NEXT,'2026-12-20')
        assert frozen.evaluate('p=>scheduleSourceDistribution(p)',frozen_preview) is True
        frozen_before=snapshot(frozen)
        frozen_xp=frozen.evaluate('taskXP(today(),"geo")')
        assert frozen.evaluate('addSourcePlan(today(),"test",1,"Should not inflate XP")') is False
        assert snapshot(frozen)==frozen_before
        assert frozen.evaluate('taskXP(today(),"geo")')==frozen_xp
        assert frozen.evaluate('sourcePlanGroupStarted(today(),"geo")') is True
        print('PASS: scheduled unstarted source groups reject new same-subject tasks without mutation or XP share inflation.')

        legacy_fixture=copy.deepcopy(fixture)
        legacy_fixture['weekPlans']['2026-12-07']['2026-12-12']=['geo']
        legacy=context(browser,legacy_fixture)
        legacy_preview=distribute(legacy,[ORIGIN+'|geo'])
        assert legacy.evaluate('p=>scheduleSourceDistribution(p)',legacy_preview) is True
        seed=legacy.evaluate('recoverySeed("2026-12-12","geo")')
        candidate=legacy.evaluate('recoverySeed("2026-12-13","geo")')
        assert candidate['key'] not in legacy.evaluate('s=>recoveryCandidates(s).map(x=>x.key)',seed)
        assert legacy.evaluate('([s,c])=>recoveryPreview(s,[c],today())',[seed,candidate]).get('error')
        forged={'moves':[{**seed,'target':DAY},{**candidate,'target':NEXT}],
                'chains':[[seed['key'],candidate['key']]]}
        legacy_before=snapshot(legacy)
        assert legacy.evaluate('p=>applyRecoveryPreview(p)',forged) is False
        assert snapshot(legacy)==legacy_before
        print('PASS: legacy chain candidates, preview and commit reject quantity schedules without changing transfers/state or counting XP twice.')

        cloud=copy.deepcopy(fixture)
        owner=context(browser,owner=True)
        owner_preview=distribute(owner,[ORIGIN+'|geo'])
        assert owner.evaluate('p=>scheduleSourceDistribution(p)',owner_preview) is True
        owner.clock.run_for(1000)
        expect(owner.locator('#cloudStatus')).to_have_text('Kaydedildi')
        assert cloud['sourceSchedules'] and cloud['sourcePlans']
        second=context(browser,owner=True)
        assert second.evaluate('state.sourceSchedules')==cloud['sourceSchedules']
        assert second.evaluate('state.sourcePlans')==cloud['sourcePlans']
        coach=context(browser,coach=True);coach.clock.run_for(1);coach_before=snapshot(coach)
        assert coach.evaluate('p=>scheduleSourceDistribution(p)',owner_preview) is False
        assert source_change(coach,ORIGIN+'|geo',1,DAY) is False
        assert snapshot(coach)==coach_before
        for item in [owner,second,coach]:
            for tab in ['daily','planTab','sourceTab']:
                item.locator(f'[data-tab="{tab}"]').click();no_overflow(item)
        assert not errors,errors
        assert 'get_yks_rpg_owner_state' in calls and 'save_yks_rpg_state' in calls and 'get_yks_rpg_coach_state' in calls
        print('PASS: mocked existing cloud RPC/second device carry schedules, coach read-only, 360px daily/plan/source tabs and no JavaScript errors.')
        browser.close()
finally:
    for ctx in contexts:
        try:ctx.close()
        except Exception:pass
    server.shutdown()
