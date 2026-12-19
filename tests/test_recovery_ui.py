"""UI journeys for source roadmaps and page recovery at a 360px viewport."""
import argparse, functools, http.server, json, shutil, threading, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--supabase-js',type=Path)
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
cdn='https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2'
library=args.supabase_js.read_bytes() if args.supabase_js else urllib.request.urlopen(cdn,timeout=30).read()
DAY='2026-12-14';ORIGIN='2026-12-13';NOW=datetime(2026,12,14,6,tzinfo=timezone.utc)
books=[{'id':key,'name':name,'subject':'geo','createdAt':ORIGIN,'progressUnit':unit,'totalUnits':50,'completedUnits':0,'sourceTrack':{'base':0,'baseDay':ORIGIN,'days':{}}} for key,name,unit in [('lesson','Konu Anlatımı','section'),('test','Soru Bankası','page'),('pages','Bağımsız Kaynak','page')]]
fixture={'checks':{},'rests':{},'balanceReset':{'id':'2026-12-17-balance-only','offset':0},'questionVault':{'books':books,'questions':[]},'weekPlans':{'2026-12-07':{ORIGIN:['geo']},DAY:{DAY:[],'2026-12-15':[]}},'sourcePlans':{ORIGIN+'|geo':{'bookId':'pages','bookName':'Bağımsız Kaynak','unit':'page','target':4,'days':{}}}}
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
errors=[];dialogs=[]
def check_width(page):
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    for dialog in page.locator('dialog[open]').all():
        assert dialog.evaluate('(el)=>el.scrollWidth<=el.clientWidth'),dialog.inner_text()

