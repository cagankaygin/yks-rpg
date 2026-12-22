"""Yorum difficulty preserves old records and integrates with current review/statistics flows."""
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
KEY='yks-xp-final-v1';DAY='2026-12-14';TOKEN='synthetic-due-selection-owner-123456789'
NOW=datetime(2026,12,14,6,tzinfo=timezone.utc)

def question(key,book,due,stage=1,result='solved',difficulty='rankC',active=True,mastered=False):
    return {'id':key,'sourceType':'book','bookId':book,'topic':'Tekrar konusu','page':'12','questionNo':key,
            'addedAt':'2026-11-01','firstEligibleAt':'2026-11-08','active':active,'successStage':stage,
            'lastResult':result,'lastAttemptAt':'2026-12-01' if active else '', 'nextDueAt':due,
            'mastered':mastered,'difficulty':difficulty,'history':[{'date':'2026-12-01','result':result,'difficulty':difficulty}] if active else []}

fixture={'checks':{'2026-11-16|geo':True},'rests':{},'weekPlans':{'2026-12-14':{DAY:[]}},
         'balanceReset':{'id':'2026-12-17-balance-only','offset':0},
         'vaultGoalDays':{DAY:{'goals':[2,2,1,0,0,0],'entries':{}}},
         'questionVault':{'books':[{'id':id,'name':name,'subject':subject,'createdAt':'2026-11-01','totalUnits':100,'completedUnits':10,'progressUnit':'test'} for id,name,subject in [('geo','Geometri kaynağı','geo'),('math','Matematik kaynağı','mathStudy'),('physics','Fizik kaynağı','physics'),('ayt','AYT kaynağı','aytMath')]],'questions':[
             question('geo-late','geo','2026-12-10',stage=0,result='failed',difficulty='rankB'),
             question('math-late','math','2026-12-12'),
             question('geo-today','geo',DAY),
             question('physics-today','physics',DAY,difficulty='rankB'),
             question('geo-future','geo','2026-12-20'),
             question('ready-math','math','',stage=0,result=None,active=False),
             question('mastered','geo','',stage=3,mastered=True),
             question('ayt-due','ayt',DAY),
         ]}}
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
cloud=copy.deepcopy(fixture);contexts=[];errors=[];calls=[]

def rpc(route):
    global cloud
    name=route.request.url.rsplit('/',1)[-1];body=route.request.post_data_json;calls.append(name)
    if name=='get_yks_rpg_owner_state' and body['raw_owner_token']==TOKEN: value=[{'state':cloud,'updated_at':DAY+'T06:00:00Z'}]
    elif name=='save_yks_rpg_state' and body['raw_owner_token']==TOKEN: cloud=copy.deepcopy(body['new_state']);value=DAY+'T06:00:00Z'
    elif name=='get_yks_rpg_coach_state':value=[{'state':cloud,'updated_at':DAY+'T06:00:00Z'}]
    elif name=='list_yks_rpg_plan_backups':value=[]
    else:raise AssertionError('Unexpected RPC: '+name)
    route.fulfill(json=copy.deepcopy(value))

def context(browser,initial=None,owner=False,coach=False):
    ctx=browser.new_context(viewport={'width':360,'height':900},timezone_id='Europe/Istanbul',accept_downloads=True,reduced_motion='reduce');contexts.append(ctx)
    ctx.route(cdn,lambda r:r.fulfill(body=library,content_type='application/javascript'));ctx.route('**/rest/v1/rpc/*',rpc)
    if initial is not None:ctx.add_init_script(f"if(!localStorage.getItem('{KEY}'))localStorage.setItem('{KEY}',{json.dumps(json.dumps(initial))})")
    if owner:ctx.add_init_script(f"localStorage.setItem('yks-rpg-owner-token-v1',{json.dumps(TOKEN)})")
    page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
    page.clock.install(time=NOW);page.clock.pause_at(NOW+timedelta(seconds=1))
    page.goto(url+('#coach=synthetic-selection-only' if coach else ''),wait_until='networkidle')
    page.locator('[data-tab="vaultTab"]').click()
    return page

def due_box(page,key):return page.locator(f'#vaultDueList [data-question-id="{key}"] input[type="checkbox"]')
def getq(page,key):return page.evaluate('(id)=>vaultQuestions().find(q=>q.id===id)',key)
def no_overflow(page):assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
def start_selected(page):page.locator('#vaultStartSelectedDue').click();page.clock.run_for(500)

