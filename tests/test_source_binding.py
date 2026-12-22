"""Attach source section targets to existing slots without reallocating XP/history."""
import argparse,copy,functools,http.server,json,shutil,threading,urllib.request
from datetime import datetime,timedelta,timezone
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--supabase-js',type=Path);args=parser.parse_args()
root=Path(__file__).resolve().parents[1];cdn='https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2'
library=args.supabase_js.read_bytes() if args.supabase_js else urllib.request.urlopen(cdn,timeout=30).read()
KEY='yks-xp-final-v1';DAY='2026-12-14';PAST='2026-12-13';NEXT='2026-12-15';TOKEN='synthetic-source-binding-owner-1234567'
NOW=datetime(2026,12,14,6,tzinfo=timezone.utc)
def book(id,unit='page',subject='geo',completed=0):
    return {'id':id,'name':id.upper(),'subject':subject,'progressUnit':unit,'totalUnits':12,'completedUnits':completed,'createdAt':PAST,
            'progressUpdatedAt':DAY,'sourceTrack':{'base':0,'baseDay':PAST,'days':{DAY:completed} if completed else {}}}
fixture={'checks':{'2026-10-05|tyt':True,'2026-12-12|extra:bio':True},'rests':{},'balanceReset':{'id':'2026-12-17-balance-only','offset':0},
 'weekPlans':{'2026-12-07':{PAST:['geo']},DAY:{DAY:['geo'],NEXT:['geo']}},'planNotes':{DAY:{'geo':'Fonksiyonlar konu anlatımı'},PAST:{'geo':'Eski plan notu'}},
 'questionVault':{'books':[book('lesson'),book('pages','page'),book('other','page','physics')],'questions':[]},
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

try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),headless=True,args=['--no-sandbox'])
        page=context(browser,fixture);before=state(page);before_game=game(page)
        expect(page).to_have_title('YKS RPG V3.100');row(page).get_by_role('button',name='📚 Kaynak bağla',exact=True).click()
        modal=page.locator('dialog[open]');expect(modal).to_contain_text('Göreve kaynak bağla')
        assert modal.get_by_label('Kaynak',exact=True).locator('option[value="other"]').count()==0
        modal.get_by_label('Kaynak',exact=True).select_option('pages');modal.get_by_role('button',name='Sayfa',exact=True).click();expect(modal.get_by_label('Hedef adet',exact=True)).to_have_value('1')
        modal.get_by_label('Kaynak',exact=True).select_option('lesson');modal.get_by_role('button',name='Sayfa',exact=True).click();modal.get_by_label('Hedef adet',exact=True).fill('6');no_overflow(page)
        modal.get_by_role('button',name='Vazgeç',exact=True).click();assert state(page)==before
        row(page).get_by_role('button',name='📚 Kaynak bağla',exact=True).click();modal=page.locator('dialog[open]')
        modal.get_by_label('Kaynak',exact=True).select_option('lesson');modal.get_by_role('button',name='Sayfa',exact=True).click();modal.get_by_label('Hedef adet',exact=True).fill('6')
        accept_dialog=False;modal.get_by_role('button',name='Kaynağı göreve bağla',exact=True).click();assert state(page)==before
        accept_dialog=True;modal.get_by_role('button',name='Kaynağı göreve bağla',exact=True).click();expect(page.locator('dialog[open]')).to_have_count(0)
        attached=state(page);assert attached['sourcePlans'][DAY+'|geo']=={'bookId':'lesson','bookName':'LESSON','unit':'page','target':6,'days':{}}
        assert page.evaluate('plannedTasks(today())')==['geo'];assert game(page)==before_game
        for field in ['weekPlans','checks','planNotes','questionVault','studyTimer','rewardBuys','chestClaims']:
            assert attached[field]==before[field],field
        assert page.evaluate('taskXP(today(),"geo")')==125
        assert attached['manualPlanBackups'][0]['sources']=={}
        expect(row(page)).to_contain_text('6 sayfa');no_overflow(page)
        page.reload(wait_until='networkidle');assert state(page)==attached;plan(page)
        page.locator('[data-tab="backupTab"]').click()
        with page.expect_download() as d:page.locator('#export').click()
        backup=json.loads(Path(d.value.path()).read_text());assert backup['state']==attached
        page.locator('#import').set_input_files({'name':'source-binding.json','mimeType':'application/json','buffer':json.dumps(backup).encode()});assert state(page)==attached;plan(page)
        accept_dialog=False;row(page).get_by_role('button',name='Kaynağı ayır',exact=True).click();assert state(page)==attached
        accept_dialog=True;row(page).get_by_role('button',name='Kaynağı ayır',exact=True).click()
        assert page.evaluate('sourcePlan(today(),"geo")') is None and game(page)==before_game
        assert page.evaluate('sourcePlanReserved("lesson")')==0 and page.evaluate('plannedTasks(today())')==['geo']
        assert page.evaluate('bindSourcePlan(today(),"geo","lesson",6)') is True
        assert page.evaluate('sourcePlanChange(today(),"geo",1,today())') is True
        assert page.evaluate('taskEarnedXP(today(),"geo")')==20
        progressed=state(page);assert page.evaluate('detachSourcePlan(today(),"geo")') is False;assert state(page)==progressed
        expect(row(page).get_by_role('button',name='Kaynağı ayır',exact=True)).to_be_disabled()
        print('PASS: actual source/page binding UI filters subject and unit, cancel is exact; same slot/XP/Rank/Boss/streak/quest/notes/timers retained; undo before progress, 1/6 page progress, reload and JSON.')

        mixed_fixture=copy.deepcopy(fixture);mixed_fixture['weekPlans'][DAY][DAY]=['geo','geo~2'];mixed_fixture['questionVault']['books'].append(book('started',completed=1))
        mixed_fixture['sourcePlans']={DAY+'|geo':{'bookId':'started','bookName':'STARTED','unit':'page','target':2,'days':{DAY:1}}}
        mixed=context(browser,mixed_fixture);mixed_before=game(mixed);shares=mixed.evaluate('[taskXP(today(),"geo"),taskXP(today(),"geo~2")]')
        assert mixed.evaluate('bindSourcePlan(today(),"geo~2","lesson",4)') is True
        assert mixed.evaluate('[taskXP(today(),"geo"),taskXP(today(),"geo~2")]')==shares and game(mixed)==mixed_before
        assert mixed.evaluate('detachSourcePlan(today(),"geo~2")') is True and game(mixed)==mixed_before
        assert mixed.evaluate('[taskXP(today(),"geo"),taskXP(today(),"geo~2")]')==shares
        old=context(browser,fixture);old_before=state(old)
        assert old.evaluate('bindSourcePlan("2026-12-13","geo","lesson",4)') is True
        assert old.evaluate('plannedTasks("2026-12-13")')==['geo'];assert old.evaluate('sourcePlanCount(sourcePlan("2026-12-13","geo"))')==0
        assert old.evaluate('state.checks')==old_before['checks']
        preview=old.evaluate('sourceDistributionPreview(["2026-12-13|geo"],"2026-12-15","2026-12-20")');assert not preview.get('error') and sum(e['amount'] for e in preview['entries'])==4
        print('PASS: attaching/detaching beside a started same-unit source freezes all original XP shares; past unfinished slots retain history and enter weighted recovery without added slots.')

        creation=context(browser,fixture);row(creation).get_by_role('button',name='📚 Kaynak bağla',exact=True).click()
        creation.locator('dialog[open]').get_by_role('button',name='＋ Kaynak tanımla',exact=True).click();modal=creation.locator('dialog[open]')
        expect(modal.get_by_label('Ders',exact=True)).to_have_value('geo');expect(modal.get_by_label('Birim',exact=True)).to_have_value('test')
        modal.get_by_label('Birim',exact=True).select_option('page');modal.get_by_label('Kaynak adı',exact=True).fill('Yeni Sayfa Kitabı');modal.get_by_label('Toplam',exact=True).fill('6');no_overflow(creation)
        modal.get_by_role('button',name='Kaynağı kaydet',exact=True).click();modal=creation.locator('dialog[open]')
        expect(modal).to_contain_text('Göreve kaynak bağla');expect(modal.get_by_label('Hedef adet',exact=True)).to_have_value('1')
        new_id=modal.get_by_label('Kaynak',exact=True).input_value();assert new_id
        modal.get_by_role('button',name='Sayfa',exact=True).click();modal.get_by_label('Hedef adet',exact=True).fill('2');modal.get_by_role('button',name='Kaynağı göreve bağla',exact=True).click()
        assert creation.evaluate('sourcePlan(today(),"geo").bookId')==new_id
        source_form=creation.locator(f'.planCard[data-date="{NEXT}"] .sourcePlanAdd')
        source_form.get_by_label('Kaynak seç',exact=True).select_option('lesson');source_form.get_by_role('button',name='Sayfa',exact=True).click();expect(source_form.get_by_label('Hedef adet',exact=True)).to_have_value('1')
        source_form.get_by_label('Hedef adet',exact=True).fill('2');source_form.get_by_role('button',name='Kaynak görevini ekle',exact=True).click()
        assert creation.evaluate('sourcePlan("2026-12-15","geo~2").unit')=='page'
        no_overflow(creation);creation.set_viewport_size({'width':1280,'height':900});no_overflow(creation)
        print('PASS: new-source shortcut preselects subject/unit and returns to binding; standalone source form exposes Hedef adet; 360px and desktop fit.')

        guards=context(browser,fixture);guard_before=state(guards)
        assert guards.evaluate('bindSourcePlan(today(),"geo","other",2)') is False
        assert guards.evaluate('bindSourcePlan(today(),"geo","lesson",13)') is False
        assert state(guards)==guard_before
        guards.evaluate('state.checks[checkKey(today(),"geo")]=true;save();render()');guard_before=state(guards)
        assert guards.evaluate('bindSourcePlan(today(),"geo","lesson",2)') is False and state(guards)==guard_before
        cloud=copy.deepcopy(fixture);owner=context(browser,owner=True)
        assert owner.evaluate('bindSourcePlan(today(),"geo","lesson",3)') is True;owner.clock.run_for(1000)
        expect(owner.locator('#cloudStatus')).to_have_text('Kaydedildi');assert cloud['sourcePlans'][DAY+'|geo']['unit']=='page'
        second=context(browser,owner=True);assert second.evaluate('state.sourcePlans')==cloud['sourcePlans']
        coach=context(browser,coach=True);coach.clock.run_for(1);coach_before=state(coach)
        expect(row(coach)).to_contain_text('3 sayfa');assert coach.locator('.sourceBindingBtn').count()==0
        assert coach.evaluate('bindSourcePlan(today(),"geo","lesson",2)') is False
        assert coach.evaluate('detachSourcePlan(today(),"geo")') is False and state(coach)==coach_before
        for pg in [owner,second,coach]:no_overflow(pg)
        assert not errors,errors
        print('PASS: invalid/wrong-subject/over-capacity/completed guards are read-only; existing cloud RPC, second device and coach carry source bindings; no JavaScript errors.')
        browser.close()
finally:
    for ctx in contexts:
        try:ctx.close()
        except Exception:pass
    server.shutdown()
