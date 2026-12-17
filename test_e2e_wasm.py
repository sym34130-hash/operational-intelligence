"""No mocks: production server, real Web Worker/Pyodide, local XLSB, encrypted IndexedDB.
By default synthetic only. A real workbook can be supplied on a trusted local machine.
No data is uploaded; only the ephemeral test login/logout requests may be POSTed."""
import argparse, base64, hashlib, json, os, re, secrets, subprocess, tempfile, time
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from synthetic_factu import build
ROOT=Path(__file__).resolve().parent
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(source=None,reference=None,report=None,screenshots=None):
    if screenshots:
        if source:raise ValueError('Screenshots restricted to synthetic fixture')
        screenshots=Path(screenshots);screenshots.mkdir(parents=True,exist_ok=False)
    if source and not reference:raise ValueError('Provide a local audit JSON with eligible and remaining counts')
    expected=json.loads(Path(reference).read_text(encoding='utf-8')) if source else {'eligible':6,'remaining':2}
    if report and (Path(report).exists() or (source and Path(report).resolve()==Path(source).resolve())):raise ValueError('Report must be a new local file')
    def display_count(key):return format(int(expected[key]),',').replace(',',' ')

    with tempfile.TemporaryDirectory(prefix='oi-e2e-') as tmp:
        tmp=Path(tmp);good=Path(source).resolve() if source else tmp/'synthetic.xlsb'
        if not source:build(good)
        if source and expected.get('sha256') and sha(good)!=expected['sha256']:raise ValueError('Workbook fingerprint differs from independent reference')
        bad=tmp/'invalid.xlsb';build(bad,True);original=sha(good)
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',str(tmp/'key.pem'),'-out',str(tmp/'cert.pem'),'-days','1','-subj','/CN=localhost'],check=True,capture_output=True)
        password=secrets.token_urlsafe(24)
        env={**os.environ,'OI_E2E_PASSWORD':password,'OI_E2E_TMP':str(tmp)}
        proc=subprocess.Popen(['node',str(ROOT/'test_e2e_server.mjs')],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        checks=[];timings={}
        def check(name,condition=True):
            assert condition,name
            checks.append(name);print('PASS',name,flush=True)
        try:
            origin=proc.stdout.readline().strip()
            assert origin.startswith('https://localhost:'),'HTTPS server failed'
            with sync_playwright() as pw:
                browser=pw.chromium.launch(headless=True)
                ctx=browser.new_context(ignore_https_errors=True,viewport={'width':1440,'height':900})
                errors=[];blocked=[];requests=[]
                def guard(route):
                    r=route.request
                    if not r.url.startswith(origin+'/') or (r.method not in ('GET','HEAD') and not (r.method=='POST' and r.url in (origin+'/api/login',origin+'/api/logout'))):
                        blocked.append((r.method,r.url.split('?')[0]));route.abort()
                    else:route.continue_()
                ctx.route('**/*',guard)
                ctx.on('request',lambda r:requests.append((r.method,r.url.split('?')[0])))
                page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
                page.goto(origin+'/factu/');expect(page).to_have_url(origin+'/login');check('Protected module redirects')
                page.locator('#password').fill(password);page.locator('#submit').click();expect(page).to_have_url(origin+'/');check('Login')
                page.goto(origin+'/factu/')
                expect(page.locator('#oi-welcome')).to_be_visible();expect(page.locator('#oi-choose')).to_be_enabled();expect(page.locator('#reload')).not_to_be_visible();check('Import landing has one primary action')
                def ready():
                    settled=page.locator('body:not(.results-unavailable) #reload:not([disabled])').or_(page.locator('body.results-unavailable:has(#status.error) #reload:not([disabled])'))
                    expect(settled).to_be_attached(timeout=600000 if source else 90000)
                    if page.locator('body').evaluate("(el) => el.classList.contains('results-unavailable')"):
                        raise AssertionError('Import/calcul non confirmé: '+page.locator('#import-alert').inner_text()+' | '+page.locator('#status').inner_text())
                def kpi(name,value):
                    expect(page.locator('#kpis .kpi').filter(has_text=name).locator('b')).to_have_text(value,timeout=10000)
                def totals():
                    kpi('Positions éligibles',display_count('eligible'))
                    kpi('KO restants',display_count('remaining'))
                def nav(v):page.locator(f'[data-view="{v}"]').click();ready()
                if not source:
                    with page.expect_file_chooser() as picker:page.locator('#oi-choose').click()
                    picker.value.set_files({'name':'test.txt','mimeType':'text/plain','buffer':b'not a workbook'})
                    expect(page.locator('#import-alert')).to_contain_text('format XLSB');expect(page.locator('#oi-welcome')).to_be_visible();check('Unsupported extension explained without opening engine')
                t=time.perf_counter()
                with page.expect_file_chooser() as picker:page.locator('#oi-choose').click()
                picker.value.set_files(str(good));ready();timings['import_s']=round(time.perf_counter()-t,3)
                expect(page.locator('#oi-welcome')).not_to_be_visible();expect(page.locator('#reload')).to_have_text('Changer de fichier');expect(page.locator('#oi-clear')).not_to_be_visible();check('Loaded state separates change and clear commands')
                # NBSP in Intl number formatting is normalized by Playwright's text matcher.
                totals();check('Real Worker + WASM + XLSB import and independent counts')
                expect(page.locator('#oi-cache-status')).to_contain_text('BDD conservée après F5');check('Encrypted local cache saved')
                check('WASM resource actually fetched',any(u.endswith('/runtime/pyodide.asm.wasm') for _,u in requests))
                for v in ('pilot','diagnostic','network','history','ko','menu'):
                    t=time.perf_counter();nav(v);totals();timings[v+'_s']=round(time.perf_counter()-t,3);check('Navigation '+v)
                if not source:
                    page.locator('#rank button').filter(has_text='Client A').first.click()
                    expect(page.locator('#oi-drill .mini-metric').filter(has_text='KO restants ciblés').locator('b')).to_have_text('1',timeout=20000)
                    expect(page.locator('#client')).to_have_value('');page.locator('#oi-drill-close').click();check('Real drill without global filter mutation')
                    page.locator('#mobilefilters').click();page.locator('#client').select_option('CA | Client A');ready();kpi('Positions éligibles','3');kpi('KO restants','1');page.locator('#reset').click();ready();totals();check('Real filter and reset')
                    expect(page.locator('#rank .barrow strong small').last).to_have_text('100,00 % cum.');check('Pareto denominator is all remaining KO')
                    page.locator('#oi-cross-mode').click();page.locator('#motifs button').filter(has_text='Ponctualité Heure').click()
                    expect(page.locator('#oi-linked-body')).to_contain_text('1 KO restants sur 2',timeout=20000);totals();check('Linked motif contributor view does not change OTIF scope')
                    page.locator('#rank button').filter(has_text='Client A').first.click();ready()
                    kpi('Positions éligibles','3');kpi('KO restants','1');expect(page.locator('#oi-linked-body')).to_contain_text('1 KO restants sur 1',timeout=20000);check('Cross-filter recalculates KPIs and linked motif')
                    page.locator('#rank button').filter(has_text='Client A').first.click();ready();totals();expect(page.locator('#oi-linked-body')).to_contain_text('1 KO restants sur 2',timeout=20000);check('Cross selection toggles off')
                    page.locator('#rank button').filter(has_text='Client B').first.click();ready();expect(page.locator('#oi-linked-body')).to_contain_text('0 KO restants sur 1',timeout=20000);check('Linked motif zero result in another client scope')
                    page.locator('#reset').click();ready();expect(page.locator('#oi-linked')).not_to_be_visible();totals();page.locator('#oi-explore-mode').click();check('Reset removes local and global selection')
                    expect(page.locator('#kpis .oi-otif-track')).to_be_visible();check('OTIF progress uses computed final rate')
                    page.get_by_role('button',name='Agrandir : Évolution de l’OTIF').click();expect(page.locator('#oi-zoom')).to_be_visible();expect(page.locator('#oi-zoom #trend')).to_be_visible()
                    page.locator('#oi-zoom-close').click();expect(page.locator('#oi-zoom')).not_to_be_visible();expect(page.locator('#cockpit #trend')).to_be_visible();check('Chart expansion preserves original chart')
                    play=page.locator('#cockpit .oi-play');expect(play).to_be_enabled();play.click();expect(play).to_have_text('Pause');expect(play).to_have_text('Lire l’évolution',timeout=5000);check('Temporal playback stops at last point')
                    expect(page.locator('#rank .oi-pareto-chart')).to_be_visible()
                    expect(page.locator('#rank .oi-pareto-chart rect[data-count]').first).to_have_attribute('data-count','1')
                    expect(page.locator('#rank .oi-pareto-chart rect[data-count]').last).to_have_attribute('data-cumulative','100')
                    check('Pareto graphical counts and cumulative share')
                    page.locator('#rank .oi-pareto-chart rect[data-count="1"]').first.click();expect(page.locator('#oi-drill')).to_be_visible();page.locator('#oi-drill-close').click();check('Pareto bar opens investigation')
                    nav('pilot');expect(page.locator('.oi-sender-matrix')).to_be_visible()
                    expect(page.locator('.oi-sender-chart circle[data-ko]')).to_have_count(2)
                    point=page.locator('.oi-sender-chart circle[data-ko]').first
                    expect(point).to_have_attribute('data-volume','3');expect(point).to_have_attribute('data-ko','1')
                    expect(page.locator('.oi-sender-row')).to_have_count(2)
                    page.locator('.oi-sender-row').nth(1).click();expect(page.locator('.oi-sender-row').nth(1)).to_have_attribute('aria-pressed','true')
                    page.locator('.oi-sender-row').first.click();expect(page.locator('.oi-sender-row').first).to_have_attribute('aria-pressed','true')
                    expect(page.locator('.oi-sender-marker.selected')).to_have_count(1)
                    check('Numbered matrix legend selects overlapping actors independently')
                    point=page.locator('.oi-sender-chart circle[data-ko]').first
                    point.focus();expect(point).to_be_focused();check('Matrix marker preserves keyboard focus')
                    page.locator('.oi-sender-row').first.click()
                    expect(page.locator('.oi-sender-read')).to_contain_text('1 KO restants');expect(page.locator('.oi-sender-read')).to_contain_text('33,33 %')
                    page.get_by_role('button',name='Explorer l’expéditeur',exact=True).click();expect(page.locator('#oi-drill')).to_be_visible();page.locator('#oi-drill-close').click()
                    check('Matrix exact volume and rate, investigation available')
                    expect(page.get_by_role('heading',name=re.compile('^Top 6 expéditeurs'))).to_have_count(0)
                    expect(page.locator('#detailgrid')).to_contain_text('Part des 6 premiers');check('No duplicated sender chart; concentration retained')
                    # Isolated rendered matrix with 62 fictitious actors, not a modified workbook.
                    page.evaluate("""() => {
                      const host=document.createElement('div');host.id='oi-test-matrix';document.querySelector('main').append(host);
                      const rows=Array.from({length:60},(_,i)=>['Acteur '+i,1000,60-i,60-i,(60-i)/10,'TEST'+i]);
                      rows.push(['Petit',1,1,1,100,'PETIT'],['Conforme',20,0,0,0,'ZERO']);
                      oiSenderMatrix(host,{sender_matrix:rows,eligible:60021,remaining:1831});
                    }""")
                    isolated=page.locator('#oi-test-matrix')
                    expect(isolated.locator('.oi-sender-row')).to_have_count(10)
                    expect(isolated.locator('circle[data-ko]')).to_have_count(10)
                    expect(isolated.locator('.oi-ranking-paging span')).to_contain_text('1–10 / 62')
                    isolated.get_by_role('button',name='Suivant',exact=True).click()
                    expect(isolated.locator('.oi-ranking-paging span')).to_contain_text('11–20 / 62')
                    expect(isolated.locator('.oi-sender-row').first).to_contain_text('Acteur 10')
                    isolated.get_by_role('combobox',name='Classement expéditeurs').select_option('rate')
                    expect(isolated.locator('.oi-sender-row').first).to_contain_text('Petit')
                    isolated.get_by_role('searchbox').fill('ZERO')
                    expect(isolated.locator('.oi-sender-row')).to_have_count(1)
                    expect(isolated.locator('.oi-sender-row')).to_contain_text('Conforme')
                    page.evaluate("document.getElementById('oi-test-matrix').remove()")
                    check('Rendered matrix limits ten, pages and searches all 62 actors')
                    nav('diagnostic');expect(page.locator('.oi-diagnostic-group')).to_have_count(3)
                    expect(page.locator('.oi-diagnostic-inner article.panel')).to_have_count(8)
                    check('Diagnostic grouped without removing eight source panels')
                    page.locator('.oi-diagnostic-inner article.panel').filter(has=page.get_by_role('heading',name='Motifs',exact=True)).locator('button.analysis-link').filter(has_text='Ponctualité Heure').click()
                    expect(page.get_by_role('button',name='Consulter les KO du focus',exact=True)).to_be_visible()
                    page.get_by_role('button',name='Consulter les KO du focus',exact=True).click();ready()
                    expect(page.locator('#oi-ko-focus-label')).to_contain_text('Motif : Ponctualité Heure')
                    expect(page.locator('#koCount')).to_contain_text('1 KO');totals()
                    check('Exact motif-to-KO consultation from investigation')
                    page.locator('#oi-ko-unfocus').click();ready()
                    nav('network');expect(page.locator('.geo-card .oi-expand')).to_have_count(0)
                    page.locator('.geo-dept[data-code="FR47"]').click();ready()
                    expect(page.locator('#dep')).to_have_value('FR47');totals()
                    expect(page.locator('.detailgrid .oi-network-selected').first).to_contain_text('FR47')
                    check('Map sets exact department and preserves global KPIs')
                    page.locator('.detailgrid article.panel').filter(has=page.get_by_role('heading',name='Agences · département sélectionné',exact=True)).locator('button.analysis-link').filter(has_text='Agence A').click();ready()
                    expect(page.locator('#agency')).to_have_value('Agence A');totals()
                    expect(page.locator('.detailgrid .oi-network-selected').first).to_contain_text('Agence A')
                    check('Agency selection synchronizes recipient list')
                    page.get_by_role('button',name='Consulter les KO de ce focus',exact=True).click();ready()
                    expect(page.locator('#oi-ko-focus')).to_be_visible();expect(page.locator('#koCount')).to_contain_text('1 KO');totals()
                    expect(page.locator('#kocards .ko-card')).to_have_count(1);expect(page.locator('#kocards .ko-card summary')).to_contain_text('P01')
                    check('Exact network-to-KO consultation preserves global scope')
                    page.locator('#oi-ko-unfocus').click();ready();expect(page.locator('#koCount')).to_contain_text('3 KO')
                    expect(page.locator('#kocards .ko-card')).to_have_count(3)
                    page.locator('#kocards .ko-card summary').first.click();expect(page.locator('#kocards .ko-card[open] dl dd')).to_have_count(20)
                    page.locator('#kotoggle').click();expect(page.locator('#kofull')).to_be_visible();page.locator('#kotoggle').click()
                    check('Condensed KO list retains all twenty fields and full table')
                    page.locator('#reset').click();ready();nav('network')
                    page.locator('.detailgrid article.panel').filter(has=page.get_by_role('heading',name=re.compile('^Destinataires ·'))).locator('button.analysis-link').filter(has_text='Destinataire A').first.click();ready()
                    expect(page.locator('#koCount')).to_contain_text('1 KO');expect(page.locator('#oi-ko-focus-label')).to_contain_text('DA')
                    check('Exact recipient link excludes neutralized and other recipient positions')
                    page.locator('#oi-ko-unfocus').click();ready();nav('history')
                    expect(page.locator('.oi-recurrence-calendar')).to_be_visible()
                    expect(page.locator('.oi-recurrence-table tbody tr')).to_have_count(1)
                    expect(page.locator('.oi-heat-cell[data-week="2026-S02"]')).to_have_text('1')
                    expect(page.locator('.oi-heat-cell[data-week="2026-S03"]')).to_have_text('1')
                    expect(page.locator('.oi-heat-cell[data-week="2026-S06"]')).to_have_text('0')
                    page.locator('.oi-heat-cell[data-week="2026-S03"]').click()
                    expect(page.locator('.oi-recurrence-read')).to_contain_text('1 KO initiaux')
                    check('Calendar exact week cells and zero volume')
                    page.get_by_role('combobox',name='Classement destinataires').select_option('volume')
                    expect(page.locator('.oi-recurrence-table tbody tr')).to_have_count(2)
                    page.get_by_role('combobox',name='Classement destinataires').select_option('recurrence')
                    page.get_by_role('searchbox',name='Rechercher un destinataire').fill('DB')
                    expect(page.locator('.oi-recurrence-table tbody tr')).to_have_count(1)
                    expect(page.locator('.oi-recurrence-table tbody tr')).to_contain_text('Destinataire B')
                    check('Calendar searches one-week recipients outside recurrence ranking')
                    nav('pilot')
                    page.get_by_role('combobox',name='Classement expéditeurs').select_option('rate')
                    page.get_by_role('searchbox',name='Rechercher un expéditeur').fill('EB')
                    expect(page.locator('.oi-sender-chart circle[data-ko]')).to_have_count(1)
                    expect(page.locator('.oi-sender-chart circle[data-ko]')).to_have_attribute('data-volume','3')
                    check('Matrix rate mode and exact search across actors')
                    page.get_by_role('searchbox',name='Rechercher un expéditeur').fill('inexistant')
                    expect(page.locator('.oi-sender-chart')).to_have_count(0)
                    check('Matrix empty search state')
                    nav('ko');expect(page.locator('#oi-ko-kind')).to_contain_text('neutralisés inclus');expect(page.locator('#koCount')).to_contain_text('3 KO initiaux');expect(page.locator('#prev')).not_to_be_visible();expect(page.locator('.oi-ko-state.valid').first).to_have_text('Qualification valide');totals();check('KO list identifies initial scope and qualification rather than OTIF status')
                    nav('history');expect(page.get_by_role('heading',name=re.compile('Destinataires récurrents · période entière'))).to_be_visible();expect(page.locator('.oi-recurrence-calendar')).to_be_visible();check('Calendar and full-period history clearly separated')
                    nav('menu');page.get_by_role('combobox',name='Courbes OTIF').select_option('initial');expect(page.locator('#cockpit .chartlegend .final')).not_to_be_visible();page.get_by_role('combobox',name='Courbes OTIF').select_option('both');expect(page.locator('#cockpit .chartlegend .final')).to_be_visible();check('Legend follows visible OTIF curves')
                    page.set_viewport_size({'width':390,'height':900});if_open=page.locator('#filterbody').is_visible()
                    if not if_open:page.locator('#mobilefilters').click()
                    expect(page.locator('#filterbody')).to_be_visible();nav('pilot');expect(page.locator('#filterbody')).not_to_be_visible();totals();check('Mobile navigation collapses filters without changing scope')
                    page.set_viewport_size({'width':1440,'height':900});nav('menu')
                    nav('menu')
                    expect(page.locator('.oi-brief-card').filter(has_text='Concentration expéditeurs')).to_contain_text('100,00 %')
                    expect(page.locator('.oi-brief-card').filter(has_text='Anomalies persistantes')).to_contain_text('1 destinataire')
                    expect(page.locator('.oi-brief-card').filter(has_text='OTIF final · variation')).to_contain_text('-25,00 pts')
                    page.locator('.oi-brief-card').filter(has_text='Concentration expéditeurs').click();ready();expect(page.locator('.oi-sender-matrix')).to_be_visible();totals()
                    check('Decision brief counts and route to sender matrix')
                    nav('menu')
                    page.locator('.oi-brief-card').filter(has_text='Anomalies persistantes').click();ready();expect(page.get_by_role('combobox',name='Classement destinataires')).to_have_value('consecutive');expect(page.locator('.oi-recurrence-table tbody tr')).to_have_count(1);totals()
                    check('Decision brief preserves scope and selects consecutive-week ranking')
                    nav('menu')
                    page.locator('.oi-brief-card').filter(has_text='Qualifications à compléter').click();ready();expect(page.locator('#qfilter')).to_have_value('À qualifier');expect(page.locator('#koCount')).to_contain_text('1 KO');totals()
                    page.locator('#reset').click();ready();nav('menu');check('Decision brief opens exact qualification filter')
                    page.locator('#oi-present').click();expect(page.locator('#oi-story')).to_be_visible()
                    expect(page.locator('#oi-story-progress')).to_have_text('Étape 1 / 6');expect(page.locator('#oi-story-prev')).to_be_disabled()
                    for i,v in enumerate(('pilot','diagnostic','network','history','ko'),2):
                        page.locator('#oi-story-next').click();ready();expect(page.locator('#oi-story-progress')).to_have_text(f'Étape {i} / 6');totals();expect(page.locator(f'.nav button[data-view="{v}"]')).to_have_attribute('aria-current','page');expect(page.locator('#kpis')).to_be_visible()
                    expect(page.locator('#oi-story-next')).to_be_disabled()
                    page.locator('#oi-story-prev').click();ready();expect(page.locator('#oi-story-progress')).to_have_text('Étape 5 / 6')
                    page.locator('#oi-present').click();expect(page.locator('#oi-story')).not_to_be_visible()
                    nav('menu');check('Guided presentation preserves six views and scope')
                    for width in (1440,390,320):
                        page.set_viewport_size({'width':width,'height':900})
                        for v in ('menu','pilot','diagnostic','network','history','ko'):
                            nav(v);check(f'No horizontal page overflow {v} {width}px',page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'))

                    if screenshots:
                        for width in (1440,390):
                            page.set_viewport_size({'width':width,'height':900})
                            for v in ('menu','pilot','diagnostic','network','history','ko'):
                                nav(v);page.evaluate('scrollTo(0,0)');page.screenshot(path=str(screenshots/f'{v}-{width}.png'),animations='disabled')
                        check('Synthetic visual evidence captured for six screens at two widths')
                    # Evaluate the effective background, including transparent rail buttons.
                    contrast_js="""buttons => {
                        const rgb=s=>s.match(/[\\d.]+/g).slice(0,4).map(Number);
                        const lum=a=>a.slice(0,3).map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4}).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
                        function bg(e){if(!e)return [255,255,255];const c=rgb(getComputedStyle(e).backgroundColor),a=c[3]??1;if(a===1)return c.slice(0,3);const p=bg(e.parentElement);return p.map((v,i)=>c[i]*a+v*(1-a))}
                        return buttons.filter(b=>b.getClientRects().length).flatMap(b=>{
                            const elements=b.querySelectorAll('.navtext,.navicon,small');
                            return [...(elements.length?elements:[b])].filter(e=>e.getClientRects().length).map(e=>{const f=lum(rgb(getComputedStyle(e).color)),g=lum(bg(e));return (Math.max(f,g)+.05)/(Math.min(f,g)+.05)})
                        })
                    }"""
                    for width in (1440,390,320):
                        page.set_viewport_size({'width':width,'height':900})
                        for v in ('menu','pilot','diagnostic','network','history','ko'):
                            nav(v)
                            active=page.locator('.nav button[aria-current="page"]')
                            expect(active).to_have_count(1)
                            expect(active).to_have_attribute('data-view',v)
                            active.hover()
                            ratios=page.locator('.nav button').evaluate_all(contrast_js)
                            assert ratios and min(ratios)>=4.5,(v,width,ratios)
                            check(f'Navigation contrast {v} {width}px >= 4.5:1')
                            expect(page.locator('#scope')).to_have_css('color','rgb(20, 44, 61)')
                            expect(page.locator('#fresh')).to_have_css('color','rgb(82, 106, 121)')
                            check(f'Scope and freshness readable {v} {width}px')
                        inactive=page.locator('.nav button[data-view]:not([aria-current="page"])').first
                        inactive.hover()
                        ratios=inactive.evaluate_all(contrast_js)
                        assert ratios and min(ratios)>=4.5,(width,ratios)
                        inactive.focus();expect(inactive).to_be_focused()
                        ratios=inactive.evaluate_all(contrast_js)
                        assert ratios and min(ratios)>=4.5,(width,ratios)
                        check(f'Inactive hover and focus {width}px')
                    page.set_viewport_size({'width':1440,'height':900});nav('menu')
                    page.locator('#oi-rail-toggle').click()
                    expect(page.locator('#oi-rail-toggle')).to_have_attribute('aria-expanded','false')
                    assert page.locator('.nav').evaluate('(e)=>e.getBoundingClientRect().width')<90
                    assert all(page.locator('.nav button[data-view]').evaluate_all('bs=>bs.map(b=>!!b.getAttribute("aria-label"))'))
                    page.locator('#oi-rail-toggle').click();expect(page.locator('#oi-rail-toggle')).to_have_attribute('aria-expanded','true');check('Collapsible named navigation')
                    page.locator('#oi-direction').click();totals()
                    expect(page.locator('#trend')).to_be_visible();expect(page.locator('#rank')).not_to_be_visible()
                    page.locator('#oi-exploitation').click();expect(page.locator('#rank')).to_be_visible();totals();check('Direction and exploitation preserve KPIs')
                    if not page.locator('#filterbody').is_visible():page.locator('#mobilefilters').click()
                    page.locator('#client').select_option('CA | Client A');ready();kpi('Positions éligibles','3')
                    nav('pilot');nav('data');expect(page.locator('#oi-data-page')).to_be_visible();expect(page.locator('#kpis')).not_to_be_visible()
                    page.locator('#oi-journey-back').click();ready();expect(page.locator('[data-view="pilot"]')).to_have_attribute('aria-current','page')
                    page.locator('#oi-journey-back').click();ready();expect(page.locator('[data-view="menu"]')).to_have_attribute('aria-current','page')
                    expect(page.locator('#client')).to_have_value('CA | Client A');kpi('Positions éligibles','3');kpi('KO restants','1')
                    page.locator('#reset').click();ready();totals();check('Source page and contextual return preserve exact filter')
                    page.set_viewport_size({'width':1440,'height':900});nav('menu')
                    sim=page.locator('#oi-simulator');expect(sim).to_be_visible();sim.locator('summary').click()
                    vals=sim.locator('.oi-feature-metrics strong');slider=sim.locator('input[type=range]')
                    expect(vals.nth(0)).to_have_text('66,67 %')
                    slider.fill('0');expect(vals.nth(1)).to_have_text('66,67 %');expect(vals.nth(2)).to_have_text('0');totals()
                    slider.fill('100');expect(vals.nth(1)).to_have_text('100,00 %');expect(vals.nth(2)).to_have_text('2');totals()
                    check('OTIF simulator exact endpoints and unchanged official KPIs')
                    nav('history');panel=page.locator('#oi-structural');expect(panel).to_be_visible();panel.locator('summary').first.click()
                    expect(panel).to_contain_text('Pas assez de semaines',timeout=20000);totals();check('Structural short period is explicitly insufficient')
                    nav('menu')
                else:
                    # Only generic expectations supported by the real workbook reference.
                    page.locator('#oi-present').click();expect(page.locator('#oi-story')).to_be_visible()
                    expect(page.locator('#oi-story-progress')).to_have_text('Étape 1 / 6')
                    for i,v in enumerate(('pilot','diagnostic','network','history','ko'),2):
                        page.locator('#oi-story-next').click();ready();totals()
                        expect(page.locator('#oi-story-progress')).to_have_text(f'Étape {i} / 6')
                        expect(page.locator(f'.nav button[data-view="{v}"]')).to_have_attribute('aria-current','page')
                    page.locator('#oi-present').click();expect(page.locator('#oi-story')).not_to_be_visible()
                    nav('menu');check('Real workbook guided presentation preserves scope')
                    # Compare exact known scope against a separate native audit, if supplied.
                    for scope in expected.get('scopes',[]):
                        page.locator('#reset').click();ready()
                        if not page.locator('#filterbody').is_visible():page.locator('#mobilefilters').click()
                        field=scope['field']
                        if field not in ('group','client','sender'):raise ValueError('Unsupported local scope field')
                        page.locator('#'+field).select_option(scope['value']);ready()
                        kpi('Positions éligibles',format(int(scope['eligible']),',').replace(',',' '))
                        kpi('KO restants',format(int(scope['remaining']),',').replace(',',' '))
                        check('Independent real scope '+field)
                    page.locator('#reset').click();ready();totals()
                    for width in (1440,390,320):
                        page.set_viewport_size({'width':width,'height':900})
                        for v in ('menu','pilot','diagnostic','network','history','ko'):
                            nav(v);totals();check(f'Real page overflow {v} {width}px',page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'))
                    page.set_viewport_size({'width':1440,'height':900});nav('menu')
                t=time.perf_counter();page.reload();ready();timings['restore_s']=round(time.perf_counter()-t,3);totals();expect(page.locator('#oi-cache-status')).to_contain_text('BDD restaurée');check('F5 restores actual workbook and KPIs')
                page.locator('#oi-file').set_input_files(str(bad));ready();expect(page.locator('#import-alert')).to_contain_text('Import refusé',timeout=30000);totals();check('Rejected workbook preserves previous data')
                if source:
                    t=time.perf_counter();page.locator('#oi-file').set_input_files(str(good));ready();totals();timings['reimport_s']=round(time.perf_counter()-t,3);check('Valid real reimport preserves reference KPIs')
                page.locator('#oi-session-menu summary').click();page.locator('#oi-clear').click();expect(page.locator('#import-alert')).to_contain_text('Choisir le fichier Excel Lite',timeout=30000);expect(page.locator('#oi-cache-status')).to_contain_text('Aucune BDD');expect(page.locator('#oi-welcome')).to_be_visible();check('Clear removes cache and restores import landing')
                if not source:
                    expect(page.locator('#oi-choose')).to_be_enabled()
                    dt=page.evaluate_handle("(payload) => {const bytes=Uint8Array.from(atob(payload), c=>c.charCodeAt(0));const data=new DataTransfer();data.items.add(new File([bytes],'synthetic.xlsb'));return data}",base64.b64encode(good.read_bytes()).decode())
                    page.locator('#oi-drop').dispatch_event('drop',{'dataTransfer':dt});ready();totals();check('Drag and drop imports exact workbook locally')
                    wide=tmp/'wide.xlsb';build(wide,wide=True);page.locator('#oi-file').set_input_files(str(wide));ready();totals()
                    nav('history');panel=page.locator('#oi-structural');expect(panel).to_be_visible();panel.locator('summary').first.click()
                    expect(panel.locator('table')).to_be_visible(timeout=30000)
                    expect(panel.locator('tbody tr')).to_have_count(1)
                    expect(panel.locator('tbody tr')).to_contain_text('Destinataire A')
                    expect(panel.locator('tbody tr')).to_contain_text('1 / 1')
                    expect(panel.locator('tbody tr')).to_contain_text('Données insuffisantes')
                    expect(panel.locator('th').last).to_have_text('2026-S09')
                    expect(panel.locator('.oi-feature-blue-key')).to_contain_text('Bleu : moins de 20 positions')
                    blue=panel.locator('.oi-low-volume');assert blue.count()==1
                    expect(blue.first).to_have_css('background-color','rgb(219, 234, 254)');expect(blue.first).to_have_css('color','rgb(30, 64, 175)')
                    expect(blue.first.locator('small')).to_have_css('color','rgb(30, 64, 175)')
                    threshold=panel.locator('input[type=number]').first;threshold.fill('1');threshold.dispatch_event('change');expect(blue).to_have_count(0)
                    expect(panel.locator('.oi-feature-blue-key')).to_contain_text('Bleu : moins de 1 positions')
                    threshold.fill('20');threshold.dispatch_event('change');expect(blue).to_have_count(1);totals();check('Structural blue legend follows volume threshold without changing totals')
                    panel.locator('input[type=search]').fill('no-match-fictif');expect(panel.locator('tbody tr')).to_have_count(0)
                    panel.locator('input[type=search]').fill('');expect(panel.locator('tbody tr')).to_have_count(1)
                    totals();check('Structural real WASM projection exact initial KO including neutralized position')
                    nav('menu')
                page.goto(origin+'/');page.locator('#logout').click();expect(page).to_have_url(origin+'/login');page.goto(origin+'/factu/');expect(page).to_have_url(origin+'/login');check('Logout invalidates access')
                check('No upload or external requests',not blocked);check('No JS errors',not errors);browser.close()
            check('Source file unchanged',sha(good)==original)
            print('TIMINGS',json.dumps(timings),flush=True);print('TOTAL',len(checks),flush=True)
            if report:
                with Path(report).open('x',encoding='utf-8') as f:json.dump({'status':'PASS','scope':'local real workbook' if source else 'synthetic','checks':checks,'timings_seconds':timings,'source_unchanged':True},f,ensure_ascii=False,indent=2)
        finally:
            proc.terminate();proc.wait(timeout=10)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--local-workbook');p.add_argument('--local-reference');p.add_argument('--report');p.add_argument('--screenshots');a=p.parse_args();run(a.local_workbook,a.local_reference,a.report,a.screenshots)
