"""Regression: classic normal/page/test tasks with optional source."""
import argparse,copy,functools,http.server,json,shutil,threading,urllib.request
from datetime import datetime,timedelta,timezone
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--supabase-js',type=Path)
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
cdn='https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2'
library=args.supabase_js.read_bytes() if args.supabase_js else urllib.request.urlopen(cdn,timeout=30).read()
DAY='2026-12-19';PREV='2026-12-18';WEEK='2026-12-14';NOW=datetime(2026,12,19,7,45,tzinfo=timezone.utc)
book={'id':'bio-pages','name':'Biyoloji soru bankası','subject':'bio','planOnly':True,'progressUnit':'page','totalUnits':80,'completedUnits':0,'createdAt':PREV,'sourceTrack':{'base':0,'baseDay':PREV,'days':{}}}
fixture={'weekPlans':{WEEK:{PREV:['geo'],DAY:['bio','physics']}},'checks':{DAY+'|physics':True},
 'transfers':{PREV+'|geo':{'from':PREV,'to':DAY,'slot':'geo','baseline':0}},
 'planNotes':{DAY:{'bio':'Eski biyoloji görevi'}},'questionVault':{'books':[book],'questions':[]}}
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/';errors=[];messages=[]
def context(browser,initial=fixture):
    ctx=browser.new_context(viewport={'width':360,'height':900},timezone_id='Europe/Istanbul',reduced_motion='reduce')
    ctx.route(cdn,lambda r:r.fulfill(body=library,content_type='application/javascript'))
    ctx.add_init_script('if(!localStorage.getItem("yks-xp-final-v1"))localStorage.setItem("yks-xp-final-v1",'+json.dumps(json.dumps(initial))+')')
    page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
    def dialog(d):
        messages.append((d.type,d.message));d.accept()
    page.on('dialog',dialog);page.clock.install(time=NOW);page.clock.pause_at(NOW+timedelta(seconds=1));page.goto(url,wait_until='networkidle');plan(page)
    return ctx,page
def plan(page):
    page.locator('[data-tab="planTab"]').click()
def form(page,source=False):
    return page.locator(f'.planCard[data-date="{DAY}"] .'+('sourcePlanAdd' if source else 'freePlanAdd'))
def select(page,subject='bio',source=False):
    f=form(page,source)
    f.get_by_label('Kaynak seç' if source else DAY+' eklenecek ders',exact=True).select_option('bio-pages' if source else subject)
    return f
def read(page):
    return page.evaluate('JSON.parse(JSON.stringify(state))')
def slots(page):
    return page.evaluate('plannedTasks(today())')
def source_plans(page):
    return page.evaluate('Object.entries(state.sourcePlans).map(([key,p])=>({key,...p}))')
def no_overflow(page):
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    for dialog in page.locator('dialog[open]').all():
        assert dialog.evaluate('el=>el.scrollWidth<=el.clientWidth')
def progress(page,key,n):
    return page.evaluate('([key,n])=>{const r=recoveryRef(key);return sourcePlanChange(r.day,r.slot,n,today())}',[key,n])
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),headless=True,args=['--no-sandbox'])
        ctx,page=context(browser);before=read(page);earned=page.evaluate('taskEarnedXP(today(),"physics")')
        expect(page).to_have_title('YKS RPG V3.106')
        assert page.locator('#studyRoadmapPanel,.freeStudyBtn').count()==0
        for source in [False,True]:
            f=form(page,source);assert f.locator('.studyMode button').all_text_contents()==['Normal','Sayfa','Test']
            expect(f.get_by_label('Hedef adet',exact=True)).to_be_hidden()
        f=select(page,source=True)
        f.get_by_role('button',name='Kaynak görevini ekle').click()
        normal=source_plans(page)[0];assert normal['unit']=='task' and normal['untracked']
        assert page.evaluate('sourcePlanReserved("bio-pages")')==0
        page.locator('[data-tab="daily"]').click()
        task=page.locator('#tasks .task').filter(has_text='Biyoloji soru bankası')
        expect(task.locator('input[type=checkbox]')).to_be_enabled();task.locator('input[type=checkbox]').check()
        assert page.evaluate('isDone(today(),"bio~2")') and page.evaluate('vaultBook("bio-pages").completedUnits')==0
        plan(page);f=select(page,source=True);f.get_by_role('button',name='Sayfa',exact=True).click()
        f.get_by_label('Hedef adet',exact=True).fill('0');expect(f.get_by_role('button',name='Kaynak görevini ekle')).to_be_disabled()
        f.get_by_label('Hedef adet',exact=True).fill('4');f.locator('textarea').fill('Hücre · 3. bölüm')
        f.get_by_role('button',name='Kaynak görevini ekle').click()
        page_goal=source_plans(page)[1];assert page_goal['unit']=='page' and not page_goal.get('untracked')
        assert progress(page,page_goal['key'],2) and page.evaluate('vaultBook("bio-pages").completedUnits')==2
        f=select(page,source=True);f.get_by_role('button',name='Test',exact=True).click()
        f.get_by_label('Hedef adet',exact=True).fill('3');f.get_by_role('button',name='Kaynak görevini ekle').click()
        test=source_plans(page)[2];assert test['unit']=='test' and test['untracked']
        assert progress(page,test['key'],1) and page.evaluate('vaultBook("bio-pages").completedUnits')==2
        f=select(page,subject='chem');f.get_by_role('button',name='Sayfa',exact=True).click()
        f.get_by_label('Hedef adet',exact=True).fill('5');f.get_by_role('button',name='Serbest çalışma ekle').click()
        free=source_plans(page)[3];assert free['free'] and free['unit']=='page' and free['target']==5
        assert progress(page,free['key'],2)
        f=select(page,subject='chem');f.get_by_role('button',name='Test',exact=True).click();f.get_by_label('Hedef adet',exact=True).fill('2');f.get_by_role('button',name='Serbest çalışma ekle').click()
        free_test=source_plans(page)[4];assert free_test['free'] and free_test['unit']=='test';assert progress(page,free_test['key'],1)
        f=select(page,subject='geo');f.get_by_role('button',name='Normal',exact=True).click();f.locator('textarea').fill('Üçgenler 2. bölüm')
        f.get_by_role('button',name='Serbest çalışma ekle').click();assert 'geo' in slots(page)
        assert read(page)['planNotes'][DAY]['geo']=='Üçgenler 2. bölüm'
        assert read(page)['planNotes'][DAY]['bio']=='Eski biyoloji görevi'
        assert read(page)['transfers']==before['transfers']
        assert page.evaluate('taskEarnedXP(today(),"physics")')==earned
        assert page.evaluate('vaultBook("bio-pages").completedUnits')==2
        saved=read(page);page.reload(wait_until='networkidle');assert read(page)==saved
        plan(page);no_overflow(page);page.set_viewport_size({'width':960,'height':1280});no_overflow(page)
        assert not errors,errors
        print('PASS: six classic study modes, mobile/tablet, optional target, correct source progress, notes, prior XP/transfer and reload; no chapter UI.')
        browser.close()
finally:server.shutdown()
