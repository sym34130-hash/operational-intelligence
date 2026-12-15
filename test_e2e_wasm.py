"""No mocks: production server, real Web Worker/Pyodide, local XLSB, encrypted IndexedDB.
By default synthetic only. A real workbook can be supplied on a trusted local machine.
No data is uploaded; only the ephemeral test login/logout requests may be POSTed."""
import argparse, hashlib, json, os, re, secrets, subprocess, tempfile, time
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from synthetic_factu import build
ROOT=Path(__file__).resolve().parent
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(source=None,reference=None):
    if source and not reference:raise ValueError('Provide a local audit JSON with eligible and remaining counts')
    expected=json.loads(Path(reference).read_text(encoding='utf-8')) if source else {'eligible':6,'remaining':2}
    def display_count(key):return format(int(expected[key]),',').replace(',',' ')

    with tempfile.TemporaryDirectory(prefix='oi-e2e-') as tmp:
        tmp=Path(tmp);good=Path(source).resolve() if source else tmp/'synthetic.xlsb'
        if not source:build(good)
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
                def ready():
                    settled=page.locator('body:not(.results-unavailable) #reload:not([disabled])').or_(page.locator('body.results-unavailable:has(#status.error) #reload:not([disabled])'))
                    expect(settled).to_be_visible(timeout=600000 if source else 90000)
                    if page.locator('body').evaluate("(el) => el.classList.contains('results-unavailable')"):
                        raise AssertionError('Import/calcul non confirmé: '+page.locator('#import-alert').inner_text()+' | '+page.locator('#status').inner_text())
                def kpi(name,value):
                    expect(page.locator('#kpis .kpi').filter(has_text=name).locator('b')).to_have_text(value,timeout=10000)
                def totals():
                    kpi('Positions éligibles',display_count('eligible'))
                    kpi('KO restants',display_count('remaining'))
                def nav(v):page.locator(f'[data-view="{v}"]').click();ready()
                t=time.perf_counter();page.locator('#oi-file').set_input_files(str(good));ready();timings['import_s']=round(time.perf_counter()-t,3)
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
                t=time.perf_counter();page.reload();ready();timings['restore_s']=round(time.perf_counter()-t,3);totals();expect(page.locator('#oi-cache-status')).to_contain_text('BDD restaurée');check('F5 restores actual workbook and KPIs')
                page.locator('#oi-file').set_input_files(str(bad));ready();expect(page.locator('#import-alert')).to_contain_text('Import refusé',timeout=30000);totals();check('Rejected workbook preserves previous data')
                page.locator('#oi-clear').click();expect(page.locator('#import-alert')).to_contain_text('Choisir le fichier Excel Lite',timeout=30000);expect(page.locator('#oi-cache-status')).to_contain_text('Aucune BDD');check('Clear removes cache')
                page.goto(origin+'/');page.locator('#logout').click();expect(page).to_have_url(origin+'/login');page.goto(origin+'/factu/');expect(page).to_have_url(origin+'/login');check('Logout invalidates access')
                check('No upload or external requests',not blocked);check('No JS errors',not errors);browser.close()
            check('Source file unchanged',sha(good)==original)
            print('TIMINGS',json.dumps(timings),flush=True);print('TOTAL',len(checks),flush=True)
        finally:
            proc.terminate();proc.wait(timeout=10)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--local-workbook');p.add_argument('--local-reference');a=p.parse_args();run(a.local_workbook,a.local_reference)
