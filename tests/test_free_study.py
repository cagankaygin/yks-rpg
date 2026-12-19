"""Migrate V3.97 chapter plans to classic tasks with data and XP preservation."""
import argparse,copy,functools,http.server,json,shutil,threading,urllib.request
from datetime import datetime,timedelta,timezone
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--supabase-js',type=Path);args=parser.parse_args()
root=Path(__file__).resolve().parents[1];cdn='https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2'
library=args.supabase_js.read_bytes() if args.supabase_js else urllib.request.urlopen(cdn,timeout=30).read()
KEY='yks-xp-final-v1';DAY='2026-12-14';PAST='2026-12-13';NEXT='2026-12-15';TOKEN='synthetic-free-study-owner-1234567'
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

# V3.97 data fixture, including already solved, partially solved, future,
# tracked/untracked sources, a pending dependency, and a saved recovery allocation.
lesson_key=DAY+'|geo';test_key=DAY+'|geo~2';free_lesson=DAY+'|bio';free_test=DAY+'|bio~2';next_key=NEXT+'|geo'
meta=lambda role,section,prerequisite='':{'id':'old-topic','title':'Fonksiyonlar','section':section,'sections':5,'role':role,'pages':'12–17','prerequisite':prerequisite,'priorSections':[1,2]}
fixture['weekPlans'][DAY][DAY]=['geo','geo~2','bio','bio~2']
fixture['weekPlans'][DAY][NEXT]=['geo']
fixture['checks'][lesson_key]=True
fixture['questionVault']['books']=[book('lesson',completed=1),book('pages','page',completed=2)]
fixture['sourcePlans']={
    lesson_key:{'bookId':'lesson','bookName':'LESSON','unit':'section','target':1,'days':{DAY:1},'study':meta('lesson',3)},
    test_key:{'bookId':'pages','bookName':'PAGES','unit':'page','target':4,'days':{DAY:2},'study':meta('test',3,lesson_key)},
    free_lesson:{'bookId':'','bookName':'Serbest çalışma','free':True,'unit':'section','target':1,'days':{},'study':meta('lesson',4,test_key)},
    free_test:{'bookId':'','bookName':'Serbest çalışma','free':True,'unit':'test','target':3,'days':{},'study':meta('test',4,free_lesson)},
    next_key:{'bookId':'lesson','bookName':'LESSON','unit':'section','target':1,'days':{},'study':meta('lesson',5,free_test)}
}
fixture['sourceXPBudgets']={lesson_key:60,test_key:65,free_lesson:45,free_test:45,next_key:125}
fixture['sourceSchedules']={free_lesson:{'baseDays':{},'days':{NEXT:1},'history':{}},test_key:{'baseDays':{},'days':{DAY:2,NEXT:2},'history':{}}}
fixture['manualPlanBackups']=[{'id':'old-backup','at':DAY+'T06:00:00Z','week':DAY,'plans':{DAY:['geo','geo~2','bio','bio~2'],NEXT:['geo']},'notes':{DAY:{'geo':'Fonksiyonlar konu anlatımı'}},'sources':copy.deepcopy(fixture['sourcePlans']),'xpBudgets':fixture['sourceXPBudgets'],'schedules':fixture['sourceSchedules'],'books':[]}]
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),headless=True,args=['--no-sandbox'])
        page=context(browser,fixture);saved=state(page)
        assert page.locator('#studyRoadmapPanel,.freeStudyBtn').count()==0
        assert saved['weekPlans']==fixture['weekPlans']
        for field in ['checks','sourceXPBudgets','sourceSchedules']:
            assert saved[field]==fixture[field],field
        for key,old in fixture['sourcePlans'].items():
            new=saved['sourcePlans'][key];assert 'study' not in new and new['legacyStudy']==old['study']
            for field in ['unit','bookId','target','days']:assert new[field]==old[field],(key,field)
            assert new.get('classicNormal',False)==(old['study']['role']=='lesson')
        assert saved['planNotes'][DAY]['geo'].startswith('Fonksiyonlar konu anlatımı\n')
        assert 'Fonksiyonlar · 3. bölüm' in saved['planNotes'][DAY]['geo']
        assert 'Önceden tamamlanan bölümler: 1, 2' in saved['planNotes'][DAY]['geo']
        assert all('study' not in v for v in saved['manualPlanBackups'][0]['sources'].values())
        assert page.evaluate('state.manualPlanBackups[0].notes[today()].geo').startswith('Fonksiyonlar konu anlatımı')
        # Compare full game counters against the same data with original active chapter metadata.
        before=page.evaluate('''raw=>{const current=state;try{state={...current,sourcePlans:normalizeSourcePlans(raw.sourcePlans),planNotes:raw.planNotes};return {xp:totals(),rank:rankWeights(today()),base:baseEarned(),book:sourceRewardXP(),logged:sourcePlanLogged("lesson"),reserved:sourcePlanReserved("lesson")}}finally{state=current}}''',fixture)
        after=page.evaluate('({xp:totals(),rank:rankWeights(today()),base:baseEarned(),book:sourceRewardXP(),logged:sourcePlanLogged("lesson"),reserved:sourcePlanReserved("lesson")})')
        assert before==after,(before,after)
        assert page.evaluate('[taskEarnedXP(today(),"geo"),taskEarnedXP(today(),"geo~2")]')==[60,32]
        assert page.evaluate('[vaultBook("lesson").completedUnits,vaultBook("pages").completedUnits]')==[1,2]
        assert page.evaluate('sourcePlanPlain(sourcePlan(today(),"geo"))')
        assert page.evaluate('sourcePlanPlain(sourcePlan(today(),"bio"))')
        assert page.evaluate('state.studyTimer.sessions[0].id')=='kept-timer'
        assert page.evaluate('JSON.parse(localStorage.getItem("yks-xp-final-v1"))')==saved
        page.reload(wait_until='networkidle');assert state(page)==saved
        page.locator('[data-tab="daily"]').click()
        lesson=page.locator('#tasks .task').filter(has_text='LESSON')
        expect(lesson.locator('input[type=checkbox]')).to_be_checked()
        expect(lesson.locator('input[type=checkbox]')).to_be_enabled()
        # No chapter prerequisite blocks the pending test after conversion.
        assert page.evaluate('sourcePlanChange(today(),"bio~2",1,today())')
        assert page.evaluate('taskEarnedXP(today(),"bio~2")')==15
        assert page.evaluate('sourcePlanCount(sourcePlan(today(),"bio"))')==0
        # Previously distributed normal task still works on its assigned date.
        assert not page.evaluate('sourcePlanChange(today(),"bio",1,today())')
        page.clock.set_system_time(NOW+timedelta(days=1,seconds=1));page.evaluate('selected=today();render()')
        assert page.evaluate('sourcePlanChange("2026-12-14","bio",1,today())')
        assert page.evaluate('sourcePlanChange("2026-12-14","geo~2",2,today())')
        assert page.evaluate('vaultBook("pages").completedUnits')==4
        assert page.evaluate('isDone("2026-12-14","bio")')
        held=state(page);page.reload(wait_until='networkidle');assert state(page)==held
        page.locator('[data-tab="backupTab"]').click()
        with page.expect_download() as d:page.locator('#export').click()
        backup=json.loads(Path(d.value.path()).read_text());assert backup['state']==held
        page.locator('#import').set_input_files({'name':'classic-migration.json','mimeType':'application/json','buffer':json.dumps(backup).encode()})
        assert state(page)==held
        print('PASS: V3.97 source/free chapter migration conserves slots, notes, prior solved sections, original accounting units, completion, XP/Rank, books, timer, allocations, backup and JSON; formerly linked goals now independent.')
        cloud=copy.deepcopy(fixture)
        owner=context(browser,owner=True);owner.clock.run_for(1000)
        expect(owner.locator('#cloudStatus')).to_have_text('Kaydedildi')
        assert cloud['sourcePlans']==saved['sourcePlans']
        assert cloud['sourceSchedules']==fixture['sourceSchedules']
        second=context(browser,owner=True);assert state(second)['sourcePlans']==cloud['sourcePlans']
        coach=context(browser,coach=True);coach.clock.run_for(1);coach_before=state(coach)
        assert state(coach)['sourcePlans']==cloud['sourcePlans']
        assert coach.evaluate('sourcePlanChange(today(),"bio~2",1,today())') is False and state(coach)==coach_before
        assert coach.locator('.freeStudyBtn,#studyRoadmapPanel').count()==0
        for pg in [owner,second,coach]:no_overflow(pg)
        assert not errors,errors
        print('PASS: legacy cloud data upgrades automatically, second device and coach read the converted data, coach cannot mutate it; no JavaScript errors.')
        browser.close()
finally:
    for ctx in contexts:
        try:ctx.close()
        except Exception:pass
    server.shutdown()
