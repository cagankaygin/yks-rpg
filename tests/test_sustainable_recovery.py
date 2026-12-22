"""Simple count-based recovery, legacy data compatibility and mobile journeys."""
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

def smart(page,keys,start=NEXT,end='2026-12-20',excluded=None):
    value=page.evaluate('([k,s,e,x])=>buildRecoveryPlan(k,s,e,x)',[keys,start,end,excluded or []])
    assert not value.get('error'),value
    return value

def apply(page,preview):return page.evaluate('p=>applyRecoveryPlan(p)',preview)

try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),headless=True,args=['--no-sandbox'])
        key=ORIGIN+'|geo'
        page=context(browser,fixture);initial=snapshot(page);xp=page.evaluate('baseEarned()');preview=smart(page,[key])
        assert {e['day']:e['amount'] for e in preview['entries']}=={NEXT:1,'2026-12-18':1,'2026-12-19':1,'2026-12-20':1}
        assert preview['deferred']==[] and preview['total']==4
        assert 'minutes' not in preview and 'estimates' not in preview and 'options' not in preview
        assert all(not ({'safe','room','limit','recorded','reserved'}&set(d)) for d in preview['days'])
        assert snapshot(page)==initial
        accept_dialog=False;assert not apply(page,preview);assert snapshot(page)==initial
        accept_dialog=True;assert apply(page,preview);assert page.evaluate('baseEarned()')==xp
        assert page.evaluate('recoveryUndoReason()')==''
        saved=snapshot(page);page.reload(wait_until='networkidle');assert snapshot(page)==saved
        restore_json(page,saved);assert page.evaluate('recoveryUndoReason()')==''
        assert page.evaluate('undoRecoveryPlan()')
        undone=snapshot(page)
        for field in ['sourcePlans','sourceSchedules','sourceXPBudgets','checks','studyTimer','planNotes','questionVault','weekPlans','chestClaims','rewardBuys']:
            assert undone[field]==initial[field],field
        print('PASS: whole-count 3:2:1 preview, no timing/capacity fields; cancel, XP, undo, reload and real JSON round-trip preserve progress/books/checks/timers/notes/plan.')

        large=copy.deepcopy(fixture);large['sourcePlans'][key]['target']=300;large['questionVault']['books'][0]['totalUnits']=500
        large['recoveryPlanner']={'options':{'subjects':1,'minutes':{'page':180},'capacity':{'1':30,'2':30,'3':30},'extra':15,'buffer':40}}
        heavy=context(browser,large);pp=smart(heavy,[key]);assert pp['total']==300 and not pp['deferred']
        assert apply(heavy,pp);ss=snapshot(heavy);assert 'minutesPerUnit' not in ss['sourceSchedules'][key]
        heavy.reload(wait_until='networkidle');assert snapshot(heavy)==ss
        assert heavy.evaluate('sourcePlanReserved("pages")')==300 and heavy.evaluate('baseEarned()')==xp
        print('PASS: all 300 pages distribute without minute or safety limits; former settings are ignored, one book reservation and no new XP.')

        legacy=copy.deepcopy(large);legacy['sourceSchedules']={key:{'baseDays':{},'days':{NEXT:100},'history':{},'deferred':200,'minutesPerUnit':180}}
        old=context(browser,legacy);before=snapshot(old);assert before['sourceSchedules']==legacy['sourceSchedules']
        assert before['sourcePlans']==snapshot(heavy)['sourcePlans']
        old.reload(wait_until='networkidle');assert snapshot(old)==before
        pv=smart(old,[key]);assert pv['total']==300 and not pv['deferred'];assert apply(old,pv)
        saved=snapshot(old);old.reload(wait_until='networkidle');assert snapshot(old)==saved
        assert old.evaluate('undoRecoveryPlan()');assert snapshot(old)['sourceSchedules']==before['sourceSchedules']
        restore_json(old,snapshot(old))
        print('PASS: existing V3.101 dated quotas/deferred pages/timing metadata load unchanged; explicit replan and undo retain the original record, JSON and original XP.')

        mixed=copy.deepcopy(fixture);mixed['weekPlans']['2026-12-07'][ORIGIN]=['geo','physics','bio']
        mixed['sourcePlans'][key]['target']=30
        mixed['sourcePlans'][ORIGIN+'|bio']={'free':True,'bookId':'','bookName':'Biyoloji testleri','unit':'test','target':8,'days':{}}
        mix=context(browser,mixed);keys=[key,ORIGIN+'|physics',ORIGIN+'|bio'];oldxp=mix.evaluate('Object.fromEntries(plannedTasks("2026-12-13").map(k=>[k,taskXP("2026-12-13",k)]))');before=snapshot(mix)
        mm=smart(mix,keys,start=NEXT,end=NEXT)
        assert mm['total']==39 and not mm['deferred'] and len({e['key'] for e in mm['entries']})==3
        assert any(e['key']==ORIGIN+'|physics' and e['amount']==1 for e in mm['entries'])
        assert apply(mix,mm);assert mix.evaluate('sourcePlan("2026-12-13","physics").unit')=='task'
        assert mix.evaluate('Object.fromEntries(plannedTasks("2026-12-13").map(k=>[k,taskXP("2026-12-13",k)]))')==oldxp
        assert mix.evaluate('plannedTasks("2026-12-13")')==mixed['weekPlans']['2026-12-07'][ORIGIN]
        assert mix.evaluate('baseEarned()')==xp
        mix.reload(wait_until='networkidle');assert mix.evaluate('recoveryUndoReason()')==''
        assert mix.evaluate('undoRecoveryPlan()');assert snapshot(mix)['sourcePlans']==before['sourcePlans']
        print('PASS: Normal/pages/tests distribute together with no subject limit; Normal stays indivisible; original goal slots and sibling XP budgets unchanged.')

        busy=copy.deepcopy(fixture);busy['weekPlans'][DAY][NEXT]=['physics','bio','chem','mathStudy']
        bp=context(browser,busy);pv=smart(bp,[key],start=NEXT,end=NEXT)
        assert pv['total']==4 and pv['days'][0]['mainTasks']==4
        bp.evaluate('state.studyTimer.sessions.push({id:"long-session",day:today(),seconds:18000,startedAt:today()+"T00:00:00Z",endedAt:today()+"T05:00:00Z",taskKey:"physics",label:"Fizik"})')
        assert smart(bp,[key],start=NEXT,end=NEXT)==pv
        timer=snapshot(bp)['studyTimer'];assert apply(bp,pv);assert snapshot(bp)['studyTimer']['sessions']==timer['sessions'] and snapshot(bp)['studyTimer']['running']==timer['running']
        print('PASS: existing main tasks never impose hidden capacity caps; recorded stopwatch duration has no effect on distribution or freshness and is preserved.')

        rests=copy.deepcopy(fixture);rests['rests'][NEXT]=True
        rp=context(browser,rests);restricted=smart(rp,[key],excluded=['2026-12-18'])
        assert not any(e['day'] in [NEXT,'2026-12-18'] for e in restricted['entries'])
        assert restricted['total']==4 and all(not d['added'] for d in restricted['days'] if d['skip'])
        blocked=smart(rp,[key],excluded=['2026-12-16','2026-12-17','2026-12-18','2026-12-19','2026-12-20'])
        assert blocked['total']==0 and blocked['deferred'][0]['amount']==4
        before=snapshot(rp);assert not apply(rp,blocked);assert snapshot(rp)==before
        print('PASS: only rest/excluded dates block independent work; an all-closed interval keeps every page pending without state mutation.')

        chain=copy.deepcopy(mixed);chain['recoveryChains']=[[ORIGIN+'|physics',ORIGIN+'|bio']]
        cp=context(browser,chain);linked=smart(cp,[ORIGIN+'|bio',ORIGIN+'|physics'])
        phys=[e['day'] for e in linked['entries'] if e['key']==ORIGIN+'|physics'];bio=[e['day'] for e in linked['entries'] if e['key']==ORIGIN+'|bio']
        assert phys and bio and min(bio)>=max(phys)
        blocked=smart(cp,[ORIGIN+'|bio']);assert not blocked['entries'] and 'bağlantılı' in blocked['deferred'][0]['reason']
        print('PASS: prerequisite order and pending dependent work remain intact, without extra policy settings.')

        stale=context(browser,fixture);pv=smart(stale,[key]);stale.evaluate('state.sourcePlans["2026-12-13|geo"].days["2026-12-13"]=1');before=snapshot(stale)
        assert not apply(stale,pv);assert snapshot(stale)==before
        progressing=context(browser,fixture);pv=smart(progressing,[key],start=DAY,end='2026-12-19');assert apply(progressing,pv)
        assert source_change(progressing,key,1,DAY)
        protected=snapshot(progressing);assert progressing.evaluate('recoveryUndoReason()');assert not progressing.evaluate('undoRecoveryPlan()')
        assert snapshot(progressing)==protected
        weights=progressing.evaluate('rankWeights(today())');earned=progressing.evaluate('baseEarned()')
        assert apply(progressing,smart(progressing,[key]))
        assert progressing.evaluate('rankWeights(today())')==weights and progressing.evaluate('baseEarned()')==earned
        assert snapshot(progressing)['sourcePlans'][key]['days']==protected['sourcePlans'][key]['days']
        progressing.reload(wait_until='networkidle');assert progressing.evaluate('rankWeights(today())')==weights
        print('PASS: stale preview rejected; work prevents destructive undo; replan preserves completed units, past quota Rank and original earned XP through reload.')

        oldday=context(browser,fixture);assert apply(oldday,smart(oldday,[key]));go_day(oldday,1)
        assert oldday.evaluate('recoveryUndoReason()') and not oldday.evaluate('undoRecoveryPlan()')
        historic=copy.deepcopy(fixture);historic['weekPlans']['2026-12-07']['2026-12-10']=['bio']
        hp=context(browser,historic);hp.evaluate('openSourceDistribution(["2026-12-10|bio"])')
        assert hp.locator('input[data-recovery-key="2026-12-10|bio"]').is_checked()
        hp.locator('dialog[open]').get_by_role('button',name='Vazgeç',exact=True).click()
        print('PASS: undo cannot erase prior-day quotas; explicit historical entry remains available without treating all default legacy tasks as debt.')

        ui=context(browser,fixture);hub=ui.locator('#recoveryHub');hub.locator('summary').first.click()
        assert not hub.get_by_text('toplam kalan · tahmini',exact=True).count()
        hub.get_by_role('button',name='🧭 Kurtarma planı hazırla',exact=True).click();modal=ui.locator('dialog[open]')
        expect(modal.locator('.distributionDay')).to_have_count(6)
        assert modal.locator('input[type=number],select,.recoveryCapacityBar').count()==0
        assert not modal.evaluate('(el)=>/güvenli kapasite|güvenlik payı|tempo|dakika|\\bdk\\b/i.test(el.textContent)')
        assert modal.locator(':scope > .actions button').count()==2
        modal.locator('.distributionDay').first.get_by_label('Bu günü kullan',exact=True).uncheck()
        expect(modal.locator('.distributionDay').first).to_contain_text('Dağıtıma kapalı')
        before=snapshot(ui);modal.get_by_role('button',name='Vazgeç',exact=True).click();assert snapshot(ui)==before
        hub.get_by_role('button',name='🧭 Kurtarma planı hazırla',exact=True).click();modal=ui.locator('dialog[open]')
        modal.get_by_label('Başlangıç',exact=True).fill(DAY);modal.get_by_label('Başlangıç',exact=True).dispatch_event('change')
        modal.get_by_label('Bitiş (dahil)',exact=True).fill('2026-12-19');modal.get_by_label('Bitiş (dahil)',exact=True).dispatch_event('change')
        for width,height in [(360,640),(768,1024),(360,900)]:
            ui.set_viewport_size({'width':width,'height':height});no_overflow(ui)
            assert modal.evaluate('(el)=>el.scrollWidth<=el.clientWidth')
        ui.screenshot(path='/tmp/yks-simple-recovery-360.png')
        modal.get_by_role('button',name='Dağılımı onayla',exact=True).click();expect(ui.locator('dialog[open]')).to_have_count(0)
        expect(ui.locator('#tasks')).to_contain_text('Bugünün payı 0/1 sayfa');no_overflow(ui)
        print('PASS: single mobile panel with selection, dates and immediate preview; no timing/capacity/tempo/subject controls, exact cancel, exclusion, apply and 360px/tablet layout.')

        cloud=copy.deepcopy(snapshot(heavy));owner=context(browser,owner=True);assert snapshot(owner)['sourceSchedules']==cloud['sourceSchedules']
        owner.evaluate('syncToCloud(false)');owner.wait_for_timeout(500)
        assert 'save_yks_rpg_state' in calls and cloud['recoveryPlanner']==snapshot(owner)['recoveryPlanner']
        coach=context(browser,coach=True);before=snapshot(coach);assert before['sourceSchedules']==cloud['sourceSchedules']
        assert not coach.evaluate('applyRecoveryPlan(buildRecoveryPlan(["2026-12-13|geo"],"2026-12-15","2026-12-20"))')
        assert not coach.evaluate('undoRecoveryPlan()');coach.evaluate('openRecoveryPlanner()')
        assert coach.locator('dialog[open]').count()==0 and snapshot(coach)==before
        no_overflow(coach)
        print('PASS: unchanged owner/coach Supabase JSON RPC carries schedules and undo; coach readonly; no schema/token/storage-key changes or JavaScript errors.')
        assert not errors,errors
        browser.close()
finally:server.shutdown()
