"""Local cross-browser exercise of RC36 using generated test data only.
Run inside a disposable checkout after npm ci && npm run build.
No connection to production and no real authentication credentials."""
import os,sys,threading,subprocess,time
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
subprocess.run([sys.executable,'-X','utf8',str(Path(__file__).with_name('synthetic.py'))],check=True)
root=Path.cwd()
class Local(SimpleHTTPRequestHandler):
 def __init__(self,*args):super().__init__(*args,directory=str(root/'site'))
 def log_message(self,*a):pass
 def do_POST(self):
  if self.path!='/api/logout':return self.send_error(404)
  self.send_response(200);self.send_header('Clear-Site-Data','"cache", "cookies", "storage"');self.end_headers();self.wfile.write(b'{}')
 def do_GET(self):
  if self.path=='/api/session':
   self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers()
   self.wfile.write(b'{"scope":"00112233445566778899aabbccddeeff","remainingMs":43200000}');return
  if self.path=='/login':
   self.send_response(200);self.end_headers();self.wfile.write(b'Logged out');return
  # The fixture has no VBA grouping table. Inject an empty table only on this local test origin.
  if self.path=='/liv/worker.js':
   src=(root/'site/liv/worker.js').read_text()
   old='cfg=extract_reference("/liv_input.xlsb")'
   assert old in src
   src=src.replace(old,'import site2f; site2f.EXPECTED_GROUP_HASH=hashlib.sha256(b"[]").hexdigest(); cfg=b"[]"')
   self.send_response(200);self.send_header('Content-Type','application/javascript');self.end_headers();self.wfile.write(src.encode());return
  super().do_GET()
