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

try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
  page=context(browser,fixture);page.evaluate('state.checks[checkKey(today(),"geo")]=true;save();render()');original=state(page);earned=page.evaluate('baseEarned()');skills=page.evaluate('skillXP()')
  expect(row(page).get_by_role('button',name='Kaldır',exact=False)).to_be_enabled()
  accept_dialog=False;row(page).get_by_role('button',name='Kaldır',exact=False).click();assert state(page)==original
  accept_dialog=True;row(page).get_by_role('button',name='Kaldır',exact=False).click()
  assert page.evaluate('plannedTasks(today())')==[] and page.evaluate('baseEarned()')==earned and page.evaluate('skillXP()')==skills
  assert state(page)['studyTimer']==original['studyTimer'] and state(page)['questionVault']==original['questionVault']
  saved=state(page);page.reload(wait_until='networkidle');assert state(page)==saved;plan(page)
  page.locator('[data-tab="backupTab"]').click()
  with page.expect_download() as d:page.locator('#export').click()
  backup=json.loads(Path(d.value.path()).read_text());assert backup['state']==saved
  page.locator('#import').set_input_files({'name':'admin.json','mimeType':'application/json','buffer':json.dumps(backup).encode()});assert state(page)==saved
  print('PASS: completed tasks removable with exact cancel, history/earned XP/skill/book/timer retained, reload+JSON.')
  edit=context(browser,fixture);edit.evaluate('state.checks[checkKey(today(),"geo")]=true;save();render()');base=edit.evaluate('baseEarned()')
  row(edit).get_by_role('button',name='✏️ Düzenle',exact=False).click();m=edit.locator('dialog[open]');m.get_by_label('Görev adı',exact=True).fill('Hücre');m.get_by_label('Ders',exact=True).select_option('bio');m.get_by_label('Hedef türü',exact=True).select_option('page');m.get_by_label('Hedef adet',exact=True).fill('4');m.get_by_label('Plan notu',exact=True).fill('Sadece 4 sayfa');m.get_by_role('button',name='Değişiklikleri kaydet',exact=True).click()
  assert edit.evaluate('plannedTasks(today())')==['bio'] and edit.evaluate('baseEarned()')==base
  assert edit.evaluate('state.planNotes[today()].bio')=='Sadece 4 sayfa';no_overflow(edit)
  print('PASS: completed task editable into page goal, no repeated XP, notes and existing earned history retained.')
  incoming=copy.deepcopy(fixture);incoming['transfers']={PAST+'|geo':{'from':PAST,'slot':'geo','to':DAY,'baseline':0}};incoming['weekPlans'][DAY][DAY]=['bio']
  page=context(browser,incoming);existing_transfers=state(page)['transfers'];card=page.locator(f'.planCard[data-date="{DAY}"] .freePlanAdd');card.locator('select').select_option('bio');card.get_by_role('button',name='Sayfa',exact=True).click();card.get_by_label('Hedef adet',exact=True).fill('4');card.locator('textarea').fill('Hücre');card.get_by_role('button',name='Serbest çalışma ekle',exact=True).click()
  assert any(x.get('free') and not x.get('study') and x['target']==4 for x in state(page)['sourcePlans'].values())
  assert state(page)['transfers']==existing_transfers;no_overflow(page)
  card=page.locator(f'.planCard[data-date="{DAY}"] .freePlanAdd');card.get_by_role('button',name='Test',exact=True).click();card.get_by_label('Hedef adet',exact=True).fill('0');before=state(page);expect(card.get_by_role('button',name='Serbest çalışma ekle',exact=True)).to_be_disabled();assert state(page)==before
  card.get_by_label('Hedef adet',exact=True).fill('2');card.get_by_role('button',name='Serbest çalışma ekle',exact=True).click();no_overflow(page)
  assert page.evaluate('ownerRemovePlan(today())') is True and page.evaluate('plannedTasks(today())')==[]
  legacy=context(browser,fixture);old_xp=legacy.evaluate('baseEarned()');old_day='2026-10-05';assert legacy.evaluate('d=>ownerRemovePlan(d)',old_day) is True;assert legacy.evaluate('d=>plannedTasks(d)',old_day)==[];assert legacy.evaluate('baseEarned()')==old_xp
  old=state(legacy);legacy.reload(wait_until='networkidle');assert state(legacy)==old
  print('PASS: active day transfer permits plain page/test targets, invalid quantities disabled; whole days and legacy plans deletable with XP/history/reload intact.')
  source_fixture=copy.deepcopy(incoming);source_fixture['sourcePlans']={PAST+'|geo':{'bookId':'lesson','bookName':'LESSON','unit':'section','target':2,'days':{DAY:1}}};source_fixture['questionVault']['books'][0]['completedUnits']=1;source_fixture['questionVault']['books'][0]['sourceTrack']['days']={DAY:1}
  source_fixture['studyTimer']['running']={'day':DAY,'taskKey':'transfer:'+PAST+'|geo','label':'Geometri','startedAt':DAY+'T06:00:00Z','pausedSeconds':0,'pausedAt':None}
  source=context(browser,source_fixture);old_books=state(source)['questionVault'];old_xp=source.evaluate('baseEarned()');old_skill=source.evaluate('skillXP()')
  assert source.evaluate('resetDayPlan(today())') is True
  assert source.evaluate('plannedTasks(today())')==[] and source.evaluate('plannedTasks("2026-12-13")')==[]
  assert source.evaluate('baseEarned()')==old_xp and source.evaluate('skillXP()')==old_skill
  assert state(source)['questionVault']==old_books and state(source)['studyTimer']['running'] is None and len(state(source)['studyTimer']['sessions'])==2
  print('PASS: deleting target day also removes incoming source slot, archives partial XP without book progress loss, saves active transferred timer.')
  cloud=copy.deepcopy(fixture);owner=context(browser,owner=True);owner.evaluate('state.checks[checkKey(today(),"geo")]=true;save()');owner.clock.run_for(1000);assert owner.evaluate('ownerRemovePlan(today())') is True;owner.clock.run_for(1000);expect(owner.locator('#cloudStatus')).to_have_text('Kaydedildi')
  coach=context(browser,coach=True);before=state(coach);assert coach.evaluate('ownerRemovePlan(today())') is False and state(coach)==before
  assert not errors,errors
  print('PASS: cloud archive preserved and coach readonly, 360px no errors.')
  browser.close()
finally:server.shutdown()
