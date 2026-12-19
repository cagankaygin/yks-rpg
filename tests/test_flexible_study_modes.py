"""Regression: optional normal/page/chapter study, same-day incoming transfer and inline errors."""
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
def chapter(page,f,tests=4):
    f.get_by_role('button',name='Bölüm / test',exact=True).click()
    f.get_by_role('button',name='Bölüm planını aç',exact=True).click()
    m=page.locator('dialog[open]');m.get_by_label('Konu adı',exact=True).fill('Hücre')
    m.get_by_label('Çözüm birimi',exact=True).select_option('page')
    m.get_by_label('1. bölüm konu sayfaları',exact=True).fill('1')
    m.get_by_label('1. bölüm çözüm testi sayfası',exact=True).fill(str(tests))
    no_overflow(page);return m
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),headless=True,args=['--no-sandbox'])
        ctx,page=context(browser)
        assert page.evaluate('dayHasTransfer(today())') is True
        before=read(page);earned=page.evaluate('taskEarnedXP(today(),"physics")');before_messages=len(messages)
        f=select(page);m=chapter(page,f,-1)
        m.get_by_role('button',name='Planı oluştur').click()
        expect(m.get_by_role('alert')).to_contain_text('0–10000 arasında')
        assert len(messages)==before_messages and read(page)==before
        m.get_by_label('1. bölüm çözüm testi sayfası',exact=True).fill('4')
        m.get_by_role('button',name='Planı oluştur').click()
        expect(page.locator('dialog[open]')).to_have_count(0)
        assert len(messages)==before_messages+1 and messages[-1][0]=='confirm'
        items=source_plans(page);assert len(items)==2 and all(x['free'] for x in items)
        assert slots(page)==['bio','physics','bio~2','bio~3'];assert read(page)['transfers']==before['transfers']
        assert read(page)['planNotes'][DAY]['bio']=='Eski biyoloji görevi'
        assert page.evaluate('taskEarnedXP(today(),"physics")')==earned
        assert progress(page,items[1]['key'],1) is False
        assert progress(page,items[0]['key'],1) is True and progress(page,items[1]['key'],4) is True
        assert read(page)['questionVault']==before['questionVault']
        saved=read(page);page.reload(wait_until='networkidle');assert read(page)==saved
        plan(page);overview=page.locator('#studyRoadmapPanel');expect(overview).to_contain_text('Hücre')
        expect(overview.locator('details')).not_to_have_attribute('open','')
        overview.locator('summary').click();expect(overview).to_contain_text('Bölüm · s. 1')
        page.set_viewport_size({'width':960,'height':1280});no_overflow(page);ctx.close()
        print('PASS: screenshot scenario (same-day transfer, unrelated completed task, free chapter + 4 pages) creates correctly; invalid target produces one inline message, no generic second alert; dependency/history/reload preserved.')
        # A completed same-subject task preserves its XP while new chapter can be added.
        done=copy.deepcopy(fixture);done['checks'][DAY+'|bio']=True
        ctx,page=context(browser,done);xp=page.evaluate('taskEarnedXP(today(),"bio")')
        m=chapter(page,select(page));m.get_by_role('button',name='Planı oluştur').click()
        expect(page.locator('dialog[open]')).to_have_count(0)
        assert page.evaluate('taskEarnedXP(today(),"bio")')==xp
        assert page.evaluate('[taskXP(today(),"bio~2"),taskXP(today(),"bio~3")]')==[0,0]
        ctx.close()
        print('PASS: completed same-subject XP stays fixed; new study accepted with explicit zero-XP confirmation.')
        # Normal source and optional quantities.
        ctx,page=context(browser);f=select(page,source=True)
        expect(f.get_by_role('button',name='Normal',exact=True)).to_have_attribute('aria-pressed','true')
        expect(f.get_by_label('Hedef adet',exact=True)).to_be_hidden()
        f.get_by_role('button',name='Kaynak görevini ekle').click()
        normal=source_plans(page)[0];assert normal['unit']=='task' and normal['untracked'] and normal['bookId']=='bio-pages'
        assert page.evaluate('sourcePlanReserved("bio-pages")')==0
        page.locator('[data-tab="daily"]').click()
        task=page.locator('#tasks .task').filter(has_text='Biyoloji soru bankası')
        expect(task.locator('input[type=checkbox]')).to_be_enabled();task.locator('input[type=checkbox]').check()
        assert page.evaluate('isDone(today(),"bio~2")') and page.evaluate('vaultBook("bio-pages").completedUnits')==0
        plan(page);f=select(page,source=True);f.get_by_role('button',name='Sayfa / adet',exact=True).click()
        f.get_by_label('Hedef birimi',exact=True).select_option('page');f.get_by_label('Hedef adet',exact=True).fill('4')
        f.get_by_role('button',name='Kaynak görevini ekle').click()
        page_goal=source_plans(page)[1];assert page_goal['unit']=='page' and not page_goal.get('untracked')
        assert progress(page,page_goal['key'],2) and page.evaluate('vaultBook("bio-pages").completedUnits')==2
        f=select(page,subject='chem');f.get_by_role('button',name='Sayfa / adet',exact=True).click()
        f.get_by_label('Hedef adet',exact=True).fill('5');f.get_by_role('button',name='Serbest çalışma ekle').click()
        free=source_plans(page)[2];assert free['free'] and free['unit']=='page' and free['target']==5
        assert progress(page,free['key'],2)
        assert page.evaluate('vaultBook("bio-pages").completedUnits')==2
        ctx.close()
        print('PASS: normal source is a checkbox with no reservation or book increment; independently selected page mode works with and without a book.')
        # Source chapter using the same page book, no chapter-unit book requirement.
        ctx,page=context(browser);m=chapter(page,select(page,source=True))
        m.get_by_role('button',name='Planı oluştur').click();expect(page.locator('dialog[open]')).to_have_count(0)
        lesson,test=source_plans(page);assert lesson['unit']=='section' and lesson['untracked'] and test['unit']=='page' and not test.get('untracked')
        assert page.evaluate('sourcePlanReserved("bio-pages")')==4
        assert progress(page,lesson['key'],1) and page.evaluate('vaultBook("bio-pages").completedUnits')==0
        assert progress(page,test['key'],4) and page.evaluate('vaultBook("bio-pages").completedUnits')==4
        saved=read(page);page.reload(wait_until='networkidle');assert read(page)==saved
        no_overflow(page);ctx.close()
        print('PASS: source chapter works with an ordinary page-based book, lesson does not consume a page and tests update exactly the planned amount; reload stable.')

        # Screenshot scenario: first two chapters already finished; retain original numbering.
        ctx,page=context(browser)
        before=read(page);m=chapter(page,select(page));m.get_by_label('Bölüm sayısı',exact=True).fill('5')
        m.get_by_label('Çözüm birimi',exact=True).select_option('test')
        for section,count in enumerate([0,0,3,1,4],1):
            m.get_by_label(f'{section}. bölüm test sayısı',exact=True).fill(str(count))
            if section<=2:m.get_by_label(f'{section}. bölüm konusu önceden tamamlandı',exact=True).check()
        expect(m.locator('.studySectionFinished')).to_have_count(2);no_overflow(page)
        m.get_by_role('button',name='Planı oluştur').click();expect(page.locator('dialog[open]')).to_have_count(0)
        items=source_plans(page);assert len(items)==6 and [x['study']['section'] for x in items]==[3,3,4,4,5,5]
        assert all(x['study']['priorSections']==[1,2] for x in items)
        assert [x['key'].split('|')[0] for x in items]==[DAY,DAY,'2026-12-20','2026-12-20','2026-12-21','2026-12-21']
        assert [x['target'] for x in items if x['study']['role']=='test']==[3,1,4]
        assert [x['study']['prerequisite'] for x in items]==['']+[x['key'] for x in items[:-1]]
        assert read(page)['questionVault']==before['questionVault'] and read(page)['checks']==before['checks']
        assert page.evaluate('baseEarned()')==page.evaluate('taskEarnedXP(today(),"physics")')
        overview=page.locator('#studyRoadmapPanel');overview.locator('summary').click()
        expect(overview).to_contain_text('✓ 1. bölüm');expect(overview).to_contain_text('✓ 2. bölüm')
        expect(overview).to_contain_text('Önceden tamamlandı')
        preview=page.evaluate('keys=>sourceDistributionPreview(keys,today(),"2026-12-25")',[x['key'] for x in items]);assert not preview.get('error'),preview
        saved=read(page);page.reload(wait_until='networkidle');assert read(page)==saved
        ctx.close()
        print('PASS: five chapters with 1–2 already complete and 3/1/4 tests create only chapters 3–5, exact numbering, no fake days or XP, dependencies, weighted recovery, reload and visible previous completion.')
        # Zero-test lesson only and already-finished topic test only; converted original must restore.
        ctx,page=context(browser);before=read(page)
        xp=page.evaluate('taskXP(today(),"bio")')
        config={'independent':True,'subject':'bio','title':'Tamamlanmış adımlar','start':DAY,'slot':'bio','testUnit':'test','sections':[
            {'topicDone':True,'tests':0},{'topicDone':True,'tests':3},{'tests':0}]}
        assert page.evaluate('c=>createStudyRoadmap(c)',config)
        items=source_plans(page);assert [(x['study']['section'],x['study']['role']) for x in items]==[(2,'test'),(3,'lesson')]
        assert items[0]['key']==DAY+'|bio' and items[0]['study']['reused'] and items[0]['study']['topicDone']
        assert page.evaluate('taskXP(today(),"bio")')==xp
        assert read(page)['planNotes'][DAY]['bio']==before['planNotes'][DAY]['bio']
        assert items[1]['study']['prerequisite']==items[0]['key']
        saved=read(page);page.reload(wait_until='networkidle');assert read(page)==saved
        assert page.evaluate('id=>removeStudyRoadmap(id)',items[0]['study']['id'])
        assert slots(page)==['bio','physics'] and page.evaluate('taskXP(today(),"bio")')==xp
        assert read(page)['planNotes']==before['planNotes'] and read(page)['questionVault']==before['questionVault']
        held=read(page);all_done=copy.deepcopy(config);all_done['sections']=[{'topicDone':True,'tests':0}]
        assert not page.evaluate('c=>createStudyRoadmap(c)',all_done) and read(page)==held
        ctx.close()
        print('PASS: topic-only and test-only sections preserve ordering; conversion skips already finished sections, restores former task/XP/note, retains metadata on reload; all-done plan rejected without mutation.')
        # Source chapter capacity and recorded progress exclude prior work.
        src_fixture=copy.deepcopy(fixture)
        src_fixture['questionVault']['books'].append({'id':'bio-chapters','name':'Biyoloji konu','subject':'bio','planOnly':True,'progressUnit':'section','totalUnits':3,'completedUnits':2,'createdAt':PREV,'sourceTrack':{'base':2,'baseDay':PREV,'days':{}}})
        ctx,page=context(browser,src_fixture);before=read(page)
        config={'primaryBookId':'bio-chapters','testBookId':'bio-pages','title':'Hücre','start':DAY,'testUnit':'page','sections':[{'topicDone':True,'tests':0},{'topicDone':True,'tests':0},{'tests':4}]}
        assert page.evaluate('c=>createStudyRoadmap(c)',config)
        items=source_plans(page);assert len(items)==2 and all(x['study']['section']==3 for x in items)
        assert page.evaluate('sourcePlanReserved("bio-chapters")')==1 and page.evaluate('sourcePlanReserved("bio-pages")')==4
        assert read(page)['questionVault']==before['questionVault']
        assert progress(page,items[0]['key'],1) and progress(page,items[1]['key'],4)
        assert page.evaluate('vaultBook("bio-chapters").completedUnits')==3
        assert page.evaluate('vaultBook("bio-pages").completedUnits')==4
        ctx.close()
        print('PASS: tracked source capacity reserves only remaining chapters and pages, never previously completed counts; source progress changes only when remaining work is logged.')
        assert not errors,errors
        browser.close()
finally:
    server.shutdown()
