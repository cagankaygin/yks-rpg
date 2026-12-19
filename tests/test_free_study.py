"""Source-independent chapter/test goals over the existing plan/recovery system."""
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

fixture['questionVault']={'books':[],'questions':[]}
fixture['weekPlans'][DAY][NEXT]=[]
free_config={'independent':True,'subject':'geo','title':'Fonksiyonlar','start':DAY,'slot':'geo','testUnit':'test','sections':[{'pages':'12–17','tests':2},{'pages':'18–22','tests':1}]}
def records(page):return page.evaluate('Object.entries(state.sourcePlans).filter(([,p])=>p.free).map(([key,p])=>({key,...p}))')
def progress(page,key,amount,day):return page.evaluate('([key,n,day])=>{const r=recoveryRef(key);return sourcePlanChange(r.day,r.slot,n,day)}',[key,amount,day])
def advance(page,days):
    page.clock.set_system_time(NOW+timedelta(days=days,seconds=1));page.evaluate('selected=today();render()')
def roundtrip(page):
    saved=state(page);page.reload(wait_until='networkidle');assert state(page)==saved
    page.locator('[data-tab="backupTab"]').click()
    with page.expect_download() as download:page.locator('#export').click()
    backup=json.loads(Path(download.value.path()).read_text());assert backup['state']==saved
    page.locator('#import').set_input_files({'name':'free-study.json','mimeType':'application/json','buffer':json.dumps(backup).encode()})
    assert state(page)==saved;return saved
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),headless=True,args=['--no-sandbox'])
        page=context(browser,fixture);before=state(page);before_game=game(page)
        row(page).get_by_role('button',name='🧩 Bölüm / test',exact=True).click();modal=page.locator('dialog[open]')
        expect(modal).to_contain_text('Kaynaksız bölüm → test');expect(modal.get_by_label('Ders',exact=True)).to_be_disabled()
        expect(modal.get_by_label('İlk gün',exact=True)).to_be_disabled();expect(modal.get_by_label('Çözüm birimi',exact=True)).to_have_value('page');modal.get_by_label('Çözüm birimi',exact=True).select_option('test')
        assert modal.get_by_label('Konu anlatımı kitabı',exact=True).count()==0
        modal.get_by_label('Konu adı',exact=True).fill('Fonksiyonlar');modal.get_by_label('Bölüm sayısı',exact=True).fill('2')
        modal.get_by_label('1. bölüm konu sayfaları',exact=True).fill('12–17');modal.get_by_label('1. bölüm test sayısı',exact=True).fill('-1')
        modal.get_by_role('button',name='Planı oluştur',exact=True).click();assert state(page)==before
        modal.get_by_label('1. bölüm test sayısı',exact=True).fill('2');no_overflow(page)
        accept_dialog=False;modal.get_by_role('button',name='Planı oluştur',exact=True).click();assert state(page)==before
        accept_dialog=True;modal.get_by_role('button',name='Planı oluştur',exact=True).click();expect(page.locator('dialog[open]')).to_have_count(0)
        all_steps=records(page);assert len(all_steps)==4 and all(x['bookId']=='' and x['free'] for x in all_steps)
        get=lambda section,role:next(x for x in all_steps if x['study']['section']==section and x['study']['role']==role)
        lesson1,test1,lesson2,test2=get(1,'lesson'),get(1,'test'),get(2,'lesson'),get(2,'test')
        assert lesson1['key']==DAY+'|geo' and lesson1['study']['reused'] and lesson1['study']['pages']=='12–17'
        assert test1['target']==2 and test1['unit']=='test';assert page.evaluate('plannedTasks(today())')==['geo','geo~2']
        assert page.evaluate('rankWeights(today())')==before_game['rank']
        for field in ['questionVault','studyTimer','checks','planNotes','rewardBuys','chestClaims']:assert state(page)[field]==before[field],field
        base=page.evaluate('baseEarned()');book_rewards=page.evaluate('sourceRewardXP()');budget=page.evaluate('taskXP(today(),"geo")+taskXP(today(),"geo~2")');assert budget==125
        assert progress(page,test1['key'],1,DAY) is False
        assert progress(page,lesson1['key'],1,DAY) is True
        assert page.evaluate('baseEarned()')==base+63
        assert progress(page,test1['key'],1,DAY) is True
        assert page.evaluate('baseEarned()')==base+94
        held=state(page);assert progress(page,lesson1['key'],-1,DAY) is False and state(page)==held
        assert progress(page,test1['key'],1,DAY) is True
        assert page.evaluate('baseEarned()')==base+125
        assert progress(page,test1['key'],1,DAY) is False
        assert page.evaluate('sourceRewardXP()')==book_rewards and state(page)['questionVault']==before['questionVault']
        assert progress(page,lesson2['key'],1,NEXT) is False
        advance(page,1);assert progress(page,test2['key'],1,NEXT) is False
        assert progress(page,lesson2['key'],1,NEXT) is True;assert progress(page,test2['key'],1,NEXT) is True
        assert page.evaluate('baseEarned()')==base+250
        roundtrip(page);assert len(records(page))==4
        assert not page.evaluate('manualPlanRestorePreview(captureManualPlan(monday(today()))).error')
        no_overflow(page)
        print('PASS: existing free task becomes ordered chapter/test pairs without books; same original slot/note/timer, unchanged daily XP budget, invalid negative targets, prerequisites, partial-child undo, no duplicate XP/book rewards, future lock, reload/JSON.')

        fresh_fixture=copy.deepcopy(fixture);fresh_fixture['weekPlans'][DAY][DAY]=[]
        fresh=context(browser,fresh_fixture);card=fresh.locator(f'.planCard[data-date="{DAY}"] .freePlanAdd')
        card.get_by_label(DAY+' eklenecek ders',exact=True).select_option('geo');card.locator('textarea').fill('Serbest plan notu')
        card.get_by_role('button',name='Bölüm / test',exact=True).click();card.get_by_role('button',name='Bölüm planını aç',exact=True).click();modal=fresh.locator('dialog[open]');modal.get_by_label('Çözüm birimi',exact=True).select_option('test')
        modal.get_by_label('Konu adı',exact=True).fill('Üçgenler');modal.get_by_label('1. bölüm test sayısı',exact=True).fill('3')
        modal.get_by_label('Çözüm birimi',exact=True).select_option('page');expect(modal.get_by_label('1. bölüm çözüm testi sayfası',exact=True)).to_have_value('3')
        modal.get_by_label('Çözüm birimi',exact=True).select_option('test');expect(modal.get_by_label('1. bölüm test sayısı',exact=True)).to_have_value('3')
        modal.get_by_label('Çözüm birimi',exact=True).select_option('page');modal.get_by_role('button',name='Planı oluştur',exact=True).click()
        assert fresh.evaluate('state.planNotes[today()].geo')=='Serbest plan notu'
        assert fresh.evaluate('sourcePlan(today(),"geo~2").unit')=='page'
        assert fresh.evaluate('state.questionVault.books.length')==0
        saved=state(fresh);roundtrip(fresh);assert state(fresh)==saved
        plan(fresh);fresh.locator('#studyRoadmapPanel').get_by_role('button',name='＋ Kaynaksız bölüm → test',exact=True).click();modal=fresh.locator('dialog[open]')
        expect(modal.get_by_label('Ders',exact=True)).to_be_enabled();no_overflow(fresh);modal.get_by_role('button',name='Vazgeç',exact=True).click()
        fresh.set_viewport_size({'width':1280,'height':900});no_overflow(fresh)
        print('PASS: source-free plans can be added from free-work form or panel with zero books; test/page unit switch retains amounts, note carried, 360px and desktop fit.')

        cancel=context(browser,fixture);one=copy.deepcopy(free_config);one['sections']=one['sections'][:1]
        original=state(cancel);original_game=game(cancel);assert cancel.evaluate('c=>createStudyRoadmap(c)',one) is True
        course=records(cancel)[0]['study']['id'];held=state(cancel)
        accept_dialog=False;assert cancel.evaluate('id=>removeStudyRoadmap(id)',course) is False and state(cancel)==held
        accept_dialog=True;assert cancel.evaluate('id=>removeStudyRoadmap(id)',course) is True
        assert cancel.evaluate('plannedTasks(today())')==['geo'] and cancel.evaluate('sourcePlan(today(),"geo")') is None
        assert game(cancel)==original_game
        assert state(cancel)['planNotes']==original['planNotes'] and state(cancel)['studyTimer']==original['studyTimer']
        # An unrelated progressed source keeps its share while one ordinary slot is split.
        mixed_fixture=copy.deepcopy(fixture);mixed_fixture['weekPlans'][DAY][DAY]=['geo','geo~2'];mixed_fixture['questionVault']['books']=[book('real',completed=1)]
        mixed_fixture['sourcePlans']={DAY+'|geo':{'bookId':'real','bookName':'REAL','unit':'section','target':2,'days':{DAY:1}}}
        mixed=context(browser,mixed_fixture);mixed_before=game(mixed);real=state(mixed)['questionVault'];other=copy.deepcopy(one);other['slot']='geo~2'
        assert mixed.evaluate('c=>createStudyRoadmap(c)',other) is True
        assert mixed.evaluate('taskXP(today(),"geo")')==63 and game(mixed)==mixed_before
        course=records(mixed)[0]['study']['id'];assert mixed.evaluate('id=>removeStudyRoadmap(id)',course) is True
        assert mixed.evaluate('[taskXP(today(),"geo"),taskXP(today(),"geo~2")]')==[63,62]
        assert mixed.evaluate('plannedTasks(today())')==['geo','geo~2'] and game(mixed)==mixed_before and state(mixed)['questionVault']==real
        added=context(browser,fixture);added_before=game(added);new_topic=copy.deepcopy(one);del new_topic['slot']
        assert added.evaluate('c=>createStudyRoadmap(c)',new_topic) is True
        assert added.evaluate('rankWeights(today())')==added_before['rank']
        course=records(added)[0]['study']['id'];assert added.evaluate('id=>removeStudyRoadmap(id)',course) is True
        assert added.evaluate('plannedTasks(today())')==['geo'] and game(added)==added_before
        print('PASS: unstarted conversion cancellation restores original task/note/XP; unrelated source progress and earned XP remain exact while splitting/recombining one slot.')

        recovery=context(browser,fixture);assert recovery.evaluate('c=>createStudyRoadmap(c)',free_config) is True
        keys=[x['key'] for x in records(recovery)];preview=recovery.evaluate('keys=>sourceDistributionPreview(keys,"2026-12-15","2026-12-20")',keys)
        assert not preview.get('error');assert sum(x['amount'] for x in preview['entries'])==5
        assert not {'2026-12-16','2026-12-17'}.intersection(x['day'] for x in preview['entries'])
        assert recovery.evaluate('p=>scheduleSourceDistribution(p)',preview) is True
        saved=roundtrip(recovery);assert saved['questionVault']['books']==[]
        advance(recovery,1);recovery.locator('[data-tab="daily"]').click();recovery.locator('#studyTimerStart').click()
        timer_key='source:'+DAY+'|geo';recovery.locator(f'[data-study-task="{timer_key}"]').click();recovery.clock.run_for(60000);recovery.locator('#studyTimerStop').click()
        assert recovery.evaluate('studySessions(today()).at(-1).taskKey')==timer_key
        assert recovery.evaluate('studySessions(today()).at(-1).seconds')==60
        assert recovery.evaluate('baseEarned()')==cancel.evaluate('baseEarned()')
        past=context(browser,fixture);past_config=copy.deepcopy(one);past_config['start']=PAST
        assert past.evaluate('c=>createStudyRoadmap(c)',past_config) is True
        past_keys=[x['key'] for x in records(past)];past_preview=past.evaluate('keys=>sourceDistributionPreview(keys,today(),today())',past_keys)
        assert past.evaluate('p=>scheduleSourceDistribution(p)',past_preview) is True;advance(past,1)
        course=records(past)[0]['study']['id'];held=state(past)
        assert past.evaluate('id=>removeStudyRoadmap(id)',course) is False and state(past)==held
        print('PASS: bookless chapter/test recovery uses weekly load shares and same quota timer, no work XP from timer; historic missed allocations cannot be deleted.')

        cloud=copy.deepcopy(fixture);owner=context(browser,owner=True);assert owner.evaluate('c=>createStudyRoadmap(c)',one) is True
        owner.clock.run_for(1000);expect(owner.locator('#cloudStatus')).to_have_text('Kaydedildi')
        assert cloud['questionVault']['books']==[] and all(x.get('free') for x in cloud['sourcePlans'].values())
        second=context(browser,owner=True);assert second.evaluate('state.sourcePlans')==cloud['sourcePlans']
        coach=context(browser,coach=True);coach.clock.run_for(1);held=state(coach)
        assert coach.evaluate('c=>createStudyRoadmap(c)',one) is False
        assert progress(coach,DAY+'|geo',1,DAY) is False
        assert coach.evaluate('id=>removeStudyRoadmap(id)',records(coach)[0]['study']['id']) is False and state(coach)==held
        assert coach.locator('.freeStudyBtn').count()==0
        assert coach.locator('#studyRoadmapPanel').get_by_role('button',name='＋ Kaynaksız bölüm → test',exact=True).count()==0
        for pg in [owner,second,coach]:no_overflow(pg)
        assert not errors,errors
        print('PASS: existing cloud RPC/second device/coach preserve free goals, progress and dependencies; coach is read-only, old checks and books remain intact, no JavaScript errors.')
        browser.close()
finally:
    for ctx in contexts:
        try:ctx.close()
        except Exception:pass
    server.shutdown()
