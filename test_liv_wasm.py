"""HTTPS browser recipe on synthetic data only. Positive fixture uses an isolated copy with a synthetic reference digest; production digest is tested unchanged first."""
import os,hashlib,subprocess,tempfile,shutil,json,time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from synthetic_liv import build
from synthetic_liv_vba import attach, REFERENCE
from test_liv_network import verify_network
from test_liv_counters import fractional_fixture
ROOT=Path(__file__).resolve().parent
PROD='e5a2db4acb721e6c12e872047e1d20a8c9b55b497ef7b943f43562d6f2801c95'
SYN=hashlib.sha256(REFERENCE).hexdigest()
checks=[]
def ck(name,test):
 assert test,name
 checks.append(name);print('PASS',name,flush=True)
with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
 tmp=Path(td);fixture=tmp/'valid.xlsb';bad=tmp/'invalid.xlsb';expected=build(fixture);build(bad,invalid=True);attach(fixture);attach(bad);fraction=tmp/'fraction.xlsb';fractional_fixture(fraction);attach(fraction)
 subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',str(tmp/'key.pem'),'-out',str(tmp/'cert.pem'),'-days','1','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost'],check=True,capture_output=True)
 password='synthetic-recipe-password';env=dict(os.environ,OI_E2E_TMP=td,OI_E2E_PASSWORD=password)
 browser=pw.chromium.launch(headless=True);errors=[];requests=[]
 def run(root,positive):
  server=subprocess.Popen(['node',str(root/'test_e2e_server.mjs')],cwd=root,env=env,stdout=subprocess.PIPE,text=True)
  try:
   origin=server.stdout.readline().strip();assert origin.startswith('https://localhost:');requests.clear()
   ctx=browser.new_context(ignore_https_errors=True,viewport={'width':1440,'height':1000});page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append((r.method,r.url)))
   page.goto(origin+'/liv/');ck('protected Liv route',page.url==origin+'/login');page.locator('input[type=password]').fill(password);page.locator('input[type=password]').press('Enter');page.wait_for_url(origin+'/');page.locator('a[href="/liv/"]').click();expect(page.locator('#livLoad')).to_be_enabled(timeout=600000)
   ck('single XLSB control',page.locator('input[type=file]').count()==1 and page.locator('#livDrop').is_visible())
   ck('Factu import vocabulary',page.locator('#livLoad').inner_text()=='Choisir mon fichier Excel')
   def load(f,drop=False):
    if drop:
     page.locator('#livDrop').evaluate("""(el,bytes)=>{const dt=new DataTransfer();dt.items.add(new File([new Uint8Array(bytes)],'invalid.xlsb'));el.dispatchEvent(new DragEvent('drop',{dataTransfer:dt,bubbles:true,cancelable:true}))}""",list(f.read_bytes()))
    else:page.locator('#livFile').set_input_files(str(f))
    expect(page.locator('#livLoad')).to_be_enabled(timeout=600000)
    if positive:expect(page.locator('#livHost')).to_be_visible(timeout=600000)
    else:expect(page.locator('#livStatus')).to_contain_text('Référentiel Liv',timeout=600000)
   load(fixture)
   if not positive:
    ck('exact production rejects unauthorized reference',page.locator('#livStatus').inner_text().startswith('Import refusé') and 'non reconnu' in page.locator('#livStatus').inner_text());ck('no result on rejected first import',page.locator('#livHost').is_hidden());ctx.close();return
   state=lambda:page.evaluate('() => window.__livTest');s=state()['stats'];ck('actual WASM synthetic counts',s['n']==expected['eligible'] and s['ko']==expected['ko'] and s['remaining']==expected['remaining']);print('MEASURE',json.dumps(page.evaluate('() => window.__livImportMetrics')),flush=True)
   for name in ['dist','diag','net','history','data','home']:
    page.locator('[data-page='+name+']').click();ck('view '+name,state()['page']==name and state()['stats']==s)
   ck('attention concentration reconciles',page.locator('#attentionSenders').inner_text().endswith('30 / 30 KO initiaux · 3 premiers'))
   page.locator('#attentionRecurrence').click();ck('attention opens recurrence',state()['page']=='history' and page.locator('#recResults').is_visible())
   page.locator('#journeyBack').click();ck('return from recurrence to cockpit',state()['page']=='home');expect(page.locator('#openUnqualified')).to_be_visible();page.locator('#openUnqualified').click();ck('existing qualification shortcut opens exact KO scope',page.locator('[data-page=ko]').get_attribute('aria-current')=='page' and page.locator('#qstate').input_value()=='unqualified' and state()['stats']==s and page.locator('#register .register-meta strong').inner_text()==str(s['ko']-s['qualified'])+' positions')
   page.locator('#journeyBack').click();page.locator('[data-page=diag]').click();page.locator('[data-page=ko]').click();ck('separate KO route',page.locator('#diagRegister').is_visible() and not page.locator('#diagAnalysis').is_visible())
   page.locator('#journeyBack').click();ck('return restores diagnostic',page.locator('#diagAnalysis').is_visible())
   page.locator('[data-page=home]').click();page.locator('#jumpFilters').click();page.locator('button[aria-label="Rechercher : Voyage"]').click();page.locator('.liv-filter-dialog input').fill('VOYAGE-0002');page.locator('.liv-filter-dialog button').first.click();ck('exact searchable trip filter',state()['filter']['trip']=='VOYAGE-0002' and state()['stats']['n']==3 and state()['stats']['ko']==2)
   page.locator('#reset').click();ck('filter reset restores totals',state()['stats']==s)
   page.locator('[data-page=home]').click();page.locator('.liv-zoom-button').first.click();ck('live chart zoom',page.locator('.liv-zoom-dialog[open] svg').count()>0)
   page.locator('.liv-zoom-close').click();ck('chart restored',page.locator('.liv-zoom-dialog').count()==0)
   sim=page.locator('#oi-simulator');expect(sim).to_be_visible();sim.locator('summary').click()
   vals=sim.locator('.oi-feature-metrics strong');slider=sim.locator('input[type=range]')
   slider.fill('0');ck('simulator zero keeps official stats',vals.nth(2).inner_text()=='0' and state()['stats']==s)
   slider.fill('100');ck('simulator all remaining avoided',vals.nth(1).inner_text()=='100,00 %' and vals.nth(2).inner_text()==str(s['remaining']) and state()['stats']==s)
   page.locator('[data-page=history]').click();panel=page.locator('#oi-structural');panel.locator('summary').first.click();expect(panel).to_contain_text('Pas assez de semaines');ck('structural short period explicitly insufficient',state()['stats']==s)
   verify_network(page,s,expected['trips'],ck)
   page.locator('[data-page=dist]').click();ck('matrix page 1',page.locator('[data-matrix-key]').count()==10);page.locator('#matrixNext').click();ck('matrix page 2',page.locator('[data-matrix-key]').count()==5);page.locator('#matrixPrev').click();ck('matrix returns to page 1',page.locator('[data-matrix-key]').count()==10)
   page.locator('#livReopen').click();load(bad,drop=True);ck('invalid import preserves valid state',state()['stats']==s and 'Import refusé' in page.locator('#livNotice').inner_text());page.locator('#livReopen').click();load(fraction);ck('fractional technical counter rejected, prior result retained',state()['stats']==s and 'Compteur technique non entier' in page.locator('#livNotice').inner_text());page.locator('#livReopen').click();load(fixture);ck('identical file cache',state()['stats']==s and 'identique' in page.locator('#livNotice').inner_text());page.reload();expect(page.locator('#livNotice')).to_contain_text('session restaurée',timeout=600000);expect(page.locator('#livLoad')).to_be_enabled(timeout=600000);ck('encrypted tab restoration',state()['stats']==s)
   wide=tmp/'wide.xlsb';build(wide,week_span=8);attach(wide);page.locator('#livReopen').click();load(wide)
   ck('wide fixture counts unchanged',state()['stats']==s)
   page.locator('[data-page=history]').click();panel=page.locator('#oi-structural');panel.locator('summary').first.click();expect(panel.locator('table')).to_be_visible()
   ck('structural exact six intermediate weeks',panel.locator('th').last.inner_text()=='2026-S51' and panel.locator('th').count()==9)
   rows=panel.locator('tbody tr');ck('structural exact aggregate 24 initial KO',sum(int(r.locator('td').nth(2).inner_text().split(' / ')[0]) for r in rows.all())==24)
   expect(panel.locator('.oi-feature-blue-key')).to_contain_text('Bleu : moins de 20 positions')
   blue=panel.locator('.oi-low-volume');assert blue.count()>0;expect(blue.first).to_have_css('background-color','rgb(219, 234, 254)');expect(blue.first).to_have_css('color','rgb(30, 64, 175)');expect(blue.first.locator('small')).to_have_css('color','rgb(30, 64, 175)')
   threshold=panel.locator('input[type=number]').first;threshold.fill('1');threshold.dispatch_event('change');expect(blue).to_have_count(0);expect(panel.locator('.oi-feature-blue-key')).to_contain_text('Bleu : moins de 1 positions')
   threshold.fill('20');threshold.dispatch_event('change');ck('structural blue legend follows volume threshold without changing totals',blue.count()>0 and state()['stats']==s)
   panel.locator('input[type=search]').fill('no-match-fictif');expect(rows).to_have_count(0)
   panel.locator('input[type=search]').fill('');ck('structural search restores rows',rows.count()>0 and state()['stats']==s)
   page.locator('#livReopen').click()
   with page.expect_navigation():page.locator('#livClear').click()
   expect(page.locator('#livLoad')).to_be_enabled(timeout=600000);ck('cache clear',page.locator('#livHost').is_hidden());page.goto(origin+'/');ck('three independent modules',all(page.locator('a[href="/'+m+'/"]').count()==1 for m in ['liv','factu','driver']));ck('same-origin reads, no workbook POST',all(u.startswith(origin+'/') and (m in ('GET','HEAD') or u.endswith('/api/login')) for m,u in requests));ctx.close()
  finally:server.terminate();server.wait(timeout=10)
 run(ROOT,False)
 testroot=tmp/'isolated';testroot.mkdir();shutil.copytree(ROOT/'site',testroot/'site');shutil.copy(ROOT/'server.mjs',testroot/'server.mjs');shutil.copy(ROOT/'test_e2e_server.mjs',testroot/'test_e2e_server.mjs')
 for name in ['site2f.py']:
  p=testroot/'site/liv'/name;t=p.read_text();assert t.count(PROD)==1;p.write_text(t.replace(PROD,SYN))
 run(testroot,True);ck('no browser JavaScript errors',not errors);browser.close()
print(json.dumps({'scope':'single XLSB automatic VBA extraction; production negative gate; positive synthetic with digest-only isolated copy','checks':checks,'total':len(checks)},ensure_ascii=False))