def accept(d):dialogs.append(d.message);d.accept()
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':360,'height':900},timezone_id='Europe/Istanbul',reduced_motion='reduce')
        ctx.route(cdn,lambda r:r.fulfill(body=library,content_type='application/javascript'))
        ctx.add_init_script('if(!localStorage.getItem("yks-xp-final-v1"))localStorage.setItem("yks-xp-final-v1",'+json.dumps(json.dumps(fixture))+')')
        page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',accept)
        page.clock.install(time=NOW);page.clock.pause_at(NOW+timedelta(seconds=1));page.goto(url,wait_until='networkidle')
        page.locator('[data-tab="planTab"]').click()
        panel=page.locator('#studyRoadmapPanel');expect(panel).to_contain_text('Bölüm planları')
        source=page.locator(f'.planCard[data-date="{DAY}"] .sourcePlanAdd')
        source.get_by_role('button',name='＋ Kaynak tanımla',exact=True).click()
        expect(page.locator('dialog[open] select').nth(1).locator('option[value="section"]')).to_have_count(1)
        check_width(page);page.locator('dialog[open]').get_by_role('button',name='Vazgeç',exact=True).click()
        source.get_by_label('Kaynak seç',exact=True).select_option('pages')
        source.get_by_role('button',name='Sayfa / adet',exact=True).click()
        expect(source.get_by_label('Hedef adet',exact=True)).to_be_visible()
        source.get_by_role('button',name='Normal',exact=True).click()
        expect(source.get_by_label('Hedef adet',exact=True)).to_be_hidden()
        panel.get_by_role('button',name='＋ Kaynaklı bölüm',exact=True).click()
        modal=page.locator('dialog[open]');modal.get_by_label('Konu adı',exact=True).fill('Fonksiyonlar')
        modal.get_by_label('Kaynak',exact=True).select_option('lesson')
        modal.get_by_label('Test kaynağı (isteğe bağlı)',exact=True).select_option('test')
        modal.get_by_label('Bölüm sayısı',exact=True).fill('2')
        modal.get_by_label('1. bölüm konu sayfaları',exact=True).fill('12–17')
        modal.get_by_label('1. bölüm çözüm testi sayfası',exact=True).fill('-1')
        before=page.evaluate('JSON.stringify(state)');modal.get_by_role('button',name='Planı oluştur',exact=True).click()
        assert page.evaluate('JSON.stringify(state)')==before
        expect(modal.get_by_role('alert')).to_contain_text('0–10000 arasında');assert not dialogs
        modal.get_by_label('1. bölüm çözüm testi sayfası',exact=True).fill('2')
        check_width(page);modal.get_by_role('button',name='Planı oluştur',exact=True).click()
        expect(page.locator('dialog[open]')).to_have_count(0)
        expect(panel).to_contain_text('Fonksiyonlar');expect(panel).to_contain_text('12–17')
        assert page.evaluate('Object.values(state.sourcePlans).filter(p=>p.study).length')==4
        print('PASS: 360px Plan/source selectors include Bölüm; actual roadmap modal rejects negative test pages without mutation, creates two paired sections and preserves optional page ranges.')
        # Use the original overdue independent page task through its recovery panel.
        page.locator('[data-tab="daily"]').click();hub=page.locator('#recoveryHub');hub.locator('summary').first.click()
        independent=hub.locator('.recoveryItem').filter(has=page.get_by_text('Bağımsız Kaynak · 4 sayfa',exact=True))
        independent.get_by_role('button',name='Kalan yükü dağıt',exact=True).click();modal=page.locator('dialog[open]')
        expect(modal.locator('.distributionDay')).to_have_count(6)
        expect(modal).to_contain_text('Salı, Cuma, Cumartesi, Pazar 3')
        expect(modal).to_contain_text('Pazartesi 2')
        expect(modal).to_contain_text('Çarşamba, Perşembe 1')
        expect(modal.locator('.distributionDay').nth(0)).to_contain_text('Yoğun gün · 3 yük payı')
        expect(modal.locator('.distributionDay').nth(1)).to_contain_text('Hafif gün · 1 yük payı')
        expect(modal.locator('.distributionDay').nth(2)).to_contain_text('Hafif gün · 1 yük payı')
        expect(modal.locator('.distributionDay').nth(1)).to_contain_text('Yeni pay yok')
        expect(modal.locator('.distributionDay').nth(2)).to_contain_text('Yeni pay yok')
        expect(modal.get_by_text('Yeni pay yok',exact=True)).to_have_count(2)
        assert sum(1 for t in modal.locator('.distributionDay').all_text_contents() if '→ 1 sayfa' in t)==4
        assert modal.locator('.actions').evaluate('(el)=>{const r=el.getBoundingClientRect(),d=el.parentElement.getBoundingClientRect();return r.top>=d.top&&r.bottom<=d.bottom&&r.bottom<=innerHeight}')
        check_width(page);before=page.evaluate('JSON.stringify(state)')
        modal.get_by_role('button',name='Vazgeç',exact=True).click();assert page.evaluate('JSON.stringify(state)')==before
        independent.get_by_role('button',name='Kalan yükü dağıt',exact=True).click();modal=page.locator('dialog[open]')
        modal.get_by_label('Başlangıç',exact=True).fill(DAY);modal.get_by_label('Başlangıç',exact=True).dispatch_event('change')
        modal.get_by_label('Bitiş (dahil)',exact=True).fill('2026-12-19');modal.get_by_label('Bitiş (dahil)',exact=True).dispatch_event('change')
        check_width(page);page.screenshot(path='/tmp/yks-recovery-360.png')
        modal.get_by_role('button',name='Dağılımı onayla',exact=True).click()
        expect(page.locator('dialog[open]')).to_have_count(0)
        allocation=page.locator('#tasks > .recoveryItem').filter(has=page.get_by_text('Bağımsız Kaynak · 4 sayfa',exact=True))
        expect(allocation).to_contain_text('Bugünün payı 0/1 sayfa')
        non_timer=page.evaluate('JSON.stringify(Object.fromEntries(Object.entries(state).filter(([k])=>k!=="studyTimer")))');xp_before=page.evaluate('baseEarned()')
        page.locator('#studyTimerStart').click()
        page.locator('[data-study-task="source:2026-12-13|geo"]').click()
        page.clock.run_for(30000);page.locator('#studyTimerPause').click();page.clock.run_for(10000)
        page.locator('#studyTimerPause').click();page.clock.run_for(30000);page.locator('#studyTimerStop').click()
        session=page.evaluate('studySessions(today()).at(-1)')
        assert session['taskKey']=='source:2026-12-13|geo' and session['day']==DAY and session['seconds']==60,session
        assert page.evaluate('studyDaySeconds(today(),false)')==60
        assert page.evaluate('baseEarned()')==xp_before
        assert page.evaluate('JSON.stringify(Object.fromEntries(Object.entries(state).filter(([k])=>k!=="studyTimer")))')==non_timer
        check_width(page)
        print('PASS: actual scheduled-source timer selection starts, pauses, resumes and saves 60 net seconds to original source key/day without XP, checks or other state mutation.')
        allocation.get_by_role('button',name='+1',exact=True).click()
        expect(allocation).to_contain_text('Bugünün payı 1/1 sayfa')
        expect(allocation.get_by_role('button',name='+1',exact=True)).to_be_disabled()
        allocation.get_by_role('button',name='−1',exact=True).click();expect(allocation).to_contain_text('Bugünün payı 0/1 sayfa')
        check_width(page)
        print('PASS: recovery dialog shows intensive/medium/light weekly shares and 4 pages across 6 days with Wednesday/Thursday empty; cancel is exact, confirm renders daily share, +1 / −1 controls enforce quota, no 360px overflow.')
        # Linked roadmap distribution remains one section/test pair per day.
        page.locator('[data-tab="planTab"]').click();panel.locator('summary').click();panel.get_by_role('button',name='Kalanı dağıt',exact=True).click()
        modal=page.locator('dialog[open]');check_width(page)
        expect(modal).to_contain_text('Bölüm → test → sonraki bölüm sırası korunur')
        assert sum('Konu anlatımı' in t and 'Çözüm testi' in t for t in modal.locator('.distributionDay').all_text_contents())==2
        modal.get_by_role('button',name='Vazgeç',exact=True).click()
        assert not errors,errors
        print('PASS: linked roadmap recovery previews each lesson/test pair in sequence; dialogs and daily/Plan cards fit 360px, no JavaScript errors.')
        browser.close()
finally:server.shutdown()