try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),headless=True,args=['--no-sandbox'])
        page=context(browser,fixture)
        expect(page).to_have_title('YKS RPG V3.100')
        original=page.evaluate('state');original_questions=original['questionVault']['questions']
        for id in ['vaultDifficulty','vaultSessionDifficulty','vaultFilterDifficulty','quickVaultDifficulty','mockVaultDifficulty','mathAnalysisDifficulty']:
            options=page.locator('#'+id).evaluate('(el)=>[...el.options].map(o=>o.value)')
            assert options.index('rankB')+1==options.index('yorum')
            assert options.index('yorum')+1==options.index('rankA')
        for q in original_questions:
            assert q['difficulty']==next(old['difficulty'] for old in fixture['questionVault']['questions'] if old['id']==q['id'])
        row=page.locator('#vaultDueList [data-question-id="geo-today"]')
        row.locator('.vaultDifficultySelect').select_option('yorum')
        edited=getq(page,'geo-today');before=next(q for q in original_questions if q['id']=='geo-today')
        assert edited=={**before,'difficulty':'yorum'}
        expect(row.locator('.vaultDifficultyBadge')).to_have_text('🟤 Yorum')
        assert page.evaluate('state.checks')==original['checks']
        assert page.evaluate('state.vaultGoalDays')==original['vaultGoalDays']
        page.locator('#vaultReadyDetails').evaluate('(el)=>el.open=true')
        page.locator('#vaultFilterDifficulty').select_option('yorum')
        assert page.locator('#vaultDueList .vaultQuestion').count()==1
        # A new question can also be added with Yorum and the normal seven-day wait.
        page.locator('#vaultQuestionBook').select_option('geo')
        page.locator('#vaultQuestionTopic').fill('Yorum denemesi');page.locator('#vaultPage').fill('30');page.locator('#vaultQuestionNo').fill('99')
        page.locator('#vaultDifficulty').select_option('yorum');page.locator('#vaultQuestionForm button[type="submit"]').click()
        new=page.evaluate('state.questionVault.questions.at(-1)')
        assert new['difficulty']=='yorum' and new['firstEligibleAt']=='2026-12-21'
        assert new['history']==[] and not new['mastered']
        # Existing result and mandatory analysis accounting are used for this category.
        due_box(page,'geo-today').check();start_selected(page)
        expect(page.locator('#vaultSessionDifficulty')).to_have_value('yorum')
        page.locator('#vaultSolved').click();page.clock.run_for(100)
        solved=getq(page,'geo-today')
        assert solved['successStage']==2 and solved['nextDueAt']=='2027-01-11'
        assert solved['history'][:-1]==before['history']
        assert solved['history'][-1]=={'date':DAY,'result':'solved','difficulty':'yorum'}
        stats=page.evaluate('vaultDifficultyStats(vaultQuestions()).yorum')
        assert stats=={'count':2,'attempts':1,'solved':1}
        assert page.evaluate('state.vaultGoalDays[today()].entries["geo-today"].creditedOn')==DAY
        for q in original_questions:
            if q['id']!='geo-today':assert getq(page,q['id'])==q
        assert page.evaluate('VAULT_RANK_WEIGHTS')=={'rankD':.1,'rankC':.25,'rankB':.35,'rankA':.25,'rankS':.05}
        print('PASS: Yorum sits between Zor/Saglam in all six selectors; edit/add/badge/filter work, old question levels/data stay intact; normal review dates, history stats and daily goal credit, no new quota or XP rule.')

        # Normalize like other newly created book questions before comparing a full backup.
        state=page.evaluate('state');canonical=page.evaluate('(s)=>normalizeRemoteState(s)',state)
        for old,newq in zip(state['questionVault']['questions'],canonical['questionVault']['questions']):
            for key,value in old.items():assert newq[key]==value,(old['id'],key)
        page.evaluate('(s)=>{state=s;save();render()}',canonical)
        page.locator('[data-tab="backupTab"]').click()
        with page.expect_download() as d:page.locator('#export').click()
        backup=json.loads(Path(d.value.path()).read_text());assert backup['state']==canonical
        page.locator('#import').set_input_files({'name':'yorum.json','mimeType':'application/json','buffer':json.dumps(backup).encode()})
        assert page.evaluate('state')==canonical
        page.reload(wait_until='networkidle');assert page.evaluate('state')==canonical
        cloud=copy.deepcopy(canonical)
        owner=context(browser,owner=True)
        owner.locator('#vaultDueList [data-question-id="geo-late"] .vaultDifficultySelect').select_option('yorum');owner.clock.run_for(1000)
        expect(owner.locator('#cloudStatus')).to_have_text('Kaydedildi')
        coach=context(browser,coach=True);coach.clock.run_for(1)
        assert getq(coach,'geo-late')['difficulty']=='yorum'
        assert getq(coach,'geo-today')['history'][-1]['difficulty']=='yorum'
        coach.locator('#vaultReadyDetails').evaluate('(el)=>el.open=true');coach.locator('#vaultFilterDifficulty').select_option('yorum')
        expect(coach.locator('#vaultDueList .vaultDifficultyBadge')).to_have_text('🟤 Yorum')
        before_coach=coach.evaluate('state');coach.evaluate('setVaultDifficulty("geo-late","rankD")')
        assert coach.evaluate('state')==before_coach and coach.locator('.vaultDifficultySelect').count()==0
        for item in [page,owner,coach]:no_overflow(item)
        assert not errors,errors
        print('PASS: JSON export/import, localStorage reload and existing mocked cloud RPCs preserve Yorum and its history; coach read-only/filtering and 360px, no JavaScript errors.')
        browser.close()
finally:
    for ctx in contexts:
        try:ctx.close()
        except Exception:pass
    server.shutdown()
