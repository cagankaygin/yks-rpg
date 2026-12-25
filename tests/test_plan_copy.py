"""Copy/paste daily plan definitions without copying progress, XP or recorded time."""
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

def preview(page,day=NEXT,mode='append'):
    result=page.evaluate('([d,m])=>planPastePreview(d,m)',[day,mode]);assert not result.get('error'),result;return result

def paste(page,p):return page.evaluate('p=>pastePlanDay(p)',p)
def source_records(saved,day):return {k:v for k,v in saved['sourcePlans'].items() if k.startswith(day+'|')}
def complete_xp(page,day):return page.evaluate('d=>completedStudies(d).reduce((n,x)=>n+x.xp,0)',day)
def restore_json(page,saved):
 page.locator('[data-tab="backupTab"]').click()
 with page.expect_download() as d:page.locator('#export').click()
 backup=json.loads(Path(d.value.path()).read_text());assert backup['state']==saved
 page.locator('#import').set_input_files({'name':'copied.json','mimeType':'application/json','buffer':json.dumps(backup).encode()})
 assert state(page)==saved

try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
  source=copy.deepcopy(fixture);source['weekPlans'][DAY][DAY]=['geo','geo~2','physics','bio'];source['weekPlans'][DAY][NEXT]=[]
  source['sourcePlans']={DAY+'|geo':{'bookId':'pages','bookName':'PAGES','unit':'page','target':3,'days':{DAY:1}},DAY+'|geo~2':{'bookId':'','bookName':'Ek geometri','free':True,'unit':'page','target':2,'days':{},'label':'Özel hedef'},DAY+'|bio':{'bookId':'','bookName':'Biyoloji testleri','free':True,'unit':'test','target':2,'days':{}}}
  source['questionVault']['books'][1]['completedUnits']=1;source['questionVault']['books'][1]['sourceTrack']={'base':0,'baseDay':PAST,'days':{DAY:1}}
  source['checks'][DAY+'|physics']=True
  source['planNotes'][DAY]['geo~2']='Kaydedilmiş not';source['planNotes'][DAY]['bio']='Hücre testleri'
  source['studyTimer']['parkBudgets']={DAY:{'geo':35,'physics':55,'mandatoryVault':15},NEXT:{'mandatoryVault':25}}
  page=context(browser,source);expect(page).to_have_title('YKS RPG V3.105')
  page.evaluate('planNoteDrafts.set(today()+"|geo~2",{text:"Henüz kaydedilmemiş plan notu",open:true})')
  initial=state(page);earned=page.evaluate('baseEarned()');source_skills=page.evaluate('skillXP()')
  card=page.locator(f'.planCard[data-date="{DAY}"]');card.get_by_role('button',name='📋 Kopyala',exact=True).click()
  assert state(page)==initial
  expect(page.locator('#planClipboardNotice')).to_contain_text('4 görev kopyalandı')
  target=page.locator(f'.planCard[data-date="{NEXT}"]');target.get_by_role('button',name='📥 Yapıştır',exact=True).click()
  modal=page.locator('dialog[open]');expect(modal.locator('.planPasteRow')).to_have_count(4);expect(modal).to_contain_text('Henüz kaydedilmemiş plan notu');no_overflow(page)
  before=state(page);modal.get_by_role('button',name='Vazgeç',exact=True).click();assert state(page)==before
  target.get_by_role('button',name='📥 Yapıştır',exact=True).click();page.locator('dialog[open]').get_by_role('button',name='Programı yapıştır',exact=True).click()
  expect(page.locator('dialog[open]')).to_have_count(0)
  keys=page.evaluate('plannedTasks("2026-12-15")');assert keys==['geo','geo~2','physics','bio']
  saved=state(page)
  for key,value in initial['sourcePlans'].items():assert saved['sourcePlans'][key]==value
  assert saved['planNotes'][DAY]==initial['planNotes'][DAY]
  assert saved['sourcePlans'][NEXT+'|geo']['bookId']=='pages'
  assert saved['sourcePlans'][NEXT+'|geo']['target']==3 and saved['sourcePlans'][NEXT+'|geo']['days']=={}
  assert saved['sourcePlans'][NEXT+'|geo~2']['label']=='Özel hedef'
  assert saved['planNotes'][NEXT]['geo~2']=='Henüz kaydedilmemiş plan notu'
  assert saved['planNotes'][NEXT]['bio']=='Hücre testleri'
  assert all(not page.evaluate('([d,k])=>isDone(d,k)',[NEXT,k]) for k in keys)
  assert page.evaluate('baseEarned()')==earned and page.evaluate('skillXP()')==source_skills
  assert saved['studyTimer']['sessions']==initial['studyTimer']['sessions'] and saved['studyTimer']['running']==initial['studyTimer']['running']
  assert saved['questionVault']==initial['questionVault']
  assert saved['studyTimer']['parkBudgets'][NEXT]=={'geo':35,'physics':55,'mandatoryVault':25}
  assert saved['sourceSchedules']==initial['sourceSchedules'] and saved['transfers']==initial['transfers']
  assert not page.evaluate('sourcePlanChange("2026-12-15","geo",1,"2026-12-15")')
  no_overflow(page);page.screenshot(path='/tmp/yks-plan-copy-360.png')
  page.reload(wait_until='networkidle');assert state(page)==saved
  restore_json(page,saved)
  print('PASS: actual 360px copy/paste carries Normal/page/test definitions, order, labels, saved/draft notes, source identity and optional budget settings; progress, XP and stopwatch sessions not copied; cancel/reload/JSON preserve data.')

  # One in-app copy survives navigation to another week.
  plan(page);assert page.evaluate('copyPlanDay(today())')
  page.locator('#planWeek').fill('2026-12-21');page.locator('#planWeek').dispatch_event('change')
  week_target=page.locator('.planCard[data-date="2026-12-22"]');expect(week_target.get_by_role('button',name='📥 Yapıştır',exact=True)).to_be_enabled()
  assert paste(page,preview(page,'2026-12-22'))
  assert len(page.evaluate('plannedTasks("2026-12-22")'))==4
  print('PASS: clipboard survives changing weeks and one copy can be pasted into multiple different days.')

  # Append preserves started target tasks and their frozen XP share.
  append=copy.deepcopy(fixture);append['checks'][PAST+'|geo']=True
  added=context(browser,append);before=state(added);old=added.evaluate('taskXP("2026-12-13","geo")');old_work=complete_xp(added,PAST)
  assert added.evaluate('copyPlanDay(today())');pv=preview(added,PAST)
  assert pv['entries'][0]['slot']=='geo~2' and pv['budgets'][PAST+'|geo~2']==0
  assert paste(added,pv)
  assert added.evaluate('isDone("2026-12-13","geo")') and added.evaluate('taskXP("2026-12-13","geo")')==old
  assert complete_xp(added,PAST)==old_work
  assert state(added)['checks']==before['checks'] and state(added)['studyTimer']['sessions']==before['studyTimer']['sessions']
  print('PASS: append into a past started day preserves old checks, recorded sessions, earned XP and original budget; new same-subject copies get no duplicate reward.')

  # Replace completed work: archive XP, keep old sessions, use a fresh identity.
  replacing=copy.deepcopy(fixture);replacing['checks'][DAY+'|geo']=True
  replacing['studyTimer']['parkBudgets']={PAST:{'geo':45},DAY:{'geo':30}}
  replaced=context(browser,replacing)
  replaced.evaluate('state.studyTimer.running={day:today(),taskKey:"geo",label:"Geometri",startedAt:new Date(Date.now()-120000).toISOString(),pausedSeconds:0,pausedAt:null};planNoteDrafts.set(today()+"|geo",{text:"Eski hedefin taslak notu",open:true})')
  assert replaced.evaluate('copyPlanDay("2026-12-13")');old_work=complete_xp(replaced,DAY);before=state(replaced)
  pv=preview(replaced,DAY,'replace');assert pv['entries'][0]['slot']=='geo~2' and pv['budgets'][DAY+'|geo~2']==0
  accept_dialog=False;assert not paste(replaced,pv);assert state(replaced)==before
  accept_dialog=True;assert paste(replaced,pv)
  assert replaced.evaluate('plannedTasks(today())')==['geo~2']
  after=state(replaced);assert after['studyTimer']['running'] is None
  assert len(after['studyTimer']['sessions'])==len(before['studyTimer']['sessions'])+1
  assert after['studyTimer']['parkBudgets'][DAY]=={'geo~2':45}
  assert replaced.evaluate('studyTaskSeconds(today(),"geo~2",false)')==0
  assert complete_xp(replaced,DAY)==old_work
  assert after['planHistory'][-1]['record']['note']=='Eski hedefin taslak notu'
  assert after['manualPlanBackups'][0]['notes'][DAY]['geo']=='Eski hedefin taslak notu'
  assert replaced.evaluate('sourcePlanChange(today(),"geo~2",1,today())')
  assert complete_xp(replaced,DAY)==old_work
  assert paste(replaced,preview(replaced,DAY,'replace'))
  assert replaced.evaluate('plannedTasks(today())')==['geo~3']
  assert replaced.evaluate('taskXP(today(),"geo~3")')==0
  saved=state(replaced);replaced.reload(wait_until='networkidle');assert state(replaced)==saved
  print('PASS: confirmed replace backs up/archives completed work and draft notes, saves the running timer, uses fresh task IDs, preserves earned XP and prevents repeated reward/time-budget inheritance through reload.')

  # Validate combined source reservations atomically, releasing only overwritten pending goals.
  limited=copy.deepcopy(fixture);limited['questionVault']['books'][1]['totalUnits']=10
  limited['sourcePlans']={d+'|geo':{'bookId':'pages','bookName':'PAGES','unit':'page','target':4,'days':{}} for d in [DAY,NEXT]}
  cap=context(browser,limited);assert cap.evaluate('copyPlanDay(today())');before=state(cap)
  error=cap.evaluate('planPastePreview("2026-12-16")');assert 'error' in error
  assert state(cap)==before and not paste(cap,error)
  pv=preview(cap,NEXT,'replace');assert paste(cap,pv)
  assert cap.evaluate('sourcePlanReserved("pages")')==8
  assert state(cap)['questionVault']==before['questionVault']
  assert source_records(state(cap),DAY)==source_records(before,DAY)
  print('PASS: insufficient book capacity blocks all writes; replacing a pending goal releases its reservation exactly once without changing book progress or the original plan.')

  # A changed destination or new clipboard invalidates a stale preview.
  stale=context(browser,fixture);assert stale.evaluate('copyPlanDay("2026-12-13")')
  pv=preview(stale,DAY);stale.evaluate('writePlanNote(today(),"geo","Değişen hedef notu")');before=state(stale)
  assert not paste(stale,pv) and state(stale)==before
  assert stale.evaluate('planPastePreview("2026-12-13").error')
  print('PASS: stale previews and same-day paste are refused without mutation.')

  cloud=copy.deepcopy(source);owner=context(browser,owner=True);assert owner.evaluate('copyPlanDay(today())')
  assert paste(owner,preview(owner));owner.clock.run_for(1000);expect(owner.locator('#cloudStatus')).to_have_text('Kaydedildi')
  coach=context(browser,coach=True);before=state(coach)
  assert coach.locator('.planCopyActions').count()==0
  assert not coach.evaluate('copyPlanDay(today())') and not coach.evaluate('pastePlanDay({day:"2026-12-15"})')
  assert state(coach)==before
  assert source_records(state(coach),NEXT)==source_records(cloud,NEXT)
  for width,height in [(360,640),(768,1024)]:
   page.set_viewport_size({'width':width,'height':height});no_overflow(page)
  assert not errors,errors
  print('PASS: existing cloud state carries pasted plans, coach cannot copy/paste or mutate records, mobile/tablet no overflow or JavaScript errors.')
  browser.close()
finally:server.shutdown()
