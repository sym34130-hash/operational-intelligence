"""Measure Edge desktop zoom on the Windows runner with local, synthetic data only."""
import os,sys,subprocess,threading,math,json,tempfile,time,ctypes
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright
assert sys.platform=='win32' and os.environ.get('GITHUB_ACTIONS')=='true'
src=Path(__file__).with_name('native.py').read_text(encoding='utf-8')
root=Path.cwd()
subprocess.run([sys.executable,'-X','utf8',str(Path(__file__).with_name('synthetic.py'))],check=True)
exec(src[src.index('class Local'):src.index('browser=sys.argv[1]')])
def measure(p):
 return p.evaluate('()=>[innerWidth,innerHeight,devicePixelRatio,document.documentElement.scrollWidth-innerWidth]')
def zoom_key(p):
 # Send a Ctrl + numeric plus shortcut only to this test's focused Edge window.
 u=ctypes.windll.user32
 u.GetForegroundWindow.restype=ctypes.c_void_p
 title=ctypes.create_unicode_buffer(512)
 u.GetWindowTextW(ctypes.c_void_p(u.GetForegroundWindow()),title,512)
 if 'RC36 local' not in title.value:return False
 for key,flags in [(0x11,0),(0x6B,0),(0x6B,2),(0x11,2)]:
  u.keybd_event(key,0,flags,0)
 p.wait_for_timeout(240)
 return True
def run(p,level):
 for app,views in [('factu','menu pilot diagnostic network history ko data'),('liv','home dist diag net history ko data')]:
  liv=app=='liv'
  p.goto(url+'/'+app+'/')
  p.locator('#livFile' if liv else '#oi-file').set_input_files(root/'synthetic'/(app+'-multi.xlsb'))
  p.wait_for_selector('#arrange:enabled',timeout=45000)
  for v in views.split():
   sel='button[data-'+('page' if liv else 'view')+'="'+v+'"]'
   p.locator(sel).first.evaluate('b=>b.click()')
   p.wait_for_selector(sel+'[aria-current=page]',state='attached')
   p.wait_for_timeout(260)
   w,h,dpr,overflow=measure(p)
   assert abs(dpr-level)<.04 and overflow<=0 and p.locator('#arrange').is_visible(), (v,level,w,dpr,overflow)
   p.locator('#arrange').click()
   p.wait_for_selector('#arrange-box:not([hidden])')
   p.locator('.ao-save').scroll_into_view_if_needed()
   assert p.locator('.ao-save').is_visible()
   p.keyboard.press('Escape')
   print('EDGE_OK',app,v,level,w,h,dpr,overflow,flush=True)
def launch(pw,path,level):
 prefs=Path(path)/'Default';prefs.mkdir()
 (prefs/'Preferences').write_text(json.dumps({'partition':{'default_zoom_level':{'x':math.log(level)/math.log(1.2)}}}),encoding='utf-8')
 c=pw.chromium.launch_persistent_context(path,channel='msedge',headless=False,no_viewport=True,args=['--disable-background-networking','--no-default-browser-check','--start-maximized'])
 p=c.pages[0];p.goto(url+'/');p.bring_to_front();p.evaluate("document.title='RC36 local'");p.wait_for_timeout(550)
 if abs(measure(p)[2]-level)>=.04:
  for i in range(7):
   if measure(p)[2]>=level-.04:break
   if not zoom_key(p):break
 print('EDGE_SETTING',level,measure(p),flush=True)
 return c,p
try:
 with sync_playwright() as pw:
  for v in [1.25,1.5,1.75,2]:
   with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
    ctx,page=launch(pw,td,v)
    try:
     if abs(measure(page)[2]-v)>=.04:raise RuntimeError('Zoom not applied by the desktop browser')
     run(page,v)
    finally:ctx.close()
 print('EDGE_ZOOM_OK 56',flush=True)
finally:srv.shutdown()