srv=ThreadingHTTPServer(('127.0.0.1',0),Local)
threading.Thread(target=srv.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(srv.server_port)
browser=sys.argv[1]
if browser=='safari':d=webdriver.Safari()
else:
 cls,opts=(webdriver.Edge,webdriver.EdgeOptions()) if browser=='edge' else (webdriver.Chrome,webdriver.ChromeOptions())
 if browser!='edge':opts.add_argument('--headless=new')
 opts.add_argument('--disable-background-networking')
 if os.getenv('QA_HEADLESS_SHELL') and browser=='chrome':
  opts.binary_location=os.environ['QA_HEADLESS_SHELL']
  opts.add_argument('--disable-dev-shm-usage')
  d=cls(options=opts,service=webdriver.ChromeService(executable_path=os.environ['QA_DRIVER']))
 else:d=cls(options=opts)
wait=WebDriverWait(d,100)
def el(s):return d.find_element(By.CSS_SELECTOR,s)
def run(s,*a):return d.execute_script(s,*a)
def click(s):run("document.querySelector(arguments[0]).click()",s)
def ready():
 wait.until(lambda _:run("const b=document.querySelector('#arrange');return b&&b.offsetWidth&&!b.disabled&&!document.body.classList.contains('results-loading')"))
 time.sleep(.4)
try:
 print(browser,d.capabilities.get('browserVersion'),flush=True)
 for t in ('factu','liv'):
  print(browser,t,'import',flush=True)
  d.get(url+'/'+t+'/')
  liv=t=='liv'
  inp='#livFile' if liv else '#oi-file'
  wait.until(lambda _:el(inp).is_enabled())
  sample=root/'synthetic'/(t+'-multi.xlsb')
  if browser=='safari':
   # Exercise the actual change handler. A chooser dialog cannot run unattended on this runner.
   import base64
   run("const dt=new DataTransfer(),field=document.querySelector(arguments[0]);dt.items.add(new File([Uint8Array.from(atob(arguments[1]),s=>s.charCodeAt(0))],arguments[2]));field.files=dt.files;field.dispatchEvent(new Event('change',{bubbles:true}))",inp,base64.b64encode(sample.read_bytes()).decode(),sample.name)
  else:el(inp).send_keys(str(sample))
  try:ready()
  except Exception:
   print('Synthetic import status',run('return document.body.innerText.slice(0,400)'),flush=True)
   raise
  for v in (['home','dist','diag','net','history','ko','data'] if liv else ['menu','pilot','diagnostic','network','history','ko','data']):
   click('button[data-'+('page' if liv else 'view')+'="'+v+'"]')
   time.sleep(.5);ready()
   assert run("return !/NaN|Infinity|Erreur de restitution/.test(document.body.innerText)")
   click('#day-guide')
   assert run("return document.querySelector('#day-dialog').open && document.querySelector('#day-dialog .day-list button') != null")
   click('#day-dialog .day-top button')
   if v in ('menu','home'):
    assert run("return document.querySelectorAll('#rc36 button[data-info]').length===5")
    if liv:
     assert run("return [...document.querySelectorAll('#nav button[data-page]')].filter(e=>e.getBoundingClientRect().width>0).every(e=>e.scrollWidth<=e.clientWidth+1&&e.scrollHeight<=e.clientHeight+1)")
    for key in ('otif','agency'):
     click('#rc36 [data-info='+key+']')
     assert run("return document.querySelector('#rc36-detail').open")
     assert run("return document.querySelector('#rc36-detail '+arguments[0])!=null",'dl' if key=='otif' else 'button[data-agency-code]')
     click('#rc36-detail .rc36-close')
     wait.until(lambda _:run("return !document.querySelector('#rc36-detail')"))
    click('#rc36 [data-info=queue]');ready()
    assert run("return document.querySelector(arguments[0])!=null",'.register-meta strong' if liv else '#koCount')
    click('#journeyBack' if liv else '#oi-journey-back');ready()
    print('FIVE_OK',t,flush=True)
    assert run("return document.querySelector('.day-lead').innerText.includes('4 KO')")
    click('.day-lead');ready()
    assert run("return document.querySelector(arguments[0]).innerText.startsWith('4 ')",'.register-meta strong' if liv else '#koCount')
    click('#journeyBack' if liv else '#oi-journey-back');ready()
    click('.day-period')
    field='f_period' if liv else 'month'
    assert run('return document.activeElement.id')==field
    def choose(key):
     run("const e=document.getElementById(arguments[0]);e.value=arguments[1];e.dispatchEvent(new Event('change',{bubbles:true}))",field,key)
     time.sleep(.25);ready()
    choose('2026-01')
    wait.until(lambda _:run("return document.querySelector('.rc-compare')?.dataset.month==='2026-01'"))
    assert run("return document.querySelector('.rc-compare').dataset.previous==='2025-12' && document.querySelector('.rc-compare strong').textContent.includes('50,00')")
    click('.rc-compare')
    assert run("return document.querySelector('#rc-month-dialog').open && document.querySelectorAll('#rc-month-dialog .rc-row').length===2")
    click('#rc-month-dialog button')
    choose('2026-03')
    wait.until(lambda _:run("return document.querySelector('.rc-compare')?.dataset.previous==='2026-02'"))
    assert run("return document.querySelector('.rc-compare').classList.contains('rc-none')")
    choose('')
    if run("return document.getElementById(arguments[0]).offsetWidth>0",field):click('#jumpFilters' if liv else '#mobilefilters')
    ready()
    print('MONTH_OK',t,flush=True)
   if v in ('network','net'):
    for how in ('rate','n','ko'):
     run("const e=document.querySelector('#netRankSort');e.value=arguments[0];e.dispatchEvent(new Event('change',{bubbles:true}))",how)
     time.sleep(.25);ready()
     assert el('#netRankSort').get_attribute('value')==how
    print('RANK_OK',t,flush=True)
   click('#arrange')
   assert run("return document.querySelector('#arrange-box').tagName==='SECTION' && !document.querySelector('#arrange-box').hidden")
   grip=el('#ao-layer .ao-target[data-position="0"] .ao-grip')
   grip.send_keys(Keys.ARROW_RIGHT)
   assert run("return !!document.querySelector('.ao-custom')")
   click('.ao-save');ready()
   assert run("return [...document.querySelectorAll('.ao-custom')].some(x=>x.offsetWidth>0)")
   for width in [1380,1024,800]:
    d.set_window_size(width,820);time.sleep(.25)
    assert run('return document.documentElement.scrollWidth<=innerWidth+1')
   if v=='net':
    assert run("return document.querySelectorAll('.net-map-label').length")==96
   print(t,v,'OK',flush=True)
  d.refresh();ready()
  assert run("return [...document.querySelectorAll('.ao-custom')].some(x=>x.offsetWidth>0)")
 d.get(url+'/');click('#logout');wait.until(lambda _:d.current_url==url+'/login')
 assert run("return Object.keys(localStorage).filter(k=>k.startsWith('oi.display.')).length")==14
 for scope in ('factu.menu','liv.home'):
  assert run("return JSON.parse(localStorage.getItem('oi.display.v1.'+arguments[0]))['essentials-5'].join(',')",scope)=='1,0,2,3,4'
 print('ORDERS_OK',browser,flush=True)
 print('PASS',browser)
finally:
 d.quit();srv.shutdown()
